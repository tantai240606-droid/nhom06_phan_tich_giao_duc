"""Kiem thu mo-dun nap: cac lop nguon va ham nap_du_lieu (offline, khong doc data/)."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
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


def test_nap_du_lieu_doi_trong_so_sang_so_thi_sinh(tmp_path: Path) -> None:
    """Chi doi trong_so trong YAML sang so_thi_sinh thi thu nhap gop theo so thi sinh."""
    thu_muc = tmp_path / "du_lieu_mau"
    shutil.copytree(THU_MUC_MAU, thu_muc)
    tep_yaml = thu_muc / "cau_hinh_mau.yaml"
    noi_dung = yaml.safe_load(tep_yaml.read_text(encoding="utf-8"))
    noi_dung["hop_nhat"]["trong_so"] = "so_thi_sinh"
    tep_yaml.write_text(yaml.safe_dump(noi_dung, allow_unicode=True), encoding="utf-8")
    # Bang diem: 1 thi sinh TP.HCM cu (02), 3 thi sinh Binh Duong (44).
    tep_diem = thu_muc / "diem_thi_mau.csv"
    diem = pd.read_csv(tep_diem, dtype=str, keep_default_na=False)
    diem = pd.concat([diem.iloc[[0]]] * 4, ignore_index=True)
    diem["Tinh"] = ["2", "44", "44", "44"]
    diem["SBD"] = ["02000001", "44000001", "44000002", "44000003"]
    diem.to_csv(tep_diem, index=False)

    df = nap_du_lieu(thu_muc)

    # Tinh tay: (1*8700 + 3*7100) / (1 + 3) = 30 000 / 4 = 7500 (trong so dan so la 8300).
    assert df["ma_tinh_34"].tolist() == ["79"] * 4
    assert df["thu_nhap_bq_thang"].to_numpy() == pytest.approx([7500.0] * 4)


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


@pytest.mark.parametrize(
    ("ten_tep", "noi_dung", "loi_ky_vong"),
    [
        ("rong.csv", b"", DuLieuRongError),
        ("sai_ma_hoa.csv", b"sbd,\xff\n01000001,1\n", LoiDuLieuError),
        ("hong.parquet", b"abc", LoiDuLieuError),
    ],
)
def test_nap_du_lieu_tep_bang_le_hong(
    tmp_path: Path, ten_tep: str, noi_dung: bytes, loi_ky_vong: type[LoiDuLieuError]
) -> None:
    """Tep bang le rong hoac hong bao loi thuoc cay LoiDuLieuError, kem ten tep."""
    tep = tmp_path / ten_tep
    tep.write_bytes(noi_dung)

    with pytest.raises(loi_ky_vong, match=ten_tep):
        nap_du_lieu(tep)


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


def test_nap_du_lieu_cli_tat_ca_offline(tmp_path: Path) -> None:
    """Chay chay.py --giai-doan tat-ca offline trong tmp_path: 4 [xong] va du 13 khoa."""
    thu_muc_mau = tmp_path / "du_lieu_mau"
    shutil.copytree(THU_MUC_MAU, thu_muc_mau)

    # Bo sung tep mau 2023, 2024 (CT2006) va 2026 (CT2018) de du 4 nam cho phan-tich.
    csv_2023 = (
        "SBD,Nam,Tinh,Toan,NguVan,VatLy,HoaHoc,SinhHoc,LichSu,DiaLy,GDCD,"
        "NgoaiNgu,MaMonNgoaiNgu\n"
        "01000301,23,1,8.1,7.4,8.0,7.5,7.0,,,,8.0,N1\n"
        "02000301,23,2,8.4,7.1,8.1,7.7,7.3,,,,8.5,N1\n"
        "14000301,23,14,5.4,6.1,,,,6.4,6.1,7.0,,\n"
        "62000301,23,62,4.7,5.3,,,,5.7,6.1,6.4,,\n"
    )
    csv_2024 = (
        "SBD,Nam,Tinh,Toan,NguVan,VatLy,HoaHoc,SinhHoc,LichSu,DiaLy,GDCD,"
        "NgoaiNgu,MaMonNgoaiNgu\n"
        "01001001,24,1,8.0,7.5,8.0,7.5,7.0,,,,8.2,N1\n"
        "02001001,24,2,8.5,7.0,8.2,7.8,7.4,,,,8.6,N1\n"
        "14001001,24,14,5.5,6.0,,,,6.5,6.0,7.0,,\n"
        "62001001,24,62,4.8,5.2,,,,5.8,6.2,6.5,,\n"
    )
    csv_2026 = (
        "SBD,Nam,Tinh,SBD_New,Toan,NguVan,VatLy,HoaHoc,SinhHoc,LichSu,DiaLy,"
        "KinhTePhapLuat,TinHoc,CongNgheCongNghiep,CongNgheNongNghiep,"
        "NgoaiNgu,MaMonNgoaiNgu\n"
        "01002001,26,1,1,8.3,7.6,8.1,7.8,,,,,,,,,\n"
        "79002001,26,79,1,8.7,7.2,,,,,,8.4,,,,9.0,N1\n"
        "14002001,26,14,1,5.6,6.1,,,,6.6,6.2,,,,,,\n"
        "11002001,26,11,1,4.9,5.4,,,,,,,6.1,,,,\n"
    )
    (thu_muc_mau / "diem_thi_2023_mau.csv").write_text(csv_2023, encoding="utf-8")
    (thu_muc_mau / "diem_thi_2024_mau.csv").write_text(csv_2024, encoding="utf-8")
    (thu_muc_mau / "diem_thi_2026_mau.csv").write_text(csv_2026, encoding="utf-8")

    ch_mau_path = thu_muc_mau / "cau_hinh_mau.yaml"
    cau_hinh_mau = yaml.safe_load(ch_mau_path.read_text(encoding="utf-8"))
    cau_hinh_that = yaml.safe_load(TEP_CAU_HINH_DU_AN.read_text(encoding="utf-8"))

    cau_hinh_mau["du_lieu_diem_thi"]["2023"] = {
        "duong_dan": "diem_thi_2023_mau.csv",
        "he_chuong_trinh": "CT2006",
        "he_ma_tinh": "63_tinh",
    }
    cau_hinh_mau["du_lieu_diem_thi"]["2024"] = {
        "duong_dan": "diem_thi_2024_mau.csv",
        "he_chuong_trinh": "CT2006",
        "he_ma_tinh": "63_tinh",
    }
    cau_hinh_mau["du_lieu_diem_thi"]["2026"] = {
        "duong_dan": "diem_thi_2026_mau.csv",
        "he_chuong_trinh": "CT2018",
        "he_ma_tinh": "34_tinh",
    }
    cau_hinh_mau["duong_dan_pipeline"] = {
        "du_lieu_hop_nhat": "ra/hop_nhat.parquet",
        "du_lieu_sach": "ra/sach.parquet",
        "tom_tat_json": "ra/tom_tat.json",
        "nhat_ky_log": "ra/nhat_ky.log",
    }
    cau_hinh_mau["phan_tich"] = cau_hinh_that["phan_tich"]
    cau_hinh_mau["dau_ra"] = {
        "bang_csv": {
            "b1_khoang_cach_tu_phan_vi": "ra/bang/b1.csv",
            "b2_phan_cuc_noi_vung": "ra/bang/b2.csv",
            "b3_co_cau_chon_mon": "ra/bang/b3.csv",
            "b4_chi_tieu_tinh_va_tuong_quan": "ra/bang/b4.csv",
        },
        "bieu_do_png": {
            f"h{i}": f"ra/hinh/h{i}_mau.png" for i in range(1, 5)
        },
        "dpi": 160,
        "co_mau_ve_phan_phoi": 200000,
    }
    ch_mau_path.write_text(
        yaml.safe_dump(cau_hinh_mau, allow_unicode=True),
        encoding="utf-8",
    )

    chay_py = TEP_CAU_HINH_DU_AN.parent / "chay.py"
    tien_trinh = subprocess.run(
        [
            sys.executable,
            str(chay_py),
            "--giai-doan",
            "tat-ca",
            "--cau-hinh",
            str(ch_mau_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert tien_trinh.returncode == 0, tien_trinh.stderr
    assert tien_trinh.stdout.strip().splitlines() == [
        "[xong] nap",
        "[xong] lam-sach",
        "[xong] phan-tich",
        "[xong] bieu-do",
    ]

    tep_json = thu_muc_mau / "ra/tom_tat.json"
    assert tep_json.is_file()
    noi_dung = json.loads(tep_json.read_text(encoding="utf-8"))
    assert list(noi_dung.keys()) == [
        "nhom",
        "thanh_vien",
        "cau_hoi",
        "nguon_du_lieu",
        "so_dong_tho",
        "so_dong_sach",
        "thong_ke_lam_sach",
        "ket_qua",
        "hinh",
        "bang",
        "seed",
        "phien_ban_python",
        "thoi_gian_chay_giay",
    ]
    assert len(noi_dung["ket_qua"]) == 19
    assert len(noi_dung["bang"]) == 4
    assert len(noi_dung["hinh"]) == 4
    for i in range(1, 5):
        assert (thu_muc_mau / f"ra/bang/b{i}.csv").is_file()
        assert (thu_muc_mau / f"ra/hinh/h{i}_mau.png").is_file()


def test_nap_du_lieu_cli_lam_sach_cau_hinh_tuy_chinh(tmp_path: Path) -> None:
    """chay.py --giai-doan lam-sach dung dung tham so tu --cau-hinh tuy chinh."""
    cau_hinh_mau = yaml.safe_load((THU_MUC_MAU / "cau_hinh_mau.yaml").read_text(encoding="utf-8"))
    cau_hinh_mau["lam_sach"]["xu_ly_gia_tri_thieu"] = "giu_dong"
    cau_hinh_mau["duong_dan_pipeline"] = {
        "du_lieu_hop_nhat": "hop_nhat.parquet",
        "du_lieu_sach": "sach.parquet",
        "nhat_ky_log": "nhat_ky.log",
    }
    df_mau = pd.read_csv(THU_MUC_MAU / "df_hop_nhat_mau.csv", dtype=str)
    df_mau.to_parquet(tmp_path / "hop_nhat.parquet", index=False)

    ch_path = tmp_path / "cau_hinh_tuy_chinh.yaml"
    ch_path.write_text(yaml.safe_dump(cau_hinh_mau, allow_unicode=True), encoding="utf-8")

    chay_py = TEP_CAU_HINH_DU_AN.parent / "chay.py"
    tien_trinh = subprocess.run(
        [sys.executable, str(chay_py), "--giai-doan", "lam-sach", "--cau-hinh", str(ch_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert tien_trinh.returncode == 0, tien_trinh.stderr
    assert tien_trinh.stdout.strip() == "[xong] lam-sach"
    df_sach = pd.read_parquet(tmp_path / "sach.parquet")
    assert len(df_sach) == 16
    nhat_ky = (tmp_path / "nhat_ky.log").read_text(encoding="utf-8")
    assert "'gia_tri_thieu': 1" in nhat_ky


def test_nap_du_lieu_cli_bo_qua_nguon_khong_nap_va_inf_json() -> None:
    """Kiem tra SHA-256 bo qua spid/truong/lop khong nap va _ve_kieu_json doi +-inf -> None."""
    goc_kho = str(TEP_CAU_HINH_DU_AN.parent)
    if goc_kho not in sys.path:
        sys.path.insert(0, goc_kho)
    import chay

    cau_hinh_that = CauHinh.tu_yaml(TEP_CAU_HINH_DU_AN)
    cot_ty_le = cau_hinh_that.lay("hop_nhat")["cot_ty_le"]
    cot_can = {cot for cap in cot_ty_le.values() for cot in cap}
    cac_muc = chay._duyet_muc_co_sha256(cau_hinh_that.du_lieu, cot_can_cho_ty_le=cot_can)
    duong_dan_kiem = {m["duong_dan"] for m in cac_muc}

    # 14 tep thuc dung (5 diem thi + 1 lich + 2 JSON + 4 HS/GV + 1 MPM + 1 nghi quyet).
    assert len(cac_muc) == 14
    assert "data/raw/AM26_-_SPID_data.xlsx" not in duong_dan_kiem
    assert "data/raw/nso_giao_duc_thpt_truong_tinh.xlsx" not in duong_dan_kiem
    assert "data/raw/nso_giao_duc_thpt_lop_34tinh.xlsx" not in duong_dan_kiem

    assert chay._ve_kieu_json(float("inf")) is None
    assert chay._ve_kieu_json(float("-inf")) is None
    assert chay._ve_kieu_json(float("nan")) is None
    assert chay._ve_kieu_json(1.5) == 1.5
