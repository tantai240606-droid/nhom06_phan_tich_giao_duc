"""Mo-dun tinh 4 nhom chi so thong ke mo ta ve bat binh dang ket qua thi THPT 2023-2026.

Hop dong luoc do df dau vao:
    tong_hop, tra_loi_cau_hoi chi tinh tu cac cot co san trong df, khong mo tep nao
    trong data/. Danh sach cot bat buoc khai bao o khoa luoc_do_df cua cau_hinh.yaml;
    thieu cot nao thi phat ThieuCotError, df rong thi phat DuLieuRongError.

    Cot dinh danh:
        sbd (string 8 chu so, giu so 0 dau), nam_thi (Int16, 2023..2026),
        ngay_thi (datetime64[ns]), so_ngay_tu_ky_goc (Int32),
        he_chuong_trinh (CT2006 | CT2018), he_ma_tinh (63_tinh | 34_tinh),
        ma_tinh (ma goc 2 ky tu: ma_thi_63 o 2023-2025, ma_tinh_34 o 2026),
        ma_tinh_34 (khoa so sanh chung ca 4 nam), ten_tinh_34,
        ma_vung_6 (6 vung KT-XH), ma_mon_ngoai_ngu (N1..N7 hoac <NA>).
    Cot diem (float32, doan [0, 10], <NA> neu khong du thi):
        diem_toan, diem_ngu_van, diem_vat_ly, diem_hoa_hoc, diem_sinh_hoc,
        diem_lich_su, diem_dia_ly, diem_gdcd (chi CT2006), diem_gdkt_pl,
        diem_ngoai_ngu (tu chon tu 2025), diem_tin_hoc, diem_cong_nghe_cong_nghiep,
        diem_cong_nghe_nong_nghiep (4 cot cuoi chi CT2018).
        O trong o cot tu chon la thi sinh khong dang ky mon, khong phai khuyet tat.
    Cot chi tieu tinh/vung (float64):
        thu_nhap_bq_thang (nghin dong/thang), dan_so_nghin_nguoi, ty_le_hs_gv_thpt
        (<NA> ky 2023) da quy ve cap ma_tinh_34; ty_le_ngheo_da_chieu_vung,
        thieu_hut_nhap_hoc_vung o cap ma_vung_6.

Quy uoc chung cho moi chi so:
    - Giai doan truoc: phan_tich.giai_doan_truoc; giai doan sau: phan_tich.giai_doan_sau,
      chi giu he_chuong_trinh == phan_tich.he_chuong_trinh_giai_doan_sau (bo 2025-ct2006).
    - diem_mon_chung = (diem_toan + diem_ngu_van) / 2, chi tinh thi sinh co du 2 mon.
    - nhom_thu_nhap (Q1..Qk voi k = so_nhom_phan_vi_thu_nhap, mac dinh Q4 cao nhat):
      pd.qcut(..., labels=False, duplicates="drop") mot lan tren 34 tinh theo trung
      binh thu_nhap_bq_thang cac nam phan_tich.nam_co_so_chia_nhom, giu nguyen 4 nam.
    - Moi ty le nam trong [0, 1]; chenh lech ty le cung tinh tren thang [0, 1].

Bang dau ra (duong dan o dau_ra.bang_csv):
    b1 - mot dong moi (nam_thi, nhom_thu_nhap):
        nam_thi, ngay_thi, giai_doan, nhom_thu_nhap, so_tinh, so_thi_sinh,
        diem_tb_toan, diem_tb_ngu_van, diem_tb_mon_chung, gap_cao_thap_nam.
    b2 - mot dong moi (giai_doan, pham_vi), pham_vi = "toan_quoc" hoac ma_vung_6:
        giai_doan, pham_vi, so_thi_sinh, diem_tb_mon_chung, p10, p25, p50, p75, p90,
        iqr, khoang_p90_p10, he_so_gini, iqr_diem_ngoai_ngu,
        ty_le_ngheo_da_chieu_vung, thieu_hut_nhap_hoc_vung (<NA> o dong toan_quoc).
    b3 - mot dong moi (giai_doan, nhom_thu_nhap):
        giai_doan, nhom_thu_nhap, so_thi_sinh, ty_le_du_thi_ngoai_ngu,
        ty_le_du_thi_khtn, ty_le_du_thi_khxh, ty_le_du_thi_tin_hoc_cong_nghe,
        tong_luot_dang_ky_9_mon, hhi_9_mon, chi_so_da_dang_d_p
        (hhi va D_p chi tinh o giai doan sau vi 9 mon tu chon CT2018 co tu 2025).
    b4 - mot dong moi (nam_thi, ma_tinh_34):
        nam_thi, ma_tinh_34, ten_tinh_34, ma_vung_6, nhom_thu_nhap, so_thi_sinh,
        diem_tb_mon_chung, thu_nhap_trieu_dong_thang, dan_so_nghin_nguoi,
        ty_le_hs_gv_thpt, z_thu_nhap, z_hs_gv, sei (<NA> ky 2023).

Khoa "ket_qua" trong tom_tat.json (thu tu o phan_tich.khoa_ket_qua_tom_tat):
    Nhom 1 - gap_diem_chung_q4_q1_truoc_2018, gap_diem_chung_q4_q1_sau_2018
        (Gap giai doan = trung binh Gap_t cac nam, moi nam trong so bang nhau),
        delta_gap_diem_chung (sau - truoc), toc_do_thay_doi_gap_diem_moi_nam
        (delta / (khoang cach diem giua ngay_thi hai giai doan / 365.25)).
    Nhom 2 - khoang_p90_p10_diem_chung_sau_2018, iqr_diem_ngoai_ngu_tu_chon_sau_2018.
    Nhom 3 - chenh_lech_ty_le_chon_ngoai_ngu_q4_q1, chenh_lech_ty_le_chon_khtn_q4_q1,
        chenh_lech_ty_le_chon_khxh_q4_q1, chenh_lech_ty_le_chon_tin_cn_q4_q1
        (nhom cao nhat - Q1, giai doan sau), chi_so_da_dang_chon_mon_q4,
        chi_so_da_dang_chon_mon_q1.
    Nhom 4 - chenh_lech_diem_vung_ngheo_thap_cao (diem_tb_mon_chung vung ngheo da
        chieu thap nhat - cao nhat, giai doan sau), tuong_quan_thu_nhap_diem_truoc_2018,
        tuong_quan_thu_nhap_diem_sau_2018, tuong_quan_hs_gv_diem_truoc_2018 (ky 2024),
        tuong_quan_hs_gv_diem_sau_2018, do_doc_thu_nhap_diem_truoc_2018,
        do_doc_thu_nhap_diem_sau_2018; r_w va beta_1 tinh tren b4, trong so so_thi_sinh.
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from .cau_hinh import CauHinh
from .lop_co_so import (
    CotToanThieuError,
    DuLieuRongError,
    LoiCauHinhError,
    LoiDuLieuError,
    ThieuCotError,
)

SO_NGAY_MOT_NAM = 365.25

# Logger cua mo-dun; handler (tep ket_qua/nhat_ky.log, console) do chay.py cau hinh.
logger = logging.getLogger(__name__)


class BoChiSoBatBinhDang:
    """Cung cap cac cong thuc vector hoa NumPy cho 4 nhom chi so thong ke mo ta.

    Lop chi gom @staticmethod, khong luu trang thai; BoPhanTich chua mot the hien.

    Tham so:
        Khong co (khoi tao khong doi so).

    Tra ve:
        Doi tuong BoChiSoBatBinhDang; moi phuong thuc tra float, dict[str, float]
        hoac np.ndarray.

    Ngoai le:
        Cac phuong thuc phat DuLieuRongError khi mang rong, LoiDuLieuError khi dau vao
        sai mien gia tri hoac lech do dai.
    """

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
        s_q4 = pd.Series(diem_q4, dtype="float64").dropna()
        s_q1 = pd.Series(diem_q1, dtype="float64").dropna()
        if len(s_q4) == 0 or len(s_q1) == 0:
            raise DuLieuRongError("Mang diem nhom Q4 hoac Q1 rong.")
        return float(s_q4.mean() - s_q1.mean())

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
            gap_truoc: cac Gap_t (ket qua khoang_cach_q4_q1) tung nam giai doan truoc (2023, 2024).
            gap_sau: cac Gap_t tung nam giai doan sau (2025, 2026), chi thi sinh CT2018.
            so_ngay_chenh: so ngay giua tam hai giai doan, tinh tu cot ngay_thi.

        Tra ve:
            Tu dien gom gap_truoc, gap_sau (trung binh Gap_t cua giai doan), delta_gap
            va toc_do_moi_nam.

        Ngoai le:
            DuLieuRongError: khi gap_truoc hoac gap_sau rong.
            LoiDuLieuError: khi so_ngay_chenh khong duong.
        """
        s_truoc = pd.Series(gap_truoc, dtype="float64").dropna()
        s_sau = pd.Series(gap_sau, dtype="float64").dropna()
        if len(s_truoc) == 0 or len(s_sau) == 0:
            raise DuLieuRongError("Du lieu gap_truoc hoac gap_sau rong.")
        if so_ngay_chenh <= 0:
            raise LoiDuLieuError("so_ngay_chenh phai lon hon 0.")

        tb_truoc = float(s_truoc.mean())
        tb_sau = float(s_sau.mean())
        delta_gap = tb_sau - tb_truoc
        toc_do_moi_nam = delta_gap / (so_ngay_chenh / SO_NGAY_MOT_NAM)
        return {
            "gap_truoc": tb_truoc,
            "gap_sau": tb_sau,
            "delta_gap": delta_gap,
            "toc_do_moi_nam": toc_do_moi_nam,
        }

    @staticmethod
    def so_ngay_giua_hai_giai_doan(
        ngay_thi: pd.Series,
        nam_thi: pd.Series,
        giai_doan_truoc: list[int],
        giai_doan_sau: list[int],
    ) -> float:
        """Tinh so ngay giua diem giua thoi gian hai giai doan tu cot ngay_thi.

        Moi nam lay ngay thi dai dien (min theo nam_thi), tinh trung binh diem
        giua cua giai_doan_truoc va giai_doan_sau roi lay hieu theo ngay.

        Tham so:
            ngay_thi: chuoi moc ngay thi chinh thuc kieu datetime64[ns].
            nam_thi: chuoi nam thi tuong ung tung dong.
            giai_doan_truoc: danh sach nam thuoc giai doan truoc.
            giai_doan_sau: danh sach nam thuoc giai doan sau.

        Tra ve:
            So ngay chenh lech giua hai diem giua thoi gian (so thuc duong).

        Ngoai le:
            DuLieuRongError: khi ngay_thi hoac nam_thi rong.
            LoiDuLieuError: khi thieu ngay thi cua mot nam, nam_thi khong nguyen
                hoac so ngay <= 0.
        """
        if len(ngay_thi) == 0 or len(nam_thi) == 0:
            raise DuLieuRongError("Chuoi ngay_thi hoac nam_thi rong.")
        if len(ngay_thi) != len(nam_thi):
            raise LoiDuLieuError(
                f"ngay_thi ({len(ngay_thi)}) va nam_thi ({len(nam_thi)}) lech do dai."
            )
        nam_truoc = [int(nam) for nam in giai_doan_truoc]
        nam_sau = [int(nam) for nam in giai_doan_sau]
        if not nam_truoc or not nam_sau:
            raise LoiDuLieuError("Danh sach nam cua mot giai doan dang rong.")

        # Ep kieu giu nguyen kieu so goc cua nam_thi (khong bang tam, khong mang
        # float64/object 4,44 trieu phan tu); gia tri hong -> NaT / <NA>.
        ngay = pd.to_datetime(pd.Series(ngay_thi), errors="coerce")
        nam = pd.to_numeric(pd.Series(nam_thi), errors="coerce")

        khoa_nam = (
            nam.array
            if isinstance(nam.dtype, pd.api.extensions.ExtensionDtype)
            else nam.to_numpy()
        )
        ngay_dai_dien = ngay.groupby(khoa_nam).min().dropna()
        nam_nhom = np.asarray(ngay_dai_dien.index, dtype=np.float64)
        if np.any(nam_nhom % 1 != 0):
            raise LoiDuLieuError("Cot nam_thi co gia tri khong nguyen.", ten_cot="nam_thi")
        ngay_dai_dien.index = nam_nhom.astype(np.int64)
        thieu = [n for n in dict.fromkeys(nam_truoc + nam_sau) if n not in ngay_dai_dien.index]
        if thieu:
            raise LoiDuLieuError(
                f"Thieu ngay_thi cua nam: {', '.join(map(str, thieu))}.",
                ten_cot="ngay_thi",
            )

        diem_giua_truoc = ngay_dai_dien.loc[nam_truoc].mean()
        diem_giua_sau = ngay_dai_dien.loc[nam_sau].mean()
        so_ngay_chenh = float((diem_giua_sau - diem_giua_truoc) / pd.Timedelta(days=1))
        if not so_ngay_chenh > 0:
            raise LoiDuLieuError(
                f"Diem giua ngay_thi hai giai doan khong tang (chenh {so_ngay_chenh} ngay).",
                ten_cot="ngay_thi",
            )
        return so_ngay_chenh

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
        mang = np.asarray(diem, dtype=np.float64)
        mang = mang[~np.isnan(mang)]
        if mang.size == 0:
            raise DuLieuRongError("Mang diem rong, khong the tinh do phan tan.")
        # Mot lan goi np.percentile cho ca 5 moc: NumPy chi phan hoach mang mot lan.
        p10, p25, p50, p75, p90 = np.percentile(mang, [10.0, 25.0, 50.0, 75.0, 90.0])
        return {
            "p10": float(p10),
            "p25": float(p25),
            "p50": float(p50),
            "p75": float(p75),
            "p90": float(p90),
            "iqr": float(p75 - p25),
            "khoang_p90_p10": float(p90 - p10),
        }

    @staticmethod
    def he_so_gini(diem: np.ndarray) -> float:
        """Tinh he so Gini phu tro G = 2*sum(i*x_i) / (n*sum(x_i)) - (n + 1) / n.

        Tham so:
            diem: mang diem khong am, da bo gia tri thieu (ham tu sap xep tang dan).

        Tra ve:
            He so Gini trong doan [0, 1]; NaN khi tong diem bang 0.

        Ngoai le:
            DuLieuRongError: khi mang diem rong.
            LoiDuLieuError: khi mang co gia tri am.
        """
        mang = np.asarray(diem, dtype=np.float64)
        mang = mang[~np.isnan(mang)]
        if mang.size == 0:
            raise DuLieuRongError("Mang diem rong, khong the tinh he so Gini.")
        if np.any(mang < 0):
            raise LoiDuLieuError("Khong the tinh he so Gini khi mang co diem am.")
        tong = float(np.sum(mang))
        if tong == 0.0:
            return float("nan")
        n = mang.size
        mang_sap = np.sort(mang)
        chi_so = np.arange(1, n + 1, dtype=np.float64)
        gini = (2.0 * float(np.sum(chi_so * mang_sap))) / (n * tong) - (n + 1.0) / n
        # Chan sai so lam tron dau phay dong (vd -1e-16 khi moi diem bang nhau).
        return float(np.clip(gini, 0.0, 1.0))

    @staticmethod
    def _mang_so_thuc(du_lieu: Any, ten: str) -> np.ndarray:
        """Ep list, ndarray, Series hoac DataFrame ve ndarray float64, doi <NA>/None thanh NaN.

        Tham so:
            du_lieu: day so hoac ma tran so (cho phep kieu Float32 co <NA> cua pandas).
            ten: ten mang dung trong thong diep loi.

        Tra ve:
            Mang NumPy float64 cung so chieu voi du lieu dau vao.

        Ngoai le:
            LoiDuLieuError: khi co phan tu khong doi duoc sang so thuc.
        """
        try:
            mang = np.asarray(du_lieu)
            if mang.dtype == object:
                # Mang object (vd chua pd.NA) khong ep thang sang float64 duoc.
                mang = np.where(pd.isna(mang), np.nan, mang)
            return mang.astype(np.float64)
        except (TypeError, ValueError) as loi:
            raise LoiDuLieuError(f"Mang {ten} chua gia tri khong phai so: {loi}") from loi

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
            LoiDuLieuError: khi dau vao khong phai ma tran 1-2 chieu, khong co cot mon nao
                hoac chua gia tri khong phai so.
        """
        ma_tran = BoChiSoBatBinhDang._mang_so_thuc(diem_nhom, "diem_nhom")
        if ma_tran.ndim == 1:
            ma_tran = ma_tran.reshape(-1, 1)
        if ma_tran.ndim != 2:
            raise LoiDuLieuError("diem_nhom phai la mang 1 hoac 2 chieu (thi sinh x mon).")
        if ma_tran.shape[0] == 0:
            raise DuLieuRongError("Ma tran diem nhom linh vuc khong co thi sinh nao.")
        if ma_tran.shape[1] == 0:
            raise LoiDuLieuError("Nhom linh vuc khong co cot mon nao.")
        # Hang co it nhat mot o khong NaN -> thi sinh co du thi nhom linh vuc nay.
        co_du_thi = ~np.isnan(ma_tran).all(axis=1)
        return float(co_du_thi.mean())

    @staticmethod
    def ty_trong_chon_mon(luot_dang_ky: np.ndarray) -> np.ndarray:
        """Tinh ty trong s_m = luot_m / tong luot cua tung mon tu chon.

        Dung chung cho HHI va cho Delta s_m (2026 so voi 2025).

        Tham so:
            luot_dang_ky: so luot dang ky tung mon tu chon (Cong nghe da gop 2 cot nguon).

        Tra ve:
            Mang float64 cung do dai, tong bang 1.

        Ngoai le:
            DuLieuRongError: khi mang rong hoac tong so luot dang ky bang 0.
            LoiDuLieuError: khi co luot am, NaN hoac vo cuc.
        """
        luot = BoChiSoBatBinhDang._mang_so_thuc(luot_dang_ky, "luot_dang_ky").ravel()
        if luot.size == 0:
            raise DuLieuRongError("Khong co mon tu chon nao de tinh ty trong.")
        if not np.all(np.isfinite(luot)):
            raise LoiDuLieuError("So luot dang ky co gia tri thieu hoac vo cuc.")
        if np.any(luot < 0):
            raise LoiDuLieuError("So luot dang ky khong duoc am.")
        tong = float(luot.sum())
        if tong == 0.0:
            raise DuLieuRongError("Tong so luot dang ky cac mon tu chon bang 0.")
        return luot / tong

    @staticmethod
    def chi_so_da_dang_chon_mon(luot_dang_ky: np.ndarray) -> dict[str, float]:
        """Tinh HHI = sum(s_m^2) va chi so da dang D = 1 - HHI tren cac mon tu chon CT 2018.

        Tham so:
            luot_dang_ky: so luot dang ky tung mon tu chon (Cong nghe da gop 2 cot nguon).

        Tra ve:
            Tu dien gom hhi va d_p.

        Ngoai le:
            DuLieuRongError: khi tong so luot dang ky bang 0.
            LoiDuLieuError: khi co luot am, NaN hoac vo cuc.
        """
        ty_trong = BoChiSoBatBinhDang.ty_trong_chon_mon(luot_dang_ky)
        # np.dot(s, s) = sum(s_m^2), khong sinh mang binh phuong tam.
        hhi = float(np.dot(ty_trong, ty_trong))
        return {"hhi": hhi, "d_p": 1.0 - hhi}

    # ----- Nhom chi so 4: tuong quan dia kinh te - ket qua thi -----

    @staticmethod
    def tuong_quan_co_trong_so(
        x: np.ndarray,
        y: np.ndarray,
        trong_so: np.ndarray,
    ) -> dict[str, float]:
        """Tinh he so tuong quan gia quyen r_w va do doc xu huong mo ta beta_1.

        r_w = Cov_w(x, y) / sqrt(Var_w(x) * Var_w(y)), beta_1 = Cov_w(x, y) / Var_w(x);
        tra ve NaN khi phuong sai bang 0 (r_w: Var_w(x) hoac Var_w(y); beta_1: Var_w(x)).
        Tinh tren cac tinh du ca x, y, trong_so va co trong so duong.

        Tham so:
            x: chi tieu cap tinh (thu nhap trieu dong/thang hoac ty le HS/GV).
            y: ket qua cap tinh (diem chung trung binh hoac ty le du thi).
            trong_so: so thi sinh cua tung tinh.

        Tra ve:
            Tu dien gom r_w va beta_1.

        Ngoai le:
            LoiDuLieuError: khi ba mang khong cung do dai hoac co trong so am.
            DuLieuRongError: khi co it hon 2 tinh hoac tong trong so bang 0.
        """
        mang_x = BoChiSoBatBinhDang._mang_so_thuc(x, "x").ravel()
        mang_y = BoChiSoBatBinhDang._mang_so_thuc(y, "y").ravel()
        mang_w = BoChiSoBatBinhDang._mang_so_thuc(trong_so, "trong_so").ravel()
        if not mang_x.size == mang_y.size == mang_w.size:
            raise LoiDuLieuError(
                f"x ({mang_x.size}), y ({mang_y.size}) va trong_so ({mang_w.size}) lech do dai."
            )
        # Bo tinh thieu so lieu theo cap (vd HS/GV ky 2023), roi bo tinh trong so 0.
        hop_le = np.isfinite(mang_x) & np.isfinite(mang_y) & np.isfinite(mang_w)
        mang_x, mang_y, mang_w = mang_x[hop_le], mang_y[hop_le], mang_w[hop_le]
        if np.any(mang_w < 0):
            raise LoiDuLieuError("Trong so (so thi sinh) khong duoc am.")
        duong = mang_w > 0
        if int(duong.sum()) < 2:
            raise DuLieuRongError("Can it nhat 2 tinh co du so lieu va trong so duong.")
        mang_x, mang_y, mang_w = mang_x[duong], mang_y[duong], mang_w[duong]

        lech_x = mang_x - np.average(mang_x, weights=mang_w)
        lech_y = mang_y - np.average(mang_y, weights=mang_w)
        cov_w = float(np.average(lech_x * lech_y, weights=mang_w))
        var_x = float(np.average(lech_x * lech_x, weights=mang_w))
        var_y = float(np.average(lech_y * lech_y, weights=mang_w))
        # So sanh ptp == 0 thay cho var == 0: tranh var ~ 1e-33 do sai so lam tron.
        x_khong_doi = bool(np.ptp(mang_x) == 0)
        y_khong_doi = bool(np.ptp(mang_y) == 0)
        beta_1 = float("nan") if x_khong_doi else cov_w / var_x
        if x_khong_doi or y_khong_doi:
            r_w = float("nan")
        else:
            r_w = float(np.clip(cov_w / np.sqrt(var_x * var_y), -1.0, 1.0))
        return {"r_w": r_w, "beta_1": beta_1}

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
            LoiDuLieuError: khi hai mang khong cung do dai hoac co gia tri vo cuc.
        """
        mang_tn = BoChiSoBatBinhDang._mang_so_thuc(thu_nhap, "thu_nhap").ravel()
        mang_hs = BoChiSoBatBinhDang._mang_so_thuc(ty_le_hs_gv, "ty_le_hs_gv").ravel()
        if mang_tn.size == 0 or mang_hs.size == 0:
            raise DuLieuRongError("Mang thu nhap hoac ty le HS/GV rong.")
        if mang_tn.size != mang_hs.size:
            raise LoiDuLieuError(
                f"thu_nhap ({mang_tn.size}) va ty_le_hs_gv ({mang_hs.size}) lech do dai."
            )
        if np.any(np.isinf(mang_tn)) or np.any(np.isinf(mang_hs)):
            raise LoiDuLieuError("Thu nhap hoac ty le HS/GV co gia tri vo cuc.")
        sei = np.full(mang_tn.size, np.nan, dtype=np.float64)
        # Nam co mot cot toan NaN (vd HS/GV ky 2023): khong chuan hoa duoc, tra NaN.
        if np.isnan(mang_tn).all() or np.isnan(mang_hs).all():
            logger.warning(
                "tinh_sei: thu nhap hoac ty le HS/GV toan NaN (%d tinh), SEI = NaN.",
                mang_tn.size,
            )
            return sei
        # StandardScaler chuan hoa tung cot doc lap, bo qua NaN khi fit va giu NaN khi
        # transform; cot hang so co scale = 1 nen Z = 0 thay vi chia cho 0.
        z = StandardScaler().fit_transform(np.column_stack([mang_tn, mang_hs]))
        sei[:] = (z[:, 0] - z[:, 1]) / 2.0
        logger.debug(
            "tinh_sei: %d tinh, %d tinh co SEI.", sei.size, int(np.isfinite(sei).sum())
        )
        return sei


class BoPhanTich:
    """Dieu phoi kiem tra df, gom nhom va goi BoChiSoBatBinhDang theo tham so cau hinh.

    Quan he chua: mot CauHinh (doc qua property cau_hinh) va mot BoChiSoBatBinhDang.

    Tham so:
        cau_hinh: CauHinh dung chung voi BoVeBieuDo (mac dinh doc cau_hinh.yaml).
        bo_chi_so: BoChiSoBatBinhDang (mac dinh tao moi).

    Tra ve:
        Doi tuong BoPhanTich; ket qua chinh lay qua tong_hop va tra_loi_cau_hoi.

    Ngoai le:
        LoiCauHinhError: khi cau hinh chua nap hoac sai kieu.
        DuLieuRongError, ThieuCotError: khi df vi pham hop dong luoc do.
    """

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
        # So lieu minh bach cua cac buoc chuan bi (song song voi logger), doc qua property.
        self._thong_ke_chuan_bi: dict[str, Any] = {}

    @property
    def thong_ke_chuan_bi(self) -> dict[str, Any]:
        """Tra ve ban sao so lieu minh bach cua lan goi gan nhat moi buoc chuan bi du lieu.

        Gom cac khoa: diem_mon_chung (so thi sinh du/thieu mon), nhom_thu_nhap (so tinh,
        so nhom thuc te, so dong khong co nhom), pham_vi_giai_doan (so dong moi giai doan,
        so dong ngoai pham vi, so thi sinh tu do)/
        Tham so:
            Khong co.

        Tra ve:
            Tu dien long nhau; rong neu chua goi buoc chuan bi nao.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return {khoa: dict(gia_tri) for khoa, gia_tri in self._thong_ke_chuan_bi.items()}

    @property
    def cau_hinh(self) -> CauHinh:
        """Tra ve doi tuong CauHinh dang dung, de BoVeBieuDo dung chung mot cau hinh.

        Tham so:
            Khong co.

        Tra ve:
            Doi tuong CauHinh da nap.

        Ngoai le:
            LoiCauHinhError: khi BoPhanTich chua nap duoc CauHinh hop le.
        """
        if not isinstance(self._cau_hinh, CauHinh):
            raise LoiCauHinhError("BoPhanTich chua nap cau hinh tu cau_hinh.yaml.")
        return self._cau_hinh

    @property
    def tham_so(self) -> dict[str, Any]:
        """Tra ve ban sao khoi `phan_tich` trong cau_hinh.yaml.

        Tham so:
            Khong co.

        Tra ve:
            Tu dien tham so phan tich (rong neu cau hinh chua khai bao khoi nay).

        Ngoai le:
            LoiCauHinhError: khi chua nap cau hinh hoac khoi `phan_tich` khong phai tu dien.
        """
        khoi = self.cau_hinh.lay("phan_tich") or {}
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
    def kiem_tra_df(
        df: pd.DataFrame,
        cot_bat_buoc: list[str],
        cot_khong_toan_thieu: list[str] | None = None,
    ) -> None:
        """Kiem tra df khong rong, du cot bat buoc va khong co cot bat buoc toan thieu.

        Tham so:
            df: bang du lieu can kiem tra.
            cot_bat_buoc: danh sach ten cot phai co trong df.
            cot_khong_toan_thieu: danh sach ten cot khong duoc toan gia tri thieu.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            DuLieuRongError: khi df khong co dong nao.
            ThieuCotError: khi df thieu it nhat mot cot trong cot_bat_buoc.
            CotToanThieuError: khi mot cot trong cot_khong_toan_thieu toan NA/rong.
        """
        if df.empty:
            logger.error("kiem_tra_df: bang du lieu dau vao rong.")
            raise DuLieuRongError("Bang du lieu dau vao rong, khong the phan tich.")
        thieu = [cot for cot in cot_bat_buoc if cot not in df.columns]
        if thieu:
            logger.error("kiem_tra_df: thieu cot bat buoc %s.", thieu)
            raise ThieuCotError(f"Bang du lieu thieu cot bat buoc: {', '.join(thieu)}")
        for cot in cot_khong_toan_thieu or []:
            if cot not in df.columns:
                continue
            chuoi = df[cot]
            if isinstance(chuoi.dtype, pd.CategoricalDtype):
                # Kiem tren danh muc (vai nhan) thay vi astype(str) tung o (~1 s / 4,44 tr dong):
                # toan thieu khi khong co o nao tro toi mot nhan khac rong.
                ma = chuoi.cat.codes.to_numpy()
                so_lan = np.bincount(ma[ma >= 0], minlength=len(chuoi.cat.categories))
                nhan_rong = chuoi.cat.categories.astype(str).str.strip() == ""
                toan_thieu = not bool(np.any((so_lan > 0) & ~np.asarray(nhan_rong)))
            elif pd.api.types.is_string_dtype(chuoi) or chuoi.dtype == object:
                toan_thieu = bool((chuoi.isna() | (chuoi.astype(str).str.strip() == "")).all())
            else:
                toan_thieu = bool(chuoi.isna().all())
            if toan_thieu:
                logger.error("kiem_tra_df: cot %s toan gia tri thieu.", cot)
                raise CotToanThieuError(
                    f"Cot bat buoc toan gia tri thieu: {cot}",
                    ten_cot=cot,
                )

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tong hop so thi sinh va thong ke mo ta diem mon chung theo danh sach cot chi dinh.

        Moi nhom (groupby(theo, observed=True)) cho mot dong gom: so_thi_sinh (so dong),
        so_du_mon_chung, so_thieu_mot_mon (co diem it nhat 1 mon chung nhung khong du),
        so_thieu_toan_bo, diem_tb_mon_chung (chi thi sinh du cac mon chung) va
        diem_tb_<mon> cua tung mon chung (thi sinh co diem mon do). Dong co khoa nhom
        thieu (<NA>) khong vao nhom nao; so dong nay ghi o thong_ke_chuan_bi["tong_hop"].
        Khong sua df dau vao, khong ghi tep.

        Tham so:
            df: bang du lieu da lam sach, tu chua (co cac cot phan_tich.cot_mon_chung).
            theo: danh sach ten cot dung de nhom (vd ["nam_thi"], ["nam_thi", "ma_vung_6"]).

        Tra ve:
            Bang moi, moi dong la mot nhom (sap tang theo khoa) kem cac cot thong ke mo ta.

        Ngoai le:
            DuLieuRongError: khi df rong.
            ThieuCotError: khi mot cot trong `theo` hoac cot mon chung khong co trong df.
            CotToanThieuError: khi cot trong `theo` hoac cot mon chung co mat toan thieu.
            LoiDuLieuError: khi `theo` rong, co ten trung hoac trung ten cot thong ke.
            LoiCauHinhError: khi cau hinh thieu hoac rong khoa cot_mon_chung.
        """
        theo = [theo] if isinstance(theo, str) else [str(cot) for cot in theo]
        if not theo:
            raise LoiDuLieuError("Danh sach cot nhom 'theo' dang rong.")
        if len(set(theo)) != len(theo):
            raise LoiDuLieuError(f"Danh sach cot nhom 'theo' co ten trung: {theo}.")

        cot_mon_chung, ma_tran = self._ma_tran_mon_chung(df, kiem_them=theo)
        ten_tb_mon = [f"diem_tb_{cot.removeprefix('diem_')}" for cot in cot_mon_chung]
        cot_thong_ke = [
            "so_thi_sinh",
            "so_du_mon_chung",
            "so_thieu_mot_mon",
            "so_thieu_toan_bo",
            "diem_tb_mon_chung",
            *ten_tb_mon,
        ]
        trung_ten = sorted(set(theo) & set(cot_thong_ke))
        if trung_ten:
            raise LoiDuLieuError(f"Cot nhom trung ten cot thong ke: {', '.join(trung_ten)}.")

        # Moi dai luong tinh mot lan bang NumPy tren ca bang, groupby chi con cong/trung binh.
        co_diem = ~np.isnan(ma_tran)
        so_mon_co_diem = co_diem.sum(axis=1)
        du_mon = so_mon_co_diem == len(cot_mon_chung)
        diem_chung = np.full(len(df), np.nan, dtype=np.float64)
        diem_chung[du_mon] = ma_tran[du_mon].mean(axis=1)

        gia_tri: dict[str, np.ndarray] = {
            "_du": du_mon,
            "_thieu_mot": (so_mon_co_diem > 0) & ~du_mon,
            "_thieu_toan_bo": so_mon_co_diem == 0,
            "_diem_chung": diem_chung,
        }
        for chi_so, ten in enumerate(ten_tb_mon):
            gia_tri[f"_{ten}"] = ma_tran[:, chi_so]
        khung = pd.DataFrame(gia_tri, index=df.index)

        # Nhom theo cac Series cua df (khong sao chep cot khoa vao khung tam).
        khoa = [df[cot] for cot in theo]
        bang = khung.groupby(khoa, observed=True, sort=True).agg(
            so_thi_sinh=("_du", "size"),
            so_du_mon_chung=("_du", "sum"),
            so_thieu_mot_mon=("_thieu_mot", "sum"),
            so_thieu_toan_bo=("_thieu_toan_bo", "sum"),
            diem_tb_mon_chung=("_diem_chung", "mean"),
            **{ten: (f"_{ten}", "mean") for ten in ten_tb_mon},
        )
        bang = bang.reset_index()
        for cot in cot_thong_ke[:4]:
            bang[cot] = bang[cot].astype(np.int64)

        so_dong_vao_nhom = int(bang["so_thi_sinh"].sum())
        thong_ke = {
            "theo": list(theo),
            "so_nhom": int(len(bang)),
            "so_dong_vao_nhom": so_dong_vao_nhom,
            "so_dong_khoa_thieu": int(len(df) - so_dong_vao_nhom),
        }
        self._thong_ke_chuan_bi["tong_hop"] = thong_ke
        logger.info(
            "tong_hop theo %s: %d nhom, %d dong vao nhom, %d dong khoa thieu.",
            theo,
            thong_ke["so_nhom"],
            so_dong_vao_nhom,
            thong_ke["so_dong_khoa_thieu"],
        )
        return bang[theo + cot_thong_ke]

    def tra_loi_cau_hoi(self, df: pd.DataFrame) -> dict[str, object]:
        """Tinh bo chi so tra loi cau hoi phan tich voi khoa lay tu cac_chi_so_chinh.

        Tham so:
            df: bang du lieu da lam sach, tu chua (co cot ngay_thi kieu datetime64[ns]).

        Tra ve:
            Tu dien ten chi so -> gia tri, dung de ghi khoi ket_qua cua tom_tat.json.

        Ngoai le:
            DuLieuRongError: khi df rong.
            ThieuCotError: khi df thieu cot theo hop dong luoc do.
            CotToanThieuError: khi cot bat buoc (sbd, diem_toan, diem_ngu_van) toan thieu.
            LoiCauHinhError: khi cau hinh thieu danh sach khoa chi so chinh.
        """
        self.kiem_tra_df(
            df,
            [],
            cot_khong_toan_thieu=["sbd", "diem_toan", "diem_ngu_van"],
        )
        raise NotImplementedError("Cai dat tra_loi_cau_hoi o Dot 3")

    # ----- Chuan bi du lieu: diem mon chung, nhom thu nhap co dinh, pham vi giai doan -----

    def _lay_tham_so(self, *cac_khoa: str) -> dict[str, Any]:
        """Lay khoi phan_tich va kiem tra du cac khoa bat buoc.

        Tham so:
            cac_khoa: ten cac khoa bat buoc trong khoi phan_tich cua cau_hinh.yaml.

        Tra ve:
            Ban sao tu dien tham so phan tich.

        Ngoai le:
            LoiCauHinhError: khi thieu mot khoa bat buoc.
        """
        tham_so = self.tham_so
        for khoa in cac_khoa:
            if khoa not in tham_so:
                raise LoiCauHinhError(f"Thieu khoa 'phan_tich.{khoa}' trong cau_hinh.yaml.")
        return tham_so

    def tinh_diem_mon_chung(self, df: pd.DataFrame) -> pd.Series:
        """Tinh diem mon chung = trung binh cac cot phan_tich.cot_mon_chung (Toan, Ngu van).

        Chi tinh tren dong du diem tat ca mon chung; dong thieu it nhat mot mon nhan NaN.
        So thi sinh du mon, thieu mot phan va thieu toan bo duoc luu vao
        thong_ke_chuan_bi["diem_mon_chung"] de minh bach bao cao. Khong sua df dau vao.

        Tham so:
            df: bang du lieu da lam sach co cac cot diem mon chung.

        Tra ve:
            Series float64 ten diem_mon_chung, cung chi muc voi df.

        Ngoai le:
            LoiCauHinhError: khi thieu hoac rong khoa cot_mon_chung.
            DuLieuRongError: khi df rong.
            ThieuCotError: khi df thieu cot diem mon chung.
        """
        logger.info("Buoc tinh_diem_mon_chung: bat dau tren %d dong.", len(df))
        diem_chung, dem = self._diem_mon_chung_va_dem(df)
        self._thong_ke_chuan_bi["diem_mon_chung"] = dem
        logger.info(
            "tinh_diem_mon_chung: %d du mon, %d thieu mot phan, %d thieu toan bo.",
            dem["so_du_mon"],
            dem["so_thieu_mot_phan"],
            dem["so_thieu_toan_bo"],
        )
        return diem_chung

    def _ma_tran_mon_chung(
        self, df: pd.DataFrame, kiem_them: list[str] | None = None
    ) -> tuple[list[str], np.ndarray]:
        """Kiem tra df roi dung ma tran diem n thi sinh x k mon chung (float64, thieu -> NaN).

        Tham so:
            df: bang du lieu co cac cot phan_tich.cot_mon_chung.
            kiem_them: cot can kiem them (vd cot nhom cua tong_hop); khi co, ca cot nay lan
                cot mon chung deu phai co mat va khong duoc toan thieu.

        Tra ve:
            Cap (danh sach cot mon chung, ma tran float64 n x k).

        Ngoai le:
            LoiCauHinhError: khi thieu hoac rong khoa cot_mon_chung.
            DuLieuRongError: khi df rong.
            ThieuCotError: khi df thieu cot mon chung hoac cot kiem_them.
            CotToanThieuError: khi co kiem_them va mot cot can kiem toan thieu.
        """
        cot_mon_chung = [str(cot) for cot in self._lay_tham_so("cot_mon_chung")["cot_mon_chung"]]
        if not cot_mon_chung:
            raise LoiCauHinhError("Khoa 'phan_tich.cot_mon_chung' dang rong.")
        if kiem_them is None:
            self.kiem_tra_df(df, cot_mon_chung)
        else:
            cot_kiem = list(kiem_them) + cot_mon_chung
            self.kiem_tra_df(df, cot_kiem, cot_khong_toan_thieu=cot_kiem)

        # Ma tran n thi sinh x k mon (float64, o thieu -> NaN), tinh hoan toan bang NumPy.
        ma_tran = np.column_stack(
            [
                pd.to_numeric(df[cot], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
                for cot in cot_mon_chung
            ]
        )
        return cot_mon_chung, ma_tran

    def _diem_mon_chung_va_dem(self, df: pd.DataFrame) -> tuple[pd.Series, dict[str, int]]:
        """Tinh diem mon chung va dem so thi sinh theo muc du mon, khong ghi thong ke.

        Tham so:
            df: bang du lieu co cac cot diem mon chung.

        Tra ve:
            Cap (Series diem_mon_chung, tu dien dem so_du_mon, so_thieu_mot_phan,
            so_thieu_toan_bo).

        Ngoai le:
            LoiCauHinhError, DuLieuRongError, ThieuCotError: nhu tinh_diem_mon_chung.
        """
        _, ma_tran = self._ma_tran_mon_chung(df)
        co_diem = ~np.isnan(ma_tran)
        du_tat_ca_mon = co_diem.all(axis=1)
        diem_chung = np.full(len(df), np.nan, dtype=np.float64)
        diem_chung[du_tat_ca_mon] = ma_tran[du_tat_ca_mon].mean(axis=1)

        so_mon_co_diem = co_diem.sum(axis=1)
        dem = {
            "so_du_mon": int(du_tat_ca_mon.sum()),
            "so_thieu_mot_phan": int(((so_mon_co_diem > 0) & ~du_tat_ca_mon).sum()),
            "so_thieu_toan_bo": int((so_mon_co_diem == 0).sum()),
        }
        return pd.Series(diem_chung, index=df.index, name="diem_mon_chung"), dem

    def gan_nhom_thu_nhap_co_dinh(self, df: pd.DataFrame) -> pd.Series:
        """Chia 34 tinh thanh Q1..Qk bang pd.qcut mot lan theo ky co so, gan co dinh 4 nam.

        Thu nhap moi tinh = trung binh thu_nhap_bq_thang cac nam phan_tich.nam_co_so_chia_nhom,
        moi (ma_tinh_34, nam_thi) chi lay mot gia tri de moi nam co trong so bang nhau.
        Neu duplicates="drop" lam giam so bin (mau nho), nhan rut gon con Q1..Qm. So tinh,
        so nhom thuc te va so dong khong co nhom duoc luu vao thong_ke_chuan_bi["nhom_thu_nhap"].

        Tham so:
            df: bang du lieu co ma_tinh_34, nam_thi va thu_nhap_bq_thang.

        Tra ve:
            Series categorical co thu tu ten nhom_thu_nhap (Q1 thap nhat), cung chi muc voi df;
            <NA> o tinh khong co thu nhap ky co so.

        Ngoai le:
            LoiCauHinhError: khi thieu khoa hoac so_nhom_phan_vi_thu_nhap < 2.
            DuLieuRongError: khi df rong hoac co it hon 2 tinh co thu nhap ky co so.
            ThieuCotError: khi df thieu cot bat buoc.
            LoiDuLieuError: khi thu nhap cac tinh trung nhau, khong tao duoc 2 nhom.
        """
        logger.info("Buoc gan_nhom_thu_nhap_co_dinh: bat dau tren %d dong.", len(df))
        tham_so = self._lay_tham_so("nam_co_so_chia_nhom", "so_nhom_phan_vi_thu_nhap")
        self.kiem_tra_df(df, ["ma_tinh_34", "nam_thi", "thu_nhap_bq_thang"])
        nam_co_so = [int(nam) for nam in tham_so["nam_co_so_chia_nhom"]]
        so_nhom = int(tham_so["so_nhom_phan_vi_thu_nhap"])
        if so_nhom < 2:
            raise LoiCauHinhError("'phan_tich.so_nhom_phan_vi_thu_nhap' phai >= 2.")

        ky_co_so = pd.DataFrame(
            {
                "ma_tinh_34": df["ma_tinh_34"],
                "nam_thi": pd.to_numeric(df["nam_thi"], errors="coerce"),
                "thu_nhap": pd.to_numeric(df["thu_nhap_bq_thang"], errors="coerce"),
            }
        )
        ky_co_so = (
            ky_co_so[ky_co_so["nam_thi"].isin(nam_co_so)]
            .dropna(subset=["ma_tinh_34", "thu_nhap"])
            .drop_duplicates(["ma_tinh_34", "nam_thi"])
        )
        thu_nhap_tinh = ky_co_so.groupby("ma_tinh_34")["thu_nhap"].mean()
        if len(thu_nhap_tinh) < 2:
            raise DuLieuRongError("Can it nhat 2 tinh co thu nhap ky co so de chia nhom.")

        # labels=False + retbins: biet so bin thuc te sau duplicates="drop" roi moi dat nhan.
        ma_nhom, bien = pd.qcut(
            thu_nhap_tinh, q=so_nhom, labels=False, retbins=True, duplicates="drop"
        )
        so_nhom_thuc = len(bien) - 1
        if so_nhom_thuc < 2:
            raise LoiDuLieuError(
                "Thu nhap cac tinh trung nhau, khong chia duoc nhom.",
                ten_cot="thu_nhap_bq_thang",
            )
        if so_nhom_thuc < so_nhom:
            logger.warning(
                "gan_nhom_thu_nhap_co_dinh: qcut duplicates='drop' giam tu %d xuong %d nhom.",
                so_nhom,
                so_nhom_thuc,
            )
        nhan = [f"Q{i}" for i in range(1, so_nhom_thuc + 1)]
        nhom_theo_tinh = ma_nhom.map(lambda chi_so: nhan[int(chi_so)])
        nhom = df["ma_tinh_34"].map(nhom_theo_tinh)
        thong_ke = {
            "so_tinh": int(len(nhom_theo_tinh)),
            "so_nhom_yeu_cau": so_nhom,
            "so_nhom_thuc_te": int(so_nhom_thuc),
            "so_dong_khong_co_nhom": int(nhom.isna().sum()),
        }
        self._thong_ke_chuan_bi["nhom_thu_nhap"] = thong_ke
        logger.info(
            "gan_nhom_thu_nhap_co_dinh: %d tinh (ky co so %s) chia %d nhom, "
            "%d dong khong co nhom.",
            thong_ke["so_tinh"],
            nam_co_so,
            so_nhom_thuc,
            thong_ke["so_dong_khong_co_nhom"],
        )
        if thong_ke["so_dong_khong_co_nhom"]:
            logger.warning(
                "gan_nhom_thu_nhap_co_dinh: %d dong thuoc tinh khong co thu nhap ky co so.",
                thong_ke["so_dong_khong_co_nhom"],
            )
        return nhom.astype(pd.CategoricalDtype(nhan, ordered=True)).rename("nhom_thu_nhap")

    def tach_pham_vi_giai_doan(
        self, df: pd.DataFrame
    ) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
        """Tach df thanh giai doan truoc, giai doan sau (chi CT2018) va thong ke thi sinh tu do.

        Thi sinh giai doan sau khac he_chuong_trinh_giai_doan_sau (tep 2025-ct2006) khong
        vao df_sau, chi thong ke phu so luong va diem trung binh de dua vao bao cao.

        Tham so:
            df: bang du lieu co nam_thi, he_chuong_trinh va cac cot diem mon chung.

        Tra ve:
            Bo (df_truoc, df_sau, thong_ke_tu_do); hai bang la ban sao, df goc khong doi.

        Ngoai le:
            LoiCauHinhError: khi thieu khoa giai doan hoac he chuong trinh.
            DuLieuRongError: khi df rong hoac mot giai doan khong co thi sinh.
            ThieuCotError: khi df thieu nam_thi hoac he_chuong_trinh.
        """
        logger.info("Buoc tach_pham_vi_giai_doan: bat dau tren %d dong.", len(df))
        tham_so = self._lay_tham_so(
            "giai_doan_truoc", "giai_doan_sau", "he_chuong_trinh_giai_doan_sau"
        )
        self.kiem_tra_df(df, ["nam_thi", "he_chuong_trinh"])
        nam_truoc = [int(nam) for nam in tham_so["giai_doan_truoc"]]
        nam_sau = [int(nam) for nam in tham_so["giai_doan_sau"]]
        he_sau = str(tham_so["he_chuong_trinh_giai_doan_sau"]).strip().upper()

        nam = pd.to_numeric(df["nam_thi"], errors="coerce")
        he = df["he_chuong_trinh"].astype("string").str.strip().str.upper()
        la_truoc = nam.isin(nam_truoc).to_numpy(dtype=bool)
        la_sau = nam.isin(nam_sau).to_numpy(dtype=bool)
        la_he_sau = (he == he_sau).fillna(False).to_numpy(dtype=bool)

        df_truoc = df.loc[la_truoc].copy()
        df_sau = df.loc[la_sau & la_he_sau].copy()
        df_tu_do = df.loc[la_sau & ~la_he_sau]
        if df_truoc.empty or df_sau.empty:
            logger.error(
                "tach_pham_vi_giai_doan: giai doan truoc %d dong, giai doan sau %d dong.",
                len(df_truoc),
                len(df_sau),
            )
            raise DuLieuRongError("Giai doan truoc hoac giai doan sau khong co thi sinh.")

        thong_ke: dict[str, Any] = {
            "so_thi_sinh": int(len(df_tu_do)),
            "nam_thi": sorted(int(n) for n in nam[la_sau & ~la_he_sau].dropna().unique()),
            "he_chuong_trinh": sorted(str(h) for h in he[la_sau & ~la_he_sau].dropna().unique()),
            "so_thi_sinh_du_mon_chung": 0,
            "diem_tb_mon_chung": float("nan"),
        }
        if not df_tu_do.empty:
            # Dung ham noi bo de khong ghi de thong ke diem_mon_chung cua bang day du.
            diem_chung, _ = self._diem_mon_chung_va_dem(df_tu_do)
            thong_ke["so_thi_sinh_du_mon_chung"] = int(diem_chung.notna().sum())
            thong_ke["diem_tb_mon_chung"] = float(diem_chung.mean())
            for cot in self.tham_so["cot_mon_chung"]:
                ten = str(cot).removeprefix("diem_")
                thong_ke[f"diem_tb_{ten}"] = float(
                    pd.to_numeric(df_tu_do[cot], errors="coerce").mean()
                )
        pham_vi = {
            "so_dong_truoc": int(len(df_truoc)),
            "so_dong_sau": int(len(df_sau)),
            "so_thi_sinh_tu_do": int(len(df_tu_do)),
            "so_dong_ngoai_pham_vi": int((~la_truoc & ~la_sau).sum()),
        }
        self._thong_ke_chuan_bi["pham_vi_giai_doan"] = pham_vi
        logger.info(
            "tach_pham_vi_giai_doan: truoc %s = %d dong, sau %s (%s) = %d dong, "
            "tu do = %d, ngoai pham vi = %d.",
            nam_truoc,
            pham_vi["so_dong_truoc"],
            nam_sau,
            he_sau,
            pham_vi["so_dong_sau"],
            pham_vi["so_thi_sinh_tu_do"],
            pham_vi["so_dong_ngoai_pham_vi"],
        )
        return df_truoc, df_sau, thong_ke

    def _tinh_nhom_chi_so_1(self, df: pd.DataFrame) -> dict[str, float]:
        """Goi khoang_cach_q4_q1 cho tung nam roi truyen hai mang Gap_t vao hieu_so_khoang_cach.

        Giai doan sau chi giu he_chuong_trinh == phan_tich.he_chuong_trinh_giai_doan_sau
        (bo tep 2025-ct2006). Moi giai doan cho mot mang Gap_t, moi phan tu la mot nam.
        Khoang cach ngay tinh giua hai diem giua thoi gian cua ngay thi dai dien tung nam;
        nhom thu nhap cao nhat tu dong lay nhan Qk lon nhat (Q4, Q5...) so voi Q1.

        Tham so:
            df: bang du lieu da co cot nam_thi, he_chuong_trinh, ngay_thi, nhom_thu_nhap
                (Q1..Qk) va diem_mon_chung.

        Tra ve:
            Tu dien gom gap_truoc, gap_sau, delta_gap va toc_do_moi_nam.

        Ngoai le:
            LoiCauHinhError: khi cau hinh thieu khoa giai doan.
            DuLieuRongError: khi mot giai doan khong co du nhom Q1 va nhom cao nhat.
            LoiDuLieuError: khi thieu ngay_thi cua nam hoac diem giua ngay_thi khong tang.
        """
        logger.info("Buoc tinh nhom chi so 1: bat dau tren %d dong.", len(df))
        tham_so = self.tham_so
        for ten in ("giai_doan_truoc", "giai_doan_sau"):
            if ten not in tham_so:
                raise LoiCauHinhError(f"Thieu khoa 'phan_tich.{ten}' trong cau_hinh.yaml.")
        so_ngay = self._bo_chi_so.so_ngay_giua_hai_giai_doan(
            df["ngay_thi"],
            df["nam_thi"],
            list(tham_so["giai_doan_truoc"]),
            list(tham_so["giai_doan_sau"]),
        )
        gap: dict[str, np.ndarray] = {}
        for ten in ("giai_doan_truoc", "giai_doan_sau"):
            mau = df[df["nam_thi"].isin(tham_so[ten])]
            if ten == "giai_doan_sau":
                he_sau = tham_so.get("he_chuong_trinh_giai_doan_sau")
                mau = mau[mau["he_chuong_trinh"] == he_sau]
            gap_nam: list[float] = []
            for nam_thi, mau_nam in mau.groupby("nam_thi", sort=True):
                diem = mau_nam.groupby("nhom_thu_nhap", observed=True)["diem_mon_chung"]
                nhom_q = sorted(
                    (
                        str(k)
                        for k in diem.groups
                        if str(k).startswith("Q") and str(k)[1:].isdigit()
                    ),
                    key=lambda nhan: int(nhan[1:]),
                )
                if len(nhom_q) < 2:
                    raise DuLieuRongError(f"Mot nam cua {ten} khong co du 2 nhom thu nhap.")
                nhom_thap, nhom_cao = nhom_q[0], nhom_q[-1]
                gap_t = self._bo_chi_so.khoang_cach_q4_q1(
                    diem.get_group(nhom_cao).to_numpy(),
                    diem.get_group(nhom_thap).to_numpy(),
                )
                logger.info(
                    "Nhom chi so 1: nam %s Gap_t (%s - %s) = %.4f.",
                    nam_thi,
                    nhom_cao,
                    nhom_thap,
                    gap_t,
                )
                gap_nam.append(gap_t)
            gap[ten] = np.array(gap_nam, dtype=float)
        ket_qua = self._bo_chi_so.hieu_so_khoang_cach(
            gap["giai_doan_truoc"], gap["giai_doan_sau"], float(so_ngay)
        )
        logger.info(
            "Nhom chi so 1: so ngay chenh %.1f, gap truoc %.4f, gap sau %.4f, "
            "delta %.4f, toc do %.4f diem/nam.",
            so_ngay,
            ket_qua["gap_truoc"],
            ket_qua["gap_sau"],
            ket_qua["delta_gap"],
            ket_qua["toc_do_moi_nam"],
        )
        return ket_qua

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien doi tuong BoPhanTich.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi dang BoPhanTich(cau_hinh=...).

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return f"BoPhanTich(cau_hinh={self._cau_hinh!r})"


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh (vo mong goi BoPhanTich.tong_hop).

    Doc cau_hinh.yaml mac dinh qua CauHinh.tu_yaml(); khong sua df, khong ghi tep.

    Tham so:
        df: bang du lieu da lam sach, tu chua.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta (xem BoPhanTich.tong_hop).

    Ngoai le:
        DuLieuRongError: khi df rong.
        ThieuCotError: khi mot ten cot trong `theo` hoac cot mon chung khong co trong df.
        CotToanThieuError: khi cot trong `theo` hoac cot mon chung toan gia tri thieu.
        LoiDuLieuError: khi `theo` rong hoac co ten trung.
        LoiCauHinhError: khi khong doc duoc cau_hinh.yaml hoac thieu khoa cot_mon_chung.
    """
    return BoPhanTich(CauHinh.tu_yaml()).tong_hop(df, theo)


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