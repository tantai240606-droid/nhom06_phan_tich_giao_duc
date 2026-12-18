"""Kiem thu offline cho ham cong khai ve_bieu_do tren df_sach_mau.csv (khong doc data/).

ve_bieu_do la ham cong khai duy nhat duoc ghi tep, va chi ghi vao thu_muc_ra (de bai
muc 5.2): moi test ghi vao tmp_path cua pytest, khong dung toi ket_qua/ that.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from PIL import Image

from phan_tich_giao_duc import ve_bieu_do
from phan_tich_giao_duc.bieu_do import CAC_BIEU_DO, DPI_TOI_THIEU, BoVeBieuDo
from phan_tich_giao_duc.lop_co_so import DuLieuRongError

THU_MUC_MAU = Path(__file__).parent / "du_lieu_mau"
CHU_KY_PNG = b"\x89PNG\r\n\x1a\n"  # 8 byte dau cua moi tep PNG hop le


@pytest.fixture
def df_sach_mau() -> pd.DataFrame:
    """Bang sach mau 20 dong (4 nam x 5 thi sinh); giu so 0 dau cua sbd va ma tinh."""
    return pd.read_csv(
        THU_MUC_MAU / "df_sach_mau.csv",
        dtype={"sbd": "string", "ma_tinh": "string", "ma_tinh_34": "string"},
        parse_dates=["ngay_thi"],
    )


def test_ve_bieu_do_ghi_du_4_hinh_vao_tmp_path(
    df_sach_mau: pd.DataFrame, tmp_path: Path
) -> None:
    """Ghi du 4 PNG h1..h4 khac rong, dpi >= 150, chi nam trong tmp_path; df khong bi sua."""
    ban_goc = df_sach_mau.copy()
    thu_muc_ra = tmp_path / "hinh"  # thu muc chua ton tai: ham phai tu tao

    cac_hinh = ve_bieu_do(df_sach_mau, thu_muc_ra)

    # Du 4 duong dan, dung thu tu h1..h4 va dung ten tep khai bao o dau_ra.bieu_do_png.
    assert len(cac_hinh) == len(CAC_BIEU_DO) == 4
    du_kien = BoVeBieuDo().duong_dan_hinh(thu_muc_ra)
    assert [Path(p) for p in cac_hinh] == [du_kien[ma] for ma in CAC_BIEU_DO]
    for ma, duong_dan in zip(CAC_BIEU_DO, cac_hinh):
        duong_dan = Path(duong_dan)
        assert duong_dan.name.startswith(f"{ma}_"), duong_dan
        # Ton tai, khac rong, la PNG that (khong chi dat duoi .png).
        assert duong_dan.is_file(), duong_dan
        assert duong_dan.stat().st_size > 0, duong_dan
        assert duong_dan.read_bytes()[:8] == CHU_KY_PNG, duong_dan
        # Nam ngay trong thu_muc_ra sau khi giai ../ va lien ket.
        assert duong_dan.resolve().parent == thu_muc_ra.resolve(), duong_dan
        # dpi doc tu YAML (160) duoc ghi vao khoi pHYs; luu theo diem/met nen lam tron.
        with Image.open(duong_dan) as anh:
            assert anh.format == "PNG"
            assert min(anh.info["dpi"]) >= DPI_TOI_THIEU - 1, anh.info["dpi"]

    # Khong ghi tep nao khac: ca cay tmp_path chi co dung 4 tep vua tra ve.
    tep_da_ghi = {p.resolve() for p in tmp_path.rglob("*") if p.is_file()}
    assert tep_da_ghi == {Path(p).resolve() for p in cac_hinh}
    pd.testing.assert_frame_equal(df_sach_mau, ban_goc)


def test_ve_bieu_do_bang_rong(df_sach_mau: pd.DataFrame, tmp_path: Path) -> None:
    """Bang du cot nhung 0 dong thi phat DuLieuRongError va khong tao thu muc/tep nao."""
    thu_muc_ra = tmp_path / "hinh"

    with pytest.raises(DuLieuRongError):
        ve_bieu_do(df_sach_mau.iloc[0:0], thu_muc_ra)

    # Kiem df truoc khi tao thu muc: loi thi khong de lai thu muc rac.
    assert not thu_muc_ra.exists()
    assert list(tmp_path.iterdir()) == []


def test_ve_bieu_do_nhan_giai_doan_theo_cau_hinh_va_du_lieu(
    df_sach_mau: pd.DataFrame,
) -> None:
    """Nhan giai doan tren hinh sinh tu cau hinh (nam, CT2018) va du lieu (he truoc)."""
    so_lieu = BoVeBieuDo()._chuan_bi_so_lieu(df_sach_mau)

    assert so_lieu["nhan_giai_doan"] == {
        "truoc_2018": "2023–2024 (CT2006)",
        "sau_2018": "2025–2026 (CT2018)",
    }
    assert so_lieu["nam_co_so"] == "2023–2024"
    assert so_lieu["nam_dau_sau"] == 2025
