# Cách lấy dữ liệu thô — Nhóm 06, lớp 24KDL

Dữ liệu thô (≈365 MB) vượt giới hạn 200 MB của gói nộp nên **không kèm trong ZIP**. Tệp này
ghi đủ URL, kích thước byte và SHA-256 của 17 tệp `data/raw/` và 2 tệp `data/external/` để
tải lại. Có **2 kênh**; kênh 1 cho đúng byte, kênh 2 dùng khi link sao lưu không còn.

Sau khi tải, đặt tệp đúng tên dưới đây vào `data/raw/` hoặc `data/external/` rồi chạy
`python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml`. Bước nạp kiểm byte và SHA-256
theo `cau_hinh.yaml` (`che_do_kiem_tra_sha256`).

**Không mở rồi lưu lại tệp raw bằng Excel** — chỉ một lần lưu cũng đổi SHA-256.

---

## Kênh 1 — Bản sao lưu tĩnh

Thư mục Google Drive của Nhóm 06 (chế độ "Bất kỳ ai có đường liên kết"):
<https://drive.google.com/drive/folders/1f0RUdvf57Y9DAdbXhk-eDybUIZNWxeTL?usp=drive_link>

**Cách nhanh — một lệnh từ gốc kho** (cần `pip install -r requirements.txt`, có `gdown`):

```bash
python tai_du_lieu.py              # tải các tệp còn thiếu vào data/raw/ và data/external/
python tai_du_lieu.py --ghi-de     # tải lại cả tệp đã có
```

Script tải từng tệp theo `drive_id` khai trong `cau_hinh.yaml`,
ghi ra tên tạm và chỉ đổi thành tên thật khi khớp byte và SHA-256 qua `BoKiemTraToanVen`.
Thiếu hoặc lệch tệp nào thì in tên tệp đó và trả mã thoát 1. Một lần tải đủ 19 tệp (~370 MB)
mất khoảng 4–5 phút. Nếu Google Drive báo vượt hạn mức tải, chờ vài giờ rồi chạy lại, hoặc
dùng cách tải tay dưới đây hay kênh 2.

**Cách tải tay (dự phòng):**

1. Tải thư mục `data/` (gồm `raw/` và `external/`).
2. Chép vào `nhom06_phan_tich_giao_duc/data/`, giữ nguyên tên tệp.
3. Kiểm SHA-256 (mục "Kiểm tra sau khi tải"). Bản Drive phải khớp **toàn bộ** bảng dưới.

---

## Kênh 2 — Tải lại từ cổng gốc

### S1. Điểm thi tốt nghiệp THPT 2023–2026 (Git LFS)

- Nguồn: kho GitHub bên thứ ba <https://github.com/sdgedfegw/du-lieu-diem-thi>
  (tổng hợp điểm gốc Bộ GD&ĐT công bố), giấy phép MIT.
- Commit dùng trong đồ án: `17beb03253f865f0ac85f2d5db7debd98438ba6a`.
- Tệp CSV lưu bằng **Git LFS**: nếu chỉ `git clone` mà không có LFS, mỗi tệp chỉ là con trỏ
  khoảng 133 byte và SHA-256 sẽ lệch.

```bash
git lfs install
git clone https://github.com/sdgedfegw/du-lieu-diem-thi.git
cd du-lieu-diem-thi
git checkout 17beb03253f865f0ac85f2d5db7debd98438ba6a
git lfs pull
```

Chép 5 tệp CSV sang `data/raw/`. Tên tệp ở thư mục gốc của kho nguồn trùng tên ở bảng dưới
(`du_lieu_diem_thi_2023.csv`, `du_lieu_diem_thi_2024.csv`, `du-lieu-diem-thi-2025-ct2006.csv`,
`du-lieu-diem-thi-2025-ct2018.csv`, `du_lieu_diem_thi_2026.csv`); con trỏ LFS của 5 tệp tại
commit trên khớp SHA-256 và kích thước trong bảng (đã kiểm ngày 09/12/2026).

`data/external/lich_ky_thi.csv` (ngày thi từng kỳ, cột `he_ma_tinh`) do nhóm tự lập từ thông
báo lịch thi của Bộ GD&ĐT; chỉ lấy được qua kênh 1 hoặc gói ZIP.

Căn cứ là công văn hướng dẫn tổ chức Kỳ thi tốt nghiệp THPT từng năm của Bộ GD&ĐT; cột
`ngay_thi_chinh_thuc` lấy ngày thi đầu tiên, không tính ngày làm thủ tục dự thi:

| Năm | Văn bản | Ngày ban hành | Ngày thi đầu tiên | Bản đăng lại |
|---|---|---|---|---|
| 2023 | 1515/BGDĐT-QLCL | 07/04/2023 | 28/06/2023 | <https://hoatieu.vn/phap-luat/huong-dan-1515-bgddt-qlcl-ve-to-chuc-ky-thi-tot-nghiep-trung-hoc-pho-thong-nam-2023-220317> |
| 2024 | 1277/BGDĐT-QLCL | 22/03/2024 | 27/06/2024 | <https://hoatieu.vn/phap-luat/van-ban-so-1277-bgddt-qlcl-ve-viec-huong-dan-to-chuc-ky-thi-tot-nghiep-thpt-nam-2024-224833> |
| 2025 (CT2006 và CT2018) | 1239/BGDĐT-QLCL | 24/03/2025 | 26/06/2025 | <https://hoatieu.vn/phap-luat/cong-van-1239-bgddt-qlcl-2025-230212> |
| 2026 | 1257/BGDĐT-QLCL | 19/03/2026 | 11/06/2026 | <https://hoatieu.vn/phap-luat/cong-van-1257-bgddt-qlcl-huong-dan-to-chuc-thi-tot-nghiep-thpt-nam-2026-248078> |

### S2. Thu nhập và dân số tỉnh — NSO PX-Web, xuất JSON-stat

Cổng: <https://pxweb.nso.gov.vn>. Mở đúng URL bảng (ghi ở `cau_hinh.yaml`, khoá
`nguon_nso.json_stat.<ten>.url`), chọn biến như sau, rồi bấm **Tiếp tục** và tải về ở
định dạng **JSON-stat** (bản 1.x, *không* chọn JSON-stat2).

| Tệp | Bảng | Chọn biến | Ghi chú |
|---|---|---|---|
| `nso_thu_nhap_tinh.json` | V14.28 — Thu nhập bình quân đầu người một tháng theo giá hiện hành | Địa phương: **chọn tất cả** (70 nhãn); Năm: 2018–2025; Nguồn thu: **Tổng số** | nghìn đồng/người/tháng; bảng cập nhật 26/08/2026 |
| `nso_dan_so_tinh.json` | V02.03-07 — Dân số trung bình | Tỉnh, thành phố: **chọn tất cả** (71 nhãn); Dân số trung bình: **Tổng số**; Năm: 2018–"Sơ bộ 2025" | nghìn người; bảng cập nhật 20/08/2026 |

Tệp PX-Web xuất ra có byte `\x00` ở cuối; giữ nguyên như vậy, mã tự bỏ byte này trong bộ nhớ.

### S3. Niên giám giáo dục THPT — NSO PX-Web, xuất Excel

Cũng trên PX-Web (URL ở khoá `nguon_nso.excel_nien_giam*.<ten>.url`). Chọn **tất cả** địa
phương và **tất cả** năm có sẵn, rồi tải ở định dạng **Excel (xlsx)**. Bảng có tiêu đề 2 tầng
(năm, cấp học/loại trường) ở dòng 3–4; mốc số liệu 30/9 hằng năm, không có năm 2022.

| Tệp | Bảng | Tầng dưới cần chọn |
|---|---|---|
| `nso_giao_duc_thpt_truong_tinh.xlsx` | V13.08 — Số trường (63 tỉnh) | Loại trường: chọn tất cả |
| `nso_giao_duc_thpt_lop_tinh.xlsx` | V13.09 — Số lớp (63 tỉnh) | Loại lớp: Trung học phổ thông |
| `nso_giao_duc_thpt_giao_vien_tinh.xlsx` | V13.11 — Số giáo viên (63 tỉnh) | Cấp học: Trung học phổ thông |
| `nso_giao_duc_thpt_hoc_sinh_tinh.xlsx` | V13.14 — Số học sinh (63 tỉnh) | Cấp học: Trung học phổ thông |
| `nso_giao_duc_thpt_truong_34tinh.xlsx` | PL.V13.01 — Số trường (34 tỉnh, 2025) | Loại trường: chọn tất cả |
| `nso_giao_duc_thpt_lop_34tinh.xlsx` | PL.V13.02 — Số lớp (34 tỉnh, 2025) | Loại lớp: Trung học phổ thông |
| `nso_giao_duc_thpt_giao_vien_34tinh.xlsx` | PL.V13.03 — Số giáo viên (34 tỉnh, 2025) | Cấp học: Trung học phổ thông |
| `nso_giao_duc_thpt_hoc_sinh_34tinh.xlsx` | PL.V13.04 — Số học sinh (34 tỉnh, 2025) | Cấp học: Trung học phổ thông |

Lỗi nguồn đã biết của PL.V13.03, khối Đồng bằng sông Cửu Long: số liệu lệch xuống một dòng
và thiếu số của Cần Thơ. Raw được giữ nguyên như vậy; mã sửa lỗi này trong bộ nhớ theo khối
`sua_loi_nguon` của `cau_hinh.yaml`.

**Lưu ý kênh 2 cho NSO:** mỗi lần xuất, PX-Web ghi lại siêu dữ liệu của tệp. Vì vậy SHA-256
của tệp tải mới **có thể khác** bảng dưới dù số liệu giống nhau. Với tệp tải theo kênh 2,
đặt `che_do_kiem_tra_sha256: "canh_bao"` (mặc định hiện tại): khi lệch, chương trình chỉ ghi
cảnh báo và vẫn chạy. Nếu NSO đã sửa số liệu sau ngày nhóm tải (30/11–01/12/2026), kết quả có
thể khác báo cáo; muốn có đúng byte thì dùng kênh 1.

### S4. World Bank — bộ dữ liệu 0064796 (CC BY 4.0)

Trang bộ dữ liệu: <https://datacatalog.worldbank.org/search/dataset/0064796>. Tải trực tiếp:

```bash
curl -L -o data/raw/AM26_-_SPID_data.xlsx "https://datacatalogfiles.worldbank.org/ddh-published/0064796/DR0092191/AM26%20-%20SPID%20data.xlsx"
curl -L -o data/raw/Subnational_MPM.xlsx "https://datacatalogfiles.worldbank.org/ddh-published/0064796/DR0092190/AM26%20-%20Subnational%20MPM.xlsx"
```

Tên tệp gốc có dấu cách; lưu lại theo tên có gạch dưới như trên.

### EXT. Bảng quy chiếu 63 → 34 tỉnh → 6 vùng

`data/external/nghi_quyet_sap_nhap_tinh.txt` do nhóm soạn tay. Căn cứ: Nghị quyết
202/2025/QH15 (ghép tỉnh) và Nghị quyết 60-NQ/TW (trung tâm hành chính tỉnh mới); 6 vùng
theo World Bank 0064796, dùng địa giới trước sáp nhập. Mỗi dòng có dạng
`ma_thi_63 | ten_tinh_nso | ma_tinh_34 | ten_tinh_34 | ma_vung_6` (63 dòng). Tệp này có trong
gói ZIP và ở kênh 1.

---

## Bảng kích thước và SHA-256 (17 raw + 2 external)

| # | Tệp | Nguồn | Byte | SHA-256 |
|---|---|---|---:|---|
| 1 | `data/raw/du_lieu_diem_thi_2023.csv` | S1 | 93106279 | `aa72f644cc9853124905852d5037df2f278677b423d6f7e98abcd449f532ca34` |
| 2 | `data/raw/du_lieu_diem_thi_2024.csv` | S1 | 96795073 | `8bd378131f5cb12ac4cd327fd5c0a128a577c5436b92c8fcdc2cb84ec3f3c6bb` |
| 3 | `data/raw/du-lieu-diem-thi-2025-ct2006.csv` | S1 | 1476040 | `fec1a930a064774e558f51327fa8647cf0a857f781fac41b8105b458960493fb` |
| 4 | `data/raw/du-lieu-diem-thi-2025-ct2018.csv` | S1 | 76591198 | `f40b57e69de5b68951719f2f01281047c716d8c5d2e9963eb909e5335b6010b3` |
| 5 | `data/raw/du_lieu_diem_thi_2026.csv` | S1 | 78964743 | `654c771261ff93b35785ab3aa3cbecf2fce38ec29c8c2a4a2e34e683187da523` |
| 6 | `data/raw/nso_thu_nhap_tinh.json` | S2 | 6679 | `1090b5de75b761f7432ffd996a3f49e0526b61bb8a74c29b2a584a33dc88953d` |
| 7 | `data/raw/nso_dan_so_tinh.json` | S2 | 9157 | `8128883c0f5e6f377e86cd3a60dc0689da9851656e64bdb07a488d8f03a45c78` |
| 8 | `data/raw/nso_giao_duc_thpt_truong_tinh.xlsx` | S3 | 19670 | `f973fea3c22bbfd6cfcf710ca560cb6a8bcb7758592fbaa7ab7cf0457a1ba051` |
| 9 | `data/raw/nso_giao_duc_thpt_lop_tinh.xlsx` | S3 | 11100 | `28ff6189d7cf3014ed56f89d0daca73cfb37b1bb1c7d629320a48b8b2f37d707` |
| 10 | `data/raw/nso_giao_duc_thpt_giao_vien_tinh.xlsx` | S3 | 11090 | `bdf9b4070b7267d681c6bc57938367cb806ce485fff1e5462303fc087407c219` |
| 11 | `data/raw/nso_giao_duc_thpt_hoc_sinh_tinh.xlsx` | S3 | 11579 | `a6fb860e0c340e420aaf175800b572b2147db504988578abe174d22940115e78` |
| 12 | `data/raw/nso_giao_duc_thpt_truong_34tinh.xlsx` | S3 | 9888 | `c871fc66939b01f7b6cf012815fc94f47ec9c90ef34b28b1a76931400fc0fa11` |
| 13 | `data/raw/nso_giao_duc_thpt_lop_34tinh.xlsx` | S3 | 8556 | `1c4f62a750e938e873f84b00c855cf3e738ec6a94de095316422eb89e0f44e9a` |
| 14 | `data/raw/nso_giao_duc_thpt_giao_vien_34tinh.xlsx` | S3 | 8644 | `964e68c9fd6e2e40ceba848c47bc22e35b328a9677c4a913bca4713b3d218377` |
| 15 | `data/raw/nso_giao_duc_thpt_hoc_sinh_34tinh.xlsx` | S3 | 8603 | `955509217c14852fa521e4dbf18ef15f503428298100728b94cc2af1a0eabdf1` |
| 16 | `data/raw/AM26_-_SPID_data.xlsx` | S4 | 18419638 | `4a63361863218b1a58be1b116ba0425c52e5fcd2d5acc4d524da57b38f206a51` |
| 17 | `data/raw/Subnational_MPM.xlsx` | S4 | 1224391 | `422e8e0e3d9c8257da7a63c17ef1d31c751fd26845c15fe5db27d443d017e48a` |
| 18 | `data/external/nghi_quyet_sap_nhap_tinh.txt` | EXT | 2815 | `d85b4fb8aba41b2d8de3d0aed20e5d9d8e22dccbe0d5c0cde57f2d30acc349e7` |
| 19 | `data/external/lich_ky_thi.csv` | EXT | 529 | `42e51ca904b2f08ac4c50834f1c1004eb9d4ede4e3d02799b1b55e39a0af231a` |

Nguồn số liệu của bảng là `cau_hinh.yaml`. Khi bảng và YAML khác nhau, lấy YAML làm chuẩn
(chương trình đọc YAML).

## Kiểm tra sau khi tải

Linux/macOS (Git Bash cũng dùng được):

```bash
sha256sum data/raw/* data/external/*
```

Windows PowerShell:

```powershell
Get-ChildItem data\raw, data\external -File | Get-FileHash -Algorithm SHA256 | Format-Table -AutoSize
```

Hoặc chạy giai đoạn nạp; `BoKiemTraToanVen` tự so byte và SHA-256 với `cau_hinh.yaml`:

```bash
python chay.py --giai-doan nap --cau-hinh cau_hinh.yaml
```
