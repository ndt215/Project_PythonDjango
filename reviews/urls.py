"""
Định tuyến API của app reviews.

Dùng DefaultRouter để tự sinh route chuẩn REST cho từng ViewSet.
Router cũng tạo sẵn trang gốc /api/ liệt kê tất cả endpoint (rất tiện để test).
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()

# Đăng ký endpoint tương ứng các bảng nghiệp vụ
router.register("nguoi-dung", views.NguoiDungViewSet, basename="nguoi-dung")
router.register("nha-hang", views.NhaHangViewSet, basename="nha-hang")
router.register("the-mon-an", views.TheMonAnViewSet, basename="the-mon-an")
router.register("bai-review", views.BaiReviewViewSet, basename="bai-review")
router.register("cham-diem", views.ChamDiemViewSet, basename="cham-diem")
router.register("hinh-anh", views.HinhAnhViewSet, basename="hinh-anh")
router.register("binh-luan", views.BinhLuanViewSet, basename="binh-luan")
router.register("luot-thich", views.LuotThichViewSet, basename="luot-thich")
router.register(
    "quan-yeu-thich",
    views.QuanYeuThichViewSet,
    basename="quan-yeu-thich",
)
router.register("theo-doi", views.TheoDoiViewSet, basename="theo-doi")
# [MOI] Báo cáo: thành viên gửi, chỉ admin xem
router.register("bao-cao", views.BaoCaoViewSet, basename="bao-cao")

urlpatterns = [
    path("dang-ky/", views.DangKyView.as_view(), name="dang-ky"),
    path("dang-nhap/", views.DangNhapView.as_view(), name="dang-nhap"),
    path("dang-xuat/", views.DangXuatView.as_view(), name="dang-xuat"),
    path("ho-so/", views.HoSoView.as_view(), name="ho-so"),
    path("tong-quan/", views.TongQuanView.as_view(), name="tong-quan"),
    path("", include(router.urls)),
]
