# TÀI LIỆU API — Măm Măm Food Review

> Tài liệu này liệt kê toàn bộ API hiện có của dự án để nhóm phân công công việc.
> Cập nhật lần cuối: 13/12/2026.

---

## 1. Thông tin chung

| Nội dung | Giá trị |
| --- | --- |
| Base URL khi phát triển | `http://127.0.0.1:8000` |
| Tiền tố API | `/api/` |
| Định dạng dữ liệu | JSON (`application/json`) |
| Upload ảnh | `multipart/form-data` |
| Phân trang mặc định | 10 bản ghi/trang |
| Xác thực | Token (API test bằng Postman) |
| Header xác thực | `Authorization: Token <token>` |
| Trang quản trị | `/admin/` |
| Trang gốc API | `/api/` (JSON) |
| Đăng xuất API | `POST /api/dang-xuat/` (xóa token) |
| Đăng xuất Admin | `/admin/logout/` (session Django) |

### 1.1. Ba nhóm người dùng

| Nhóm | Cách xác định | Quyền chính |
| --- | --- | --- |
| **Khách** | Chưa đăng nhập (`AnonymousUser`) | Chỉ đọc dữ liệu công khai |
| **Thành viên** | Đã đăng nhập, `vai_tro = "thanh_vien"` | Tạo nội dung, sửa/xóa dữ liệu của mình |
| **Quản trị viên** | `is_superuser`, `is_staff` hoặc `vai_tro = "quan_tri_vien"` | Toàn quyền |

### 1.2. Mã trạng thái HTTP thường gặp

| Mã | Ý nghĩa |
| --- | --- |
| `200` | Thành công |
| `201` | Tạo mới thành công |
| `204` | Xóa thành công, không có nội dung trả về |
| `400` | Dữ liệu sai / trùng lặp |
| `401` | Chưa đăng nhập |
| `403` | Đã đăng nhập nhưng không đủ quyền |
| `404` | Không tìm thấy hoặc không được phép xem |

---

## 2. Danh sách endpoint tổng hợp

| STT | Endpoint | Chức năng | Quyền ghi |
| --- | --- | --- | --- |
| 1 | `/api/dang-ky/` | Đăng ký thành viên | Công khai |
| 2 | `/api/dang-nhap/` | Đăng nhập lấy token | Công khai |
| 3 | `/api/dang-xuat/` | Đăng xuất | Đã đăng nhập |
| 4 | `/api/ho-so/` | Xem hồ sơ cá nhân | Đã đăng nhập |
| 5 | `/api/nguoi-dung/` | Quản lý người dùng | Admin |
| 6 | `/api/nha-hang/` | Quản lý nhà hàng | Thành viên tạo; người đăng/admin sửa; admin xóa |
| 7 | `/api/the-mon-an/` | Quản lý thẻ món ăn | Thành viên tạo; người tạo/admin sửa; admin xóa |
| 8 | `/api/bai-review/` | Bài review | Thành viên tạo; chủ bài sửa/xóa khi đã duyệt; admin mọi trạng thái |
| 9 | `/api/cham-diem/` | Chấm điểm bài review | Thành viên tạo; người chấm/admin sửa/xóa |
| 10 | `/api/hinh-anh/` | Ảnh bài review | Tác giả bài/admin upload |
| 11 | `/api/binh-luan/` | Bình luận | Thành viên tạo; chủ bình luận/admin sửa/xóa |
| 12 | `/api/luot-thich/` | Lượt thích bài review | Chủ lượt thích, tác giả bài review hoặc admin được xem |
| 13 | `/api/quan-yeu-thich/` | Quán yêu thích | Chỉ chủ bookmark hoặc admin được xem |
| 14 | `/api/theo-doi/` | Theo dõi người dùng | Chỉ người liên quan hoặc admin được xem |
| 15 | `/api/bao-cao/` | Báo cáo vi phạm | Thành viên gửi; admin xử lý |
| 16 | `/api/tong-quan/` | Thống kê số bản ghi | Admin |

Mỗi endpoint dạng ViewSet (STT 5–15) có chuẩn CRUD:

```text
GET    /api/<endpoint>/           Danh sách
POST   /api/<endpoint>/           Tạo mới
GET    /api/<endpoint>/{id}/      Chi tiết
PUT    /api/<endpoint>/{id}/      Cập nhật toàn bộ
PATCH  /api/<endpoint>/{id}/      Cập nhật một phần
DELETE /api/<endpoint>/{id}/      Xóa
```

---

## 3. Chi tiết từng nhóm API

### 3.1. Xác thực — `/api/dang-ky/`, `/api/dang-nhap/`, `/api/dang-xuat/`, `/api/ho-so/`

| Method | Endpoint | Body | Quyền |
| --- | --- | --- | --- |
| POST | `/api/dang-ky/` | `username`, `email`, `ho_ten`, `mat_khau`, `mat_khau_2` | Công khai |
| POST | `/api/dang-nhap/` | `username`, `password` | Công khai |
| POST | `/api/dang-xuat/` | Không cần body | Đã đăng nhập |
| GET | `/api/ho-so/` | — | Đã đăng nhập |

- Đăng ký tạo tài khoản `thanh_vien`, mật khẩu được băm, trả `token`.
- Đăng nhập trả `token` và thông tin người dùng.
- Đăng xuất xóa token hiện tại (API dùng Token, không dùng session).
- Token dùng cho mọi API cần đăng nhập.
- Trang Admin đăng nhập/đăng xuất bằng session riêng tại `/admin/`.

Ví dụ đăng nhập:

```http
POST /api/dang-nhap/
Content-Type: application/json

{
  "username": "member01",
  "password": "matkhau123"
}
```

Kết quả:

```json
{
  "token": "a1b2c3d4...",
  "nguoi_dung": {
    "id": 2,
    "username": "member01",
    "vai_tro": "thanh_vien"
  }
}
```

---

### 3.2. Người dùng — `/api/nguoi-dung/`

- **Chỉ admin** được dùng toàn bộ CRUD.
- Thành viên xem hồ sơ bản thân qua `/api/ho-so/`.
- Xóa người dùng (qua API hoặc Django Admin) sẽ xóa theo dữ liệu cá nhân của họ (bài review, điểm, ảnh, bình luận, lượt thích, bookmark, theo dõi, báo cáo, token). Nhà hàng/thẻ món ăn do họ đăng **không bị xóa** mà được chuyển quyền sở hữu sang admin đang thực hiện xóa.
- Không thể tự xóa tài khoản của chính admin khi tài khoản đó còn sở hữu nhà hàng/thẻ (không có người nhận quyền sở hữu): API trả `400`.

Bộ lọc:

```text
?search=username|ho_ten|email
?ordering=ngay_tao|username
```

---

### 3.3. Nhà hàng — `/api/nha-hang/`

| Method | Quyền |
| --- | --- |
| GET | Công khai |
| POST | Thành viên đã đăng nhập |
| PUT / PATCH | Người đăng quán hoặc admin |
| DELETE | Admin |

- Thành viên có thể tạo nhà hàng mới **kèm bài review** qua `nha_hang_moi` (không cần gọi trực tiếp API nhà hàng).
- Server tự gán `nguoi_dung` (người đăng) khi tạo quán, kể cả khi tạo qua `nha_hang_moi`; field này read-only, client không gửi/không đổi được.
- Người đăng quán được sửa quán của mình; admin sửa được tất cả. Chỉ admin được xóa.
- `nguoi_dung` là khóa ngoại bắt buộc (không được `NULL`) và dùng `PROTECT`: khi xóa người dùng, quán không bị xóa theo mà được chuyển quyền sở hữu cho admin đang xóa.
- Quản trị viên (superuser, staff hoặc `vai_tro = "quan_tri_vien"`) có toàn quyền: tạo, sửa, xóa mọi nhà hàng, kể cả nhà hàng của người khác.
- Kiểm tra: tên quán không trùng (không phân biệt hoa/thường), `gia_den >= gia_tu`.
- Slug tự sinh duy nhất.

Bộ lọc:

```text
?search=phở
?loai_am_thuc=mon_viet|mon_nuoc|hai_san|do_an_nhanh|do_uong|khac
?ordering=ten_quan|gia_tu|ngay_tao
```

Body mẫu:

```json
{
  "ten_quan": "Bún chả Hà Nội",
  "dia_chi": "12 Lê Lợi",
  "quan_huyen": "Quận 1",
  "thanh_pho": "TP. Hồ Chí Minh",
  "so_dien_thoai": "0901234567",
  "loai_am_thuc": "mon_viet",
  "gia_tu": 30000,
  "gia_den": 80000,
  "gio_mo_cua": "08:00",
  "gio_dong_cua": "22:00"
}
```

---

### 3.4. Thẻ món ăn — `/api/the-mon-an/`

| Method | Quyền |
| --- | --- |
| GET | Công khai |
| POST | Thành viên đã đăng nhập |
| PUT / PATCH | Người tạo thẻ hoặc admin |
| DELETE | Admin |

- Chặn trùng tên thẻ (không phân biệt hoa/thường, bỏ khoảng trắng).
- Slug tự sinh.
- Server tự gán `nguoi_dung` (người tạo) khi tạo thẻ; field này read-only. Người tạo thẻ được sửa thẻ của mình, admin sửa được tất cả; chỉ admin được xóa.
- `nguoi_dung` là khóa ngoại bắt buộc (không được `NULL`) và dùng `PROTECT`: khi xóa người dùng, thẻ không bị xóa theo mà được chuyển quyền sở hữu cho admin đang xóa.
- Quản trị viên (superuser, staff hoặc `vai_tro = "quan_tri_vien"`) có toàn quyền: tạo, sửa, xóa mọi thẻ, kể cả thẻ của người khác.

Body:

```json
{
  "ten_the": "Bún chả"
}
```

Bộ lọc: `?search=bún`.

---

### 3.5. Bài review — `/api/bai-review/`

| Method | Quyền |
| --- | --- |
| GET | Công khai (có lọc dữ liệu) |
| POST | Thành viên đã đăng nhập |
| PUT / PATCH / DELETE | Chủ bài **chỉ khi bài đã duyệt** (`da_dang`) hoặc admin |
| POST `/api/bai-review/{id}/duyet/` | Admin |
| PATCH `/api/bai-review/{id}/trang-thai/` | Admin — đổi trạng thái tự do |

#### Quyền xem

| Người gọi | Dữ liệu thấy |
| --- | --- |
| Khách | Chỉ bài `da_dang` |
| Thành viên | Bài `da_dang` + bài của mình (kể cả `cho_duyet`) |
| Admin | Tất cả |

#### Tạo bài — chọn quán có sẵn

```json
{
  "nha_hang": 1,
  "tieu_de": "Quán bún chả rất ngon",
  "noi_dung": "Thịt nướng thơm, nước chấm vừa vị.",
  "the_mon_an": [1, 2]
}
```

#### Tạo bài — tạo quán mới kèm bài

```json
{
  "nha_hang_moi": {
    "ten_quan": "Quán Mới Toanh",
    "dia_chi": "99 Lê Lợi",
    "quan_huyen": "Quận 1",
    "thanh_pho": "TP. Hồ Chí Minh",
    "loai_am_thuc": "mon_viet",
    "gia_tu": 20000,
    "gia_den": 50000
  },
  "tieu_de": "Quán mới khai trương",
  "noi_dung": "Đồ ăn ổn, giá hợp lý.",
  "the_mon_an": [1]
}
```

Quy tắc:

- Chỉ gửi **một trong hai**: `nha_hang` hoặc `nha_hang_moi`.
- Không gửi `nguoi_dung`, `trang_thai`, `diem_trung_binh`, `luot_thich` — các field này read-only.
- Bài mới mặc định `trang_thai = "cho_duyet"`.

#### Trạng thái bài review

```text
cho_duyet   Chờ duyệt
da_dang     Đã đăng
an          Ẩn
```

#### Admin duyệt bài

```http
POST /api/bai-review/{id}/duyet/
Authorization: Token <token_admin>
```

#### Admin đổi trạng thái bất kỳ

```http
PATCH /api/bai-review/{id}/trang-thai/
Authorization: Token <token_admin>
Content-Type: application/json

{
  "trang_thai": "an"
}
```

Giá trị hợp lệ: `cho_duyet`, `da_dang`, `an`.

#### Quy tắc sửa/xóa

- Chủ bài **chỉ được** sửa/xóa khi `trang_thai = "da_dang"`.
- Bài `cho_duyet` hoặc `an`: chủ bài nhận `403`.
- Admin được sửa/xóa mọi trạng thái.
- Chỉ admin được đổi `trang_thai`; thành viên gửi `trang_thai` sẽ bị bỏ qua (read-only) và không gọi được action đổi trạng thái.

#### Bộ lọc

```text
?search=tiêu đề|nội dung|tên quán
?nha_hang=1
?nguoi_dung=2
?trang_thai=cho_duyet|da_dang|an
?ordering=ngay_tao|diem_trung_binh|luot_thich
```

#### Dữ liệu trả về đáng chú ý

```text
ten_nguoi_dung
ten_nha_hang
danh_sach_the
danh_sach_cham_diem
diem_cua_toi
hinh_anh
```

#### Quy tắc xem dữ liệu liên quan (chấm điểm, bình luận, ảnh)

Áp dụng cho `/api/cham-diem/`, `/api/binh-luan/`, `/api/hinh-anh/`:

| Người gọi | Dữ liệu thấy |
| --- | --- |
| Khách | Chỉ dữ liệu của bài `da_dang` |
| Thành viên khác | Chỉ dữ liệu của bài `da_dang` |
| Người đăng bài | Dữ liệu của bài `da_dang` + bài của chính mình (kể cả `cho_duyet`, `an`) |
| Admin | Tất cả |

- Danh sách lọc theo `?bai_review=` vẫn áp dụng quy tắc trên; dữ liệu của bài không được phép xem trả về danh sách rỗng, chi tiết trả `404`.

---

### 3.6. Chấm điểm — `/api/cham-diem/`

| Method | Quyền |
| --- | --- |
| GET | Theo quyền xem bài review (xem quy tắc ở 3.5) |
| POST | Thành viên đã đăng nhập |
| PUT / PATCH / DELETE | Người chấm hoặc admin |

- Mỗi người chỉ chấm một bài một lần.
- Chỉ chấm bài đã đăng (trừ tác giả/admin).
- Điểm trung bình bài review được tính lại từ tất cả lượt chấm.
- 4 tiêu chí từ 1.0 đến 5.0.

Body:

```json
{
  "bai_review": 1,
  "vi_giac": 5,
  "khong_gian": 4,
  "phuc_vu": 5,
  "gia_ca": 4
}
```

Bộ lọc: `?bai_review=1`.

---

### 3.7. Hình ảnh — `/api/hinh-anh/`

| Method | Quyền |
| --- | --- |
| GET | Theo quyền xem bài review (xem quy tắc ở 3.5) |
| POST | Tác giả bài review hoặc admin |
| PUT / PATCH / DELETE | Người tải ảnh hoặc admin |

- Upload dạng `multipart/form-data`.
- Ảnh lưu tại `media/reviews/`.
- Bộ lọc: `?bai_review=1`.

Body form-data:

```text
bai_review: 1
hinh_anh: <file>
mo_ta: Ảnh mặt tiền
la_anh_bia: true
thu_tu: 0
```

---

### 3.8. Bình luận — `/api/binh-luan/`

| Method | Quyền |
| --- | --- |
| GET | Theo quyền xem bài review (xem quy tắc ở 3.5) |
| POST | Thành viên đã đăng nhập |
| PUT / PATCH / DELETE | Chủ bình luận hoặc admin |

- Server tự gán `nguoi_dung`.
- Bộ lọc: `?bai_review=1`.

Body:

```json
{
  "bai_review": 1,
  "noi_dung": "Đồng ý với bài review!"
}
```

---

### 3.9. Lượt thích — `/api/luot-thich/`

| Method | Quyền |
| --- | --- |
| GET | Chủ lượt thích, tác giả bài review hoặc admin (khách `401`) |
| POST | Thành viên đã đăng nhập |
| PUT / PATCH / DELETE | Chủ lượt thích hoặc admin |

- Mỗi người chỉ thích một bài một lần.
- Server tự gán `nguoi_dung`.
- Thành viên thấy lượt thích của chính mình **và** lượt thích trên bài review do mình đăng.
- Thành viên không thấy lượt thích của người khác trên bài của người khác.
- Admin thấy tất cả.
- Bộ lọc: `?bai_review=1`.

Body:

```json
{
  "bai_review": 1
}
```

---

### 3.10. Quán yêu thích — `/api/quan-yeu-thich/`

| Method | Quyền |
| --- | --- |
| GET | Chỉ chủ bookmark hoặc admin (khách `401`) |
| POST | Thành viên đã đăng nhập |
| PUT / PATCH / DELETE | Chủ bookmark hoặc admin |

- Mỗi người chỉ lưu một quán một lần.
- Thành viên chỉ thấy danh sách bookmark của chính mình trong `GET`.

Body:

```json
{
  "nha_hang": 1
}
```

---

### 3.11. Theo dõi — `/api/theo-doi/`

| Method | Quyền |
| --- | --- |
| GET | Chỉ người theo dõi/được theo dõi hoặc admin (khách `401`) |
| POST | Thành viên đã đăng nhập |
| PUT / PATCH / DELETE | Chủ quan hệ hoặc admin |

- Không tự theo dõi chính mình.
- Mỗi cặp người dùng chỉ một bản ghi.
- Thành viên thấy quan hệ mà mình là người theo dõi hoặc người được theo dõi.

Body:

```json
{
  "nguoi_duoc_theo_doi": 2
}
```

---

### 3.12. Báo cáo — `/api/bao-cao/`

| Method | Quyền |
| --- | --- |
| POST | Thành viên đã đăng nhập |
| GET / PUT / PATCH / DELETE | Xem theo quy tắc bên dưới |

#### Quyền xem

| Người gọi | Dữ liệu thấy |
| --- | --- |
| Khách | Không được xem (`401`) |
| Thành viên | Chỉ báo cáo **của mình** và trạng thái `da_xu_ly` |
| Admin | Tất cả báo cáo, mọi trạng thái |

- Thành viên không sửa/xóa báo cáo; chỉ admin.
- Báo cáo của người khác hoặc chưa xử lý → `404` với thành viên.

#### Trạng thái báo cáo

```text
cho_xu_ly   Chờ xử lý (mặc định)
dang_xu_ly  Đang xử lý
da_xu_ly    Đã xử lý
tu_choi     Từ chối
```

#### Gửi báo cáo

```json
{
  "tieu_de": "Báo cáo nội dung không phù hợp",
  "noi_dung": "Bài review có nội dung xúc phạm."
}
```

Server tự gán `nguoi_dung`, mặc định `cho_xu_ly`.

#### Admin cập nhật trạng thái

```http
PATCH /api/bao-cao/1/
Authorization: Token <token_admin>
Content-Type: application/json

{
  "trang_thai": "da_xu_ly"
}
```

Bộ lọc admin: `?trang_thai=cho_xu_ly|dang_xu_ly|da_xu_ly|tu_choi`.

---

### 3.13. Thống kê — `/api/tong-quan/`

- Chỉ admin.
- Trả số lượng bản ghi của các bảng:

```json
{
  "thong_bao": "API Măm Măm Food Review đang hoạt động.",
  "so_luong_ban_ghi": {
    "nguoi_dung": 3,
    "nha_hang": 2,
    "the_mon_an": 1,
    "bai_review": 5,
    "cham_diem": 4,
    "hinh_anh": 2,
    "binh_luan": 3,
    "luot_thich": 5,
    "quan_yeu_thich": 1,
    "theo_doi": 2,
    "bao_cao": 1
  }
}
```

---

## 4. Quy tắc nghiệp vụ và kiểm tra trùng

| STT | Quy tắc | Nơi xử lý |
| --- | --- | --- |
| 1 | `username`, `email` không trùng | Model + DRF UniqueValidator |
| 2 | Tên nhà hàng không trùng (không phân biệt hoa/thường) | `NhaHangSerializer`, `NhaHang.clean()` |
| 3 | Slug nhà hàng duy nhất | `NhaHang.save()` + DB unique |
| 4 | Tên thẻ món ăn không trùng (không phân biệt hoa/thường) | `TheMonAnSerializer`, `TheMonAn.clean()` |
| 5 | Slug thẻ duy nhất | `TheMonAn.save()` + DB unique |
| 6 | Mỗi người chấm một bài một lần | `ChamDiem` UniqueConstraint + view |
| 7 | Mỗi người thích một bài một lần | `LuotThich` UniqueConstraint |
| 8 | Mỗi người lưu một quán một lần | `QuanYeuThich` UniqueConstraint |
| 9 | Không theo dõi trùng / tự theo dõi | `TheoDoi` UniqueConstraint + CheckConstraint |
| 10 | Giá đến ≥ giá từ | `NhaHangSerializer.validate()` |
| 11 | Chỉ gửi một trong `nha_hang` / `nha_hang_moi` | `BaiReviewSerializer.validate()` |
| 12 | Không tự duyệt bài / tự đổi chủ bài | `BaiReviewSerializer` read-only + action admin |
| 13 | Chủ bài chỉ sửa/xóa bài đã duyệt | `ChuBaiDaDangHoacQuanTri` |
| 14 | Chỉ admin đổi trạng thái bài | Action `doi_trang_thai` + `LaQuanTriVien` |
| 15 | Chỉ tác giả bài được upload ảnh | `HinhAnhViewSet.perform_create()` |
| 16 | Thành viên không tự đặt trạng thái báo cáo | `BaoCaoViewSet.perform_create()` |

---

## 5. Cấu trúc file trong dự án

| File | Nội dung |
| --- | --- |
| `reviews/models.py` | 11 model: người dùng, nhà hàng, thẻ, bài review, chấm điểm, ảnh, bình luận, lượt thích, quán yêu thích, theo dõi, báo cáo |
| `reviews/serializers.py` | Serializer, validate, dữ liệu lồng |
| `reviews/views.py` | ViewSet, APIView, phân quyền, lọc |
| `reviews/urls.py` | Router + route xác thực |
| `reviews/permissions.py` | `LaQuanTriVien`, `ChuSoHuuHoacQuanTri` |
| `reviews/admin.py` | Đăng ký model vào Admin |
| `reviews/tests.py` | Test tự động |
| `reviews/migrations/` | Migration CSDL |
| `core/settings.py` | Cấu hình Django/DRF/CORS/media/SQLite |
| `core/urls.py` | URL gốc, `/admin/`, `/media/`, `/api/` |

---

## 6. Việc còn thiếu / có thể phân công thêm

| STT | Việc cần làm | Ưu tiên |
| --- | --- | --- |
| 1 | Viết Postman collection + environment cho các luồng chính | Cao |
| 2 | Thêm Swagger/Redoc (`drf-spectacular`) | Cao |
| 3 | Test tự động cho đăng ký/đăng nhập/đăng xuất | Trung bình |
| 4 | API đổi mật khẩu / quên mật khẩu | Trung bình |
| 5 | Gắn báo cáo với đối tượng cụ thể (bài review/bình luận) | Trung bình |
| 6 | Thêm `ngay_xu_ly`, `nguoi_xu_ly`, `ghi_chu_xu_ly` cho báo cáo | Thấp |
| 7 | Kiểm tra trùng thân thiện cho lượt thích/theo dõi (trả 400 thay vì 500) | Trung bình |
| 8 | Chuyển SQLite sang PostgreSQL khi triển khai nhiều người dùng | Thấp |
| 9 | Cấu hình media dùng chung (S3/NFS) nếu deploy nhiều server | Thấp |
| 10 | Viết README hướng dẫn chạy cho thành viên mới | Trung bình |

---

## 7. Bảng phân công nhóm

> Điền tên thành viên vào cột “Người phụ trách”.

| STT | Mảng công việc | File liên quan | Người phụ trách | Hạn |
| --- | --- | --- | --- | --- |
| 1 | Xác thực: đăng ký/đăng nhập/đăng xuất/hồ sơ | `serializers.py`, `views.py`, `urls.py` | | |
| 2 | Model + migration | `models.py`, `migrations/` | | |
| 3 | Nhà hàng + thẻ món ăn | `models.py`, `serializers.py`, `views.py` | | |
| 4 | Bài review (tạo/sửa/xóa/duyệt) | `serializers.py`, `views.py` | | |
| 5 | Chấm điểm | `models.py`, `views.py` | | |
| 6 | Hình ảnh | `models.py`, `views.py`, `admin.py` | | |
| 7 | Bình luận + lượt thích + bookmark + theo dõi | `views.py`, `serializers.py` | | |
| 8 | Báo cáo + trạng thái xử lý | `models.py`, `serializers.py`, `views.py` | | |
| 9 | Phân quyền và bảo mật | `permissions.py`, `views.py` | | |
| 10 | Test API | `tests.py` | | |
| 11 | Postman collection | `postman/` | | |
| 12 | Swagger/Redoc | `settings.py`, `core/urls.py` | | |
| 13 | Tài liệu README/API | `README.md`, `API_DOCS.md` | | |
| 14 | Frontend tích hợp API | (ngoài repo) | | |

---

## 8. Checklist kiểm thử API

### Xác thực
- [ ] Đăng ký thành công → `201`, nhận token.
- [ ] Đăng ký thiếu field / mật khẩu không khớp → `400`.
- [ ] Đăng nhập đúng → `200`, nhận token.
- [ ] Đăng nhập sai → `400`.
- [ ] Gọi `/api/ho-so/` không token → `401`; có token → `200`.
- [ ] Đăng xuất → token cũ không dùng được nữa.

### Nhà hàng / thẻ
- [ ] Khách `GET` danh sách → `200`.
- [ ] Thành viên `POST` nhà hàng → `201`, `nguoi_dung` là người gửi.
- [ ] Admin `POST` nhà hàng → `201`.
- [ ] Tạo trùng tên nhà hàng → `400`.
- [ ] Người đăng `PATCH` nhà hàng của mình → `200`.
- [ ] Thành viên khác `PATCH` nhà hàng đó → `403`.
- [ ] Người đăng `DELETE` nhà hàng của mình → `403`; admin `DELETE` → `204`.
- [ ] Thành viên `POST` thẻ → `201`.
- [ ] Tạo trùng tên thẻ → `400`.
- [ ] Người tạo `PATCH` thẻ của mình → `200`; thành viên khác `PATCH` → `403`.
- [ ] Người tạo `DELETE` thẻ của mình → `403`; admin `DELETE` → `204`.

### Bài review
- [ ] Khách chỉ thấy bài `da_dang`.
- [ ] Thành viên tạo bài với quán có sẵn → `201`.
- [ ] Thành viên tạo bài với `nha_hang_moi` → `201`, quán mới được tạo.
- [ ] Gửi cả `nha_hang` và `nha_hang_moi` → `400`.
- [ ] Gửi `trang_thai = "da_dang"` → server vẫn lưu `cho_duyet`.
- [ ] Chủ bài sửa/xóa bài `cho_duyet` → `403`.
- [ ] Admin duyệt bài → `da_dang`.
- [ ] Chủ bài sửa/xóa bài `da_dang` → `200/204`.
- [ ] Admin đổi trạng thái qua `/trang-thai/` → `200`.
- [ ] Thành viên gọi `/trang-thai/` → `403`.
- [ ] Thành viên B sửa bài A → `403`.
- [ ] Admin duyệt bài → khách thấy bài.

### Chấm điểm
- [ ] Hai thành viên cùng chấm một bài → `201` cả hai.
- [ ] Một người chấm lần 2 → `400`.
- [ ] Điểm trung bình cập nhật đúng.
- [ ] Người khác sửa điểm → `403`.

### Hình ảnh
- [ ] Tác giả upload ảnh lên bài mình → `201`.
- [ ] Thành viên khác upload lên bài người khác → `403`.
- [ ] Người tải xóa ảnh của mình → `204`.
- [ ] Người khác xóa ảnh → `403`.

### Báo cáo
- [ ] Thành viên gửi báo cáo → `201`, trạng thái `cho_xu_ly`.
- [ ] Thành viên không thấy báo cáo chưa xử lý.
- [ ] Admin chuyển `da_xu_ly`.
- [ ] Người gửi thấy báo cáo đã xử lý của mình.
- [ ] Người khác không thấy báo cáo đó.

---

## 9. Ghi chú cho nhóm

- Chạy dự án:

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

- Tạo tài khoản admin:

```bash
python manage.py createsuperuser
```

- Chạy test:

```bash
python manage.py test reviews -v 2
```

- Không commit `db.sqlite3`, `.venv/`, `media/` (đã có `.gitignore`).
- Migration phải commit cùng code.
- Mọi thay đổi model phải chạy:

```bash
python manage.py makemigrations
python manage.py migrate
```
