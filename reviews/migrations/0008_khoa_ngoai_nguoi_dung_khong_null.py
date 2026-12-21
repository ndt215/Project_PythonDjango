# Generated manually for the non-null owner fields (Django 6.1.2).
#
# Các cột nguoi_dung_id giờ là NOT NULL và dữ liệu cũ sẽ được xóa/reset DB,
# nên migration không cần giá trị mặc định hay data migration.

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("reviews", "0007_chu_so_huu_nha_hang_the_mon_an"),
    ]

    operations = [
        migrations.AlterField(
            model_name="nhahang",
            name="nguoi_dung",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="nha_hang_da_dang",
                to=settings.AUTH_USER_MODEL,
                verbose_name="Người đăng",
            ),
        ),
        migrations.AlterField(
            model_name="themonan",
            name="nguoi_dung",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="the_mon_an_da_tao",
                to=settings.AUTH_USER_MODEL,
                verbose_name="Người tạo",
            ),
        ),
        migrations.AlterField(
            model_name="chamdiem",
            name="nguoi_dung",
            field=models.ForeignKey(
                help_text="API luôn tự gán người chấm khi tạo.",
                on_delete=django.db.models.deletion.CASCADE,
                related_name="cham_diem",
                to=settings.AUTH_USER_MODEL,
                verbose_name="Người chấm",
            ),
        ),
        migrations.AlterField(
            model_name="hinhanh",
            name="nguoi_dung",
            field=models.ForeignKey(
                help_text="API luôn tự gán người tải ảnh khi tạo.",
                on_delete=django.db.models.deletion.CASCADE,
                related_name="hinh_anh",
                to=settings.AUTH_USER_MODEL,
                verbose_name="Người tải ảnh",
            ),
        ),
    ]
