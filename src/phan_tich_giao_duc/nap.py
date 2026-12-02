"""Mo-dun nap, kiem tra toan ven va hop nhat du lieu tu cac nguon da dinh dang."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .lop_co_so import NguonDuLieu


# --- VUNG NHANH CSV & KIEM TRA TOAN VEN (TAI) ---
class BoKiemTraToanVen:
    """Kiem tra su ton tai, kich thuoc byte va ma bam SHA-256 o che do chi doc."""

    @staticmethod
    def tinh_sha256(duong_dan: str | Path) -> str:
        """Tinh ma bam SHA-256 cua tep bang cach mo o che do chi doc 'rb'.

        Tham so:
            duong_dan: duong dan toi tep can tinh ma bam.

        Tra ve:
            Chuoi hexa 64 ky tu cua ma bam SHA-256.

        Ngoai le:
            LoiDuLieuError: khi tep khong ton tai hoac khong doc duoc.
        """
        raise NotImplementedError("Cai dat chi tiet BoKiemTraToanVen o Dot 2")

    @staticmethod
    def kiem_tra_tep(
        duong_dan: str | Path,
        sha256_ky_vong: str,
        kich_thuoc_ky_vong: int | None = None,
    ) -> bool:
        """Doi chieu kich thuoc byte va ma bam SHA-256 voi thong so khai bao.

        Tham so:
            duong_dan: duong dan toi tep can kiem tra.
            sha256_ky_vong: ma bam SHA-256 mong doi trong cau_hinh.yaml.
            kich_thuoc_ky_vong: kich thuoc byte mong doi (neu co).

        Tra ve:
            True neu khop hoan toan thong so toan ven.

        Ngoai le:
            LoiDuLieuError: khi tep thieu, sai kich thuoc hoac sai SHA-256.
        """
        raise NotImplementedError("Cai dat chi tiet kiem_tra_tep o Dot 2")


class NguonDiemThiCsv(NguonDuLieu):
    """Lop nap tep CSV diem thi THPT dang chuoi pyarrow, go BOM va gan lich thi."""

    def __init__(self, duong_dan: str | Path, ma_ky_thi: str) -> None:
        """Khoi tao nguon diem thi CSV voi duong dan va ma ky thi.

        Tham so:
            duong_dan: duong dan toi tep CSV diem thi.
            ma_ky_thi: ma ky thi ('2023', '2024', '2025_ct2006', '2025_ct2018', '2026').

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao.
        """
        super().__init__(duong_dan)
        self.ma_ky_thi = ma_ky_thi

    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep CSV bang pyarrow o dang string[pyarrow] va go UTF-8 BOM.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang DataFrame tho voi moi cot o dang chuoi.

        Ngoai le:
            LoiDuLieuError: khi khong doc duoc tep CSV.
        """
        raise NotImplementedError("Cai dat _doc_tho cho NguonDiemThiCsv o Dot 2")

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa nam_thi 4 chu so va gan thong tin lich ky thi.

        Tham so:
            df: bang DataFrame tho doc tu CSV.

        Tra ve:
            Bang DataFrame da chuan hoa so bo cot dinh danh ky thi.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc cua CSV diem thi.
        """
        raise NotImplementedError("Cai dat chuan_hoa_so_bo cho NguonDiemThiCsv o Dot 2")


class NguonDiemThiCt2006(NguonDiemThiCsv):
    """Nguon diem thi he CT GDPT 2006 (9 mon cu co GDCD, gan pd.NA 4 mon moi)."""

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Anh xa luoc do 9 mon he CT2006 va gan pd.NA cho cac mon chi co o CT2018.

        Tham so:
            df: bang DataFrame tho cua ky thi he CT2006.

        Tra ve:
            Bang DataFrame khop luoc do cot chuan cua he CT2006.

        Ngoai le:
            ThieuCotError: khi thieu cot mon thuoc he CT2006.
        """
        raise NotImplementedError("Cai dat chuan_hoa_so_bo cho NguonDiemThiCt2006 o Dot 2")


class NguonDiemThiCt2018(NguonDiemThiCsv):
    """Nguon diem thi he CT GDPT 2018 (12 cot moi, toi da 2 mon tu chon)."""

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Anh xa luoc do 12 cot mon moi, gan pd.NA cho diem_gdcd va tach he ma tinh.

        Luu y cot Tinh nam 2026 gom 34 ma tinh moi phan tan trong khoang 1..96,
        bi mat so 0 dau, sau khi zfill(2) thi trung bo ma_tinh_34.

        Tham so:
            df: bang DataFrame tho cua ky thi he CT2018.

        Tra ve:
            Bang DataFrame khop luoc do cot chuan cua he CT2018.

        Ngoai le:
            ThieuCotError: khi thieu cot mon thuoc he CT2018.
        """
        raise NotImplementedError("Cai dat chuan_hoa_so_bo cho NguonDiemThiCt2018 o Dot 2")


# --- VUNG DA DINH DANG & HOP NHAT (VU) ---