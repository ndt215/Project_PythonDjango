"""
API Views cho app reviews.

Giai đoạn khung dự án, mỗi bảng dùng ModelViewSet để có sẵn đủ 5 thao tác
CRUD (List / Create / Retrieve / Update / Destroy) mà không phải viết nhiều code:

    GET    /api/nha-hang/          -> Danh sách (có phân trang)
    POST   /api/nha-hang/          -> Tạo mới
    GET    /api/nha-hang/{id}/     -> Xem chi tiết
    PUT    /api/nha-hang/{id}/     -> Cập nhật toàn bộ
    PATCH  /api/nha-hang/{id}/     -> Cập nhật một phần
    DELETE /api/nha-hang/{id}/     -> Xóa

Tài liệu: https://www.django-rest-framework.org/api-guide/viewsets/
"""
from django.db import transaction
from django.db.models import Q #query,hỗ trợ thêm OR với NOT
from django.db.models.deletion import ProtectedError

from rest_framework.decorators import action #hỗ trợ viết thêm api mong muốn

from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import SAFE_METHODS, AllowAny, IsAuthenticated
from .permissions import (
    ChuBaiDaDangHoacQuanTri,
    ChuSoHuuHoacQuanTri,
    LaQuanTriVien,
    la_quan_tri,
)

#Hỗ trợ viết 1 API cụ thể,URL tự viết bằng path
from rest_framework import generics

from .serializers import DangNhapSerializer
from .serializers import DangKySerializer

from rest_framework.authtoken.models import Token


from rest_framework import filters, viewsets
from rest_framework.response import Response

from rest_framework.views import APIView

from .models import (
    BaiReview,
    BaoCao,
    BinhLuan,
    ChamDiem,
    HinhAnh,
    LuotThich,
    NguoiDung,
    NhaHang,
    QuanYeuThich,
    TheMonAn,
    TheoDoi,
)
from .serializers import (
    BaiReviewSerializer,
    BaoCaoSerializer,
    BinhLuanSerializer,
    ChamDiemSerializer,
    HinhAnhSerializer,
    LuotThichSerializer,
    NguoiDungSerializer,
    NhaHangSerializer,
    QuanYeuThichSerializer,
    TheMonAnSerializer,
    TheoDoiSerializer,
)


# ===========================================================================
# HÀM DÙNG CHUNG: LỌC DỮ LIỆU LIÊN QUAN ĐẾN BÀI REVIEW
# [MOI 2026-12-20]
# - Admin: thấy tất cả.
# - Khách: chỉ dữ liệu của bài đã đăng (da_dang).
# - Thành viên: bài đã đăng + bài của chính mình (kể cả chờ duyệt/ẩn).
# ===========================================================================
def loc_theo_bai_review(queryset, user):
    if not user.is_authenticated:
        return queryset.filter(bai_review__trang_thai="da_dang")

    if la_quan_tri(user):
        return queryset

    return queryset.filter(
        Q(bai_review__trang_thai="da_dang")
        | Q(bai_review__nguoi_dung=user)
    )


# ===========================================================================
# NGƯỜI DÙNG
# ===========================================================================
class NguoiDungViewSet(viewsets.ModelViewSet):
    """CRUD người dùng + tìm kiếm theo tên/username/email."""

    queryset = NguoiDung.objects.all().order_by("-ngay_tao")
    serializer_class = NguoiDungSerializer

    permission_classes = [LaQuanTriVien]

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    #Bộ lọc áp dụng lên queryset
    search_fields = ["username", "ho_ten", "email"]
    ordering_fields = ["ngay_tao", "username"]

    def destroy(self, request, *args, **kwargs):
        """
        Xóa người dùng nhưng GIỮ LẠI tài nguyên dùng chung:
        - Nhà hàng / thẻ món ăn do người này đăng được chuyển quyền sở hữu
          sang admin đang thực hiện thao tác xóa.
        - Dữ liệu cá nhân của người dùng (bài review, điểm, ảnh, bình luận,
          lượt thích, bookmark, theo dõi, báo cáo, token) vẫn bị xóa theo
          CASCADE như bình thường.

        Toàn bộ nằm trong một transaction: nếu xóa người dùng thất bại thì
        việc chuyển quyền sở hữu cũng được rollback.
        """
        with transaction.atomic():
            nguoi_dung = self.get_object()
            admin_id = request.user.pk

            if nguoi_dung.pk != admin_id:
                NhaHang.objects.filter(nguoi_dung_id=nguoi_dung.pk).update(
                    nguoi_dung_id=admin_id
                )
                TheMonAn.objects.filter(nguoi_dung_id=nguoi_dung.pk).update(
                    nguoi_dung_id=admin_id
                )

            try:
                return super().destroy(request, *args, **kwargs)
            except ProtectedError:
                # Ví dụ admin tự xóa tài khoản của mình khi đang sở hữu quán/thẻ.
                raise ValidationError(
                    {
                        "chi_tiet": (
                            "Không thể xóa người dùng vì vẫn còn tài nguyên dùng chung "
                            "không thể chuyển quyền sở hữu. Hãy xử lý dữ liệu đó trước."
                        )
                    }
                )


# ===========================================================================
# NHÀ HÀNG
# ===========================================================================
class NhaHangViewSet(viewsets.ModelViewSet):
    """CRUD nhà hàng + tìm kiếm theo tên, địa chỉ, quận, thành phố."""

    queryset = NhaHang.objects.all()
    serializer_class = NhaHangSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["ten_quan", "dia_chi", "quan_huyen", "thanh_pho"]
    ordering_fields = ["ten_quan", "gia_tu", "ngay_tao"]

    def get_queryset(self):
        """Hỗ trợ lọc nhanh: /api/nha-hang/?loai_am_thuc=hai_san"""
        queryset = super().get_queryset()
        loai_am_thuc = self.request.query_params.get("loai_am_thuc")

        if loai_am_thuc:
            queryset = queryset.filter(loai_am_thuc=loai_am_thuc)

        return queryset

    def perform_create(self, serializer):
        # [MOI 2026-12-21] Lưu người đăng để chỉ họ (hoặc admin) được sửa quán.
        serializer.save(nguoi_dung=self.request.user)

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [AllowAny()]
        if self.request.method in ("POST","PATCH","PUT") :
            return [ChuSoHuuHoacQuanTri()]
        return [LaQuanTriVien()]



# ===========================================================================
# THẺ MÓN ĂN
# ===========================================================================
class TheMonAnViewSet(viewsets.ModelViewSet):
    """CRUD thẻ món ăn: ai cũng đọc; thành viên được tạo mới; admin sửa/xóa."""

    queryset = TheMonAn.objects.all()
    serializer_class = TheMonAnSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["ten_the"]

    def perform_create(self, serializer):
        # [MOI 2026-12-21] Lưu người tạo để chỉ họ (hoặc admin) được sửa thẻ.
        serializer.save(nguoi_dung=self.request.user)

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [AllowAny()]
        if self.request.method in ("POST","PATCH","PUT") :
            return [ChuSoHuuHoacQuanTri()]
        return [LaQuanTriVien()]



# ===========================================================================
# BÀI REVIEW
# ===========================================================================
class BaiReviewViewSet(viewsets.ModelViewSet):
    """CRUD bài review, kèm điểm, ảnh và danh sách thẻ."""

    queryset = BaiReview.objects.select_related(
        "nguoi_dung",
        "nha_hang",
    ).prefetch_related(
        "the_mon_an",
        "hinh_anh",
        # [MOI] nạp sẵn điểm + người chấm để tránh N+1 query
        "danh_sach_cham_diem__nguoi_dung",
    )
    serializer_class = BaiReviewSerializer
    # [SUA 2026-12-13] Chủ bài chỉ được sửa/xóa khi bài đã duyệt.
    permission_classes = [ChuBaiDaDangHoacQuanTri]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["tieu_de", "noi_dung", "nha_hang__ten_quan"]
    ordering_fields = ["ngay_tao", "diem_trung_binh", "luot_thich"]

    def get_queryset(self):
        """
        Lọc theo bài đã đăng và theo khóa ngoại:
            /api/bai-review/?nha_hang=1
            /api/bai-review/?nguoi_dung=2
            /api/bai-review/?trang_thai=da_dang
        """
        queryset = super().get_queryset()
        user = self.request.user

        # 1. Lọc theo vai trò
        if not la_quan_tri(user):
            if user.is_authenticated:
                queryset = queryset.filter(
                    Q(trang_thai="da_dang") | Q(nguoi_dung=user)
                )
            else:
                queryset = queryset.filter(trang_thai="da_dang")


        nha_hang_id = self.request.query_params.get("nha_hang")
        if nha_hang_id:
            queryset = queryset.filter(nha_hang_id=nha_hang_id)

        nguoi_dung_id = self.request.query_params.get("nguoi_dung")
        if nguoi_dung_id:
            queryset = queryset.filter(nguoi_dung_id=nguoi_dung_id)

        trang_thai = self.request.query_params.get("trang_thai")
        if trang_thai:
            queryset = queryset.filter(trang_thai=trang_thai)

        return queryset

    def perform_create(self, serializer):
        serializer.save(nguoi_dung=self.request.user)

    @action(
        detail=True, #False thì không cần truyen pk trên URL POST method
        methods=["post"],
        permission_classes=[LaQuanTriVien],
        #Action cho phép truyền các thuộc tính của API views ở đây là permission nếu
        #api đang thiết lập khác các thuộc tính của classView đang viết
    )
    def duyet(self, request, pk=None):
        bai = self.get_object()
        bai.trang_thai = BaiReview.TrangThai.DA_DANG
        bai.save(update_fields=["trang_thai"])
        return Response({"trang_thai": bai.trang_thai})

    @action(
        detail=True,
        methods=["patch"],
        url_path="trang-thai",
        permission_classes=[LaQuanTriVien],
    )
    def doi_trang_thai(self, request, pk=None):
        """
        [MOI 2026-12-13] Admin đổi trạng thái bài review.
        PATCH /api/bai-review/{id}/trang-thai/
        Body: {"trang_thai": "cho_duyet|da_dang|an"}
        """
        bai = self.get_object()
        trang_thai = request.data.get("trang_thai")

        if trang_thai not in BaiReview.TrangThai.values:
            raise ValidationError(
                {
                    "trang_thai": (
                        "Trạng thái không hợp lệ. "
                        "Chọn: cho_duyet, da_dang hoặc an."
                    )
                }
            )

        bai.trang_thai = trang_thai
        bai.save(update_fields=["trang_thai"])
        return Response({"trang_thai": bai.trang_thai})


# ===========================================================================
# CHẤM ĐIỂM
# [SUA 2026-11-17] Mọi thành viên đã đăng nhập đều được chấm điểm.
# Trước đây code chặn "chỉ chấm bài của mình" vì model là OneToOne.
# ===========================================================================
class ChamDiemViewSet(viewsets.ModelViewSet):
    """CRUD điểm đánh giá (mỗi người chấm một bài một lần)."""

    queryset = ChamDiem.objects.select_related("bai_review", "nguoi_dung")
    serializer_class = ChamDiemSerializer
    permission_classes = [ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        """Lọc theo quyền xem bài review rồi theo ?bai_review="""
        queryset = super().get_queryset()
        # [SUA 2026-12-20] Chỉ thấy điểm của bài được phép xem
        queryset = loc_theo_bai_review(queryset, self.request.user)

        bai_review_id = self.request.query_params.get("bai_review")# Lấy value từ key=bai_review sau ?

        if bai_review_id: #chỉ khi người dùng truyền tham số trên đường dẫn thì bai_rv_id có giá trị
            queryset = queryset.filter(bai_review_id=bai_review_id)
            #SELECT * FROM cham_diem WHERE bai_review_id = 1

        return queryset

    def perform_create(self, serializer):
        bai = serializer.validated_data["bai_review"]

        # [MOI] Chỉ chấm bài đã đăng; tác giả/admin được chấm bài của mình
        if (
            bai.trang_thai != BaiReview.TrangThai.DA_DANG
            and not la_quan_tri(self.request.user)
            and bai.nguoi_dung_id != self.request.user.id
        ):
            raise PermissionDenied("Chỉ được chấm điểm bài đã đăng.")

        # [MOI] Chặn chấm trùng (UniqueConstraint cũng chặn, nhưng trả 400 đẹp hơn)
        if ChamDiem.objects.filter(
            bai_review=bai, nguoi_dung=self.request.user
        ).exists():
            raise ValidationError(
                {"chi_tiet": "Bạn đã chấm điểm bài này rồi."}
            )

        # [SUA] Tự gán người chấm, không tin dữ liệu client
        serializer.save(nguoi_dung=self.request.user)


# ===========================================================================
# HÌNH ẢNH
# [SUA 2026-11-17] Mọi thành viên đã đăng nhập đều được tải ảnh lên.
# Ảnh do ai tải thì người đó (hoặc admin) được sửa/xóa.
# ===========================================================================
class HinhAnhViewSet(viewsets.ModelViewSet):
    """Tải lên và quản lý ảnh của bài review (multipart/form-data)."""

    queryset = HinhAnh.objects.select_related("bai_review", "nguoi_dung")
    serializer_class = HinhAnhSerializer
    permission_classes = [ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        """Lọc ảnh theo quyền xem bài review và ?bai_review="""
        queryset = super().get_queryset()
        # [SUA 2026-12-20] Khách + thành viên khác không thấy ảnh bài chờ duyệt/ẩn
        queryset = loc_theo_bai_review(queryset, self.request.user)

        bai_review_id = self.request.query_params.get("bai_review")

        if bai_review_id:
            queryset = queryset.filter(bai_review_id=bai_review_id)

        return queryset

    def perform_create(self, serializer):
        # [SUA 2026-11-20] Chỉ người đăng bài mới được tải ảnh lên bài của mình.
        # Quản trị viên vẫn được phép (để hỗ trợ/kiểm duyệt).
        bai = serializer.validated_data["bai_review"]

        if (
            not la_quan_tri(self.request.user)
            and bai.nguoi_dung_id != self.request.user.id
        ):
            raise PermissionDenied(
                "Chỉ người đăng bài mới được tải ảnh lên bài của mình."
            )

        serializer.save(nguoi_dung=self.request.user)


# ===========================================================================
# BÌNH LUẬN
# ===========================================================================
class BinhLuanViewSet(viewsets.ModelViewSet):
    """CRUD bình luận, lọc được theo bài review."""

    queryset = BinhLuan.objects.select_related("nguoi_dung", "bai_review")
    serializer_class = BinhLuanSerializer
    permission_classes = [ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        queryset = super().get_queryset()
        # [SUA 2026-12-20] Lọc theo quyền xem bài review (không chỉ khách)
        queryset = loc_theo_bai_review(queryset, self.request.user)

        bai_review_id = self.request.query_params.get("bai_review")
        if bai_review_id:
            queryset = queryset.filter(bai_review_id=bai_review_id)

        return queryset

    def perform_create(self, serializer):
        bai = serializer.validated_data["bai_review"]
        if (
            bai.trang_thai != BaiReview.TrangThai.DA_DANG
            and not la_quan_tri(self.request.user)
            and bai.nguoi_dung_id != self.request.user.id
        ):
            raise PermissionDenied("Chỉ được bình luận bài đã đăng.")

        serializer.save(nguoi_dung=self.request.user)


# ===========================================================================
# CÁC BẢNG NỐI
# ===========================================================================
class LuotThichViewSet(viewsets.ModelViewSet):
    """Thích / bỏ thích bài review (mỗi người - mỗi bài chỉ một bản ghi)."""

    queryset = LuotThich.objects.select_related("nguoi_dung", "bai_review")
    serializer_class = LuotThichSerializer
    # [SUA 2026-12-20] Lượt thích là dữ liệu riêng tư: chỉ chủ hoặc admin xem
    permission_classes = [IsAuthenticated, ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        """
        Admin thấy tất cả.
        Thành viên thấy:
        - lượt thích của chính mình;
        - lượt thích trên bài review do chính mình đăng.
        """
        queryset = super().get_queryset()
        user = self.request.user

        if not user.is_authenticated:
            return queryset.none()

        if not la_quan_tri(user):
            queryset = queryset.filter(
                Q(nguoi_dung=user) | Q(bai_review__nguoi_dung=user)
            )

        bai_review_id = self.request.query_params.get("bai_review")
        if bai_review_id:
            queryset = queryset.filter(bai_review_id=bai_review_id)

        return queryset

    def perform_create(self, serializer):
        bai = serializer.validated_data["bai_review"]

        if (
            bai.trang_thai != BaiReview.TrangThai.DA_DANG
            and not la_quan_tri(self.request.user)
            and bai.nguoi_dung_id != self.request.user.id
        ):
            raise PermissionDenied("Chỉ được thích bài đã đăng.")

        if LuotThich.objects.filter(
            nguoi_dung=self.request.user, bai_review=bai
        ).exists():
            raise ValidationError({"chi_tiet": "Bạn đã thích bài này rồi."})

        serializer.save(nguoi_dung=self.request.user)


class QuanYeuThichViewSet(viewsets.ModelViewSet):
    """Lưu / bỏ lưu nhà hàng yêu thích."""

    queryset = QuanYeuThich.objects.select_related("nguoi_dung", "nha_hang")
    serializer_class = QuanYeuThichSerializer
    # [SUA 2026-12-20] Không công khai bookmark của người khác
    permission_classes = [IsAuthenticated, ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        """Admin thấy tất cả; thành viên chỉ thấy bookmark của mình."""
        queryset = super().get_queryset()
        user = self.request.user

        if not user.is_authenticated:
            return queryset.none()

        if la_quan_tri(user):
            return queryset

        return queryset.filter(nguoi_dung=user)

    def perform_create(self, serializer):
        nha_hang = serializer.validated_data["nha_hang"]

        if QuanYeuThich.objects.filter(
            nguoi_dung=self.request.user, nha_hang=nha_hang
        ).exists():
            raise ValidationError(
                {"chi_tiet": "Bạn đã lưu quán này vào yêu thích rồi."}
            )

        serializer.save(nguoi_dung=self.request.user)


class TheoDoiViewSet(viewsets.ModelViewSet):
    """Theo dõi / bỏ theo dõi người dùng khác."""

    queryset = TheoDoi.objects.select_related(
        "nguoi_theo_doi", "nguoi_duoc_theo_doi"
    )
    serializer_class = TheoDoiSerializer
    # [SUA 2026-12-20] Không công khai quan hệ theo dõi của người khác
    permission_classes = [IsAuthenticated, ChuSoHuuHoacQuanTri]

    def get_queryset(self):
        """Admin thấy tất cả; thành viên thấy quan hệ mình theo dõi hoặc được theo dõi."""
        queryset = super().get_queryset()
        user = self.request.user

        if not user.is_authenticated:
            return queryset.none()

        if la_quan_tri(user):
            return queryset

        return queryset.filter(
            Q(nguoi_theo_doi=user) | Q(nguoi_duoc_theo_doi=user)
        )

    def perform_create(self, serializer):
        nguoi_duoc_theo_doi = serializer.validated_data["nguoi_duoc_theo_doi"]

        if nguoi_duoc_theo_doi == self.request.user:
            raise ValidationError(
                {"chi_tiet": "Bạn không thể tự theo dõi chính mình."}
            )

        if TheoDoi.objects.filter(
            nguoi_theo_doi=self.request.user,
            nguoi_duoc_theo_doi=nguoi_duoc_theo_doi,
        ).exists():
            raise ValidationError(
                {"chi_tiet": "Bạn đã theo dõi người dùng này rồi."}
            )

        serializer.save(nguoi_theo_doi=self.request.user)


# ===========================================================================
# BÁO CÁO
# Người dùng đã đăng nhập được gửi báo cáo; chỉ admin được xem/sửa/xóa.
# ===========================================================================
class BaoCaoViewSet(viewsets.ModelViewSet):
    """
    - Ai cũng đăng nhập được gửi báo cáo (POST).
    - Thành viên chỉ xem được báo cáo CỦA MÌNH ở trạng thái "Đã xử lý".
    - Admin xem/sửa/xóa tất cả báo cáo.
    """

    queryset = BaoCao.objects.select_related("nguoi_dung")
    serializer_class = BaoCaoSerializer

    def get_permissions(self):
        # Được xem danh sách/chi tiết (nội dung được lọc ở get_queryset)
        if self.action in ("create", "list", "retrieve"):
            return [IsAuthenticated()]
        return [LaQuanTriVien()]

    def get_queryset(self):
        """
        Admin: thấy tất cả, lọc được ?trang_thai=...
        Thành viên: chỉ thấy báo cáo do chính mình gửi và đã xử lý.
        """
        queryset = super().get_queryset()
        user = self.request.user

        if not user.is_authenticated:
            return queryset.none()

        if not la_quan_tri(user):
            queryset = queryset.filter(
                nguoi_dung=user,
                trang_thai=BaoCao.TrangThai.DA_XU_LY,
            )

        trang_thai = self.request.query_params.get("trang_thai")
        if trang_thai:
            queryset = queryset.filter(trang_thai=trang_thai)

        return queryset

    def perform_create(self, serializer):
        # Server tự gán người báo cáo; thành viên không được tự đặt trạng thái
        serializer.save(
            nguoi_dung=self.request.user,
            trang_thai=BaoCao.TrangThai.CHO_XU_LY,
        )


# ===========================================================================
# ENDPOINT TỔNG QUAN (dễ kiểm tra API đã chạy hay chưa)
# ===========================================================================
class TongQuanView(APIView):
    """
    GET /api/tong-quan/

    Trả về số lượng bản ghi của 10 bảng, giúp người mới kiểm tra nhanh
    dữ liệu mẫu sau khi chạy migrate.
    """
    permission_classes = [LaQuanTriVien]

    def get(self, request):
        du_lieu = {
            "nguoi_dung": NguoiDung.objects.count(),
            "nha_hang": NhaHang.objects.count(),
            "the_mon_an": TheMonAn.objects.count(),
            "bai_review": BaiReview.objects.count(),
            "cham_diem": ChamDiem.objects.count(),
            "hinh_anh": HinhAnh.objects.count(),
            "binh_luan": BinhLuan.objects.count(),
            "luot_thich": LuotThich.objects.count(),
            "quan_yeu_thich": QuanYeuThich.objects.count(),
            "theo_doi": TheoDoi.objects.count(),
            "bao_cao": BaoCao.objects.count(),
        }

        return Response(
            {
                "thong_bao": "API Măm Măm Food Review đang hoạt động.",
                "so_luong_ban_ghi": du_lieu,
            }
        )


class DangNhapView(APIView): #Chỉ cần thiết lập post không cần CRUD nên khỏi Create apiView
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = DangNhapSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]

        token, _ = Token.objects.get_or_create(user=user)

        return Response(
            {
                "token": token.key,
                "nguoi_dung": NguoiDungSerializer(user).data,
            }
        )

class DangKyView(generics.CreateAPIView):
    # CreateAPIView giúp serializer tự validate và trả JSON cho Postman.
    serializer_class = DangKySerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        #get tự động lưu context chứa request phục vụ các serializer khác

        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)

        return Response(
            {
                "token": token.key,
                "nguoi_dung": NguoiDungSerializer(user).data,
            },
            status=201,
        )

class DangXuatView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # [SUA 2026-12-14] Đã bỏ SessionAuthentication/Browsable API cho API.
        # Đăng xuất API = xóa token trong bảng authtoken_token.
        # Đăng xuất trang Django Admin dùng /admin/logout/ (session riêng).
        if request.auth is not None:
            request.auth.delete()

        return Response({"thong_bao": "Đăng xuất thành công."})

class HoSoView(APIView):
    '''HỒ sơ người dùng'''
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(NguoiDungSerializer(request.user).data)
