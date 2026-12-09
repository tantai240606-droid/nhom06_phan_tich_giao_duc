"""Cong cu dong lenh tai du lieu goc tu Google Drive (Kenh 1) vao data/raw/ va data/external/.

Cach chay tu goc kho:
    python tai_du_lieu.py                 # tai tep con thieu, kiem SHA-256 moi tep
    python tai_du_lieu.py --ghi-de        # tai lai ca tep da co

Moi tep duoc tai theo drive_id khai ben canh duong_dan/sha256 trong cau_hinh.yaml (khong
tai ca thu muc Drive vi thu muc con chua huong_dan/ va PDF ke hoach), roi kiem kich thuoc
byte va SHA-256 bang BoKiemTraToanVen. Thu vien gdown (MIT, https://github.com/wkentaro/gdown)
chi duoc import ben trong ham tai, nen goi phan_tich_giao_duc va pytest khong can mang.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from phan_tich_giao_duc.cau_hinh import CauHinh

logger = logging.getLogger("tai_du_lieu")

# Tep dang tai ghi ra ten tam; chi doi ten thanh tep that sau khi kiem SHA-256 dat,
# nen data/raw/ khong bao gio giu mot tep tai do dang hoac sai ma bam.
DUOI_TEP_TAM = ".dang_tai"


def _dam_bao_duong_dan_src() -> Path:
    """Them thu muc src vao sys.path khi chay truc tiep va tra ve goc kho.

    Tham so:
        Khong nhan tham so.

    Tra ve:
        Doi tuong Path tro toi thu muc goc kho ma nguon.

    Ngoai le:
        Khong phat sinh ngoai le.
    """
    goc_kho = Path(__file__).resolve().parent
    thu_muc_src = goc_kho / "src"
    if thu_muc_src.is_dir():
        chuoi_src = str(thu_muc_src)
        if chuoi_src not in sys.path:
            sys.path.insert(0, chuoi_src)
    return goc_kho


def tao_bo_phan_tich_tham_so() -> argparse.ArgumentParser:
    """Tao bo phan tich tham so dong lenh cho tai_du_lieu.py.

    Tham so:
        Khong nhan tham so.

    Tra ve:
        Doi tuong ArgumentParser voi cac tuy chon --cau-hinh va --ghi-de.

    Ngoai le:
        Khong phat sinh ngoai le.
    """
    parser = argparse.ArgumentParser(
        description="Tai bo du lieu goc tu Google Drive vao data/raw/ va data/external/.",
    )
    parser.add_argument(
        "--cau-hinh",
        default="cau_hinh.yaml",
        help="Duong dan toi tep cau hinh YAML (mac dinh: cau_hinh.yaml).",
    )
    parser.add_argument(
        "--ghi-de",
        action="store_true",
        help="Tai lai va ghi de ngay ca khi cac tep trong data/ da ton tai.",
    )
    return parser


def liet_ke_tep_can_tai(du_lieu: Any) -> list[dict[str, Any]]:
    """Duyet de quy cau hinh, lay moi khoi khai ca duong_dan lan sha256 (moi khoi la 1 tep).

    Tham so:
        du_lieu: tu dien (hoac danh sach, gia tri don) doc tu cau_hinh.yaml.

    Tra ve:
        Danh sach tu dien {duong_dan, sha256, kich_thuoc, drive_id} theo thu tu trong YAML.

    Ngoai le:
        Khong phat sinh ngoai le.
    """
    cac_tep: list[dict[str, Any]] = []
    if isinstance(du_lieu, dict):
        if "duong_dan" in du_lieu and "sha256" in du_lieu:
            cac_tep.append(
                {
                    "duong_dan": str(du_lieu["duong_dan"]),
                    "sha256": str(du_lieu["sha256"]),
                    # Khoi diem thi ghi kich_thuoc_byte, khoi NSO/World Bank ghi so_byte.
                    "kich_thuoc": du_lieu.get("kich_thuoc_byte", du_lieu.get("so_byte")),
                    "drive_id": du_lieu.get("drive_id"),
                }
            )
        for gia_tri in du_lieu.values():
            cac_tep.extend(liet_ke_tep_can_tai(gia_tri))
    elif isinstance(du_lieu, list):
        for phan_tu in du_lieu:
            cac_tep.extend(liet_ke_tep_can_tai(phan_tu))
    return cac_tep


def tai_mot_tep(muc: dict[str, Any], cau_hinh: CauHinh, ghi_de: bool = False) -> Path:
    """Tai mot tep theo drive_id vao ten tam, kiem SHA-256 roi moi doi ten thanh tep that.

    Tham so:
        muc: mot phan tu do liet_ke_tep_can_tai tra ve.
        cau_hinh: doi tuong CauHinh de giai duong dan tuong doi theo goc du an.
        ghi_de: True thi tai lai ca khi tep da ton tai.

    Tra ve:
        Duong dan tep da co mat va khop kich thuoc, SHA-256.

    Ngoai le:
        LoiDuLieuError: chua khai drive_id, tai that bai, hoac lech kich thuoc/SHA-256.
        ImportError: chua cai gdown (pip install -r requirements.txt).
    """
    from phan_tich_giao_duc.lop_co_so import LoiDuLieuError
    from phan_tich_giao_duc.nap import BoKiemTraToanVen

    dich = cau_hinh.giai_duong_dan(muc["duong_dan"])
    if dich.is_file() and not ghi_de:
        # Tep da co: khong tai lai, chi kiem; lech thi nguoi dung chay lai voi --ghi-de.
        BoKiemTraToanVen.kiem_tra_tep(dich, muc["sha256"], muc["kich_thuoc"])
        logger.info("Da co va khop SHA-256, bo qua tai: %s", muc["duong_dan"])
        return dich
    if not muc["drive_id"]:
        raise LoiDuLieuError(
            "Chua khai drive_id trong cau_hinh.yaml (Drive Kenh 1 chua co tep); "
            "lay tep qua Kenh 2 theo data/raw/CACH_LAY_DU_LIEU.md",
            ten_tep=dich,
        )

    import gdown
    from gdown.exceptions import DownloadError

    dich.parent.mkdir(parents=True, exist_ok=True)
    tep_tam = dich.with_name(dich.name + DUOI_TEP_TAM)
    logger.info("Dang tai %s (drive_id=%s)", muc["duong_dan"], muc["drive_id"])
    try:
        ket_qua_tai = gdown.download(id=muc["drive_id"], output=str(tep_tam), quiet=True)
    except (DownloadError, OSError) as loi:
        tep_tam.unlink(missing_ok=True)
        raise LoiDuLieuError(f"Tai tu Google Drive that bai: {loi}", ten_tep=dich) from loi
    if ket_qua_tai is None:
        tep_tam.unlink(missing_ok=True)
        raise LoiDuLieuError("Google Drive khong tra ve tep (het han muc?)", ten_tep=dich)

    try:
        BoKiemTraToanVen.kiem_tra_tep(tep_tam, muc["sha256"], muc["kich_thuoc"])
    except LoiDuLieuError:
        tep_tam.unlink(missing_ok=True)
        raise
    tep_tam.replace(dich)
    logger.info("Da tai va khop SHA-256: %s", muc["duong_dan"])
    return dich


def tai_du_lieu_tu_drive(duong_dan_cau_hinh: Path, ghi_de: bool = False) -> list[Path]:
    """Tai moi tep khai trong cau_hinh.yaml tu Google Drive va kiem tra SHA-256.

    Tep loi khong dung ca vong lap: tai tiep cac tep con lai, cuoi cung moi bao mot loi
    liet ke du ten tep chua dat.

    Tham so:
        duong_dan_cau_hinh: duong dan toi tep cau_hinh.yaml.
        ghi_de: True neu cho phep tai lai va ghi de tep da co.

    Tra ve:
        Danh sach duong dan Path toi cac tep du lieu da co mat va khop SHA-256.

    Ngoai le:
        LoiDuLieuError: con it nhat mot tep chua tai hoac lech SHA-256.
    """
    from phan_tich_giao_duc.cau_hinh import CauHinh
    from phan_tich_giao_duc.lop_co_so import LoiDuLieuError

    cau_hinh = CauHinh.tu_yaml(duong_dan_cau_hinh)
    cac_tep = liet_ke_tep_can_tai(cau_hinh.du_lieu)
    logger.info("Bat dau: %d tep khai sha256 trong %s", len(cac_tep), duong_dan_cau_hinh.name)

    tep_dat: list[Path] = []
    tep_loi: list[str] = []
    for muc in cac_tep:
        try:
            tep_dat.append(tai_mot_tep(muc, cau_hinh, ghi_de))
        except LoiDuLieuError as loi:
            logger.error("%s: %s", muc["duong_dan"], loi)
            tep_loi.append(muc["duong_dan"])

    logger.info("Ket thuc: %d/%d tep dat, %d tep loi", len(tep_dat), len(cac_tep), len(tep_loi))
    if tep_loi:
        raise LoiDuLieuError(f"{len(tep_loi)} tep chua dat: {', '.join(tep_loi)}")
    return tep_dat


def main(argv: list[str] | None = None) -> int:
    """Diem vao chinh cua dong lenh tai_du_lieu.py.

    Tham so:
        argv: danh sach doi so dong lenh tuy chon (mac dinh lay tu sys.argv).

    Tra ve:
        Ma thoat chuong trinh (0 neu du tep va khop SHA-256, 1 neu co loi).

    Ngoai le:
        Khong de ngoai le tran ra; ghi loi qua logging va tra ma thoat 1.
    """
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    tham_so = tao_bo_phan_tich_tham_so().parse_args(argv)
    goc_kho = _dam_bao_duong_dan_src()
    from phan_tich_giao_duc.lop_co_so import LoiDuLieuError

    duong_dan_ch = Path(tham_so.cau_hinh)
    if not duong_dan_ch.is_absolute() and not duong_dan_ch.exists():
        ung_vien = goc_kho / duong_dan_ch
        if ung_vien.exists():
            duong_dan_ch = ung_vien

    try:
        tai_du_lieu_tu_drive(duong_dan_cau_hinh=duong_dan_ch, ghi_de=bool(tham_so.ghi_de))
    except ImportError as loi:
        logger.error("Thieu thu vien tai (%s); chay: pip install -r requirements.txt", loi)
        return 1
    except LoiDuLieuError as loi:
        logger.error("%s", loi)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
