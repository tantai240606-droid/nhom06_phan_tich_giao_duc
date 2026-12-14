# Phan tich bat binh dang ket qua thi va co cau chon mon THPT theo dia kinh te 2023-2026

## Cau hoi phan tich

> Tren he quy chieu thong nhat 34 tinh/thanh truoc va sau Chuong trinh GDPT 2018 (giai doan 2023-2024 so voi 2025-2026), khoang cach diem trung binh hai mon chung bat buoc (Toan, Ngu van) va co cau chon cac nhom mon tu chon (Ngoai ngu, KHTN, KHXH, Tin hoc - Cong nghe) chenh lech bao nhieu giua nhom tinh co thu nhap cao nhat (Q4) voi thap nhat (Q1) cung nhu giua 6 vung ngheo da chieu, dong thoi muc tuong quan giua thu nhap binh quan, ty le hoc sinh/giao vien THPT voi ket qua thi thay doi ra sao?

## Nguon du lieu
### S1: Du lieu diem thi tot nghiep THPT (2023-2026)
- **Nguon:** `https://github.com/sdgedfegw/du-lieu-diem-thi` (tong hop diem goc Bo GD&DT cong bo)
- **Commit hash nguon:** `17beb03253f865f0ac85f2d5db7debd98438ba6a` | **Giay phep:** MIT
- **Pham vi & Quyen rieng tu:** Khong chua ho ten, CCCD, ngay sinh, dia chi; cot `sbd` chi dung khu trung noi bo, khong xuat ra `ket_qua/`.
- **Cot `Tinh` trong tep diem thi:** Giai doan 2023-2025 la 63 ma so/cum thi `01..64` (khuyet `20`); nam 2026 la 34 ma tinh moi phan tan trong khoang `1..96`, bi mat so `0` dau, sau khi `zfill(2)` thi trung bo `ma_tinh_34`.

| Tep du lieu | He CT | Kich thuoc (bytes) | SHA-256 |
| --- | --- | --- | --- |
| `data/raw/du_lieu_diem_thi_2023.csv` | CT2006 | 93106279 | `aa72f644cc9853124905852d5037df2f278677b423d6f7e98abcd449f532ca34` |
| `data/raw/du_lieu_diem_thi_2024.csv` | CT2006 | 96795073 | `8bd378131f5cb12ac4cd327fd5c0a128a577c5436b92c8fcdc2cb84ec3f3c6bb` |
| `data/raw/du-lieu-diem-thi-2025-ct2006.csv` | CT2006 | 1476040 | `fec1a930a064774e558f51327fa8647cf0a857f781fac41b8105b458960493fb` |
| `data/raw/du-lieu-diem-thi-2025-ct2018.csv` | CT2018 | 76591198 | `f40b57e69de5b68951719f2f01281047c716d8c5d2e9963eb909e5335b6010b3` |
| `data/raw/du_lieu_diem_thi_2026.csv` | CT2018 | 78964743 | `654c771261ff93b35785ab3aa3cbecf2fce38ec29c8c2a4a2e34e683187da523` |
| `data/external/lich_ky_thi.csv` | EXT | 529 | `42e51ca904b2f08ac4c50834f1c1004eb9d4ede4e3d02799b1b55e39a0af231a` |

### S2, S3, S4 & EXT: Du lieu kinh te - xa hoi, giao duc va hanh chinh

Duong dan, kich thuoc byte va SHA-256 cua tung tep nam trong `cau_hinh.yaml`.

| Ma | Nguon | Tep | Noi dung | Giay phep |
| --- | --- | --- | --- | --- |
| S2 | Cuc Thong ke, PX-Web V14.28 va V02.03-07 (https://pxweb.nso.gov.vn) | `nso_thu_nhap_tinh.json`, `nso_dan_so_tinh.json` | Thu nhap binh quan thang (nghin dong) va dan so trung binh (nghin nguoi), 63 tinh, 2018-2025 | Trich dan nguon |
| S3 | Cuc Thong ke, PX-Web V13.08, V13.09, V13.11, V13.14 (63 tinh) va PL.V13.01-04 (34 tinh, 2025) | 8 tep `nso_giao_duc_thpt_*.xlsx` | Truong, lop, giao vien, hoc sinh THPT tai thoi diem 30/9 | Trich dan nguon |
| S4 | World Bank, bo du lieu 0064796 (https://datacatalog.worldbank.org/search/dataset/0064796) | `AM26_-_SPID_data.xlsx`, `Subnational_MPM.xlsx` | Muc song va ngheo da chieu theo 6 vung, ky moi nhat 2022. Chi MPM vao `df` (`mdpoor_i1`, `dep_educ_enr`); SPID (`mean2021`, `gini`) chua dung (`dung_trong_nap: false`) | CC BY 4.0 |
| EXT | Nghi quyet 202/2025/QH15 va Nghi quyet 60-NQ/TW | `nghi_quyet_sap_nhap_tinh.txt` | Quy chieu 63 tinh cu sang 34 tinh moi; 6 vung theo World Bank (dia gioi truoc sap nhap), gan theo trung tam hanh chinh tinh moi (63 dong) | Van ban cong khai |

### Quy ve 34 tinh va hop nhat

Moi quy tac duoi day doc tu `cau_hinh.yaml` (khoi `nguon_nso`, `nguon_world_bank`, `nguon_van_ban`, `hop_nhat`, `nam_tham_chieu_kinh_te`), khong ghi cung trong ma.

- **Gan tinh, vung cho thi sinh:** giu nguyen `(he_ma_tinh, ma_tinh)` goc va them `ma_tinh_34`, `ten_tinh_34`, `ma_vung_6`. He `63_tinh` tra theo cot `ma_thi_63`, he `34_tinh` tra theo cot `ma_tinh_34` cua tep TXT (`hop_nhat.cot_ma_theo_he`). Ma khong tim thay duoc dem, ghi canh bao va giu dong voi NaN.
- **Thu nhap tinh moi:** trung binh co trong so $\bar Y_k = \sum P_i Y_i / \sum P_i$, voi $P$ la cot `hop_nhat.trong_so` (mac dinh `dan_so_nghin_nguoi`). Doi sang `so_thi_sinh` (so dong diem thi cua tinh cu trong nam do, ky 2026 dung trong so 2025) chi can sua dong nay.
- **Ty le HS/GV THPT:** cong tong HS va tong GV cua cac tinh cu roi moi chia (ty so cua tong), khong lay trung binh cac ty so.
- **Tinh cu thieu so lieu:** neu mot tinh cu trong nhom gop bi thieu hoac NaN, gia tri tinh moi la NaN kem `logger.warning`, khong lay trung binh tren phan con lai.
- **Nam tham chieu:** thu nhap, dan so ghep dung nam thi (ky 2026 dung 2025); HS/GV dung moc 30/9 nam N-1 (ky 2023 NaN vi thieu 2022; ky 2026 dung bang 34 tinh).
- **Ghep bang:** `merge(how="left", validate="m:1")`; sau moi lan ghep kiem so dong khong doi, sai thi bao `LoiHopNhatKhoaError` neu ro bang va khoa.
- **Loi nguon da biet:** bang PL.V13.03 (GV 34 tinh) lech dong khoi Dong bang song Cuu Long; ma sua trong bo nho theo khoi `sua_loi_nguon`, kiem tong 5 tinh bang tong vung, khong sua tep raw.

#### Bang gan 6 vung

Sau vung theo bo du lieu World Bank 0064796 (dia gioi truoc sap nhap, khop `geo_code`
`VNM_2015_GAULx_1..6` trong khoi `nguon_world_bank.ma_vung_theo_geo_code`). Moi tinh moi duoc gan
vao vung chua trung tam hanh chinh cua no (Nghi quyet 60-NQ/TW); tat ca thi sinh va tinh cu cua
tinh moi lay vung nay. Bang dung de chia nhom vung cho ca 4 nam thi.

| `ma_vung_6` | Vung | So tinh moi | So tinh cu | Tinh moi (34 tinh) |
| --- | --- | --- | --- | --- |
| `DBSH` | Dong bang song Hong | 5 | 9 | Ha Noi, Quang Ninh, Hai Phong, Hung Yen, Ninh Binh |
| `TDMNPB` | Trung du va mien nui phia Bac | 10 | 16 | Cao Bang, Tuyen Quang, Dien Bien, Lai Chau, Son La, Lao Cai, Thai Nguyen, Lang Son, Bac Ninh, Phu Tho |
| `BTB_DHMT` | Bac Trung Bo va Duyen hai mien Trung | 9 | 14 | Thanh Hoa, Nghe An, Ha Tinh, Quang Tri, Hue, Da Nang, Quang Ngai, Gia Lai, Khanh Hoa |
| `TAY_NGUYEN` | Tay Nguyen | 2 | 5 | Dak Lak, Lam Dong |
| `DNB` | Dong Nam Bo | 2 | 5 | Dong Nai, TP. Ho Chi Minh |
| `DBSCL` | Dong bang song Cuu Long | 6 | 14 | Tay Ninh, Dong Thap, Vinh Long, An Giang, Can Tho, Ca Mau |
| | **Tong** | **34** | **63** | |

**7 tinh cu doi vung** so voi vung World Bank goc vi tinh moi chua chung co trung tam hanh chinh
o vung khac: Vinh Phuc (DBSH -> TDMNPB, vao Phu Tho), Bac Ninh cu (DBSH -> TDMNPB, Bac Ninh moi
dat trung tam o Bac Giang cu), Kon Tum (Tay Nguyen -> BTB_DHMT, vao Quang Ngai), Gia Lai cu
(Tay Nguyen -> BTB_DHMT, Gia Lai moi dat trung tam o Binh Dinh cu), Phu Yen (BTB_DHMT -> Tay
Nguyen, vao Dak Lak), Binh Thuan (BTB_DHMT -> Tay Nguyen, vao Lam Dong), Tay Ninh cu (DNB ->
DBSCL, Tay Ninh moi dat trung tam o Long An cu). Chi so ngheo da chieu cua vung (MPM 2022) van
do tren dia gioi cu, nen voi 7 tinh nay muc ngheo vung chi la xap xi; ghi o muc Gioi han cua bao cao.

## Cach chay

1. **Tai kho ma nguon va tao moi truong ao:**

```bash
git clone https://github.com/tantai240606-droid/nhom06_phan_tich_giao_duc.git
cd nhom06_phan_tich_giao_duc
python3 -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. **Chuan bi du lieu tho vao `data/raw/` va `data/external/`:**
   - **Kenh 1 (khuyen nghi - ban sao luu tinh khop SHA-256):** chay mot lenh tu goc kho:

     ```bash
     python tai_du_lieu.py              # tai 19 tep con thieu, kiem byte + SHA-256 tung tep
     python tai_du_lieu.py --ghi-de     # tai lai ca tep da co
     ```

     Script tai tung tep theo `drive_id` khai trong `cau_hinh.yaml` tu [thu muc Google Drive cua Nhom 06](https://drive.google.com/drive/folders/1f0RUdvf57Y9DAdbXhk-eDybUIZNWxeTL?usp=drive_link), ghi ra ten tam, chi doi ten thanh tep that khi khop SHA-256; thieu hoac lech tep nao thi liet ke ten va tra ma thoat 1. Mot lan tai du khoang 4-5 phut (~370 MB). Neu Drive bao vuot han muc tai, dung Kenh 2. Thu muc Drive nop bai chi giu `data/` va `ket_qua/`; thu muc trao doi noi bo duoc xoa truoc khi nop.
   - **Kenh 2 (tai lai tu cong goc):** Xem huong dan chi tiet tung tep (kem commit hash Git LFS va cac buoc tich chon tren NSO PX-Web) trong `data/raw/CACH_LAY_DU_LIEU.md` cua goi `.zip` nop bai.

3. **Chay kiem thu offline (khong can `data/`, khong can mang):**

```bash
pytest -q
```

4. **Chay toan trinh offline hoac tung giai doan:**

```bash
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
python chay.py --giai-doan nap
python chay.py --giai-doan lam-sach
python chay.py --giai-doan phan-tich
python chay.py --giai-doan bieu-do
```

## Cau truc thu muc

```text
nhom06_phan_tich_giao_duc/
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- pytest.ini                # pythonpath = src, testpaths = tests
|-- chay.py
|-- tai_du_lieu.py            # tai data/ tu Google Drive (Kenh 1), kiem SHA-256
|-- .gitignore
|-- data/
|   |-- raw/                  # 17 tep du lieu goc (CHI DOC)
|   |-- external/             # lich_ky_thi.csv, nghi_quyet_sap_nhap_tinh.txt
|   |-- interim/              # du_lieu_hop_nhat.parquet (sinh tu ma)
|   `-- processed/            # du_lieu_sach.parquet (sinh tu ma)
|-- src/phan_tich_giao_duc/
|   |-- __init__.py
|   |-- cau_hinh.py
|   |-- lop_co_so.py
|   |-- nap.py
|   |-- lam_sach.py
|   |-- phan_tich.py
|   `-- bieu_do.py
|-- tests/
|   |-- du_lieu_mau/          # tep mau < 100 KB cho pytest offline
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   `-- test_bieu_do.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/
|   |-- hinh/                 # 4 bieu do PNG (>= 150 dpi)
|   |-- bang/                 # 4 bang CSV tong hop (b1..b4)
|   |-- tom_tat.json          # 13 khoa ngoai cung chuan Muc 5.4
|   `-- nhat_ky.log           # nhat ky chay logging
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md
```

## Danh sach lop

Goi `phan_tich_giao_duc` gom **26 lop**: 20 lop nghiep vu va 6 lop ngoai le. Cot "Lop" ghi lop
cha trong ngoac; moi ngoai le chu dong deu thuoc cay `LoiDuLieuError`.
So do lop UML (ke thua, quan he chua): `tai_lieu/so_do_lop.png` (nguon Graphviz `tai_lieu/so_do_lop.dot`).

| Lop (ke thua) | Tep | Trach nhiem |
| --- | --- | --- |
| `CauHinh` | `cau_hinh.py` | Doc `cau_hinh.yaml`, cung cap tham so, thong tin nhom va giai duong dan tuong doi theo goc du an |
| `NguonDuLieu` (`ABC`) | `lop_co_so.py` | Lop truu tuong cho moi nguon; `doc()` la Template Method goi `_doc_tho()` roi `chuan_hoa_so_bo()` |
| `QuyTacLamSach` (`ABC`) | `lop_co_so.py` | Lop truu tuong cho mot quy tac lam sach (`ap_dung` tra ve bang moi va so khuyet tat, `loai_khuyet_tat`) |
| `BoKiemTraToanVen` | `nap.py` | Kiem ton tai, kich thuoc byte va SHA-256 cua tep nguon o che do chi doc |
| `NguonDiemThiCsv` (`NguonDuLieu`) | `nap.py` | Nap CSV diem thi dang chuoi pyarrow, bo BOM, gan lich thi |
| `NguonDiemThiCt2006` (`NguonDiemThiCsv`) | `nap.py` | Diem thi he CT GDPT 2006 (9 mon cu, gan `pd.NA` cho 4 mon moi) |
| `NguonDiemThiCt2018` (`NguonDiemThiCsv`) | `nap.py` | Diem thi he CT GDPT 2018 (12 cot mon moi) |
| `NguonJsonStatNso` (`NguonDuLieu`) | `nap.py` | Doc JSON-stat 1.x cua NSO, bo byte NUL cuoi tep, bung cac chieu thanh bang dai |
| `NguonExcelNienGiam` (`NguonDuLieu`) | `nap.py` | Doc Excel nien giam tieu de 2 tang thanh bang phang, sua loi lech dong theo YAML |
| `NguonExcelSpid` (`NguonDuLieu`) | `nap.py` | Doc sheet Data cua SPID/MPM, doi chieu sheet Dictionary, giu chi so theo 6 vung |
| `NguonVanBanHanhChinh` (`NguonDuLieu`) | `nap.py` | Trich bang quy chieu 63 tinh cu -> 34 tinh moi -> 6 vung bang Regex co nhom ten |
| `BoHopNhat` | `nap.py` | Quy diem thi va chi tieu tinh ve 34 tinh, gop co trong so, ghep S2/S3/S4, kiem so dong |
| `QuyTacKieuDuLieu` (`QuyTacLamSach`) | `lam_sach.py` | Chuan hoa SBD 8 ky tu, `ngay_thi` sang datetime, diem sang float32; dem `kieu_sai` |
| `QuyTacGiaTriThieu` (`QuyTacLamSach`) | `lam_sach.py` | Dem va bo dong thieu ca diem Toan lan Ngu van; dem `gia_tri_thieu` |
| `QuyTacBanGhiTrung` (`QuyTacLamSach`) | `lam_sach.py` | Dem va bo ban ghi trung theo khoa trong YAML, giu ban dau; dem `ban_ghi_trung` |
| `QuyTacChuanHoaDanhMuc` (`QuyTacLamSach`) | `lam_sach.py` | Chuan hoa ma ngoai ngu `N1..N7`, ep cot phan loai sang `category`; dem `danh_muc_chuan_hoa` |
| `BoLamSach` | `lam_sach.py` | Chay tuan tu cac `QuyTacLamSach`, gom so khuyet tat theo 4 khoa, khong sua `df` dau vao |
| `BoChiSoBatBinhDang` | `phan_tich.py` | Cong thuc vector hoa NumPy cho 4 nhom chi so thong ke mo ta |
| `BoPhanTich` | `phan_tich.py` | Kiem tra `df`, gom nhom va goi `BoChiSoBatBinhDang` theo tham so cau hinh |
| `BoVeBieuDo` | `bieu_do.py` | Ve va luu 4 bieu do PNG tu so lieu cua `BoPhanTich` chua ben trong |
| `LoiDuLieuError` (`Exception`) | `lop_co_so.py` | Ngoai le goc cho moi loi du lieu va cau hinh |
| `LoiCauHinhError` (`LoiDuLieuError`) | `lop_co_so.py` | `cau_hinh.yaml` thieu, sai cu phap hoac thieu khoa |
| `DuLieuRongError` (`LoiDuLieuError`) | `lop_co_so.py` | Bang dau vao rong hoac khong con dong hop le |
| `ThieuCotError` (`LoiDuLieuError`) | `lop_co_so.py` | Thieu cot bat buoc theo hop dong luoc do |
| `CotToanThieuError` (`LoiDuLieuError`) | `lop_co_so.py` | Cot bat buoc chi chua toan gia tri thieu |
| `LoiHopNhatKhoaError` (`LoiDuLieuError`) | `lop_co_so.py` | Khoa ghep bi trung lap hoac lam doi so dong sau khi ghep |

Sau hai lop truu tuong va cac lop con la diem mo rong: them mot nguon moi chi can mot lop con
`NguonDuLieu` va mot khoi YAML; them mot quy tac lam sach chi can mot lop con `QuyTacLamSach`
gan vao danh sach cua `BoLamSach`.

## Quyet dinh lam sach du lieu

Ranh gioi hai giai doan: `nap` sua loi dinh dang cua bang phu S2-S4 (vai tram dong) va ghi so o/dong
bi anh huong vao `ket_qua/nhat_ky.log`; `lam-sach` dem 4 loai khuyet tat tren bang diem hop nhat
va ghi vao khoa `thong_ke_lam_sach` cua `ket_qua/tom_tat.json`. Loi da sua o `nap` khong cong lai
vao `thong_ke_lam_sach`. Moi tham so xu ly doc tu khoi `lam_sach` va `sua_loi_nguon` cua
`cau_hinh.yaml`; khong tep nao trong `data/raw/` bi ghi de. Mo ta tung cot sau lam sach o
`tai_lieu/tu_dien_du_lieu.md`.

**Khuyet tat dem trong `thong_ke_lam_sach`** (bang diem thi, 4.445.754 -> 4.440.663 dong; chay theo
thu tu duoi day):

| Khuyet tat (khoa; so luong tren du lieu that) | Cach xu ly | Ly do |
| --- | --- | --- |
| Sai kieu (`kieu_sai`, dem theo o). **So luong:** 0 | `sbd` dua ve 8 ky tu (`zfill`); diem ep sang `float32`, o khong ep duoc so hoac ngoai [0, 10] doi thanh NaN va duoc dem; `sbd`, `ngay_thi` trong hoac chi co khoang trang cung tinh `kieu_sai` | `nap` giu diem dang chuoi de con dau vet o sai. Tren du lieu that moi `sbd` du 8 ky tu va moi o diem deu la so hop le |
| Thieu ca Toan lan Ngu van (`gia_tri_thieu`, dem theo dong). **So luong:** 5.091 dong (2023: 4.615; 2024: 91; 2025 CT2006: 150; 2025 CT2018: 163; 2026: 72) | Bo dong (`xu_ly_gia_tri_thieu: bo_dong`); o diem chi co khoang trang coi la trong | Khong tinh duoc diem mon chung. Dong thieu mot trong hai mon van giu de phan tich co cau chon mon |
| Ban ghi trung (`ban_ghi_trung`, dem theo dong). **So luong:** 0 | Khoa `[nam_thi, sbd]`, giu ban ghi dau, khong xet dong `sbd` NaN | SBD co the lap lai giua cac nam; `duplicated()` coi NaN bang nhau nen se xoa nham |
| Danh muc chua chuan (`danh_muc_chuan_hoa`, dem theo dong). **So luong:** 0 | `strip` + `upper` cho `ma_mon_ngoai_ngu` (N1..N7), `he_chuong_trinh`, `ma_vung_6`; gia tri ngoai danh muc doi thanh NA kem `logger.warning`; ep 4 cot phan loai sang `category` | Khong doan duoc gia tri dung. Danh muc co dinh trong YAML giu categories giong nhau moi nam va giam RAM tren 4,44 trieu dong |

**Khuyet tat sua o `nap`** (khong cong vao `thong_ke_lam_sach`; so luong lay tu `nhat_ky.log`):

| Khuyet tat (so luong tren du lieu that) | Cach xu ly | Ly do |
| --- | --- | --- |
| Bang GV THPT 34 tinh (PL.V13.03) lech dong khoi DBSCL: dong vung ghi `..`, tong vung 21.515 nam o dong Vinh Long, 3 tinh nhan so cua tinh lien tren. **So luong:** 4 o tinh duoc thay | Sua tren ban sao trong bo nho theo `sua_loi_nguon`: Vinh Long, Dong Thap, An Giang lay so ghi o dong duoi; kiem tong 5 tinh bang tong vung, lech thi bo qua va de NaN | Sau khi sua, HS/GV ca 5 tinh nam trong 17,5-21,6, sat muc chung cua vung (19,73). Hieu nguoc (Ca Mau mat so) thi Can Tho ra 27,9 va Ca Mau 14,4, lech bat thuong |
| So GV cua Can Tho bi mat (nam trong 4 o tren). **So luong:** 1 o | Suy ra theo phan du: 21.515 - (5.213 + 4.658 + 5.158 + 2.673) = 3.813 | Day la **so suy ra**, khong phai so NSO cong bo; ghi vao muc Gioi han cua bao cao |
| Ten tinh NSO khong dong nhat (`Ð` U+00D0 thay `Đ`, khoang trang kep, `TP.Ho Chi Minh` thieu khoang trang, Hue / Thua Thien-Hue). **So luong:** 39 nhan (dan so 17, thu nhap 7, GV 63 tinh 8, HS 63 tinh 7) | Chuan hoa NFC, thay ky tu, gop khoang trang, bi danh trong YAML (TP. Ho Chi Minh, Hue, kieu dat dau `oà`/`òa`) | Khong chuan hoa thi 7-14 tinh mat so lieu khi ghep ma khong bao loi |
| Dong lich su "Ha Tay" trong tep dan so toan o trong. **So luong:** 8 o (2018-2025) | Loai khoi bang 63 tinh (sau loc: 504 dong, 0 o NaN) | Ha Tay da sap nhap vao Ha Noi tu 2008 |
| Nhan nam khong thuan so ("So bo 2025"). **So luong:** 1 nhan | Tach lay nam 2025 | Can nam dang so de ghep voi `nam_thi` |
| Ma tinh 2026 mat so 0 dau (cot `Tinh` la `1`, `4`, `8`). **So luong:** 150.524 dong | `zfill(2)` roi noi thang vao `ma_tinh_34` | Nam 2026 cot `Tinh` doi sang he 34 tinh; khong bu so 0 thi khong khop bang quy chieu |
| HS/GV THPT nam 2022 khong co trong NSO. **So luong:** 1.017.445 dong ky 2023 de NaN | De NaN kem `logger.warning`, khong noi suy | HS/GV dung moc 30/9 nam N-1; ky 2023 khong dua vao chi so tuong quan HS/GV |

**Truong hop de trong hop le, khong tinh khuyet tat:**

- Ngoai ngu bo trong: tu 2025 la mon tu chon (68,5% thi sinh 2025 va 71,5% thi sinh 2026 khong thi);
  `ma_mon_ngoai_ngu` va `diem_ngoai_ngu` giu NA.
- Mon khong thuoc chuong trinh cua thi sinh: `diem_gdcd` voi CT2018; `diem_gdkt_pl`, `diem_tin_hoc`
  va 2 cot Cong nghe voi CT2006 (`nap` gan `pd.NA`).
- O danh muc trong hoac chi co khoang trang la NA hop le, khong cong vao `danh_muc_chuan_hoa`.

**Doi chieu dieu kien "it nhat 3/4 loai khuyet tat that":** thieu (5.091 dong thieu ca Toan lan
Ngu van; o GV Can Tho, HS/GV 2022), sai kieu/dinh dang (150.524 ma tinh 2026 mat so 0, 1 nhan nam
"So bo"), danh muc lech (39 nhan ten tinh NSO). Ban ghi trung tren du lieu that bang 0 va duoc ghi
dung 0, khong tu cai loi vao du lieu.

## Ket qua chinh

So lieu duoc sinh truc tiep tu toan trinh `python chay.py --giai-doan tat-ca` va khop 100% voi `ket_qua/tom_tat.json`, `ket_qua/bang/b1..b4.csv` va `ket_qua/hinh/h1..h4.png`:

- **Quy mo du lieu:** `4,445,754` dong tho (`so_dong_tho`) -> `4,440,663` dong sach (`so_dong_sach`), loai `5,091` dong thieu ca Toan lan Ngu van (`gia_tri_thieu: 5091`, `ban_ghi_trung: 0`, `kieu_sai: 0`, `danh_muc_chuan_hoa: 0`).
- **Nhom 1 — Khoang cach diem mon chung (Toan, Ngu van) giua Q4 va Q1:**
  - `gap_diem_chung_q4_q1_truoc_2018`: **`0.8554`** diem (2023-2024)
  - `gap_diem_chung_q4_q1_sau_2018`: **`0.7946`** diem (2025-2026, he CT2018)
  - `delta_gap_diem_chung`: **`-0.0608`** diem (thu hep nhe sau CT2018)
  - `toc_do_thay_doi_gap_diem_moi_nam`: **`-0.0308`** diem/nam
- **Nhom 2 — Do phan tan noi bo sau CT2018 (2025-2026):**
  - `khoang_p90_p10_diem_chung_sau_2018`: **`3.5000`** diem
  - `iqr_diem_ngoai_ngu_tu_chon_sau_2018`: **`2.2500`** diem
- **Nhom 3 — Co cau chon mon & muc do da dang (Q4 - Q1 trong giai doan sau CT2018):**
  - `chenh_lech_ty_le_chon_ngoai_ngu_q4_q1`: **`+0.2015`** (`+20.15` diem %)
  - `chenh_lech_ty_le_chon_khtn_q4_q1`: **`+0.1017`** (`+10.17` diem %)
  - `chenh_lech_ty_le_chon_khxh_q4_q1`: **`-0.1477`** (`-14.77` diem %)
  - `chenh_lech_ty_le_chon_tin_cn_q4_q1`: **`-0.0340`** (`-3.40` diem %)
  - `chi_so_da_dang_chon_mon_q4`: **`0.8338`** | `chi_so_da_dang_chon_mon_q1`: **`0.8219`** ($D_p = 1 - \text{HHI}$ tren 9 mon tu chon)
  - *Luu y dien giai:* Truoc 2025 thi sinh chon mot bai to hop (KHTN/KHXH gan nhu loai tru nhau), con tu 2025 chon 2 mon bat ky nen khong so muc ty le tuyet doi giua hai giai doan; chi so chinh la chenh lech Q4 - Q1 trong cung quy che.
- **Nhom 4 — Vung ngheo da chieu & tuong quan kinh te - giao duc:**
  - `chenh_lech_diem_vung_ngheo_thap_cao`: **`0.7872`** diem (vung ngheo thap nhat tru vung ngheo cao nhat)
  - `tuong_quan_thu_nhap_diem_truoc_2018`: **`0.6375`** | `tuong_quan_thu_nhap_diem_sau_2018`: **`0.6655`**
  - `tuong_quan_hs_gv_diem_truoc_2018`: **`0.3935`** | `tuong_quan_hs_gv_diem_sau_2018`: **`0.3765`**
  - `do_doc_thu_nhap_diem_truoc_2018`: **`0.2004`** diem/(trieu d/thang) | `do_doc_thu_nhap_diem_sau_2018`: **`0.1872`** diem/(trieu d/thang)

## Moi truong

- **He dieu hanh:** `macOS 27.2.1` (`arm64`)
- **Phien ban Python:** `Python 3.14.3` (moi truong ao `.venv`, phu thuoc ghim `==` trong `requirements.txt`)
- **Kiem thu offline (`pytest -q`):** `53 passed` (khong doc `data/`, khong can mang)
- **Hieu nang chay toan trinh that (`python chay.py --giai-doan tat-ca` tren `4,445,754` dong):**
  - Thoi gian xu ly ghi trong `ket_qua/tom_tat.json`: **`27.935` giay** (`nap`: `6.17s`, `lam-sach`: `10.44s`, `phan-tich`: `5.55s`, `bieu-do`: `5.78s`)
  - Thoi gian dong ho do bang `/usr/bin/time -l`: **`29.70` giay** (dat muc tieu `< 90s` va yeu cau `< 5 phut`)
  - RAM dinh (`maximum resident set size` tu `/usr/bin/time -l`): **`3,336,437,760` bytes** (~`3.11 GiB`)
