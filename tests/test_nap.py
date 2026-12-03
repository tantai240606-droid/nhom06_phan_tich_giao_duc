"""Kiem thu mo-dun nap: cac lop nguon va ham nap_du_lieu (offline, khong doc data/)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import Workbook

from phan_tich_giao_duc.lop_co_so import DuLieuRongError, ThieuCotError
from phan_tich_giao_duc.nap import (
    NguonExcelNienGiam,
    NguonJsonStatNso,
    NguonVanBanHanhChinh,
)

THU_MUC_MAU = Path(__file__).parent / "du_lieu_mau"


# --- TEST NGUON DA DINH DANG (VU) ---
def test_nap_du_lieu_json_stat_byte_nul_va_tong_so(tmp_path: Path) -> None:
    """Bo byte NUL cuoi tep, chi giu muc Tong so, bo dong ca nuoc va doi '..' thanh NaN."""
    # 3 dia phuong x 2 nam x 2 nguon thu = 12 o, xep theo hang (chieu cuoi doi nhanh nhat).
    khoi = {"dataset": {
        "dimension": {
            "id": ["Địa phương", "Năm", "Nguồn thu"],
            "size": [3, 2, 2],
            "Địa phương": {"category": {"index": {"0": 0, "1": 1, "2": 2},
                                        "label": {"0": "CẢ NƯỚC", "1": "Hà Nội",
                                                  "2": "Ðiện Biên"}}},
            "Năm": {"category": {"index": {"0": 0, "1": 1},
                                 "label": {"0": "2024", "1": "Sơ bộ 2025"}}},
            "Nguồn thu": {"category": {"index": {"0": 0, "1": 1},
                                       "label": {"0": "Tổng số", "1": "Tiền lương"}}},
        },
        "value": [5000, 2000, 5500, 2200,      # CA NUOC
                  7000, 3000, 7600, 3300,      # Ha Noi
                  2000, 900, "..", 1000],      # Dien Bien (nam 2025 Tong so la "..")
    }}
    tep = tmp_path / "thu_nhap.json"
    tep.write_bytes(json.dumps(khoi, ensure_ascii=False).encode("utf-8") + b"\x00")
    quy_tac_ten = {"thay_ky_tu": {"Ð": "Đ"}, "nhan_loai_bo": ["CẢ NƯỚC"]}

    nguon = NguonJsonStatNso(tep, "Địa phương", "Năm", "thu_nhap",
                             loc_chieu={"Nguồn thu": "Tổng số"}, quy_tac_ten=quy_tac_ten)
    ket_qua = nguon.doc()

    # Tinh tay: bo CA NUOC (4 o) va 6 o Tien luong -> con 2 tinh x 2 nam = 4 dong;
    # o Dien Bien 2025 la ".." -> NaN; "So bo 2025" -> 2025; U+00D0 -> U+0110.
    assert ket_qua["ten_tinh_nso"].tolist() == ["Hà Nội", "Hà Nội", "Điện Biên", "Điện Biên"]
    assert ket_qua["nam"].tolist() == [2024, 2025, 2024, 2025]
    assert ket_qua["thu_nhap"].iloc[:3].tolist() == [7000.0, 7600.0, 2000.0]
    assert pd.isna(ket_qua["thu_nhap"].iloc[3])


def test_nap_du_lieu_excel_tieu_de_hai_tang(tmp_path: Path) -> None:
    """Hai tang tieu de (nam o tren, cap hoc o duoi) thanh ten cot phang khong dau."""
    so_do = Workbook()
    trang = so_do.active
    trang.append(["Số giáo viên phổ thông chia theo Địa phương, Năm và Cấp học"])
    trang.append([])
    # Nam chi ghi o cot dau cua moi nhom, o ben phai de trong nhu tep NSO that.
    trang.append([None, 2023, None, 2024, None])
    trang.append([None, "Tổng số", "Trung học phổ thông", "Tổng số", "Trung học phổ thông"])
    trang.append(["Hà Nội", 10, 4, 12, 5])
    trang.append(["Sơn La", 6, 2, "..", 3])
    tep = tmp_path / "giao_vien.xlsx"
    so_do.save(tep)
    bang_tho = pd.read_excel(tep, header=None, dtype=object)

    nguon = NguonExcelNienGiam(tep, dong_tieu_de=[2, 3], ten_cot_gia_tri="so_giao_vien",
                               cap_hoc_giu="Trung học phổ thông")
    bang_phang = nguon.lam_phang_tieu_de(bang_tho)

    # Tinh tay: dien 2023 sang cot 2, 2024 sang cot 4; cot 0 khong co nhan -> dia_phuong.
    assert bang_phang.columns.tolist() == [
        "dia_phuong",
        "2023_tong_so",
        "2023_trung_hoc_pho_thong",
        "2024_tong_so",
        "2024_trung_hoc_pho_thong",
    ]


def test_nap_du_lieu_bang_rong(tmp_path: Path) -> None:
    """Tep quy chieu khong co dong nao bao DuLieuRongError."""
    tep = tmp_path / "nghi_quyet_rong.txt"
    tep.write_text("\n\n", encoding="utf-8")

    with pytest.raises(DuLieuRongError):
        NguonVanBanHanhChinh(tep).doc()


def test_nap_du_lieu_thieu_cot_khoa() -> None:
    """Ten chieu dia phuong khong co trong tep JSON-stat bao ThieuCotError."""
    nguon = NguonJsonStatNso(THU_MUC_MAU / "nso_thu_nhap_mau.json",
                             chieu_dia_phuong="Tỉnh, thành phố", chieu_nam="Năm",
                             ten_cot_gia_tri="thu_nhap")

    with pytest.raises(ThieuCotError):
        nguon.doc()
