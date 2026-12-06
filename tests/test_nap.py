"""Kiem thu giai doan nap du lieu va kiem tra toan ven (phan cua TV1 - Tai)."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest
import yaml

GOC_DU_AN = Path(__file__).resolve().parents[1]
THU_MUC_SRC = GOC_DU_AN / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from phan_tich_giao_duc.cau_hinh import CauHinh
from phan_tich_giao_duc.lop_co_so import LoiCauHinhError, LoiDuLieuError
from phan_tich_giao_duc.nap import BoKiemTraToanVen, nap_du_lieu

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
