"""Diem vao dong lenh (CLI) dieu phoi cac giai doan pipeline phan tich giao duc."""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path
from typing import Any

CAC_GIAI_DOAN = ("nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca")
_CAC_KHOA_THONG_KE_LAM_SACH = (
    "gia_tri_thieu",
    "ban_ghi_trung",
    "kieu_sai",
    "danh_muc_chuan_hoa",
)
_MAC_DINH_BANG_CSV = {
    "b1_khoang_cach_tu_phan_vi": "ket_qua/bang/b1_khoang_cach_diem_theo_nhom_thu_nhap.csv",
    "b2_phan_cuc_noi_vung": "ket_qua/bang/b2_do_phan_tan_iqr_p90_p10_va_ngheo_vung.csv",
    "b3_co_cau_chon_mon": "ket_qua/bang/b3_dich_chuyen_4_nhom_va_hhi_9_mon_ct2018.csv",
    "b4_chi_tieu_tinh_va_tuong_quan": (
        "ket_qua/bang/b4_chi_tieu_kinh_te_giao_duc_va_diem_34tinh.csv"
    ),
}


def _dam_bao_duong_dan_src() -> Path:
    """Them thu muc src vao sys.path khi chay truc tiep va tra ve goc kho."""
    goc_kho = Path(__file__).resolve().parent
    thu_muc_src = goc_kho / "src"
    if thu_muc_src.is_dir():
        chuoi_src = str(thu_muc_src)
        if chuoi_src not in sys.path:
            sys.path.insert(0, chuoi_src)
    return goc_kho


def tao_bo_phan_tich_tham_so() -> argparse.ArgumentParser:
    """Tao bo phan tich tham so dong lenh cho chay.py theo Muc 5.3.

    Tham so:
        Khong nhan tham so.

    Tra ve:
        Doi tuong ArgumentParser da cau hinh --giai-doan va --cau-hinh.

    Ngoai le:
        Khong phat sinh ngoai le.
    """
    parser = argparse.ArgumentParser(
        description="Chuong trinh phan tich diem thi THPT va chi tieu dia kinh te.",
    )
    parser.add_argument(
        "--giai-doan",
        required=True,
        choices=CAC_GIAI_DOAN,
        help="Giai doan can chay: nap, lam-sach, phan-tich, bieu-do hoac tat-ca.",
    )
    parser.add_argument(
        "--cau-hinh",
        default="cau_hinh.yaml",
        help="Duong dan toi tep cau hinh YAML (mac dinh: cau_hinh.yaml).",
    )
    return parser


def _thiet_lap_nhat_ky(duong_dan_log: Path) -> logging.Logger:
    """Cau hinh logger ghi nhat ky vao tep ma khong day log tho ra stdout."""
    duong_dan_log.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("phan_tich_giao_duc")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    duong_dan_chuan = str(duong_dan_log.resolve())
    for xu_ly in list(logger.handlers):
        if isinstance(xu_ly, logging.FileHandler):
            if str(Path(xu_ly.baseFilename).resolve()) == duong_dan_chuan:
                return logger
            logger.removeHandler(xu_ly)
            xu_ly.close()

    bo_ghi = logging.FileHandler(duong_dan_log, mode="a", encoding="utf-8")
    bo_ghi.setLevel(logging.INFO)
    bo_ghi.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"),
    )
    logger.addHandler(bo_ghi)
    return logger


def _duyet_muc_co_sha256(obj: Any) -> list[dict[str, Any]]:
    """Thu thap de quy cac muc cau hinh co khai bao duong_dan va sha256."""
    ket_qua: list[dict[str, Any]] = []
    if isinstance(obj, dict):
        duong_dan = obj.get("duong_dan")
        sha256 = obj.get("sha256")
        if (
            isinstance(duong_dan, str)
            and duong_dan.strip()
            and isinstance(sha256, str)
            and sha256.strip()
        ):
            ket_qua.append(obj)
        for gia_tri in obj.values():
            ket_qua.extend(_duyet_muc_co_sha256(gia_tri))
    elif isinstance(obj, list):
        for phan_tu in obj:
            ket_qua.extend(_duyet_muc_co_sha256(phan_tu))
    return ket_qua


def _kiem_tra_toan_ven_nguon(cau_hinh: Any, logger: logging.Logger) -> None:
    """Doi chieu SHA-256 va kich thuoc cac tep nguon theo che_do_kiem_tra_sha256."""
    from phan_tich_giao_duc.lop_co_so import LoiCauHinhError
    from phan_tich_giao_duc.nap import BoKiemTraToanVen

    che_do = str(cau_hinh.lay("che_do_kiem_tra_sha256", "canh_bao")).strip()
    if che_do == "bo_qua":
        logger.info("Bo qua kiem tra SHA-256 theo cau hinh che_do_kiem_tra_sha256='bo_qua'.")
        return
    if che_do not in ("nghiem_ngat", "canh_bao"):
        raise LoiCauHinhError(
            f"Gia tri che_do_kiem_tra_sha256 khong hop le: '{che_do}'.",
        )

    nghiem_ngat = che_do == "nghiem_ngat"
    cac_muc = _duyet_muc_co_sha256(cau_hinh.du_lieu)
    for muc in cac_muc:
        tep = cau_hinh.giai_duong_dan(muc["duong_dan"])
        kich_thuoc_tho = muc.get("kich_thuoc_byte", muc.get("so_byte"))
        kich_thuoc = (
            int(kich_thuoc_tho)
            if isinstance(kich_thuoc_tho, int) and not isinstance(kich_thuoc_tho, bool)
            else None
        )
        BoKiemTraToanVen.kiem_tra_tep(
            tep,
            str(muc["sha256"]),
            kich_thuoc_ky_vong=kich_thuoc,
            nghiem_ngat=nghiem_ngat,
        )
    logger.info("Da kiem tra toan ven %d tep nguon (che_do=%s).", len(cac_muc), che_do)


def chay_giai_doan_nap(
    cau_hinh: Any,
    duong_dan_cau_hinh: Path,
    logger: logging.Logger,
) -> Path:
    """Thuc thi giai doan nap: kiem tra SHA-256, nap hop nhat va ghi tep parquet interim.

    Tham so:
        cau_hinh: doi tuong CauHinh da kiem tra hop le.
        duong_dan_cau_hinh: duong dan toi tep cau_hinh.yaml truyen cho nap_du_lieu.
        logger: doi tuong Logger ghi chi tiet vao ket_qua/nhat_ky.log.

    Tra ve:
        Doi tuong Path tro toi tep du_lieu_hop_nhat.parquet da ghi xuong dia.

    Ngoai le:
        LoiDuLieuError: khi kiem tra toan ven, nap hoac hop nhat du lieu that bai.
    """
    from phan_tich_giao_duc.nap import nap_du_lieu

    thoi_diem_bat_dau = time.perf_counter()
    logger.info("Bat dau giai doan nap voi cau hinh: %s", duong_dan_cau_hinh)

    _kiem_tra_toan_ven_nguon(cau_hinh, logger)
    df = nap_du_lieu(duong_dan_cau_hinh)

    pipeline = cau_hinh.lay("duong_dan_pipeline") or {}
    duong_dan_ra = cau_hinh.giai_duong_dan(
        pipeline.get("du_lieu_hop_nhat", "data/interim/du_lieu_hop_nhat.parquet"),
    )
    duong_dan_ra.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(duong_dan_ra, index=False)

    thoi_gian = time.perf_counter() - thoi_diem_bat_dau
    logger.info(
        "Hoan tat giai doan nap: %d dong, %d cot -> %s (%.2fs)",
        len(df),
        len(df.columns),
        duong_dan_ra,
        thoi_gian,
    )
    print("[xong] nap")
    return duong_dan_ra


def _tinh_thong_ke_lam_sach_noi_bo(
    bo_lam_sach: Any,
    df_tho: Any,
    df_sach: Any,
    so_loi_tung_buoc: dict[str, int],
) -> dict[str, int]:
    """Tam tinh 4 khoa thong ke lam sach cho den khi thong_ke_lam_sach duoc gop."""
    if hasattr(bo_lam_sach, "thong_ke"):
        ket_qua = bo_lam_sach.thong_ke(df_tho, df_sach)
        return {khoa: int(ket_qua.get(khoa, 0)) for khoa in _CAC_KHOA_THONG_KE_LAM_SACH}
    return {
        khoa: int(so_loi_tung_buoc.get(khoa, 0))
        for khoa in _CAC_KHOA_THONG_KE_LAM_SACH
    }


def chay_giai_doan_lam_sach(
    cau_hinh: Any,
    logger: logging.Logger,
) -> dict[str, Any]:
    """Thuc thi giai doan lam-sach: doc parquet hop nhat, chay BoLamSach, ghi parquet sach.

    Tham so:
        cau_hinh: doi tuong CauHinh da kiem tra hop le.
        logger: doi tuong Logger ghi chi tiet vao ket_qua/nhat_ky.log.

    Tra ve:
        Tu dien gom duong_dan_sach, so_dong_tho, so_dong_sach va thong_ke_lam_sach.

    Ngoai le:
        LoiDuLieuError: khi thieu tep dau vao hoac du lieu khong hop le.
        DuLieuRongError: khi bang hop nhat hoac bang sau lam sach bi rong.
    """
    import pandas as pd

    from phan_tich_giao_duc.lam_sach import BoLamSach
    from phan_tich_giao_duc.lop_co_so import DuLieuRongError, LoiDuLieuError

    thoi_diem_bat_dau = time.perf_counter()
    pipeline = cau_hinh.lay("duong_dan_pipeline") or {}
    duong_dan_vao = cau_hinh.giai_duong_dan(
        pipeline.get("du_lieu_hop_nhat", "data/interim/du_lieu_hop_nhat.parquet"),
    )
    if not duong_dan_vao.is_file():
        raise LoiDuLieuError(
            f"Chua co tep dau vao giai doan lam-sach: {duong_dan_vao}",
            ten_tep=duong_dan_vao,
        )

    logger.info("Bat dau giai doan lam-sach tu tep: %s", duong_dan_vao)
    df_tho = pd.read_parquet(duong_dan_vao)
    if df_tho.empty:
        raise DuLieuRongError("Bang du lieu hop nhat dang rong, khong the lam sach.")

    bo = BoLamSach.tu_cau_hinh(cau_hinh)
    tong_quy_tac = len(bo)
    df_hien_tai = df_tho.copy()
    so_loi_tung_buoc: dict[str, int] = {}
    for chi_so in range(tong_quy_tac):
        quy_tac = bo[chi_so]
        so_dong_truoc = len(df_hien_tai)
        df_hien_tai, dem = quy_tac.ap_dung(df_hien_tai)
        khoa = quy_tac.loai_khuyet_tat
        so_loi_tung_buoc[khoa] = so_loi_tung_buoc.get(khoa, 0) + int(dem)
        logger.info(
            "[%d/%d] %s: %d khuyet tat '%s' (%d -> %d dong)",
            chi_so + 1,
            tong_quy_tac,
            type(quy_tac).__name__,
            dem,
            khoa,
            so_dong_truoc,
            len(df_hien_tai),
        )

    thong_ke = _tinh_thong_ke_lam_sach_noi_bo(
        bo,
        df_tho,
        df_hien_tai,
        so_loi_tung_buoc,
    )
    duong_dan_ra = cau_hinh.giai_duong_dan(
        pipeline.get("du_lieu_sach", "data/processed/du_lieu_sach.parquet"),
    )
    duong_dan_ra.parent.mkdir(parents=True, exist_ok=True)
    df_hien_tai.to_parquet(duong_dan_ra, index=False)

    thoi_gian = time.perf_counter() - thoi_diem_bat_dau
    logger.info(
        "Hoan tat giai doan lam-sach: %d -> %d dong, thong_ke=%s -> %s (%.2fs)",
        len(df_tho),
        len(df_hien_tai),
        thong_ke,
        duong_dan_ra,
        thoi_gian,
    )
    print("[xong] lam-sach")
    return {
        "duong_dan_sach": duong_dan_ra,
        "so_dong_tho": int(len(df_tho)),
        "so_dong_sach": int(len(df_hien_tai)),
        "thong_ke_lam_sach": thong_ke,
    }


def _lay_bon_bang_phan_tich(bo_phan_tich: Any, df_sach: Any) -> dict[str, Any]:
    """Goi phuong thuc tra ve 4 bang b1..b4 cua BoPhanTich sau khi TV4 gop PR1."""
    for ten_phuong_thuc in (
        "tao_cac_bang_tong_hop",
        "cac_bang_tong_hop",
        "tao_bon_bang",
        "xuat_cac_bang",
        "bang_tong_hop",
    ):
        phuong_thuc = getattr(bo_phan_tich, ten_phuong_thuc, None)
        if callable(phuong_thuc):
            return dict(phuong_thuc(df_sach))
    raise NotImplementedError(
        "Phuong thuc xuat 4 bang cua BoPhanTich se duoc noi sau PR1 cua TV4 - Nghi.",
    )


def chay_giai_doan_phan_tich(
    cau_hinh: Any,
    logger: logging.Logger,
) -> dict[str, Any]:
    """Thuc thi giai doan phan-tich: doc parquet sach, tinh 19 khoa va ghi 4 CSV.

    Tham so:
        cau_hinh: doi tuong CauHinh da kiem tra hop le.
        logger: doi tuong Logger ghi chi tiet vao ket_qua/nhat_ky.log.

    Tra ve:
        Tu dien gom ket_qua (19 khoa) va danh sach duong dan 4 tep CSV da ghi.

    Ngoai le:
        LoiDuLieuError: khi thieu tep dau vao hoac du lieu khong hop le.
        DuLieuRongError: khi bang du lieu sach rong.
        NotImplementedError: khi PR1 cua TV4 chua duoc gop vao main.
    """
    import pandas as pd

    from phan_tich_giao_duc.lop_co_so import DuLieuRongError, LoiDuLieuError
    from phan_tich_giao_duc.phan_tich import BoPhanTich

    thoi_diem_bat_dau = time.perf_counter()
    pipeline = cau_hinh.lay("duong_dan_pipeline") or {}
    duong_dan_vao = cau_hinh.giai_duong_dan(
        pipeline.get("du_lieu_sach", "data/processed/du_lieu_sach.parquet"),
    )
    if not duong_dan_vao.is_file():
        raise LoiDuLieuError(
            f"Chua co tep dau vao giai doan phan-tich: {duong_dan_vao}",
            ten_tep=duong_dan_vao,
        )

    logger.info("Bat dau giai doan phan-tich tu tep: %s", duong_dan_vao)
    df_sach = pd.read_parquet(duong_dan_vao)
    if df_sach.empty:
        raise DuLieuRongError("Bang du lieu sach dang rong, khong the phan tich.")

    bo_phan_tich = BoPhanTich(cau_hinh)
    ket_qua = bo_phan_tich.tra_loi_cau_hoi(df_sach)
    cac_bang = _lay_bon_bang_phan_tich(bo_phan_tich, df_sach)

    dau_ra = cau_hinh.lay("dau_ra") or {}
    bang_cau_hinh = dau_ra.get("bang_csv") or _MAC_DINH_BANG_CSV
    ds_bang: list[str] = []
    for ten_khoa, duong_dan_tuong_doi in bang_cau_hinh.items():
        bang_df = cac_bang.get(ten_khoa)
        if bang_df is None:
            bang_df = cac_bang.get(str(ten_khoa)[:2])
        if bang_df is None:
            raise LoiDuLieuError(
                f"Thieu bang '{ten_khoa}' trong ket qua 4 bang cua BoPhanTich.",
            )
        if "sbd" in bang_df.columns:
            bang_df = bang_df.drop(columns=["sbd"])
        duong_dan_csv = cau_hinh.giai_duong_dan(str(duong_dan_tuong_doi))
        duong_dan_csv.parent.mkdir(parents=True, exist_ok=True)
        bang_df.to_csv(duong_dan_csv, index=False, encoding="utf-8")
        ds_bang.append(str(duong_dan_tuong_doi))
        logger.info("Da ghi bang %s (%d dong) -> %s", ten_khoa, len(bang_df), duong_dan_csv)

    thoi_gian = time.perf_counter() - thoi_diem_bat_dau
    logger.info(
        "Hoan tat giai doan phan-tich: %d chi so, %d tep CSV (%.2fs)",
        len(ket_qua),
        len(ds_bang),
        thoi_gian,
    )
    print("[xong] phan-tich")
    return {"ket_qua": ket_qua, "bang": ds_bang}


def main(argv: list[str] | None = None) -> int:
    """Diem vao chinh cua giao dien dong lenh chay.py.

    Tham so:
        argv: danh sach doi so dong lenh tuy chon (mac dinh lay tu sys.argv).

    Tra ve:
        Ma thoat chuong trinh (0 neu thanh cong, 1 neu xay ra loi).

    Ngoai le:
        Khong de ngoai le tran ra dang truy vet; bat va ghi thong bao ro rang.
    """
    tham_so = tao_bo_phan_tich_tham_so().parse_args(argv)
    goc_kho = _dam_bao_duong_dan_src()

    from phan_tich_giao_duc.cau_hinh import CauHinh
    from phan_tich_giao_duc.lop_co_so import LoiDuLieuError

    logger: logging.Logger | None = None
    try:
        duong_dan_ch = Path(tham_so.cau_hinh)
        if not duong_dan_ch.is_absolute() and not duong_dan_ch.exists():
            ung_vien = goc_kho / duong_dan_ch
            if ung_vien.exists():
                duong_dan_ch = ung_vien

        cau_hinh = CauHinh.tu_yaml(duong_dan_ch)
        pipeline = cau_hinh.lay("duong_dan_pipeline") or {}
        duong_dan_log = cau_hinh.giai_duong_dan(
            pipeline.get("nhat_ky_log", "ket_qua/nhat_ky.log"),
        )
        logger = _thiet_lap_nhat_ky(duong_dan_log)

        if tham_so.giai_doan == "nap":
            chay_giai_doan_nap(cau_hinh, duong_dan_ch, logger)
            return 0
        if tham_so.giai_doan == "lam-sach":
            chay_giai_doan_lam_sach(cau_hinh, logger)
            return 0
        if tham_so.giai_doan == "phan-tich":
            chay_giai_doan_phan_tich(cau_hinh, logger)
            return 0

        raise NotImplementedError(
            f"Giai doan '{tham_so.giai_doan}' se duoc noi o c2 Dot 3.",
        )
    except LoiDuLieuError as loi:
        if logger is not None:
            logger.error("Loi du lieu/cau hinh: %s", loi)
        sys.stderr.write(f"Loi: {loi}\n")
        return 1
    except Exception as loi:
        if logger is not None:
            logger.exception("Loi he thong khi chay giai doan '%s'", tham_so.giai_doan)
        sys.stderr.write(f"Loi he thong: {loi}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
