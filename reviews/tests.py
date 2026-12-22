"""
Test tự động cho phần phân quyền chấm điểm và hình ảnh.

Chạy:
    python manage.py test reviews -v 2
"""

import io

from django.test import Client, TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

from .models import (
    BaiReview,
    BaoCao,
    ChamDiem,
    HinhAnh,
    NguoiDung,
    NhaHang,
    TheMonAn,
)


def tao_anh_jpeg(ten="test.jpg"):
    """Sinh một file JPEG nhỏ để test upload."""
    buffer = io.BytesIO()
    Image.new("RGB", (10, 10), "red").save(buffer, "JPEG")
    buffer.seek(0)
    from django.core.files.uploadedfile import SimpleUploadedFile

    return SimpleUploadedFile(ten, buffer.read(), content_type="image/jpeg")


# Lưu file trong bộ nhớ để test không cần ghi vào ổ đĩa
@override_settings(
    STORAGES={
        "default": {
            "BACKEND": "django.core.files.storage.InMemoryStorage",
        },
    }
)
class ChamDiemVaHinhAnhTests(TestCase):
    def setUp(self):
        self.a = NguoiDung.objects.create_user(
            username="member_a",
            email="a@example.com",
            password="matkhau123",
            ho_ten="Thành viên A",
        )
        self.b = NguoiDung.objects.create_user(
            username="member_b",
            email="b@example.com",
            password="matkhau123",
            ho_ten="Thành viên B",
        )
        self.admin = NguoiDung.objects.create_superuser(
            username="admin_test",
            email="admin@example.com",
            password="matkhau123",
        )
        self.nha_hang = NhaHang.objects.create(
            ten_quan="Quán Test",
            dia_chi="1 Nguyễn Huệ",
            quan_huyen="Quận 1",
            thanh_pho="TP. Hồ Chí Minh",
            nguoi_dung=self.a,
        )
        self.bai = BaiReview.objects.create(
            nguoi_dung=self.a,
            nha_hang=self.nha_hang,
            tieu_de="Bài test",
            noi_dung="Nội dung test",
            trang_thai=BaiReview.TrangThai.DA_DANG,
        )

        self.client_a = APIClient()
        self.client_a.force_authenticate(self.a)

        self.client_b = APIClient()
        self.client_b.force_authenticate(self.b)

        self.client_admin = APIClient()
        self.client_admin.force_authenticate(self.admin)

        self.client_khach = APIClient()

    def _cham(self, client, vi_giac=5, khong_gian=5, phuc_vu=5, gia_ca=5):
        return client.post(
            "/api/cham-diem/",
            {
                "bai_review": self.bai.id,
                "vi_giac": vi_giac,
                "khong_gian": khong_gian,
                "phuc_vu": phuc_vu,
                "gia_ca": gia_ca,
            },
            format="json",
        )

    # ------------------------------------------------------------------
    # CHẤM ĐIỂM
    # ------------------------------------------------------------------
    def test_hai_thanh_vien_cung_cham_duoc_mot_bai(self):
        r1 = self._cham(self.client_a, 5, 5, 5, 5)
        r2 = self._cham(self.client_b, 4, 4, 4, 4)

        self.assertEqual(r1.status_code, 201, r1.data)
        self.assertEqual(r2.status_code, 201, r2.data)
        self.assertEqual(ChamDiem.objects.filter(bai_review=self.bai).count(), 2)

        self.bai.refresh_from_db()
        # (5.0 + 4.0) / 2 = 4.5
        self.assertAlmostEqual(self.bai.diem_trung_binh, 4.5, places=1)

    def test_mot_nguoi_khong_cham_trung(self):
        self.assertEqual(self._cham(self.client_a).status_code, 201)
        r = self._cham(self.client_a)
        self.assertEqual(r.status_code, 400, r.data)

    def test_chi_chu_diem_hoac_admin_duoc_sua_xoa(self):
        r = self._cham(self.client_a)
        diem_id = r.data["id"]

        # B không sửa được điểm của A
        r = self.client_b.patch(
            f"/api/cham-diem/{diem_id}/", {"vi_giac": 1}, format="json"
        )
        self.assertEqual(r.status_code, 403, r.data)

        # A sửa điểm của mình được
        r = self.client_a.patch(
            f"/api/cham-diem/{diem_id}/", {"vi_giac": 3}, format="json"
        )
        self.assertEqual(r.status_code, 200, r.data)

        # Admin sửa được điểm của A
        r = self.client_admin.patch(
            f"/api/cham-diem/{diem_id}/", {"vi_giac": 2}, format="json"
        )
        self.assertEqual(r.status_code, 200, r.data)

    def test_diem_trung_binh_cap_nhat_khi_xoa(self):
        r_a = self._cham(self.client_a, 5, 5, 5, 5)
        self._cham(self.client_b, 3, 3, 3, 3)

        self.bai.refresh_from_db()
        self.assertAlmostEqual(self.bai.diem_trung_binh, 4.0, places=1)

        self.client_admin.delete(f"/api/cham-diem/{r_a.data['id']}/")

        self.bai.refresh_from_db()
        self.assertAlmostEqual(self.bai.diem_trung_binh, 3.0, places=1)

    def test_bai_review_tra_ve_danh_sach_cham_diem(self):
        self._cham(self.client_a)
        self._cham(self.client_b, 4, 4, 4, 4)

        r = self.client_khach.get(f"/api/bai-review/{self.bai.id}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data["danh_sach_cham_diem"]), 2)
        self.assertIsNone(r.data["diem_cua_toi"])

        r = self.client_a.get(f"/api/bai-review/{self.bai.id}/")
        self.assertEqual(r.data["diem_cua_toi"]["vi_giac"], 5.0)

    # ------------------------------------------------------------------
    # HÌNH ẢNH
    # ------------------------------------------------------------------
    def test_chi_nguoi_dang_bai_duoc_upload_anh(self):
        # A là tác giả bài -> được upload
        r = self.client_a.post(
            "/api/hinh-anh/",
            {"bai_review": self.bai.id, "hinh_anh": tao_anh_jpeg("a.jpg")},
            format="multipart",
        )
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["nguoi_dung"], self.a.id)

        # B không phải tác giả -> bị chặn 403
        r = self.client_b.post(
            "/api/hinh-anh/",
            {"bai_review": self.bai.id, "hinh_anh": tao_anh_jpeg("b.jpg")},
            format="multipart",
        )
        self.assertEqual(r.status_code, 403, r.data)
        self.assertEqual(HinhAnh.objects.filter(bai_review=self.bai).count(), 1)

        # Admin vẫn được upload để hỗ trợ kiểm duyệt
        r = self.client_admin.post(
            "/api/hinh-anh/",
            {"bai_review": self.bai.id, "hinh_anh": tao_anh_jpeg("admin.jpg")},
            format="multipart",
        )
        self.assertEqual(r.status_code, 201, r.data)

    def test_chi_nguoi_tai_anh_hoac_admin_duoc_xoa(self):
        r = self.client_a.post(
            "/api/hinh-anh/",
            {"bai_review": self.bai.id, "hinh_anh": tao_anh_jpeg("a.jpg")},
            format="multipart",
        )
        anh_id = r.data["id"]

        # B không xóa được ảnh của A
        self.assertEqual(
            self.client_b.delete(f"/api/hinh-anh/{anh_id}/").status_code, 403
        )

        # Chủ ảnh xóa được
        self.assertEqual(
            self.client_a.delete(f"/api/hinh-anh/{anh_id}/").status_code, 204
        )

    # ------------------------------------------------------------------
    # BÀI REVIEW
    # ------------------------------------------------------------------
    def test_khong_the_tao_bai_hoac_tu_duyet(self):
        r = self.client_a.post(
            "/api/bai-review/",
            {
                "nguoi_dung": self.b.id,          # bị bỏ qua
                "nha_hang": self.nha_hang.id,
                "tieu_de": "Bài mới",
                "noi_dung": "Nội dung",
                "trang_thai": "da_dang",          # bị bỏ qua
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["nguoi_dung"], self.a.id)
        self.assertEqual(r.data["trang_thai"], "cho_duyet")

    def test_tao_bai_kem_nha_hang_moi(self):
        """Thành viên thường vẫn tạo được nhà hàng mới khi viết bài."""
        so_quan_truoc = NhaHang.objects.count()

        r = self.client_a.post(
            "/api/bai-review/",
            {
                "tieu_de": "Bài có quán mới",
                "noi_dung": "Quán mới mở, đồ ăn ổn.",
                "nha_hang_moi": {
                    "ten_quan": "Quán Mới Toanh",
                    "dia_chi": "99 Lê Lợi",
                    "quan_huyen": "Quận 1",
                    "thanh_pho": "TP. Hồ Chí Minh",
                    "loai_am_thuc": "mon_viet",
                    "gia_tu": 20000,
                    "gia_den": 50000,
                },
            },
            format="json",
        )

        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(NhaHang.objects.count(), so_quan_truoc + 1)

        bai = BaiReview.objects.get(pk=r.data["id"])
        self.assertEqual(bai.nha_hang.ten_quan, "Quán Mới Toanh")
        self.assertEqual(bai.nguoi_dung_id, self.a.id)
        self.assertEqual(bai.trang_thai, BaiReview.TrangThai.CHO_DUYET)
        # [MOI 2026-12-21] Quán tạo kèm bài thuộc về người viết bài.
        self.assertEqual(bai.nha_hang.nguoi_dung_id, self.a.id)

        # Người tạo quán qua bài review được sửa quán đó.
        r = self.client_a.patch(
            f"/api/nha-hang/{bai.nha_hang_id}/",
            {"so_dien_thoai": "0900000000"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["nguoi_dung"], self.a.id)

    def test_tao_bai_voi_nha_hang_co_san(self):
        r = self.client_a.post(
            "/api/bai-review/",
            {
                "nha_hang": self.nha_hang.id,
                "tieu_de": "Bài dùng quán có sẵn",
                "noi_dung": "Nội dung",
            },
            format="json",
        )

        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["nha_hang"], self.nha_hang.id)

    def test_phai_chon_hoac_tao_nha_hang(self):
        # Thiếu cả hai
        r = self.client_a.post(
            "/api/bai-review/",
            {"tieu_de": "Thiếu quán", "noi_dung": "Nội dung"},
            format="json",
        )
        self.assertEqual(r.status_code, 400, r.data)

        # Gửi cả hai
        r = self.client_a.post(
            "/api/bai-review/",
            {
                "nha_hang": self.nha_hang.id,
                "nha_hang_moi": {
                    "ten_quan": "Quán Thừa",
                    "dia_chi": "1 Lê Lợi",
                    "quan_huyen": "Quận 1",
                    "thanh_pho": "TP. Hồ Chí Minh",
                },
                "tieu_de": "Gửi cả hai",
                "noi_dung": "Nội dung",
            },
            format="json",
        )
        self.assertEqual(r.status_code, 400, r.data)

    def test_khong_tao_nha_hang_trung_ten(self):
        """Tên nhà hàng không được trùng (kể cả khác hoa/thường)."""
        du_lieu = {
            "ten_quan": "Quán Test",  # trùng self.nha_hang
            "dia_chi": "2 Lê Lợi",
            "quan_huyen": "Quận 1",
            "thanh_pho": "TP. Hồ Chí Minh",
        }

        # Tạo trực tiếp qua API nhà hàng (admin)
        r = self.client_admin.post("/api/nha-hang/", du_lieu, format="json")
        self.assertEqual(r.status_code, 400, r.data)

        # Tạo kèm bài review, tên viết khác hoa/thường
        r = self.client_a.post(
            "/api/bai-review/",
            {
                "tieu_de": "Bài dùng quán trùng tên",
                "noi_dung": "Nội dung",
                "nha_hang_moi": {
                    **du_lieu,
                    "ten_quan": "quán test",
                },
            },
            format="json",
        )
        self.assertEqual(r.status_code, 400, r.data)
        self.assertEqual(NhaHang.objects.filter(ten_quan__iexact="quán test").count(), 1)

    def test_nha_hang_chi_nguoi_dang_duoc_sua_xoa_la_admin(self):
        """Người đăng quán (hoặc admin) được sửa; chỉ admin được xóa."""
        # A là người đăng self.nha_hang, nên A sửa được quán này.
        r = self.client_a.patch(
            f"/api/nha-hang/{self.nha_hang.id}/",
            {"quan_huyen": "Quận 5"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)

        r = self.client_admin.patch(
            f"/api/nha-hang/{self.nha_hang.id}/",
            {"quan_huyen": "Quận 5"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)

        # A đăng quán, cố gửi kèm nguoi_dung của B để mạo danh chủ quán.
        r = self.client_a.post(
            "/api/nha-hang/",
            {
                "ten_quan": "Quán Do A Đăng",
                "dia_chi": "10 Hai Bà Trưng",
                "quan_huyen": "Quận 1",
                "thanh_pho": "TP. Hồ Chí Minh",
                "nguoi_dung": self.b.id,
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        nha_hang_id = r.data["id"]
        self.assertEqual(r.data["nguoi_dung"], self.a.id)
        self.assertEqual(NhaHang.objects.get(pk=nha_hang_id).nguoi_dung_id, self.a.id)

        # Khách không xem/sửa được.
        r = self.client_khach.patch(
            f"/api/nha-hang/{nha_hang_id}/",
            {"ten_quan": "Khách sửa trộm"},
            format="json",
        )
        self.assertIn(r.status_code, (401, 403), r.data)

        # B (không phải người đăng) không được sửa.
        r = self.client_b.patch(
            f"/api/nha-hang/{nha_hang_id}/",
            {"ten_quan": "B sửa trộm"},
            format="json",
        )
        self.assertEqual(r.status_code, 403, r.data)

        # A sửa được, và không thể chuyển quyền sở hữu cho B.
        r = self.client_a.patch(
            f"/api/nha-hang/{nha_hang_id}/",
            {"so_dien_thoai": "0912345678", "nguoi_dung": self.b.id},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["so_dien_thoai"], "0912345678")
        self.assertEqual(r.data["nguoi_dung"], self.a.id)
        self.assertEqual(NhaHang.objects.get(pk=nha_hang_id).nguoi_dung_id, self.a.id)

        # A vẫn không được xóa quán (chỉ admin được xóa).
        r = self.client_a.delete(f"/api/nha-hang/{nha_hang_id}/")
        self.assertEqual(r.status_code, 403, r.data)
        self.assertTrue(NhaHang.objects.filter(pk=nha_hang_id).exists())

        # Admin sửa và xóa được.
        r = self.client_admin.patch(
            f"/api/nha-hang/{nha_hang_id}/",
            {"quan_huyen": "Quận 3"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)

        r = self.client_admin.delete(f"/api/nha-hang/{nha_hang_id}/")
        self.assertEqual(r.status_code, 204, r.data)
        self.assertFalse(NhaHang.objects.filter(pk=nha_hang_id).exists())

    def test_xoa_nguoi_dung_chuyen_tai_nguyen_dung_chung_cho_admin(self):
        """Xóa người dùng: quán/thẻ dùng chung được chuyển cho admin, không bị xóa."""
        # A đang sở hữu self.nha_hang -> xóa A thì quán được chuyển cho admin.
        r = self.client_admin.delete(f"/api/nguoi-dung/{self.a.id}/")
        self.assertEqual(r.status_code, 204, r.data)
        self.assertFalse(NguoiDung.objects.filter(pk=self.a.id).exists())
        self.assertTrue(NhaHang.objects.filter(pk=self.nha_hang.id).exists())
        self.nha_hang.refresh_from_db()
        self.assertEqual(self.nha_hang.nguoi_dung_id, self.admin.id)
        # Dữ liệu cá nhân của A (bài review) vẫn bị xóa theo CASCADE.
        self.assertFalse(BaiReview.objects.filter(pk=self.bai.id).exists())

        # B tạo thẻ -> xóa B thì thẻ vẫn còn và thuộc về admin.
        r = self.client_b.post(
            "/api/the-mon-an/",
            {"ten_the": "Thẻ của B"},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        the_id = r.data["id"]
        r = self.client_admin.delete(f"/api/nguoi-dung/{self.b.id}/")
        self.assertEqual(r.status_code, 204, r.data)
        self.assertFalse(NguoiDung.objects.filter(pk=self.b.id).exists())
        self.assertTrue(TheMonAn.objects.filter(pk=the_id).exists())
        self.assertEqual(
            TheMonAn.objects.get(pk=the_id).nguoi_dung_id,
            self.admin.id,
        )

        # Người dùng không sở hữu dữ liệu dùng chung vẫn xóa được.
        nguoi_xoa = NguoiDung.objects.create_user(
            username="nguoi_xoa_duoc",
            email="nguoi_xoa_duoc@example.com",
            password="matkhau123",
        )
        r = self.client_admin.delete(f"/api/nguoi-dung/{nguoi_xoa.id}/")
        self.assertEqual(r.status_code, 204, r.data)
        self.assertFalse(NguoiDung.objects.filter(pk=nguoi_xoa.id).exists())

        # Admin tự xóa chính mình khi đang sở hữu quán -> không thể chuyển
        # quyền cho chính mình, bị chặn 400 và dữ liệu chung vẫn còn.
        r = self.client_admin.delete(f"/api/nguoi-dung/{self.admin.id}/")
        self.assertEqual(r.status_code, 400, r.data)
        self.assertTrue(NguoiDung.objects.filter(pk=self.admin.id).exists())
        self.assertTrue(NhaHang.objects.filter(pk=self.nha_hang.id).exists())

    def test_django_admin_xoa_nguoi_dung_va_chuyen_tai_nguyen_dung_chung(self):
        """Django Admin cũng tự chuyển quán/thẻ cho admin thay vì chặn xóa."""
        admin_client = Client()
        admin_client.force_login(self.admin)
        url = f"/admin/reviews/nguoidung/{self.a.id}/delete/"
        # Lớp test đang override STORAGES chỉ có "default"; bổ sung
        # "staticfiles" để template admin render được static.
        storages = {
            "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
            "staticfiles": {
                "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
            },
        }
        with self.settings(STORAGES=storages):
            # GET chỉ là trang xác nhận: không bị báo "Không thể xóa Người dùng",
            # và không được thay đổi chủ sở hữu thật khi chưa bấm xác nhận.
            r = admin_client.get(url)
            self.assertEqual(r.status_code, 200)
            self.assertNotContains(r, "Không thể xóa Người dùng")
            self.nha_hang.refresh_from_db()
            self.assertEqual(self.nha_hang.nguoi_dung_id, self.a.id)

            r = admin_client.post(url, {"post": "yes"})
            self.assertEqual(r.status_code, 302)
            self.assertFalse(NguoiDung.objects.filter(pk=self.a.id).exists())
            self.nha_hang.refresh_from_db()
            self.assertEqual(self.nha_hang.nguoi_dung_id, self.admin.id)
            self.assertFalse(BaiReview.objects.filter(pk=self.bai.id).exists())

            # Thẻ do B tạo cũng được giữ lại và chuyển cho admin.
            r = self.client_b.post(
                "/api/the-mon-an/",
                {"ten_the": "Thẻ của B"},
                format="json",
            )
            self.assertEqual(r.status_code, 201, r.data)
            the_id = r.data["id"]
            r = admin_client.post(
                f"/admin/reviews/nguoidung/{self.b.id}/delete/",
                {"post": "yes"},
            )
            self.assertEqual(r.status_code, 302)
            self.assertFalse(NguoiDung.objects.filter(pk=self.b.id).exists())
            self.assertEqual(
                TheMonAn.objects.get(pk=the_id).nguoi_dung_id,
                self.admin.id,
            )

    def test_chi_sua_xoa_bai_da_duyet(self):
        """Chủ bài chỉ được sửa/xóa khi bài đã ở trạng thái đã đăng."""
        cho_duyet = BaiReview.objects.create(
            nguoi_dung=self.a,
            nha_hang=self.nha_hang,
            tieu_de="Bài đang chờ duyệt",
            noi_dung="Nội dung",
            trang_thai=BaiReview.TrangThai.CHO_DUYET,
        )

        # Chưa duyệt: không được sửa/xóa
        r = self.client_a.patch(
            f"/api/bai-review/{cho_duyet.id}/",
            {"tieu_de": "Sửa khi chưa duyệt"},
            format="json",
        )
        self.assertEqual(r.status_code, 403, r.data)

        r = self.client_a.delete(f"/api/bai-review/{cho_duyet.id}/")
        self.assertEqual(r.status_code, 403, r.data)

        # Admin duyệt
        r = self.client_admin.post(f"/api/bai-review/{cho_duyet.id}/duyet/")
        self.assertEqual(r.status_code, 200, r.data)

        cho_duyet.refresh_from_db()
        self.assertEqual(cho_duyet.trang_thai, "da_dang")

        # Đã duyệt: được sửa
        r = self.client_a.patch(
            f"/api/bai-review/{cho_duyet.id}/",
            {"tieu_de": "Sửa sau khi duyệt"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)

        # Đã duyệt: được xóa
        r = self.client_a.delete(f"/api/bai-review/{cho_duyet.id}/")
        self.assertEqual(r.status_code, 204, r.data)

    def test_admin_doi_trang_thai_bai_review(self):
        """Chỉ admin được đổi trạng thái; thành viên không được đổi."""
        bai = BaiReview.objects.create(
            nguoi_dung=self.a,
            nha_hang=self.nha_hang,
            tieu_de="Bài để admin đổi trạng thái",
            noi_dung="Nội dung",
            trang_thai=BaiReview.TrangThai.CHO_DUYET,
        )

        # Thành viên không được gọi action đổi trạng thái
        r = self.client_a.patch(
            f"/api/bai-review/{bai.id}/trang-thai/",
            {"trang_thai": "da_dang"},
            format="json",
        )
        self.assertEqual(r.status_code, 403, r.data)

        # Admin đổi sang ẩn
        r = self.client_admin.patch(
            f"/api/bai-review/{bai.id}/trang-thai/",
            {"trang_thai": "an"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)

        bai.refresh_from_db()
        self.assertEqual(bai.trang_thai, "an")

        # Trạng thái không hợp lệ
        r = self.client_admin.patch(
            f"/api/bai-review/{bai.id}/trang-thai/",
            {"trang_thai": "khong_hop_le"},
            format="json",
        )
        self.assertEqual(r.status_code, 400, r.data)

        # Admin đổi lại đã đăng
        r = self.client_admin.patch(
            f"/api/bai-review/{bai.id}/trang-thai/",
            {"trang_thai": "da_dang"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)

        # Sau khi đã đăng, chủ bài sửa được
        r = self.client_a.patch(
            f"/api/bai-review/{bai.id}/",
            {"tieu_de": "Sửa sau khi admin duyệt"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)

    def test_chi_chu_bai_hoac_admin_duoc_sua(self):
        r = self.client_b.patch(
            f"/api/bai-review/{self.bai.id}/",
            {"tieu_de": "B sửa trộm"},
            format="json",
        )
        self.assertEqual(r.status_code, 403, r.data)

        r = self.client_a.patch(
            f"/api/bai-review/{self.bai.id}/",
            {"tieu_de": "A sửa bài mình"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)

        r = self.client_admin.post(f"/api/bai-review/{self.bai.id}/duyet/")
        self.assertEqual(r.status_code, 200, r.data)

    # ------------------------------------------------------------------
    # BÁO CÁO
    # ------------------------------------------------------------------
    def test_thanh_vien_gui_bao_cao_va_chi_admin_xem_duoc(self):
        # Thành viên A gửi báo cáo, cố gửi kèm nguoi_dung của B để mạo danh
        r = self.client_a.post(
            "/api/bao-cao/",
            {
                "nguoi_dung": self.b.id,
                "tieu_de": "Báo cáo nội dung xấu",
                "noi_dung": "Bài review có nội dung không phù hợp.",
                "trang_thai": "da_xu_ly",  # cố tự đặt trạng thái
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["nguoi_dung"], self.a.id)
        # Thành viên không được tự đánh dấu đã xử lý
        self.assertEqual(r.data["trang_thai"], "cho_xu_ly")

        bao_cao = BaoCao.objects.get()
        self.assertEqual(bao_cao.nguoi_dung_id, self.a.id)

        # Báo cáo còn "cho_xu_ly" -> thành viên chưa được xem
        r = self.client_a.get("/api/bao-cao/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["count"], 0)

        self.assertEqual(
            self.client_a.get(f"/api/bao-cao/{bao_cao.id}/").status_code, 404
        )
        self.assertEqual(
            self.client_b.get(f"/api/bao-cao/{bao_cao.id}/").status_code, 404
        )

        # Thành viên không được sửa/xóa
        self.assertEqual(
            self.client_a.delete(f"/api/bao-cao/{bao_cao.id}/").status_code,
            403,
        )
        self.assertEqual(
            self.client_a.patch(
                f"/api/bao-cao/{bao_cao.id}/",
                {"tieu_de": "Sửa trộm"},
                format="json",
            ).status_code,
            403,
        )

        # Admin xem được
        r = self.client_admin.get("/api/bao-cao/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["count"], 1)

        r = self.client_admin.get(f"/api/bao-cao/{bao_cao.id}/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["tieu_de"], "Báo cáo nội dung xấu")

        # Admin cập nhật trạng thái xử lý
        r = self.client_admin.patch(
            f"/api/bao-cao/{bao_cao.id}/",
            {"trang_thai": "da_xu_ly"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["trang_thai"], "da_xu_ly")

        bao_cao.refresh_from_db()
        self.assertEqual(bao_cao.trang_thai, "da_xu_ly")

        # A thấy báo cáo đã xử lý của chính mình
        r = self.client_a.get("/api/bao-cao/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["count"], 1)

        r = self.client_a.get(f"/api/bao-cao/{bao_cao.id}/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["trang_thai"], "da_xu_ly")

        # B không thấy báo cáo của A
        r = self.client_b.get("/api/bao-cao/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["count"], 0)
        self.assertEqual(
            self.client_b.get(f"/api/bao-cao/{bao_cao.id}/").status_code, 404
        )

    def test_khach_khong_gui_duoc_bao_cao(self):
        r = self.client_khach.post(
            "/api/bao-cao/",
            {"tieu_de": "Báo cáo", "noi_dung": "Nội dung"},
            format="json",
        )
        self.assertIn(r.status_code, (401, 403), r.data)
        self.assertEqual(BaoCao.objects.count(), 0)

    # ------------------------------------------------------------------
    # THẺ MÓN ĂN
    # ------------------------------------------------------------------
    def test_the_mon_an_trung_ten_va_quyen(self):
        r = self.client_a.post(
            "/api/the-mon-an/",
            # Cố gửi kèm nguoi_dung của B để mạo danh người tạo thẻ.
            {"ten_the": "Món mới", "nguoi_dung": self.b.id},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        the_id = r.data["id"]
        self.assertEqual(r.data["nguoi_dung"], self.a.id)
        self.assertEqual(TheMonAn.objects.get(pk=the_id).nguoi_dung_id, self.a.id)

        # Trùng tên, chỉ khác khoảng trắng/hoa thường
        r = self.client_a.post(
            "/api/the-mon-an/",
            {"ten_the": "  món mới  "},
            format="json",
        )
        self.assertEqual(r.status_code, 400, r.data)

        r = self.client_admin.post(
            "/api/the-mon-an/",
            {"ten_the": "Món mới"},
            format="json",
        )
        self.assertEqual(r.status_code, 400, r.data)

        # Thẻ khác tên vẫn tạo được (slug tự sinh)
        r = self.client_a.post(
            "/api/the-mon-an/",
            {"ten_the": "Món khác"},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)

        # Khách không được tạo thẻ
        r = self.client_khach.post(
            "/api/the-mon-an/",
            {"ten_the": "Thẻ khách"},
            format="json",
        )
        self.assertIn(r.status_code, (401, 403), r.data)

        # Thành viên khác (B) không được sửa thẻ của A
        r = self.client_b.patch(
            f"/api/the-mon-an/{the_id}/",
            {"ten_the": "B đổi tên trộm"},
            format="json",
        )
        self.assertEqual(r.status_code, 403, r.data)

        # Người tạo thẻ sửa được, nhưng không chuyển được quyền sở hữu.
        r = self.client_a.patch(
            f"/api/the-mon-an/{the_id}/",
            {"ten_the": "Món mới", "nguoi_dung": self.b.id},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["nguoi_dung"], self.a.id)
        self.assertEqual(TheMonAn.objects.get(pk=the_id).nguoi_dung_id, self.a.id)

        # Người tạo thẻ vẫn không được xóa thẻ (chỉ admin được xóa).
        r = self.client_a.delete(f"/api/the-mon-an/{the_id}/")
        self.assertEqual(r.status_code, 403, r.data)
        self.assertTrue(TheMonAn.objects.filter(pk=the_id).exists())

        # Admin sửa được
        r = self.client_admin.patch(
            f"/api/the-mon-an/{the_id}/",
            {"ten_the": "Món admin sửa"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(TheMonAn.objects.get(pk=the_id).ten_the, "Món admin sửa")

        # Admin xóa được
        r = self.client_admin.delete(f"/api/the-mon-an/{the_id}/")
        self.assertEqual(r.status_code, 204, r.data)
        self.assertFalse(TheMonAn.objects.filter(pk=the_id).exists())

    # ------------------------------------------------------------------
    # QUYỀN XEM DỮ LIỆU LIÊN QUAN ĐẾN BÀI REVIEW / BẢNG NỐI
    # ------------------------------------------------------------------
    def test_du_lieu_lien_quan_bai_chua_duyet_an_voi_nguoi_khac(self):
        pending = BaiReview.objects.create(
            nguoi_dung=self.a,
            nha_hang=self.nha_hang,
            tieu_de="Bài chờ duyệt có dữ liệu liên quan",
            noi_dung="Nội dung",
            trang_thai=BaiReview.TrangThai.CHO_DUYET,
        )

        # Tác giả tạo đủ dữ liệu liên quan trên bài chưa duyệt
        r = self.client_a.post(
            "/api/cham-diem/",
            {
                "bai_review": pending.id,
                "vi_giac": 5, "khong_gian": 5,
                "phuc_vu": 5, "gia_ca": 5,
            },
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        diem_id = r.data["id"]

        r = self.client_a.post(
            "/api/binh-luan/",
            {"bai_review": pending.id, "noi_dung": "Bình luận chờ duyệt"},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        binh_luan_id = r.data["id"]

        r = self.client_a.post(
            "/api/hinh-anh/",
            {"bai_review": pending.id, "hinh_anh": tao_anh_jpeg("pending.jpg")},
            format="multipart",
        )
        self.assertEqual(r.status_code, 201, r.data)
        anh_id = r.data["id"]

        r = self.client_a.post(
            "/api/luot-thich/",
            {"bai_review": pending.id},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        thich_id = r.data["id"]

        lien_quan = [
            ("cham-diem", diem_id),
            ("binh-luan", binh_luan_id),
            ("hinh-anh", anh_id),
        ]

        def kiem_tra_quyen_xem():
            # Bài review: khách/người khác không thấy
            self.assertEqual(
                self.client_khach.get(f"/api/bai-review/{pending.id}/").status_code,
                404,
            )
            self.assertEqual(
                self.client_b.get(f"/api/bai-review/{pending.id}/").status_code,
                404,
            )
            self.assertEqual(
                self.client_a.get(f"/api/bai-review/{pending.id}/").status_code,
                200,
            )
            self.assertEqual(
                self.client_admin.get(f"/api/bai-review/{pending.id}/").status_code,
                200,
            )

            for endpoint, obj_id in lien_quan:
                # Danh sách lọc theo bài: khách/thành viên khác rỗng
                for client in (self.client_khach, self.client_b):
                    r = client.get(f"/api/{endpoint}/?bai_review={pending.id}")
                    self.assertEqual(r.status_code, 200, r.data)
                    self.assertEqual(r.data["count"], 0, (endpoint, client, r.data))

                # Danh sách: tác giả và admin thấy
                for client in (self.client_a, self.client_admin):
                    r = client.get(f"/api/{endpoint}/?bai_review={pending.id}")
                    self.assertEqual(r.status_code, 200, r.data)
                    self.assertEqual(r.data["count"], 1, (endpoint, client, r.data))

                # Chi tiết: khách/thành viên khác 404
                for client in (self.client_khach, self.client_b):
                    self.assertEqual(
                        client.get(f"/api/{endpoint}/{obj_id}/").status_code,
                        404,
                    )
                self.assertEqual(
                    self.client_a.get(f"/api/{endpoint}/{obj_id}/").status_code,
                    200,
                )
                self.assertEqual(
                    self.client_admin.get(f"/api/{endpoint}/{obj_id}/").status_code,
                    200,
                )

        kiem_tra_quyen_xem()

        # Admin ẩn bài -> vẫn chỉ tác giả/admin thấy dữ liệu liên quan
        r = self.client_admin.patch(
            f"/api/bai-review/{pending.id}/trang-thai/",
            {"trang_thai": "an"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.data)
        kiem_tra_quyen_xem()

    def test_bang_noi_quan_yeu_thich_va_theo_doi_rieng_tu(self):
        r = self.client_a.post(
            "/api/quan-yeu-thich/",
            {"nha_hang": self.nha_hang.id},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        yeu_thich_id = r.data["id"]

        r = self.client_a.post(
            "/api/theo-doi/",
            {"nguoi_duoc_theo_doi": self.admin.id},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        theo_doi_id = r.data["id"]

        for endpoint in ("quan-yeu-thich", "theo-doi"):
            # Khách phải đăng nhập mới xem được bảng nối
            self.assertEqual(
                self.client_khach.get(f"/api/{endpoint}/").status_code, 401
            )

            # Thành viên B không thấy dữ liệu của A
            r = self.client_b.get(f"/api/{endpoint}/")
            self.assertEqual(r.status_code, 200, r.data)
            self.assertEqual(r.data["count"], 0, r.data)

            # A thấy dữ liệu của mình
            r = self.client_a.get(f"/api/{endpoint}/")
            self.assertEqual(r.status_code, 200, r.data)
            self.assertEqual(r.data["count"], 1, r.data)

            # Admin thấy tất cả
            r = self.client_admin.get(f"/api/{endpoint}/")
            self.assertEqual(r.status_code, 200, r.data)
            self.assertEqual(r.data["count"], 1, r.data)

        self.assertEqual(
            self.client_b.get(f"/api/quan-yeu-thich/{yeu_thich_id}/").status_code,
            404,
        )
        self.assertEqual(
            self.client_b.get(f"/api/theo-doi/{theo_doi_id}/").status_code,
            404,
        )
        self.assertEqual(
            self.client_a.get(f"/api/quan-yeu-thich/{yeu_thich_id}/").status_code,
            200,
        )
        self.assertEqual(
            self.client_a.get(f"/api/theo-doi/{theo_doi_id}/").status_code,
            200,
        )

    def test_luot_thich_rieng_tu(self):
        """Tác giả bài review + người thích + admin được xem; người khác thì không."""
        r = self.client_b.post(
            "/api/luot-thich/",
            {"bai_review": self.bai.id},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.data)
        thich_id = r.data["id"]

        # Khách phải đăng nhập
        self.assertEqual(
            self.client_khach.get("/api/luot-thich/").status_code, 401
        )

        # Tác giả bài review thấy lượt thích trên bài của mình
        r = self.client_a.get("/api/luot-thich/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["count"], 1, r.data)
        self.assertEqual(
            self.client_a.get(f"/api/luot-thich/{thich_id}/").status_code, 200
        )

        # Thành viên C không liên quan không thấy
        c = NguoiDung.objects.create_user(
            username="member_c",
            email="c@example.com",
            password="matkhau123",
        )
        client_c = APIClient()
        client_c.force_authenticate(c)

        r = client_c.get("/api/luot-thich/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["count"], 0, r.data)
        self.assertEqual(
            client_c.get(f"/api/luot-thich/{thich_id}/").status_code, 404
        )

        # Người thích thấy lượt thích của mình
        r = self.client_b.get("/api/luot-thich/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["count"], 1, r.data)
        self.assertEqual(
            self.client_b.get(f"/api/luot-thich/{thich_id}/").status_code, 200
        )

        # Admin thấy tất cả
        r = self.client_admin.get("/api/luot-thich/")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["count"], 1, r.data)
        self.assertEqual(
            self.client_admin.get(f"/api/luot-thich/{thich_id}/").status_code,
            200,
        )
