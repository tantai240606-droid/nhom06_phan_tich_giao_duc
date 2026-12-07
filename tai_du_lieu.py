"""Cong cu dong lenh tai du lieu goc tu Google Drive vao thu muc data/ (Dot 3)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LIEN_KET_GOOGLE_DRIVE_MAC_DINH = (
    "https://drive.google.com/drive/folders/"
    "1f0RUdvf57Y9DAdbXhk-eDybUIZNWxeTL?usp=drive_link"
)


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
        Doi tuong ArgumentParser voi cac tuy chon --cau-hinh, --url va --ghi-de.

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
        "--url",
        default=LIEN_KET_GOOGLE_DRIVE_MAC_DINH,
        help="Lien ket thu muc Google Drive chua thu muc data/ sach cua nhom.",
    )
    parser.add_argument(
        "--ghi-de",
        action="store_true",
        help="Tai lai va ghi de ngay ca khi cac tep trong data/ da ton tai.",
    )
    return parser


def tai_du_lieu_tu_drive(
    duong_dan_cau_hinh: Path,
    url_drive: str = LIEN_KET_GOOGLE_DRIVE_MAC_DINH,
    ghi_de: bool = False,
) -> list[Path]:
    """Tai thu muc data/ tu Google Drive ve may local va kiem tra SHA-256.

    Phan cong Dot 3 (TV2 - Vu): cai dat logic tai bang gdown / requests tu
    thu muc Google Drive luu tru tinh cua nhom vao dung vi tri data/raw/
    va data/external/, sau do goi BoKiemTraToanVen de doi chieu SHA-256.

    Tham so:
        duong_dan_cau_hinh: duong dan toi tep cau_hinh.yaml.
        url_drive: lien ket Google Drive chua thu muc data/.
        ghi_de: True neu cho phep tai lai va ghi de tep da co.

    Tra ve:
        Danh sach duong dan Path toi cac tep du lieu da tai va xac thuc.

    Ngoai le:
        NotImplementedError: khung khoi tao cho TV2 - Vu hoan thien o Dot 3.
    """
    raise NotImplementedError(
        "TV2 - Vu se hoan thien chuc nang tai du lieu tu Google Drive "
        f"({url_drive}) trong Dot 3."
    )


def main(argv: list[str] | None = None) -> int:
    """Diem vao chinh cua dong lenh tai_du_lieu.py.

    Tham so:
        argv: danh sach doi so dong lenh tuy chon (mac dinh lay tu sys.argv).

    Tra ve:
        Ma thoat chuong trinh (0 neu thanh cong, 1 neu xay ra loi).

    Ngoai le:
        Khong de ngoai le tran ra dang truy vet; bat va in thong bao ro rang.
    """
    tham_so = tao_bo_phan_tich_tham_so().parse_args(argv)
    goc_kho = _dam_bao_duong_dan_src()
    duong_dan_ch = Path(tham_so.cau_hinh)
    if not duong_dan_ch.is_absolute() and not duong_dan_ch.exists():
        ung_vien = goc_kho / duong_dan_ch
        if ung_vien.exists():
            duong_dan_ch = ung_vien

    try:
        tai_du_lieu_tu_drive(
            duong_dan_cau_hinh=duong_dan_ch,
            url_drive=tham_so.url,
            ghi_de=bool(tham_so.ghi_de),
        )
        return 0
    except Exception as loi:
        sys.stderr.write(f"Loi: {loi}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
