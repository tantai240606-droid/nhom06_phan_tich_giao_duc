"""Kiem thu mo-dun nap: cac lop nguon va ham nap_du_lieu (offline, khong doc data/)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import Workbook

from phan_tich_giao_duc.cau_hinh import CauHinh
from phan_tich_giao_duc import nap_du_lieu
from phan_tich_giao_duc.lop_co_so import DuLieuRongError, LoiHopNhatKhoaError, ThieuCotError
from phan_tich_giao_duc.nap import (
    BoHopNhat,
    NguonExcelNienGiam,
    NguonJsonStatNso,
    NguonVanBanHanhChinh,
)

THU_MUC_MAU = Path(__file__).parent / "du_lieu_mau"
# Khoi hop_nhat (trong so, cot gop) lay tu cau hinh that; chi doc YAML, khong doc data/.
TEP_CAU_HINH_DU_AN = Path(__file__).parents[1] / "cau_hinh.yaml"

# TP.HCM moi (79) gop 3 tinh cu; Ha Noi (01) giu nguyen.
QUY_CHIEU_MAU = (
    "01 | Hà Nội | 01 | Hà Nội | DBSH\n"
    "02 | TP. Hồ Chí Minh | 79 | TP. Hồ Chí Minh | DNB\n"
    "44 | Bình Dương | 79 | TP. Hồ Chí Minh | DNB\n"
    "52 | Bà Rịa - Vũng Tàu | 79 | TP. Hồ Chí Minh | DNB\n"
)


@pytest.fixture
def bo_hop_nhat_mau(tmp_path: Path) -> tuple[BoHopNhat, pd.DataFrame]:
    """Tao BoHopNhat tu cau_hinh.yaml cua du an va bang quy chieu 4 tinh cu."""
    tep_quy_chieu = tmp_path / "quy_chieu.txt"
    tep_quy_chieu.write_text(QUY_CHIEU_MAU, encoding="utf-8")
    quy_chieu = NguonVanBanHanhChinh(tep_quy_chieu).doc()
    return BoHopNhat(CauHinh.tu_yaml(TEP_CAU_HINH_DU_AN), cac_nguon={}), quy_chieu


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


def test_nap_du_lieu_gop_gia_quyen_tinh_tay(
    bo_hop_nhat_mau: tuple[BoHopNhat, pd.DataFrame],
) -> None:
    """Thu nhap tinh moi la trung binh co trong so dan so cua cac tinh cu."""
    bo_hop_nhat, quy_chieu = bo_hop_nhat_mau
    chi_so = pd.DataFrame({
        "ten_tinh_nso": ["Hà Nội", "TP. Hồ Chí Minh", "Bình Dương", "Bà Rịa - Vũng Tàu"],
        "nam": [2025, 2025, 2025, 2025],
        "dan_so_nghin_nguoi": [8000.0, 10000.0, 3000.0, 2000.0],
        "thu_nhap_bq_thang": [7600.0, 8700.0, 7200.0, 6000.0],
    })

    ket_qua = bo_hop_nhat.gop_tinh_theo_trong_so(chi_so, quy_chieu).set_index("ma_tinh_34")

    # Tinh tay TP.HCM moi: (10000*8700 + 3000*7200 + 2000*6000) / (10000+3000+2000)
    #   = (87 000 000 + 21 600 000 + 12 000 000) / 15 000 = 8040
    # (trung binh cong khong trong so la 7300 -> test bat duoc neu ma tinh sai).
    assert ket_qua.loc["79", "thu_nhap_bq_thang"] == pytest.approx(8040.0)
    assert ket_qua.loc["79", "dan_so_nghin_nguoi"] == pytest.approx(15000.0)
    # Ha Noi khong gop voi tinh nao -> giu nguyen 7600.
    assert ket_qua.loc["01", "thu_nhap_bq_thang"] == pytest.approx(7600.0)


def test_nap_du_lieu_gop_thieu_tinh_cu_ra_nan(
    bo_hop_nhat_mau: tuple[BoHopNhat, pd.DataFrame],
) -> None:
    """Tinh moi thieu mot tinh cu thanh phan thi ra NaN, khong lay trung binh phan con lai."""
    bo_hop_nhat, quy_chieu = bo_hop_nhat_mau
    # Khong co dong Ba Ria - Vung Tau.
    chi_so = pd.DataFrame({
        "ten_tinh_nso": ["Hà Nội", "TP. Hồ Chí Minh", "Bình Dương"],
        "nam": [2025, 2025, 2025],
        "dan_so_nghin_nguoi": [8000.0, 10000.0, 3000.0],
        "thu_nhap_bq_thang": [7600.0, 8700.0, 7200.0],
    })

    ket_qua = bo_hop_nhat.gop_tinh_theo_trong_so(chi_so, quy_chieu).set_index("ma_tinh_34")

    # TP.HCM moi thieu 1/3 tinh cu -> NaN; Ha Noi du thanh phan -> 7600.
    assert pd.isna(ket_qua.loc["79", "thu_nhap_bq_thang"])
    assert ket_qua.loc["01", "thu_nhap_bq_thang"] == pytest.approx(7600.0)


def test_nap_du_lieu_hop_nhat_du_nguon_mau() -> None:
    """Hop nhat du 5 nguon mau: giu so dong diem thi, du cot luoc do, gop dung TP.HCM."""
    cau_hinh_mau = CauHinh.tu_yaml(THU_MUC_MAU / "cau_hinh_mau.yaml")
    cot_luoc_do = [cot for nhom in cau_hinh_mau.lay("luoc_do_df").values() for cot in nhom]
    so_dong_diem_thi = len(pd.read_csv(THU_MUC_MAU / "diem_thi_mau.csv", dtype=str))

    df = nap_du_lieu(THU_MUC_MAU)

    # 11 dong diem thi mau (ke ca dong trung, dong loi) -> van 11 dong, du cot theo luoc do.
    assert len(df) == so_dong_diem_thi
    assert df.columns.tolist() == cot_luoc_do
    thu_nhap = df.set_index("ma_tinh")["thu_nhap_bq_thang"]
    # Tinh cu 01, 02, 14 du so lieu thu nhap 2025 -> khong NaN.
    assert thu_nhap.loc[["01", "02", "14"]].notna().all()
    # Dien Bien (62) nam 2025 ghi ".." -> NaN, khong lay so nam khac.
    assert thu_nhap.loc[["62"]].isna().all()
    # Tinh tay TP.HCM moi (79) = TP.HCM cu + Binh Duong, trong so dan so 2025:
    #   (9000*8700 + 3000*7100) / (9000+3000) = (78 300 000 + 21 300 000) / 12 000 = 8300
    tp_hcm = df.loc[df["ma_tinh_34"] == "79", "thu_nhap_bq_thang"]
    assert tp_hcm.to_numpy() == pytest.approx([8300.0] * len(tp_hcm))
    # Ky 2025 dung HS/GV 30/9/2024, ty so cua tong (khong trung binh cac ty le = 21,2):
    #   (280 000 + 70 000) / (12 500 + 3 500) = 350 000 / 16 000 = 21,875
    ty_le_hcm = df.loc[df["ma_tinh_34"] == "79", "ty_le_hs_gv_thpt"]
    assert ty_le_hcm.to_numpy() == pytest.approx([21.875] * len(ty_le_hcm))


def test_nap_du_lieu_khoa_ghep_trung_lap(
    bo_hop_nhat_mau: tuple[BoHopNhat, pd.DataFrame],
) -> None:
    """Bang quy chieu co mot ma tinh cu tro toi hai tinh moi bao LoiHopNhatKhoaError."""
    bo_hop_nhat, quy_chieu = bo_hop_nhat_mau
    dong_lap = quy_chieu[quy_chieu["ma_thi_63"] == "02"].assign(ma_tinh_34="01")
    quy_chieu_lap = pd.concat([quy_chieu, dong_lap], ignore_index=True)
    diem_thi = pd.DataFrame({"he_ma_tinh": ["63_tinh"], "ma_tinh": ["02"]})

    # Ma 02 xuat hien 2 lan ben phai (79 va 01) -> ghep m:1 phai bao loi, khong nhan doi dong.
    with pytest.raises(LoiHopNhatKhoaError):
        bo_hop_nhat.gan_tinh_vung(diem_thi, quy_chieu_lap)
