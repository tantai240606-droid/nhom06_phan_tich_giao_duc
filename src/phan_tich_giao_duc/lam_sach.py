"""Cac quy tac lam sach du lieu diem thi sau giai doan nap."""

from __future__ import annotations

import numpy as np
import pandas as pd

from phan_tich_giao_duc.lop_co_so import (
    CotToanThieuError,
    DuLieuRongError,
    QuyTacLamSach,
    ThieuCotError,
)


class QuyTacKieuDuLieu(QuyTacLamSach):
    """Chuan hoa kieu SBD 8 ky tu, ngay_thi datetime64 va ep diem sang float32.

    Tham so:
        Truyen qua __init__(cot_diem, do_dai_sbd, diem_toi_thieu, diem_toi_da).

    Tra ve:
        The hien chien luoc lam sach theo giao dien QuyTacLamSach.

    Ngoai le:
        Khong phat sinh ngoai le o muc dinh nghia lop.
    """

    def __init__(
        self,
        cot_diem: list[str],
        do_dai_sbd: int = 8,
        diem_toi_thieu: float = 0.0,
        diem_toi_da: float = 10.0,
    ) -> None:
        """Khoi tao quy tac chuan hoa kieu du lieu va mien diem hop le.

        Tham so:
            cot_diem: danh sach ten cac cot diem can kiem tra va ep float32.
            do_dai_sbd: do dai chuan cua so bao danh sau khi them so 0 dau.
            diem_toi_thieu: nguong diem thap nhat hop le (mac dinh 0.0).
            diem_toi_da: nguong diem cao nhat hop le (mac dinh 10.0).

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao.
        """
        self._cot_diem = list(cot_diem)
        self._do_dai_sbd = do_dai_sbd
        self._diem_toi_thieu = diem_toi_thieu
        self._diem_toi_da = diem_toi_da

    @property
    def loai_khuyet_tat(self) -> str:
        """Tra ve khoa nhom khuyet tat dung trong thong ke lam sach.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Chuoi khoa 'kieu_sai'.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return "kieu_sai"

    def ap_dung(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Chuan hoa kieu du lieu tren ban sao DataFrame va dem so o sai kieu.

        Tham so:
            df: bang DataFrame sau giai doan nap chua qua ep kieu diem.

        Tra ve:
            Cap (df_moi, so_loi) voi df_moi da chuan hoa va tong so o sai kieu.

        Ngoai le:
            DuLieuRongError: khi bang du lieu dau vao dang rong.
            ThieuCotError: khi thieu cot bat buoc ('sbd', 'ngay_thi', Toan, Van).
            CotToanThieuError: khi mot cot bat buoc chi chua toan gia tri thieu.
        """
        if df.empty:
            raise DuLieuRongError("Bang du lieu rong trong QuyTacKieuDuLieu.")
        for cot in ("sbd", "ngay_thi", "diem_toan", "diem_ngu_van"):
            if cot not in df.columns:
                raise ThieuCotError(
                    "Thieu cot bat buoc khi kiem tra kieu.",
                    ten_cot=cot,
                )
        for cot in ("sbd", "diem_toan", "diem_ngu_van"):
            chuoi = df[cot]
            if pd.api.types.is_string_dtype(chuoi) or chuoi.dtype == object:
                toan_thieu = bool(
                    (chuoi.isna() | (chuoi.astype(str).str.strip() == "")).all()
                )
            else:
                toan_thieu = bool(chuoi.isna().all())
            if toan_thieu:
                raise CotToanThieuError(
                    "Cot bat buoc chi chua toan gia tri thieu.",
                    ten_cot=cot,
                )

        df_moi = df.copy()
        so_loi = 0

        # 1. Chuan hoa SBD: dem o toan so thieu do dai hoac chuoi sai dinh dang
        sbd_chuoi = df_moi["sbd"].astype("string").str.strip()
        la_so = sbd_chuoi.str.fullmatch(r"\d+").fillna(False)
        thieu_do_dai = la_so & (sbd_chuoi.str.len() < self._do_dai_sbd)
        sai_dinh_dang_sbd = sbd_chuoi.notna() & (~la_so)
        so_loi += int((thieu_do_dai | sai_dinh_dang_sbd).sum())
        df_moi.loc[thieu_do_dai, "sbd"] = (
            sbd_chuoi.loc[thieu_do_dai].str.zfill(self._do_dai_sbd)
        )
        df_moi.loc[~thieu_do_dai & la_so, "sbd"] = sbd_chuoi.loc[~thieu_do_dai & la_so]
        df_moi.loc[sai_dinh_dang_sbd, "sbd"] = pd.NA

        # 2. Ep ngay_thi sang datetime64[ns]
        if not pd.api.types.is_datetime64_any_dtype(df_moi["ngay_thi"]):
            ngay_ep = pd.to_datetime(df_moi["ngay_thi"], errors="coerce")
            so_loi += int((df_moi["ngay_thi"].notna() & ngay_ep.isna()).sum())
            df_moi["ngay_thi"] = ngay_ep

        # 3. Dem chinh xac o sai kieu hoac ngoai mien [0, 10] truoc khi ep float32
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
