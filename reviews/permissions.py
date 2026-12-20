from rest_framework.permissions import SAFE_METHODS, BasePermission


def la_quan_tri(user):
    """Quản trị viên = superuser HOẶC staff HOẶC vai_tro quản trị."""
    return bool(
        user
        and user.is_authenticated
        and (
            user.is_superuser
            or user.is_staff
            or getattr(user, "vai_tro", "") == "quan_tri_vien"
        )
    )


class LaQuanTriVien(BasePermission):
    """Chỉ quản trị viên."""

    message = "Chỉ quản trị viên mới được thực hiện thao tác này."

    def has_permission(self, request, view):
        return la_quan_tri(request.user)


class ChuSoHuuHoacQuanTri(BasePermission):
    """
    - Ai cũng đọc được (GET).
    - Phải đăng nhập mới được ghi.
    - Chỉ chủ sở hữu hoặc quản trị viên mới được sửa/xóa.
    """

    message = "Bạn chỉ được thay đổi dữ liệu của chính mình."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if la_quan_tri(request.user):
            return True

        # Chủ sở hữu trực tiếp
        chu_so_huu_id = getattr(obj, "nguoi_dung_id", None)

        # Bảng TheoDoi dùng tên khác
        if chu_so_huu_id is None:
            chu_so_huu_id = getattr(obj, "nguoi_theo_doi_id", None)

        # HinhAnh / ChamDiem: chủ sở hữu nằm ở bài review.
        # Chú ý: TheMonAn có quan hệ ngược tên bai_review (ManyRelatedManager),
        # không phải FK tới BaiReview — phải kiểm tra kiểu trước khi đọc.
        if chu_so_huu_id is None:
            bai_review = getattr(obj, "bai_review", None)
            if bai_review is not None and hasattr(bai_review, "nguoi_dung_id"):
                chu_so_huu_id = bai_review.nguoi_dung_id

        return chu_so_huu_id == request.user.id


class ChuBaiDaDangHoacQuanTri(BasePermission):
    """
    [MOI 2026-12-13] Quyền riêng cho bài review:
    - Ai cũng đọc được.
    - Phải đăng nhập mới được tạo.
    - Chủ bài chỉ được sửa/xóa khi bài đã ở trạng thái "da_dang".
    - Quản trị viên được sửa/xóa mọi trạng thái.
    """

    message = "Chỉ được sửa/xóa bài review đã được duyệt."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        if la_quan_tri(request.user):
            return True

        if obj.nguoi_dung_id != request.user.id:
            self.message = "Bạn chỉ được thay đổi bài review của chính mình."
            return False

        if obj.trang_thai != "da_dang":
            self.message = (
                "Chỉ được sửa/xóa bài review khi bài đã được duyệt."
            )
            return False

        return True