"""Cac lop co so truu tuong va he thong ngoai le dung chung cho du an."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDuLieuError(Exception):
    """Ngoai le goc cho cac loi lien quan den du lieu va cau hinh.

    Tham so:
        thong_bao: mo ta chi tiet nguyen nhan loi.
        ten_tep: duong dan hoac ten tep lien quan (neu co).
        ten_cot: ten cot du lieu lien quan (neu co).

    Tra ve:
        Khong tra ve gia tri (khoi tao doi tuong ngoai le).

    Ngoai le:
        Khong phat sinh ngoai le phu.
    """

    def __init__(
        self,
        thong_bao: str,
        ten_tep: str | Path | None = None,
        ten_cot: str | None = None,
    ) -> None:
        """Khoi tao ngoai le kem ngu canh tep va cot gay loi.

        Tham so:
            thong_bao: mo ta chi tiet nguyen nhan loi.
            ten_tep: duong dan hoac ten tep lien quan (neu co).
            ten_cot: ten cot du lieu lien quan (neu co).

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le phu.
        """
        super().__init__(thong_bao)
        self.thong_bao = thong_bao
        self.ten_tep = str(ten_tep) if ten_tep is not None else None
        self.ten_cot = ten_cot

    def __str__(self) -> str:
        """Dinh dang thong diep loi ro rang de hien thi tren CLI."""
        chi_tiet: list[str] = [self.thong_bao]
        if self.ten_tep:
            chi_tiet.append(f"tep='{self.ten_tep}'")
        if self.ten_cot:
            chi_tiet.append(f"cot='{self.ten_cot}'")
        return " | ".join(chi_tiet)


class LoiCauHinhError(LoiDuLieuError):
    """Ngoai le khi tep cau_hinh.yaml thieu, sai cu phap hoac thieu khoa.

    Tham so:
        thong_bao: mo ta chi tiet loi cau hinh.
        ten_tep: duong dan tep YAML lien quan (neu co).
        ten_cot: ten khoa hoac cot lien quan (neu co).

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat sinh ngoai le phu.
    """


class DuLieuRongError(LoiDuLieuError):
    """Ngoai le khi bang du lieu dau vao rong hoac khong con dong hop le.

    Tham so:
        thong_bao: mo ta chi tiet tinh trang du lieu rong.
        ten_tep: duong dan tep du lieu lien quan (neu co).
        ten_cot: ten cot lien quan (neu co).

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat sinh ngoai le phu.
    """


class ThieuCotError(LoiDuLieuError):
    """Ngoai le khi thieu cot bat buoc theo hop dong luoc do.

    Tham so:
        thong_bao: mo ta chi tiet cot bi thieu.
        ten_tep: duong dan tep du lieu lien quan (neu co).
        ten_cot: ten cot bat buoc bi thieu.

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat sinh ngoai le phu.
    """


class CotToanThieuError(LoiDuLieuError):
    """Ngoai le khi mot cot bat buoc chi chua toan gia tri thieu.

    Tham so:
        thong_bao: mo ta chi tiet cot toan gia tri thieu.
        ten_tep: duong dan tep du lieu lien quan (neu co).
        ten_cot: ten cot chi chua gia tri thieu.

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat sinh ngoai le phu.
    """


class LoiHopNhatKhoaError(LoiDuLieuError):
    """Ngoai le khi khoa ghep giua cac nguon bi trung lap hoac khong khop.

    Tham so:
        thong_bao: mo ta chi tiet loi khoa hop nhat.
        ten_tep: duong dan tep du lieu lien quan (neu co).
        ten_cot: ten cot khoa lien quan (neu co).

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        Khong phat sinh ngoai le phu.
    """


class NguonDuLieu(ABC):
    """Lop truu tuong goc cho moi nguon du lieu dau vao theo mau Template Method.

    Tham so:
        duong_dan: duong dan toi tep du lieu goc cua nguon.

    Tra ve:
        Khong tra ve gia tri (lop truu tuong, khong khoi tao truc tiep).

    Ngoai le:
        Khong phat sinh ngoai le o muc dinh nghia lop.
    """

    def __init__(self, duong_dan: str | Path) -> None:
        """Khoi tao nguon du lieu voi duong dan tep.

        Tham so:
            duong_dan: duong dan toi tep du lieu goc.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            Khong phat sinh ngoai le khi khoi tao.
        """
        self._duong_dan = Path(duong_dan)

    @property
    def duong_dan(self) -> Path:
        """Tra ve doi tuong Path tro toi tep du lieu cua nguon.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Doi tuong Path tro toi tep du lieu vat ly cua nguon.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._duong_dan

    def doc(self) -> pd.DataFrame:
        """Doc va chuan hoa so bo du lieu tu tep theo quy trinh thong nhat.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang DataFrame da duoc doc va chuan hoa so bo.

        Ngoai le:
            LoiDuLieuError: khi tep khong ton tai.
            DuLieuRongError: khi bang doc duoc bi rong.
        """
        if not self._duong_dan.exists():
            raise LoiDuLieuError(
                "Khong tim thay tep du lieu dau vao.",
                ten_tep=self._duong_dan,
            )
        df_tho = self._doc_tho()
        if df_tho.empty:
            raise DuLieuRongError(
                "Bang du lieu tho doc duoc dang rong.",
                ten_tep=self._duong_dan,
            )
        return self.chuan_hoa_so_bo(df_tho)

    @abstractmethod
    def _doc_tho(self) -> pd.DataFrame:
        """Doc du lieu tho tu tep vat ly theo dinh dang rieng cua tung nguon.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Bang DataFrame tho chua qua chuan hoa so bo.

        Ngoai le:
            LoiDuLieuError: khi dinh dang tep khong hop le.
        """

    @abstractmethod
    def chuan_hoa_so_bo(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa ten cot, ma hoa va kieu co ban cho bang du lieu tho.

        Tham so:
            df: bang DataFrame tho vua doc tu _doc_tho().

        Tra ve:
            Bang DataFrame da chuan hoa so bo.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc cua nguon.
        """

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien doi tuong nguon du lieu."""
        return f"{self.__class__.__name__}(duong_dan={self._duong_dan!r})"

    def __eq__(self, other: object) -> bool:
        """So sanh hai nguon du lieu dua tren lop va duong dan chuan hoa."""
        if type(self) is not type(other):
            return False
        assert isinstance(other, NguonDuLieu)
        return self._duong_dan.resolve() == other._duong_dan.resolve()


class QuyTacLamSach(ABC):
    """Lop truu tuong cho tung chien luoc lam sach du lieu trong pipeline.

    Tham so:
        Khong nhan tham so khoi tao bat buoc o lop co so.

    Tra ve:
        Khong tra ve gia tri (lop truu tuong, khong khoi tao truc tiep).

    Ngoai le:
        Khong phat sinh ngoai le o muc dinh nghia lop.
    """

    @property
    @abstractmethod
    def loai_khuyet_tat(self) -> str:
        """Ten nhom khuyet tat ma quy tac nay xu ly (khop thong_ke_lam_sach).

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Chuoi ten nhom khuyet tat de ghi nhan vao thong ke lam sach.

        Ngoai le:
            Khong phat sinh ngoai le.
        """

    @abstractmethod
    def ap_dung(self, df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
        """Ap dung quy tac lam sach len DataFrame va tra ve so luong da xu ly.

        Tham so:
            df: bang DataFrame can lam sach.

        Tra ve:
            Cap (df_sau, so_luong_xu_ly) gom DataFrame moi va so o/dong bi tac dong.

        Ngoai le:
            DuLieuRongError: khi DataFrame dau vao rong.
            ThieuCotError: khi thieu cot can thiet cho quy tac.
        """

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien doi tuong quy tac lam sach."""
        return f"{self.__class__.__name__}(loai_khuyet_tat={self.loai_khuyet_tat!r})"
