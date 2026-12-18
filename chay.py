"""Diem vao dong lenh (CLI) dieu phoi cac giai doan pipeline phan tich giao duc."""

from __future__ import annotations

import argparse
import json
import logging
import math
import platform
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

CAC_GIAI_DOAN = ("nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca")
_CAU_HOI_PHAN_TICH = (
    "Tren he quy chieu thong nhat 34 tinh/thanh truoc va sau Chuong trinh GDPT 2018 "
    "(giai doan 2023-2024 so voi 2025-2026), khoang cach diem trung binh hai mon chung "
    "bat buoc (Toan, Ngu van) va co cau chon cac nhom mon tu chon (Ngoai ngu, KHTN, "
    "KHXH, Tin hoc - Cong nghe) chenh lech bao nhieu giua nhom tinh co thu nhap cao "
    "nhat (Q4) voi thap nhat (Q1) cung nhu giua 6 vung ngheo da chieu, dong thoi muc "
    "tuong quan giua thu nhap binh quan, ty le hoc sinh/giao vien THPT voi ket qua thi "
    "thay doi ra sao?"
)
# Theo Muc 5.4 de bai: thu tu 13 khoa ngoai cung cua ket_qua/tom_tat.json.
THU_TU_KHOA_TOM_TAT = (
    "nhom",
    "thanh_vien",
    "cau_hoi",
    "nguon_du_lieu",
    "so_dong_tho",
    "so_dong_sach",
    "thong_ke_lam_sach",
    "ket_qua",
    "hinh",
    "bang",
    "seed",
    "phien_ban_python",
    "thoi_gian_chay_giay",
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


def _thiet_lap_nhat_ky(duong_dan_log: Path, ghi_moi: bool = False) -> logging.Logger:
    """Cau hinh logger ghi nhat ky vao tep ma khong day log tho ra stdout.

    ghi_moi=True (giai doan tat-ca) xoa noi dung cu de nhat_ky.log chi chua lan chay
    day du gan nhat; chay le tung giai doan thi noi tiep de giu log cac giai doan truoc.
    """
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

    bo_ghi = logging.FileHandler(
        duong_dan_log, mode="w" if ghi_moi else "a", encoding="utf-8"
    )
    bo_ghi.setLevel(logging.INFO)
    bo_ghi.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"),
    )
    logger.addHandler(bo_ghi)
    return logger


def _duyet_muc_co_sha256(
    obj: Any,
    cot_can_cho_ty_le: set[str] | None = None,
    trong_excel_nien_giam: bool = False,
) -> list[dict[str, Any]]:
    """Thu thap de quy cac muc nguon thuc su dung trong nap co duong_dan va sha256."""
    ket_qua: list[dict[str, Any]] = []
    if isinstance(obj, dict):
        if obj.get("dung_trong_nap") is False:
            return ket_qua
        if (
            trong_excel_nien_giam
            and cot_can_cho_ty_le is not None
            and "ten_cot_gia_tri" in obj
            and obj.get("ten_cot_gia_tri") not in cot_can_cho_ty_le
        ):
            return ket_qua
        duong_dan = obj.get("duong_dan")
        sha256 = obj.get("sha256")
        if (
            isinstance(duong_dan, str)
            and duong_dan.strip()
            and isinstance(sha256, str)
            and sha256.strip()
        ):
            ket_qua.append(obj)
        for khoa, gia_tri in obj.items():
            la_excel_ng = trong_excel_nien_giam or khoa in (
                "excel_nien_giam",
                "excel_nien_giam_34tinh",
            )
            ket_qua.extend(
                _duyet_muc_co_sha256(gia_tri, cot_can_cho_ty_le, la_excel_ng)
            )
    elif isinstance(obj, list):
        for phan_tu in obj:
            ket_qua.extend(
                _duyet_muc_co_sha256(phan_tu, cot_can_cho_ty_le, trong_excel_nien_giam)
            )
    return ket_qua


def _cot_can_cho_ty_le(cau_hinh: Any) -> set[str] | None:
    """Tap cot gia tri bang Excel nien giam ma BoHopNhat dung (hop_nhat.cot_ty_le).

    Tra ve None neu cau hinh khong khai bao, khi do khong loc bang nien giam nao.
    """
    hop_nhat_cfg = cau_hinh.lay("hop_nhat") or {}
    cot_ty_le = hop_nhat_cfg.get("cot_ty_le") if isinstance(hop_nhat_cfg, dict) else None
    if not isinstance(cot_ty_le, dict) or not cot_ty_le:
        return None
    return {cot for cap in cot_ty_le.values() for cot in cap}


def _kiem_tra_toan_ven_nguon(cau_hinh: Any, logger: logging.Logger) -> None:
    """Doi chieu SHA-256 va kich thuoc cac tep nguon thuc dung theo che_do_kiem_tra_sha256."""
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
    cac_muc = _duyet_muc_co_sha256(
        cau_hinh.du_lieu, cot_can_cho_ty_le=_cot_can_cho_ty_le(cau_hinh)
    )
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
    logger.info("Bat dau giai doan nap voi cau hinh: %s",
                _duong_dan_tuong_doi_goc(Path(duong_dan_cau_hinh), cau_hinh.goc_du_an))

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
        _duong_dan_tuong_doi_goc(duong_dan_ra, cau_hinh.goc_du_an),
        thoi_gian,
    )
    print("[xong] nap")
    return duong_dan_ra


def _ve_kieu_json(gia_tri: object) -> object:
    """Doi gia tri NumPy/pandas ve kieu JSON hop le (NaN va +-inf -> None)."""
    import numpy as np
    import pandas as pd

    if gia_tri is None or gia_tri is pd.NA:
        return None
    if isinstance(gia_tri, (bool, np.bool_)):
        return bool(gia_tri)
    if isinstance(gia_tri, (np.integer,)):
        return int(gia_tri)
    if isinstance(gia_tri, (float, np.floating)):
        return None if not math.isfinite(gia_tri) else float(gia_tri)
    return gia_tri


def ghi_tom_tat(
    duong_dan: Path,
    tom_tat: dict[str, object],
    thu_tu_khoa: Sequence[str] = THU_TU_KHOA_TOM_TAT,
) -> None:
    """Ghi tom_tat.json UTF-8 theo dung thu tu 13 khoa cua Muc 5.4.

    Tham so:
        duong_dan: duong dan tep JSON dau ra (thuong la ket_qua/tom_tat.json).
        tom_tat: tu dien chua du 13 khoa tom tat theo quy uoc Muc 5.4.
        thu_tu_khoa: thu tu 13 khoa bat buoc o tang ngoai cung cua tep JSON.

    Tra ve:
        Khong tra ve gia tri.

    Ngoai le:
        LoiDuLieuError: khi thieu khoa bat buoc hoac ket_qua khong phai tu dien.
    """
    from phan_tich_giao_duc.lop_co_so import LoiDuLieuError

    thieu = [khoa for khoa in thu_tu_khoa if khoa not in tom_tat]
    if thieu:
        raise LoiDuLieuError(f"tom_tat thieu khoa {thieu}", ten_tep=duong_dan)

    ket_qua_tho = tom_tat["ket_qua"]
    if not isinstance(ket_qua_tho, dict):
        raise LoiDuLieuError("Khoa 'ket_qua' trong tom_tat phai la tu dien.", ten_tep=duong_dan)

    tom_tat_chuan = dict(tom_tat)
    tom_tat_chuan["ket_qua"] = {
        str(k): _ve_kieu_json(v) for k, v in ket_qua_tho.items()
    }
    if isinstance(tom_tat_chuan.get("thong_ke_lam_sach"), dict):
        tk = tom_tat_chuan["thong_ke_lam_sach"]
        tom_tat_chuan["thong_ke_lam_sach"] = {
            str(k): _ve_kieu_json(v) for k, v in tk.items()  # type: ignore[union-attr]
        }
    for khoa_so in ("so_dong_tho", "so_dong_sach", "seed", "thoi_gian_chay_giay"):
        if khoa_so in tom_tat_chuan:
            tom_tat_chuan[khoa_so] = _ve_kieu_json(tom_tat_chuan[khoa_so])

    noi_dung = {khoa: tom_tat_chuan[khoa] for khoa in thu_tu_khoa}
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    with duong_dan.open("w", encoding="utf-8") as tep:
        json.dump(noi_dung, tep, ensure_ascii=False, indent=2, allow_nan=False)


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

    from phan_tich_giao_duc.lam_sach import CAC_KHOA_THONG_KE, BoLamSach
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

    logger.info("Bat dau giai doan lam-sach tu tep: %s",
                _duong_dan_tuong_doi_goc(duong_dan_vao, cau_hinh.goc_du_an))
    df_hien_tai = pd.read_parquet(duong_dan_vao)
    if df_hien_tai.empty:
        raise DuLieuRongError("Bang du lieu hop nhat dang rong, khong the lam sach.")
    # Chi giu so dong tho; moi quy tac tu lam tren ban sao nen khong can copy them
    # mot bang 4,4 trieu dong chi de dem.
    so_dong_tho = len(df_hien_tai)

    bo = BoLamSach.tu_cau_hinh(cau_hinh)
    tong_quy_tac = len(bo)
    so_loi: dict[str, int] = {}
    for chi_so in range(tong_quy_tac):
        quy_tac = bo[chi_so]
        so_dong_truoc = len(df_hien_tai)
        df_hien_tai, dem = quy_tac.ap_dung(df_hien_tai)
        khoa = quy_tac.loai_khuyet_tat
        so_loi[khoa] = so_loi.get(khoa, 0) + int(dem)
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

    if df_hien_tai.empty:
        raise DuLieuRongError("Bang du lieu sau lam sach dang rong.")
    thong_ke = {khoa: int(so_loi.get(khoa, 0)) for khoa in CAC_KHOA_THONG_KE}
    duong_dan_ra = cau_hinh.giai_duong_dan(
        pipeline.get("du_lieu_sach", "data/processed/du_lieu_sach.parquet"),
    )
    duong_dan_ra.parent.mkdir(parents=True, exist_ok=True)
    df_hien_tai.to_parquet(duong_dan_ra, index=False)

    thoi_gian = time.perf_counter() - thoi_diem_bat_dau
    logger.info(
        "Hoan tat giai doan lam-sach: %d -> %d dong, thong_ke=%s -> %s (%.2fs)",
        so_dong_tho,
        len(df_hien_tai),
        thong_ke,
        _duong_dan_tuong_doi_goc(duong_dan_ra, cau_hinh.goc_du_an),
        thoi_gian,
    )
    print("[xong] lam-sach")
    return {
        "duong_dan_sach": duong_dan_ra,
        "so_dong_tho": int(so_dong_tho),
        "so_dong_sach": int(len(df_hien_tai)),
        "thong_ke_lam_sach": thong_ke,
    }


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

    logger.info("Bat dau giai doan phan-tich tu tep: %s",
                _duong_dan_tuong_doi_goc(duong_dan_vao, cau_hinh.goc_du_an))
    df_sach = pd.read_parquet(duong_dan_vao)
    if df_sach.empty:
        raise DuLieuRongError("Bang du lieu sach dang rong, khong the phan tich.")

    bo_phan_tich = BoPhanTich(cau_hinh)
    ket_qua = bo_phan_tich.tra_loi_cau_hoi(df_sach)
    cac_bang = bo_phan_tich.tao_bang_ket_qua(df_sach)

    dau_ra = cau_hinh.lay("dau_ra") or {}
    bang_cau_hinh = dau_ra.get("bang_csv") or _MAC_DINH_BANG_CSV
    ds_bang: list[str] = []
    for ten_khoa, duong_dan_tuong_doi in bang_cau_hinh.items():
        # Khoa YAML dang "b1_mo_ta": khop dung ten bang hoac ten bang + "_" o dau khoa.
        khop = [
            ten for ten in cac_bang
            if str(ten_khoa) == ten or str(ten_khoa).startswith(f"{ten}_")
        ]
        bang_df = cac_bang[khop[0]] if len(khop) == 1 else None
        if bang_df is None:
            raise LoiDuLieuError(
                f"Thieu bang '{ten_khoa}' trong ket qua 4 bang cua BoPhanTich.",
            )
        if "sbd" in bang_df.columns:
            bang_df = bang_df.drop(columns=["sbd"])
        duong_dan_csv = cau_hinh.giai_duong_dan(str(duong_dan_tuong_doi))
        duong_dan_csv.parent.mkdir(parents=True, exist_ok=True)
        bang_df.to_csv(duong_dan_csv, index=False, encoding="utf-8")
        ds_bang.append(Path(str(duong_dan_tuong_doi)).as_posix())
        logger.info("Da ghi bang %s (%d dong) -> %s", ten_khoa, len(bang_df),
                    _duong_dan_tuong_doi_goc(duong_dan_csv, cau_hinh.goc_du_an))

    thoi_gian = time.perf_counter() - thoi_diem_bat_dau
    logger.info(
        "Hoan tat giai doan phan-tich: %d chi so, %d tep CSV (%.2fs)",
        len(ket_qua),
        len(ds_bang),
        thoi_gian,
    )
    print("[xong] phan-tich")
    return {"ket_qua": ket_qua, "bang": ds_bang}


def _thu_thap_nguon_du_lieu(
    du_lieu: dict[str, Any], cot_can_cho_ty_le: set[str] | None = None
) -> list[dict[str, str]]:
    """Trich danh sach tep nguon S1-S4 va EXT thuc su nap tu cau hinh de ghi tom_tat.json.

    Bo khoi dung_trong_nap: false va bang Excel nien giam co ten_cot_gia_tri ngoai
    cot_can_cho_ty_le (Truong, Lop chi de doi chieu), cung quy tac voi BoHopNhat.
    """
    ket_qua: list[dict[str, str]] = []

    def _duyet(nut: object, tien_to: str) -> None:
        if isinstance(nut, dict):
            duong_dan = nut.get("duong_dan")
            if isinstance(duong_dan, str) and duong_dan.strip():
                if nut.get("dung_trong_nap") is False:
                    return
                if (
                    cot_can_cho_ty_le is not None
                    and ".excel_nien_giam" in tien_to
                    and nut.get("ten_cot_gia_tri") not in cot_can_cho_ty_le
                ):
                    return
                duoi = Path(duong_dan).suffix.lstrip(".").lower() or "khac"
                ket_qua.append(
                    {"ten": tien_to, "loai": duoi, "duong_dan": duong_dan}
                )
                return
            for khoa, gia_tri in nut.items():
                ten_con = f"{tien_to}.{khoa}" if tien_to else str(khoa)
                _duyet(gia_tri, ten_con)
        elif isinstance(nut, list):
            for chi_so, gia_tri in enumerate(nut):
                _duyet(gia_tri, f"{tien_to}[{chi_so}]")

    for khoi in (
        "du_lieu_diem_thi",
        "lich_ky_thi",
        "nguon_nso",
        "nguon_world_bank",
        "nguon_van_ban",
    ):
        if khoi in du_lieu:
            _duyet(du_lieu[khoi], khoi)
    return ket_qua


def _duong_dan_tuong_doi_goc(duong_dan: Path, goc_du_an: Path) -> str:
    """Chuyen Path thanh chuoi POSIX tuong doi theo goc_du_an neu nam ben trong."""
    try:
        return duong_dan.resolve().relative_to(goc_du_an.resolve()).as_posix()
    except ValueError:
        return duong_dan.as_posix()


def chay_giai_doan_bieu_do(
    cau_hinh: Any,
    logger: logging.Logger,
) -> dict[str, Any]:
    """Thuc thi giai doan bieu-do: doc parquet sach va ve 4 hinh PNG h1..h4.

    Tham so:
        cau_hinh: doi tuong CauHinh da kiem tra hop le.
        logger: doi tuong Logger ghi chi tiet vao ket_qua/nhat_ky.log.

    Tra ve:
        Tu dien gom khoa hinh chua danh sach 4 duong dan PNG da ghi.

    Ngoai le:
        LoiDuLieuError: khi thieu tep dau vao hoac cau hinh dau_ra sai.
        DuLieuRongError: khi bang du lieu sach rong.
    """
    import pandas as pd

    from phan_tich_giao_duc.bieu_do import BoVeBieuDo
    from phan_tich_giao_duc.lop_co_so import DuLieuRongError, LoiDuLieuError

    thoi_diem_bat_dau = time.perf_counter()
    pipeline = cau_hinh.lay("duong_dan_pipeline") or {}
    duong_dan_vao = cau_hinh.giai_duong_dan(
        pipeline.get("du_lieu_sach", "data/processed/du_lieu_sach.parquet"),
    )
    if not duong_dan_vao.is_file():
        raise LoiDuLieuError(
            f"Chua co tep dau vao giai doan bieu-do: {duong_dan_vao}",
            ten_tep=duong_dan_vao,
        )

    logger.info("Bat dau giai doan bieu-do tu tep: %s",
                _duong_dan_tuong_doi_goc(duong_dan_vao, cau_hinh.goc_du_an))
    df_sach = pd.read_parquet(duong_dan_vao)
    if df_sach.empty:
        raise DuLieuRongError("Bang du lieu sach dang rong, khong the ve bieu do.")

    dau_ra = cau_hinh.lay("dau_ra") or {}
    bieu_do_cfg = dau_ra.get("bieu_do_png") or {}
    thu_muc_mac_dinh = "ket_qua/hinh"
    if isinstance(bieu_do_cfg, dict) and bieu_do_cfg:
        duong_dan_dau = Path(str(next(iter(bieu_do_cfg.values()))))
        if str(duong_dan_dau.parent) not in ("", "."):
            thu_muc_mac_dinh = duong_dan_dau.parent.as_posix()
    thu_muc_ra = cau_hinh.giai_duong_dan(thu_muc_mac_dinh)

    bo_ve = BoVeBieuDo(cau_hinh=cau_hinh)
    cac_hinh = bo_ve.ve_tat_ca(df_sach, thu_muc_ra)
    ds_hinh = [_duong_dan_tuong_doi_goc(p, cau_hinh.goc_du_an) for p in cac_hinh]

    thoi_gian = time.perf_counter() - thoi_diem_bat_dau
    logger.info(
        "Hoan tat giai doan bieu-do: %d tep PNG -> %s (%.2fs)",
        len(ds_hinh),
        _duong_dan_tuong_doi_goc(thu_muc_ra, cau_hinh.goc_du_an),
        thoi_gian,
    )
    print("[xong] bieu-do")
    return {"hinh": ds_hinh}


def chay_giai_doan_tat_ca(
    cau_hinh: Any,
    duong_dan_cau_hinh: Path,
    logger: logging.Logger,
) -> dict[str, object]:
    """Chay noi tiep 4 giai doan nap -> lam-sach -> phan-tich -> bieu-do va ghi tom_tat.json.

    Tham so:
        cau_hinh: doi tuong CauHinh da kiem tra hop le.
        duong_dan_cau_hinh: duong dan toi tep cau hinh YAML truyen cho nap_du_lieu.
        logger: doi tuong Logger ghi chi tiet vao ket_qua/nhat_ky.log.

    Tra ve:
        Tu dien tom_tat gom dung 13 khoa ngoai cung theo Muc 5.4.

    Ngoai le:
        LoiDuLieuError: khi bat ky giai doan nao hoac viec ghi tom_tat.json that bai.
    """
    thoi_diem_bat_dau = time.perf_counter()
    logger.info("Bat dau toan trinh tat-ca voi cau hinh: %s",
                _duong_dan_tuong_doi_goc(Path(duong_dan_cau_hinh), cau_hinh.goc_du_an))

    chay_giai_doan_nap(cau_hinh, duong_dan_cau_hinh, logger)
    kq_lam_sach = chay_giai_doan_lam_sach(cau_hinh, logger)
    kq_phan_tich = chay_giai_doan_phan_tich(cau_hinh, logger)
    kq_bieu_do = chay_giai_doan_bieu_do(cau_hinh, logger)

    thong_tin = cau_hinh.thong_tin_nhom
    thanh_vien = [
        str(tv["mssv"]) if isinstance(tv, dict) else str(tv)
        for tv in thong_tin["thanh_vien_mssv"]
    ]
    thoi_gian_tong = round(time.perf_counter() - thoi_diem_bat_dau, 3)

    tom_tat: dict[str, object] = {
        "nhom": str(thong_tin["so_nhom"]),
        "thanh_vien": thanh_vien,
        "cau_hoi": _CAU_HOI_PHAN_TICH,
        "nguon_du_lieu": _thu_thap_nguon_du_lieu(
            cau_hinh.du_lieu, _cot_can_cho_ty_le(cau_hinh)
        ),
        "so_dong_tho": kq_lam_sach["so_dong_tho"],
        "so_dong_sach": kq_lam_sach["so_dong_sach"],
        "thong_ke_lam_sach": kq_lam_sach["thong_ke_lam_sach"],
        "ket_qua": kq_phan_tich["ket_qua"],
        "hinh": kq_bieu_do["hinh"],
        "bang": kq_phan_tich["bang"],
        "seed": int(cau_hinh.seed),
        "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": thoi_gian_tong,
    }

    pipeline = cau_hinh.lay("duong_dan_pipeline") or {}
    duong_dan_tom_tat = cau_hinh.giai_duong_dan(
        pipeline.get("tom_tat_json", "ket_qua/tom_tat.json"),
    )
    ghi_tom_tat(duong_dan_tom_tat, tom_tat, THU_TU_KHOA_TOM_TAT)
    logger.info(
        "Hoan tat toan trinh tat-ca trong %.3fs -> %s",
        thoi_gian_tong,
        _duong_dan_tuong_doi_goc(duong_dan_tom_tat, cau_hinh.goc_du_an),
    )
    return tom_tat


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
    from phan_tich_giao_duc.lop_co_so import LoiCauHinhError, LoiDuLieuError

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
        logger = _thiet_lap_nhat_ky(duong_dan_log, ghi_moi=tham_so.giai_doan == "tat-ca")

        if tham_so.giai_doan == "nap":
            chay_giai_doan_nap(cau_hinh, duong_dan_ch, logger)
            return 0
        if tham_so.giai_doan == "lam-sach":
            chay_giai_doan_lam_sach(cau_hinh, logger)
            return 0
        if tham_so.giai_doan == "phan-tich":
            chay_giai_doan_phan_tich(cau_hinh, logger)
            return 0
        if tham_so.giai_doan == "bieu-do":
            chay_giai_doan_bieu_do(cau_hinh, logger)
            return 0
        if tham_so.giai_doan == "tat-ca":
            chay_giai_doan_tat_ca(cau_hinh, duong_dan_ch, logger)
            return 0

        raise LoiCauHinhError(f"Giai doan khong hop le: '{tham_so.giai_doan}'.")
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
