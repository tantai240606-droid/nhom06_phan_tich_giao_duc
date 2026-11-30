"""Mo-dun nap du lieu da dinh dang va hop nhat cac nguon."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .lop_co_so import NguonDuLieu

# --- VUNG NGUON DIEM THI CSV (TAI) ---

# --- VUNG NGUON DA DINH DANG & HOP NHAT (VU) ---


class NguonJsonStatNso(NguonDuLieu):
    """Doc tep JSON-stat 1.x cua NSO va bung cac chieu thanh bang dai."""

    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep JSON-stat goc, bo byte NUL cuoi tep trong bo nho.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang dai gom cac cot chieu, gia_tri va trang_thai.

        Ngoai le:
            LoiDuLieuError: noi dung khong phai JSON-stat hop le.
        """
        raise NotImplementedError("Cai dat o Dot 2")

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chon muc Tong so, loai dong tong va chuan hoa ten tinh, nam, gia tri so.

        Tham so:
            df: bang dai vua doc tu _doc_tho().

        Tra ve:
            Bang gom ten_tinh_nso, nam va gia tri so, moi tinh moi nam mot dong.

        Ngoai le:
            ThieuCotError: thieu cot dia phuong, nam hoac gia tri.
        """
        raise NotImplementedError("Cai dat o Dot 2")

    def bung_chieu_json(self, khoi: dict[str, object]) -> pd.DataFrame:
        """Bung khoi JSON-stat theo thu tu hang thanh bang dai.

        Tham so:
            khoi: tu dien chua dimension, value va status cua JSON-stat.

        Tra ve:
            Bang dai, moi dong la mot to hop nhan cua cac chieu.

        Ngoai le:
            ThieuCotError: khoi thieu chieu hoac mang gia tri.
        """
        raise NotImplementedError("Cai dat o Dot 2")


class NguonExcelNienGiam(NguonDuLieu):
    """Doc tep Excel nien giam tieu de 2 tang thanh bang phang."""

    def __init__(self, duong_dan: str | Path, dong_tieu_de: list[int]) -> None:
        """Khoi tao nguon Excel kem vi tri cac dong tieu de.

        Tham so:
            duong_dan: duong dan toi tep Excel goc.
            dong_tieu_de: chi so dong tieu de tinh tu 0, lay tu cau_hinh.yaml.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao.
        """
        super().__init__(duong_dan)
        self._dong_tieu_de = list(dong_tieu_de)

    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep Excel voi dtype object, giu nguyen gia tri goc.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang tho chua tach tieu de.

        Ngoai le:
            LoiDuLieuError: khong doc duoc tep Excel.
        """
        raise NotImplementedError("Cai dat o Dot 2")

    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam phang tieu de, loai dong tong va chuan hoa ten tinh, gia tri so.

        Tham so:
            df: bang tho vua doc tu _doc_tho().

        Tra ve:
            Bang gom ten_tinh_nso, nam va gia tri so, moi tinh moi nam mot dong.

        Ngoai le:
            ThieuCotError: thieu cot dia phuong hoac cot nam.
        """
        raise NotImplementedError("Cai dat o Dot 2")

    def lam_phang_tieu_de(self, df: pd.DataFrame) -> pd.DataFrame:
        """Dien nhan tang tren va noi cac tang tieu de thanh ten cot phang.

        Tham so:
            df: bang tho con chua cac dong tieu de.

        Tra ve:
            Bang moi co mot tang tieu de khong dau.

        Ngoai le:
            ThieuCotError: tieu de khong du so tang khai bao trong cau hinh.
        """
        raise NotImplementedError("Cai dat o Dot 2")
