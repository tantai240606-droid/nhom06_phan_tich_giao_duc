"""Mo-dun tinh 4 nhom chi so thong ke mo ta ve bat binh dang ket qua thi THPT 2023-2026.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import DuLieuRongError, LoiCauHinhError, ThieuCotError

SO_NGAY_MOT_NAM = 365.25


class BoChiSoBatBinhDang:
    """Cung cap cac cong thuc vector hoa NumPy cho 4 nhom chi so thong ke mo ta."""

    # ----- Nhom chi so 1: khoang cach diem hai mon chung (Toan, Ngu van) -----

    @staticmethod
    def khoang_cach_q4_q1(diem_q4: np.ndarray, diem_q1: np.ndarray) -> float:
        """Tinh Gap_t = trung binh diem nhom Q4 tru trung binh diem nhom Q1 trong mot nam.

        Diem mon chung cua mot thi sinh la (Toan + Ngu van) / 2, chi tinh khi du ca hai mon;
        mang dau vao khong gom thi sinh tep 2025-ct2006.

        Tham so:
            diem_q4: diem mon chung cua thi sinh thuoc nhom tinh thu nhap cao nhat.
            diem_q1: diem mon chung cua thi sinh thuoc nhom tinh thu nhap thap nhat.

        Tra ve:
            Khoang cach diem trung binh Q4 - Q1 (so thuc, don vi diem).

        Ngoai le:
            DuLieuRongError: khi mot trong hai mang rong.
        """
        raise NotImplementedError("Cai dat Nhom chi so 1 o Dot 2")

    @staticmethod
    def hieu_so_khoang_cach(
        gap_truoc: np.ndarray,
        gap_sau: np.ndarray,
        so_ngay_chenh: float,
    ) -> dict[str, float]:
        """Tinh Delta Gap giua hai giai doan va toc do thay doi Gap moi nam.

        Cong thuc: delta_gap = mean(gap_sau) - mean(gap_truoc), moi nam co trong so bang nhau;
        toc_do_moi_nam = delta_gap / (so_ngay_chenh / SO_NGAY_MOT_NAM).

        Tham so:
            gap_truoc: cac gia tri Gap_t cua giai doan truoc CT GDPT 2018 (2023, 2024).
            gap_sau: cac gia tri Gap_t cua giai doan sau CT GDPT 2018 (2025, 2026).
            so_ngay_chenh: so ngay giua tam hai giai doan, tinh tu cot ngay_thi.

        Tra ve:
            Tu dien gom gap_truoc, gap_sau, delta_gap va toc_do_moi_nam.

        Ngoai le:
            DuLieuRongError: khi gap_truoc hoac gap_sau rong.
            ValueError: khi so_ngay_chenh khong duong.
        """
        raise NotImplementedError("Cai dat Nhom chi so 1 o Dot 2")

    # ----- Nhom chi so 2: do phan tan va phan cuc diem so -----

    @staticmethod
    def do_phan_tan_diem(diem: np.ndarray) -> dict[str, float]:
        """Tinh cac phan vi P10, P25, P50, P75, P90 cung IQR va khoang P90 - P10.

        Tham so:
            diem: mang diem tren doan [0, 10], da bo gia tri thieu.

        Tra ve:
            Tu dien gom p10, p25, p50, p75, p90, iqr va khoang_p90_p10.

        Ngoai le:
            DuLieuRongError: khi mang diem rong.
        """
        raise NotImplementedError("Cai dat Nhom chi so 2 o Dot 2")

    @staticmethod
    def he_so_gini(diem: np.ndarray) -> float:
        """Tinh he so Gini phu tro G = 2*sum(i*x_i) / (n*sum(x_i)) - (n + 1) / n.

        Tham so:
            diem: mang diem khong am, da bo gia tri thieu (ham tu sap xep tang dan).

        Tra ve:
            He so Gini trong doan [0, 1]; NaN khi tong diem bang 0.

        Ngoai le:
            DuLieuRongError: khi mang diem rong.
            ValueError: khi mang co gia tri am.
        """
        raise NotImplementedError("Cai dat Nhom chi so 2 o Dot 2")

    # ----- Nhom chi so 3: co cau chon mon -----

    @staticmethod
    def ty_le_co_diem_du_thi(diem_nhom: np.ndarray) -> float:
        """Tinh ty le thi sinh co diem du thi it nhat mot mon trong mot nhom linh vuc.

        Mot thi sinh duoc tinh la du thi khi hang tuong ung co it nhat mot o khong NaN.

        Tham so:
            diem_nhom: ma tran diem n thi sinh x k mon cua nhom linh vuc (mang 1 chieu duoc
                xem la k = 1).

        Tra ve:
            Ty le trong doan [0, 1].

        Ngoai le:
            DuLieuRongError: khi ma tran khong co hang nao.
        """
        raise NotImplementedError("Cai dat Nhom chi so 3 o Dot 3")

    @staticmethod
    def chi_so_da_dang_chon_mon(luot_dang_ky: np.ndarray) -> dict[str, float]:
        """Tinh HHI = sum(s_m^2) va chi so da dang D = 1 - HHI tren cac mon tu chon CT 2018.

        Tham so:
            luot_dang_ky: so luot dang ky tung mon tu chon (Cong nghe da gop 2 cot nguon).

        Tra ve:
            Tu dien gom hhi va d_p.

        Ngoai le:
            DuLieuRongError: khi tong so luot dang ky bang 0.
        """
        raise NotImplementedError("Cai dat Nhom chi so 3 o Dot 3")

    # ----- Nhom chi so 4: tuong quan dia kinh te - ket qua thi -----

    @staticmethod
    def tuong_quan_co_trong_so(
        x: np.ndarray,
        y: np.ndarray,
        trong_so: np.ndarray,
    ) -> dict[str, float]:
        """Tinh he so tuong quan gia quyen r_w va do doc xu huong mo ta beta_1.

        r_w = Cov_w(x, y) / sqrt(Var_w(x) * Var_w(y)), beta_1 = Cov_w(x, y) / Var_w(x);
        tra ve NaN khi phuong sai bang 0.

        Tham so:
            x: chi tieu cap tinh (thu nhap trieu dong/thang hoac ty le HS/GV).
            y: ket qua cap tinh (diem chung trung binh hoac ty le du thi).
            trong_so: so thi sinh cua tung tinh.

        Tra ve:
            Tu dien gom r_w va beta_1.

        Ngoai le:
            ValueError: khi ba mang khong cung do dai.
            DuLieuRongError: khi co it hon 2 tinh hoac tong trong so bang 0.
        """
        raise NotImplementedError("Cai dat Nhom chi so 4 o Dot 3")

    @staticmethod
    def tinh_sei(thu_nhap: np.ndarray, ty_le_hs_gv: np.ndarray) -> np.ndarray:
        """Tinh chi so dieu kien SEI = (Z_thu_nhap - Z_hs_gv) / 2 cho tung tinh trong mot nam.

        Z la diem chuan hoa bang StandardScaler tren 34 tinh; dau tru vi ty le HS/GV cang cao
        thi dieu kien day hoc cang kem.

        Tham so:
            thu_nhap: thu nhap binh quan cap tinh trong mot nam.
            ty_le_hs_gv: ty le hoc sinh tren giao vien THPT cap tinh trong cung nam.

        Tra ve:
            Mang SEI cung do dai dau vao (NaN o tinh thieu so lieu, ca nam 2023).

        Ngoai le:
            DuLieuRongError: khi mang dau vao rong.
            ValueError: khi hai mang khong cung do dai.
        """
        raise NotImplementedError("Cai dat Nhom chi so 4 o Dot 3")


class BoPhanTich:
    """Dieu phoi kiem tra df, gom nhom va goi BoChiSoBatBinhDang theo tham so cau hinh."""

    def __init__(
        self,
        cau_hinh: CauHinh | None = None,
        bo_chi_so: BoChiSoBatBinhDang | None = None,
    ) -> None:
        """Khoi tao BoPhanTich voi cau hinh va bo tinh chi so (quan he chua).

        Tham so:
            cau_hinh: cau hinh du an; mac dinh doc cau_hinh.yaml tai goc du an.
            bo_chi_so: bo tinh 4 nhom chi so; mac dinh tao moi BoChiSoBatBinhDang.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            LoiCauHinhError: khi khong doc duoc cau_hinh.yaml mac dinh.
        """
        self._cau_hinh = cau_hinh if cau_hinh is not None else CauHinh()
        self._bo_chi_so = bo_chi_so if bo_chi_so is not None else BoChiSoBatBinhDang()

    @property
    def cau_hinh(self) -> CauHinh:
        """Tra ve doi tuong CauHinh dang dung, de BoVeBieuDo dung chung mot cau hinh.

        Tham so:
            Khong co.

        Tra ve:
            Doi tuong CauHinh.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._cau_hinh

    @property
    def tham_so(self) -> dict[str, Any]:
        """Tra ve ban sao khoi `phan_tich` trong cau_hinh.yaml.

        Tham so:
            Khong co.

        Tra ve:
            Tu dien tham so phan tich (rong neu cau hinh chua khai bao khoi nay).

        Ngoai le:
            LoiCauHinhError: khi khoi `phan_tich` khong phai tu dien.
        """
        khoi = self._cau_hinh.lay("phan_tich") or {}
        if not isinstance(khoi, dict):
            raise LoiCauHinhError("Khoi 'phan_tich' trong cau_hinh.yaml phai la tu dien.")
        return dict(khoi)

    @property
    def cac_chi_so_chinh(self) -> list[str]:
        """Tra ve danh sach khoa chi so chinh se ghi vao muc ket_qua cua tom_tat.json.

        Tham so:
            Khong co.

        Tra ve:
            Danh sach ten khoa theo dung thu tu khai bao trong khoa_ket_qua_tom_tat.

        Ngoai le:
            LoiCauHinhError: khi thieu khoa_ket_qua_tom_tat hoac khong phai danh sach chuoi.
        """
        khoa = self.tham_so.get("khoa_ket_qua_tom_tat")
        if not khoa or not isinstance(khoa, list) or not all(isinstance(k, str) for k in khoa):
            raise LoiCauHinhError(
                "Thieu hoac sai kieu 'phan_tich.khoa_ket_qua_tom_tat' (danh sach chuoi)."
            )
        return list(khoa)

    @staticmethod
    def kiem_tra_df(df: pd.DataFrame, cot_bat_buoc: list[str]) -> None:
        """Kiem tra df khong rong va co du cac cot bat buoc.

        Tham so:
            df: bang du lieu can kiem tra.
            cot_bat_buoc: danh sach ten cot phai co trong df.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            DuLieuRongError: khi df khong co dong nao.
            ThieuCotError: khi df thieu it nhat mot cot trong cot_bat_buoc.
        """
        if df.empty:
            raise DuLieuRongError("Bang du lieu dau vao rong, khong the phan tich.")
        thieu = [cot for cot in cot_bat_buoc if cot not in df.columns]
        if thieu:
            raise ThieuCotError(f"Bang du lieu thieu cot bat buoc: {', '.join(thieu)}")

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tong hop so thi sinh va thong ke mo ta diem mon chung theo danh sach cot chi dinh.

        Tham so:
            df: bang du lieu da lam sach, tu chua.
            theo: danh sach ten cot dung de nhom.

        Tra ve:
            Bang moi, moi dong la mot nhom kem cac cot thong ke mo ta.

        Ngoai le:
            DuLieuRongError: khi df rong.
            ThieuCotError: khi mot cot trong `theo` khong co trong df.
        """
        self.kiem_tra_df(df, theo)
        raise NotImplementedError("Cai dat tong_hop o Dot 4")

    def tra_loi_cau_hoi(self, df: pd.DataFrame) -> dict[str, object]:
        """Tinh bo chi so tra loi cau hoi phan tich voi khoa lay tu cac_chi_so_chinh.

        Tham so:
            df: bang du lieu da lam sach, tu chua (co cot ngay_thi kieu datetime64[ns]).

        Tra ve:
            Tu dien ten chi so -> gia tri, dung de ghi khoi ket_qua cua tom_tat.json.

        Ngoai le:
            DuLieuRongError: khi df rong.
            ThieuCotError: khi df thieu cot theo hop dong luoc do.
            LoiCauHinhError: khi cau hinh thieu danh sach khoa chi so chinh.
        """
        self.kiem_tra_df(df, [])
        raise NotImplementedError("Cai dat tra_loi_cau_hoi o Dot 4")

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien doi tuong BoPhanTich."""
        return f"BoPhanTich(cau_hinh={self._cau_hinh!r})"


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach, tu chua.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

    Ngoai le:
        DuLieuRongError: khi df rong.
        ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
    """
    return BoPhanTich().tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi phan tich bang cac con so tinh tu df.

    Tham so:
        df: bang du lieu da lam sach, tu chua.

    Tra ve:
        Tu dien ten chi so -> gia tri.

    Ngoai le:
        DuLieuRongError: khi df rong.
        ThieuCotError: khi df thieu cot theo hop dong luoc do.
        LoiCauHinhError: khi cau hinh thieu danh sach khoa chi so chinh.
    """
    return BoPhanTich().tra_loi_cau_hoi(df)
