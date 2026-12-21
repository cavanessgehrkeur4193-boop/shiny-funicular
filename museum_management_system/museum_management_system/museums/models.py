from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    ROLE_VISITOR = "visitor"
    ROLE_STAFF = "staff"
    ROLE_ADMIN = "admin"

    ROLE_CHOICES = [
        (ROLE_VISITOR, " Visitor / 游客"),
        (ROLE_STAFF, " Museum staff / 博物馆员工"),
        (ROLE_ADMIN, " Administrator / 管理员"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="User / 用户",
    )
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=ROLE_VISITOR,
        verbose_name="Role / 角色",
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Phone / 电话",
    )

    class Meta:
        verbose_name = "User profile / 用户资料"
        verbose_name_plural = "User profiles / 用户资料"

    def __str__(self):
        return f"{self.user.username} - {self.role}"


class Hall(models.Model):
    name = models.CharField(max_length=100, verbose_name="Hall name / 展厅名称")
    code = models.CharField(max_length=30, unique=True, verbose_name="Hall code / 展厅编号")
    description = models.TextField(blank=True, verbose_name="Description / 描述")
    floor = models.CharField(max_length=30, blank=True, verbose_name="Floor / 楼层")
    image_url = models.CharField(max_length=255, blank=True, verbose_name="Image URL / 图片地址")
    map_x = models.IntegerField(default=50, verbose_name="Map X / 地图横坐标")
    map_y = models.IntegerField(default=50, verbose_name="Map Y / 地图纵坐标")
    is_active = models.BooleanField(default=True, verbose_name="Active / 是否开放")

    class Meta:
        verbose_name = "Hall / 展厅"
        verbose_name_plural = "Halls / 展厅"

    def __str__(self):
        return self.name


class Exhibit(models.Model):
    hall = models.ForeignKey(
        Hall,
        on_delete=models.CASCADE,
        related_name="exhibits",
        verbose_name="Hall / 所属展厅",
    )
    name = models.CharField(max_length=120, verbose_name="Exhibit name / 展品名称")
    code = models.CharField(max_length=30, unique=True, verbose_name="Exhibit code / 展品编号")
    dynasty = models.CharField(max_length=60, blank=True, verbose_name="Dynasty / 朝代")
    description = models.TextField(blank=True, verbose_name="Description / 介绍")
    image_url = models.CharField(max_length=255, blank=True, verbose_name="Image URL / 图片地址")
    audio_url = models.CharField(max_length=255, blank=True, verbose_name="Audio URL / 音频地址")
    is_published = models.BooleanField(default=True, verbose_name="Published / 是否发布")

    class Meta:
        verbose_name = "Exhibit / 展品"
        verbose_name_plural = "Exhibits / 展品"

    def __str__(self):
        return self.name


class Order(models.Model):
    STATUS_CREATED = "created"
    STATUS_CONFIRMED = "confirmed"
    STATUS_CANCELLED = "cancelled"

    STATUS_CHOICES = [
        (STATUS_CREATED, "Created / 已创建"),
        (STATUS_CONFIRMED, "Confirmed / 已确认"),
        (STATUS_CANCELLED, "Cancelled / 已取消"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders",
        verbose_name="User / 用户",
    )
    hall = models.ForeignKey(
        Hall,
        on_delete=models.PROTECT,
        related_name="orders",
        verbose_name="Hall / 展厅",
    )
    exhibit = models.ForeignKey(
        Exhibit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        verbose_name="Exhibit / 展品",
    )
    visit_date = models.DateField(verbose_name="Visit date / 参观日期")
    time_slot = models.CharField(max_length=50, verbose_name="Time slot / 时间段")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Quantity / 数量")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_CREATED,
        verbose_name="Status / 状态",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created at / 创建时间")

    class Meta:
        verbose_name = "Order / 订单"
        verbose_name_plural = "Orders / 订单"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk} - {self.user.username}"


class MapMarker(models.Model):
    hall = models.OneToOneField(
        Hall,
        on_delete=models.CASCADE,
        related_name="map_marker",
        verbose_name="Hall / 展厅",
    )
    avatar_url = models.CharField(max_length=255, blank=True, verbose_name="Avatar URL / 头像地址")
    label_x = models.IntegerField(default=50, verbose_name="Label X / 标牌横坐标")
    label_y = models.IntegerField(default=50, verbose_name="Label Y / 标牌纵坐标")
    short_description = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Short description / 简短说明",
    )

    class Meta:
        verbose_name = "Map marker / 地图标注"
        verbose_name_plural = "Map markers / 地图标注"

    def __str__(self):
        return f"Marker - {self.hall.name}"
