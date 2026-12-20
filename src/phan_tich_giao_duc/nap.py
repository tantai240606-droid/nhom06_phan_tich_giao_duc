"""Mo-dun nap, kiem tra toan ven va hop nhat du lieu tu cac nguon da dinh dang."""

from __future__ import annotations

import hashlib
import json
import logging
import math
import re
import unicodedata
import zipfile
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa

from .cau_hinh import CauHinh
from .lop_co_so import (
    DuLieuRongError,
    LoiCauHinhError,
    LoiDuLieuError,
    LoiHopNhatKhoaError,
    NguonDuLieu,
    ThieuCotError,
)

logger = logging.getLogger(__name__)


# --- VUNG NHANH CSV & KIEM TRA TOAN VEN (TAI) ---
# Cot danh muc de nguyen o buoc nap; QuyTacChuanHoaDanhMuc chuan hoa va dem.
_COT_DANH_MUC_GIU_NGUYEN = frozenset({"ma_mon_ngoai_ngu"})

_LOI_DOC_CSV = (
    OSError,
    UnicodeDecodeError,
    ValueError,
    pd.errors.ParserError,
    pd.errors.EmptyDataError,
    pa.ArrowInvalid,
)
COT_CHUAN_DIEM_THI: tuple[str, ...] = (
    "sbd",
    "nam_thi",
    "ngay_thi",
    "so_ngay_tu_ky_goc",
    "he_chuong_trinh",
    "he_ma_tinh",
    "ma_tinh",
    "ma_mon_ngoai_ngu",
    "diem_toan",
    "diem_ngu_van",
    "diem_vat_ly",
    "diem_hoa_hoc",
    "diem_sinh_hoc",
    "diem_lich_su",
    "diem_dia_ly",
    "diem_gdcd",
    "diem_gdkt_pl",
    "diem_ngoai_ngu",
    "diem_tin_hoc",
    "diem_cong_nghe_cong_nghiep",
    "diem_cong_nghe_nong_nghiep",
)

# Cot ma trong hop dong luoc do phai doc dang chuoi tu tep bang le (giu so 0 dau).
COT_MA_GIU_CHUOI: tuple[str, ...] = ("sbd", "ma_tinh", "ma_tinh_34")

ANH_XA_CT2006: dict[str, str] = {
    "MaMonNgoaiNgu": "ma_mon_ngoai_ngu",
    "Toan": "diem_toan",
    "NguVan": "diem_ngu_van",
    "VatLy": "diem_vat_ly",
    "HoaHoc": "diem_hoa_hoc",
    "SinhHoc": "diem_sinh_hoc",
    "LichSu": "diem_lich_su",
    "DiaLy": "diem_dia_ly",
    "GDCD": "diem_gdcd",
    "NgoaiNgu": "diem_ngoai_ngu",
}

ANH_XA_CT2018: dict[str, str] = {
    "MaMonNgoaiNgu": "ma_mon_ngoai_ngu",
    "Toan": "diem_toan",
    "NguVan": "diem_ngu_van",
    "VatLy": "diem_vat_ly",
    "HoaHoc": "diem_hoa_hoc",
    "SinhHoc": "diem_sinh_hoc",
    "LichSu": "diem_lich_su",
    "DiaLy": "diem_dia_ly",
    "KinhTePhapLuat": "diem_gdkt_pl",
    "NgoaiNgu": "diem_ngoai_ngu",
    "TinHoc": "diem_tin_hoc",
    "CongNgheCongNghiep": "diem_cong_nghe_cong_nghiep",
    "CongNgheNongNghiep": "diem_cong_nghe_nong_nghiep",
}

MON_TU_CHON_CT2018: tuple[str, ...] = (
    "diem_vat_ly",
    "diem_hoa_hoc",
    "diem_sinh_hoc",
    "diem_lich_su",
    "diem_dia_ly",
    "diem_gdkt_pl",
    "diem_ngoai_ngu",
    "diem_tin_hoc",
    "diem_cong_nghe_cong_nghiep",
    "diem_cong_nghe_nong_nghiep",
)


class BoKiemTraToanVen:
    """Kiem tra su ton tai, kich thuoc byte va ma bam SHA-256 o che do chi doc.

    Tham so:
        Khong khoi tao truc tiep; goi qua cac phuong thuc tinh (@staticmethod).

    Tra ve:
        Lop tien ich, khong tao the hien nghiep vu.

    Ngoai le:
        Khong phat sinh ngoai le o muc dinh nghia lop.
    """

    @staticmethod
    def tinh_sha256(duong_dan: str | Path) -> str:
        """Tinh ma bam SHA-256 cua tep bang cach mo o che do chi doc 'rb'.

        Tham so:
            duong_dan: duong dan toi tep can tinh ma bam.

        Tra ve:
            Chuoi hexa 64 ky tu cua ma bam SHA-256.

        Ngoai le:
            LoiDuLieuError: khi tep khong ton tai hoac khong doc duoc.
        """
        tep = Path(duong_dan)
        if not tep.is_file():
            raise LoiDuLieuError(
                "Khong tim thay tep de kiem tra SHA-256.",
                ten_tep=tep,
            )
        bo_bam = hashlib.sha256()
        try:
            with tep.open("rb") as luong:
                for khoi in iter(lambda: luong.read(1024 * 1024), b""):
                    bo_bam.update(khoi)
        except OSError as loi:
            raise LoiDuLieuError(
                f"Khong the doc tep nhi phan: {loi}",
                ten_tep=tep,
            ) from loi
        return bo_bam.hexdigest()

    @staticmethod
    def kiem_tra_tep(
        duong_dan: str | Path,
        sha256_ky_vong: str,
        kich_thuoc_ky_vong: int | None = None,
        nghiem_ngat: bool = True,
    ) -> bool:
        """Doi chieu su ton tai, kich thuoc byte va ma bam SHA-256 voi thong so khai bao.

        Khi nghiem_ngat=False (ho tro Kenh 2 tai lai tu NSO PX-Web co the lech
        timestamp noi bo trong tep .xlsx), chi ghi logger.warning neu lech SHA-256
        hoac kich thuoc, nhung van phat LoiDuLieuError khi thieu tep hoac tep con
        tron Git LFS (< 1024 byte voi tep ky vong >= 1024 byte).

        Tham so:
            duong_dan: duong dan toi tep can kiem tra.
            sha256_ky_vong: ma bam SHA-256 mong doi trong cau_hinh.yaml.
            kich_thuoc_ky_vong: kich thuoc byte mong doi (neu co).
            nghiem_ngat: True de phat LoiDuLieuError khi lech byte/SHA-256;
                False de chi canh bao (tru loi thieu tep hoac con tro Git LFS).

        Tra ve:
            True neu tep hop le (hoac da ghi canh bao khi nghiem_ngat=False).

        Ngoai le:
            LoiDuLieuError: khi tep thieu, la con tro Git LFS, hoac lech byte/SHA-256
                trong che do nghiem_ngat=True.
        """
        tep = Path(duong_dan)
        if not tep.is_file():
            raise LoiDuLieuError("Thieu tep du lieu goc bat buoc.", ten_tep=tep)
        kich_thuoc_thuc = tep.stat().st_size
        if kich_thuoc_ky_vong is not None and kich_thuoc_ky_vong >= 1024:
            if kich_thuoc_thuc < 1024:
                raise LoiDuLieuError(
                    "Tep co dau hieu thieu Git LFS (< 1024 byte).",
                    ten_tep=tep,
                )
        if kich_thuoc_ky_vong is not None and kich_thuoc_thuc != kich_thuoc_ky_vong:
            thong_bao = (
                f"Sai kich thuoc byte (thuc te={kich_thuoc_thuc}, "
                f"ky vong={kich_thuoc_ky_vong})."
            )
            if nghiem_ngat:
                raise LoiDuLieuError(thong_bao, ten_tep=tep)
            logging.getLogger(__name__).warning("%s | tep=%s", thong_bao, tep)
        sha256_thuc = BoKiemTraToanVen.tinh_sha256(tep)
        if sha256_thuc.lower() != sha256_ky_vong.strip().lower():
            if nghiem_ngat:
                raise LoiDuLieuError(
                    "Ma bam SHA-256 khong khop voi ban khai bao.",
                    ten_tep=tep,
                )
            logging.getLogger(__name__).warning(
                "Lech SHA-256 (cho phep o che do canh_bao Kenh 2) | tep=%s",
                tep,
            )
        return True


class NguonDiemThiCsv(NguonDuLieu):
    """Lop nap tep CSV diem thi THPT dang chuoi pyarrow, go BOM va gan lich thi.

    Tham so:
        duong_dan: duong dan toi tep CSV diem thi.
        ma_ky_thi: ma tep ky thi ('2023', '2024', '2025_ct2006', '2025_ct2018', '2026').
        duong_dan_lich_thi: duong dan tuy chon toi tep lich_ky_thi.csv.

    Tra ve:
        Khong tra ve gia tri khi khoi tao; goi doc() de nhan DataFrame chuan hoa.

    Ngoai le:
        LoiDuLieuError: khi tep CSV hoac tep lich ky thi khong hop le.
    """

    _COT_CHUNG_BAT_BUOC = ("SBD", "Nam", "Tinh", "Toan", "NguVan")

    def __init__(
        self,
        duong_dan: str | Path,
        ma_ky_thi: str,
        duong_dan_lich_thi: str | Path | None = None,
    ) -> None:
        """Khoi tao nguon diem thi CSV voi duong dan, ma ky thi va lich thi.

        Tham so:
            duong_dan: duong dan toi tep CSV diem thi.
            ma_ky_thi: ma ky thi ('2023', '2024', '2025_ct2006', '2025_ct2018', '2026').
            duong_dan_lich_thi: duong dan toi lich_ky_thi.csv (mac dinh doc tu cau_hinh.yaml).

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            LoiCauHinhError: khi doc cau_hinh.yaml mac dinh that bai.
        """
        super().__init__(duong_dan)
        self.ma_ky_thi = ma_ky_thi
        if duong_dan_lich_thi is not None:
            self._duong_dan_lich_thi = Path(duong_dan_lich_thi)
        else:
            cau_hinh = CauHinh.tu_yaml()
            lich_cfg = cau_hinh.lay("lich_ky_thi")
            self._duong_dan_lich_thi = cau_hinh.giai_duong_dan(lich_cfg["duong_dan"])

    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep CSV bang pyarrow o dang string[pyarrow] va go UTF-8 BOM.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang DataFrame tho voi moi cot o dang chuoi.

        Ngoai le:
            LoiDuLieuError: khi khong doc duoc tep CSV.
        """
        try:
            df = pd.read_csv(
                self._duong_dan,
                dtype="string[pyarrow]",
                keep_default_na=False,
                engine="pyarrow",
            )
        except _LOI_DOC_CSV as loi:
            raise LoiDuLieuError(
                f"Khong the doc tep CSV diem thi: {loi}",
                ten_tep=self._duong_dan,
            ) from loi
        df.columns = [str(c).lstrip("\ufeff").strip() for c in df.columns]
        logging.getLogger(__name__).info(
            "Da doc CSV %s: %d dong, %d cot",
            self._duong_dan.name,
            len(df),
            len(df.columns),
        )
        return df

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa nam_thi 4 chu so, ma_tinh 2 chu so va gan thong tin lich ky thi.

        Tham so:
            df: bang DataFrame tho doc tu CSV.

        Tra ve:
            Bang DataFrame gom 7 cot dinh danh, thoi gian va dia ly da chuan hoa.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc cua CSV diem thi hoac lich thi.
            LoiDuLieuError: khi khong tim thay tep lich thi hoac ma_ky_thi khong khop.
        """
        for cot in self._COT_CHUNG_BAT_BUOC:
            if cot not in df.columns:
                raise ThieuCotError(
                    "Thieu cot bat buoc trong tep CSV diem thi.",
                    ten_tep=self._duong_dan,
                    ten_cot=cot,
                )

        if not self._duong_dan_lich_thi.is_file():
            raise LoiDuLieuError(
                "Khong tim thay tep lich ky thi.",
                ten_tep=self._duong_dan_lich_thi,
            )
        try:
            lich = pd.read_csv(self._duong_dan_lich_thi, dtype=str)
        except _LOI_DOC_CSV as loi:
            raise LoiDuLieuError(
                f"Khong the doc tep lich ky thi: {loi}",
                ten_tep=self._duong_dan_lich_thi,
            ) from loi

        for cot_lich in (
            "ma_tep_ky_thi",
            "nam_thi",
            "ngay_thi_chinh_thuc",
            "he_chuong_trinh",
            "he_ma_tinh_goc",
        ):
            if cot_lich not in lich.columns:
                raise ThieuCotError(
                    "Thieu cot bat buoc trong tep lich ky thi.",
                    ten_tep=self._duong_dan_lich_thi,
                    ten_cot=cot_lich,
                )

        try:
            lich_ngay = pd.to_datetime(
                lich["ngay_thi_chinh_thuc"], format="ISO8601", errors="raise"
            )
        except (ValueError, TypeError) as loi:  # DateParseError la lop con cua ValueError
            raise LoiDuLieuError(
                f"Cot ngay_thi_chinh_thuc co ngay sai dinh dang: {loi}",
                ten_tep=self._duong_dan_lich_thi,
                ten_cot="ngay_thi_chinh_thuc",
            ) from loi
        if lich_ngay.isna().any():
            raise LoiDuLieuError(
                "Cot ngay_thi_chinh_thuc co o trong hoac khong hop le.",
                ten_tep=self._duong_dan_lich_thi,
                ten_cot="ngay_thi_chinh_thuc",
            )
        ngay_goc = lich_ngay.min()
        khop = lich[lich["ma_tep_ky_thi"].astype(str).str.strip() == str(self.ma_ky_thi).strip()]
        if khop.empty:
            raise LoiDuLieuError(
                f"Khong tim thay ma ky thi '{self.ma_ky_thi}' trong lich ky thi.",
                ten_tep=self._duong_dan_lich_thi,
            )

        dong = khop.iloc[0]
        ngay_thi = lich_ngay.loc[khop.index[0]]
        so_ngay = int((ngay_thi - ngay_goc).days)
        try:
            nam_thi = int(str(dong["nam_thi"]).strip())
        except ValueError as loi:
            raise LoiDuLieuError(
                f"Cot nam_thi cua ky '{self.ma_ky_thi}' khong phai so nguyen: {loi}",
                ten_tep=self._duong_dan_lich_thi,
            ) from loi
        he_ct = str(dong["he_chuong_trinh"]).strip()
        he_ma_tinh = str(dong["he_ma_tinh_goc"]).strip()

        # Cot Nam cua tep (2 so, vd. "23") phai khop nam_thi cua lich; lech chi canh bao.
        nam_trong_tep = pd.to_numeric(df["Nam"], errors="coerce")
        lech_nam = nam_trong_tep.notna() & (nam_trong_tep % 100 != nam_thi % 100)
        if lech_nam.any():
            logger.warning("%s: %d dong co cot Nam khac nam thi %d trong lich ky thi",
                           self._duong_dan.name, int(lech_nam.sum()), nam_thi)

        sbd = df["SBD"].astype("string[pyarrow]").str.strip()
        ma_tinh_tho = df["Tinh"].astype("string[pyarrow]").str.strip()
        tinh_rong = (ma_tinh_tho == "").fillna(False)
        if tinh_rong.any():
            logger.warning("%s: %d dong co o Tinh rong, giu NA (khong zfill thanh '00')",
                           self._duong_dan.name, int(tinh_rong.sum()))
        ma_tinh = ma_tinh_tho.mask(tinh_rong, pd.NA).str.zfill(2)

        return pd.DataFrame(
            {
                "sbd": sbd,
                "nam_thi": pd.Series(nam_thi, index=df.index, dtype="int16"),
                "ngay_thi": pd.Series(ngay_thi, index=df.index, dtype="datetime64[ns]"),
                "so_ngay_tu_ky_goc": pd.Series(so_ngay, index=df.index, dtype="int32"),
                "he_chuong_trinh": pd.Series(he_ct, index=df.index, dtype="string[pyarrow]"),
                "he_ma_tinh": pd.Series(he_ma_tinh, index=df.index, dtype="string[pyarrow]"),
                "ma_tinh": ma_tinh,
            },
            index=df.index,
        )

    def _anh_xa_luoc_do(
        self,
        df: pd.DataFrame,
        df_chung: pd.DataFrame,
        anh_xa: Mapping[str, str],
        cot_khuyet: Sequence[str],
    ) -> pd.DataFrame:
        """Kiem tra cot he chuong trinh, anh xa 21 cot chuan va gan pd.NA cot khuyet."""
        for cot_goc in anh_xa:
            if cot_goc not in df.columns:
                raise ThieuCotError(
                    "Thieu cot mon hoc bat buoc theo quy che chuong trinh.",
                    ten_tep=self._duong_dan,
                    ten_cot=cot_goc,
                )

        ket_qua = df_chung
        for cot_goc, cot_chuan in anh_xa.items():
            chuoi_goc = df[cot_goc].astype("string[pyarrow]")
            o_rong = (chuoi_goc.str.strip() == "").fillna(False)
            # Cot danh muc giu nguyen khoang trang/chu thuong de BoLamSach dem
            # danh_muc_chuan_hoa; cot diem bo khoang trang dau cuoi nhu truoc.
            if cot_chuan in _COT_DANH_MUC_GIU_NGUYEN:
                chuoi = chuoi_goc
            else:
                chuoi = chuoi_goc.str.strip()
            ket_qua[cot_chuan] = chuoi.mask(o_rong, pd.NA)
        for cot_trong in cot_khuyet:
            ket_qua[cot_trong] = pd.Series(
                pd.NA,
                index=df.index,
                dtype="string[pyarrow]",
            )
        return ket_qua[list(COT_CHUAN_DIEM_THI)]


class NguonDiemThiCt2006(NguonDiemThiCsv):
    """Nguon diem thi he CT GDPT 2006 (9 mon cu co GDCD, gan pd.NA 4 mon moi).

    Tham so:
        duong_dan: duong dan toi tep CSV diem thi he CT2006.
        ma_ky_thi: ma ky thi ('2023', '2024' hoac '2025_ct2006').
        duong_dan_lich_thi: duong dan tuy chon toi tep lich_ky_thi.csv.

    Tra ve:
        Khong tra ve gia tri khi khoi tao; goi doc() de nhan DataFrame 21 cot.

    Ngoai le:
        ThieuCotError: khi thieu cot mon thuoc he CT2006.
    """

    _COT_KHUYET_2006 = (
        "diem_gdkt_pl",
        "diem_tin_hoc",
        "diem_cong_nghe_cong_nghiep",
        "diem_cong_nghe_nong_nghiep",
    )

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Anh xa luoc do 9 mon he CT2006 va gan pd.NA cho cac mon chi co o CT2018.

        Tham so:
            df: bang DataFrame tho cua ky thi he CT2006.

        Tra ve:
            Bang DataFrame khop luoc do 21 cot chuan cua he CT2006.

        Ngoai le:
            ThieuCotError: khi thieu cot mon thuoc he CT2006.
        """
        df_chung = super().chuan_hoa_so_bo(df)
        return self._anh_xa_luoc_do(df, df_chung, ANH_XA_CT2006, self._COT_KHUYET_2006)


class NguonDiemThiCt2018(NguonDiemThiCsv):
    """Nguon diem thi he CT GDPT 2018 (12 cot moi, toi da 2 mon tu chon).

    Tham so:
        duong_dan: duong dan toi tep CSV diem thi he CT2018.
        ma_ky_thi: ma ky thi ('2025_ct2018' hoac '2026').
        duong_dan_lich_thi: duong dan tuy chon toi tep lich_ky_thi.csv.

    Tra ve:
        Khong tra ve gia tri khi khoi tao; goi doc() de nhan DataFrame 21 cot.

    Ngoai le:
        ThieuCotError: khi thieu cot mon thuoc he CT2018.
    """

    _COT_KHUYET_2018 = ("diem_gdcd",)

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Anh xa luoc do 12 cot mon moi, gan pd.NA cho diem_gdcd va tach he ma tinh.

        Luu y cot Tinh nam 2026 gom 34 ma tinh moi phan tan trong khoang 1..96,
        bi mat so 0 dau, sau khi zfill(2) thi trung bo ma_tinh_34.

        Tham so:
            df: bang DataFrame tho cua ky thi he CT2018.

        Tra ve:
            Bang DataFrame khop luoc do 21 cot chuan cua he CT2018.

        Ngoai le:
            ThieuCotError: khi thieu cot mon thuoc he CT2018.
        """
        df_chung = super().chuan_hoa_so_bo(df)
        ket_qua = self._anh_xa_luoc_do(df, df_chung, ANH_XA_CT2018, self._COT_KHUYET_2018)
        so_mon_tu_chon = ket_qua[list(MON_TU_CHON_CT2018)].notna().sum(axis=1)
        so_vuot = int((so_mon_tu_chon > 2).sum())
        if so_vuot > 0:
            logging.getLogger(__name__).warning(
                "Phat hien %d thi sinh CT2018 co > 2 mon tu chon khac rong | tep=%s",
                so_vuot,
                self._duong_dan.name,
            )
        return ket_qua


# --- VUNG NGUON DA DINH DANG & HOP NHAT (VU) ---
def chuan_hoa_ten_tinh(
    ten: pd.Series, quy_tac_ten: Mapping[str, Any], cot_dich: str = "ten_tinh_nso"
) -> pd.Series:
    """Dua ten tinh NSO ve cung cach viet voi cot cot_dich cua tep TXT.

    Thu tu: chuan Unicode NFC, thay ky tu sai (vd. U+00D0 -> U+0110), gop khoang
    trang thua, roi doi ca ten theo bang bi danh cua cot dich. Quy tac lay tu cau_hinh.yaml.

    Tham so:
        ten: cot ten dia phuong goc.
        quy_tac_ten: khoi chuan_hoa_ten_tinh gom thay_ky_tu va bi_danh.
        cot_dich: cot ten trong tep TXT can khop (ten_tinh_nso hoac ten_tinh_34).

    Tra ve:
        Cot ten da chuan hoa, cung chi so voi dau vao.

    Ngoai le:
        Khong phat sinh ngoai le.
    """
    ten_moi = ten.astype("string").str.normalize("NFC")
    for ky_tu_sai, ky_tu_dung in quy_tac_ten.get("thay_ky_tu", {}).items():
        ten_moi = ten_moi.str.replace(ky_tu_sai, ky_tu_dung, regex=False)
    ten_moi = ten_moi.str.replace(r"\s+", " ", regex=True).str.strip()
    bi_danh = quy_tac_ten.get("bi_danh", {}).get(cot_dich, {})
    return ten_moi.replace(dict(bi_danh))


class NguonJsonStatNso(NguonDuLieu):
    """Doc tep JSON-stat 1.x cua NSO va bung cac chieu thanh bang dai.

    Tham so:
        duong_dan: duong dan toi tep JSON-stat goc.
        chieu_dia_phuong: ten chieu chua ten tinh trong dimension.id.
        chieu_nam: ten chieu chua nhan nam.
        ten_cot_gia_tri: ten cot so lieu dau ra (vd. thu_nhap_bq_thang).
        loc_chieu: chieu phu va nhan can giu (tuy chon).
        quy_tac_ten: quy tac chuan hoa ten tinh (tuy chon).

    Tra ve:
        Khong tra ve gia tri khi khoi tao; goi doc() de nhan bang dai da chuan hoa.

    Ngoai le:
        LoiDuLieuError: khi tep JSON-stat khong hop le hoac thieu chieu can thiet.
    """

    def __init__(
        self,
        duong_dan: str | Path,
        chieu_dia_phuong: str,
        chieu_nam: str,
        ten_cot_gia_tri: str,
        loc_chieu: Mapping[str, str] | None = None,
        quy_tac_ten: Mapping[str, Any] | None = None,
    ) -> None:
        """Khoi tao nguon JSON-stat kem ten cac chieu lay tu cau_hinh.yaml.

        Tham so:
            duong_dan: duong dan toi tep JSON-stat goc.
            chieu_dia_phuong: ten chieu chua ten tinh trong dimension.id.
            chieu_nam: ten chieu chua nhan nam.
            ten_cot_gia_tri: ten cot so lieu dau ra (vd. thu_nhap_bq_thang).
            loc_chieu: chieu phu va nhan can giu (vd. {"Nguon thu": "Tong so"}).
            quy_tac_ten: khoi chuan_hoa_ten_tinh (thay_ky_tu, bi_danh, nhan_loai_bo).

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao.
        """
        super().__init__(duong_dan)
        self._chieu_dia_phuong = chieu_dia_phuong
        self._chieu_nam = chieu_nam
        self._ten_cot_gia_tri = ten_cot_gia_tri
        self._loc_chieu = dict(loc_chieu or {})
        self._quy_tac_ten = dict(quy_tac_ten or {})

    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep JSON-stat goc, bo byte NUL cuoi tep trong bo nho.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang dai gom cac cot chieu, gia_tri va trang_thai.

        Ngoai le:
            LoiDuLieuError: noi dung khong phai JSON-stat hop le.
        """
        noi_dung_byte = self.duong_dan.read_bytes()
        noi_dung_sach = noi_dung_byte.rstrip(b"\x00")
        so_byte_nul = len(noi_dung_byte) - len(noi_dung_sach)
        logger.info("%s: bo %d byte NUL cuoi tep (chi trong bo nho)", self.duong_dan.name,
                    so_byte_nul)
        try:
            tai_lieu = json.loads(noi_dung_sach.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as loi:
            raise LoiDuLieuError(f"Tep khong phai JSON UTF-8 hop le: {loi}",
                                 ten_tep=self.duong_dan) from loi
        if not isinstance(tai_lieu, dict) or not isinstance(tai_lieu.get("dataset"), dict):
            raise LoiDuLieuError("Tep JSON-stat 1.x thieu khoi 'dataset'.",
                                 ten_tep=self.duong_dan)
        return self.bung_chieu_json(tai_lieu["dataset"])

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chon muc Tong so, loai dong tong va chuan hoa ten tinh, nam, gia tri so.

        Tham so:
            df: bang dai vua doc tu _doc_tho().

        Tra ve:
            Bang gom ten_tinh_nso, nam va gia tri so, moi tinh moi nam mot dong.

        Ngoai le:
            ThieuCotError: thieu cot dia phuong, nam hoac gia tri.
            DuLieuRongError: khong con dong nao sau khi loc.
            LoiHopNhatKhoaError: mot tinh co hai dong cung nam sau chuan hoa ten.
        """
        ten_tep = self.duong_dan.name
        cot_can = [self._chieu_dia_phuong, self._chieu_nam, "gia_tri", *self._loc_chieu]
        for cot in cot_can:
            if cot not in df.columns:
                raise ThieuCotError("Bang JSON-stat thieu cot can dung.",
                                    ten_tep=self.duong_dan, ten_cot=cot)
        logger.info("%s: bat dau chuan hoa %d dong", ten_tep, len(df))

        # Buoc 1: giu dung nhan can dung o cac chieu phu (vd. Nguon thu = Tong so).
        bang = df
        for chieu, nhan_giu in self._loc_chieu.items():
            so_dong_truoc = len(bang)
            bang = bang[bang[chieu] == nhan_giu]
            logger.info("%s: loc %s = %r, bo %d dong", ten_tep, chieu, nhan_giu,
                        so_dong_truoc - len(bang))

        # Buoc 2: chuan hoa ten tinh, dem so nhan bi sua.
        ten_goc = bang[self._chieu_dia_phuong].astype("string")
        ten_moi = chuan_hoa_ten_tinh(ten_goc, self._quy_tac_ten)
        so_nhan_sua = ten_goc[ten_goc != ten_moi].nunique()
        logger.info("%s: chuan hoa ten tinh, sua %d nhan", ten_tep, so_nhan_sua)

        # Buoc 3: bo dong tong ca nuoc, vung va tinh cu khai bao trong cau hinh.
        nhan_loai_bo = list(self._quy_tac_ten.get("nhan_loai_bo", []))
        la_dong_loai = ten_moi.isin(nhan_loai_bo)
        logger.info("%s: bo %d dong tong/vung/tinh cu (%d nhan)", ten_tep,
                    int(la_dong_loai.sum()), ten_moi[la_dong_loai].nunique())

        # Buoc 4: tach nam 4 chu so tu nhan nhu "So bo 2025".
        nhan_nam = bang[self._chieu_nam].astype("string")
        nam = pd.to_numeric(nhan_nam.str.extract(r"(\d{4})", expand=False),
                            errors="coerce").astype("Int16")
        la_nhan_thuan_so = nhan_nam.str.fullmatch(r"\d{4}").fillna(False).astype(bool)
        so_nhan_nam_sua = nhan_nam[~la_nhan_thuan_so].nunique()
        logger.info("%s: tach nam tu %d nhan khong thuan so", ten_tep, so_nhan_nam_sua)
        if nam.isna().any():
            raise LoiDuLieuError("Co nhan nam khong chua 4 chu so.",
                                 ten_tep=self.duong_dan, ten_cot=self._chieu_nam)

        # Buoc 5: ep so; o rong hoac ".." thanh NaN.
        gia_tri_so = pd.to_numeric(bang["gia_tri"], errors="coerce")
        so_o_khuyet_goc = int(bang["gia_tri"].isna().sum())
        so_o_khong_ep_duoc = int((gia_tri_so.isna() & bang["gia_tri"].notna()).sum())
        logger.info("%s: %d o khuyet goc, %d o khong ep duoc so (vd. '..') thanh NaN",
                    ten_tep, so_o_khuyet_goc, so_o_khong_ep_duoc)

        ket_qua = pd.DataFrame({
            "ten_tinh_nso": ten_moi,
            "nam": nam,
            self._ten_cot_gia_tri: gia_tri_so.astype("float64"),
        })[~la_dong_loai].reset_index(drop=True)

        if ket_qua.empty:
            raise DuLieuRongError("Khong con dong tinh nao sau khi loc.",
                                  ten_tep=self.duong_dan)
        la_trung = ket_qua.duplicated(["ten_tinh_nso", "nam"], keep=False)
        if la_trung.any():
            ten_trung = sorted(ket_qua.loc[la_trung, "ten_tinh_nso"].unique())
            raise LoiHopNhatKhoaError(f"Trung (ten_tinh_nso, nam) sau chuan hoa: {ten_trung}",
                                      ten_tep=self.duong_dan, ten_cot="ten_tinh_nso")
        logger.info("%s: xong, %d dong (%d tinh x %d nam), %d o NaN", ten_tep, len(ket_qua),
                    ket_qua["ten_tinh_nso"].nunique(), ket_qua["nam"].nunique(),
                    int(ket_qua[self._ten_cot_gia_tri].isna().sum()))
        return ket_qua

    def bung_chieu_json(self, khoi: dict[str, object]) -> pd.DataFrame:
        """Bung khoi JSON-stat theo thu tu hang thanh bang dai.

        Mang value xep theo thu tu hang (chieu cuoi doi nhanh nhat), nen tich
        Descartes cac nhan theo dung thu tu dimension.id khop tung phan tu value.

        Tham so:
            khoi: tu dien chua dimension, value va status cua JSON-stat.

        Tra ve:
            Bang dai, moi dong la mot to hop nhan cua cac chieu.

        Ngoai le:
            ThieuCotError: khoi thieu chieu hoac mang gia tri.
            LoiDuLieuError: so phan tu value khong bang tich kich thuoc cac chieu.
        """
        chieu = khoi.get("dimension")
        if not isinstance(chieu, dict) or "id" not in chieu or "size" not in chieu:
            raise ThieuCotError("Khoi JSON-stat thieu dimension.id/size.",
                                ten_tep=self.duong_dan, ten_cot="dimension")
        if "value" not in khoi:
            raise ThieuCotError("Khoi JSON-stat thieu mang value.",
                                ten_tep=self.duong_dan, ten_cot="value")
        if not isinstance(chieu["id"], list) or not isinstance(chieu["size"], list):
            raise LoiDuLieuError(
                "dimension.id va dimension.size phai la danh sach.",
                ten_tep=self.duong_dan,
                ten_cot="dimension",
            )
        ten_cac_chieu: list[str] = list(chieu["id"])
        kich_thuoc_cac_chieu = list(chieu["size"])
        if len(ten_cac_chieu) != len(kich_thuoc_cac_chieu):
            raise LoiDuLieuError(
                f"So chieu dimension.id ({len(ten_cac_chieu)}) khac "
                f"dimension.size ({len(kich_thuoc_cac_chieu)}).",
                ten_tep=self.duong_dan,
                ten_cot="dimension",
            )
        try:
            kich_thuoc_int = [int(k) for k in kich_thuoc_cac_chieu]
        except (ValueError, TypeError) as loi:
            raise LoiDuLieuError(
                f"dimension.size chua gia tri khong hop le: {loi}",
                ten_tep=self.duong_dan,
                ten_cot="dimension",
            ) from loi
        if any(k < 0 for k in kich_thuoc_int):
            raise LoiDuLieuError(
                "dimension.size khong duoc chua gia tri am.",
                ten_tep=self.duong_dan,
                ten_cot="dimension",
            )
        so_o = math.prod(kich_thuoc_int)

        # Nhan moi chieu xep theo vi tri trong category.index.
        nhan_theo_chieu: list[list[str]] = []
        for ten_chieu, kich_thuoc in zip(ten_cac_chieu, kich_thuoc_int):
            thong_tin_chieu = chieu.get(ten_chieu)
            if not isinstance(thong_tin_chieu, dict) or not isinstance(
                thong_tin_chieu.get("category"), dict
            ):
                raise ThieuCotError(
                    f"Khoi JSON-stat thieu dinh nghia chieu '{ten_chieu}'.",
                    ten_tep=self.duong_dan,
                    ten_cot=ten_chieu,
                )
            danh_muc = thong_tin_chieu["category"]
            nhan = danh_muc.get("label", {})
            chi_muc = danh_muc.get("index", list(nhan))
            if isinstance(chi_muc, dict):
                ma_theo_thu_tu = sorted(chi_muc, key=chi_muc.__getitem__)
            else:
                ma_theo_thu_tu = list(chi_muc)
            if len(ma_theo_thu_tu) != kich_thuoc:
                raise LoiDuLieuError(
                    f"Chieu {ten_chieu} co {len(ma_theo_thu_tu)} nhan, size khai {kich_thuoc}.",
                    ten_tep=self.duong_dan,
                )
            nhan_theo_chieu.append([nhan.get(ma, ma) for ma in ma_theo_thu_tu])

        gia_tri = self._mo_rong_mang(khoi["value"], so_o, "value")
        trang_thai = self._mo_rong_mang(khoi.get("status"), so_o, "status")

        luoi = pd.MultiIndex.from_product(nhan_theo_chieu, names=ten_cac_chieu)
        bang = luoi.to_frame(index=False)
        bang["gia_tri"] = pd.Series(gia_tri, dtype="object")
        bang["trang_thai"] = pd.Series(trang_thai, dtype="object")
        logger.info("%s: bung %d chieu %s thanh %d dong", self.duong_dan.name,
                    len(ten_cac_chieu), kich_thuoc_int, len(bang))
        return bang

    def _mo_rong_mang(self, mang: object, so_o: int, ten_khoa: str) -> list[object]:
        """Dua value/status (mang, tu dien thua hoac mot gia tri) ve danh sach du so_o phan tu.

        Tham so:
            mang: gia tri cua khoa value hoac status trong JSON-stat.
            so_o: tich kich thuoc cac chieu.
            ten_khoa: ten khoa, dung trong thong bao loi.

        Tra ve:
            Danh sach so_o phan tu, vi tri thieu la None.

        Ngoai le:
            LoiDuLieuError: mang sai kieu, chi so vuot bien hoac do dai khac so_o.
        """
        if mang is None or isinstance(mang, str):
            return [mang] * so_o
        if isinstance(mang, dict):
            day_du: list[object] = [None] * so_o
            for vi_tri, phan_tu in mang.items():
                try:
                    chi_so = int(vi_tri)
                except (ValueError, TypeError) as loi:
                    raise LoiDuLieuError(
                        f"Chi so '{vi_tri}' trong {ten_khoa} khong phai so nguyen.",
                        ten_tep=self.duong_dan,
                        ten_cot=ten_khoa,
                    ) from loi
                if chi_so < 0 or chi_so >= so_o:
                    raise LoiDuLieuError(
                        f"Chi so {chi_so} trong {ten_khoa} vuot pham vi [0, {so_o}).",
                        ten_tep=self.duong_dan,
                        ten_cot=ten_khoa,
                    )
                day_du[chi_so] = phan_tu
            return day_du
        if not isinstance(mang, (list, tuple)):
            raise LoiDuLieuError(
                f"Khoa {ten_khoa} phai la mang hoac tu dien, nhan {type(mang).__name__}.",
                ten_tep=self.duong_dan,
                ten_cot=ten_khoa,
            )
        danh_sach = list(mang)
        if len(danh_sach) != so_o:
            raise LoiDuLieuError(
                f"Khoa {ten_khoa} co {len(danh_sach)} phan tu, can {so_o}.",
                ten_tep=self.duong_dan, ten_cot=ten_khoa,
            )
        return danh_sach


def bo_dau_ten_cot(nhan: object) -> str:
    """Doi mot nhan tieu de thanh chuoi khong dau, chu thuong, noi bang dau gach duoi.

    Vi du: "Trung hoc pho thong" co dau -> "trung_hoc_pho_thong"; 2019 -> "2019".

    Tham so:
        nhan: nhan o tieu de (chuoi, so hoac NaN).

    Tra ve:
        Chuoi da bo dau; chuoi rong neu nhan trong.

    Ngoai le:
        Khong phat sinh ngoai le.
    """
    if pd.isna(nhan):
        return ""
    chuoi = unicodedata.normalize("NFD", str(nhan).replace("đ", "d").replace("Đ", "D"))
    chuoi = "".join(ky_tu for ky_tu in chuoi if unicodedata.category(ky_tu) != "Mn")
    return re.sub(r"[^0-9a-z]+", "_", chuoi.lower()).strip("_")


class NguonExcelNienGiam(NguonDuLieu):
    """Doc tep Excel nien giam tieu de 2 tang thanh bang phang.

    Tham so:
        duong_dan: duong dan toi tep Excel goc.
        dong_tieu_de: chi so cac dong tieu de tinh tu 0.
        ten_cot_gia_tri: ten cot so lieu dau ra.
        cap_hoc_giu: nhan tang tieu de duoi can giu.
        ten_cot_dia_phuong: ten cot dia phuong dau ra (mac dinh ten_tinh_nso).
        quy_tac_ten: quy tac chuan hoa ten tinh (tuy chon).
        sua_loi_nguon: quy tac sua loi lech dong cua nguon (tuy chon).
        nam_giu: cac nam so lieu duoc giu (tuy chon; bo trong thi giu moi nam).

    Tra ve:
        Khong tra ve gia tri khi khoi tao; goi doc() de nhan bang phang da chuan hoa.

    Ngoai le:
        LoiDuLieuError: khi tep Excel khong hop le hoac sai cau truc tieu de.
    """

    COT_DIA_PHUONG = "dia_phuong"
    # Cot nam sau khi lam phang: "2024_<cap hoc>" hoac "so_bo_2024_<cap hoc>" (nhan "Sơ bộ").
    KHUON_COT_NAM = re.compile(r"^(?:so_bo_)?(?P<nam>\d{4})_(?P<cap_hoc>.+)$")

    def __init__(
        self,
        duong_dan: str | Path,
        dong_tieu_de: list[int],
        ten_cot_gia_tri: str,
        cap_hoc_giu: str,
        ten_cot_dia_phuong: str = "ten_tinh_nso",
        quy_tac_ten: Mapping[str, Any] | None = None,
        sua_loi_nguon: Mapping[str, Any] | None = None,
        nam_giu: Iterable[int] | None = None,
    ) -> None:
        """Khoi tao nguon Excel kem vi tri cac dong tieu de va tham so tu cau_hinh.yaml.

        Tham so:
            duong_dan: duong dan toi tep Excel goc.
            dong_tieu_de: chi so dong tieu de tinh tu 0 (tang tren truoc, tang duoi sau).
            ten_cot_gia_tri: ten cot so lieu dau ra (vd. so_giao_vien_thpt).
            cap_hoc_giu: nhan tang tieu de duoi can giu (vd. "Trung hoc pho thong").
            ten_cot_dia_phuong: ten cot dia phuong dau ra (ten_tinh_nso hoac ten_tinh_34).
            quy_tac_ten: khoi chuan_hoa_ten_tinh (thay_ky_tu, bi_danh, nhan_loai_bo).
            sua_loi_nguon: quy tac sua loi lech dong cua nguon (neu bang co loi).
            nam_giu: cac nam can giu (vd. [2023, 2024] cho bang 63 tinh, [2025] cho bang
                34 tinh) de hai bo bang khong chong nam; None thi giu moi nam co trong tep.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao.
        """
        super().__init__(duong_dan)
        self._dong_tieu_de = list(dong_tieu_de)
        self._ten_cot_gia_tri = ten_cot_gia_tri
        self._cap_hoc_giu = bo_dau_ten_cot(cap_hoc_giu)
        self._ten_cot_dia_phuong = ten_cot_dia_phuong
        self._quy_tac_ten = dict(quy_tac_ten or {})
        self._sua_loi_nguon = dict(sua_loi_nguon or {})
        self._nam_giu = {int(nam) for nam in nam_giu} if nam_giu is not None else None

    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep Excel voi dtype object, giu nguyen gia tri goc.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang tho chua tach tieu de.

        Ngoai le:
            LoiDuLieuError: khong doc duoc tep Excel.
        """
        try:
            bang = pd.read_excel(self.duong_dan, header=None, dtype=object)
        except (ValueError, OSError, zipfile.BadZipFile) as loi:
            raise LoiDuLieuError(f"Khong doc duoc tep Excel: {loi}",
                                 ten_tep=self.duong_dan) from loi
        logger.info("%s: doc %d dong x %d cot", self.duong_dan.name, *bang.shape)
        return bang

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam phang tieu de, loai dong tong va chuan hoa ten tinh, gia tri so.

        Tham so:
            df: bang tho vua doc tu _doc_tho().

        Tra ve:
            Bang gom cot dia phuong, nam va gia tri so, moi tinh moi nam mot dong.

        Ngoai le:
            ThieuCotError: thieu cot dia phuong hoac cot nam cua cap hoc can giu.
            DuLieuRongError: khong con dong tinh nao sau khi loc.
            LoiHopNhatKhoaError: mot tinh co hai dong cung nam sau chuan hoa ten.
        """
        ten_tep = self.duong_dan.name
        bang = self.lam_phang_tieu_de(df)
        if self.COT_DIA_PHUONG not in bang.columns:
            raise ThieuCotError("Bang Excel thieu cot dia phuong.",
                                ten_tep=self.duong_dan, ten_cot=self.COT_DIA_PHUONG)

        # Buoc 1: bo dong trong o cot dia phuong (dong chu thich, dong trang).
        la_dong_trong = bang[self.COT_DIA_PHUONG].isna()
        bang = bang[~la_dong_trong].reset_index(drop=True)
        logger.info("%s: bo %d dong khong co ten dia phuong", ten_tep, int(la_dong_trong.sum()))

        # Buoc 2: giu cac cot "<nam>_<cap hoc>" dung cap hoc khai bao; nho nam cua moi cot.
        # Cot dung cap hoc ma khong doc duoc nam thi canh bao, khong bo im lang.
        nam_theo_cot: dict[str, int] = {}
        cot_khong_ro_nam: list[str] = []
        for ten_cot in bang.columns:
            khop = self.KHUON_COT_NAM.match(ten_cot)
            if khop and khop.group("cap_hoc") == self._cap_hoc_giu:
                nam_theo_cot[ten_cot] = int(khop.group("nam"))
            elif not khop and ten_cot.endswith(self._cap_hoc_giu):
                cot_khong_ro_nam.append(ten_cot)
        if cot_khong_ro_nam:
            logger.warning("%s: bo %d cot dung cap hoc nhung khong doc duoc nam: %s",
                           ten_tep, len(cot_khong_ro_nam), cot_khong_ro_nam)
        nam_theo_cot = self._loc_nam_giu(nam_theo_cot)
        if not nam_theo_cot:
            raise ThieuCotError("Khong co cot nam nao cua cap hoc can giu.",
                                ten_tep=self.duong_dan, ten_cot=self._cap_hoc_giu)
        logger.info("%s: giu %d cot nam %s", ten_tep, len(nam_theo_cot),
                    sorted(nam_theo_cot.values()))

        # Buoc 3: chuan hoa ten tinh.
        ten_goc = bang[self.COT_DIA_PHUONG].astype("string")
        ten_moi = chuan_hoa_ten_tinh(ten_goc, self._quy_tac_ten, self._ten_cot_dia_phuong)
        logger.info("%s: chuan hoa ten tinh, sua %d nhan", ten_tep,
                    ten_goc[ten_goc != ten_moi].nunique())

        # Buoc 4: ep so; o ".." thanh NaN.
        gia_tri_goc = bang[list(nam_theo_cot)]
        gia_tri_so = gia_tri_goc.apply(pd.to_numeric, errors="coerce").astype("float64")
        la_khong_ep_duoc = gia_tri_so.isna() & gia_tri_goc.notna()

        # Buoc 5: sua loi lech dong cua nguon (chi voi bang co khai bao) tren dong theo thu tu tep.
        if self._sua_loi_nguon:
            gia_tri_so = self._sua_loi_lech_dong(ten_moi, gia_tri_so)

        # Buoc 6: bo dong tong ca nuoc, vung va tinh cu.
        la_dong_loai = ten_moi.isin(list(self._quy_tac_ten.get("nhan_loai_bo", [])))
        logger.info("%s: bo %d dong tong/vung/tinh cu", ten_tep, int(la_dong_loai.sum()))
        logger.info("%s: %d o '..' thanh NaN o cac dong tinh", ten_tep,
                    int(la_khong_ep_duoc[~la_dong_loai].sum().sum()))

        # Buoc 7: chuyen bang rong (moi nam mot cot) thanh bang dai (moi tinh-nam mot dong).
        bang_rong = gia_tri_so[~la_dong_loai].rename(columns=nam_theo_cot)
        bang_rong.insert(0, self._ten_cot_dia_phuong, ten_moi[~la_dong_loai])
        ket_qua = bang_rong.melt(id_vars=self._ten_cot_dia_phuong, var_name="nam",
                                 value_name=self._ten_cot_gia_tri)
        ket_qua["nam"] = ket_qua["nam"].astype("Int16")

        if ket_qua.empty:
            raise DuLieuRongError("Khong con dong tinh nao sau khi loc.",
                                  ten_tep=self.duong_dan)
        la_trung = ket_qua.duplicated([self._ten_cot_dia_phuong, "nam"], keep=False)
        if la_trung.any():
            ten_trung = sorted(ket_qua.loc[la_trung, self._ten_cot_dia_phuong].unique())
            raise LoiHopNhatKhoaError(f"Trung (dia phuong, nam) sau chuan hoa: {ten_trung}",
                                      ten_tep=self.duong_dan,
                                      ten_cot=self._ten_cot_dia_phuong)
        logger.info("%s: xong, %d dong (%d tinh x %d nam), %d o NaN", ten_tep, len(ket_qua),
                    ket_qua[self._ten_cot_dia_phuong].nunique(), ket_qua["nam"].nunique(),
                    int(ket_qua[self._ten_cot_gia_tri].isna().sum()))
        return ket_qua

    def lam_phang_tieu_de(self, df: pd.DataFrame) -> pd.DataFrame:
        """Dien nhan tang tren va noi cac tang tieu de thanh ten cot phang.

        Tang tren (nam) chi ghi o cot dau cua nhom nen duoc dien tiep sang phai (ffill).
        Moi cot ten la "<nam>_<cap_hoc>" khong dau; cot khong co nhan la cot dia phuong.

        Tham so:
            df: bang tho con chua cac dong tieu de.

        Tra ve:
            Bang moi co mot tang tieu de khong dau, chi gom cac dong so lieu.

        Ngoai le:
            ThieuCotError: tieu de khong du so tang khai bao trong cau hinh.
            LoiDuLieuError: hai cot trung ten sau khi lam phang.
        """
        if not self._dong_tieu_de or max(self._dong_tieu_de) >= len(df):
            raise ThieuCotError("Bang khong du dong tieu de khai bao trong cau hinh.",
                                ten_tep=self.duong_dan, ten_cot="dong_tieu_de")
        tang_tren = df.iloc[self._dong_tieu_de[:-1]].ffill(axis=1)
        tang_duoi = df.iloc[[self._dong_tieu_de[-1]]]
        cac_tang = pd.concat([tang_tren, tang_duoi])

        ten_cot_phang: list[str] = []
        for vi_tri_cot in range(df.shape[1]):
            cac_phan = [bo_dau_ten_cot(nhan) for nhan in cac_tang.iloc[:, vi_tri_cot]]
            ten = "_".join(phan for phan in cac_phan if phan)
            ten_cot_phang.append(ten or self.COT_DIA_PHUONG)
        if len(set(ten_cot_phang)) != len(ten_cot_phang):
            raise LoiDuLieuError("Hai cot trung ten sau khi lam phang tieu de.",
                                 ten_tep=self.duong_dan)

        than_bang = df.iloc[max(self._dong_tieu_de) + 1:].reset_index(drop=True)
        than_bang.columns = ten_cot_phang
        logger.info("%s: lam phang %d tang tieu de thanh %d cot", self.duong_dan.name,
                    len(self._dong_tieu_de), len(ten_cot_phang))
        return than_bang

    def _loc_nam_giu(self, nam_theo_cot: dict[str, int]) -> dict[str, int]:
        """Chi giu cac cot co nam nam trong nam_giu (YAML), ghi log nam bi bo va nam thieu.

        Bang 63 tinh va bang 34 tinh khai bao nam_giu khac nhau de khong chong nam: neu
        NSO them cot so bo vao bang 63 tinh, nam do bi bo o day thay vi lam lap khoa ghep.

        Tham so:
            nam_theo_cot: ten cot -> nam, cac cot dung cap hoc can giu.

        Tra ve:
            Tu dien da loc; giu nguyen neu khong khai bao nam_giu.

        Ngoai le:
            Khong phat sinh ngoai le; truong hop thieu nam chi ghi canh bao.
        """
        if self._nam_giu is None:
            return nam_theo_cot
        ten_tep = self.duong_dan.name
        da_loc = {cot: nam for cot, nam in nam_theo_cot.items() if nam in self._nam_giu}
        nam_bo = sorted(set(nam_theo_cot.values()) - set(da_loc.values()))
        nam_thieu = sorted(self._nam_giu - set(da_loc.values()))
        logger.info("%s: nam_giu %s, bo %d nam ngoai danh sach %s", ten_tep,
                    sorted(self._nam_giu), len(nam_bo), nam_bo)
        if nam_thieu:
            logger.warning("%s: tep khong co nam %s trong nam_giu", ten_tep, nam_thieu)
        return da_loc

    def _sua_loi_lech_dong(self, ten: pd.Series, gia_tri: pd.DataFrame) -> pd.DataFrame:
        """Sua loi nguon so lieu lech len mot dong theo khoi sua_loi_nguon.

        Voi moi cot nam: neu dong vung da co so (NSO da sua bang) thi chi kiem tong 5 tinh;
        neu dong vung trong thi lay tong vung o dong_chua_tong_vung, doi so cac tinh len tu
        dong lien duoi, suy tinh con lai bang phan du. Sai dieu kien thi de NaN va canh bao.

        Tham so:
            ten: ten dia phuong da chuan hoa, theo dung thu tu dong trong tep.
            gia_tri: bang so cung chi so voi ten, moi cot mot nam.

        Tra ve:
            Bang so da sua (ban sao, khong doi dau vao).

        Ngoai le:
            Khong phat sinh ngoai le; truong hop khong sua duoc chi ghi canh bao.
        """
        quy_tac = self._sua_loi_nguon
        vi_tri = {str(nhan): so_thu_tu for so_thu_tu, nhan in enumerate(ten)}
        dong_vung = quy_tac["dong_vung"]
        tinh_trong_vung = list(quy_tac["tinh_trong_vung"])
        tinh_suy = quy_tac["tinh_suy_theo_phan_du"]
        tinh_dong_duoi = list(quy_tac["tinh_nhan_so_dong_duoi"])
        can_co = [dong_vung, quy_tac["dong_chua_tong_vung"], *tinh_trong_vung, *tinh_dong_duoi]
        thieu = [nhan for nhan in can_co if nhan not in vi_tri]
        if thieu:
            logger.warning("%s: khong ap dung sua_loi_nguon, thieu dong %s",
                           self.duong_dan.name, thieu)
            return gia_tri
        o_dong_cuoi = [tinh for tinh in tinh_dong_duoi if vi_tri[tinh] + 1 >= len(gia_tri)]
        if o_dong_cuoi:
            logger.warning("%s: khong ap dung sua_loi_nguon, %s nam o dong cuoi bang",
                           self.duong_dan.name, o_dong_cuoi)
            return gia_tri

        da_sua = gia_tri.copy()
        dong_can_dat_nan = [vi_tri[nhan] for nhan in [dong_vung, *tinh_trong_vung]]
        for so_cot, ten_cot in enumerate(gia_tri.columns):
            cot_goc = gia_tri[ten_cot].to_numpy()
            so_vung = cot_goc[vi_tri[dong_vung]]
            if not pd.isna(so_vung):
                tong_5_tinh = sum(cot_goc[vi_tri[tinh]] for tinh in tinh_trong_vung)
                if math.isclose(tong_5_tinh, so_vung):
                    logger.info("%s, %s: dong vung da co so va khop tong, khong can sua",
                                self.duong_dan.name, ten_cot)
                else:
                    da_sua.iloc[dong_can_dat_nan, so_cot] = float("nan")
                    logger.warning("%s, %s: tong %d tinh lech dong vung, de NaN",
                                   self.duong_dan.name, ten_cot, len(tinh_trong_vung))
                continue

            tong_vung = cot_goc[vi_tri[quy_tac["dong_chua_tong_vung"]]]
            for tinh in tinh_dong_duoi:
                da_sua.iat[vi_tri[tinh], so_cot] = cot_goc[vi_tri[tinh] + 1]
            tong_tinh_da_biet = sum(da_sua.iat[vi_tri[tinh], so_cot]
                                    for tinh in tinh_trong_vung if tinh != tinh_suy)
            phan_du = tong_vung - tong_tinh_da_biet
            if pd.isna(phan_du) or phan_du <= 0:
                da_sua.iloc[dong_can_dat_nan, so_cot] = float("nan")
                logger.warning("%s, %s: phan du %s khong hop le, de NaN cho vung %s",
                               self.duong_dan.name, ten_cot, phan_du, dong_vung)
                continue
            da_sua.iat[vi_tri[tinh_suy], so_cot] = phan_du
            da_sua.iat[vi_tri[dong_vung], so_cot] = tong_vung
            so_o_thay = len(tinh_dong_duoi) + 1
            logger.info("%s, %s: sua_loi_nguon thay %d o tinh (%s = %s suy theo phan du), "
                        "dien tong vung %s = %s", self.duong_dan.name, ten_cot, so_o_thay,
                        tinh_suy, phan_du, dong_vung, tong_vung)
        return da_sua


class NguonExcelSpid(NguonDuLieu):
    """Doc sheet so lieu cua SPID hoac MPM va giu cac chi so can dung.

    Tham so:
        duong_dan: duong dan toi tep Excel goc.
        sheet: ten sheet chua so lieu.
        cot_chi_so: anh xa ma chi so World Bank sang ten cot dau ra.
        loc_dong: dieu kien loc dong theo cot va gia tri.
        ma_vung_theo_geo_code: anh xa geo_code sang ma_vung_6.
        cot_vung: ten cot chua geo_code.
        cot_nam: ten cot nam khao sat.
        nam_chon: "moi_nhat" hoac nam cu the (mac dinh "moi_nhat").
        tu_dien: thong tin sheet Dictionary de doi chieu chi so (tuy chon).

    Tra ve:
        Khong tra ve gia tri khi khoi tao; goi doc() de nhan bang chi so theo vung.

    Ngoai le:
        LoiDuLieuError: khi tep Excel thieu sheet hoac thieu cot dinh danh.
    """

    def __init__(
        self,
        duong_dan: str | Path,
        sheet: str,
        cot_chi_so: Mapping[str, str],
        loc_dong: Mapping[str, Any],
        ma_vung_theo_geo_code: Mapping[str, str],
        cot_vung: str,
        cot_nam: str,
        nam_chon: int | str = "moi_nhat",
        tu_dien: Mapping[str, str] | None = None,
    ) -> None:
        """Khoi tao nguon World Bank kem ten sheet, bo loc va cot chi so tu cau_hinh.yaml.

        Tham so:
            duong_dan: duong dan toi tep Excel goc.
            sheet: ten sheet chua so lieu.
            cot_chi_so: ma chi so World Bank -> ten cot dau ra (vd. mdpoor_i1 -> ...).
            loc_dong: cot va gia tri can giu (vd. {"code": "VNM", "data": "ALL"}).
            ma_vung_theo_geo_code: geo_code -> ma_vung_6.
            cot_vung: ten cot chua geo_code.
            cot_nam: ten cot nam khao sat.
            nam_chon: "moi_nhat" hoac mot nam cu the.
            tu_dien: {sheet, cot_ma, cot_ten} cua sheet Dictionary de doi chieu chi so.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao.
        """
        super().__init__(duong_dan)
        self._sheet = sheet
        self._cot_chi_so = dict(cot_chi_so)
        self._loc_dong = dict(loc_dong)
        self._ma_vung_theo_geo_code = dict(ma_vung_theo_geo_code)
        self._cot_vung = cot_vung
        self._cot_nam = cot_nam
        self._nam_chon = nam_chon
        self._tu_dien = dict(tu_dien or {})

    def _doc_tho(self) -> pd.DataFrame:
        """Doc sheet so lieu voi dtype object, giu nguyen gia tri goc.

        Neu co khai bao tu_dien thi doi chieu ma chi so voi sheet Dictionary trong cung
        lan mo tep.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang tho cua moi quoc gia, nam va phan to.

        Ngoai le:
            LoiDuLieuError: khong doc duoc tep hoac khong co sheet.
            ThieuCotError: chi so khong co trong sheet Dictionary.
        """
        try:
            with pd.ExcelFile(self.duong_dan) as tep_excel:
                bang = pd.read_excel(tep_excel, sheet_name=self._sheet, dtype=object)
                if self._tu_dien:
                    tu_dien = pd.read_excel(tep_excel, sheet_name=self._tu_dien["sheet"],
                                            dtype=object)
                    self._doi_chieu_tu_dien(tu_dien)
        except (ValueError, OSError, zipfile.BadZipFile) as loi:
            raise LoiDuLieuError(f"Khong doc duoc tep/sheet Excel: {loi}",
                                 ten_tep=self.duong_dan) from loi
        logger.info("%s: doc sheet %s, %d dong x %d cot", self.duong_dan.name, self._sheet,
                    *bang.shape)
        return bang

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Loc Viet Nam, phan to chung, ky moi nhat va gan ma vung.

        Tham so:
            df: bang tho vua doc tu _doc_tho().

        Tra ve:
            Bang gom ma_vung_6, nam_so_lieu va cac chi so, moi vung mot dong.

        Ngoai le:
            ThieuCotError: thieu cot dinh danh hoac cot chi so.
            DuLieuRongError: khong con dong nao sau khi loc.
            LoiHopNhatKhoaError: mot vung co nhieu dong trong ky da chon.
        """
        ten_tep = self.duong_dan.name
        cot_can = [*self._loc_dong, self._cot_vung, self._cot_nam, *self._cot_chi_so]
        for cot in cot_can:
            if cot not in df.columns:
                raise ThieuCotError("Bang World Bank thieu cot can dung.",
                                    ten_tep=self.duong_dan, ten_cot=cot)

        # Buoc 1: giu quoc gia va phan to chung theo loc_dong.
        bang = df
        for cot, gia_tri_giu in self._loc_dong.items():
            so_dong_truoc = len(bang)
            bang = bang[bang[cot] == gia_tri_giu]
            logger.info("%s: loc %s = %r, con %d/%d dong", ten_tep, cot, gia_tri_giu,
                        len(bang), so_dong_truoc)
        if bang.empty:
            raise DuLieuRongError("Khong con dong nao sau khi loc.", ten_tep=self.duong_dan)

        # Buoc 2: chon ky khao sat.
        nam = pd.to_numeric(bang[self._cot_nam], errors="coerce")
        cac_nam = sorted(nam.dropna().astype(int).unique().tolist())
        if not cac_nam:
            raise DuLieuRongError(f"Cot {self._cot_nam} khong con nam hop le sau khi loc.",
                                  ten_tep=self.duong_dan)
        if self._nam_chon == "moi_nhat":
            nam_dung = max(cac_nam)
        elif isinstance(self._nam_chon, bool):
            raise LoiCauHinhError(
                f"Tham so nam_chon khong hop le: {self._nam_chon!r}.",
                ten_tep=self.duong_dan,
                ten_cot=self._cot_nam,
            )
        else:
            try:
                nam_dung = int(self._nam_chon)
            except (ValueError, TypeError) as loi:
                raise LoiCauHinhError(
                    f"Tham so nam_chon khong hop le: {self._nam_chon!r}.",
                    ten_tep=self.duong_dan,
                    ten_cot=self._cot_nam,
                ) from loi
        bang = bang[nam == nam_dung]
        logger.info("%s: cac ky co %s, chon %d (%d dong)", ten_tep, cac_nam, nam_dung,
                    len(bang))
        if bang.empty:
            raise DuLieuRongError(f"Khong co so lieu nam {nam_dung}.", ten_tep=self.duong_dan)

        # Buoc 3: gan ma_vung_6 tu geo_code; geo_code la thi canh bao va bo.
        ma_vung = bang[self._cot_vung].map(self._ma_vung_theo_geo_code)
        geo_code_la = sorted(bang.loc[ma_vung.isna(), self._cot_vung].astype(str).unique())
        if geo_code_la:
            logger.warning("%s: %d geo_code khong co trong bang ma vung, bo qua: %s",
                           ten_tep, len(geo_code_la), geo_code_la)

        # Buoc 4: ep so cac chi so va doi ten theo cau hinh.
        ket_qua = pd.DataFrame({"ma_vung_6": ma_vung.astype("string")})
        ket_qua["nam_so_lieu"] = pd.Series(nam_dung, index=bang.index, dtype="Int16")
        for ma_chi_so, ten_cot in self._cot_chi_so.items():
            ket_qua[ten_cot] = pd.to_numeric(bang[ma_chi_so], errors="coerce").astype("float64")
        ket_qua = ket_qua[ma_vung.notna()].reset_index(drop=True)

        if ket_qua.empty:
            raise DuLieuRongError("Khong vung nao khop bang ma vung.", ten_tep=self.duong_dan)
        vung_lap = ket_qua.loc[ket_qua["ma_vung_6"].duplicated(), "ma_vung_6"]
        if not vung_lap.empty:
            raise LoiHopNhatKhoaError(f"Vung co nhieu dong trong ky {nam_dung}: "
                                      f"{sorted(vung_lap.unique())}",
                                      ten_tep=self.duong_dan, ten_cot="ma_vung_6")
        so_o_nan = int(ket_qua[list(self._cot_chi_so.values())].isna().sum().sum())
        logger.info("%s: xong, %d vung, %d chi so, %d o NaN", ten_tep, len(ket_qua),
                    len(self._cot_chi_so), so_o_nan)
        return ket_qua

    def _doi_chieu_tu_dien(self, tu_dien: pd.DataFrame) -> None:
        """Kiem tra moi ma chi so can dung co trong sheet Dictionary va ghi log ten day du.

        Tham so:
            tu_dien: bang sheet Dictionary cua tep World Bank.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            ThieuCotError: sheet Dictionary thieu cot ma/ten hoac thieu ma chi so.
        """
        cot_ma, cot_ten = self._tu_dien["cot_ma"], self._tu_dien["cot_ten"]
        for cot in (cot_ma, cot_ten):
            if cot not in tu_dien.columns:
                raise ThieuCotError("Sheet tu dien thieu cot.", ten_tep=self.duong_dan,
                                    ten_cot=cot)
        ten_theo_ma = dict(zip(tu_dien[cot_ma], tu_dien[cot_ten]))
        for ma_chi_so in self._cot_chi_so:
            if ma_chi_so not in ten_theo_ma:
                raise ThieuCotError("Chi so khong co trong sheet tu dien.",
                                    ten_tep=self.duong_dan, ten_cot=ma_chi_so)
            logger.info("%s: chi so %s = %s", self.duong_dan.name, ma_chi_so,
                        ten_theo_ma[ma_chi_so])


class NguonVanBanHanhChinh(NguonDuLieu):
    """Trich bang quy chieu 63 tinh cu, 34 tinh moi va 6 vung bang Regex.

    Tham so:
        duong_dan: duong dan toi tep van ban quy chieu sap nhap tinh.

    Tra ve:
        Khong tra ve gia tri khi khoi tao; goi doc() de nhan bang quy chieu.

    Ngoai le:
        LoiDuLieuError: khi tep khong phai UTF-8 hoac khong co dong hop le.
        LoiHopNhatKhoaError: khi khoa ma_thi_63, ten_tinh_nso hoac ma_tinh_34 mau thuan.
    """

    KHUON_DONG = re.compile(
        r"^(?P<ma_thi_63>\d{2}) \| (?P<ten_tinh_nso>[^|]+) \| (?P<ma_tinh_34>\d{2})"
        r" \| (?P<ten_tinh_34>[^|]+) \| (?P<ma_vung_6>[A-Z_]+)$"
    )

    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep van ban UTF-8 thanh bang moi dong mot chuoi.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang hai cot so_dong (dem tu 1) va noi_dung; dong trang bi bo.

        Ngoai le:
            LoiDuLieuError: tep khong phai UTF-8.
        """
        try:
            van_ban = self.duong_dan.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as loi:
            raise LoiDuLieuError(f"Tep van ban khong phai UTF-8: {loi}",
                                 ten_tep=self.duong_dan) from loi
        cac_dong = van_ban.splitlines()
        bang = pd.DataFrame({
            "so_dong": range(1, len(cac_dong) + 1),
            "noi_dung": pd.Series(cac_dong, dtype="string").str.strip(),
        })
        la_dong_trang = bang["noi_dung"] == ""
        logger.info("%s: doc %d dong, bo %d dong trang", self.duong_dan.name, len(bang),
                    int(la_dong_trang.sum()))
        return bang[~la_dong_trang].reset_index(drop=True)

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tach tung dong theo KHUON_DONG va kiem tra tinh duy nhat cua khoa.

        Tham so:
            df: bang vua doc tu _doc_tho().

        Tra ve:
            Bang quy chieu ma_thi_63, ten_tinh_nso, ma_tinh_34, ten_tinh_34, ma_vung_6,
            moi tinh cu mot dong.

        Ngoai le:
            ThieuCotError: thieu cot noi_dung.
            LoiDuLieuError: khong dong nao khop khuon.
            LoiHopNhatKhoaError: ma_thi_63 hoac ten_tinh_nso bi lap, hoac mot tinh moi
                co hai ten hay hai vung.
        """
        ten_tep = self.duong_dan.name
        for cot in ("so_dong", "noi_dung"):
            if cot not in df.columns:
                raise ThieuCotError("Bang van ban thieu cot can dung.",
                                    ten_tep=self.duong_dan, ten_cot=cot)

        # Buoc 1: tach 5 truong bang nhom co ten cua KHUON_DONG; dong sai khuon ra toan NaN.
        cac_truong = df["noi_dung"].str.extract(self.KHUON_DONG)
        la_sai_khuon = cac_truong.isna().all(axis=1)
        so_dong_sai = df.loc[la_sai_khuon, "so_dong"].tolist()
        if so_dong_sai:
            logger.warning("%s: %d dong sai khuon, bo qua (dong so %s)", ten_tep,
                           len(so_dong_sai), so_dong_sai)
        quy_chieu = cac_truong[~la_sai_khuon].reset_index(drop=True)
        if quy_chieu.empty:
            raise LoiDuLieuError("Khong dong nao khop KHUON_DONG.", ten_tep=self.duong_dan)
        for cot in quy_chieu.columns:
            quy_chieu[cot] = quy_chieu[cot].astype("string").str.strip()

        # Buoc 2: moi tinh cu chi xuat hien mot lan (khoa ghep ben phai phai duy nhat).
        for cot_khoa in ("ma_thi_63", "ten_tinh_nso"):
            gia_tri_lap = quy_chieu.loc[quy_chieu[cot_khoa].duplicated(), cot_khoa]
            if not gia_tri_lap.empty:
                raise LoiHopNhatKhoaError(f"Khoa bi lap: {sorted(gia_tri_lap.unique())}",
                                          ten_tep=self.duong_dan, ten_cot=cot_khoa)

        # Buoc 3: moi tinh moi chi co mot ten va mot vung.
        so_gia_tri = quy_chieu.groupby("ma_tinh_34")[["ten_tinh_34", "ma_vung_6"]].nunique()
        tinh_mau_thuan = so_gia_tri[(so_gia_tri > 1).any(axis=1)].index.tolist()
        if tinh_mau_thuan:
            raise LoiHopNhatKhoaError(
                f"Tinh moi co nhieu ten hoac nhieu vung: {tinh_mau_thuan}",
                ten_tep=self.duong_dan, ten_cot="ma_tinh_34",
            )

        logger.info("%s: xong, %d tinh cu -> %d tinh moi -> %d vung", ten_tep,
                    len(quy_chieu), quy_chieu["ma_tinh_34"].nunique(),
                    quy_chieu["ma_vung_6"].nunique())
        return quy_chieu


class BoHopNhat:
    """Quy diem thi va chi tieu tinh ve 34 tinh roi ghep cac nguon thanh mot bang.

    Tham so:
        cau_hinh: doi tuong CauHinh cua du an.
        cac_nguon: tu dien ten nguon va doi tuong NguonDuLieu tuong ung.

    Tra ve:
        Khong tra ve gia tri khi khoi tao; goi hop_nhat() de ghep thanh bang 29 cot.

    Ngoai le:
        LoiCauHinhError: khi hai nguon cung lop tro toi cung mot tep vat ly.
        LoiHopNhatKhoaError: khi khoa ghep bi trung lap hoac so dong thay doi.
    """

    def __init__(self, cau_hinh: CauHinh, cac_nguon: Mapping[str, NguonDuLieu]) -> None:
        """Khoi tao bo hop nhat tu cau hinh va cac nguon da tao.

        Tham so:
            cau_hinh: doi tuong cau hinh cua du an.
            cac_nguon: tu dien ten nguon va doi tuong nguon tuong ung.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            LoiCauHinhError: hai nguon cung lop tro toi cung mot tep (so bang ==).
        """
        # NguonDuLieu co __eq__ nhung khong co __hash__ nen so tung cap tren danh sach,
        # khong dua vao set. Hai nguon bang nhau = cung lop va cung tep da resolve.
        danh_sach = list(cac_nguon.items())
        for vi_tri, (ten, nguon) in enumerate(danh_sach):
            for ten_khac, nguon_khac in danh_sach[vi_tri + 1:]:
                if nguon == nguon_khac:
                    raise LoiCauHinhError(
                        f"Nguon {ten} va {ten_khac} cung tro toi mot tep: {nguon!r}")
        self._cau_hinh = cau_hinh
        self._cac_nguon = dict(cac_nguon)

    # Lop nguon diem thi theo he chuong trinh ghi trong du_lieu_diem_thi cua YAML.
    LOP_DIEM_THI_THEO_HE: dict[str, type[NguonDiemThiCsv]] = {
        "CT2006": NguonDiemThiCt2006,
        "CT2018": NguonDiemThiCt2018,
    }
    # Gia tri dac biet cua hop_nhat.trong_so: dem tu bang diem thi, khong co trong bang NSO.
    COT_SO_THI_SINH = "so_thi_sinh"

    @classmethod
    def nap_tu_duong_dan(cls, duong_dan: str | Path) -> pd.DataFrame:
        """Nap va hop nhat cac nguon, hoac doc mot tep bang le cung luoc do.

        Tham so:
            duong_dan: tep cau hinh YAML, thu muc du an hoac tep bang le.

        Tra ve:
            Bang du lieu theo hop dong luoc do chung.

        Ngoai le:
            LoiDuLieuError: duong dan khong ton tai, khong duoc ho tro hoac tep bang le hong.
            DuLieuRongError: tep bang le rong 0 byte hoac khong co dong nao.
        """
        duong_dan = Path(duong_dan)
        if not duong_dan.exists():
            raise LoiDuLieuError("Duong dan nap_du_lieu khong ton tai", ten_tep=duong_dan)

        # Thu muc: tim tep cau hinh ben trong (cau_hinh.yaml uu tien, hoac dung 1 tep cau_hinh*).
        if duong_dan.is_dir():
            cac_tep = sorted(duong_dan.glob("cau_hinh*.yaml"))
            tep_mac_dinh = duong_dan / "cau_hinh.yaml"
            if tep_mac_dinh in cac_tep:
                duong_dan = tep_mac_dinh
            elif len(cac_tep) == 1:
                duong_dan = cac_tep[0]
            else:
                raise LoiDuLieuError(f"Thu muc can dung 1 tep cau_hinh*.yaml, co {len(cac_tep)}",
                                     ten_tep=duong_dan)

        duoi_tep = duong_dan.suffix.lower()
        if duoi_tep in (".yaml", ".yml"):
            logger.info("nap_du_lieu: hop nhat cac nguon theo %s", duong_dan.name)
            return cls.tu_cau_hinh(CauHinh.tu_yaml(duong_dan)).hop_nhat()
        if duoi_tep not in (".csv", ".parquet"):
            raise LoiDuLieuError(f"Khong ho tro duoi tep {duoi_tep}", ten_tep=duong_dan)
        # Tep hong: doi loi cua pandas/pyarrow sang cay LoiDuLieuError, giu loi goc o "from".
        try:
            if duoi_tep == ".parquet":
                bang = pd.read_parquet(duong_dan)
            else:
                # Cot ma giu dang chuoi de khong mat so 0 dau (sbd "01000001", ma_tinh "01").
                bang = pd.read_csv(duong_dan, dtype={cot: "string" for cot in COT_MA_GIU_CHUOI})
        except pd.errors.EmptyDataError as loi:
            raise DuLieuRongError("Tep bang le rong, khong co cot nao", ten_tep=duong_dan) from loi
        except _LOI_DOC_CSV as loi:
            raise LoiDuLieuError(f"Khong doc duoc tep bang le: {loi}", ten_tep=duong_dan) from loi
        if duoi_tep == ".csv":
            bang = _ep_ngay_thi_bang_le(bang)
        if bang.empty:
            raise DuLieuRongError("Tep bang le khong co dong nao", ten_tep=duong_dan)
        logger.info("nap_du_lieu: doc bang le %s: %d dong x %d cot", duong_dan.name, len(bang),
                    bang.shape[1])
        return bang

    @classmethod
    def tu_cau_hinh(cls, cau_hinh: CauHinh) -> "BoHopNhat":
        """Tao du cac doi tuong nguon tu cau hinh roi khoi tao BoHopNhat.

        Moi khoi YAML sinh mot nguon: du_lieu_diem_thi (moi ky thi), nguon_nso.json_stat,
        cac bang Excel co cot gia tri nam trong hop_nhat.cot_ty_le, nguon_world_bank co
        dung_trong_nap: true va nguon_van_ban.nghi_quyet.

        Tham so:
            cau_hinh: doi tuong cau hinh da kiem hop le.

        Tra ve:
            BoHopNhat chua cac nguon, khoa la ten khoi YAML (vd. "json_stat.thu_nhap").

        Ngoai le:
            LoiCauHinhError: thieu khoi/khoa con bat buoc hoac he chuong trinh khong ho tro.
        """
        try:
            cac_nguon = cls._tao_cac_nguon(cau_hinh)
        except (KeyError, TypeError) as loi:  # khoi YAML thieu khoa con hoac sai kieu
            raise LoiCauHinhError(f"Cau hinh thieu khoa hoac sai kieu khoi: {loi!r}") from loi
        logger.info("tu_cau_hinh: tao %d nguon: %s", len(cac_nguon), list(cac_nguon))
        return cls(cau_hinh, cac_nguon)

    @classmethod
    def _tao_cac_nguon(cls, cau_hinh: CauHinh) -> dict[str, NguonDuLieu]:
        """Tao tung doi tuong nguon theo cac khoi YAML (than cua tu_cau_hinh)."""
        cac_nguon: dict[str, NguonDuLieu] = {}

        # 1. Diem thi: chon lop con theo he chuong trinh, lich thi dung chung.
        tep_lich = cau_hinh.giai_duong_dan(cau_hinh.lay("lich_ky_thi")["duong_dan"])
        for ma_ky, khoi in cau_hinh.lay("du_lieu_diem_thi").items():
            lop_nguon = cls.LOP_DIEM_THI_THEO_HE.get(khoi["he_chuong_trinh"])
            if lop_nguon is None:
                raise LoiCauHinhError(
                    f"He chuong trinh {khoi['he_chuong_trinh']} cua ky {ma_ky} khong ho tro")
            cac_nguon[f"diem_thi.{ma_ky}"] = lop_nguon(
                cau_hinh.giai_duong_dan(khoi["duong_dan"]), str(ma_ky), tep_lich)

        # 2. NSO JSON-stat (thu nhap, dan so) va Excel HS/GV (63 tinh va 34 tinh neu co).
        nso = cls._lay_khoi(cau_hinh, "nguon_nso")
        quy_tac_ten = nso.get("chuan_hoa_ten_tinh")
        for ten, khoi in nso.get("json_stat", {}).items():
            cac_nguon[f"json_stat.{ten}"] = NguonJsonStatNso(
                cau_hinh.giai_duong_dan(khoi["duong_dan"]), khoi["chieu_dia_phuong"],
                khoi["chieu_nam"], khoi["ten_cot_gia_tri"], loc_chieu=khoi.get("loc_chieu"),
                quy_tac_ten=quy_tac_ten)
        cot_ty_le = cls._lay_khoi(cau_hinh, "hop_nhat").get("cot_ty_le")
        if not cot_ty_le:                     # thieu khoa -> bao loi, khong bo qua HS/GV im lang
            raise LoiCauHinhError("Cau hinh thieu khoa hop_nhat.cot_ty_le")
        cot_can_cho_ty_le = {cot for cap in cot_ty_le.values() for cot in cap}
        for ten_khoi in ("excel_nien_giam", "excel_nien_giam_34tinh"):
            for ten, khoi in nso.get(ten_khoi, {}).items():
                if khoi["ten_cot_gia_tri"] not in cot_can_cho_ty_le:
                    continue                  # truong, lop: chi de doi chieu, khong vao df
                cac_nguon[f"{ten_khoi}.{ten}"] = NguonExcelNienGiam(
                    cau_hinh.giai_duong_dan(khoi["duong_dan"]), khoi["dong_tieu_de"],
                    khoi["ten_cot_gia_tri"], nso["cap_hoc_giu"],
                    ten_cot_dia_phuong=khoi.get("ten_cot_dia_phuong", "ten_tinh_nso"),
                    quy_tac_ten=quy_tac_ten, sua_loi_nguon=khoi.get("sua_loi_nguon"),
                    nam_giu=khoi.get("nam_giu"))

        # 3. World Bank: chi cac bo dung_trong_nap: true (MPM; SPID chua chot).
        world_bank = cls._lay_khoi(cau_hinh, "nguon_world_bank")
        for ten, khoi in world_bank.items():
            if not isinstance(khoi, Mapping) or not khoi.get("dung_trong_nap", False):
                continue
            cac_nguon[f"world_bank.{ten}"] = NguonExcelSpid(
                cau_hinh.giai_duong_dan(khoi["duong_dan"]), khoi["sheet"], khoi["cot_chi_so"],
                khoi["loc_dong"], world_bank["ma_vung_theo_geo_code"], khoi["cot_vung"],
                khoi["cot_nam"], nam_chon=khoi.get("nam_chon", "moi_nhat"),
                tu_dien=khoi.get("tu_dien"))

        # 4. Bang quy chieu 63 -> 34 tinh -> 6 vung.
        nghi_quyet = cls._lay_khoi(cau_hinh, "nguon_van_ban")["nghi_quyet"]
        cac_nguon["van_ban.nghi_quyet"] = NguonVanBanHanhChinh(
            cau_hinh.giai_duong_dan(nghi_quyet["duong_dan"]))
        return cac_nguon

    def hop_nhat(self) -> pd.DataFrame:
        """Doc moi nguon, quy ve 34 tinh va ghep theo khoa co nam.

        Thu tu: diem thi -> gan tinh moi/vung -> thu nhap, dan so (nam kinh te) ->
        ty le HS/GV (moc 30/9 nam truoc) -> chi so World Bank theo vung. Moi lan ghep la
        ghep trai m:1 va kiem so dong khong doi.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang hop nhat theo thu tu cot luoc_do_df, so dong bang so dong diem thi.

        Ngoai le:
            LoiCauHinhError: thieu nguon diem thi, nguon quy chieu hoac khoa cau hinh.
            LoiHopNhatKhoaError: khoa bang phai bi lap hoac so dong thay doi.
        """
        # Buoc 1: bang quy chieu va diem thi moi ky (noi doc, khong ep kieu diem).
        quy_chieu = self._doc_mot_nguon_bat_buoc(NguonVanBanHanhChinh)
        nguon_diem_thi = self._nguon_theo_lop(NguonDiemThiCsv)
        cac_bang_diem = [self._doc_nguon(nguon) for nguon in nguon_diem_thi]
        if not cac_bang_diem:
            raise LoiCauHinhError("BoHopNhat khong co nguon diem thi nao")
        df = pd.concat(cac_bang_diem, ignore_index=True)
        so_dong_goc = len(df)
        logger.info("hop_nhat: %d dong diem thi tu %d tep", so_dong_goc, len(cac_bang_diem))

        # Buoc 2: them ma_tinh_34, ten_tinh_34, ma_vung_6 (giu ma goc).
        df = self.gan_tinh_vung(df, quy_chieu)

        # Buoc 3: thu nhap, dan so quy ve tinh moi, ghep theo nam kinh te cua ky thi.
        bang_kinh_te = self._bang_kinh_te_tinh_moi(quy_chieu, df)
        if bang_kinh_te is not None:
            df = self._ghep_theo_nam_tham_chieu(df, bang_kinh_te,
                                                self._cau_hinh.lay("nam_tham_chieu_kinh_te"),
                                                ten_bang="kinh_te_tinh")

        # Buoc 4: ty le HS/GV, ghep theo nam 30/9 truoc ky thi.
        bang_hs_gv = self._bang_ty_le_tinh_moi(quy_chieu)
        if bang_hs_gv is not None:
            df = self._ghep_theo_nam_tham_chieu(
                df, bang_hs_gv, self._lay_cau_hinh_hop_nhat("nam_tham_chieu_hs_gv"),
                ten_bang="hs_gv_tinh")

        # Buoc 5: chi so World Bank cap vung (mot ky khao sat cho ca 4 nam thi).
        for nguon in self._nguon_theo_lop(NguonExcelSpid):
            bang_vung = self._doc_nguon(nguon)
            logger.info("hop_nhat: chi so vung %s lay ky %s", nguon.duong_dan.name,
                        sorted(bang_vung["nam_so_lieu"].dropna().unique().tolist()))
            df = self._ghep_trai(df, bang_vung.drop(columns=["nam_so_lieu"]), ["ma_vung_6"],
                                 ten_bang=nguon.duong_dan.name)

        # Buoc 6: tinh moi khong co thi sinh nao -> log, khong bo im lang.
        tinh_khong_diem = sorted(set(quy_chieu["ma_tinh_34"]) - set(df["ma_tinh_34"].dropna()))
        if tinh_khong_diem:
            logger.warning("hop_nhat: %d tinh moi khong co dong diem thi: %s",
                           len(tinh_khong_diem), tinh_khong_diem)

        # Buoc 7: sap cot theo luoc_do_df va kiem so dong lan cuoi.
        df = self._sap_cot_theo_luoc_do(df)
        if len(df) != so_dong_goc:
            raise LoiHopNhatKhoaError(f"hop_nhat doi so dong {so_dong_goc} -> {len(df)}")
        logger.info("hop_nhat: xong %d dong x %d cot", len(df), df.shape[1])
        return df

    def gan_tinh_vung(self, df: pd.DataFrame, quy_chieu: pd.DataFrame) -> pd.DataFrame:
        """Them ma_tinh_34, ten_tinh_34, ma_vung_6 va giu nguyen ma tinh goc.

        Tham so:
            df: bang diem thi co he_ma_tinh va ma_tinh.
            quy_chieu: bang quy chieu 63 tinh cu, 34 tinh moi va 6 vung.

        Tra ve:
            Bang moi co cung so dong voi df; dong khong tim thay tinh giu NaN.

        Ngoai le:
            ThieuCotError: thieu cot he_ma_tinh hoac ma_tinh.
            LoiCauHinhError: thieu khoa hop_nhat.cot_ma_theo_he trong cau hinh.
            LoiHopNhatKhoaError: bang tra cuu bi lap khoa hoac so dong thay doi.
        """
        for cot in ("he_ma_tinh", "ma_tinh"):
            if cot not in df.columns:
                raise ThieuCotError("Bang diem thi thieu cot ma tinh.", ten_cot=cot)
        cot_ma_theo_he = self._lay_cau_hinh_hop_nhat("cot_ma_theo_he")

        # Buoc 1: bang tra cuu (he ma, ma tinh) -> tinh moi, vung cho tung he ma trong YAML.
        cac_bang_tra_cuu = []
        for he_ma, cot_ma in cot_ma_theo_he.items():
            bang = pd.DataFrame({
                "_he_ma_khoa": he_ma,
                "_ma_tinh_khoa": quy_chieu[cot_ma],
                "ma_tinh_34": quy_chieu["ma_tinh_34"],
                "ten_tinh_34": quy_chieu["ten_tinh_34"],
                "ma_vung_6": quy_chieu["ma_vung_6"],
            }).drop_duplicates()             # he 34 tinh: 63 dong cu gon thanh 34 dong
            cac_bang_tra_cuu.append(bang)
        tra_cuu = pd.concat(cac_bang_tra_cuu, ignore_index=True).astype("string")

        # Buoc 2: khoa tam them so 0 dau (diem thi ghi "1", TXT ghi "01"); ma goc khong doi.
        do_dai_ma = int(tra_cuu["_ma_tinh_khoa"].str.len().max())
        bang_trai = df.assign(
            _he_ma_khoa=df["he_ma_tinh"].astype("string"),
            _ma_tinh_khoa=df["ma_tinh"].astype("string").str.strip().str.zfill(do_dai_ma),
        )
        ket_qua = self._ghep_trai(bang_trai, tra_cuu, ["_he_ma_khoa", "_ma_tinh_khoa"],
                                  ten_bang="quy_chieu_tinh")

        # Buoc 3: dem va log khoa mo coi, giu dong voi NaN thay vi bo im lang.
        la_mo_coi = ket_qua["ma_tinh_34"].isna()
        if la_mo_coi.any():
            khoa_mo_coi = (ket_qua.loc[la_mo_coi, ["_he_ma_khoa", "_ma_tinh_khoa"]]
                           .drop_duplicates().astype(str).agg("/".join, axis=1).tolist())
            logger.warning("gan_tinh_vung: %d dong khong tim thay tinh, ma: %s",
                           int(la_mo_coi.sum()), sorted(khoa_mo_coi))
        logger.info("gan_tinh_vung: %d dong, %d dong da gan tinh moi", len(ket_qua),
                    int((~la_mo_coi).sum()))
        return ket_qua.drop(columns=["_he_ma_khoa", "_ma_tinh_khoa"])

    def gop_tinh_theo_trong_so(self, df: pd.DataFrame, quy_chieu: pd.DataFrame) -> pd.DataFrame:
        """Gop chi so tinh cu thanh tinh moi theo cot trong so trong cau hinh.

        Cot trong hop_nhat.cot_trung_binh_trong_so lay trung binh co trong so
        sum(P*Y)/sum(P); cot trong hop_nhat.cot_cong_don lay tong. Neu mot tinh cu cua
        nhom bi thieu hoac NaN thi gia tri tinh moi la NaN va ghi canh bao.

        Tham so:
            df: bang chi so cap tinh cu, co ten_tinh_nso, nam, cac cot chi so va cot trong so.
            quy_chieu: bang quy chieu tu NguonVanBanHanhChinh (ten_tinh_nso -> ma_tinh_34).

        Tra ve:
            Bang chi so cap tinh moi: ma_tinh_34, nam va cac cot da gop, moi tinh moi nam
            mot dong.

        Ngoai le:
            ThieuCotError: thieu cot khoa, cot trong so hoac khong co cot nao de gop.
            LoiCauHinhError: thieu khoa trong khoi hop_nhat cua cau hinh.
            LoiHopNhatKhoaError: mot tinh cu co hai dong trong cung mot nam.
        """
        trong_so = self._lay_cau_hinh_hop_nhat("trong_so")
        cot_trung_binh = [cot for cot in self._lay_cau_hinh_hop_nhat("cot_trung_binh_trong_so")
                          if cot in df.columns]
        cot_cong_don = [cot for cot in self._lay_cau_hinh_hop_nhat("cot_cong_don")
                        if cot in df.columns]
        if not cot_trung_binh and not cot_cong_don:
            raise ThieuCotError("Bang chi so khong co cot nao can gop theo cau hinh.")
        cot_khoa_can = ["ten_tinh_nso", "nam"] + ([trong_so] if cot_trung_binh else [])
        for cot in cot_khoa_can:
            if cot not in df.columns:
                raise ThieuCotError("Bang chi so thieu cot can de gop tinh.", ten_cot=cot)

        # Buoc 1: luoi du 63 tinh cu x cac nam co so lieu, de tinh cu vang mat hien ra NaN.
        so_ten_thieu = int(df["ten_tinh_nso"].isna().sum())
        if so_ten_thieu:
            logger.warning("gop_tinh: %d dong thieu ten_tinh_nso, bo qua khi gop", so_ten_thieu)
        ten_mo_coi = sorted(set(df["ten_tinh_nso"].dropna()) - set(quy_chieu["ten_tinh_nso"]))
        if ten_mo_coi:
            logger.warning("gop_tinh: %d ten tinh khong co trong quy chieu, bo qua: %s",
                           len(ten_mo_coi), ten_mo_coi)
        cac_nam = pd.DataFrame({"nam": df["nam"].dropna().drop_duplicates()})
        luoi = quy_chieu[["ten_tinh_nso", "ma_tinh_34"]].merge(cac_nam, how="cross")
        cot_so_lieu = list(dict.fromkeys(cot_khoa_can + cot_trung_binh + cot_cong_don))
        bang = self._ghep_trai(luoi, df[cot_so_lieu], ["ten_tinh_nso", "nam"],
                               ten_bang="chi_so_tinh_cu")

        # Buoc 2: tu so P*Y cho cot trung binh; NaN neu P hoac Y thieu.
        cot_can_tong = list(cot_cong_don)
        for cot in cot_trung_binh:
            bang[f"_tich_{cot}"] = bang[trong_so] * bang[cot]
            cot_can_tong.append(f"_tich_{cot}")
        if cot_trung_binh and trong_so not in cot_can_tong:
            cot_can_tong.append(trong_so)

        # Buoc 3: cong theo tinh moi va nam (vector hoa), dong thoi danh dau nhom co o thieu.
        khoa_nhom = [bang["ma_tinh_34"], bang["nam"]]
        tong = bang[cot_can_tong].groupby(khoa_nhom).sum()
        co_thieu = bang[cot_can_tong].isna().groupby(khoa_nhom).any()

        # Buoc 4: tinh ket qua, nhom co thanh phan thieu thanh NaN va ghi canh bao.
        ket_qua = pd.DataFrame(index=tong.index)
        for cot in cot_cong_don:
            ket_qua[cot] = tong[cot].mask(co_thieu[cot])
        for cot in cot_trung_binh:
            ket_qua[cot] = (tong[f"_tich_{cot}"] / tong[trong_so]).mask(co_thieu[f"_tich_{cot}"])
        for cot in cot_cong_don + cot_trung_binh:
            cot_danh_dau = cot if cot in cot_cong_don else f"_tich_{cot}"
            nhom_thieu = co_thieu.index[co_thieu[cot_danh_dau]].tolist()
            if nhom_thieu:
                logger.warning("gop_tinh: cot %s NaN o %d (tinh moi, nam) vi thieu tinh cu: %s",
                               cot, len(nhom_thieu), nhom_thieu)
        logger.info("gop_tinh: %d dong tinh cu -> %d dong tinh moi, trong so %s", len(bang),
                    len(ket_qua), trong_so)
        return ket_qua.reset_index()

    @staticmethod
    def _lay_khoi(cau_hinh: CauHinh, khoa: str) -> Mapping[str, Any]:
        """Lay mot khoi tu dien o muc goc cua cau hinh, bao loi neu thieu."""
        khoi = cau_hinh.lay(khoa)
        if not isinstance(khoi, Mapping):
            raise LoiCauHinhError(f"Cau hinh thieu khoi {khoa}")
        return khoi

    def _nguon_theo_lop(self, lop: type[NguonDuLieu]) -> list[NguonDuLieu]:
        """Loc cac nguon la doi tuong cua lop cho truoc (giu thu tu khai bao)."""
        return [nguon for nguon in self._cac_nguon.values() if isinstance(nguon, lop)]

    def _doc_mot_nguon_bat_buoc(self, lop: type[NguonDuLieu]) -> pd.DataFrame:
        """Doc nguon duy nhat thuoc lop cho truoc; khong co hoac co nhieu nguon thi bao loi."""
        cac_nguon = self._nguon_theo_lop(lop)
        if len(cac_nguon) != 1:
            raise LoiCauHinhError(
                f"BoHopNhat can dung 1 nguon {lop.__name__}, dang co {len(cac_nguon)}")
        return self._doc_nguon(cac_nguon[0])

    def _doc_nguon(self, nguon: NguonDuLieu) -> pd.DataFrame:
        """Ghi log ten lop, ten tep cua nguon roi goi Template Method doc() cua no."""
        logger.info("hop_nhat: doc %s (%s)", type(nguon).__name__, nguon.duong_dan.name)
        return nguon.doc()

    def _noi_ngang(self, cac_bang: list[pd.DataFrame], khoa: list[str],
                   ten_bang: str) -> pd.DataFrame:
        """Noi ngang cac bang cung cap (vd. HS va GV) theo khoa, 1 dong moi khoa moi bang."""
        ket_qua = cac_bang[0]
        for bang in cac_bang[1:]:
            try:
                ket_qua = ket_qua.merge(bang, on=khoa, how="outer", validate="1:1")
            except pd.errors.MergeError as loi:
                raise LoiHopNhatKhoaError(f"Bang {ten_bang} bi lap khoa {khoa}: {loi}",
                                          ten_cot=",".join(khoa)) from loi
        return ket_qua

    def _bang_kinh_te_tinh_moi(
        self, quy_chieu: pd.DataFrame, df_diem: pd.DataFrame
    ) -> pd.DataFrame | None:
        """Doc cac bang JSON-stat (thu nhap, dan so), noi lai roi gop ve 34 tinh.

        Neu trong_so la so_thi_sinh thi dem tu df_diem va them cot do truoc khi gop.
        """
        nguon_json = self._nguon_theo_lop(NguonJsonStatNso)
        cac_bang = [self._doc_nguon(nguon) for nguon in nguon_json]
        if not cac_bang:
            logger.warning("hop_nhat: khong co nguon JSON-stat, bo qua thu nhap/dan so")
            return None
        bang_tinh_cu = self._noi_ngang(cac_bang, ["ten_tinh_nso", "nam"], ten_bang="json_stat")
        if self._lay_cau_hinh_hop_nhat("trong_so") == self.COT_SO_THI_SINH:
            bang_tinh_cu = self._them_so_thi_sinh(bang_tinh_cu, df_diem, quy_chieu)
        return self.gop_tinh_theo_trong_so(bang_tinh_cu, quy_chieu)

    def _them_so_thi_sinh(self, bang_tinh_cu: pd.DataFrame, df_diem: pd.DataFrame,
                          quy_chieu: pd.DataFrame) -> pd.DataFrame:
        """Them cot so_thi_sinh (so dong diem thi theo tinh cu, nam) lam trong so khi gop.

        Chi dem ky thi ghi ma 63 tinh cu; ky dung ma 34 tinh (2026) khong tach duoc tinh cu.
        Bang tra ve chi con cac nam dem duoc, nam khac khong co trong so.
        """
        # Buoc 1: chi giu dong diem thi dung he ma tinh cu.
        cot_ma_theo_he = self._lay_cau_hinh_hop_nhat("cot_ma_theo_he")
        he_tinh_cu = [he for he, cot_ma in cot_ma_theo_he.items() if cot_ma == "ma_thi_63"]
        la_tinh_cu = df_diem["he_ma_tinh"].isin(he_tinh_cu)
        if not la_tinh_cu.any():
            raise LoiCauHinhError("trong_so la so_thi_sinh nhung khong ky thi nao dung ma tinh cu")

        # Buoc 2: dem so dong theo (ma tinh cu, nam), doi ma sang ten tinh de khop bang NSO.
        khoa = pd.DataFrame({
            "ma_thi_63": df_diem.loc[la_tinh_cu, "ma_tinh"].astype("string").str.zfill(2),
            "nam": df_diem.loc[la_tinh_cu, "nam_thi"].astype("Int16"),
        })
        so_dem = khoa.groupby(["ma_thi_63", "nam"]).size().rename(self.COT_SO_THI_SINH)
        so_dem = so_dem.reset_index().merge(quy_chieu[["ma_thi_63", "ten_tinh_nso"]],
                                            on="ma_thi_63", how="inner", validate="m:1")

        # Buoc 3: ghep vao bang chi so tinh cu cua cac nam dem duoc.
        cac_nam = sorted(so_dem["nam"].unique().tolist())
        logger.info("hop_nhat: trong so = so thi sinh, dem duoc cac nam %s", cac_nam)
        bang = bang_tinh_cu[bang_tinh_cu["nam"].isin(cac_nam)]
        return self._ghep_trai(bang, so_dem.drop(columns="ma_thi_63"), ["ten_tinh_nso", "nam"],
                               ten_bang="so_thi_sinh")

    def _bang_ty_le_tinh_moi(self, quy_chieu: pd.DataFrame) -> pd.DataFrame | None:
        """Lay so HS, GV cap 34 tinh (63 tinh thi gop, 34 tinh doc thang) roi tinh ty le.

        Ty le la ty so cua tong sum(HS)/sum(GV), tinh sau khi gop tinh, khong lay trung
        binh cac ty le tinh cu. Cap cot lay tu hop_nhat.cot_ty_le.
        """
        cac_nguon = self._nguon_theo_lop(NguonExcelNienGiam)
        if not cac_nguon:
            logger.warning("hop_nhat: khong co nguon Excel nien giam, bo qua ty le HS/GV")
            return None

        # Tach bang theo cot dia phuong: ten_tinh_nso (63 tinh cu) hay ten_tinh_34 (moi).
        bang_63: list[pd.DataFrame] = []
        bang_34: list[pd.DataFrame] = []
        for nguon in cac_nguon:
            bang = self._doc_nguon(nguon)
            if "ten_tinh_34" in bang.columns:
                bang_34.append(bang)
            else:
                bang_63.append(bang)

        cac_phan: list[pd.DataFrame] = []
        if bang_63:
            bang_tinh_cu = self._noi_ngang(bang_63, ["ten_tinh_nso", "nam"], ten_bang="hs_gv_63")
            cac_phan.append(self.gop_tinh_theo_trong_so(bang_tinh_cu, quy_chieu))
        if bang_34:
            bang_moi = self._noi_ngang(bang_34, ["ten_tinh_34", "nam"], ten_bang="hs_gv_34")
            ten_sang_ma = quy_chieu[["ten_tinh_34", "ma_tinh_34"]].drop_duplicates()
            bang_moi = self._ghep_trai(bang_moi, ten_sang_ma, ["ten_tinh_34"],
                                       ten_bang="ten_tinh_34")
            khong_khop = bang_moi["ma_tinh_34"].isna()
            if khong_khop.any():
                logger.warning("hop_nhat: %d dong bang 34 tinh khong khop ten, bo: %s",
                               int(khong_khop.sum()),
                               sorted(bang_moi.loc[khong_khop, "ten_tinh_34"].unique()))
            cac_phan.append(bang_moi.loc[~khong_khop].drop(columns=["ten_tinh_34"]))
        bang = pd.concat(cac_phan, ignore_index=True)

        # Ty le = tu so / mau so; mau so <= 0 coi la thieu de tranh chia cho 0.
        for cot_ra, (cot_tu, cot_mau) in self._lay_cau_hinh_hop_nhat("cot_ty_le").items():
            if cot_tu in bang.columns and cot_mau in bang.columns:
                mau_so = bang[cot_mau].where(bang[cot_mau] > 0)
                bang[cot_ra] = bang[cot_tu] / mau_so
        logger.info("hop_nhat: bang HS/GV %d dong (tinh moi x nam)", len(bang))
        return bang

    def _ghep_theo_nam_tham_chieu(self, df: pd.DataFrame, bang: pd.DataFrame,
                                  nam_tham_chieu: Mapping[Any, Any] | None,
                                  ten_bang: str) -> pd.DataFrame:
        """Ghep bang cap (ma_tinh_34, nam) vao diem thi qua anh xa nam thi -> nam so lieu."""
        if not nam_tham_chieu:
            raise LoiCauHinhError(f"Cau hinh thieu anh xa nam tham chieu cho {ten_bang}")
        anh_xa_nam = {int(nam_thi): int(nam) for nam_thi, nam in nam_tham_chieu.items()}
        nam_can = df["nam_thi"].map(anh_xa_nam).astype("Int16")
        bang_phai = bang.rename(columns={"nam": "_nam_tham_chieu"})
        bang_phai["_nam_tham_chieu"] = bang_phai["_nam_tham_chieu"].astype("Int16")

        ket_qua = self._ghep_trai(df.assign(_nam_tham_chieu=nam_can), bang_phai,
                                  ["ma_tinh_34", "_nam_tham_chieu"], ten_bang=ten_bang)

        # Log nam tham chieu ky thi can nhung bang khong co (vd. 2022 cho HS/GV): dong do NaN.
        nam_thieu = sorted(set(nam_can.dropna()) - set(bang_phai["_nam_tham_chieu"].dropna()))
        if nam_thieu:
            logger.warning("hop_nhat: %s khong co nam %s, cac dong tuong ung de NaN",
                           ten_bang, nam_thieu)
        return ket_qua.drop(columns=["_nam_tham_chieu"])

    def _sap_cot_theo_luoc_do(self, df: pd.DataFrame) -> pd.DataFrame:
        """Giu va sap cot theo luoc_do_df; cot thieu them NaN, cot trung gian bo (co log)."""
        luoc_do = self._lay_khoi(self._cau_hinh, "luoc_do_df")
        cot_luoc_do = [cot for nhom in luoc_do.values() for cot in nhom]
        cot_thieu = [cot for cot in cot_luoc_do if cot not in df.columns]
        if cot_thieu:
            logger.warning("hop_nhat: thieu %d cot luoc do, them NaN: %s", len(cot_thieu),
                           cot_thieu)
        cot_trung_gian = [cot for cot in df.columns if cot not in cot_luoc_do]
        if cot_trung_gian:
            logger.info("hop_nhat: bo %d cot trung gian: %s", len(cot_trung_gian),
                        cot_trung_gian)
        return df.reindex(columns=cot_luoc_do)

    def _lay_cau_hinh_hop_nhat(self, khoa: str) -> Any:
        """Lay mot khoa trong khoi hop_nhat cua cau hinh, bao loi neu thieu."""
        khoi = self._cau_hinh.lay("hop_nhat") or {}
        if khoa not in khoi:
            raise LoiCauHinhError(f"Cau hinh thieu khoa hop_nhat.{khoa}")
        return khoi[khoa]

    def _ghep_trai(self, trai: pd.DataFrame, phai: pd.DataFrame, khoa: list[str],
                   ten_bang: str) -> pd.DataFrame:
        """Ghep trai m:1 va kiem so dong khong doi; khoa lap ben phai bao LoiHopNhatKhoaError."""
        try:
            ket_qua = trai.merge(phai, on=khoa, how="left", validate="m:1")
        except pd.errors.MergeError as loi:
            raise LoiHopNhatKhoaError(f"Bang {ten_bang} bi lap khoa {khoa}: {loi}",
                                      ten_cot=",".join(khoa)) from loi
        if len(ket_qua) != len(trai):
            raise LoiHopNhatKhoaError(
                f"Ghep bang {ten_bang} doi so dong {len(trai)} -> {len(ket_qua)}",
                ten_cot=",".join(khoa),
            )
        return ket_qua


def _ep_ngay_thi_bang_le(bang: pd.DataFrame) -> pd.DataFrame:
    """Ep cot ngay_thi cua bang le CSV ve datetime64[ns] nhu hop dong luoc do.

    CSV khong luu kieu nen ngay_thi doc ra la chuoi; Parquet da giu san kieu. O rong,
    chi co khoang trang hoac khong ep duoc thanh NaT (khong bao loi) de QuyTacKieuDuLieu
    van dem cac o nay vao kieu_sai nhu khi nhan bang tu giai doan nap.

    Tham so:
        bang: Bang le vua doc tu CSV, co the khong co cot ngay_thi.

    Tra ve:
        Bang da ep ngay_thi sang datetime64[ns]; khong co cot thi tra ve nguyen bang.

    Ngoai le:
        Khong phat sinh ngoai le.
    """
    if "ngay_thi" not in bang.columns:
        return bang
    # Chuan bi chuoi giong QuyTacKieuDuLieu: bo khoang trang, o "" coi nhu thieu.
    ngay_chuoi = bang["ngay_thi"].astype("string").str.strip().replace("", pd.NA)
    ngay_ep = pd.to_datetime(ngay_chuoi, errors="coerce")
    so_o_khong_ep_duoc = int((ngay_chuoi.notna() & ngay_ep.isna()).sum())
    if so_o_khong_ep_duoc > 0:
        logger.warning("nap_du_lieu: %d o ngay_thi khong ep duoc sang ngay, giu NaT",
                       so_o_khong_ep_duoc)
    bang["ngay_thi"] = ngay_ep.astype("datetime64[ns]")
    logger.info("nap_du_lieu: ep ngay_thi sang datetime64[ns], %d o NaT",
                int(bang["ngay_thi"].isna().sum()))
    return bang


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nap va hop nhat cac nguon, hoac doc mot tep bang le cung luoc do (vo mong goi BoHopNhat).

    Tham so:
        duong_dan: tep cau hinh YAML, thu muc du an hoac tep bang le.

    Tra ve:
        Bang du lieu theo hop dong luoc do chung.

    Ngoai le:
        LoiDuLieuError: duong dan khong ton tai hoac khong duoc ho tro.
        DuLieuRongError: tep bang le khong co dong nao.
    """
    return BoHopNhat.nap_tu_duong_dan(duong_dan)
