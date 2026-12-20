"""Mo-dun doc va quan ly cau hinh du an tu tep cau_hinh.yaml."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .lop_co_so import LoiCauHinhError

GOC_DU_AN = Path(__file__).resolve().parents[2]


class CauHinh:
    """Quan ly tham so cau hinh, thong tin nhom va giai duong dan tuong doi.

    Tham so:
        duong_dan: duong dan toi tep YAML (mac dinh doc cau_hinh.yaml tai goc du an).
        _du_lieu: tu dien cau hinh noi bo dung boi phuong thuc tu_yaml().
        _goc_du_an: thu muc goc du an dung de giai duong dan tuong doi.

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        LoiCauHinhError: khi tep cau hinh khong ton tai hoac sai dinh dang.
    """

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
            LoiCauHinhError: khi tep cau hinh khong ton tai, sai dinh dang hoac khong
                qua kiem_tra_hop_le (khi doc tu tep).
        """
        # Goc giai duong dan giong tu_yaml: thu muc chua tep YAML neu chi dinh tep.
        if _goc_du_an is not None:
            self._goc_du_an = _goc_du_an
        elif duong_dan is not None:
            self._goc_du_an = Path(duong_dan).resolve().parent
        else:
            self._goc_du_an = GOC_DU_AN
        self._duong_dan_tep = (
            Path(duong_dan) if duong_dan is not None else self._goc_du_an / "cau_hinh.yaml"
        )
        if _du_lieu is not None:
            self._du_lieu = _du_lieu   # tu_yaml tu goi kiem_tra_hop_le sau khi tao
        else:
            self._du_lieu = self._doc_yaml(self._duong_dan_tep)
            self.kiem_tra_hop_le()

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
        cau_hinh = cls(duong_dan=tep, _du_lieu=du_lieu, _goc_du_an=goc)
        cau_hinh.kiem_tra_hop_le()
        return cau_hinh

    def kiem_tra_hop_le(self) -> None:
        """Kiem tra mien gia tri, khoa bat buoc va tinh tuong doi cua duong dan.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Khong tra ve gia tri neu cau hinh hop le.

        Ngoai le:
            LoiCauHinhError: khi seed am, thieu nhom khoa bat buoc hoac duong dan
                khai bao la tuyet doi (ca nguon_nso, nguon_world_bank, nguon_van_ban, dau_ra).
        """
        if self.seed < 0:
            raise LoiCauHinhError(
                "Tham so 'seed' khong duoc am.",
                ten_tep=self._duong_dan_tep,
            )
        _ = self.thong_tin_nhom

        diem_thi = self._du_lieu.get("du_lieu_diem_thi")
        if not isinstance(diem_thi, dict) or not diem_thi:
            raise LoiCauHinhError(
                "Thieu hoac rong khoi 'du_lieu_diem_thi' trong cau_hinh.yaml.",
                ten_tep=self._duong_dan_tep,
            )
        for ma_ky, muc in diem_thi.items():
            if not isinstance(muc, dict):
                raise LoiCauHinhError(
                    f"Muc diem thi '{ma_ky}' phai la mot tu dien.",
                    ten_tep=self._duong_dan_tep,
                )
            duong_dan = muc.get("duong_dan")
            if not isinstance(duong_dan, str) or not duong_dan.strip():
                raise LoiCauHinhError(
                    f"Thieu 'duong_dan' hop le cho ky thi '{ma_ky}'.",
                    ten_tep=self._duong_dan_tep,
                )
            self.giai_duong_dan(duong_dan)

        lich_thi = self._du_lieu.get("lich_ky_thi")
        if not isinstance(lich_thi, dict):
            raise LoiCauHinhError(
                "Thieu khoi 'lich_ky_thi' trong cau_hinh.yaml.",
                ten_tep=self._duong_dan_tep,
            )
        duong_dan_lich = lich_thi.get("duong_dan")
        if not isinstance(duong_dan_lich, str) or not duong_dan_lich.strip():
            raise LoiCauHinhError(
                "Thieu 'duong_dan' hop le trong 'lich_ky_thi'.",
                ten_tep=self._duong_dan_tep,
            )
        self.giai_duong_dan(duong_dan_lich)

        pipeline = self._du_lieu.get("duong_dan_pipeline")
        if pipeline is not None:
            if not isinstance(pipeline, dict):
                raise LoiCauHinhError(
                    "Khoi 'duong_dan_pipeline' phai la mot tu dien.",
                    ten_tep=self._duong_dan_tep,
                )
            for ten_khoa, gia_tri in pipeline.items():
                if not isinstance(gia_tri, str) or not gia_tri.strip():
                    raise LoiCauHinhError(
                        f"Duong dan '{ten_khoa}' trong duong_dan_pipeline khong hop le.",
                        ten_tep=self._duong_dan_tep,
                    )
                self.giai_duong_dan(gia_tri)

        # Cac khoi nguon phu va dau ra: moi khoa duong_dan; dau_ra: moi tep bang/hinh.
        for ten_khoi in ("nguon_nso", "nguon_world_bank", "nguon_van_ban"):
            for duong_dan in self._tim_duong_dan(self._du_lieu.get(ten_khoi)):
                if not isinstance(duong_dan, str) or not duong_dan.strip():
                    raise LoiCauHinhError(
                        f"Duong dan trong '{ten_khoi}' khong hop le.",
                        ten_tep=self._duong_dan_tep,
                    )
                self.giai_duong_dan(duong_dan)
        dau_ra = self._du_lieu.get("dau_ra")
        if isinstance(dau_ra, dict):
            for ten_nhom in ("bang_csv", "bieu_do_png"):
                nhom = dau_ra.get(ten_nhom)
                if isinstance(nhom, dict):
                    for ten_khoa, duong_dan in nhom.items():
                        if not isinstance(duong_dan, str) or not duong_dan.strip():
                            raise LoiCauHinhError(
                                f"Duong dan '{ten_khoa}' trong dau_ra.{ten_nhom} khong hop le.",
                                ten_tep=self._duong_dan_tep,
                            )
                        self.giai_duong_dan(duong_dan)

    @staticmethod
    def _tim_duong_dan(khoi: Any) -> list[Any]:
        """Thu thap de quy moi gia tri cua khoa duong_dan trong mot khoi cau hinh."""
        ket_qua: list[Any] = []
        if isinstance(khoi, dict):
            for khoa, gia_tri in khoi.items():
                if khoa == "duong_dan":
                    ket_qua.append(gia_tri)
                else:
                    ket_qua.extend(CauHinh._tim_duong_dan(gia_tri))
        elif isinstance(khoi, list):
            for phan_tu in khoi:
                ket_qua.extend(CauHinh._tim_duong_dan(phan_tu))
        return ket_qua

    @property
    def goc_du_an(self) -> Path:
        """Tra ve thu muc goc cua du an.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Doi tuong Path tro toi thu muc goc du an.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return self._goc_du_an

    @property
    def du_lieu(self) -> dict[str, Any]:
        """Tra ve ban sao tu dien cau hinh goc.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Ban sao tu dien cau hinh YAML da doc.

        Ngoai le:
            Khong phat sinh ngoai le.
        """
        return dict(self._du_lieu)

    @property
    def seed(self) -> int:
        """Tra ve gia tri seed tai lap duoc khai bao trong cau_hinh.yaml.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            So nguyen seed tai lap duoc cau hinh.

        Ngoai le:
            LoiCauHinhError: khi thieu hoac sai kieu tham so 'seed'.
        """
        gia_tri = self._du_lieu.get("seed")
        if not isinstance(gia_tri, int) or isinstance(gia_tri, bool):
            raise LoiCauHinhError(
                "Thieu hoac sai kieu tham so 'seed' (yeu cau so nguyen).",
                ten_tep=self._duong_dan_tep,
            )
        return gia_tri

    @property
    def thong_tin_nhom(self) -> dict[str, Any]:
        """Tra ve thong tin lop, so nhom va danh sach MSSV thanh vien.

        Tham so:
            Khong nhan tham so ngoai self.

        Tra ve:
            Ban sao tu dien thong tin nhom thuc hien do an.

        Ngoai le:
            LoiCauHinhError: khi thieu khoi 'thong_tin_nhom' hoac thieu khoa bat buoc.
        """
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
