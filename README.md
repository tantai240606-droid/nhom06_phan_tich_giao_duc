# Phân tích sự chênh lệch kết quả thi và cơ cấu chọn môn THPT theo địa kinh tế 2023-2026

## Cau hoi phan tich

> Trên hệ quy chiếu thống nhất 34 tỉnh/thành trước và sau Chương trình GDPT 2018 (giai đoạn 2023-2024 so với 2025-2026), khoảng cách điểm trung bình hai môn chung bắt buộc (Toán, Ngữ văn) và cơ cấu chọn các nhóm môn tự chọn (Ngoại ngữ, KHTN, KHXH, Tin học - Công nghệ) chênh lệch bao nhiêu giữa nhóm tỉnh có thu nhập cao nhất (Q4) với thấp nhất (Q1) cũng như giữa 6 vùng nghèo đa chiều, đồng thời kiểm tra xem mức tương quan giữa thu nhập bình quân, tỷ lệ học sinh/giáo viên THPT so với kết quả thi thay đổi ra sao?

## Nguon du lieu
### S1: Dữ liệu điểm thi tốt nghiệp THPT (2023-2026)
- **Nguồn:** `https://github.com/sdgedfegw/du-lieu-diem-thi` (tổng hợp điểm gốc Bộ GD&ĐT công bố)
- **Commit hash nguồn:** `17beb03253f865f0ac85f2d5db7debd98438ba6a` | **Giấy phép:** MIT
- **Phạm vi & Quyền riêng tư:** Không chứa họ tên, CCCD, ngày sinh, địa chỉ; cột `sbd` chỉ dùng khử trùng nội bộ, không xuất ra `ket_qua/`.
- **Cột `Tinh` trong tệp điểm thi:** Giai đoạn 2023-2025 là 63 mã sở/cụm thi `01..64` (khuyết `20`); năm 2026 là 34 mã tỉnh mới phân tán trong khoảng `1..96`, bị mất số `0` đầu, sau khi `zfill(2)` thì trùng bộ `ma_tinh_34`.

| Tệp dữ liệu | Hệ CT | Kích thước (bytes) | SHA-256 |
| --- | --- | --- | --- |
| `data/raw/du_lieu_diem_thi_2023.csv` | CT2006 | 93106279 | `aa72f644cc9853124905852d5037df2f278677b423d6f7e98abcd449f532ca34` |
| `data/raw/du_lieu_diem_thi_2024.csv` | CT2006 | 96795073 | `8bd378131f5cb12ac4cd327fd5c0a128a577c5436b92c8fcdc2cb84ec3f3c6bb` |
| `data/raw/du-lieu-diem-thi-2025-ct2006.csv` | CT2006 | 1476040 | `fec1a930a064774e558f51327fa8647cf0a857f781fac41b8105b458960493fb` |
| `data/raw/du-lieu-diem-thi-2025-ct2018.csv` | CT2018 | 76591198 | `f40b57e69de5b68951719f2f01281047c716d8c5d2e9963eb909e5335b6010b3` |
| `data/raw/du_lieu_diem_thi_2026.csv` | CT2018 | 78964743 | `654c771261ff93b35785ab3aa3cbecf2fce38ec29c8c2a4a2e34e683187da523` |
| `data/external/lich_ky_thi.csv` | EXT | 529 | `42e51ca904b2f08ac4c50834f1c1004eb9d4ede4e3d02799b1b55e39a0af231a` |

### S2, S3, S4 & EXT: Dữ liệu kinh tế - xã hội, giáo dục và hành chính

Đường dẫn, kích thước byte và SHA-256 của từng tệp nằm trong `cau_hinh.yaml`.

| Mã | Nguồn | Tệp | Nội dung | Giấy phép |
| --- | --- | --- | --- | --- |
| S2 | Cục Thống kê, PX-Web V14.28 và V02.03-07 (https://pxweb.nso.gov.vn) | `nso_thu_nhap_tinh.json`, `nso_dan_so_tinh.json` | Thu nhập bình quân tháng (nghìn đồng) và dân số trung bình (nghìn người), 63 tỉnh, 2018-2025 | Công khai, ghi nguồn Cục Thống kê |
| S3 | Cục Thống kê, PX-Web V13.08, V13.09, V13.11, V13.14 (63 tỉnh) và PL.V13.01-04 (34 tỉnh, 2025) | 8 tệp `nso_giao_duc_thpt_*.xlsx` | Trường, lớp, giáo viên, học sinh THPT tại thời điểm 30/9 | Công khai, ghi nguồn Cục Thống kê |
| S4 | World Bank, bộ dữ liệu 0064796 (https://datacatalog.worldbank.org/search/dataset/0064796) | `AM26_-_SPID_data.xlsx`, `Subnational_MPM.xlsx` | Mức sống và nghèo đa chiều theo 6 vùng, kỳ mới nhất 2022. Chỉ MPM vào `df` (`mdpoor_i1`, `dep_educ_enr`); SPID (`mean2021`, `gini`) chưa dùng (`dung_trong_nap: false`) | CC BY 4.0 |
| EXT | Nghị quyết 202/2025/QH15 và Nghị quyết 60-NQ/TW | `nghi_quyet_sap_nhap_tinh.txt` | Quy chiếu 63 tỉnh cũ sang 34 tỉnh mới; 6 vùng theo World Bank (địa giới trước sáp nhập), gán theo trung tâm hành chính tỉnh mới (63 dòng) | Văn bản công khai |

### Quy về 34 tỉnh và hợp nhất

Mọi quy tắc dưới đây đọc từ `cau_hinh.yaml` (khối `nguon_nso`, `nguon_world_bank`, `nguon_van_ban`, `hop_nhat`, `nam_tham_chieu_kinh_te`), không ghi cứng trong mã.

- **Gán tỉnh, vùng cho thí sinh:** giữ nguyên `(he_ma_tinh, ma_tinh)` gốc và thêm `ma_tinh_34`, `ten_tinh_34`, `ma_vung_6`. Hệ `63_tinh` tra theo cột `ma_thi_63`, hệ `34_tinh` tra theo cột `ma_tinh_34` của tệp TXT (`hop_nhat.cot_ma_theo_he`). Mã không tìm thấy được đếm, ghi cảnh báo và giữ dòng với NaN.
- **Thu nhập tỉnh mới:** trung bình có trọng số $\bar Y_k = \sum P_i Y_i / \sum P_i$, với $P$ là cột `hop_nhat.trong_so` (mặc định `dan_so_nghin_nguoi`). Đổi sang `so_thi_sinh` (số dòng điểm thi của tỉnh cũ trong năm đó, kỳ 2026 dùng trọng số 2025) chỉ cần sửa dòng này.
- **Tỷ lệ HS/GV THPT:** cộng tổng HS và tổng GV của các tỉnh cũ rồi mới chia (tỷ số của tổng), không lấy trung bình các tỷ số.
- **Tỉnh cũ thiếu số liệu:** nếu một tỉnh cũ trong nhóm gộp bị thiếu hoặc NaN, giá trị tỉnh mới là NaN kèm `logger.warning`, không lấy trung bình trên phần còn lại.
- **Năm tham chiếu:** thu nhập, dân số ghép đúng năm thi (kỳ 2026 dùng 2025); HS/GV dùng mốc 30/9 năm N-1 (kỳ 2023 NaN vì thiếu 2022; kỳ 2026 dùng bảng 34 tỉnh).
- **Ghép bảng:** `merge(how="left", validate="m:1")`; sau mỗi lần ghép kiểm số dòng không đổi, sai thì báo `LoiHopNhatKhoaError` nêu rõ bảng và khóa.
- **Lỗi nguồn đã biết:** bảng PL.V13.03 (GV 34 tỉnh) lệch dòng khối Đồng bằng sông Cửu Long; mã sửa trong bộ nhớ theo khối `sua_loi_nguon`, kiểm tổng 5 tỉnh bằng tổng vùng, không sửa tệp raw.

#### Bảng gán 6 vùng

Sáu vùng theo bộ dữ liệu World Bank 0064796 (địa giới trước sáp nhập, khớp `geo_code`
`VNM_2015_GAULx_1..6` trong khối `nguon_world_bank.ma_vung_theo_geo_code`). Mỗi tỉnh mới được gán
vào vùng chứa trung tâm hành chính của nó (Nghị quyết 60-NQ/TW); tất cả thí sinh và tỉnh cũ của
tỉnh mới lấy vùng này. Bảng dùng để chia nhóm vùng cho cả 4 năm thi.

| `ma_vung_6` | Vùng | Số tỉnh mới | Số tỉnh cũ | Tỉnh mới (34 tỉnh) |
| --- | --- | --- | --- | --- |
| `DBSH` | Đồng bằng sông Hồng | 5 | 9 | Hà Nội, Quảng Ninh, Hải Phòng, Hưng Yên, Ninh Bình |
| `TDMNPB` | Trung du và miền núi phía Bắc | 10 | 16 | Cao Bằng, Tuyên Quang, Điện Biên, Lai Châu, Sơn La, Lào Cai, Thái Nguyên, Lạng Sơn, Bắc Ninh, Phú Thọ |
| `BTB_DHMT` | Bắc Trung Bộ và Duyên hải miền Trung | 9 | 14 | Thanh Hóa, Nghệ An, Hà Tĩnh, Quảng Trị, Huế, Đà Nẵng, Quảng Ngãi, Gia Lai, Khánh Hòa |
| `TAY_NGUYEN` | Tây Nguyên | 2 | 5 | Đắk Lắk, Lâm Đồng |
| `DNB` | Đông Nam Bộ | 2 | 5 | Đồng Nai, TP. Hồ Chí Minh |
| `DBSCL` | Đồng bằng sông Cửu Long | 6 | 14 | Tây Ninh, Đồng Tháp, Vĩnh Long, An Giang, Cần Thơ, Cà Mau |
| | **Tổng** | **34** | **63** | |

**7 tỉnh cũ đổi vùng** so với vùng World Bank gốc vì tỉnh mới chứa chúng có trung tâm hành chính
ở vùng khác: Vĩnh Phúc (DBSH -> TDMNPB, vào Phú Thọ), Bắc Ninh cũ (DBSH -> TDMNPB, Bắc Ninh mới
đặt trung tâm ở Bắc Giang cũ), Kon Tum (Tây Nguyên -> BTB_DHMT, vào Quảng Ngãi), Gia Lai cũ
(Tây Nguyên -> BTB_DHMT, Gia Lai mới đặt trung tâm ở Bình Định cũ), Phú Yên (BTB_DHMT -> Tây
Nguyên, vào Đắk Lắk), Bình Thuận (BTB_DHMT -> Tây Nguyên, vào Lâm Đồng), Tây Ninh cũ (DNB ->
DBSCL, Tây Ninh mới đặt trung tâm ở Long An cũ). Chỉ số nghèo đa chiều của vùng (MPM 2022) vẫn
đo trên địa giới cũ, nên với 7 tỉnh này mức nghèo vùng chỉ là xấp xỉ; ghi ở mục Giới hạn của báo cáo.

## Cach chay

Kho Git đã bao gồm sẵn toàn bộ dữ liệu thô (`data/raw/`) và dữ liệu ngoài (`data/external/`), nên chỉ cần clone kho về là chạy được ngay offline mà không cần tải thêm dữ liệu.

1. **Tải kho mã nguồn và tạo môi trường ảo:**

```bash
git clone https://github.com/tantai240606-droid/nhom06_phan_tich_giao_duc.git
cd nhom06_phan_tich_giao_duc
python3 -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. **Chạy kiểm thử offline (không cần `data/`, không cần mạng):**

```bash
pytest -q
```

3. **Chạy toàn trình offline hoặc từng giai đoạn:**

```bash
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
python chay.py --giai-doan nap
python chay.py --giai-doan lam-sach
python chay.py --giai-doan phan-tich
python chay.py --giai-doan bieu-do
```

*(Tùy chọn — dự phòng khi muốn kiểm tra SHA-256 hoặc tải lại dữ liệu gốc vào `data/raw/` và `data/external/`:)*
- **Kênh 1 (Google Drive — khớp SHA-256):** chạy `python tai_du_lieu.py` (tải tệp còn thiếu và kiểm SHA-256) hoặc `python tai_du_lieu.py --ghi-de` (tải lại toàn bộ theo `drive_id` trong `cau_hinh.yaml` từ [thư mục Google Drive của Nhóm 06](https://drive.google.com/drive/folders/1f0RUdvf57Y9DAdbXhk-eDybUIZNWxeTL?usp=drive_link), ~370 MB trong 4–5 phút).
- **Kênh 2 (tải lại từ source gốc):** Xem hướng dẫn chi tiết từng tệp (kèm commit hash Git LFS và các bước tích chọn trên NSO PX-Web) trong `data/raw/CACH_LAY_DU_LIEU.md`.

## Cau truc thu muc

```text
nhom06_phan_tich_giao_duc/
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- pytest.ini                # pythonpath = src, testpaths = tests
|-- chay.py
|-- tai_du_lieu.py            # tải data/ từ Google Drive (Kênh 1), kiểm SHA-256
|-- .gitignore
|-- data/
|   |-- raw/                  # 17 tệp dữ liệu gốc (CHỈ ĐỌC)
|   |-- external/             # lich_ky_thi.csv, nghi_quyet_sap_nhap_tinh.txt
|   |-- interim/              # du_lieu_hop_nhat.parquet (sinh ra lúc chạy code)
|   `-- processed/            # du_lieu_sach.parquet (sinh ra lúc chạy code)
|-- src/phan_tich_giao_duc/
|   |-- __init__.py
|   |-- cau_hinh.py
|   |-- lop_co_so.py
|   |-- nap.py
|   |-- lam_sach.py
|   |-- phan_tich.py
|   `-- bieu_do.py
|-- tests/
|   |-- du_lieu_mau/          # tệp mẫu < 100 KB cho pytest offline
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   `-- test_bieu_do.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/
|   |-- hinh/                 # 4 biểu đồ PNG (>= 150 dpi)
|   |-- bang/                 # 4 bảng CSV tổng hợp (b1..b4)
|   |-- tom_tat.json          # 13 khóa ngoài cùng
|   `-- nhat_ky.log           # nhật ký chạy logging
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md
```

## Danh sach lop

Gói `phan_tich_giao_duc` gồm **26 lớp**: 20 lớp nghiệp vụ và 6 lớp ngoại lệ. Cột "Lớp (kế thừa)" ghi lớp
cha trong ngoặc; mọi ngoại lệ chủ động đều thuộc cây `LoiDuLieuError`.
Sơ đồ lớp UML (kế thừa, quan hệ chứa): `tai_lieu/so_do_lop.png` (nguồn Graphviz `tai_lieu/so_do_lop.dot`).

| Lớp (kế thừa) | Tệp | Trách nhiệm |
| --- | --- | --- |
| `CauHinh` | `cau_hinh.py` | Đọc `cau_hinh.yaml`, cung cấp tham số, thông tin nhóm và giải đường dẫn tương đối theo gốc dự án |
| `NguonDuLieu` (`ABC`) | `lop_co_so.py` | Lớp trừu tượng cho mọi nguồn; `doc()` là Template Method gọi `_doc_tho()` rồi `chuan_hoa_so_bo()` |
| `QuyTacLamSach` (`ABC`) | `lop_co_so.py` | Lớp trừu tượng cho một quy tắc làm sạch (`ap_dung` trả về bảng mới và số khuyết tật, `loai_khuyet_tat`) |
| `BoKiemTraToanVen` | `nap.py` | Kiểm tồn tại, kích thước byte và SHA-256 của tệp nguồn ở chế độ chỉ đọc |
| `NguonDiemThiCsv` (`NguonDuLieu`) | `nap.py` | Nạp CSV điểm thi dạng chuỗi pyarrow, bỏ BOM, gán lịch thi |
| `NguonDiemThiCt2006` (`NguonDiemThiCsv`) | `nap.py` | Điểm thi hệ CT GDPT 2006 (9 môn cũ, gán `pd.NA` cho 4 môn mới) |
| `NguonDiemThiCt2018` (`NguonDiemThiCsv`) | `nap.py` | Điểm thi hệ CT GDPT 2018 (12 cột môn mới) |
| `NguonJsonStatNso` (`NguonDuLieu`) | `nap.py` | Đọc JSON-stat 1.x của NSO, bỏ byte NUL cuối tệp, bung các chiều thành bảng dài |
| `NguonExcelNienGiam` (`NguonDuLieu`) | `nap.py` | Đọc Excel niên giám tiêu đề 2 tầng thành bảng phẳng, sửa lỗi lệch dòng theo YAML |
| `NguonExcelSpid` (`NguonDuLieu`) | `nap.py` | Đọc sheet Data của SPID/MPM, đối chiếu sheet Dictionary, giữ chỉ số theo 6 vùng |
| `NguonVanBanHanhChinh` (`NguonDuLieu`) | `nap.py` | Trích bảng quy chiếu 63 tỉnh cũ -> 34 tỉnh mới -> 6 vùng bằng Regex có nhóm tên |
| `BoHopNhat` | `nap.py` | Quy điểm thi và chỉ tiêu tỉnh về 34 tỉnh, gộp có trọng số, ghép S2/S3/S4, kiểm số dòng |
| `QuyTacKieuDuLieu` (`QuyTacLamSach`) | `lam_sach.py` | Chuẩn hóa SBD 8 ký tự, `ngay_thi` sang datetime, điểm sang float32; đếm `kieu_sai` |
| `QuyTacGiaTriThieu` (`QuyTacLamSach`) | `lam_sach.py` | Đếm và bỏ dòng thiếu cả điểm Toán lẫn Ngữ văn; đếm `gia_tri_thieu` |
| `QuyTacBanGhiTrung` (`QuyTacLamSach`) | `lam_sach.py` | Đếm và bỏ bản ghi trùng theo khóa trong YAML, giữ bản đầu; đếm `ban_ghi_trung` |
| `QuyTacChuanHoaDanhMuc` (`QuyTacLamSach`) | `lam_sach.py` | Chuẩn hóa mã ngoại ngữ `N1..N7`, ép cột phân loại sang `category`; đếm `danh_muc_chuan_hoa` |
| `BoLamSach` | `lam_sach.py` | Chạy tuần tự các `QuyTacLamSach`, gom số khuyết tật theo 4 khóa, không sửa `df` đầu vào |
| `BoChiSoBatBinhDang` | `phan_tich.py` | Công thức vector hóa NumPy cho 4 nhóm chỉ số thống kê mô tả |
| `BoPhanTich` | `phan_tich.py` | Kiểm tra `df`, gom nhóm và gọi `BoChiSoBatBinhDang` theo tham số cấu hình |
| `BoVeBieuDo` | `bieu_do.py` | Vẽ và lưu 4 biểu đồ PNG từ số liệu của `BoPhanTich` chứa bên trong |
| `LoiDuLieuError` (`Exception`) | `lop_co_so.py` | Ngoại lệ gốc cho mọi lỗi dữ liệu và cấu hình |
| `LoiCauHinhError` (`LoiDuLieuError`) | `lop_co_so.py` | `cau_hinh.yaml` thiếu, sai cú pháp hoặc thiếu khóa |
| `DuLieuRongError` (`LoiDuLieuError`) | `lop_co_so.py` | Bảng đầu vào rỗng hoặc không còn dòng hợp lệ |
| `ThieuCotError` (`LoiDuLieuError`) | `lop_co_so.py` | Thiếu cột bắt buộc theo hợp đồng lược đồ |
| `CotToanThieuError` (`LoiDuLieuError`) | `lop_co_so.py` | Cột bắt buộc chỉ chứa toàn giá trị thiếu |
| `LoiHopNhatKhoaError` (`LoiDuLieuError`) | `lop_co_so.py` | Khóa ghép bị trùng lặp hoặc làm đổi số dòng sau khi ghép |

Hai lớp trừu tượng (`NguonDuLieu`, `QuyTacLamSach`) là điểm mở rộng của thiết kế: muốn
thêm nguồn dữ liệu mới chỉ cần viết một lớp con kế thừa `NguonDuLieu` và khai báo thêm một khối
trong `cau_hinh.yaml`; muốn thêm quy tắc làm sạch mới chỉ cần viết một lớp con kế thừa
`QuyTacLamSach` rồi gắn vào danh sách quy tắc của `BoLamSach`, không cần sửa mã cũ.

## Quyet dinh lam sach du lieu

Hai giai đoạn: `nap` sửa lỗi định dạng của bảng phụ S2-S4 (vài trăm dòng) và ghi số ô/dòng
bị ảnh hưởng vào `ket_qua/nhat_ky.log`; `lam-sach` đếm 4 loại khuyết tật trên bảng điểm hợp nhất
và ghi vào khóa `thong_ke_lam_sach` của `ket_qua/tom_tat.json`. Lỗi đã sửa ở `nap` không cộng lại
vào `thong_ke_lam_sach`. Mọi tham số xử lý đọc từ khối `lam_sach` và `sua_loi_nguon` của
`cau_hinh.yaml`; không tệp nào trong `data/raw/` bị ghi đè. Mô tả từng cột sau làm sạch ở
`tai_lieu/tu_dien_du_lieu.md`.

**Khuyết tật đếm trong `thong_ke_lam_sach`** (bảng điểm thi, 4.445.754 -> 4.440.663 dòng; chạy theo
thứ tự dưới đây):

| Khuyết tật (khóa; số lượng trên dữ liệu thật) | Cách xử lý | Lý do |
| --- | --- | --- |
| Sai kiểu (`kieu_sai`, đếm theo ô). **Số lượng:** 0 | `sbd` đưa về 8 ký tự (`zfill`); điểm ép sang `float32`, ô không ép được số hoặc ngoài [0, 10] đổi thành NaN và được đếm; `sbd`, `ngay_thi` trống hoặc chỉ có khoảng trắng cũng tính `kieu_sai` | `nap` giữ điểm dạng chuỗi để còn dấu vết ô sai. Trên dữ liệu thật mọi `sbd` đủ 8 ký tự và mọi ô điểm đều là số hợp lệ |
| Thiếu cả Toán lẫn Ngữ văn (`gia_tri_thieu`, đếm theo dòng). **Số lượng:** 5.091 dòng (2023: 4.615; 2024: 91; 2025 CT2006: 150; 2025 CT2018: 163; 2026: 72) | Bỏ dòng (`xu_ly_gia_tri_thieu: bo_dong`); ô điểm chỉ có khoảng trắng coi là trống | Không tính được điểm môn chung. Dòng thiếu một trong hai môn vẫn giữ để phân tích cơ cấu chọn môn |
| Bản ghi trùng (`ban_ghi_trung`, đếm theo dòng). **Số lượng:** 0 | Khóa `[nam_thi, sbd]`, giữ bản ghi đầu, không xét dòng `sbd` NaN | SBD có thể lặp lại giữa các năm; `duplicated()` coi NaN bằng nhau nên sẽ xóa nhầm |
| Danh mục chưa chuẩn (`danh_muc_chuan_hoa`, đếm theo dòng). **Số lượng:** 0 | `strip` + `upper` cho `ma_mon_ngoai_ngu` (N1..N7), `he_chuong_trinh`, `ma_vung_6`; giá trị ngoài danh mục đổi thành NA kèm `logger.warning`; ép 4 cột phân loại sang `category` | Không đoán được giá trị đúng. Danh mục cố định trong YAML giữ categories giống nhau mỗi năm và giảm RAM trên 4,44 triệu dòng |

**Khuyết tật sửa ở `nap`** (không cộng vào `thong_ke_lam_sach`; số lượng lấy từ `nhat_ky.log`):

| Khuyết tật (số lượng trên dữ liệu thật) | Cách xử lý | Lý do |
| --- | --- | --- |
| Bảng GV THPT 34 tỉnh (PL.V13.03) lệch dòng khối ĐBSCL: dòng vùng ghi `..`, tổng vùng 21.515 nằm ở dòng Vĩnh Long, 3 tỉnh nhận số của tỉnh liền trên. **Số lượng:** 4 ô tỉnh được thay | Sửa trên bản sao trong bộ nhớ theo `sua_loi_nguon`: Vĩnh Long, Đồng Tháp, An Giang lấy số ghi ở dòng dưới; kiểm tổng 5 tỉnh bằng tổng vùng, lệch thì bỏ qua và để NaN | Sau khi sửa, HS/GV cả 5 tỉnh nằm trong 17,5-21,6, sát mức chung của vùng (19,73). Hiểu ngược (Cà Mau mất số) thì Cần Thơ ra 27,9 và Cà Mau 14,4, lệch bất thường |
| Số GV của Cần Thơ bị mất (nằm trong 4 ô trên). **Số lượng:** 1 ô | Suy ra theo phần dư: 21.515 - (5.213 + 4.658 + 5.158 + 2.673) = 3.813 | Đây là **số suy ra**, không phải số NSO công bố; ghi vào mục Giới hạn của báo cáo |
| Tên tỉnh NSO không đồng nhất (`Ð` U+00D0 thay `Đ`, khoảng trắng kép, `TP.Ho Chi Minh` thiếu khoảng trắng, Huế / Thừa Thiên-Huế). **Số lượng:** 39 nhãn (dân số 17, thu nhập 7, GV 63 tỉnh 8, HS 63 tỉnh 7) | Chuẩn hóa NFC, thay ký tự, gộp khoảng trắng, bí danh trong YAML (TP. Hồ Chí Minh, Huế, kiểu đặt dấu `oà`/`òa`) | Không chuẩn hóa thì 7-14 tỉnh mất số liệu khi ghép mà không báo lỗi |
| Dòng lịch sử "Hà Tây" trong tệp dân số toàn ô trống. **Số lượng:** 8 ô (2018-2025) | Loại khỏi bảng 63 tỉnh (sau lọc: 504 dòng, 0 ô NaN) | Hà Tây đã sáp nhập vào Hà Nội từ 2008 |
| Nhãn năm không thuần số ("Sơ bộ 2025"). **Số lượng:** 1 nhãn | Tách lấy năm 2025 | Cần năm dạng số để ghép với `nam_thi` |
| Mã tỉnh 2026 mất số 0 đầu (cột `Tinh` là `1`, `4`, `8`). **Số lượng:** 150.524 dòng | `zfill(2)` rồi nối thẳng vào `ma_tinh_34` | Năm 2026 cột `Tinh` đổi sang hệ 34 tỉnh; không bù số 0 thì không khớp bảng quy chiếu |
| HS/GV THPT năm 2022 không có trong NSO. **Số lượng:** 1.017.445 dòng kỳ 2023 để NaN | Để NaN kèm `logger.warning`, không nội suy | HS/GV dùng mốc 30/9 năm N-1; kỳ 2023 không đưa vào chỉ số tương quan HS/GV |

**Trường hợp để trống hợp lệ, không tính khuyết tật:**

- Ngoại ngữ bỏ trống: từ 2025 là môn tự chọn (68,5% thí sinh 2025 và 71,5% thí sinh 2026 không thi);
  `ma_mon_ngoai_ngu` và `diem_ngoai_ngu` giữ NA.
- Môn không thuộc chương trình của thí sinh: `diem_gdcd` với CT2018; `diem_gdkt_pl`, `diem_tin_hoc`
  và 2 cột Công nghệ với CT2006 (`nap` gán `pd.NA`).
- Ô danh mục trống hoặc chỉ có khoảng trắng là NA hợp lệ, không cộng vào `danh_muc_chuan_hoa`.

**Khuyết tật thật:** thiếu (5.091 dòng thiếu cả Toán lẫn
Ngữ văn; ô GV Cần Thơ, HS/GV 2022), sai kiểu/định dạng (150.524 mã tỉnh 2026 mất số 0, 1 nhãn năm
"Sơ bộ"), danh mục lệch (39 nhãn tên tỉnh NSO). Bản ghi trùng trên dữ liệu thật bằng 0 và được ghi
đúng 0, không tự cài lỗi vào dữ liệu.

## Ket qua chinh

Số liệu được sinh trực tiếp từ `python chay.py --giai-doan tat-ca` và khớp 100% với `ket_qua/tom_tat.json`, `ket_qua/bang/b1..b4.csv` và `ket_qua/hinh/h1..h4.png`:

- **Quy mô dữ liệu:** `4,445,754` dòng thô (`so_dong_tho`) -> `4,440,663` dòng sạch (`so_dong_sach`), loại `5,091` dòng thiếu cả Toán lẫn Ngữ văn (`gia_tri_thieu: 5091`, `ban_ghi_trung: 0`, `kieu_sai: 0`, `danh_muc_chuan_hoa: 0`).
- **Nhóm 1 — Khoảng cách điểm môn chung (Toán, Ngữ văn) giữa Q4 và Q1:**
  - `gap_diem_chung_q4_q1_truoc_2018`: **`0.8554`** điểm (2023-2024)
  - `gap_diem_chung_q4_q1_sau_2018`: **`0.7946`** điểm (2025-2026, hệ CT2018)
  - `delta_gap_diem_chung`: **`-0.0608`** điểm (thu hẹp nhẹ sau CT2018)
  - `toc_do_thay_doi_gap_diem_moi_nam`: **`-0.0308`** điểm/năm
- **Nhóm 2 — Độ phân tán nội bộ sau CT2018 (2025-2026):**
  - `khoang_p90_p10_diem_chung_sau_2018`: **`3.5000`** điểm
  - `iqr_diem_ngoai_ngu_tu_chon_sau_2018`: **`2.2500`** điểm
- **Nhóm 3 — Cơ cấu chọn môn & mức độ đa dạng (Q4 - Q1 trong giai đoạn sau CT2018):**
  - `chenh_lech_ty_le_chon_ngoai_ngu_q4_q1`: **`+0.2015`** (`+20.15` điểm %)
  - `chenh_lech_ty_le_chon_khtn_q4_q1`: **`+0.1017`** (`+10.17` điểm %)
  - `chenh_lech_ty_le_chon_khxh_q4_q1`: **`-0.1477`** (`-14.77` điểm %)
  - `chenh_lech_ty_le_chon_tin_cn_q4_q1`: **`-0.0340`** (`-3.40` điểm %)
  - `chi_so_da_dang_chon_mon_q4`: **`0.8338`** | `chi_so_da_dang_chon_mon_q1`: **`0.8219`** ($D_p = 1 - \text{HHI}$ trên 9 môn tự chọn)
  - *Lưu ý:* Trước 2025 thí sinh chọn một bài tổ hợp (KHTN/KHXH gần như loại trừ nhau), còn từ 2025 chọn 2 môn bất kỳ nên không so mức tỷ lệ tuyệt đối giữa hai giai đoạn; chỉ số chính là chênh lệch Q4 - Q1 trong cùng quy chế.
- **Nhóm 4 — Vùng nghèo đa chiều & tương quan kinh tế - giáo dục:**
  - `chenh_lech_diem_vung_ngheo_thap_cao`: **`0.7872`** điểm (vùng nghèo thấp nhất trừ vùng nghèo cao nhất)
  - `tuong_quan_thu_nhap_diem_truoc_2018`: **`0.6375`** | `tuong_quan_thu_nhap_diem_sau_2018`: **`0.6655`**
  - `tuong_quan_hs_gv_diem_truoc_2018`: **`0.3935`** | `tuong_quan_hs_gv_diem_sau_2018`: **`0.3765`**
  - `do_doc_thu_nhap_diem_truoc_2018`: **`0.2004`** điểm/(triệu đ/tháng) | `do_doc_thu_nhap_diem_sau_2018`: **`0.1872`** điểm/(triệu đ/tháng)

## Moi truong

- **Hệ điều hành:** `macOS 27.2.1` (`arm64`)
- **Phiên bản Python:** `Python 3.14.3` (môi trường ảo `.venv`, phụ thuộc ghim `==` trong `requirements.txt`)
- **Kiểm thử offline (`pytest -q`):** `76 passed` (không đọc `data/`, không cần mạng)
- **Hiệu năng chạy toàn chương trình thật (`python chay.py --giai-doan tat-ca` trên `4,445,754` dòng):**
  - Thời gian xử lý ghi trong `ket_qua/tom_tat.json`: **`30.270` giây** (`nap`: `7.91s`, `lam-sach`: `11.17s`, `phan-tich`: `5.32s`, `bieu-do`: `5.85s`)
  - Thời gian đồng hồ đo bằng `/usr/bin/time -l`: **`29.70` giây** (đạt mục tiêu `< 90s` và yêu cầu `< 5 phút`)
  - RAM tối đa (`maximum resident set size` từ `/usr/bin/time -l`): **`3,336,437,760` bytes** (~`3.11 GiB`)
