# Tu dien du lieu: bang `df` sau `lam_sach` (29 cot)

Bang `df` la dau ra cua `lam_sach(df)` va la dau vao cua `tong_hop`, `tra_loi_cau_hoi`,
`ve_bieu_do`. Thu tu va ten cot theo khoi `luoc_do_df` trong `cau_hinh.yaml`: 11 cot dinh danh,
13 cot diem, 5 cot chi tieu tinh/vung. Moi dong la mot thi sinh cua mot ky thi; khoa duy nhat
la `(nam_thi, sbd)`.

> **Kieu du lieu** do truc tiep tren `data/processed/du_lieu_sach.parquet` sinh tu
> `python chay.py --giai-doan tat-ca` (4.440.663 dong x 29 cot, pandas 3.1.1).
> Khi doc tep CSV mau `tests/du_lieu_mau/df_hop_nhat_mau.csv`, pandas tu doan kieu nen
> `nam_thi`, `so_ngay_tu_ky_goc` va `dan_so_nghin_nguoi` ra `int64`. Khac biet nay khong
> lam doi ket qua: `phan_tich`/`bieu_do` ep `nam_thi` ve so nguyen truoc khi dung,
> chi chep nguyen `dan_so_nghin_nguoi` sang bang `b4`, va khong dung `so_ngay_tu_ky_goc`.

**Ma nguon:** S1 diem thi (GitHub, MIT); S2 NSO thu nhap, dan so (JSON-stat); S3 NSO nien giam
giao duc THPT (Excel); S4 World Bank MPM (CC BY 4.0); EXT `data/external/` gom
`lich_ky_thi.csv` va `nghi_quyet_sap_nhap_tinh.txt`. Chi tiet tep, byte, SHA-256 o muc
`Nguon du lieu` cua `README.md`.

**Quy mo sau lam sach:** 2023: 1.017.445 dong (CT2006); 2024: 1.061.514 (CT2006);
2025: 1.152.913 (21.940 CT2006 thi sinh tu do + 1.130.973 CT2018); 2026: 1.208.791 (CT2018).

## 1. Cot dinh danh (11 cot)

| Cot | Kieu sau `lam_sach` | Don vi | Nguon | Y nghia | NaN hop le |
| --- | --- | --- | --- | --- | --- |
| `sbd` | `string` | - | S1 | So bao danh 8 ky tu, giu so 0 dau. Chi dung khu trung noi bo, khong xuat ra `ket_qua/` | Khong. O trong hoac chi co khoang trang tinh `kieu_sai` (du lieu that: 0) |
| `nam_thi` | `int16` | nam | S1 (cot `Nam` 2 so doi thanh 4 so) | Nam thi, 2023..2026 | Khong |
| `ngay_thi` | `datetime64[ns]` | ngay | EXT `lich_ky_thi.csv` | Ngay thi chinh thuc dau tien cua ky: 2023-06-28, 2024-06-27, 2025-06-26, 2026-06-11. Dung tinh `toc_do_thay_doi_gap_diem_moi_nam` | Khong |
| `so_ngay_tu_ky_goc` | `int32` | ngay | EXT (tinh tu `ngay_thi`) | So ngay tinh tu ky thi som nhat trong `df` (0..1079) | Khong |
| `he_chuong_trinh` | `category` `[CT2006, CT2018]` | - | S1 (theo tep nguon) | Chuong trinh GDPT cua thi sinh. Nam 2025 co ca thi sinh tu do thi theo CT2006 | Khong |
| `he_ma_tinh` | `category` `[34_tinh, 63_tinh]` | - | S1 | He ma cua cot `ma_tinh`: `63_tinh` cho 2023-2025, `34_tinh` cho 2026 | Khong |
| `ma_tinh` | `string` | - | S1 (cot `Tinh`, `zfill(2)`) | Ma so/cum thi goc 2 ky tu, giu nguyen de truy vet. Mien gia tri: he `63_tinh` (2023-2025) gom 63 ma `01`..`64` tru `20`; he `34_tinh` (2026) gom 34 ma trung voi tap ma cua `ma_tinh_34` | Khong |
| `ma_tinh_34` | `string` | - | EXT nghi quyet sap nhap | Ma tinh moi (he 34 tinh), quy chieu cho ca 4 nam. Mien gia tri: dung 34 ma 2 ky tu `01, 04, 08, 11, 12, 14, 15, 19, 20, 22, 24, 25, 31, 33, 37, 38, 40, 42, 44, 46, 48, 51, 52, 56, 66, 68, 75, 79, 80, 82, 86, 91, 92, 96` | Ma tinh goc khong tim thay trong bang quy chieu thi de NaN kem `logger.warning` (du lieu that: 0) |
| `ten_tinh_34` | `string` | - | EXT nghi quyet sap nhap | Ten tinh moi, UTF-8 co dau | Nhu `ma_tinh_34` (du lieu that: 0) |
| `ma_vung_6` | `category` `[DBSH, TDMNPB, BTB_DHMT, TAY_NGUYEN, DNB, DBSCL]` | - | EXT (gan theo trung tam hanh chinh tinh moi) | Vung kinh te - xa hoi theo cach chia cua World Bank, thu tu Bac -> Nam | Nhu `ma_tinh_34` (du lieu that: 0) |
| `ma_mon_ngoai_ngu` | `category` `[N1..N7]` | - | S1 | Ma mon Ngoai ngu: N1 Anh, N2 Nga, N3 Phap, N4 Trung, N5 Duc, N6 Nhat, N7 Han | Thi sinh khong du thi Ngoai ngu: 2023 136.556; 2024 148.865; 2025 789.981 (68,5%); 2026 864.607 (71,5%). Tu 2025 Ngoai ngu la mon tu chon |

## 2. Cot diem (13 cot)

Ca 13 cot cung kieu `float32`, don vi diem tren doan [0, 10], nguon S1. `lam_sach` ep tu chuoi
sang so; o rong hoac chi co khoang trang la NaN hop le (khong tinh khuyet tat). NaN nghia la thi
sinh khong du thi mon do, hoac mon khong thuoc chuong trinh cua thi sinh.

| Cot | Y nghia | Chuong trinh | NaN hop le |
| --- | --- | --- | --- |
| `diem_toan` | Toan (mon chung bat buoc) | CT2006, CT2018 | Thieu Toan nhung con Ngu van. Dong thieu ca hai mon da bi bo o `QuyTacGiaTriThieu` |
| `diem_ngu_van` | Ngu van (mon chung bat buoc) | CT2006, CT2018 | Thieu Ngu van nhung con Toan |
| `diem_vat_ly` | Vat ly | CT2006 (bai KHTN), CT2018 (tu chon) | Khong chon mon |
| `diem_hoa_hoc` | Hoa hoc | CT2006 (bai KHTN), CT2018 (tu chon) | Khong chon mon |
| `diem_sinh_hoc` | Sinh hoc | CT2006 (bai KHTN), CT2018 (tu chon) | Khong chon mon |
| `diem_lich_su` | Lich su | CT2006 (bai KHXH), CT2018 (tu chon) | Khong chon mon |
| `diem_dia_ly` | Dia ly | CT2006 (bai KHXH), CT2018 (tu chon) | Khong chon mon |
| `diem_gdcd` | Giao duc cong dan | Chi CT2006 | Toan bo thi sinh CT2018 |
| `diem_gdkt_pl` | Giao duc kinh te va phap luat | Chi CT2018 | Toan bo thi sinh CT2006 |
| `diem_ngoai_ngu` | Ngoai ngu (ma mon o `ma_mon_ngoai_ngu`) | CT2006 (bat buoc), CT2018 (tu chon) | Khong du thi Ngoai ngu; trung khop voi NaN cua `ma_mon_ngoai_ngu` |
| `diem_tin_hoc` | Tin hoc | Chi CT2018 | Toan bo thi sinh CT2006 |
| `diem_cong_nghe_cong_nghiep` | Cong nghe dinh huong cong nghiep | Chi CT2018 | Toan bo thi sinh CT2006 |
| `diem_cong_nghe_nong_nghiep` | Cong nghe dinh huong nong nghiep | Chi CT2018 | Toan bo thi sinh CT2006 |

So o NaN cua tung cot diem theo nam (du lieu that sau `lam_sach`):

| Cot | 2023 | 2024 | 2025 | 2026 |
| --- | ---: | ---: | ---: | ---: |
| `diem_toan` | 14.072 | 15.901 | 15.496 | 16.354 |
| `diem_ngu_van` | 9.206 | 11.413 | 8.815 | 11.564 |
| `diem_vat_ly` | 690.264 | 715.907 | 801.201 | 822.876 |
| `diem_hoa_hoc` | 689.339 | 715.005 | 908.647 | 958.000 |
| `diem_sinh_hoc` | 692.839 | 719.142 | 1.081.305 | 1.139.870 |
| `diem_lich_su` | 334.041 | 355.342 | 657.850 | 643.750 |
| `diem_dia_ly` | 335.345 | 356.875 | 663.435 | 764.916 |
| `diem_gdcd` | 452.018 | 477.934 | 1.148.909 | 1.208.791 |
| `diem_gdkt_pl` | 1.017.445 | 1.061.514 | 906.512 | 926.277 |
| `diem_ngoai_ngu` | 136.556 | 148.865 | 789.981 | 864.607 |
| `diem_tin_hoc` | 1.017.445 | 1.061.514 | 1.145.311 | 1.190.532 |
| `diem_cong_nghe_cong_nghiep` | 1.017.445 | 1.061.514 | 1.150.623 | 1.201.582 |
| `diem_cong_nghe_nong_nghiep` | 1.017.445 | 1.061.514 | 1.130.865 | 1.177.712 |

## 3. Cot chi tieu tinh/vung (5 cot)

Cac cot nay ghep vao tung thi sinh theo `(ma_tinh_34, nam_thi)` (S2, S3) hoac `ma_vung_6` (S4),
nen moi thi sinh cung tinh, cung nam co cung gia tri.

| Cot | Kieu sau `lam_sach` | Don vi | Nguon | Y nghia | NaN hop le |
| --- | --- | --- | --- | --- | --- |
| `thu_nhap_bq_thang` | `float64` | nghin dong/nguoi/thang | S2 NSO V14.28, nguon thu "Tong so" | Thu nhap binh quan dau nguoi mot thang, gia hien hanh. Tinh moi = trung binh co trong so dan so cua cac tinh cu. Ky 2026 dung so lieu 2025. Khoang that: 2.182..8.374 | Mot tinh cu trong nhom gop thieu so lieu thi tinh moi la NaN kem `logger.warning` (du lieu that: 0) |
| `dan_so_nghin_nguoi` | `float64` | nghin nguoi | S2 NSO V02.03-07 | Dan so trung binh cua tinh moi, cong don cac tinh cu; la trong so khi gop thu nhap (`hop_nhat.trong_so`). Khoang that: 489,3..13.803,8 | Nhu `thu_nhap_bq_thang` (du lieu that: 0) |
| `ty_le_hs_gv_thpt` | `float64` | hoc sinh/giao vien | S3 NSO V13.11, V13.14 (63 tinh) va PL.V13.03, PL.V13.04 (34 tinh) | So hoc sinh THPT chia so giao vien THPT, moc 30/9 nam N-1; tinh bang ty so cua tong (cong HS, cong GV roi moi chia). Ky 2026 dung bang 34 tinh nam 2025, da sua lech dong khoi DBSCL. Khoang that: 15,46..25,79 | Toan bo ky 2023 (1.017.445 dong) vi NSO khong co so lieu nam 2022 |
| `ty_le_ngheo_da_chieu_vung` | `float64` | ty le (0..1) | S4 World Bank MPM, `mdpoor_i1` | Ty le ngheo da chieu cua vung, ky khao sat moi nhat (VHLSS 2022); moc tinh, giong nhau ca 4 nam. Mien gia tri: 6 gia tri, mot gia tri moi vung; khoang that 0,0015 (DBSH)..0,0809 (TAY_NGUYEN) | Khong (du lieu that: 0) |
| `thieu_hut_nhap_hoc_vung` | `float64` | ty le (0..1) | S4 World Bank MPM, `dep_educ_enr` | Ty le thieu hut nhap hoc cua vung, cung ky va cung tinh chat moc tinh nhu tren. Mien gia tri: 6 gia tri, mot gia tri moi vung; khoang that 0,0056 (DBSH)..0,0571 (TAY_NGUYEN) | Khong (du lieu that: 0) |
