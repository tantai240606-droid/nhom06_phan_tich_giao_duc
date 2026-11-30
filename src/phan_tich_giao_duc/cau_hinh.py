"""Mo-dun doc va quan ly cau hinh du an tu tep cau_hinh.yaml."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .lop_co_so import LoiCauHinhError

GOC_DU_AN = Path(__file__).resolve().parents[2]


class CauHinh:
    """Quan ly tham so cau hinh, thong tin nhom va giai duong dan tuong doi."""

    def __init__(
        self,
        duong_dan: str | Path | None = None,
        *,
        _du_lieu: dict[str, Any] | None = None,
        _goc_du_an: Path | None = None,
    ) -> None:
        """Khoi tao doi tuong CauHinh tu tep YAML hoac tu dien da nap san.

        Tham so:
            duong_dan: duong dan toi tep YAML (mac dinh doc cau_hinh.yaml tai goc du an).
            _du_lieu: tu dien cau hinh noi bo dung boi phuong thuc tu_yaml().
            _goc_du_an: thu muc goc du an dung de giai duong dan tuong doi.

        Tra ve:
            Khong tra ve gia tri.

        Ngoai le:
            LoiCauHinhError: khi tep cau hinh khong ton tai hoac sai dinh dang.
        """
        self._goc_du_an = _goc_du_an or GOC_DU_AN
        self._duong_dan_tep = (
            Path(duong_dan) if duong_dan is not None else self._goc_du_an / "cau_hinh.yaml"
        )
        if _du_lieu is not None:
            self._du_lieu = _du_lieu
        else:
            self._du_lieu = self._doc_yaml(self._duong_dan_tep)

    @staticmethod
    def _doc_yaml(duong_dan_tep: Path) -> dict[str, Any]:
        """Doc va kiem tra cu phap co ban cua tep YAML.

        Tham so:
            duong_dan_tep: duong dan vat ly toi tep cau_hinh.yaml.

        Tra ve:
            Tu dien noi dung cau hinh da phan tich.

        Ngoai le:
            LoiCauHinhError: khi tep khong ton tai, loi cu phap YAML hoac khong phai mapping.
        """
        if not duong_dan_tep.exists():
            raise LoiCauHinhError(
                "Khong tim thay tep cau hinh YAML.",
                ten_tep=duong_dan_tep,
            )
        try:
            noi_dung = yaml.safe_load(duong_dan_tep.read_text(encoding="utf-8"))
        except yaml.YAMLError as loi:
            raise LoiCauHinhError(
                f"Loi cu phap YAML: {loi}",
                ten_tep=duong_dan_tep,
            ) from loi

        if not isinstance(noi_dung, dict):
            raise LoiCauHinhError(
                "Noi dung cau_hinh.yaml phai la mot tu dien (mapping).",
                ten_tep=duong_dan_tep,
            )
        return noi_dung

    @classmethod
    def tu_yaml(cls, duong_dan: str | Path | None = None) -> CauHinh:
        """Tao doi tuong CauHinh tu duong dan tep YAML chi dinh.

        Tham so:
            duong_dan: duong dan toi tep YAML; neu None se dung cau_hinh.yaml mac dinh.

        Tra ve:
            Doi tuong CauHinh da nap du lieu.

        Ngoai le:
            LoiCauHinhError: khi doc hoac kiem tra YAML that bai.
        """
        tep = Path(duong_dan) if duong_dan is not None else GOC_DU_AN / "cau_hinh.yaml"
        goc = tep.resolve().parent if duong_dan is not None else GOC_DU_AN
        du_lieu = cls._doc_yaml(tep)
        return cls(duong_dan=tep, _du_lieu=du_lieu, _goc_du_an=goc)

    @property
    def goc_du_an(self) -> Path:
        """Tra ve thu muc goc cua du an."""
        return self._goc_du_an

    @property
    def du_lieu(self) -> dict[str, Any]:
        """Tra ve ban sao tu dien cau hinh goc."""
        return dict(self._du_lieu)

    @property
    def seed(self) -> int:
        """Tra ve gia tri seed tai lap duoc khai bao trong cau_hinh.yaml."""
        gia_tri = self._du_lieu.get("seed")
        if not isinstance(gia_tri, int) or isinstance(gia_tri, bool):
            raise LoiCauHinhError(
                "Thieu hoac sai kieu tham so 'seed' (yeu cau so nguyen).",
                ten_tep=self._duong_dan_tep,
            )
        return gia_tri

    @property
    def thong_tin_nhom(self) -> dict[str, Any]:
        """Tra ve thong tin lop, so nhom va danh sach MSSV thanh vien."""
        nhom = self._du_lieu.get("thong_tin_nhom")
        if not isinstance(nhom, dict):
            raise LoiCauHinhError(
                "Thieu khoi 'thong_tin_nhom' trong cau_hinh.yaml.",
                ten_tep=self._duong_dan_tep,
            )
        for khoa in ("ma_lop", "so_nhom", "thanh_vien_mssv"):
            if khoa not in nhom:
                raise LoiCauHinhError(
                    f"Thieu khoa '{khoa}' trong thong_tin_nhom.",
                    ten_tep=self._duong_dan_tep,
                )
        return dict(nhom)

    def giai_duong_dan(self, duong_dan_tuong_doi: str | Path) -> Path:
        """Chuyen duong dan tuong doi trong cau hinh thanh duong dan tuyet doi theo goc du an.

        Tham so:
            duong_dan_tuong_doi: duong dan tuong doi khai bao trong cau_hinh.yaml.

        Tra ve:
            Doi tuong Path da gan vao thu muc goc du an.

        Ngoai le:
            LoiCauHinhError: khi duong dan truyen vao la duong dan tuyet doi.
        """
        duong_dan = Path(duong_dan_tuong_doi)
        if duong_dan.is_absolute():
            raise LoiCauHinhError(
                f"Duong dan trong cau hinh phai la tuong doi: {duong_dan}",
                ten_tep=self._duong_dan_tep,
            )
        return self._goc_du_an / duong_dan

    def lay(self, khoa: str, mac_dinh: Any = None) -> Any:
        """Lay gia tri theo khoa cap mot trong cau hinh.

        Tham so:
            khoa: ten khoa can truy xuat.
            mac_dinh: gia tri tra ve neu khoa khong ton tai.

        Tra ve:
            Gia tri tuong ung voi khoa hoac gia tri mac dinh.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._du_lieu.get(khoa, mac_dinh)

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien doi tuong CauHinh."""
        return f"CauHinh(duong_dan={self._duong_dan_tep!r})"
