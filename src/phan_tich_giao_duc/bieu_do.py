"""Mo-dun ve 4 bieu do PNG (h1-h4) tra loi cau hoi phan tich tu df tu chua.

So tren hinh lay tu b1..b4 (BoPhanTich.tao_bang_ket_qua), cung nguon voi tom_tat.json;
rieng phan phoi diem h1 ve tren mau co dinh theo seed. Mau: Q1..Qk day tim nhat -> dam,
2 giai doan 2 mau phan loai co dinh (xanh, do), 9 mon tu chon moi mon 1 mau.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.colors import LinearSegmentedColormap, to_hex
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, PercentFormatter

from .cau_hinh import CauHinh
from .lop_co_so import DuLieuRongError, LoiCauHinhError, LoiDuLieuError
from .phan_tich import NHAN_SAU, NHAN_TRUOC, BoChiSoBatBinhDang, BoPhanTich

CAC_BIEU_DO: tuple[str, ...] = ("h1", "h2", "h3", "h4")
DPI_TOI_THIEU = 150

# Muc cham cua chu va khung truc (chu khong mang mau chuoi so lieu).
MAU_CHU = "#191919"
MAU_CHU_PHU = "#666666"
MAU_LUOI = "#e7e7e7"
MAU_TRUC = "#c2c2c2"
MAU_NEN = "#ffffff"
# Bang mau nhom chon: 9 mau sac + 1 xam. Hai giai doan lay 2 slot dau (xanh, do).
MAU_GIAI_DOAN = {NHAN_TRUOC: "#1A73E8", NHAN_SAU: "#D93025"}
# Day tim mot sac sinh tu #8430CE (pha trang 50% -> pha den 25%): Q1 nhat -> Qk dam.
MAU_NHOM_DAU_CUOI = ("#c298e6", "#63249b")
# 9 mon tu chon, moi mon 1 mau, giu dung thu tu bang goc (cap ke nhau da kiem
# tra phan biet duoc khi mu mau do - luc). Mon thu 10 tro di dung xam.
MAU_PHAN_LOAI = (
    "#1A73E8",
    "#D93025",
    "#F29900",
    "#1E8E3E",
    "#8430CE",
    "#007B83",
    "#E8710A",
    "#C2185B",
    "#3949AB",
)
MAU_KHAC = "#5F6368"
# Ten hien thi; khoa la ten trong cau_hinh.yaml, thieu thi hien nguyen ten khoa.
TEN_LINH_VUC = {
    "ngoai_ngu": "Ngoại ngữ",
    "khtn": "KHTN",
    "khxh": "KHXH",
    "tin_hoc_cong_nghe": "Tin học – Công nghệ",
}
TEN_MON = {
    "vat_ly": "Vật lý",
    "hoa_hoc": "Hóa học",
    "sinh_hoc": "Sinh học",
    "lich_su": "Lịch sử",
    "dia_ly": "Địa lý",
    "gdkt_pl": "GDKT&PL",
    "ngoai_ngu": "Ngoại ngữ",
    "tin_hoc": "Tin học",
    "cong_nghe": "Công nghệ",
}
# Ten hien thi 6 vung (khoa = ma_vung_6 trong cau_hinh.yaml); ma la thi hien nguyen ma.
TEN_VUNG = {
    "DBSH": "ĐBSH",
    "TDMNPB": "TD&MN phía Bắc",
    "BTB_DHMT": "BTB & DHMT",
    "TAY_NGUYEN": "Tây Nguyên",
    "DNB": "Đông Nam Bộ",
    "DBSCL": "ĐBSCL",
}
_MAU_NHAN_NHOM = re.compile(r"^Q\d+$")

# Logger cua mo-dun; handler (tep ket_qua/nhat_ky.log) do chay.py cau hinh.
logger = logging.getLogger(__name__)


class BoVeBieuDo:
    """Ve va luu 4 bieu do PNG, lay so lieu da tinh tu doi tuong BoPhanTich duoc chua ben trong.

    OO API (Figure truc tiep, khong pyplot). Muc 6.2: h2, h4 tach 2 subplot, khong twinx;
    co cau 9 mon ve cot chong 100%, khong ve tron; truc y khong tu 0 thi ghi chu tren nhan.

    Tham so:
        cau_hinh: CauHinh dung chung voi bo_phan_tich (mac dinh lay tu bo_phan_tich).
        bo_phan_tich: BoPhanTich cung cap so lieu (mac dinh tao moi).

    Tra ve:
        Doi tuong BoVeBieuDo; ve_tat_ca tra danh sach 4 duong dan PNG.

    Ngoai le:
        LoiCauHinhError: khi cau hinh khong dung chung hoac khoi dau_ra sai kieu.
        DuLieuRongError, ThieuCotError: khi df vi pham hop dong luoc do.
    """

    def __init__(
        self,
        cau_hinh: CauHinh | None = None,
        bo_phan_tich: BoPhanTich | None = None,
    ) -> None:
        """Khoi tao BoVeBieuDo dung chung mot cau hinh voi bo phan tich (quan he chua).

        Tham so:
            cau_hinh: cau hinh du an; mac dinh lay cau hinh cua bo_phan_tich, hoac doc
                cau_hinh.yaml tai goc du an neu ca hai deu None.
            bo_phan_tich: bo phan tich cung cap so lieu; mac dinh tao moi tu cau_hinh.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            LoiCauHinhError: khi khong doc duoc cau_hinh.yaml mac dinh, hoac khi cau_hinh
                truyen vao khac cau hinh dang dung trong bo_phan_tich.
        """
        if bo_phan_tich is None:
            bo_phan_tich = BoPhanTich(cau_hinh)
        elif cau_hinh is not None and cau_hinh is not bo_phan_tich.cau_hinh:
            raise LoiCauHinhError("BoVeBieuDo va BoPhanTich phai dung chung mot CauHinh.")
        self._bo_phan_tich = bo_phan_tich
        self._cau_hinh = bo_phan_tich.cau_hinh

    def _khoi_dau_ra(self) -> dict[str, Any]:
        """Tra ve ban sao khoi `dau_ra` trong cau_hinh.yaml.

        Tham so:
            Khong co.

        Tra ve:
            Tu dien khoi dau_ra (rong neu chua khai bao).

        Ngoai le:
            LoiCauHinhError: khi khoi `dau_ra` khong phai tu dien.
        """
        khoi = self._cau_hinh.lay("dau_ra") or {}
        if not isinstance(khoi, dict):
            raise LoiCauHinhError("Khoi 'dau_ra' trong cau_hinh.yaml phai la tu dien.")
        return dict(khoi)

    @property
    def dpi(self) -> int:
        """Tra ve do phan giai luu hinh khai bao o dau_ra.dpi (mac dinh DPI_TOI_THIEU).

        Tham so:
            Khong co.

        Tra ve:
            So nguyen dpi, khong nho hon DPI_TOI_THIEU.

        Ngoai le:
            LoiCauHinhError: khi dpi khong phai so nguyen hoac nho hon DPI_TOI_THIEU.
        """
        gia_tri = self._khoi_dau_ra().get("dpi", DPI_TOI_THIEU)
        if not isinstance(gia_tri, int) or isinstance(gia_tri, bool):
            raise LoiCauHinhError("Tham so 'dau_ra.dpi' phai la so nguyen.")
        if gia_tri < DPI_TOI_THIEU:
            raise LoiCauHinhError(f"Tham so 'dau_ra.dpi' phai tu {DPI_TOI_THIEU} tro len.")
        return gia_tri

    @property
    def co_mau_ve_phan_phoi(self) -> int:
        """Tra ve so thi sinh toi da lay mau de ve phan phoi (dau_ra.co_mau_ve_phan_phoi).

        Tham so:
            Khong co.

        Tra ve:
            So nguyen duong.

        Ngoai le:
            LoiCauHinhError: khi khoa thieu, khong phai so nguyen hoac khong duong.
        """
        gia_tri = self._khoi_dau_ra().get("co_mau_ve_phan_phoi")
        if not isinstance(gia_tri, int) or isinstance(gia_tri, bool) or gia_tri <= 0:
            raise LoiCauHinhError("Tham so 'dau_ra.co_mau_ve_phan_phoi' phai la so nguyen duong.")
        return gia_tri

    def _lay_mau_ve(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lay mau ngau nhien tai lap duoc (seed trong cau hinh) chi de ve phan phoi.

        Moi con so trong tom_tat.json va bang b1-b4 van tinh tren toan bo df.

        Tham so:
            df: bang du lieu da lam sach, tu chua.

        Tra ve:
            df nguyen ven neu so dong <= co_mau_ve_phan_phoi, nguoc lai la mau con
            giu thu tu dong goc.

        Ngoai le:
            LoiCauHinhError: khi seed hoac co_mau_ve_phan_phoi sai kieu.
        """
        co_mau = self.co_mau_ve_phan_phoi
        if len(df) <= co_mau:
            return df
        rng = np.random.default_rng(self._cau_hinh.seed)
        chi_so = np.sort(rng.choice(len(df), size=co_mau, replace=False))
        return df.iloc[chi_so]

    def duong_dan_hinh(self, thu_muc_ra: str | Path) -> dict[str, Path]:
        """Ghep ten tep PNG khai bao o dau_ra.bieu_do_png vao thu_muc_ra.

        Chi lay phan ten tep (Path.name) cua duong dan trong cau hinh, nen du cau hinh ghi
        "ket_qua/hinh/h1_....png" thi tep van chi nam trong thu_muc_ra.

        Tham so:
            thu_muc_ra: thu muc dich nhan cac tep PNG.

        Tra ve:
            Tu dien ma bieu do (h1..h4) -> duong dan tep PNG.

        Ngoai le:
            LoiCauHinhError: khi dau_ra.bieu_do_png khong phai tu dien.
        """
        ten_tep = self._khoi_dau_ra().get("bieu_do_png") or {}
        if not isinstance(ten_tep, dict):
            raise LoiCauHinhError("Khoi 'dau_ra.bieu_do_png' phai la tu dien ma -> ten tep.")
        thu_muc = Path(thu_muc_ra)
        return {ma: thu_muc / Path(ten_tep.get(ma, f"{ma}.png")).name for ma in CAC_BIEU_DO}

    def ve_tat_ca(self, df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
        """Ve lan luot 4 bieu do h1..h4 va luu vao thu_muc_ra.

        So lieu chuan bi dung mot lan (_chuan_bi_so_lieu) roi chia cho 4 hinh, tranh tinh
        lai b1..b4 bon lan tren 4,44 trieu dong.

        Tham so:
            df: bang du lieu da lam sach, tu chua.
            thu_muc_ra: thu muc dich; tu tao neu chua ton tai.

        Tra ve:
            Danh sach duong dan 4 tep PNG theo thu tu h1..h4.

        Ngoai le:
            DuLieuRongError: khi df rong.
            ThieuCotError: khi df thieu cot can cho mot bieu do.
            LoiCauHinhError: khi khoi dau_ra trong cau hinh sai kieu.
        """
        so_lieu = self._chuan_bi_so_lieu(df)
        duong_dan = self.duong_dan_hinh(thu_muc_ra)
        Path(thu_muc_ra).mkdir(parents=True, exist_ok=True)
        return [
            self._ve_h1_diem_chung_theo_nhom_thu_nhap(so_lieu, duong_dan["h1"]),
            self._ve_h2_dich_chuyen_chon_mon_va_hhi(so_lieu, duong_dan["h2"]),
            self._ve_h3_tuong_quan_thu_nhap_hs_gv(so_lieu, duong_dan["h3"]),
            self._ve_h4_khoang_cach_tinh_va_vung(so_lieu, duong_dan["h4"]),
        ]

    # ----- Chuan bi so lieu dung chung cho 4 hinh -----

    def _chuan_bi_so_lieu(self, df: pd.DataFrame) -> dict[str, Any]:
        """Tinh mot lan moi so lieu 4 hinh can: b1..b4, mau diem h1, co cau 9 mon cho h2.

        Pham vi giai doan giong het BoPhanTich: giai doan sau chi giu
        he_chuong_trinh_giai_doan_sau (bo tep 2025-ct2006). Khong sua df.

        Tham so:
            df: bang du lieu da lam sach, tu chua.

        Tra ve:
            Tu dien gom b1..b4 (DataFrame), mau_h1 (nam_thi, nhom_thu_nhap, diem_mon_chung),
            so_thi_sinh_h1 (so thi sinh trong pham vi truoc khi lay mau) va co_cau_9_mon
            (ty trong luot dang ky, chi muc Q1..Qk, giai doan sau); kem nhan_giai_doan,
            he_sau, nam_co_so, nam_dau_sau de ghi chu hinh theo cau hinh va du lieu.

        Ngoai le:
            DuLieuRongError: khi df rong hoac mot giai doan khong co thi sinh.
            ThieuCotError: khi df thieu cot theo hop dong luoc do.
            LoiCauHinhError: khi cau hinh thieu khoa giai doan hoac mon tu chon.
        """
        bpt = self._bo_phan_tich
        # tao_bang_ket_qua tu kiem df (rong, thieu cot, cot toan thieu) truoc khi tinh.
        so_lieu: dict[str, Any] = dict(bpt.tao_bang_ket_qua(df))
        tham_so = bpt.tham_so
        nam = pd.to_numeric(df["nam_thi"], errors="coerce")
        he = df["he_chuong_trinh"].astype("string").str.strip().str.upper()
        he_sau = str(tham_so["he_chuong_trinh_giai_doan_sau"]).strip().upper()
        la_truoc = nam.isin([int(n) for n in tham_so["giai_doan_truoc"]]).to_numpy(dtype=bool)
        # pandas 3 (Copy-on-Write) tra mang chi doc: ghep bang phep & moi, khong dung &=.
        la_sau = nam.isin([int(n) for n in tham_so["giai_doan_sau"]]).to_numpy(dtype=bool) & (
            (he == he_sau).fillna(False).to_numpy(dtype=bool)
        )

        nhom = bpt.gan_nhom_thu_nhap_co_dinh(df)
        khung = pd.DataFrame(
            {
                "nam_thi": nam,
                "nhom_thu_nhap": nhom,
                "diem_mon_chung": bpt.tinh_diem_mon_chung(df),
            },
            index=df.index,
        )
        khung = khung.loc[la_truoc | la_sau].dropna()
        so_lieu["so_thi_sinh_h1"] = int(len(khung))
        so_lieu["mau_h1"] = self._lay_mau_ve(khung)
        so_lieu["co_cau_9_mon"] = self._co_cau_9_mon(df, nhom, la_sau)
        # Nhan va ghi chu hinh: lay tu cau hinh (nam, he CT2018) va du lieu (he giai doan
        # truoc), khong ghi cung de chay dung voi bo du lieu khac cung luoc do.
        nam_truoc = [int(n) for n in tham_so["giai_doan_truoc"]]
        nam_sau = [int(n) for n in tham_so["giai_doan_sau"]]
        he_truoc = sorted(he[la_truoc].dropna().unique().tolist())
        he_sau_hien = str(tham_so["he_chuong_trinh_giai_doan_sau"]).strip()
        so_lieu["nhan_giai_doan"] = {
            NHAN_TRUOC: self._nhan_mot_giai_doan(nam_truoc, "/".join(he_truoc)),
            NHAN_SAU: self._nhan_mot_giai_doan(nam_sau, he_sau_hien),
        }
        so_lieu["he_sau"] = he_sau_hien
        so_lieu["nam_co_so"] = self._khoang_nam(
            [int(n) for n in tham_so.get("nam_co_so_chia_nhom", nam_truoc)]
        )
        so_lieu["nam_dau_sau"] = min(nam_sau)
        logger.info(
            "BoVeBieuDo: chuan bi xong, %d thi sinh trong pham vi, mau h1 %d dong.",
            so_lieu["so_thi_sinh_h1"],
            len(so_lieu["mau_h1"]),
        )
        return so_lieu

    def _co_cau_9_mon(
        self, df: pd.DataFrame, nhom: pd.Series, la_sau: np.ndarray
    ) -> pd.DataFrame:
        """Tinh ty trong s_m luot dang ky 9 mon tu chon CT2018 cua tung nhom thu nhap.

        Luot = so o co diem (Cong nghe cong 2 cot), giong BoPhanTich nen sum(s_m^2) cua
        moi dong bang hhi_9_mon trong b3.

        Tham so:
            df: bang du lieu da lam sach.
            nhom: nhom thu nhap Q1..Qk cung chi muc voi df.
            la_sau: mat na bool cac dong thuoc giai doan sau (chi CT2018).

        Tra ve:
            Bang chi muc nhom thu nhap (sap Q1..Qk), moi cot mot mon, moi dong tong bang 1;
            nhom khong co luot nao bi bo qua.

        Ngoai le:
            LoiCauHinhError: khi phan_tich.mon_tu_chon_ct2018 khong phai tu dien.
        """
        mon = self._bo_phan_tich.tham_so.get("mon_tu_chon_ct2018")
        if not isinstance(mon, dict) or not mon:
            raise LoiCauHinhError("'phan_tich.mon_tu_chon_ct2018' phai la tu dien mon -> cot.")
        khoa = nhom.to_numpy()[la_sau]
        luot: dict[str, pd.Series] = {}
        for ten, cac_cot in mon.items():
            co_diem = np.zeros(int(la_sau.sum()), dtype=np.int64)
            for cot in cac_cot:
                if cot in df.columns:
                    co_diem += df[cot].notna().to_numpy()[la_sau]
            luot[str(ten)] = pd.Series(co_diem).groupby(khoa, observed=True).sum()
        bang = pd.DataFrame(luot).fillna(0)
        bang = bang.loc[self._sap_nhom(bang.index)]
        dong: dict[str, np.ndarray] = {}
        for nhan, hang in bang.iterrows():
            try:
                dong[str(nhan)] = BoChiSoBatBinhDang.ty_trong_chon_mon(hang.to_numpy())
            except DuLieuRongError:
                logger.warning("h2: nhom %s khong co luot dang ky mon tu chon, bo qua.", nhan)
        return pd.DataFrame.from_dict(dong, orient="index", columns=list(bang.columns))

    # ----- Bon bieu do -----

    def _ve_h1_diem_chung_theo_nhom_thu_nhap(
        self, so_lieu: dict[str, Any], duong_dan: Path
    ) -> Path:
        """Ve diem chung trung binh Toan - Ngu van theo nhom thu nhap Q1..Q4 qua 2023-2026.

        Hop P25-P75 ve tren mau _lay_mau_ve; dau thoi la trung binh toan bo df (b1).

        Tham so:
            so_lieu: ket qua _chuan_bi_so_lieu (dung b1, mau_h1, so_thi_sinh_h1).
            duong_dan: duong dan tep PNG h1 trong thu_muc_ra.

        Tra ve:
            Duong dan tep h1 da ghi.

        Ngoai le:
            OSError: khi khong ghi duoc tep.
        """
        b1: pd.DataFrame = so_lieu["b1"]
        mau: pd.DataFrame = so_lieu["mau_h1"]
        nhan_gd: dict[str, str] = so_lieu["nhan_giai_doan"]
        cac_nam = sorted(int(n) for n in b1["nam_thi"].unique())
        cac_nhom = self._sap_nhom(b1["nhom_thu_nhap"])
        bang_mau = self._mau_nhom(len(cac_nhom))
        phan_phoi = {
            (int(nam), str(nhan)): nhom_mau.to_numpy(dtype=np.float64)
            for (nam, nhan), nhom_mau in mau.groupby(
                ["nam_thi", "nhom_thu_nhap"], observed=True
            )["diem_mon_chung"]
        }
        hinh, (truc,) = self._tao_hinh((11.0, 6.0))
        rong = 0.8 / len(cac_nhom)
        for j, nhan in enumerate(cac_nhom):
            lech = (j - (len(cac_nhom) - 1) / 2) * rong
            vi_tri = [i + lech for i, nam in enumerate(cac_nam) if (nam, nhan) in phan_phoi]
            du_lieu = [phan_phoi[(nam, nhan)] for nam in cac_nam if (nam, nhan) in phan_phoi]
            if du_lieu:
                hop = truc.boxplot(
                    du_lieu,
                    positions=vi_tri,
                    widths=rong * 0.85,
                    patch_artist=True,
                    showfliers=False,
                    manage_ticks=False,
                    medianprops={"color": MAU_NEN, "linewidth": 1.5},
                    whiskerprops={"color": MAU_CHU_PHU, "linewidth": 1.0},
                    capprops={"color": MAU_CHU_PHU, "linewidth": 1.0},
                    boxprops={"edgecolor": MAU_NEN, "linewidth": 1.0},
                )
                for hop_con in hop["boxes"]:
                    hop_con.set_facecolor(bang_mau[j])
            trung_binh = b1[b1["nhom_thu_nhap"] == nhan].set_index("nam_thi")
            diem_tb = trung_binh["diem_tb_mon_chung"]
            x_tb = [i + lech for i, nam in enumerate(cac_nam) if nam in diem_tb.index]
            y_tb = [float(diem_tb[nam]) for nam in cac_nam if nam in diem_tb.index]
            truc.scatter(
                x_tb, y_tb, marker="D", s=30, color=MAU_NEN, edgecolors=MAU_CHU, zorder=3
            )
        self._ke_vach_giai_doan(truc, b1, cac_nam, nhan_gd)
        truc.set_xticks(range(len(cac_nam)), [str(n) for n in cac_nam])
        truc.set_xlim(-0.6, len(cac_nam) - 0.4)
        truc.set_ylim(0, 10)
        truc.set_xlabel("Năm thi")
        truc.set_ylabel("Điểm môn chung = (Toán + Ngữ văn) / 2")
        mo_ta = {cac_nhom[0]: " (thu nhập thấp nhất)", cac_nhom[-1]: " (thu nhập cao nhất)"}
        chu_giai: list[Any] = [
            self._o_chu_giai(truc, bang_mau[j], nhan + mo_ta.get(nhan, ""))
            for j, nhan in enumerate(cac_nhom)
        ]
        # plot([], []) tra list 1 duong rong: chi de lay ky hieu cho chu giai.
        chu_giai += truc.plot(
            [], [], marker="D", linestyle="", markerfacecolor=MAU_NEN,
            markeredgecolor=MAU_CHU, label="Trung bình toàn bộ dữ liệu",
        )
        truc.legend(handles=chu_giai, loc="lower left", frameon=False, ncols=3, fontsize=9)
        self._trang_tri_truc(truc)
        hinh.suptitle(
            "h1. Điểm môn chung Toán – Ngữ văn theo nhóm thu nhập tỉnh, "
            f"{self._khoang_nam(list(cac_nam))}",
            color=MAU_CHU,
        )
        so_mau, tong = len(mau), int(so_lieu["so_thi_sinh_h1"])
        self._ghi_chu_hinh(
            hinh,
            f"Hộp: P25–P75, vạch trắng: trung vị, râu: 1,5×IQR; hộp vẽ trên mẫu "
            f"{self._so_viet(so_mau)}/{self._so_viet(tong)} thí sinh (seed "
            f"{self._cau_hinh.seed}). Nhóm thu nhập chia 1 lần theo {so_lieu['nam_co_so']}. "
            f"Giai đoạn sau chỉ gồm thí sinh {so_lieu['he_sau']}.",
        )
        return self._luu_hinh(hinh, duong_dan)

    def _ve_h2_dich_chuyen_chon_mon_va_hhi(
        self, so_lieu: dict[str, Any], duong_dan: Path
    ) -> Path:
        """Ve ty le du thi 4 nhom linh vuc truoc/sau CT GDPT 2018 (Q4 so voi Q1) va HHI.

        Trai: ty le du thi 4 linh vuc cua Q1 va Q4, 2 giai doan (gach cheo = truoc).
        Phai: co cau 9 mon CT2018 theo Q1..Q4 (cot chong 100%), ghi HHI, D_p tu b3.

        Tham so:
            so_lieu: ket qua _chuan_bi_so_lieu (dung b3, co_cau_9_mon).
            duong_dan: duong dan tep PNG h2 trong thu_muc_ra.

        Tra ve:
            Duong dan tep h2 da ghi.

        Ngoai le:
            OSError: khi khong ghi duoc tep.
        """
        b3: pd.DataFrame = so_lieu["b3"]
        nhan_gd: dict[str, str] = so_lieu["nhan_giai_doan"]
        hinh, (truc_trai, truc_phai) = self._tao_hinh((14.0, 6.2), so_cot=2)

        # --- Trai: ty le du thi 4 nhom linh vuc, Q1 va nhom cao nhat, 2 giai doan ---
        cot_ty_le = [c for c in b3.columns if c.startswith("ty_le_du_thi_")]
        cac_nhom = self._sap_nhom(b3["nhom_thu_nhap"])
        thap, cao = cac_nhom[0], cac_nhom[-1]
        mau_thap, mau_cao = self._mau_nhom(len(cac_nhom))[0], self._mau_nhom(len(cac_nhom))[-1]
        bo_cot = [
            (NHAN_TRUOC, thap, mau_thap),
            (NHAN_TRUOC, cao, mau_cao),
            (NHAN_SAU, thap, mau_thap),
            (NHAN_SAU, cao, mau_cao),
        ]
        rong = 0.2
        for k, (giai_doan, nhan, mau) in enumerate(bo_cot):
            dong = b3[(b3["giai_doan"] == giai_doan) & (b3["nhom_thu_nhap"] == nhan)]
            gia_tri = (
                dong[cot_ty_le].iloc[0].to_numpy(dtype=np.float64)
                if not dong.empty
                else np.full(len(cot_ty_le), np.nan)
            )
            x = np.arange(len(cot_ty_le)) + (k - 1.5) * rong
            truc_trai.bar(
                x, np.nan_to_num(gia_tri), width=rong, color=mau, edgecolor=MAU_NEN,
                linewidth=1.0, hatch="///" if giai_doan == NHAN_TRUOC else None,
            )
            for x_cot, y_cot in zip(x, gia_tri):
                if np.isnan(y_cot):
                    truc_trai.text(
                        x_cot, 0.01, "NA", ha="center", va="bottom", fontsize=7,
                        color=MAU_CHU_PHU, rotation=90,
                    )
        truc_trai.set_xticks(
            range(len(cot_ty_le)),
            [TEN_LINH_VUC.get(c.removeprefix("ty_le_du_thi_"), c) for c in cot_ty_le],
        )
        truc_trai.set_ylim(0, 1)
        truc_trai.yaxis.set_major_formatter(PercentFormatter(1.0))
        truc_trai.set_ylabel("Tỷ lệ thí sinh có điểm ≥ 1 môn của nhóm lĩnh vực")
        truc_trai.set_title(f"Tỷ lệ dự thi theo lĩnh vực: {cao} so với {thap}", color=MAU_CHU)
        truc_trai.legend(
            handles=[
                self._o_chu_giai(
                    truc_trai, mau, f"{nhan} – {nhan_gd[giai_doan]}",
                    gach_cheo=giai_doan == NHAN_TRUOC,
                )
                for giai_doan in (NHAN_SAU, NHAN_TRUOC)
                for nhan, mau in ((thap, mau_thap), (cao, mau_cao))
            ],
            # Dat duoi truc: cot ty le co the cham 100% nen trong truc khong con cho trong.
            loc="upper center", bbox_to_anchor=(0.5, -0.07), ncols=2, frameon=False,
            fontsize=8,
        )
        self._trang_tri_truc(truc_trai)

        # --- Phai: co cau 9 mon tu chon CT2018 (cot chong 100%) va HHI, D_p ---
        co_cau: pd.DataFrame = so_lieu["co_cau_9_mon"]
        if co_cau.empty:
            truc_phai.text(0.5, 0.5, "Không có lượt đăng ký môn tự chọn", ha="center",
                           transform=truc_phai.transAxes, color=MAU_CHU_PHU)
        else:
            x = np.arange(len(co_cau))
            day = np.zeros(len(co_cau))
            for m, mon in enumerate(co_cau.columns):
                mau = MAU_PHAN_LOAI[m] if m < len(MAU_PHAN_LOAI) else MAU_KHAC
                truc_phai.bar(
                    x, co_cau[mon].to_numpy(), bottom=day, width=0.6, color=mau,
                    edgecolor=MAU_NEN, linewidth=1.0, label=TEN_MON.get(mon, mon),
                )
                day += co_cau[mon].to_numpy()
            chi_so = b3[b3["giai_doan"] == NHAN_SAU].set_index("nhom_thu_nhap")
            for x_cot, nhan in zip(x, co_cau.index):
                if nhan in chi_so.index:
                    truc_phai.text(
                        x_cot, 1.015,
                        f"HHI {self._so_phay(chi_so.at[nhan, 'hhi_9_mon'], 3)}\n"
                        f"Dₚ {self._so_phay(chi_so.at[nhan, 'chi_so_da_dang_d_p'], 3)}",
                        ha="center", va="bottom", fontsize=8, color=MAU_CHU,
                    )
            truc_phai.set_xticks(x, list(co_cau.index))
            tay_cam, nhan_cg = truc_phai.get_legend_handles_labels()
            truc_phai.legend(
                tay_cam[::-1], nhan_cg[::-1], loc="upper left", bbox_to_anchor=(1.01, 1.0),
                frameon=False, fontsize=8,
            )
        truc_phai.set_ylim(0, 1.15)
        truc_phai.set_yticks(np.linspace(0, 1, 6))
        truc_phai.yaxis.set_major_formatter(PercentFormatter(1.0))
        truc_phai.set_xlabel(f"Nhóm thu nhập tỉnh, giai đoạn {nhan_gd[NHAN_SAU]}")
        truc_phai.set_ylabel("Tỷ trọng lượt đăng ký 9 môn tự chọn")
        truc_phai.set_title("Cơ cấu 9 môn tự chọn và chỉ số tập trung HHI", color=MAU_CHU)
        self._trang_tri_truc(truc_phai)

        hinh.suptitle(
            "h2. Chọn môn theo nhóm thu nhập tỉnh trước và sau CT GDPT 2018", color=MAU_CHU
        )
        self._ghi_chu_hinh(
            hinh,
            f"Trước {so_lieu['nam_dau_sau']} thi 1 bài tổ hợp, từ {so_lieu['nam_dau_sau']} "
            "chọn 2 môn bất kỳ: chỉ so "
            f"{cao} − {thap} trong cùng giai đoạn, không so mức tuyệt đối giữa 2 giai đoạn. "
            "NA: chưa có môn. Dₚ = 1 − HHI.",
        )
        return self._luu_hinh(hinh, duong_dan)

    def _ve_h3_tuong_quan_thu_nhap_hs_gv(
        self, so_lieu: dict[str, Any], duong_dan: Path
    ) -> Path:
        """Ve phan tan 34 tinh: thu nhap, ty le HS/GV va diem chung, kem r_w truoc/sau.

        Hai subplot chung truc y; moi diem mot (tinh, nam) cua b4. r_w va duong beta_1 tinh
        bang tuong_quan_co_trong_so nen khop khoa tuong_quan_* cua tom_tat.json.

        Tham so:
            so_lieu: ket qua _chuan_bi_so_lieu (dung b4).
            duong_dan: duong dan tep PNG h3 trong thu_muc_ra.

        Tra ve:
            Duong dan tep h3 da ghi.

        Ngoai le:
            OSError: khi khong ghi duoc tep.
        """
        b4: pd.DataFrame = so_lieu["b4"]
        nhan_gd: dict[str, str] = so_lieu["nhan_giai_doan"]
        so_tinh = int(b4["ma_tinh_34"].nunique())
        hinh, cac_truc = self._tao_hinh((13.0, 6.0), so_cot=2, chung_truc_y=True)
        cac_bien = (
            ("thu_nhap_trieu_dong_thang", "Thu nhập bình quân (triệu đồng/người/tháng)"),
            ("ty_le_hs_gv_thpt", "Tỷ lệ học sinh / giáo viên THPT"),
        )
        for truc, (cot_x, nhan_x) in zip(cac_truc, cac_bien):
            for giai_doan in (NHAN_TRUOC, NHAN_SAU):
                bang = b4[b4["giai_doan"] == giai_doan]
                x = pd.to_numeric(bang[cot_x], errors="coerce").to_numpy(dtype=np.float64)
                y = pd.to_numeric(bang["diem_tb_mon_chung"], errors="coerce").to_numpy(
                    dtype=np.float64
                )
                w = pd.to_numeric(bang["so_thi_sinh"], errors="coerce").to_numpy(
                    dtype=np.float64
                )
                hop_le = np.isfinite(x) & np.isfinite(y) & np.isfinite(w) & (w > 0)
                mau = MAU_GIAI_DOAN[giai_doan]
                try:
                    tq = BoChiSoBatBinhDang.tuong_quan_co_trong_so(x, y, w)
                except DuLieuRongError:
                    tq = {"r_w": float("nan"), "beta_1": float("nan")}
                r_w = self._so_phay(tq["r_w"])
                truc.scatter(
                    x[hop_le], y[hop_le], s=40, color=mau, edgecolors=MAU_NEN,
                    linewidths=0.8, alpha=0.9, zorder=3,
                    label=f"{nhan_gd[giai_doan]}: r_w = {r_w} (n = {int(hop_le.sum())})",
                )
                if np.isfinite(tq["beta_1"]):
                    x_tb = float(np.average(x[hop_le], weights=w[hop_le]))
                    y_tb = float(np.average(y[hop_le], weights=w[hop_le]))
                    x_ve = np.array([x[hop_le].min(), x[hop_le].max()])
                    truc.plot(
                        x_ve, y_tb + tq["beta_1"] * (x_ve - x_tb), color=mau, linewidth=1.5,
                        zorder=2,
                    )
            truc.set_xlabel(nhan_x)
            truc.legend(loc="upper left", frameon=False, fontsize=8)
            self._trang_tri_truc(truc, luoi_x=True)
        # Chua them 12% chieu cao phia tren de chu giai khong de len diem (2 o chung truc y).
        y_duoi, y_tren = cac_truc[0].get_ylim()
        cac_truc[0].set_ylim(y_duoi, y_tren + 0.12 * (y_tren - y_duoi))
        cac_truc[0].set_ylabel("Điểm TB môn chung của tỉnh (trục y cắt, không bắt đầu từ 0)")
        cac_truc[0].set_title("Thu nhập và điểm", color=MAU_CHU)
        cac_truc[1].set_title("Tỷ lệ HS/GV và điểm", color=MAU_CHU)
        hinh.suptitle(
            f"h3. Điều kiện kinh tế – giáo dục của {so_tinh} tỉnh và điểm môn chung",
            color=MAU_CHU,
        )
        # Nam thi khong co ty le HS/GV o bat ky tinh nao: ghi chu theo du lieu thuc.
        hs_gv = pd.to_numeric(b4["ty_le_hs_gv_thpt"], errors="coerce")
        co_hs_gv = hs_gv.notna().groupby(b4["nam_thi"]).any()
        nam_thieu_hs_gv = [int(nam) for nam, co in co_hs_gv.items() if not co]
        ghi_chu = (
            "Mỗi điểm = 1 tỉnh × 1 năm; r_w và đường xu hướng (β₁) có trọng số số thí sinh."
        )
        if nam_thieu_hs_gv:
            ghi_chu += (
                " Tỷ lệ HS/GV kỳ " + ", ".join(map(str, nam_thieu_hs_gv))
                + " không có số liệu nên không có điểm ở ô bên phải."
            )
        self._ghi_chu_hinh(hinh, ghi_chu)
        return self._luu_hinh(hinh, duong_dan)

    def _ve_h4_khoang_cach_tinh_va_vung(
        self, so_lieu: dict[str, Any], duong_dan: Path
    ) -> Path:
        """Ve Gap Q4 - Q1 cap tinh tung nam va doi chieu diem chung cac vung ngheo World Bank.

        Trai: cot Gap tung nam (tu 0), vach dut = Gap TB giai doan (khoa gap_*); gia tri TB
        ghi trong chu giai duoi truc nen khong de len cot. Phai: diem TB tung vung theo ty le
        ngheo, doan xam noi 2 giai doan cua cung vung (truc y cat, co ghi chu tren nhan truc).

        Tham so:
            so_lieu: ket qua _chuan_bi_so_lieu (dung b1, b2).
            duong_dan: duong dan tep PNG h4 trong thu_muc_ra.

        Tra ve:
            Duong dan tep h4 da ghi.

        Ngoai le:
            OSError: khi khong ghi duoc tep.
        """
        b1: pd.DataFrame = so_lieu["b1"]
        b2: pd.DataFrame = so_lieu["b2"]
        nhan_gd: dict[str, str] = so_lieu["nhan_giai_doan"]
        hinh, (truc_trai, truc_phai) = self._tao_hinh((13.0, 6.6), so_cot=2)

        # --- Trai: Gap cao - thap tung nam ---
        cac_nhom = self._sap_nhom(b1["nhom_thu_nhap"])
        gap = b1.drop_duplicates("nam_thi").sort_values("nam_thi")
        x = np.arange(len(gap))
        gia_tri = gap["gap_cao_thap_nam"].to_numpy(dtype=np.float64)
        truc_trai.bar(
            x, np.nan_to_num(gia_tri), width=0.6, edgecolor=MAU_NEN, linewidth=1.0,
            color=[MAU_GIAI_DOAN.get(g, MAU_KHAC) for g in gap["giai_doan"]],
        )
        for x_cot, y_cot in zip(x, gia_tri):
            duong = bool(np.isnan(y_cot) or y_cot >= 0)
            # Nhan cach dinh cot 3 pt va co nen trang, nam tren vach TB (zorder 4 > 3):
            # vach dut co di qua thi bi nhan che, chu khong de len chu.
            truc_trai.annotate(
                self._so_phay(y_cot), (x_cot, 0.0 if np.isnan(y_cot) else y_cot),
                xytext=(0, 3 if duong else -3), textcoords="offset points", ha="center",
                va="bottom" if duong else "top", fontsize=9, zorder=4,
                color=MAU_CHU_PHU if np.isnan(y_cot) else MAU_CHU,
                bbox={"facecolor": MAU_NEN, "edgecolor": "none", "pad": 1},
            )
        chu_giai: list[Any] = [
            self._o_chu_giai(truc_trai, MAU_GIAI_DOAN[g], nhan_gd[g])
            for g in (NHAN_TRUOC, NHAN_SAU)
        ]
        for giai_doan in (NHAN_TRUOC, NHAN_SAU):
            vi_tri = np.flatnonzero(gap["giai_doan"].to_numpy() == giai_doan)
            gap_gd = gia_tri[vi_tri]
            if not np.isfinite(gap_gd).any():
                continue
            # nanmean khop dropna cua hieu_so_khoang_cach -> vach TB trung khoa gap_*.
            tb = float(np.nanmean(gap_gd))
            truc_trai.hlines(
                tb, vi_tri.min() - 0.4, vi_tri.max() + 0.4, colors=MAU_CHU,
                linestyles="--", linewidth=1.2, zorder=3,
            )
            chu_giai += truc_trai.plot(
                [], [], color=MAU_CHU, linestyle="--",
                label=f"Gap TB {nhan_gd[giai_doan]}: {self._so_phay(tb)}",
            )
        # Chua 12% khoang trong tren (va duoi neu co Gap am) cho nhan so; truc van tu 0.
        huu_han = gia_tri[np.isfinite(gia_tri)]
        tren = max(float(huu_han.max()) if huu_han.size else 0.0, 0.0)
        duoi = min(float(huu_han.min()) if huu_han.size else 0.0, 0.0)
        le = 0.12 * ((tren - duoi) or 1.0)
        truc_trai.set_ylim(duoi - (le if duoi < 0 else 0.0), tren + le)
        truc_trai.axhline(0, color=MAU_TRUC, linewidth=1.0)
        truc_trai.set_xticks(x, [str(int(n)) for n in gap["nam_thi"]])
        truc_trai.set_xlabel("Năm thi")
        truc_trai.set_ylabel(f"Gap = điểm TB {cac_nhom[-1]} − {cac_nhom[0]} (điểm)")
        truc_trai.set_title("Khoảng cách điểm môn chung giữa nhóm tỉnh", color=MAU_CHU)
        # Chu giai duoi truc (nhu h2): o trong truc se de len cot khi Gap cac nam sat nhau.
        truc_trai.legend(
            handles=chu_giai, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncols=2,
            frameon=False, fontsize=8,
        )
        self._truc_dau_phay(truc_trai)
        self._trang_tri_truc(truc_trai)

        # --- Phai: diem TB tung vung doi chieu ty le ngheo da chieu ---
        vung = b2[b2["pham_vi"] != "toan_quoc"].assign(
            x=lambda b: pd.to_numeric(b["ty_le_ngheo_da_chieu_vung"], errors="coerce") * 100,
            y=lambda b: pd.to_numeric(b["diem_tb_mon_chung"], errors="coerce"),
        )
        so_vung = int(vung["pham_vi"].nunique())
        for giai_doan, ky_hieu in ((NHAN_TRUOC, "o"), (NHAN_SAU, "s")):
            bang = vung[vung["giai_doan"] == giai_doan]
            truc_phai.scatter(
                bang["x"], bang["y"], s=60, marker=ky_hieu, color=MAU_GIAI_DOAN[giai_doan],
                edgecolors=MAU_NEN, linewidths=0.8, zorder=3, label=nhan_gd[giai_doan],
            )
        giua = float(vung["x"].mean()) if vung["x"].notna().any() else 0.0
        for ma_vung, cap in vung.dropna(subset=["x", "y"]).groupby("pham_vi", sort=True):
            # Doan xam noi 2 giai doan cua cung vung: biet cham nao cung vung voi cham nao.
            if len(cap) >= 2:
                truc_phai.plot(cap["x"], cap["y"], color=MAU_TRUC, linewidth=1.2, zorder=2)
            # Nhan dat tai diem giai doan sau; vung chi co giai doan truoc thi dat tai do.
            uu_tien = cap[cap["giai_doan"] == NHAN_SAU]
            diem = (uu_tien if not uu_tien.empty else cap).iloc[0]
            ben_phai = diem["x"] > giua  # diem ben phai ghi nhan sang trai, khong tran mep
            truc_phai.annotate(
                TEN_VUNG.get(str(ma_vung), str(ma_vung)), (diem["x"], diem["y"]),
                xytext=(-6 if ben_phai else 6, 4), textcoords="offset points",
                ha="right" if ben_phai else "left", fontsize=8, color=MAU_CHU,
            )
        truc_phai.set_xlabel("Tỷ lệ nghèo đa chiều của vùng (%, World Bank)")
        truc_phai.set_ylabel("Điểm TB môn chung của vùng (trục y cắt, không bắt đầu từ 0)")
        truc_phai.set_title(
            f"{so_vung} vùng kinh tế – xã hội: điểm và tỷ lệ nghèo", color=MAU_CHU
        )
        truc_phai.legend(loc="upper right", frameon=False, fontsize=8)
        self._truc_dau_phay(truc_phai, ca_truc_x=True)
        self._trang_tri_truc(truc_phai, luoi_x=True)

        hinh.suptitle(
            f"h4. Bất bình đẳng điểm giữa nhóm tỉnh theo năm và giữa {so_vung} vùng",
            color=MAU_CHU,
        )
        self._ghi_chu_hinh(
            hinh,
            "Gap năm = điểm TB nhóm tỉnh thu nhập cao nhất − thấp nhất; Gap giai đoạn = TB "
            f"các năm. Giai đoạn sau chỉ gồm thí sinh {so_lieu['he_sau']}. Đoạn xám nối 2 "
            "giai đoạn của cùng vùng; nhãn vùng ghi tại điểm "
            f"{nhan_gd[NHAN_SAU]}. NA: không có số liệu.",
        )
        return self._luu_hinh(hinh, duong_dan)

    # ----- Tien ich ve -----

    @staticmethod
    def _sap_nhom(cac_nhan: Any) -> list[str]:
        """Lay cac nhan nhom thu nhap dang Q<so>, sap theo so (Q10 sau Q9), bo dong hieu.

        Tham so:
            cac_nhan: day nhan (cot nhom_thu_nhap, chi muc...), co the chua "Q4-Q1" hoac NA.

        Tra ve:
            Danh sach nhan Q1..Qk khong trung, tang dan.

        Ngoai le:
            DuLieuRongError: khi khong co nhan Q<so> nao.
        """
        nhan = {str(n) for n in cac_nhan if _MAU_NHAN_NHOM.match(str(n))}
        if not nhan:
            raise DuLieuRongError("Khong co nhom thu nhap Q1..Qk de ve.")
        return sorted(nhan, key=lambda ten: int(ten[1:]))

    @staticmethod
    def _khoang_nam(cac_nam: list[int]) -> str:
        """Ghi danh sach nam thanh khoang, vd [2023, 2024] -> "2023–2024", [2024] -> "2024".

        Tham so:
            cac_nam: danh sach nam (so nguyen).

        Tra ve:
            Chuoi khoang nam; danh sach rong tra "NA".

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        if not cac_nam:
            return "NA"
        dau, cuoi = min(cac_nam), max(cac_nam)
        return str(dau) if dau == cuoi else f"{dau}–{cuoi}"

    @classmethod
    def _nhan_mot_giai_doan(cls, cac_nam: list[int], he_chuong_trinh: str) -> str:
        """Tao nhan hien thi mot giai doan, vd "2023–2024 (CT2006)".

        Tham so:
            cac_nam: cac nam thi cua giai doan (tu cau hinh).
            he_chuong_trinh: he chuong trinh cua giai doan; rong thi chi ghi khoang nam.

        Tra ve:
            Chuoi nhan giai doan.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        khoang = cls._khoang_nam(cac_nam)
        return f"{khoang} ({he_chuong_trinh})" if he_chuong_trinh else khoang

    @staticmethod
    def _mau_nhom(so_nhom: int) -> list[str]:
        """Sinh day mau tim nhat -> tim dam cho so_nhom nhom thu nhap (Q1 nhat nhat).

        Tham so:
            so_nhom: so nhom thu nhap (doc tu YAML, mac dinh 4).

        Tra ve:
            Danh sach so_nhom ma mau hex.

        Ngoai le:
            LoiDuLieuError: khi so_nhom nho hon 1.
        """
        if so_nhom < 1:
            raise LoiDuLieuError(f"so_nhom phai tu 1 tro len, nhan {so_nhom}.")
        day = LinearSegmentedColormap.from_list("nhom_thu_nhap", list(MAU_NHOM_DAU_CUOI))
        return [to_hex(day(t)) for t in np.linspace(0.0, 1.0, so_nhom)]

    @staticmethod
    def _so_viet(so: int) -> str:
        """Dinh dang so nguyen theo kieu Viet Nam (dau cham ngan cach hang nghin).

        Tham so:
            so: so nguyen can dinh dang.

        Tra ve:
            Chuoi, vd 200000 -> "200.000".

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return f"{int(so):,}".replace(",", ".")

    @staticmethod
    def _so_phay(gia_tri: float, so_le: int | None = 2) -> str:
        """Dinh dang so thuc kieu Viet Nam: dau phay thap phan, dau tru that (U+2212).

        Tham so:
            gia_tri: so can dinh dang.
            so_le: so chu so thap phan co dinh; None de bo so 0 thua (dung cho vach chia).

        Tra ve:
            Chuoi, vd -0.25 -> "−0,25"; 2.5 voi so_le=None -> "2,5"; NaN -> "NA".

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        if not np.isfinite(gia_tri):
            return "NA"
        if so_le is None:
            # round + 0.0: bo sai so dau phay dong (5.6e-17 -> 0) va doi -0.0 thanh 0.0.
            chuoi = f"{round(float(gia_tri), 6) + 0.0:g}"
        else:
            chuoi = f"{float(gia_tri):.{so_le}f}"
        return chuoi.replace(".", ",").replace("-", "−")

    @staticmethod
    def _truc_dau_phay(truc: Axes, ca_truc_x: bool = False) -> None:
        """Doi nhan vach chia truc y (va x neu can) sang dau phay thap phan, cung kieu nhan so.

        Tham so:
            truc: truc can doi dinh dang.
            ca_truc_x: True de doi ca truc x (truc so); de False khi truc x la nhan nam.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        dinh_dang = FuncFormatter(lambda gia_tri, _vi_tri: BoVeBieuDo._so_phay(gia_tri, None))
        truc.yaxis.set_major_formatter(dinh_dang)
        if ca_truc_x:
            truc.xaxis.set_major_formatter(dinh_dang)

    @staticmethod
    def _o_chu_giai(truc: Axes, mau: str, nhan: str, gach_cheo: bool = False) -> Any:
        """Tao o mau cho chu giai bang mot cot NaN: khong hien tren hinh, khong doi truc.

        Khong dung bar([], []): no tao 0 thanh nen chu giai mat mau va gach cheo (ve mau
        mac dinh cua matplotlib, khong bao loi). Cot NaN van la 1 thanh mang du kieu ve.

        Tham so:
            truc: truc chua chu giai.
            mau: ma mau cua o.
            nhan: chu ghi canh o.
            gach_cheo: True de gach cheo mau nen (giai doan truoc o h2).

        Tra ve:
            Nhom cot (BarContainer) de dua vao legend(handles=...).

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        kieu = {"hatch": "///", "edgecolor": MAU_NEN} if gach_cheo else {}
        return truc.bar([np.nan], [np.nan], color=mau, label=nhan, **kieu)

    @staticmethod
    def _ke_vach_giai_doan(
        truc: Axes, b1: pd.DataFrame, cac_nam: list[int], nhan_gd: dict[str, str]
    ) -> None:
        """Ke vach doc ngan cach hai giai doan tren truc nam cua h1 va ghi nhan giai doan.

        Tham so:
            truc: truc can ke.
            b1: bang b1 (cot nam_thi, giai_doan).
            cac_nam: danh sach nam theo thu tu tren truc x (vi tri 0, 1, ...).
            nhan_gd: nhan hien thi tung giai doan (so_lieu["nhan_giai_doan"]).

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        giai_doan_nam = b1.drop_duplicates("nam_thi").set_index("nam_thi")["giai_doan"]
        vi_tri_sau = [i for i, nam in enumerate(cac_nam) if giai_doan_nam.get(nam) == NHAN_SAU]
        if not vi_tri_sau or vi_tri_sau[0] == 0:
            return
        x_vach = vi_tri_sau[0] - 0.5
        truc.axvline(x_vach, color=MAU_CHU_PHU, linestyle="--", linewidth=1.0)
        for x_chu, giai_doan, can in (
            (x_vach - 0.05, NHAN_TRUOC, "right"),
            (x_vach + 0.05, NHAN_SAU, "left"),
        ):
            truc.text(
                x_chu, 9.8, nhan_gd[giai_doan], ha=can, va="top", fontsize=9,
                color=MAU_CHU_PHU,
            )

    @staticmethod
    def _ghi_chu_hinh(hinh: Figure, noi_dung: str) -> None:
        """Ghi chu thich nguon/cach doc o chan hinh (supxlabel de layout chua cho).

        Khong dung hinh.text vi constrained layout khong chua cho, se de len nhan truc x.

        Tham so:
            hinh: hinh can ghi chu.
            noi_dung: cau chu thich (ngan, mot dong).

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        hinh.supxlabel(noi_dung, x=0.01, ha="left", fontsize=8, color=MAU_CHU_PHU)

    @staticmethod
    def _trang_tri_truc(truc: Axes, luoi_x: bool = False) -> None:
        """Lam chim khung truc: bo vien tren/phai, luoi mo phia sau, chu truc mau phu.

        Tham so:
            truc: truc can trang tri.
            luoi_x: True de ke them luoi doc (bieu do phan tan).

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        for canh in ("top", "right"):
            truc.spines[canh].set_visible(False)
        for canh in ("left", "bottom"):
            truc.spines[canh].set_color(MAU_TRUC)
        truc.tick_params(colors=MAU_CHU_PHU, labelsize=9)
        truc.xaxis.label.set_color(MAU_CHU_PHU)
        truc.yaxis.label.set_color(MAU_CHU_PHU)
        truc.grid(axis="both" if luoi_x else "y", color=MAU_LUOI, linewidth=0.8)
        truc.set_axisbelow(True)

    @staticmethod
    def _tao_hinh(
        kich_thuoc: tuple[float, float] = (10.0, 6.0),
        so_cot: int = 1,
        chung_truc_y: bool = False,
    ) -> tuple[Figure, list[Axes]]:
        """Tao mot hinh moi doc lap voi pyplot, gom 1 hang va so_cot truc rieng.

        Tham so:
            kich_thuoc: chieu rong va chieu cao hinh tinh bang inch.
            so_cot: so subplot dat canh nhau (h2, h4 dung 2; khong dung twinx).
            chung_truc_y: True de cac subplot dung chung thang truc y (h3).

        Tra ve:
            Cap (Figure, danh sach Axes theo thu tu trai sang phai).

        Ngoai le:
            LoiDuLieuError: khi so_cot nho hon 1.
        """
        if so_cot < 1:
            raise LoiDuLieuError(f"so_cot phai tu 1 tro len, nhan {so_cot}.")
        hinh = Figure(figsize=kich_thuoc, layout="constrained", facecolor=MAU_NEN)
        truc = hinh.subplots(1, so_cot, squeeze=False, sharey=chung_truc_y)
        return hinh, list(truc[0])

    def _luu_hinh(self, hinh: Figure, duong_dan: Path) -> Path:
        """Luu hinh ra tep PNG voi dpi lay tu cau hinh roi giai phong hinh.

        Figure tao truc tiep khong dang ky voi pyplot nen khong can plt.close; hinh.clear()
        trong finally bo moi truc ngay, ke ca khi savefig loi.

        Tham so:
            hinh: doi tuong Figure da ve xong (du nhan truc, don vi, chu giai).
            duong_dan: duong dan tep PNG dich nam trong thu_muc_ra.

        Tra ve:
            Duong dan tep PNG vua ghi.

        Ngoai le:
            OSError: khi khong ghi duoc tep.
        """
        try:
            hinh.savefig(duong_dan, dpi=self.dpi, bbox_inches="tight", facecolor=MAU_NEN)
        finally:
            hinh.clear()
        # Chi ghi ten tep: nhat_ky.log nop kem bai, khong lo duong dan may ca nhan.
        logger.info("BoVeBieuDo: da ghi %s (dpi %d).", duong_dan.name, self.dpi)
        return duong_dan

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien doi tuong BoVeBieuDo.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi dang BoVeBieuDo(so_bieu_do=..., cau_hinh=...).

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return f"BoVeBieuDo(so_bieu_do={len(CAC_BIEU_DO)}, cau_hinh={self._cau_hinh!r})"


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve toan bo bieu do PNG va luu vao thu_muc_ra.

    Ham cong khai duy nhat duoc ghi tep (de bai muc 5.2), va chi ghi trong thu_muc_ra.

    Tham so:
        df: bang du lieu da lam sach, tu chua.
        thu_muc_ra: thu muc duy nhat duoc phep ghi tep PNG.

    Tra ve:
        Danh sach duong dan 4 tep PNG da ghi, theo thu tu h1..h4.

    Ngoai le:
        DuLieuRongError: khi df rong.
        ThieuCotError: khi df thieu cot can cho bieu do.
    """
    return BoVeBieuDo().ve_tat_ca(df, thu_muc_ra)
