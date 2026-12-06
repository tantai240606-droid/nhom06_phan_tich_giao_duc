"""Diem vao dong lenh (CLI) dieu phoi cac giai doan pipeline phan tich giao duc."""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path
from typing import Any

CAC_GIAI_DOAN = ("nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca")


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

        raise NotImplementedError(
            f"Giai doan '{tham_so.giai_doan}' se duoc noi o Dot 3.",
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
