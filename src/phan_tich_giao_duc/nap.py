"""Mo-dun nap, kiem tra toan ven va hop nhat du lieu tu cac nguon da dinh dang."""

from __future__ import annotations

import json
import logging
import math
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import (
    DuLieuRongError,
    LoiDuLieuError,
    LoiHopNhatKhoaError,
    NguonDuLieu,
    ThieuCotError,
)

logger = logging.getLogger(__name__)


# --- VUNG NHANH CSV & KIEM TRA TOAN VEN (TAI) ---
class BoKiemTraToanVen:
    """Kiem tra su ton tai, kich thuoc byte va ma bam SHA-256 o che do chi doc."""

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
        raise NotImplementedError("Cai dat chi tiet BoKiemTraToanVen o Dot 2")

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
        raise NotImplementedError("Cai dat chi tiet kiem_tra_tep o Dot 2")


class NguonDiemThiCsv(NguonDuLieu):
    """Lop nap tep CSV diem thi THPT dang chuoi pyarrow, go BOM va gan lich thi."""

    def __init__(self, duong_dan: str | Path, ma_ky_thi: str) -> None:
        """Khoi tao nguon diem thi CSV voi duong dan va ma ky thi.

        Tham so:
            duong_dan: duong dan toi tep CSV diem thi.
            ma_ky_thi: ma ky thi ('2023', '2024', '2025_ct2006', '2025_ct2018', '2026').

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao.
        """
        super().__init__(duong_dan)
        self.ma_ky_thi = ma_ky_thi

    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep CSV bang pyarrow o dang string[pyarrow] va go UTF-8 BOM.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang DataFrame tho voi moi cot o dang chuoi.

        Ngoai le:
            LoiDuLieuError: khi khong doc duoc tep CSV.
        """
        raise NotImplementedError("Cai dat _doc_tho cho NguonDiemThiCsv o Dot 2")

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa nam_thi 4 chu so va gan thong tin lich ky thi.

        Tham so:
            df: bang DataFrame tho doc tu CSV.

        Tra ve:
            Bang DataFrame da chuan hoa so bo cot dinh danh ky thi.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc cua CSV diem thi.
        """
        raise NotImplementedError("Cai dat chuan_hoa_so_bo cho NguonDiemThiCsv o Dot 2")


class NguonDiemThiCt2006(NguonDiemThiCsv):
    """Nguon diem thi he CT GDPT 2006 (9 mon cu co GDCD, gan pd.NA 4 mon moi)."""

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Anh xa luoc do 9 mon he CT2006 va gan pd.NA cho cac mon chi co o CT2018.

        Tham so:
            df: bang DataFrame tho cua ky thi he CT2006.

        Tra ve:
            Bang DataFrame khop luoc do cot chuan cua he CT2006.

        Ngoai le:
            ThieuCotError: khi thieu cot mon thuoc he CT2006.
        """
        raise NotImplementedError("Cai dat chuan_hoa_so_bo cho NguonDiemThiCt2006 o Dot 2")


class NguonDiemThiCt2018(NguonDiemThiCsv):
    """Nguon diem thi he CT GDPT 2018 (12 cot moi, toi da 2 mon tu chon)."""

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Anh xa luoc do 12 cot mon moi, gan pd.NA cho diem_gdcd va tach he ma tinh.

        Luu y cot Tinh nam 2026 gom 34 ma tinh moi phan tan trong khoang 1..96,
        bi mat so 0 dau, sau khi zfill(2) thi trung bo ma_tinh_34.

        Tham so:
            df: bang DataFrame tho cua ky thi he CT2018.

        Tra ve:
            Bang DataFrame khop luoc do cot chuan cua he CT2018.

        Ngoai le:
            ThieuCotError: khi thieu cot mon thuoc he CT2018.
        """
        raise NotImplementedError("Cai dat chuan_hoa_so_bo cho NguonDiemThiCt2018 o Dot 2")


# --- VUNG NGUON DA DINH DANG & HOP NHAT (VU) ---
def chuan_hoa_ten_tinh(ten: pd.Series, quy_tac_ten: Mapping[str, Any]) -> pd.Series:
    """Dua ten tinh NSO ve cung cach viet voi cot ten_tinh_nso cua tep TXT.

    Thu tu: chuan Unicode NFC, thay ky tu sai (vd. U+00D0 -> U+0110), gop khoang
    trang thua, roi doi ca ten theo bang bi danh. Cac quy tac lay tu cau_hinh.yaml.

    Tham so:
        ten: cot ten dia phuong goc.
        quy_tac_ten: khoi chuan_hoa_ten_tinh gom thay_ky_tu va bi_danh.

    Tra ve:
        Cot ten da chuan hoa, cung chi so voi dau vao.

    Ngoai le:
        Khong phat sinh ngoai le.
    """
    ten_moi = ten.astype("string").str.normalize("NFC")
    for ky_tu_sai, ky_tu_dung in quy_tac_ten.get("thay_ky_tu", {}).items():
        ten_moi = ten_moi.str.replace(ky_tu_sai, ky_tu_dung, regex=False)
    ten_moi = ten_moi.str.replace(r"\s+", " ", regex=True).str.strip()
    return ten_moi.replace(dict(quy_tac_ten.get("bi_danh", {})))


class NguonJsonStatNso(NguonDuLieu):
    """Doc tep JSON-stat 1.x cua NSO va bung cac chieu thanh bang dai."""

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
        ten_cac_chieu: list[str] = list(chieu["id"])
        so_o = math.prod(chieu["size"])

        # Nhan moi chieu xep theo vi tri trong category.index.
        nhan_theo_chieu: list[list[str]] = []
        for ten_chieu in ten_cac_chieu:
            danh_muc = chieu[ten_chieu]["category"]
            nhan = danh_muc.get("label", {})
            chi_muc = danh_muc.get("index", list(nhan))
            if isinstance(chi_muc, dict):
                ma_theo_thu_tu = sorted(chi_muc, key=chi_muc.__getitem__)
            else:
                ma_theo_thu_tu = list(chi_muc)
            nhan_theo_chieu.append([nhan.get(ma, ma) for ma in ma_theo_thu_tu])

        gia_tri = self._mo_rong_mang(khoi["value"], so_o, "value")
        trang_thai = self._mo_rong_mang(khoi.get("status"), so_o, "status")

        luoi = pd.MultiIndex.from_product(nhan_theo_chieu, names=ten_cac_chieu)
        bang = luoi.to_frame(index=False)
        bang["gia_tri"] = pd.Series(gia_tri, dtype="object")
        bang["trang_thai"] = pd.Series(trang_thai, dtype="object")
        logger.info("%s: bung %d chieu %s thanh %d dong", self.duong_dan.name,
                    len(ten_cac_chieu), list(chieu["size"]), len(bang))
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
            LoiDuLieuError: mang co do dai khac so_o.
        """
        if mang is None or isinstance(mang, str):
            return [mang] * so_o
        if isinstance(mang, dict):
            day_du: list[object] = [None] * so_o
            for vi_tri, phan_tu in mang.items():
                day_du[int(vi_tri)] = phan_tu
            return day_du
        danh_sach = list(mang)  # type: ignore[call-overload]
        if len(danh_sach) != so_o:
            raise LoiDuLieuError(
                f"Khoa {ten_khoa} co {len(danh_sach)} phan tu, can {so_o}.",
                ten_tep=self.duong_dan, ten_cot=ten_khoa,
            )
        return danh_sach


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
