"""Kiem thu offline cho mo-dun phan_tich: ham tong_hop tren df_sach_mau.csv (khong doc data/)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from phan_tich_giao_duc import tong_hop
from phan_tich_giao_duc.lop_co_so import ThieuCotError

THU_MUC_MAU = Path(__file__).parent / "du_lieu_mau"


@pytest.fixture
def df_sach_mau() -> pd.DataFrame:
    """Bang sach mau 20 dong (4 nam x 5 thi sinh); giu so 0 dau cua sbd va ma tinh."""
    return pd.read_csv(
        THU_MUC_MAU / "df_sach_mau.csv",
        dtype={"sbd": "string", "ma_tinh": "string", "ma_tinh_34": "string"},
        parse_dates=["ngay_thi"],
    )


def test_tong_hop_theo_nam_thi(df_sach_mau: pd.DataFrame) -> None:
    """So thi sinh va diem mon chung trung binh moi nam khop tinh tay."""
    ban_goc = df_sach_mau.copy()

    bang = tong_hop(df_sach_mau, ["nam_thi"])

    # Tinh tay tu df_sach_mau.csv, diem mon chung = (Toan + Ngu van) / 2:
    # 2023: (7.25 + 7.75 + 6.75 + 5.75 + 6.25) / 5 = 6.75
    # 2024: 01000202 thieu Ngu van -> (7.5 + 8.0 + 5.625 + 6.25) / 4 = 6.84375
    # 2025: gom ca thi sinh CT2006 (tong_hop khong loc he chuong trinh)
    #       (7.75 + 8.25 + 5.375 + 6.0 + 6.25) / 5 = 6.725
    # 2026: (8.0 + 8.5 + 5.125 + 5.75 + 7.25) / 5 = 6.925
    assert bang["nam_thi"].tolist() == [2023, 2024, 2025, 2026]
    assert bang["so_thi_sinh"].tolist() == [5, 5, 5, 5]
    assert bang["so_du_mon_chung"].tolist() == [5, 4, 5, 5]
    assert bang["so_thieu_mot_mon"].tolist() == [0, 1, 0, 0]
    assert bang["so_thieu_toan_bo"].tolist() == [0, 0, 0, 0]
    assert bang["diem_tb_mon_chung"].tolist() == pytest.approx(
        [6.75, 6.84375, 6.725, 6.925]
    )
    # Diem TB Toan nam 2024 tinh ca thi sinh thieu Ngu van: (7.75+8.25+5.25+6.25+6.5)/5.
    assert bang.loc[1, "diem_tb_toan"] == pytest.approx(6.8)
    # Tong so thi sinh cac nhom bang so dong df; df dau vao khong bi sua.
    assert int(bang["so_thi_sinh"].sum()) == len(df_sach_mau)
    pd.testing.assert_frame_equal(df_sach_mau, ban_goc)


def test_tong_hop_thieu_cot_theo(df_sach_mau: pd.DataFrame) -> None:
    """Cot nhom khong co trong df thi phat ThieuCotError."""
    with pytest.raises(ThieuCotError):
        tong_hop(df_sach_mau, ["nam_thi", "cot_khong_ton_tai"])
