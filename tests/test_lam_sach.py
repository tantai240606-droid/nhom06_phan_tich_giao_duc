"""Kiem thu offline cho cac quy tac lam sach trong lam_sach.py."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
import yaml

from phan_tich_giao_duc import lam_sach, thong_ke_lam_sach
from phan_tich_giao_duc.lam_sach import (
    CAC_KHOA_THONG_KE,
    QuyTacBanGhiTrung,
    QuyTacChuanHoaDanhMuc,
    QuyTacGiaTriThieu,
    QuyTacKieuDuLieu,
)
from phan_tich_giao_duc.lop_co_so import (
    CotToanThieuError,
    DuLieuRongError,
    LoiCauHinhError,
    LoiDuLieuError,
    ThieuCotError,
)

THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_MAU = THU_MUC_GOC / "tests" / "du_lieu_mau"


@pytest.fixture(scope="module")
def cau_hinh() -> dict:
    """Doc cau_hinh_mau.yaml (cung ten khoa voi cau_hinh.yaml) lay tham so lam sach."""
    with open(THU_MUC_MAU / "cau_hinh_mau.yaml", encoding="utf-8") as tep:
        return yaml.safe_load(tep)


@pytest.fixture(scope="module")
def dap_an() -> dict:
    """Dap an tinh tay cua df_hop_nhat_mau, ghi trong cau_hinh.yaml (du_lieu_mau)."""
    with open(THU_MUC_GOC / "cau_hinh.yaml", encoding="utf-8") as tep:
        return yaml.safe_load(tep)["du_lieu_mau"]["dap_an_hop_nhat"]


@pytest.fixture
def df_hop_nhat_mau() -> pd.DataFrame:
    """Bang hop nhat mau 18 dong, giu dang chuoi tho nhu dau ra giai doan nap."""
    return pd.read_csv(THU_MUC_MAU / "df_hop_nhat_mau.csv", dtype=str)


@pytest.fixture
def quy_tac_kieu(cau_hinh: dict) -> QuyTacKieuDuLieu:
    """Khoi tao QuyTacKieuDuLieu tu khoi lam_sach cua cau_hinh_mau.yaml."""
    ls = cau_hinh["lam_sach"]
    return QuyTacKieuDuLieu(
        cot_diem=ls["cot_diem_13"],
        do_dai_sbd=ls["do_dai_sbd"],
        diem_toi_thieu=ls["diem_toi_thieu"],
        diem_toi_da=ls["diem_toi_da"],
    )


def test_quy_tac_kieu_du_lieu_dem_dung_kieu_sai_tren_bo_mau(
    quy_tac_kieu: QuyTacKieuDuLieu,
    df_hop_nhat_mau: pd.DataFrame,
    dap_an: dict,
) -> None:
    """So o sai kieu khop dap an tinh tay: "7,5", "11.5" va SBD "1000303"."""
    _, so_loi = quy_tac_kieu.ap_dung(df_hop_nhat_mau)

    assert quy_tac_kieu.loai_khuyet_tat == "kieu_sai"
    assert so_loi == dap_an["kieu_sai"]


def test_quy_tac_kieu_du_lieu_giu_df_goc_va_chuan_hoa_kieu(
    quy_tac_kieu: QuyTacKieuDuLieu,
    df_hop_nhat_mau: pd.DataFrame,
    cau_hinh: dict,
) -> None:
    """Khong sua df goc, goi lap cho cung ket qua; SBD 8 ky tu, diem float32."""
    df_goc = df_hop_nhat_mau.copy()

    df_moi, so_loi = quy_tac_kieu.ap_dung(df_hop_nhat_mau)
    df_lan_2, so_loi_lan_2 = quy_tac_kieu.ap_dung(df_hop_nhat_mau)

    pd.testing.assert_frame_equal(df_hop_nhat_mau, df_goc)
    pd.testing.assert_frame_equal(df_moi, df_lan_2)
    assert so_loi == so_loi_lan_2
    assert df_moi.loc[11, "sbd"] == "01000303"
    assert df_moi["sbd"].str.len().eq(8).all()
    assert pd.api.types.is_datetime64_ns_dtype(df_moi["ngay_thi"])
    for cot in cau_hinh["lam_sach"]["cot_diem_13"]:
        assert df_moi[cot].dtype == "float32", cot
    assert pd.isna(df_moi.loc[6, "diem_vat_ly"])   # "7,5" -> NaN
    assert pd.isna(df_moi.loc[6, "diem_hoa_hoc"])  # 11.5 ngoai [0, 10] -> NaN
    assert df_moi.loc[6, "diem_sinh_hoc"] == pytest.approx(5.75)


@pytest.mark.parametrize(
    ("cot", "gia_tri", "so_loi_them"),
    [
        ("sbd", float("nan"), 1),
        ("sbd", " ", 1),
        ("ngay_thi", float("nan"), 1),
        ("ngay_thi", " ", 1),
        ("diem_vat_ly", float("nan"), 0),
        ("diem_vat_ly", " ", 0),
    ],
)
def test_quy_tac_kieu_du_lieu_o_trong_sbd_ngay_thi_la_kieu_sai(
    quy_tac_kieu: QuyTacKieuDuLieu,
    df_hop_nhat_mau: pd.DataFrame,
    cot: str,
    gia_tri: object,
    so_loi_them: int,
) -> None:
    """NaN/khoang trang o sbd, ngay_thi tinh kieu_sai; o cot diem la trong hop le."""
    _, so_loi_goc = quy_tac_kieu.ap_dung(df_hop_nhat_mau)
    df_loi = df_hop_nhat_mau.copy()
    df_loi.loc[0, cot] = gia_tri

    df_moi, so_loi = quy_tac_kieu.ap_dung(df_loi)

    assert so_loi == so_loi_goc + so_loi_them
    assert pd.isna(df_moi.loc[0, cot])


def test_quy_tac_kieu_du_lieu_sbd_so_va_qua_do_dai(
    quy_tac_kieu: QuyTacKieuDuLieu,
) -> None:
    """SBD kieu int64 khong gay TypeError va SBD vuot 8 chu so bi tinh kieu_sai -> NA."""
    df_int = pd.DataFrame(
        {
            "sbd": [1000001, 10000002, 100000001],
            "ngay_thi": ["2025-06-26"] * 3,
            "diem_toan": ["8.0", "7.5", "6.0"],
            "diem_ngu_van": ["7.0", "6.5", "5.5"],
        }
    )

    df_moi, so_loi = quy_tac_kieu.ap_dung(df_int)

    # Tinh tay: 1000001 (7 so -> zfill), 100000001 (9 so -> NA) => 2 o kieu_sai.
    assert so_loi == 2
    assert df_moi.loc[0, "sbd"] == "01000001"
    assert df_moi.loc[1, "sbd"] == "10000002"
    assert pd.isna(df_moi.loc[2, "sbd"])


def test_quy_tac_kieu_du_lieu_bao_loi_dau_vao_khong_hop_le(
    quy_tac_kieu: QuyTacKieuDuLieu,
    df_hop_nhat_mau: pd.DataFrame,
) -> None:
    """Bang rong, thieu cot bat buoc hoac cot bat buoc toan trong deu bao loi."""
    with pytest.raises(DuLieuRongError):
        quy_tac_kieu.ap_dung(df_hop_nhat_mau.iloc[0:0])

    with pytest.raises(ThieuCotError) as loi_thieu:
        quy_tac_kieu.ap_dung(df_hop_nhat_mau.drop(columns="ngay_thi"))
    assert loi_thieu.value.ten_cot == "ngay_thi"

    df_toan_trong = df_hop_nhat_mau.assign(diem_ngu_van=" ")
    with pytest.raises(CotToanThieuError) as loi_trong:
        quy_tac_kieu.ap_dung(df_toan_trong)
    assert loi_trong.value.ten_cot == "diem_ngu_van"


@pytest.fixture
def df_sau_kieu(
    quy_tac_kieu: QuyTacKieuDuLieu,
    df_hop_nhat_mau: pd.DataFrame,
) -> pd.DataFrame:
    """Bang mau sau QuyTacKieuDuLieu, dung thu tu chay da chot cua pipeline."""
    df_moi, _ = quy_tac_kieu.ap_dung(df_hop_nhat_mau)
    return df_moi


def test_quy_tac_gia_tri_thieu_bo_dong_thieu_ca_toan_lan_van(
    df_sau_kieu: pd.DataFrame,
    cau_hinh: dict,
    dap_an: dict,
) -> None:
    """Chi bo dong 62000003 (thieu ca hai mon); 02000002 chi thieu Van van giu."""
    quy_tac = QuyTacGiaTriThieu(xu_ly=cau_hinh["lam_sach"]["xu_ly_gia_tri_thieu"])

    df_moi, so_loi = quy_tac.ap_dung(df_sau_kieu)

    assert quy_tac.loai_khuyet_tat == "gia_tri_thieu"
    assert so_loi == dap_an["gia_tri_thieu"]
    assert len(df_moi) == dap_an["so_dong_truoc"] - dap_an["gia_tri_thieu"]
    assert "62000003" not in set(df_moi["sbd"])
    assert "02000002" in set(df_moi["sbd"])


def test_quy_tac_gia_tri_thieu_giu_dong_van_dem_va_khong_sua_df_goc(
    df_sau_kieu: pd.DataFrame,
    dap_an: dict,
) -> None:
    """Che do giu_dong chi dem; ca hai che do deu khong sua df dau vao."""
    df_goc = df_sau_kieu.copy()

    df_giu, so_loi_giu = QuyTacGiaTriThieu(xu_ly="giu_dong").ap_dung(df_sau_kieu)
    QuyTacGiaTriThieu(xu_ly="bo_dong").ap_dung(df_sau_kieu)

    assert so_loi_giu == dap_an["gia_tri_thieu"]
    assert len(df_giu) == dap_an["so_dong_truoc"]
    pd.testing.assert_frame_equal(df_sau_kieu, df_goc)


def test_quy_tac_gia_tri_thieu_tu_choi_cach_xu_ly_la() -> None:
    """Gia tri xu_ly ngoai bo_dong/giu_dong la loi cau hinh."""
    with pytest.raises(LoiCauHinhError):
        QuyTacGiaTriThieu(xu_ly="xoa")


def test_quy_tac_gia_tri_thieu_bao_loi_dau_vao_khong_hop_le(
    df_sau_kieu: pd.DataFrame,
) -> None:
    """Bang rong, thieu cot Toan/Van hoac cot Toan/Van toan trong deu bao loi."""
    quy_tac = QuyTacGiaTriThieu()

    with pytest.raises(DuLieuRongError):
        quy_tac.ap_dung(df_sau_kieu.iloc[0:0])

    with pytest.raises(ThieuCotError) as loi_thieu:
        quy_tac.ap_dung(df_sau_kieu.drop(columns="diem_ngu_van"))
    assert loi_thieu.value.ten_cot == "diem_ngu_van"

    with pytest.raises(CotToanThieuError) as loi_trong:
        quy_tac.ap_dung(df_sau_kieu.assign(diem_toan=float("nan")))
    assert loi_trong.value.ten_cot == "diem_toan"


def test_quy_tac_ban_ghi_trung_bo_ban_sau_theo_khoa_yaml(
    df_sau_kieu: pd.DataFrame,
    cau_hinh: dict,
    dap_an: dict,
) -> None:
    """Sau Kieu -> GiaTriThieu, bo 2 ban sau cua 01000001 va 02000001, con 15 dong."""
    ls = cau_hinh["lam_sach"]
    df_khong_thieu, _ = QuyTacGiaTriThieu(xu_ly=ls["xu_ly_gia_tri_thieu"]).ap_dung(
        df_sau_kieu
    )
    quy_tac = QuyTacBanGhiTrung(khoa=ls["khoa_ban_ghi_trung"])

    df_moi, so_loi = quy_tac.ap_dung(df_khong_thieu)

    assert quy_tac.loai_khuyet_tat == "ban_ghi_trung"
    assert so_loi == dap_an["ban_ghi_trung"]
    assert len(df_moi) == dap_an["so_dong_sau"]
    assert list(df_moi.index[:3]) == [0, 1, 2]   # giu ban dau (keep="first")
    assert 8 not in df_moi.index and 9 not in df_moi.index


def test_quy_tac_ban_ghi_trung_khong_coi_sbd_na_la_trung(
    quy_tac_kieu: QuyTacKieuDuLieu,
    df_hop_nhat_mau: pd.DataFrame,
    cau_hinh: dict,
) -> None:
    """SBD sai dinh dang bi gan pd.NA o buoc Kieu khong duoc coi la trung nhau.

    Cac dong NA (ca ban nhan doi) deu giu; chi ban sau cua 02000001 bi bo.
    """
    df_tron = df_hop_nhat_mau.iloc[[0, 1, 2]].assign(sbd=["abc", "xy", "02000001"])
    df_sau_kieu, _ = quy_tac_kieu.ap_dung(df_tron)
    assert df_sau_kieu["sbd"].isna().sum() == 2

    quy_tac = QuyTacBanGhiTrung(khoa=cau_hinh["lam_sach"]["khoa_ban_ghi_trung"])
    df_moi, so_loi = quy_tac.ap_dung(
        pd.concat([df_sau_kieu, df_sau_kieu.iloc[[0, 2]]], ignore_index=True)
    )

    assert so_loi == 1
    assert len(df_moi) == 4
    assert df_moi["sbd"].isna().sum() == 3


def test_quy_tac_ban_ghi_trung_bao_loi_dau_vao_khong_hop_le(
    df_sau_kieu: pd.DataFrame,
    cau_hinh: dict,
) -> None:
    """Bang rong, thieu cot khoa hoac cot khoa toan NA deu bao loi."""
    quy_tac = QuyTacBanGhiTrung(khoa=cau_hinh["lam_sach"]["khoa_ban_ghi_trung"])

    with pytest.raises(DuLieuRongError):
        quy_tac.ap_dung(df_sau_kieu.iloc[0:0])

    with pytest.raises(ThieuCotError) as loi_thieu:
        quy_tac.ap_dung(df_sau_kieu.drop(columns="nam_thi"))
    assert loi_thieu.value.ten_cot == "nam_thi"

    with pytest.raises(CotToanThieuError) as loi_trong:
        quy_tac.ap_dung(df_sau_kieu.assign(sbd=pd.NA))
    assert loi_trong.value.ten_cot == "sbd"

    # nam_thi van la chuoi tho sau buoc Kieu: o chi co khoang trang tinh la thieu
    with pytest.raises(CotToanThieuError) as loi_khoang_trang:
        quy_tac.ap_dung(df_sau_kieu.assign(nam_thi=" "))
    assert loi_khoang_trang.value.ten_cot == "nam_thi"


@pytest.mark.parametrize("khoa_sai", ["sbd", [], ["nam_thi", 2025]])
def test_quy_tac_ban_ghi_trung_tu_choi_khoa_khong_hop_le(khoa_sai: object) -> None:
    """khoa_ban_ghi_trung phai la danh sach ten cot khong rong, sai la loi cau hinh."""
    with pytest.raises(LoiCauHinhError):
        QuyTacBanGhiTrung(khoa=khoa_sai)


def test_lam_sach_bang_hop_nhat_mau(
    df_hop_nhat_mau: pd.DataFrame,
    cau_hinh: dict,
    dap_an: dict,
) -> None:
    """18 dong -> 15 (bo 1 dong thieu + 2 dong trung); 13 cot diem float32, SBD 8 ky tu."""
    df_sach = lam_sach(df_hop_nhat_mau)

    assert len(df_hop_nhat_mau) == dap_an["so_dong_truoc"]
    assert len(df_sach) == dap_an["so_dong_sau"]
    for cot in cau_hinh["lam_sach"]["cot_diem_13"]:
        assert df_sach[cot].dtype == "float32", cot
    assert df_sach["sbd"].str.len().eq(cau_hinh["lam_sach"]["do_dai_sbd"]).all()


def test_lam_sach_goi_hai_lan_bat_bien(df_hop_nhat_mau: pd.DataFrame) -> None:
    """lam_sach khong sua df goc va goi 2 lan cho cung ket qua."""
    df_goc = df_hop_nhat_mau.copy()

    lan_1 = lam_sach(df_hop_nhat_mau)
    lan_2 = lam_sach(df_hop_nhat_mau)

    pd.testing.assert_frame_equal(df_hop_nhat_mau, df_goc)
    pd.testing.assert_frame_equal(lan_1, lan_2)


def test_lam_sach_bang_rong(df_hop_nhat_mau: pd.DataFrame) -> None:
    """Hop dong cua lam_sach: bang du cot nhung 0 dong bao DuLieuRongError.

    BoLamSach.chay chan ngay o buoc kiem df.empty, truoc khi chay quy tac nao.
    """
    with pytest.raises(DuLieuRongError):
        lam_sach(df_hop_nhat_mau.iloc[0:0])


def test_lam_sach_thieu_cot_bat_buoc(df_hop_nhat_mau: pd.DataFrame) -> None:
    """Hop dong cua lam_sach: bang mat cot ma_mon_ngoai_ngu bao ThieuCotError dung ten cot.

    Thieu cot khac o trong: o ngoai ngu trong la hop le (mon tu chon), con cot bien mat
    la loi cau truc dau vao nen QuyTacChuanHoaDanhMuc khong chuan hoa duoc. Loi phai di
    xuyen 3 quy tac dau ma khong bi nuot, chung minh quy tac 4 nam trong chuoi.
    """
    with pytest.raises(ThieuCotError) as loi:
        lam_sach(df_hop_nhat_mau.drop(columns="ma_mon_ngoai_ngu"))
    assert loi.value.ten_cot == "ma_mon_ngoai_ngu"


def test_lam_sach_cot_toan_thieu(df_hop_nhat_mau: pd.DataFrame) -> None:
    """Hop dong cua lam_sach: cot diem_toan toan trong bao CotToanThieuError dung ten cot."""
    with pytest.raises(CotToanThieuError) as loi:
        lam_sach(df_hop_nhat_mau.assign(diem_toan=None))
    assert loi.value.ten_cot == "diem_toan"


def test_thong_ke_lam_sach_khop_tinh_tay_mau(
    df_hop_nhat_mau: pd.DataFrame,
    dap_an: dict,
) -> None:
    """18 dong -> 15 dong; 4 khoa dung thu tu, kieu int, khop dap_an_hop_nhat.

    Tinh tay tren df_hop_nhat_mau.csv:
        gia_tri_thieu = 1      : 62000003 thieu ca Toan (" ") lan Ngu van
        ban_ghi_trung = 2      : 01000001 x2 va 02000001 x2 -> bo 2 ban sau
        kieu_sai = 3           : "7,5", "11.5" va SBD "1000303" thieu so 0 dau
        danh_muc_chuan_hoa = 1 : ma_mon_ngoai_ngu "n1 " -> "N1"
    """
    truoc_goc = df_hop_nhat_mau.copy()
    sau = lam_sach(df_hop_nhat_mau)

    thong_ke = thong_ke_lam_sach(df_hop_nhat_mau, sau)

    assert len(sau) == dap_an["so_dong_sau"]
    assert list(thong_ke) == list(CAC_KHOA_THONG_KE)
    assert thong_ke == {khoa: dap_an[khoa] for khoa in CAC_KHOA_THONG_KE}
    assert all(type(gia_tri) is int for gia_tri in thong_ke.values())
    pd.testing.assert_frame_equal(df_hop_nhat_mau, truoc_goc)


def test_thong_ke_lam_sach_bang_sau_khong_khop(df_hop_nhat_mau: pd.DataFrame) -> None:
    """Bang sau lech so dong voi ket qua lam sach cua truoc bao LoiDuLieuError."""
    sau = lam_sach(df_hop_nhat_mau)

    with pytest.raises(LoiDuLieuError):
        thong_ke_lam_sach(df_hop_nhat_mau, sau.iloc[:-1])


def test_quy_tac_chuan_hoa_danh_muc_dem_nhan_sua_va_ngoai_danh_muc() -> None:
    """Dem dong doi nhan (strip/upper) va dong ngoai danh muc; o rong khong tinh."""
    df = pd.DataFrame({"ma_mon_ngoai_ngu": ["N1", "n1 ", "X9", None, "  "]})
    quy_tac = QuyTacChuanHoaDanhMuc({"ma_mon_ngoai_ngu": ["N1", "N2"]}, ["ma_mon_ngoai_ngu"])

    df_moi, so_loi = quy_tac.ap_dung(df)

    # Tinh tay: "n1 " -> "N1" (1 dong sua), "X9" ngoai danh muc -> NA (1 dong);
    # None va "  " la trong hop le, khong tinh -> tong 2.
    assert so_loi == 2
    assert df_moi["ma_mon_ngoai_ngu"].tolist()[:2] == ["N1", "N1"]
    assert df_moi["ma_mon_ngoai_ngu"].iloc[2:].isna().all()
    assert df["ma_mon_ngoai_ngu"].iloc[1] == "n1 "  # df goc khong doi


@pytest.mark.parametrize(
    "danh_muc",
    [{}, {"ma_mon_ngoai_ngu": []}, {"ma_mon_ngoai_ngu": ["n1"]}],
)
def test_quy_tac_chuan_hoa_danh_muc_tu_choi_cau_hinh_sai(danh_muc: dict) -> None:
    """Danh muc rong hoac nhan chua viet hoa -> LoiCauHinhError ngay khi khoi tao."""
    with pytest.raises(LoiCauHinhError):
        QuyTacChuanHoaDanhMuc(danh_muc, ["ma_mon_ngoai_ngu"])
