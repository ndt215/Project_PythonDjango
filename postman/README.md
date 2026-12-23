# Postman — Măm Măm Food Review

> Cập nhật 23/12/2026: xóa 4 request nhà hàng cũ ở folder 08 (đã có ở folder 02) và đánh số lại folder 08.
> Collection hiện còn **149 request, 214 test block, 252 assertion**; các request còn lại giữ nguyên nội dung đã PASS trước đó (xem mục 9).

Thư mục này chứa bộ request Postman để test toàn bộ API của dự án, dùng để demo/quay video hoặc kiểm thử thủ công.

## 1. File trong thư mục

| File | Mục đích |
| --- | --- |
| `MamMam.postman_collection.json` | Bộ request chia theo **10 folder** (149 request, gồm cả folder 09 mới) |
| `MamMam.postman_environment.json` | Biến môi trường: `baseUrl`, token, ID bản ghi (29 biến) |

## 2. Có gì mới so với bản cũ (21/12/2026)

### 2.1. Quyền xem dữ liệu mới

| Bảng / endpoint | Khách (chưa login) | Thành viên | Admin |
| --- | --- | --- | --- |
| `/api/luot-thich/` | `401` | Chỉ thấy lượt thích **của mình** + lượt thích **trên bài review của mình** | Tất cả |
| `/api/quan-yeu-thich/` | `401` | Chỉ thấy bookmark **của mình** | Tất cả |
| `/api/theo-doi/` | `401` | Chỉ thấy quan hệ mình **theo dõi** hoặc **được theo dõi** | Tất cả |
| `/api/cham-diem/`, `/api/binh-luan/`, `/api/hinh-anh/` | Chỉ dữ liệu thuộc bài `da_dang` | Dữ liệu bài `da_dang` + dữ liệu bài **của chính mình** (kể cả `cho_duyet`, `an`) | Tất cả |

- Với 3 bảng chấm điểm / bình luận / hình ảnh: dữ liệu của bài không được xem thì **danh sách (kể cả `?bai_review=...`) trả về rỗng**, còn **chi tiết trả `404`**.
- Lượt thích vẫn là dữ liệu riêng tư **kể cả khi bài review đã đăng công khai**.

### 2.2. Các kiểm tra mới được thêm vào collection

- Folder 09 mới: **A. Lượt thích, quán yêu thích, theo dõi** và **B. Dữ liệu liên quan bài review khi ẩn / chờ duyệt**.
- Thêm thành viên thứ hai **B** (`token_b`) để kiểm tra thành viên khác không xem được dữ liệu riêng tư của A.
- Thêm test `TheMonAn`: người tạo thẻ sửa được `200`; người tạo xóa thẻ vẫn nhận `403`; admin sửa được `200`. Kiểm tra thêm `nguoi_dung` của thẻ/nhà hàng được gán đúng người gửi.
- Thêm test chống trùng: thích trùng `400`, lưu quán trùng `400`, theo dõi trùng `400`, tự theo dõi chính mình `400`.
- Thêm test: thành viên B không sửa được bài của A (`403`), thành viên không đổi trạng thái bài (`403`), khách không gửi báo cáo (`401`), B không xem báo cáo của A (`404`).
- Thêm test bài chờ duyệt ẩn với khách/B (`404`), nhưng tác giả/admin vẫn xem được (`200`).
- **Folder 02:** bỏ request admin tạo nhà hàng; thành viên A tạo nhà hàng (`201`), người đăng sửa (`200`), thành viên khác sửa (`403`), người đăng xóa (`403`), tạo trùng tên (`400`).
- **Folder 06:** A theo dõi thành viên B (`201`) thay vì theo dõi admin; theo dõi lại B bị chặn (`400`).

### 2.3. Phân quyền nhà hàng / thẻ món ăn theo chủ sở hữu (mới 21/12/2026)

Model `NhaHang` và `TheMonAn` có thêm field `nguoi_dung` (người đăng / người tạo). Server tự gán field này khi tạo, client không gửi lên được (read-only).

| Hành động | Thành viên thường | Người đăng / người tạo | Admin |
| --- | --- | --- | --- |
| `POST /api/nha-hang/` | `201`, thành người đăng quán | — | `201` |
| `PATCH` / `PUT /api/nha-hang/{id}/` | `403` với quán của người khác | `200` với quán của mình | `200` với mọi quán |
| `DELETE /api/nha-hang/{id}/` | `403` | `403` | `204` |
| `POST /api/the-mon-an/` | `201`, thành người tạo thẻ | — | `201` |
| `PATCH` / `PUT /api/the-mon-an/{id}/` | `403` với thẻ của người khác | `200` với thẻ của mình | `200` với mọi thẻ |
| `DELETE /api/the-mon-an/{id}/` | `403` | `403` | `204` |

- Quán tạo kèm bài review qua `nha_hang_moi` cũng lấy người viết bài làm `nguoi_dung`.
- `nguoi_dung` là khóa ngoại bắt buộc (không null), dùng `PROTECT`: khi xóa người dùng (qua API hoặc Django Admin), quán/thẻ do họ đăng không bị xóa mà được chuyển quyền sở hữu cho admin đang xóa.
- Admin (`superuser`, `staff` hoặc `vai_tro = "quan_tri_vien"`) toàn quyền với mọi nhà hàng/thẻ.
- Vì hành vi sửa đã đổi từ `403` sang `200` cho người đăng, **collection hoặc environment cũ trong Postman phải được import lại** theo bản mới.

## 3. Chuẩn bị trước khi test

### 3.1. Chạy server

```bash
python manage.py migrate
python manage.py runserver
```

Nếu lệnh `python` không nhận trên máy bạn, dùng trình thông dịch đã cài, ví dụ:

```powershell
& "C:\Users\ACER\AppData\Local\Programs\Python\Python314\python.exe" manage.py runserver
```

Kiểm tra server sống bằng cách mở `http://127.0.0.1:8000/api/` — phải thấy JSON danh sách endpoint.

### 3.2. Tài khoản admin trong Environment

Mở file `MamMam.postman_environment.json` (hoặc sửa trong Postman) và cập nhật:

| Biến | Giá trị |
| --- | --- |
| `baseUrl` | `http://127.0.0.1:8000` |
| `adminUsername` | username tài khoản quản trị trong DB của bạn |
| `adminPassword` | mật khẩu tài khoản quản trị |
| `memberPassword` | mật khẩu cho thành viên test (mặc định `matkhau123`) |

> DB local hiện tại có superuser username **`AdminTest`** (không phải `admin`). Hãy sửa `adminUsername` = `AdminTest` và `adminPassword` = mật khẩu thật của tài khoản này. Collection không tự tạo admin.
>
> ⚠️ Kiểm tra ngày 21/12/2026: tài khoản `AdminTest` trong DB local **không dùng mật khẩu `matkhau123`** (giá trị mặc định trong environment). Nếu request đăng nhập admin trả `400`, hãy đặt lại mật khẩu rồi nhập mật khẩu mới vào `adminPassword` trong environment:
>
> ```powershell
> & "C:\Users\ACER\PycharmProjects\PythonProject\.venv\Scripts\python.exe" manage.py changepassword AdminTest
> ```
>
> Nếu chưa có admin: `python manage.py createsuperuser`.

## 4. Import vào Postman app

1. Mở Postman → bấm **Import** (hoặc `Ctrl+O`).
2. Chọn **Files**, trọn cả 2 file:
   - `postman/MamMam.postman_collection.json`
   - `postman/MamMam.postman_environment.json`
3. Bấm **Import**.
4. Ở góc phải trên cùng, chọn environment **Măm Măm - Local** (nếu đang là *No Environment* thì request sẽ không có `baseUrl`/token).
5. Bấm biểu tượng con mắt cạnh environment → **Edit** → sửa `adminUsername`/`adminPassword` như mục 3.2 → **Save**.

Sau khi import, collection tên **“Măm Măm Food Review - Main Flows + Quyền xem 2026-12-20”** gồm 10 folder.

> Không cần copy token thủ công. Các request có sẵn script tự lưu `token`, `adminToken`, `token_b`, các ID... vào environment sau mỗi lần Send.

## 5. Cách chạy

### 5.1. Cách khuyên dùng: chạy thủ công từng folder theo thứ tự 01 → 10

1. Mở rộng folder, click request cần chạy.
2. Kiểm tra đúng environment **Măm Măm - Local** ở góc phải.
3. Bấm **Send**.
4. Xem kết quả ở tab **Test Results** (Postman bản mới) hoặc **Tests** (bản cũ) ở khung response bên dưới: dòng xanh = PASS, đỏ = FAIL. Mã HTTP nằm ở góc phải khung response.
5. Chạy lần lượt các request trong folder, rồi sang folder kế tiếp. **Không bỏ qua folder 01 → 08** vì folder 09 dùng lại dữ liệu/token đã tạo.

Có thể chạy nhanh cả folder: chuột phải folder → **Run folder** → chọn environment → **Run**. Lưu ý folder 05 và 09.B có request upload ảnh cần chọn file thủ công (xem mục 6).

### 5.2. Thứ tự và nội dung 10 folder

| Folder | Số request | Nội dung / kết quả chính |
| --- | --- | --- |
| **01 - Xác thực** | 9 | Tạo thành viên A (username tự sinh), đăng nhập A, hồ sơ, đăng nhập admin, tạo thành viên B, đăng nhập B; kiểm tra sai mật khẩu `400`, khách xem hồ sơ `401`, mật khẩu nhập lại không khớp `400` |
| **02 - Nhà hàng & thẻ món ăn** | 13 | Thành viên tạo thẻ `201`; trùng tên `400`; người tạo sửa thẻ `200`; người tạo xóa thẻ `403`; admin sửa thẻ `200`; danh sách nhà hàng công khai; **thành viên A tạo nhà hàng `201`**, trùng tên `400`, người đăng sửa `200`, thành viên khác sửa `403`, người đăng xóa `403`; tìm kiếm và lọc `loai_am_thuc` |
| **03 - Bài review** | 13 | Tạo bài với quán có sẵn / quán mới `201`; bài chờ duyệt: khách & B `404`, A & admin `200`; thiếu nhà hàng `400`; gửi cả `nha_hang` và `nha_hang_moi` `400`; admin duyệt `200`; chủ bài sửa khi đã duyệt `200`; admin đổi trạng thái `200` |
| **04 - Chấm điểm & bình luận** | 5 | Chấm điểm `201`, chấm trùng `400`, danh sách điểm; bình luận `201`, danh sách bình luận |
| **05 - Hình ảnh** | 2 | Upload ảnh `201` (**chọn file thủ công**), danh sách ảnh theo bài |
| **06 - Tương tác** | 8 | A thích bài, lưu quán, **theo dõi thành viên B** `201`; B thích bài của A `201`; thích trùng / lưu trùng / theo dõi trùng (B) / tự theo dõi đều `400` |
| **07 - Báo cáo** | 10 | A gửi báo cáo `201`, chưa xử lý thì A không thấy `404`; admin xem `200` và chuyển `da_xu_ly`; A thấy báo cáo đã xử lý `200`; B không thấy báo cáo của A `404`; A sửa báo cáo `403`; khách gửi báo cáo `401` |
| **08 - Thống kê & kiểm tra quyền** | 7 | Admin xem tổng quan `200`; thành viên xem người dùng/tổng quan `403`, admin xem người dùng `200`; B sửa bài A `403`; thành viên duyệt bài/đổi trạng thái `403` |
| **09 - Quyền xem dữ liệu (mới 2026-12-20)** | 80 (2 subfolder) | **A.** Lượt thích, quán yêu thích, theo dõi (21 request). **B.** Ẩn / chờ duyệt bài review đã có dữ liệu (59 request). Chi tiết ở mục 7 |
| **10 - Đăng xuất** | 2 | A đăng xuất `200`; gọi hồ sơ bằng token cũ `401` |

> Folder 09 **phải chạy trước folder 10**. Folder 10 xóa token A; nếu đã bấm đăng xuất mà muốn test tiếp thì chạy lại folder 01 (tạo user mới) hoặc đăng nhập lại.

## 6. Upload ảnh (bắt buộc chọn file cho folder 05)

1. Mở folder **05 - Hình ảnh** → request **01. Upload ảnh cho bài review (chọn file)**.
2. Tab **Body** → chọn `form-data` (đã cấu hình sẵn các field).
3. Ở dòng field **`hinh_anh`** (kiểu File) → click **Select Files** → chọn một ảnh **JPG/PNG** bất kỳ trên máy.
4. Bấm **Send** → mong đợi `201`; test tự lưu `hinh_anh_id`.
5. Folder 09.B dùng lại `hinh_anh_id` này để test ảnh của bài ẩn/chờ duyệt.

Nếu bỏ qua upload: request upload sẽ FAIL (do chưa có file) và các test liên quan ảnh ở folder 09.B sẽ tự hiện **“Bỏ qua kiểm tra ảnh…”** (PASS) thay vì FAIL. Các test còn lại vẫn chạy bình thường.

> Pre-request của request upload có lệnh xóa `hinh_anh_id` cũ trước khi upload, tránh dùng nhầm ID của lần chạy trước.

## 7. Chi tiết folder 09 — Quyền xem dữ liệu (mới)

Chạy sau folder 01 → 08, trước folder 10. Gồm 2 subfolder:

### A. Lượt thích, quán yêu thích, theo dõi (request 01–21)

| Nhóm | Các request và kỳ vọng |
| --- | --- |
| Lượt thích (01–06) | 01 khách `401`; 02 B chỉ thấy lượt thích do B tạo (có `luot_thich_b_id`, **không** có `luot_thich_id` của A); 03 B xem chi tiết lượt thích của A `404`; 04 A (tác giả bài) thấy cả lượt thích của A và của B trên bài mình `200`; 05 admin thấy tất cả `200`; 06 B xóa lượt thích của A bị chặn (`403` hoặc `404`) |
| Quán yêu thích (07–12) | 07 khách `401`; 08 B thấy danh sách rỗng (`count = 0`); 09 B xem chi tiết bookmark của A `404`; 10 A chỉ thấy bookmark của mình (`quan_yeu_thich_id`) `200`; 11 admin thấy bookmark của A `200`; 12 B xóa bookmark của A bị chặn (`403`/`404`) |
| Theo dõi (13–21) | 13 khách `401`; 14 B thấy đúng quan hệ **A→B đã tạo ở folder 06** (`count = 1`, `theo_doi_b_id`); **15 A theo dõi admin** `201` (lưu `theo_doi_id`); 16 B thấy đúng quan hệ A→B (`count = 1`), không thấy A→admin; 17 B xem chi tiết A→admin `404`; 18 B xem chi tiết A→B `200`; 19 A thấy cả A→admin và A→B `200`; 20 admin thấy tất cả `200`; 21 B xóa quan hệ A→admin bị chặn (`403`/`404`) |

### B. Dữ liệu liên quan bài review khi ẩn / chờ duyệt (request 01–59)

Kịch bản dùng lại bài **`bai_review_id`** đã được duyệt ở folder 03 (đã có sẵn điểm `cham_diem_id`, bình luận `binh_luan_id`, ảnh `hinh_anh_id`, lượt thích):

| Giai đoạn | Request | Kỳ vọng |
| --- | --- | --- |
| 1. Bài đang `da_dang` (mốc so sánh) | 01–07 | Khách xem bài `200`; B xem điểm/bình luận/ảnh `200`, thấy `cham_diem_id`, `binh_luan_id`, `hinh_anh_id`; B xem chi tiết từng bản ghi `200` |
| 2. Admin ẩn bài (`an`) | 08–30 | 08 PATCH `trang-thai = an` → `200`; 09–10 khách/B xem bài `404`; 11–12 A (tác giả) và admin vẫn xem bài `200`; 13–18 danh sách điểm/bình luận/ảnh của khách và B **rỗng**; 19–24 A và admin vẫn thấy đủ; 25–27 B xem chi tiết điểm/bình luận/ảnh `404`; 28–30 A xem chi tiết `200` |
| 3. Admin chuyển `cho_duyet` | 31–50 | 31 PATCH `trang-thai = cho_duyet` → `200`; 32–33 khách/B xem bài `404`; 34–35 A sửa/xóa bài chờ duyệt `403`; 36–38 B chấm điểm/bình luận/thích bài chờ duyệt `403`; 39–42 danh sách của khách/B rỗng; 43–45 A vẫn thấy; 46–48 B xem chi tiết `404`; 49–50 admin vẫn thấy |
| 4. Admin đăng lại (`da_dang`) | 51–59 | 51 PATCH về `da_dang` → `200`; 52–55 khách/B xem lại bài, điểm, bình luận, ảnh `200`; 56–58 B xem chi tiết từng bản ghi `200`; 59 B **vẫn chỉ thấy lượt thích của mình**, không thấy lượt thích của A (lượt thích luôn riêng tư) |

> Các request 04, 07, 15, 21, 24, 27, 30, 42, 45, 48, 55, 58… có kiểm tra ảnh sẽ tự bỏ qua nếu bạn chưa upload ảnh ở folder 05.

## 8. Biến được tự lưu

| Biến | Được lưu từ |
| --- | --- |
| `token`, `nguoi_dung_id` | Đăng ký/đăng nhập thành viên A |
| `memberUsername` | Pre-request đăng ký A (tự sinh theo timestamp) |
| `adminToken`, `admin_id` | Đăng nhập admin |
| `token_b`, `memberBUsername`, `nguoi_dung_b_id` | Đăng ký/đăng nhập thành viên B |
| `nha_hang_id`, `quan_ten` | Danh sách / thành viên tạo nhà hàng ở folder 02 |
| `the_id`, `the_ten` | Tạo/sửa thẻ món ăn |
| `bai_review_id` | Tạo bài review với quán có sẵn |
| `bai_review_moi_id` | Tạo bài review với quán mới |
| `cham_diem_id`, `binh_luan_id`, `hinh_anh_id` | Chấm điểm, bình luận, upload ảnh |
| `luot_thich_id`, `luot_thich_b_id` | A thích bài, B thích bài của A |
| `quan_yeu_thich_id` | A lưu quán |
| `theo_doi_b_id` | A theo dõi B ở folder 06 |
| `theo_doi_id` | A theo dõi admin ở folder 09.A request 15 |
| `bao_cao_id` | A gửi báo cáo |

Không cần copy token thủ công. Nếu muốn chạy lại từ đầu sạch sẽ, nên tạo lại environment (hoặc xóa giá trị các biến ID/token) rồi chạy lại 01 → 10; username thành viên luôn tự sinh mới nên không bị trùng.

## 9. Kết quả mong đợi

- Trước khi xóa 4 request trùng ở folder 08, toàn bộ **153 request**, **218/218 test block** và **258 assertion** (`pm.expect` + kiểm tra status) đều PASS khi chạy đủ 01 → 10 và có upload ảnh ở folder 05 (kiểm tra ngày 22/12/2026 trên DB tạm, admin `AdminTest` / `matkhau123`). Sau khi xóa còn **149 request**, **214 test block** và **252 assertion**; nội dung các request còn lại không thay đổi.
- Mã trạng thái chính:
  - Đăng ký/đăng nhập thành công `200/201`; hồ sơ/đăng nhập sai/khách hồ sơ: `200`, `400`, `401`.
  - Tạo thẻ/nhà hàng (thành viên hoặc admin)/bài review/chấm điểm/bình luận/ảnh/tương tác/báo cáo: `201`.
  - Trùng tên thẻ/nhà hàng, chấm trùng, thích trùng, lưu trùng, theo dõi trùng, tự theo dõi: `400`.
  - Thiếu/sai dữ liệu bài review (thiếu nhà hàng, gửi cả hai, sửa chưa duyệt...): `400/403`.
  - Nhà hàng/thẻ: người đăng sửa được quán/thẻ của mình → `200`; thành viên khác sửa → `403`; người đăng xóa → `403`; admin sửa/xóa mọi quán/thẻ → `200/204`.
  - Không có quyền: `403`; không có token: `401`; không thấy dữ liệu: `404`.
  - **Mới:** khách GET `luot-thich`, `quan-yeu-thich`, `theo-doi` → `401`; thành viên khác xem dữ liệu riêng tư/bài ẩn/chờ duyệt → danh sách rỗng hoặc `404`; admin/tác giả vẫn thấy.
  - Đăng xuất xong gọi hồ sơ → `401`.
- Nếu bỏ qua upload ảnh: request upload FAIL, các assertion ảnh ở folder 09 được bỏ qua; phần còn lại vẫn PASS.

## 10. Lỗi thường gặp và cách xử lý

| Lỗi | Cách xử lý |
| --- | --- |
| `Could not send request` / `ECONNREFUSED` ở mọi request | Server Django chưa chạy hoặc không nghe cổng `8000`. Chạy `python manage.py runserver` (dùng đúng venv) rồi kiểm tra `http://127.0.0.1:8000/api/` |
| `{{token}}` rỗng / `401` ở nhiều request | Chưa chọn environment **Măm Măm - Local**, hoặc chưa chạy folder 01. Chạy lại 01 → 03 rồi thử tiếp |
| Request 02.03 hoặc 08.03 nhận `200` nhưng test vẫn mong đợi `403` | Collection trong Postman còn là bản cũ. Import lại `MamMam.postman_collection.json` mới: người đăng sửa quán/thẻ của mình là `200` (xem 2.3) |
| `403` khi admin duyệt / admin sửa | `adminToken` sai hoặc tài khoản không phải admin. Kiểm tra `adminUsername`/`adminPassword` trong environment |
| `400` khi đăng nhập admin (folder 01 request 04) | Sai username/password admin. DB hiện tại có username **`AdminTest`** và mật khẩu không phải `matkhau123`; đặt lại bằng `manage.py changepassword AdminTest` rồi sửa `adminPassword` trong environment |
| `400` khi tạo thẻ/nhà hàng/bài review | Có thể trùng tên dữ liệu cũ; chạy lại folder 01 để có timestamp mới, hoặc kiểm tra dữ liệu cũ trong DB |
| `404` ở mọi request | Sai `baseUrl` (phải `http://127.0.0.1:8000`, không có dấu `/` cuối) hoặc chưa bật `runserver` |
| `500 APPEND_SLASH` khi dùng Newman | Bản collection cũ thiếu dấu `/` cuối trong `path`; bản mới đã thêm phần tử rỗng cuối `path` cho mọi URL nên chạy được cả Postman và Newman |
| Upload ảnh lỗi / `nhieu` test ảnh bị bỏ qua | Chưa chọn file ở field `hinh_anh` (folder 05, request 01). Chọn ảnh JPG/PNG rồi Send lại |
| `nha_hang_id` rỗng | Chạy lại folder 02 request 07 (thành viên tạo nhà hàng `POST /api/nha-hang/`) |
| Folder 09 báo `count` lệch / variable undefined | Phải chạy liền mạch 01 → 09 trong cùng một lần (environment còn giữ token/ID). Chạy lại từ folder 01 nếu đã bấm Đăng xuất ở folder 10 |
| Chạy lại cụm bị lỗi trùng tên | Các request dùng `{{$timestamp}}` nên tên mới mỗi giây; đợi 1 giây hoặc chạy lại từ folder 01 |
| Newman báo `Identifier 'data' has already been declared` | Lỗi tương thích Newman + Node 24 với script `const`. Collection mới đã bọc script trong IIFE nên chạy được trên Newman 6.2.3 + Node 24 |

## 11. Chạy tự động (tùy chọn)

Cài Newman và chạy từng folder (folder 05 upload cần cấu hình file thủ công nên nếu chạy toàn bộ, hãy chọn file trong `form-data` của collection hoặc chấp nhận upload FAIL và các test ảnh tự bỏ qua):

```bash
npm install -g newman

newman run postman/MamMam.postman_collection.json \
  -e postman/MamMam.postman_environment.json
```

Hoặc chạy theo folder (ví dụ folder 09 sau khi đã chạy 01 → 08):

```bash
newman run postman/MamMam.postman_collection.json \
  -e postman/MamMam.postman_environment.json \
  --folder "09 - Quyền xem dữ liệu (mới 2026-12-20)"
```

## 12. Ghi chú cho người bảo trì collection

- Mọi script test được bọc trong `(function () { ... })();` để vừa chạy Postman app vừa chạy Newman (tránh lỗi trùng `const data` của sandbox cũ trên Node 24).
- Mọi URL kết thúc bằng `/` đều có phần tử `""` ở cuối mảng `path` để Newman gửi đúng dấu `/` cuối (Django `APPEND_SLASH`).
- Request upload ảnh dùng `form-data` field `hinh_anh` kiểu `file`; `src: []` để Postman app cho chọn file thủ công. Khi chạy Newman, cần đặt đường dẫn file cho field này trong bản collection dùng để chạy.
