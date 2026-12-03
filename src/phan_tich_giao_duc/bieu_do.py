"""Mo-dun ve 4 bieu do PNG (h1-h4) tra loi cau hoi phan tich tu df tu chua."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from .cau_hinh import CauHinh
from .lop_co_so import LoiCauHinhError, LoiDuLieuError
from .phan_tich import BoPhanTich

CAC_BIEU_DO: tuple[str, ...] = ("h1", "h2", "h3", "h4")
DPI_TOI_THIEU = 150


class BoVeBieuDo:
    """Ve va luu 4 bieu do PNG, lay so lieu da tinh tu doi tuong BoPhanTich duoc chua ben trong.

    Hinh tao bang matplotlib.figure.Figure truc tiep (OO API), khong qua pyplot va khong
    doi backend toan cuc khi import.

    Quy uoc thiet ke (Muc 6.2):
        - h2, h4 moi hinh tach 2 subplot rieng (_tao_hinh(so_cot=2)), khong dung twinx.
        - Khong ve bieu do tron cho co cau 9 mon tu chon; dung cot chong 100%.
        - Truc y mac dinh bat dau tu 0; neu truc y khong bat dau tu 0 (vi du cat truc
          diem chung) thi phai ghi chu ro tren hinh, o nhan truc hoac chu thich.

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
        self._bo_phan_tich.kiem_tra_df(df, [])
        duong_dan = self.duong_dan_hinh(thu_muc_ra)
        Path(thu_muc_ra).mkdir(parents=True, exist_ok=True)
        return [
            self._ve_h1_diem_chung_theo_nhom_thu_nhap(df, duong_dan["h1"]),
            self._ve_h2_dich_chuyen_chon_mon_va_hhi(df, duong_dan["h2"]),
            self._ve_h3_tuong_quan_thu_nhap_hs_gv(df, duong_dan["h3"]),
            self._ve_h4_khoang_cach_tinh_va_vung(df, duong_dan["h4"]),
        ]

    def _ve_h1_diem_chung_theo_nhom_thu_nhap(self, df: pd.DataFrame, duong_dan: Path) -> Path:
        """Ve diem chung trung binh Toan - Ngu van theo nhom thu nhap Q1..Q4 qua 2023-2026.

        Phan phoi diem ve tren mau _lay_mau_ve(df); diem trung binh tinh tren toan bo df.

        Tham so:
            df: bang du lieu da lam sach, tu chua.
            duong_dan: duong dan tep PNG h1 trong thu_muc_ra.

        Tra ve:
            Duong dan tep h1 da ghi.

        Ngoai le:
            ThieuCotError: khi df thieu cot diem mon chung, nam_thi hoac thu nhap.
        """
        raise NotImplementedError("Cai dat h1 o Dot 3")

    def _ve_h2_dich_chuyen_chon_mon_va_hhi(self, df: pd.DataFrame, duong_dan: Path) -> Path:
        """Ve ty le du thi 4 nhom linh vuc truoc/sau CT GDPT 2018 (Q4 so voi Q1) va HHI.

        Bo cuc: 2 subplot rieng tao bang _tao_hinh(so_cot=2), khong dung twinx.
        Subplot trai: ty le du thi 4 nhom linh vuc, cot nhom Q1 va Q4, thang [0, 1].
        Subplot phai: HHI / D_p cua 9 mon tu chon CT 2018 theo Q1..Q4. Co cau 9 mon (neu
        can) ve cot chong 100%, khong ve bieu do tron.

        Tham so:
            df: bang du lieu da lam sach, tu chua.
            duong_dan: duong dan tep PNG h2 trong thu_muc_ra.

        Tra ve:
            Duong dan tep h2 da ghi.

        Ngoai le:
            ThieuCotError: khi df thieu cot diem cac mon tu chon hoac he_chuong_trinh.
        """
        raise NotImplementedError("Cai dat h2 o Dot 3")

    def _ve_h3_tuong_quan_thu_nhap_hs_gv(self, df: pd.DataFrame, duong_dan: Path) -> Path:
        """Ve phan tan 34 tinh: thu nhap, ty le HS/GV va diem chung, kem r_w truoc/sau.

        Tham so:
            df: bang du lieu da lam sach, tu chua.
            duong_dan: duong dan tep PNG h3 trong thu_muc_ra.

        Tra ve:
            Duong dan tep h3 da ghi.

        Ngoai le:
            ThieuCotError: khi df thieu cot thu nhap, ty le HS/GV hoac ma_tinh_34.
        """
        raise NotImplementedError("Cai dat h3 o Dot 3")

    def _ve_h4_khoang_cach_tinh_va_vung(self, df: pd.DataFrame, duong_dan: Path) -> Path:
        """Ve Gap Q4 - Q1 cap tinh tung nam va doi chieu diem chung 6 vung ngheo World Bank.

        Bo cuc: 2 subplot rieng tao bang _tao_hinh(so_cot=2), khong dung twinx.
        Subplot trai: Gap Q4 - Q1 diem mon chung theo nam (don vi diem).
        Subplot phai: diem chung trung binh 6 vung doi chieu ty le ngheo da chieu vung;
        neu truc y diem khong bat dau tu 0 thi ghi chu tren hinh.

        Tham so:
            df: bang du lieu da lam sach, tu chua.
            duong_dan: duong dan tep PNG h4 trong thu_muc_ra.

        Tra ve:
            Duong dan tep h4 da ghi.

        Ngoai le:
            ThieuCotError: khi df thieu cot ma_vung_6 hoac ty le ngheo da chieu vung.
        """
        raise NotImplementedError("Cai dat h4 o Dot 3")

    @staticmethod
    def _tao_hinh(
        kich_thuoc: tuple[float, float] = (10.0, 6.0),
        so_cot: int = 1,
    ) -> tuple[Figure, list[Axes]]:
        """Tao mot hinh moi doc lap voi pyplot, gom 1 hang va so_cot truc rieng.

        Tham so:
            kich_thuoc: chieu rong va chieu cao hinh tinh bang inch.
            so_cot: so subplot dat canh nhau (h2, h4 dung 2; khong dung twinx).

        Tra ve:
            Cap (Figure, danh sach Axes theo thu tu trai sang phai).

        Ngoai le:
            LoiDuLieuError: khi so_cot nho hon 1.
        """
        if so_cot < 1:
            raise LoiDuLieuError(f"so_cot phai tu 1 tro len, nhan {so_cot}.")
        hinh = Figure(figsize=kich_thuoc, layout="constrained")
        truc = hinh.subplots(1, so_cot, squeeze=False)
        return hinh, list(truc[0])

    def _luu_hinh(self, hinh: Figure, duong_dan: Path) -> Path:
        """Luu hinh ra tep PNG voi dpi lay tu cau hinh.

        Tham so:
            hinh: doi tuong Figure da ve xong (du nhan truc, don vi, chu giai).
            duong_dan: duong dan tep PNG dich nam trong thu_muc_ra.

        Tra ve:
            Duong dan tep PNG vua ghi.

        Ngoai le:
            OSError: khi khong ghi duoc tep.
        """
        hinh.savefig(duong_dan, dpi=self.dpi, bbox_inches="tight")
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

    Tham so:
        df: bang du lieu da lam sach, tu chua.
        thu_muc_ra: thu muc duy nhat duoc phep ghi tep PNG.

    Tra ve:
        Danh sach duong dan cac tep PNG da ghi.

    Ngoai le:
        DuLieuRongError: khi df rong.
        ThieuCotError: khi df thieu cot can cho bieu do.
    """
    return BoVeBieuDo().ve_tat_ca(df, thu_muc_ra)
