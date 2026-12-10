"""Kiem thu mo-dun nap: cac lop nguon va ham nap_du_lieu (offline, khong doc data/)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest
import yaml
from openpyxl import Workbook

from phan_tich_giao_duc.cau_hinh import CauHinh
from phan_tich_giao_duc import nap_du_lieu
from phan_tich_giao_duc.lop_co_so import (
    DuLieuRongError,
    LoiCauHinhError,
    LoiDuLieuError,
    LoiHopNhatKhoaError,
    ThieuCotError,
)
from phan_tich_giao_duc.nap import (
    BoHopNhat,
    BoKiemTraToanVen,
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


def _tao_excel_ba_nam(tmp_path: Path, nhan_nam_cuoi: object) -> Path:
    """Dung tep Excel giao vien 3 nam (2023, 2024, nhan_nam_cuoi), 2 tinh, cot THPT."""
    so_do = Workbook()
    trang = so_do.active
    trang.append(["Số giáo viên phổ thông chia theo Địa phương, Năm và Cấp học"])
    trang.append([])
    trang.append([None, 2023, 2024, nhan_nam_cuoi])
    trang.append([None, "Trung học phổ thông", "Trung học phổ thông", "Trung học phổ thông"])
    trang.append(["Hà Nội", 4, 5, 6])
    trang.append(["Sơn La", 2, 3, 4])
    tep = tmp_path / "giao_vien_ba_nam.xlsx"
    so_do.save(tep)
    return tep


def test_nap_du_lieu_excel_loc_nam_giu(tmp_path: Path) -> None:
    """nam_giu trong YAML chi giu dung cac nam khai bao, bo nam con lai."""
    tep = _tao_excel_ba_nam(tmp_path, 2025)
    nguon = NguonExcelNienGiam(tep, dong_tieu_de=[2, 3], ten_cot_gia_tri="so_giao_vien",
                               cap_hoc_giu="Trung học phổ thông", nam_giu=[2023, 2024])

    bang = nguon.doc()

    # Tinh tay: 2 tinh x 2 nam giu = 4 dong; nam 2025 bi bo.
    assert sorted(bang["nam"].unique().tolist()) == [2023, 2024]
    assert len(bang) == 4


def test_nap_du_lieu_excel_nhan_so_bo(tmp_path: Path) -> None:
    """Tieu de "Sơ bộ 2025" van doc ra nam 2025, khong bi bo im lang."""
    tep = _tao_excel_ba_nam(tmp_path, "Sơ bộ 2025")
    nguon = NguonExcelNienGiam(tep, dong_tieu_de=[2, 3], ten_cot_gia_tri="so_giao_vien",
                               cap_hoc_giu="Trung học phổ thông")

    bang = nguon.doc()

    # Tinh tay: Ha Noi nam 2025 (cot "Sơ bộ 2025") co 6 giao vien.
    la_ha_noi_2025 = (bang["ten_tinh_nso"] == "Hà Nội") & (bang["nam"] == 2025)
    assert bang.loc[la_ha_noi_2025, "so_giao_vien"].tolist() == [6.0]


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


# --- TEST NAP VA KIEM TRA TOAN VEN (TAI) ---
COT_HOP_DONG_29: tuple[str, ...] = (
    "sbd",
    "nam_thi",
    "ngay_thi",
    "so_ngay_tu_ky_goc",
    "he_chuong_trinh",
    "he_ma_tinh",
    "ma_tinh",
    "ma_tinh_34",
    "ten_tinh_34",
    "ma_vung_6",
    "ma_mon_ngoai_ngu",
    "diem_toan",
    "diem_ngu_van",
    "diem_vat_ly",
    "diem_hoa_hoc",
    "diem_sinh_hoc",
    "diem_lich_su",
    "diem_dia_ly",
    "diem_gdcd",
    "diem_gdkt_pl",
    "diem_ngoai_ngu",
    "diem_tin_hoc",
    "diem_cong_nghe_cong_nghiep",
    "diem_cong_nghe_nong_nghiep",
    "thu_nhap_bq_thang",
    "dan_so_nghin_nguoi",
    "ty_le_hs_gv_thpt",
    "ty_le_ngheo_da_chieu_vung",
    "thieu_hut_nhap_hoc_vung",
)


def test_nap_du_lieu_tep_bang_le_cung_luoc_do() -> None:
    """Doc tep bang le df_hop_nhat_mau.csv phai tra ve dung 18 dong va 29 cot hop dong."""
    duong_dan_mau = Path(__file__).resolve().parent / "du_lieu_mau" / "df_hop_nhat_mau.csv"
    df = nap_du_lieu(duong_dan_mau)
    assert len(df) == 18
    assert tuple(df.columns) == COT_HOP_DONG_29


def test_nap_du_lieu_tep_bang_le_ep_ngay_thi(tmp_path: Path) -> None:
    """Bang le CSV: ngay_thi thanh datetime64[ns]; o trong va o sai thanh NaT, khong bao loi."""
    tep_csv = tmp_path / "bang_le.csv"
    tep_csv.write_text(
        "sbd,ngay_thi\n01000001,2025-06-26\n01000002, \n01000003,khong_phai_ngay\n",
        encoding="utf-8",
    )
    df = nap_du_lieu(tep_csv)
    # Tinh tay: dong 1 ep duoc; dong 2 (khoang trang) va dong 3 (chu) -> 2 o NaT.
    assert pd.api.types.is_datetime64_ns_dtype(df["ngay_thi"])
    assert df.loc[0, "ngay_thi"] == pd.Timestamp("2025-06-26")
    assert int(df["ngay_thi"].isna().sum()) == 2


def test_nap_du_lieu_duong_dan_khong_ton_tai(tmp_path: Path) -> None:
    """Truyen duong dan khong ton tai cho nap_du_lieu phai phat LoiDuLieuError."""
    duong_dan_thieu = tmp_path / "khong_ton_tai.csv"
    with pytest.raises(LoiDuLieuError):
        nap_du_lieu(duong_dan_thieu)


def test_nap_du_lieu_kiem_tra_sha256_tep_tam(tmp_path: Path) -> None:
    """BoKiemTraToanVen tinh dung SHA-256, chan lech ma bam va chan con tro Git LFS."""
    noi_dung = b"du lieu kiem thu sha256 nhom 06\n" * 60  # 32 * 60 = 1920 byte (>= 1024)
    tep = tmp_path / "mau_kiem_tra.bin"
    tep.write_bytes(noi_dung)

    sha_tay = hashlib.sha256(noi_dung).hexdigest()
    assert BoKiemTraToanVen.tinh_sha256(tep) == sha_tay
    assert (
        BoKiemTraToanVen.kiem_tra_tep(
            tep,
            sha_tay,
            kich_thuoc_ky_vong=len(noi_dung),
            nghiem_ngat=True,
        )
        is True
    )

    with pytest.raises(LoiDuLieuError):
        BoKiemTraToanVen.kiem_tra_tep(
            tep,
            "0" * 64,
            kich_thuoc_ky_vong=len(noi_dung),
            nghiem_ngat=True,
        )

    tep_lfs = tmp_path / "con_tro_lfs.csv"
    tep_lfs.write_bytes(b"version https://git-lfs.github.com/spec/v1\n" * 3)  # < 1024 byte
    with pytest.raises(LoiDuLieuError):
        BoKiemTraToanVen.kiem_tra_tep(
            tep_lfs,
            "0" * 64,
            kich_thuoc_ky_vong=2048,
            nghiem_ngat=False,
        )


def test_nap_du_lieu_cau_hinh_sai_mien(tmp_path: Path) -> None:
    """CauHinh.tu_yaml phai phat LoiCauHinhError khi seed am hoac duong dan tuyet doi."""
    cau_hinh_goc: dict[str, object] = {
        "thong_tin_nhom": {
            "ma_lop": "24KDL",
            "so_nhom": "06",
            "thanh_vien_mssv": ["24280103"],
        },
        "seed": -1,
        "du_lieu_diem_thi": {
            "2023": {"duong_dan": "data/raw/2023.csv"},
        },
        "lich_ky_thi": {
            "duong_dan": "data/external/lich_ky_thi.csv",
        },
    }

    tep_seed_am = tmp_path / "seed_am.yaml"
    tep_seed_am.write_text(yaml.safe_dump(cau_hinh_goc), encoding="utf-8")
    with pytest.raises(LoiCauHinhError):
        CauHinh.tu_yaml(tep_seed_am)

    cau_hinh_tuyet_doi = dict(cau_hinh_goc)
    cau_hinh_tuyet_doi["seed"] = 20262
    cau_hinh_tuyet_doi["lich_ky_thi"] = {
        "duong_dan": str((tmp_path / "lich.csv").resolve()),
    }
    tep_tuyet_doi = tmp_path / "duong_dan_tuyet_doi.yaml"
    tep_tuyet_doi.write_text(yaml.safe_dump(cau_hinh_tuyet_doi), encoding="utf-8")
    with pytest.raises(LoiCauHinhError):
        CauHinh.tu_yaml(tep_tuyet_doi)
