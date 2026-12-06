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
- **Thu nhap tinh moi:** trung binh co trong so $\bar Y_k = \sum P_i Y_i / \sum P_i$, voi $P$ la cot `hop_nhat.trong_so` (mac dinh `dan_so_nghin_nguoi`). Doi trong so chi can sua dong nay.
- **Ty le HS/GV THPT:** cong tong HS va tong GV cua cac tinh cu roi moi chia (ty so cua tong), khong lay trung binh cac ty so.
- **Tinh cu thieu so lieu:** neu mot tinh cu trong nhom gop bi thieu hoac NaN, gia tri tinh moi la NaN kem `logger.warning`, khong lay trung binh tren phan con lai.
- **Nam tham chieu:** thu nhap, dan so ghep dung nam thi (ky 2026 dung 2025); HS/GV dung moc 30/9 nam N-1 (ky 2023 NaN vi thieu 2022; ky 2026 dung bang 34 tinh).
- **Ghep bang:** `merge(how="left", validate="m:1")`; sau moi lan ghep kiem so dong khong doi, sai thi bao `LoiHopNhatKhoaError` neu ro bang va khoa.
- **Loi nguon da biet:** bang PL.V13.03 (GV 34 tinh) lech dong khoi Dong bang song Cuu Long; ma sua trong bo nho theo khoi `sua_loi_nguon`, kiem tong 5 tinh bang tong vung, khong sua tep raw.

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
   - **Kenh 1 (khuyen nghi - ban sao luu tinh khop SHA-256):** Tai thu muc `data/` (`raw/` va `external/`) tu Google Drive cua Nhom 06 tai [link Google Drive du lieu & ket qua nop bai](https://drive.google.com/drive/folders/1f0RUdvf57Y9DAdbXhk-eDybUIZNWxeTL?usp=drive_link) dat vao `nhom06_phan_tich_giao_duc/data/`. Thu muc Drive nop bai chi giu lai dung 2 thu muc sach la `data/` (de chay lai ma nguon) va `ket_qua/` (de doi chieu); cac thu muc trao doi noi bo duoc xoa truoc khi nop.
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

| Lop / ham | Tep | Ke thua | Khoi tao / chu ky chinh | Trach nhiem | Phu trach |
| --- | --- | --- | --- | --- | --- |
| `NguonJsonStatNso` | `nap.py` | `NguonDuLieu` | `(duong_dan, chieu_dia_phuong, chieu_nam, ten_cot_gia_tri, loc_chieu=None, quy_tac_ten=None)` | Doc JSON-stat 1.x cua NSO, bo byte NUL cuoi tep, bung cac chieu thanh bang dai (`bung_chieu_json`) | Vu |
| `NguonExcelNienGiam` | `nap.py` | `NguonDuLieu` | `(duong_dan, dong_tieu_de, ten_cot_gia_tri, cap_hoc_giu, ten_cot_dia_phuong="ten_tinh_nso", quy_tac_ten=None, sua_loi_nguon=None)` | Doc Excel nien giam tieu de 2 tang thanh bang phang (`lam_phang_tieu_de`), sua loi lech dong theo YAML | Vu |
| `NguonExcelSpid` | `nap.py` | `NguonDuLieu` | `(duong_dan, sheet, cot_chi_so, loc_dong, ma_vung_theo_geo_code, cot_vung, cot_nam, nam_chon="moi_nhat", tu_dien=None)` | Doc sheet Data cua SPID/MPM, doi chieu sheet Dictionary, giu chi so can dung theo 6 vung | Vu |
| `NguonVanBanHanhChinh` | `nap.py` | `NguonDuLieu` | `(duong_dan)`; hang lop `KHUON_DONG` | Trich bang quy chieu 63 tinh cu -> 34 tinh moi -> 6 vung bang Regex co nhom ten | Vu |
| `BoHopNhat` | `nap.py` | - | `(cau_hinh, cac_nguon)`; `hop_nhat()`, `gan_tinh_vung(df, quy_chieu)`, `gop_tinh_theo_trong_so(df, quy_chieu)` | Quy diem thi va chi tieu tinh ve 34 tinh, gop co trong so, ghep S2/S3/S4, kiem so dong | Vu |
| `nap_du_lieu` | `nap.py` | - | `(duong_dan) -> pd.DataFrame` | Vo mong: tao cac nguon va `BoHopNhat`, tra ve bang hop nhat | Vu |

## Quyet dinh lam sach du lieu
## Ket qua chinh
## Moi truong