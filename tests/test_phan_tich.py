"""Kiem thu offline cho mo-dun phan_tich tren df_sach_mau.csv (khong doc data/).

Gom tong_hop va tra_loi_cau_hoi (19 khoa ket_qua).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from phan_tich_giao_duc import tong_hop, tra_loi_cau_hoi
from phan_tich_giao_duc.cau_hinh import CauHinh
from phan_tich_giao_duc.lop_co_so import (
    CotToanThieuError,
    DuLieuRongError,
    LoiHopNhatKhoaError,
    ThieuCotError,
)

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


def test_tra_loi_cau_hoi_du_19_khoa_so(df_sach_mau: pd.DataFrame) -> None:
    """Du 19 khoa dung thu tu YAML, moi gia tri la so Python, khop dap an tinh tay."""
    ban_goc = df_sach_mau.copy()
    khoa_yaml = CauHinh.tu_yaml().lay("phan_tich")["khoa_ket_qua_tom_tat"]

    ket_qua = tra_loi_cau_hoi(df_sach_mau)

    assert len(khoa_yaml) == 19
    assert list(ket_qua) == khoa_yaml
    # type() chu khong isinstance: np.float64 la lop con cua float (Bay 2).
    assert all(type(gia_tri) in (int, float) for gia_tri in ket_qua.values())
    json.dumps(ket_qua, allow_nan=False)  # tuan tu hoa duoc, khong NaN tren mau

    # Tinh tay; nhom thu nhap 2023-2024: Q1 = 11 Dien Bien, Q2 = 14 Son La,
    # Q3 = 01 Ha Noi, Q4 = 79 TP.HCM. Giai doan sau chi giu CT2018 (bo 01000302).
    du_kien = {
        # Gap2023 = (7.75 + 6.75)/2 - 5.75 = 1.5; Gap2024 = 8.0 - 5.625 = 2.375
        "gap_diem_chung_q4_q1_truoc_2018": 1.9375,
        # Gap2025 = 8.25 - 5.375 = 2.875; Gap2026 = (8.5 + 7.25)/2 - 5.125 = 2.75
        "gap_diem_chung_q4_q1_sau_2018": 2.8125,
        "delta_gap_diem_chung": 0.875,
        # Diem giua ngay thi cach nhau (729 + 714) / 2 = 721.5 ngay
        "toc_do_thay_doi_gap_diem_moi_nam": 0.875 / (721.5 / 365.25),
        # 9 diem chung sau: P90 = 8.3, P10 = 5.325
        "khoang_p90_p10_diem_chung_sau_2018": 2.975,
        # Chi 3 nguoi chon Ngoai ngu {8.5, 9.0, 9.2}: P75 - P25 = 9.1 - 8.75
        "iqr_diem_ngoai_ngu_tu_chon_sau_2018": 0.35,
        "chenh_lech_ty_le_chon_ngoai_ngu_q4_q1": 2 / 3 - 0.0,
        "chenh_lech_ty_le_chon_khtn_q4_q1": 0.0,
        "chenh_lech_ty_le_chon_khxh_q4_q1": 0.0 - 1.0,
        "chenh_lech_ty_le_chon_tin_cn_q4_q1": 1.0 - 0.5,
        # Q4 luot: NN 2, Tin 3, CN 1 -> 1 - 14/36; Q1: Su 2, Dia 1, CN 1 -> 1 - 6/16
        "chi_so_da_dang_chon_mon_q4": 1 - 14 / 36,
        "chi_so_da_dang_chon_mon_q1": 1 - 6 / 16,
        # DBSH (ngheo 1%) 7.875 - TDMNPB (ngheo 12%) 5.5625
        "chenh_lech_diem_vung_ngheo_thap_cao": 2.3125,
    }
    for khoa, gia_tri in du_kien.items():
        assert ket_qua[khoa] == pytest.approx(gia_tri), khoa
    for khoa in khoa_yaml:
        if khoa.startswith("tuong_quan_"):
            assert -1.0 <= ket_qua[khoa] <= 1.0, khoa
    pd.testing.assert_frame_equal(df_sach_mau, ban_goc)


def test_tra_loi_cau_hoi_bang_rong(df_sach_mau: pd.DataFrame) -> None:
    """Bang du cot nhung 0 dong thi phat DuLieuRongError."""
    with pytest.raises(DuLieuRongError):
        tra_loi_cau_hoi(df_sach_mau.iloc[0:0])


def test_tra_loi_cau_hoi_nam_chuoi_ngay_ct2006_va_na_vung(
    df_sach_mau: pd.DataFrame,
) -> None:
    """Chuan hoa nam_thi chuoi, bo ngay_thi nhom CT2006 2025 va xu ly pd.NA o b2."""
    from phan_tich_giao_duc.phan_tich import BoPhanTich

    ket_qua_goc = tra_loi_cau_hoi(df_sach_mau)

    df_bien = df_sach_mau.copy()
    df_bien["nam_thi"] = df_bien["nam_thi"].astype("string")
    df_bien["he_chuong_trinh"] = df_bien["he_chuong_trinh"].replace({"CT2018": "ct2018 "})
    # Doi ngay_thi cua thi sinh 2025 CT2006 (nhom bi loai khoi giai doan sau).
    la_2025_2006 = (df_sach_mau["nam_thi"] == 2025) & (
        df_sach_mau["he_chuong_trinh"] == "CT2006"
    )
    df_bien.loc[la_2025_2006, "ngay_thi"] = pd.Timestamp("2025-01-01")

    ket_qua_bien = tra_loi_cau_hoi(df_bien)
    assert ket_qua_bien["toc_do_thay_doi_gap_diem_moi_nam"] == pytest.approx(
        ket_qua_goc["toc_do_thay_doi_gap_diem_moi_nam"]
    )
    assert ket_qua_bien["delta_gap_diem_chung"] == pytest.approx(
        ket_qua_goc["delta_gap_diem_chung"]
    )

    df_na_vung = df_sach_mau.copy()
    df_na_vung["ty_le_ngheo_da_chieu_vung"] = df_na_vung[
        "ty_le_ngheo_da_chieu_vung"
    ].astype("Float64")
    df_na_vung.loc[df_na_vung["ma_vung_6"] == "DBSH", "ty_le_ngheo_da_chieu_vung"] = pd.NA
    bang = BoPhanTich(CauHinh.tu_yaml()).tao_bang_ket_qua(df_na_vung)["b2"]
    dong_dbsh = bang[bang["pham_vi"] == "DBSH"]["ty_le_ngheo_da_chieu_vung"]
    assert dong_dbsh.isna().all()


def test_tra_loi_cau_hoi_cot_mon_chung_toan_thieu(df_sach_mau: pd.DataFrame) -> None:
    """Cot diem_toan toan NA -> CotToanThieuError (khong tinh Gap tren cot rong)."""
    df_loi = df_sach_mau.assign(diem_toan=pd.NA)
    with pytest.raises(CotToanThieuError):
        tra_loi_cau_hoi(df_loi)


def test_tra_loi_cau_hoi_chi_tieu_tinh_mau_thuan(df_sach_mau: pd.DataFrame) -> None:
    """Mot (tinh, nam) co hai muc thu nhap khac nhau -> LoiHopNhatKhoaError."""
    # Them 1 thi sinh cung tinh, cung nam voi dong dau nhung thu nhap tinh lech 1.
    them = df_sach_mau.iloc[[0]].assign(
        sbd="01999999", thu_nhap_bq_thang=df_sach_mau["thu_nhap_bq_thang"].iloc[0] + 1
    )
    df_loi = pd.concat([df_sach_mau, them], ignore_index=True)
    with pytest.raises(LoiHopNhatKhoaError):
        tra_loi_cau_hoi(df_loi)


def test_tra_loi_cau_hoi_khong_giu_cache_cu_khi_sua_df(df_sach_mau: pd.DataFrame) -> None:
    """Sua df tai cho giua hai lan goi tren cung BoPhanTich van tinh lai dung ket qua moi."""
    from phan_tich_giao_duc.phan_tich import BoPhanTich

    df_sua = df_sach_mau.copy()
    bpt = BoPhanTich(CauHinh.tu_yaml())
    gap_truoc_khi_sua = bpt.tra_loi_cau_hoi(df_sua)["gap_diem_chung_q4_q1_truoc_2018"]

    df_sua.loc[df_sua["nam_thi"] == 2023, "diem_toan"] = 10.0
    gap_sau_khi_sua = bpt.tra_loi_cau_hoi(df_sua)["gap_diem_chung_q4_q1_truoc_2018"]
    gap_moi_hoan_toan = BoPhanTich(CauHinh.tu_yaml()).tra_loi_cau_hoi(df_sua)[
        "gap_diem_chung_q4_q1_truoc_2018"
    ]

    assert gap_sau_khi_sua != pytest.approx(gap_truoc_khi_sua)
    assert gap_sau_khi_sua == pytest.approx(gap_moi_hoan_toan)
