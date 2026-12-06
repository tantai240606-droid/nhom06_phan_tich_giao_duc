"""Mo-dun nap, kiem tra toan ven va hop nhat du lieu tu cac nguon da dinh dang."""

from __future__ import annotations

import hashlib
import logging
import re
from collections.abc import Mapping, Sequence
from pathlib import Path

import pandas as pd
import pyarrow as pa

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieuError, NguonDuLieu, ThieuCotError


# --- VUNG NHANH CSV & KIEM TRA TOAN VEN (TAI) ---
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

        lich_ngay = pd.to_datetime(lich["ngay_thi_chinh_thuc"], errors="raise")
        ngay_goc = lich_ngay.min()
        khop = lich[lich["ma_tep_ky_thi"].astype(str).str.strip() == str(self.ma_ky_thi).strip()]
        if khop.empty:
            raise LoiDuLieuError(
                f"Khong tim thay ma ky thi '{self.ma_ky_thi}' trong lich ky thi.",
                ten_tep=self._duong_dan_lich_thi,
            )

        dong = khop.iloc[0]
        ngay_thi = pd.to_datetime(dong["ngay_thi_chinh_thuc"], errors="raise")
        so_ngay = int((ngay_thi - ngay_goc).days)
        nam_thi = int(str(dong["nam_thi"]).strip())
        he_ct = str(dong["he_chuong_trinh"]).strip()
        he_ma_tinh = str(dong["he_ma_tinh_goc"]).strip()

        sbd = df["SBD"].astype("string[pyarrow]").str.strip()
        ma_tinh = df["Tinh"].astype("string[pyarrow]").str.strip().str.zfill(2)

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
            chuoi = df[cot_goc].astype("string[pyarrow]").str.strip()
            ket_qua[cot_chuan] = chuoi.mask(chuoi == "", pd.NA)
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
class NguonJsonStatNso(NguonDuLieu):
    """Doc tep JSON-stat 1.x cua NSO va bung cac chieu thanh bang dai."""

    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep JSON-stat goc, bo byte NUL cuoi tep trong bo nho.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang dai gom cac cot chieu, gia_tri va trang_thai.

        Ngoai le:
            LoiDuLieuError: noi dung khong phai JSON-stat hop le.
        """
        raise NotImplementedError("Cai dat o Dot 2")

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chon muc Tong so, loai dong tong va chuan hoa ten tinh, nam, gia tri so.

        Tham so:
            df: bang dai vua doc tu _doc_tho().

        Tra ve:
            Bang gom ten_tinh_nso, nam va gia tri so, moi tinh moi nam mot dong.

        Ngoai le:
            ThieuCotError: thieu cot dia phuong, nam hoac gia tri.
        """
        raise NotImplementedError("Cai dat o Dot 2")

    def bung_chieu_json(self, khoi: dict[str, object]) -> pd.DataFrame:
        """Bung khoi JSON-stat theo thu tu hang thanh bang dai.

        Tham so:
            khoi: tu dien chua dimension, value va status cua JSON-stat.

        Tra ve:
            Bang dai, moi dong la mot to hop nhan cua cac chieu.

        Ngoai le:
            ThieuCotError: khoi thieu chieu hoac mang gia tri.
        """
        raise NotImplementedError("Cai dat o Dot 2")


class NguonExcelNienGiam(NguonDuLieu):
    """Doc tep Excel nien giam tieu de 2 tang thanh bang phang."""

    def __init__(self, duong_dan: str | Path, dong_tieu_de: list[int]) -> None:
        """Khoi tao nguon Excel kem vi tri cac dong tieu de.

        Tham so:
            duong_dan: duong dan toi tep Excel goc.
            dong_tieu_de: chi so dong tieu de tinh tu 0, lay tu cau_hinh.yaml.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao.
        """
        super().__init__(duong_dan)
        self._dong_tieu_de = list(dong_tieu_de)

    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep Excel voi dtype object, giu nguyen gia tri goc.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang tho chua tach tieu de.

        Ngoai le:
            LoiDuLieuError: khong doc duoc tep Excel.
        """
        raise NotImplementedError("Cai dat o Dot 2")

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam phang tieu de, loai dong tong va chuan hoa ten tinh, gia tri so.

        Tham so:
            df: bang tho vua doc tu _doc_tho().

        Tra ve:
            Bang gom ten_tinh_nso, nam va gia tri so, moi tinh moi nam mot dong.

        Ngoai le:
            ThieuCotError: thieu cot dia phuong hoac cot nam.
        """
        raise NotImplementedError("Cai dat o Dot 2")

    def lam_phang_tieu_de(self, df: pd.DataFrame) -> pd.DataFrame:
        """Dien nhan tang tren va noi cac tang tieu de thanh ten cot phang.

        Tham so:
            df: bang tho con chua cac dong tieu de.

        Tra ve:
            Bang moi co mot tang tieu de khong dau.

        Ngoai le:
            ThieuCotError: tieu de khong du so tang khai bao trong cau hinh.
        """
        raise NotImplementedError("Cai dat o Dot 2")


class NguonExcelSpid(NguonDuLieu):
    """Doc sheet so lieu cua SPID hoac MPM va giu cac chi so can dung."""

    def __init__(self, duong_dan: str | Path, sheet: str, cot_chi_so: Sequence[str]) -> None:
        """Khoi tao nguon World Bank kem ten sheet va cot chi so can lay.

        Tham so:
            duong_dan: duong dan toi tep Excel goc.
            sheet: ten sheet chua so lieu, lay tu cau_hinh.yaml.
            cot_chi_so: ten cac cot chi so can giu lai.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao.
        """
        super().__init__(duong_dan)
        self._sheet = sheet
        self._cot_chi_so = list(cot_chi_so)

    def _doc_tho(self) -> pd.DataFrame:
        """Doc sheet so lieu voi dtype object, giu nguyen gia tri goc.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang tho cua moi quoc gia, nam va phan to.

        Ngoai le:
            LoiDuLieuError: khong doc duoc tep hoac khong co sheet.
        """
        raise NotImplementedError("Cai dat o Dot 2")

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Loc Viet Nam, phan to chung, ky moi nhat va gan ma vung.

        Tham so:
            df: bang tho vua doc tu _doc_tho().

        Tra ve:
            Bang gom ma_vung_6 va cac chi so, moi vung mot dong.

        Ngoai le:
            ThieuCotError: thieu cot dinh danh hoac cot chi so.
        """
        raise NotImplementedError("Cai dat o Dot 2")


class NguonVanBanHanhChinh(NguonDuLieu):
    """Trich bang quy chieu 63 tinh cu, 34 tinh moi va 6 vung bang Regex."""

    KHUON_DONG = re.compile(
        r"^(?P<ma_thi_63>\d{2}) \| (?P<ten_tinh_nso>[^|]+) \| (?P<ma_tinh_34>\d{2})"
        r" \| (?P<ten_tinh_34>[^|]+) \| (?P<ma_vung_6>[A-Z_]+)$"
    )

    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep van ban UTF-8 thanh bang moi dong mot chuoi.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang mot cot noi_dung.

        Ngoai le:
            LoiDuLieuError: tep khong phai UTF-8.
        """
        raise NotImplementedError("Cai dat o Dot 2")

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tach tung dong theo KHUON_DONG va kiem tra tinh duy nhat cua khoa.

        Tham so:
            df: bang vua doc tu _doc_tho().

        Tra ve:
            Bang quy chieu, moi tinh cu mot dong.

        Ngoai le:
            LoiDuLieuError: khong dong nao khop khuon.
            LoiHopNhatKhoaError: ma_thi_63 hoac ten_tinh_nso bi lap.
        """
        raise NotImplementedError("Cai dat o Dot 2")


class BoHopNhat:
    """Quy diem thi va chi tieu tinh ve 34 tinh roi ghep cac nguon thanh mot bang."""

    def __init__(self, cau_hinh: CauHinh, cac_nguon: Mapping[str, NguonDuLieu]) -> None:
        """Khoi tao bo hop nhat tu cau hinh va cac nguon da tao.

        Tham so:
            cau_hinh: doi tuong cau hinh cua du an.
            cac_nguon: tu dien ten nguon va doi tuong nguon tuong ung.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao.
        """
        self._cau_hinh = cau_hinh
        self._cac_nguon = dict(cac_nguon)

    def hop_nhat(self) -> pd.DataFrame:
        """Doc moi nguon, quy ve 34 tinh va ghep theo khoa co nam.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang hop nhat, so dong bang so dong diem thi.

        Ngoai le:
            LoiHopNhatKhoaError: khoa bang phai bi lap hoac so dong thay doi.
        """
        raise NotImplementedError("Cai dat o Dot 2")

    def gan_tinh_vung(self, df: pd.DataFrame, quy_chieu: pd.DataFrame) -> pd.DataFrame:
        """Them ma_tinh_34, ten_tinh_34, ma_vung_6 va giu nguyen ma tinh goc.

        Tham so:
            df: bang diem thi co he_ma_tinh va ma_tinh.
            quy_chieu: bang quy chieu 63 tinh cu, 34 tinh moi va 6 vung.

        Tra ve:
            Bang moi co cung so dong voi df.

        Ngoai le:
            ThieuCotError: thieu cot he_ma_tinh hoac ma_tinh.
        """
        raise NotImplementedError("Cai dat o Dot 2")

    def gop_tinh_theo_trong_so(self, df: pd.DataFrame) -> pd.DataFrame:
        """Gop chi so tinh cu thanh tinh moi theo cot trong so trong cau hinh.

        Tham so:
            df: bang chi so cap tinh cu, co ma_tinh_34, nam va cot trong so.

        Tra ve:
            Bang chi so cap tinh moi, moi tinh moi nam mot dong.

        Ngoai le:
            ThieuCotError: thieu cot khoa hoac cot trong so.
        """
        raise NotImplementedError("Cai dat o Dot 2")


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nap va hop nhat cac nguon, hoac doc mot tep bang le cung luoc do.

    Tham so:
        duong_dan: tep cau hinh YAML, thu muc du an hoac tep bang le.

    Tra ve:
        Bang du lieu theo hop dong luoc do chung.

    Ngoai le:
        LoiDuLieuError: duong dan khong ton tai hoac khong duoc ho tro.
    """
    raise NotImplementedError("Cai dat o Dot 2")
