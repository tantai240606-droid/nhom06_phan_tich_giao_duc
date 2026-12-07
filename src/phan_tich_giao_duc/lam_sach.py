"""Cac quy tac lam sach du lieu diem thi sau giai doan nap."""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from phan_tich_giao_duc.cau_hinh import CauHinh
from phan_tich_giao_duc.lop_co_so import (
    CotToanThieuError,
    DuLieuRongError,
    LoiCauHinhError,
    QuyTacLamSach,
    ThieuCotError,
)

logger = logging.getLogger(__name__)


def _kiem_tra_dau_vao(
    df: pd.DataFrame,
    cot_bat_buoc: list[str],
    ten_quy_tac: str,
    cot_khong_duoc_trong: list[str] | None = None,
) -> None:
    """Kiem tra bang khong rong, du cot bat buoc va khong cot nao toan thieu
    O chi co khoang trang (cot chuoi) duoc coi la thieu

    Tham so:
        df: bang DataFrame dau vao cua quy tac
        cot_bat_buoc: cac cot quy tac can doc
        ten_quy_tac: ten lop goi, dua vao thong bao loi
        cot_khong_duoc_trong: cac cot khong duoc toan thieu, mac dinh la cot_bat_buoc

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        DuLieuRongError: khi bang du lieu dau vao dang rong
        ThieuCotError: khi thieu mot cot bat buoc
        CotToanThieuError: khi mot cot bat buoc chi chua toan gia tri thieu
    """
    if df.empty:
        raise DuLieuRongError(f"Bang du lieu rong trong {ten_quy_tac}.")
    for cot in cot_bat_buoc:
        if cot not in df.columns:
            raise ThieuCotError(
                f"Thieu cot bat buoc trong {ten_quy_tac}.", ten_cot=cot
            )
    if cot_khong_duoc_trong is None:
        cot_khong_duoc_trong = cot_bat_buoc
    for cot in cot_khong_duoc_trong:
        chuoi = df[cot]
        thieu = chuoi.isna()
        if pd.api.types.is_string_dtype(chuoi) or chuoi.dtype == object:
            thieu = thieu | (chuoi.astype(str).str.strip() == "")
        if bool(thieu.all()):
            raise CotToanThieuError(
                f"Cot bat buoc chi chua toan gia tri thieu trong {ten_quy_tac}.",
                ten_cot=cot,
            )

class QuyTacKieuDuLieu(QuyTacLamSach):
    """Chuan hoa kieu SBD 8 ky tu, ngay_thi datetime64 va ep diem sang float32

    Tham so:
        Truyen qua __init__(cot_diem, do_dai_sbd, diem_toi_thieu, diem_toi_da)

    Tra ve:
        The hien chien luoc lam sach theo giao dien QuyTacLamSach

    Ngoai le:
        Khong phat sinh ngoai le o muc dinh nghia lop
    """
    def __init__(
        self,
        cot_diem: list[str],
        do_dai_sbd: int = 8,
        diem_toi_thieu: float = 0.0,
        diem_toi_da: float = 10.0,
    ) -> None:
        """Khoi tao quy tac chuan hoa kieu du lieu va mien diem hop le
        Tham so:
            cot_diem: danh sach ten cac cot diem can kiem tra va ep float32
            do_dai_sbd: do dai chuan cua so bao danh sau khi them so 0 dau
            diem_toi_thieu: nguong diem thap nhat hop le (mac dinh 0.0)
            diem_toi_da: nguong diem cao nhat hop le (mac dinh 10.0)

        Tra ve:
            Khong tra ve gia tri

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao
        """
        self._cot_diem = list(cot_diem)
        self._do_dai_sbd = do_dai_sbd
        self._diem_toi_thieu = diem_toi_thieu
        self._diem_toi_da = diem_toi_da

    @property
    def loai_khuyet_tat(self) -> str:
        """Tra ve khoa nhom khuyet tat dung trong thong ke lam sach

        Tham so:
            Khong nhan tham so ngoai self

        Tra ve:
            Chuoi khoa 'kieu_sai'

        Ngoai le:
            Khong phat sinh ngoai le
        """
        return "kieu_sai"

    def ap_dung(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Chuan hoa kieu du lieu tren ban sao DataFrame va dem so o sai kieu

        Quy tac dem kieu_sai (theo o):
            sbd: thieu do dai (zfill lai), khong phai toan chu so, NaN hoac chi co khoang trang
            ngay_thi: NaN, chi co khoang trang hoac khong ep duoc sang ngay
            cot diem: khac rong ma khong ep duoc sang so hoac ngoai mien;
                o NaN/chi co khoang trang la trong hop le, khong tinh

        Tham so:
            df: bang DataFrame sau giai doan nap chua qua ep kieu diem

        Tra ve:
            Cap (df_moi, so_loi) voi df_moi da chuan hoa va tong so o sai kieu

        Ngoai le:
            DuLieuRongError: khi bang du lieu dau vao dang rong
            ThieuCotError: khi thieu cot bat buoc ('sbd', 'ngay_thi', Toan, Van)
            CotToanThieuError: khi mot cot bat buoc chi chua toan gia tri thieu
        """
        _kiem_tra_dau_vao(
            df,
            ["sbd", "ngay_thi", "diem_toan", "diem_ngu_van"],
            type(self).__name__,
            cot_khong_duoc_trong=["sbd", "diem_toan", "diem_ngu_van"],
        )

        df_moi = df.copy()
        so_loi = 0

        # 1.Chuan hoa SBD: dem o toan so thieu do dai va o sai dinh dang.
        # SBD NaN hoac chi co khoang trang cung tinh kieu_sai (khac cot diem).
        sbd_chuoi = df_moi["sbd"].astype("string").str.strip()
        la_so = sbd_chuoi.str.fullmatch(r"\d+").fillna(False)
        thieu_do_dai = la_so & (sbd_chuoi.str.len() < self._do_dai_sbd)
        sai_dinh_dang_sbd = ~la_so
        so_loi += int((thieu_do_dai | sai_dinh_dang_sbd).sum())
        df_moi.loc[thieu_do_dai, "sbd"] = (
            sbd_chuoi.loc[thieu_do_dai].str.zfill(self._do_dai_sbd)
        )
        df_moi.loc[~thieu_do_dai & la_so, "sbd"] = sbd_chuoi.loc[~thieu_do_dai & la_so]
        df_moi.loc[sai_dinh_dang_sbd, "sbd"] = pd.NA

        # 2.Ep ngay_thi sang datetime: moi o NaT sau khi ep (gom ca o NaN va
        # o chi co khoang trang) tinh kieu_sai
        if pd.api.types.is_datetime64_any_dtype(df_moi["ngay_thi"]):
            ngay_ep = df_moi["ngay_thi"]
        else:
            ngay_chuoi = df_moi["ngay_thi"].astype("string").str.strip().replace("", pd.NA)
            ngay_ep = pd.to_datetime(ngay_chuoi, errors="coerce")
        so_loi += int(ngay_ep.isna().sum())
        df_moi["ngay_thi"] = ngay_ep.astype("datetime64[ns]")

        # 3. Dem chinh xac o sai kieu hoac ngoai mien [0, 10] truoc khi ep float
        for cot in self._cot_diem:
            if cot not in df_moi.columns:
                continue
            gia_tri_goc = df_moi[cot]
            co_du_lieu = gia_tri_goc.notna()
            if pd.api.types.is_string_dtype(gia_tri_goc) or gia_tri_goc.dtype == object:
                co_du_lieu = co_du_lieu & (gia_tri_goc.astype(str).str.strip() != "")
            so_ep = pd.to_numeric(gia_tri_goc, errors="coerce")
            ngoai_mien = so_ep.notna() & (
                (so_ep < self._diem_toi_thieu) | (so_ep > self._diem_toi_da)
            )
            loi_cot = (co_du_lieu & so_ep.isna()) | ngoai_mien
            so_loi += int(loi_cot.sum())
            so_ep.loc[ngoai_mien] = np.nan
            df_moi[cot] = so_ep.astype(np.float32)

        return df_moi, so_loi


class QuyTacGiaTriThieu(QuyTacLamSach):
    """Dem va xu ly dong thieu ca diem Toan lan diem Ngu van

    Tham so:
        Truyen qua __init__(xu_ly)

    Tra ve:
        The hien chien luoc lam sach theo giao dien QuyTacLamSach

    Ngoai le:
        Khong phat sinh ngoai le o muc dinh nghia lop
    """

    CACH_XU_LY = ("bo_dong", "giu_dong")

    def __init__(self, xu_ly: str = "bo_dong") -> None:
        """Khoi tao quy tac voi cach xu ly dong thieu doc tu yaml

        Tham so:
            xu_ly: "bo_dong" de loai dong thieu, "giu_dong" de chi dem

        Tra ve:
            Khong tra ve gia tri

        Ngoai le:
            LoiCauHinhError: khi xu_ly khong thuoc CACH_XU_LY
        """
        if xu_ly not in self.CACH_XU_LY:
            raise LoiCauHinhError(
                f"xu_ly_gia_tri_thieu phai thuoc {self.CACH_XU_LY}, nhan {xu_ly!r}."
            )
        self._xu_ly = xu_ly

    @property
    def loai_khuyet_tat(self) -> str:
        """Tra ve khoa nhom khuyet tat dung trong thong ke lam sach

        Tham so:
            Khong nhan tham so ngoai self

        Tra ve:
            Chuoi khoa 'gia_tri_thieu'

        Ngoai le:
            Khong phat sinh ngoai le
        """
        return "gia_tri_thieu"

    def ap_dung(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Dem dong thieu ca Toan lan Ngu van va bo dong neu cau hinh yeu cau

        Chay sau QuyTacKieuDuLieu nen o chi co khoang trang da thanh NaN

        Tham so:
            df: bang DataFrame da qua QuyTacKieuDuLieu

        Tra ve:
            Cap (df_moi, so_loi) voi so_loi la so dong thieu ca hai mon

        Ngoai le:
            DuLieuRongError: khi bang du lieu dau vao dang rong
            ThieuCotError: khi thieu cot 'diem_toan' hoac 'diem_ngu_van'
            CotToanThieuError: khi cot Toan hoac Van chi chua gia tri thieu
        """
        _kiem_tra_dau_vao(df, ["diem_toan", "diem_ngu_van"], type(self).__name__)
        df_moi = df.copy()
        thieu = df_moi["diem_toan"].isna() & df_moi["diem_ngu_van"].isna()
        so_loi = int(thieu.sum())
        if self._xu_ly == "bo_dong":
            df_moi = df_moi.loc[~thieu]
        return df_moi, so_loi


class QuyTacBanGhiTrung(QuyTacLamSach):
    """Dem va bo ban ghi trung theo khoa doc tu YAML, giu ban dau tien

    Tham so:
        Truyen qua __init__(khoa)

    Tra ve:
        The hien chien luoc lam sach theo giao dien QuyTacLamSach

    Ngoai le:
        Khong phat sinh ngoai le o muc dinh nghia lop
    """

    def __init__(self, khoa: list[str]) -> None:
        """Khoi tao quy tac voi danh sach cot khoa xac dinh ban ghi trung

        Tham so:
            khoa: cac cot tao khoa duy nhat, vd ['nam_thi', 'sbd']

        Tra ve:
            Khong tra ve gia tri

        Ngoai le:
            LoiCauHinhError: khi khoa khong phai danh sach ten cot khong rong
        """
        if (
            not isinstance(khoa, (list, tuple))
            or len(khoa) == 0
            or not all(isinstance(cot, str) for cot in khoa)
        ):
            raise LoiCauHinhError(
                f"khoa_ban_ghi_trung phai la danh sach ten cot khong rong, nhan {khoa!r}."
            )
        self._khoa = list(khoa)

    @property
    def loai_khuyet_tat(self) -> str:
        """Tra ve khoa nhom khuyet tat dung trong thong ke lam sach

        Tham so:
            Khong nhan tham so ngoai self

        Tra ve:
            Chuoi khoa 'ban_ghi_trung'

        Ngoai le:
            Khong phat sinh ngoai le
        """
        return "ban_ghi_trung"

    def ap_dung(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Bo cac ban ghi trung khoa tren ban sao, giu ban xuat hien dau tien

        Tham so:
            df: bang DataFrame da qua QuyTacKieuDuLieu va QuyTacGiaTriThieu

        Tra ve:
            Cap (df_moi, so_loi) voi so_loi la so dong trung bi bo

        Ngoai le:
            DuLieuRongError: khi bang du lieu dau vao dang rong
            ThieuCotError: khi thieu mot cot khoa
            CotToanThieuError: khi mot cot khoa chi chua gia tri thieu
        """
        _kiem_tra_dau_vao(df, self._khoa, type(self).__name__)
        df_moi = df.copy()
        # Chi xet dong du khoa: SBD sai dinh dang/NaN/khoang trang da thanh pd.NA o QuyTacKieuDuLieu
        # ma duplicated() coi cac NA bang nhau nen se dem nham la trung.
        du_khoa = df_moi[self._khoa].notna().all(axis=1)
        trung = du_khoa & df_moi.duplicated(subset=self._khoa, keep="first")
        so_loi = int(trung.sum())
        return df_moi.loc[~trung], so_loi


class BoLamSach:
    """Chuoi cac QuyTacLamSach chay tuan tu, gom so khuyet tat theo loai

    Tham so:
        Truyen qua __init__(cau_hinh, cac_quy_tac) hoac BoLamSach.tu_cau_hinh(cau_hinh)

    Tra ve:
        The hien ho tro len(), chi so [i] va chay(df)

    Ngoai le:
        Khong phat sinh ngoai le o muc dinh nghia lop
    """

    _KHOA_BAT_BUOC = (
        "cot_diem_13",
        "do_dai_sbd",
        "diem_toi_thieu",
        "diem_toi_da",
        "xu_ly_gia_tri_thieu",
        "khoa_ban_ghi_trung",
    )

    def __init__(self, cau_hinh: CauHinh, cac_quy_tac: list[QuyTacLamSach]) -> None:
        """Khoi tao bo lam sach tu cau hinh va danh sach quy tac theo thu tu chay

        Tham so:
            cau_hinh: doi tuong CauHinh da nap
            cac_quy_tac: cac quy tac lam sach, chay dung thu tu trong danh sach
        Tra ve:
            Khong tra ve gia tri
        Ngoai le:
            Khong phat sinh ngoai le
        """
        self._cau_hinh = cau_hinh
        self._cac_quy_tac = list(cac_quy_tac)

    @classmethod
    def tu_cau_hinh(cls, cau_hinh: CauHinh) -> BoLamSach:
        """Dung bo lam sach mac dinh tu khoi lam_sach cua cau_hinh.yaml

        Thu tu: QuyTacKieuDuLieu (zfill SBD truoc khi xet trung)
        -> QuyTacGiaTriThieu -> QuyTacBanGhiTrung.

        Tham so:
            cau_hinh: doi tuong CauHinh chua khoi lam_sach

        Tra ve:
            Doi tuong BoLamSach gom 3 quy tac theo thu tu tren
        Ngoai le:
            LoiCauHinhError: khi thieu khoi lam_sach hoac thieu khoa bat buoc
        """
        ls = cau_hinh.lay("lam_sach")
        if not isinstance(ls, dict):
            raise LoiCauHinhError("Thieu khoi 'lam_sach' trong cau hinh.")
        thieu = [khoa for khoa in cls._KHOA_BAT_BUOC if khoa not in ls]
        if thieu:
            raise LoiCauHinhError(f"Khoi 'lam_sach' thieu khoa: {thieu}.")
        cac_quy_tac: list[QuyTacLamSach] = [
            QuyTacKieuDuLieu(
                cot_diem=ls["cot_diem_13"],
                do_dai_sbd=ls["do_dai_sbd"],
                diem_toi_thieu=ls["diem_toi_thieu"],
                diem_toi_da=ls["diem_toi_da"],
            ),
            QuyTacGiaTriThieu(xu_ly=ls["xu_ly_gia_tri_thieu"]),
            QuyTacBanGhiTrung(khoa=ls["khoa_ban_ghi_trung"]),
        ]
        return cls(cau_hinh, cac_quy_tac)

    def __len__(self) -> int:
        """Tra ve so quy tac trong bo (chay.py in tien do [i+1/len(bo)])"""
        return len(self._cac_quy_tac)

    def __getitem__(self, chi_so: int) -> QuyTacLamSach:
        """Tra ve quy tac tai vi tri chi_so"""
        return self._cac_quy_tac[chi_so]

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien bo lam sach kem cac quy tac
        """
        return f"BoLamSach([{', '.join(repr(q) for q in self._cac_quy_tac)}])"

    def chay(self, df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
        """Chay lan luot cac quy tac tren ban sao cua df

        Tham so:
            df: bang hop nhat dau ra giai doan nap

        Tra ve:
            Cap (df_sach, so_loi) voi so_loi la {loai_khuyet_tat: so_luong}

        Ngoai le:
            DuLieuRongError: khi bang dau vao rong
            ThieuCotError, CotToanThieuError: do tung quy tac phat sinh
        """
        if df.empty:
            raise DuLieuRongError("Bang dau vao lam_sach dang rong.")
        df_hien_tai = df.copy()
        so_dong_dau = len(df_hien_tai)
        so_loi: dict[str, int] = {}
        for quy_tac in self._cac_quy_tac:
            so_dong_truoc = len(df_hien_tai)
            df_hien_tai, dem = quy_tac.ap_dung(df_hien_tai)
            khoa = quy_tac.loai_khuyet_tat
            so_loi[khoa] = so_loi.get(khoa, 0) + dem
            logger.info(
                "%s: %d khuyet tat '%s', so dong %d -> %d",
                type(quy_tac).__name__, dem, khoa, so_dong_truoc, len(df_hien_tai),
            )
        logger.info(
            "Lam sach xong: %d -> %d dong, so_loi=%s",
            so_dong_dau, len(df_hien_tai), so_loi,
        )
        return df_hien_tai, so_loi


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Vo mong: tao BoLamSach tu cau hinh mac dinh va tra ve bang sach

    Tham so:
        df: bang hop nhat dau ra giai doan nap

    Tra ve:
        DataFrame da lam sach (khong sua df dau vao)

    Ngoai le:
        LoiCauHinhError: khi cau_hinh.yaml thieu khoi lam_sach
        DuLieuRongError: khi bang dau vao rong.
    """
    bo = BoLamSach.tu_cau_hinh(CauHinh.tu_yaml())
    df_sach, _ = bo.chay(df)
    return df_sach
