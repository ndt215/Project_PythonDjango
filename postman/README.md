# Postman — Măm Măm Food Review

Thư mục này chứa bộ request Postman để test các luồng chính của dự án, dùng khi demo/quay video.

## 1. File trong thư mục

| File | Mục đích |
| --- | --- |
| `MamMam.postman_collection.json` | Bộ request chia theo 9 nhóm chức năng |
| `MamMam.postman_environment.json` | Biến môi trường: `baseUrl`, token, ID bản ghi |

## 2. Import vào Postman

1. Mở Postman → **Import**.
2. Chọn cả 2 file:
   - `postman/MamMam.postman_collection.json`
   - `postman/MamMam.postman_environment.json`
3. Góc phải trên chọn environment **Măm Măm - Local**.

## 3. Cấu hình trước khi chạy

### 3.1. Chạy server

```bash
python manage.py migrate
python manage.py runserver
```

### 3.2. Sửa tài khoản admin

Mở environment **Măm Măm - Local**, sửa:

| Biến | Giá trị |
| --- | --- |
| `adminUsername` | username superuser của bạn |
| `adminPassword` | mật khẩu superuser |
| `memberPassword` | mật khẩu cho thành viên test (mặc định `matkhau123`) |
| `baseUrl` | `http://127.0.0.1:8000` |

> Tài khoản admin phải được tạo bằng `python manage.py createsuperuser`.

### 3.3. Chạy request đăng ký trước

Mở folder **01 - Xác thực** → chạy request **01. Đăng ký thành viên mới**.

Request này tự sinh username mới theo timestamp, nên chạy lại nhiều lần vẫn không bị trùng.

Sau đó chạy:

- `02. Đăng nhập thành viên` → lưu `token`.
- `04. Đăng nhập admin` → lưu `adminToken`.

## 4. Thứ tự chạy

Chạy lần lượt từ folder **01** đến **09**:

| Folder | Nội dung |
| --- | --- |
| 01 - Xác thực | Đăng ký, đăng nhập thành viên/admin, hồ sơ |
| 02 - Nhà hàng & thẻ món ăn | Tạo thẻ, tạo nhà hàng, kiểm tra trùng tên |
| 03 - Bài review | Tạo bài với quán cũ/quán mới, admin duyệt, sửa bài |
| 04 - Chấm điểm & bình luận | Chấm điểm, chống chấm trùng, bình luận |
| 05 - Hình ảnh | Upload ảnh, xem ảnh theo bài |
| 06 - Tương tác | Thích bài, lưu quán, theo dõi |
| 07 - Báo cáo | Gửi báo cáo, admin xử lý, thành viên xem báo cáo đã xử lý |
| 08 - Thống kê & kiểm tra quyền | Thống kê admin, test 403 |
| 09 - Đăng xuất | Đăng xuất, kiểm tra token cũ bị từ chối |

Có thể bấm **Run collection** để chạy toàn bộ, nhưng lưu ý request upload ảnh cần chọn file thủ công.

## 5. Upload ảnh

Folder **05 - Hình ảnh** → request **Upload ảnh cho bài review**:

1. Mở request.
2. Tab **Body** → `form-data`.
3. Ở field `hinh_anh`, bấm **Select Files** và chọn một ảnh JPG/PNG.
4. Bấm **Send**.

Nếu chạy Collection Runner, request này sẽ lỗi nếu chưa chọn file. Có thể bỏ qua request này khi chạy hàng loạt, rồi gửi thủ công.

## 6. Biến được tự lưu

Sau mỗi request, các biến sau được tự động cập nhật:

| Biến | Được lưu từ |
| --- | --- |
| `token` | Đăng ký/đăng nhập thành viên |
| `adminToken`, `admin_id` | Đăng nhập admin |
| `nguoi_dung_id` | Hồ sơ/đăng nhập |
| `nha_hang_id` | Danh sách hoặc tạo nhà hàng |
| `quan_ten` | Tạo nhà hàng (để test trùng) |
| `the_id`, `the_ten` | Tạo thẻ món ăn |
| `bai_review_id` | Tạo bài review |
| `bai_review_moi_id` | Tạo bài + quán mới |
| `cham_diem_id` | Chấm điểm |
| `binh_luan_id` | Bình luận |
| `hinh_anh_id` | Upload ảnh |
| `luot_thich_id` | Thích bài |
| `quan_yeu_thich_id` | Lưu quán |
| `theo_doi_id` | Theo dõi |
| `bao_cao_id` | Gửi báo cáo |

Không cần copy token thủ công.

## 7. Kết quả mong đợi

Toàn bộ request chính đều pass test trong tab **Test Results**:

- Đăng ký/đăng nhập: `200/201`.
- Tạo thẻ/nhà hàng/bài review: `201`.
- Trùng tên nhà hàng/thẻ: `400`.
- Chấm điểm trùng: `400`.
- Thành viên tạo nhà hàng/xem người dùng/duyệt bài: `403`.
- Báo cáo chưa xử lý: thành viên nhận `404`.
- Admin chuyển `da_xu_ly` → thành viên xem được `200`.
- Đăng xuất xong gọi hồ sơ: `401`.

## 8. Lỗi thường gặp

| Lỗi | Cách xử lý |
| --- | --- |
| `{{token}}` rỗng | Chạy request đăng ký/đăng nhập trước |
| `401` khi gọi API | Chọn đúng environment, chạy lại login |
| `403` khi admin duyệt | `adminToken` sai hoặc tài khoản không phải admin |
| `400` khi tạo thẻ/nhà hàng | Có thể trùng tên; đổi tên hoặc xóa dữ liệu cũ |
| Upload ảnh lỗi | Chưa chọn file ở field `hinh_anh` |
| `nha_hang_id` rỗng | Chạy request tạo nhà hàng admin trước |
| Collection chạy lại bị lỗi đăng ký | Request đăng ký tự sinh username mới; kiểm tra pre-request script còn không |

## 9. Chạy bằng Newman (tùy chọn)

Nếu muốn chạy tự động toàn bộ collection:

```bash
npm install -g newman

newman run postman/MamMam.postman_collection.json \
  -e postman/MamMam.postman_environment.json
```

Lưu ý: request upload ảnh sẽ lỗi nếu chưa cấu hình file, nên có thể dùng `--folder` để chạy từng nhóm.
