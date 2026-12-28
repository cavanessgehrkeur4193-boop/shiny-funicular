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
    permissions = models.JSONField(
        default=list,
        blank=True,
        verbose_name="Permissions / 权限列表",
    )
    plain_password = models.CharField(
        max_length=128,
        blank=True,
        verbose_name="Plain password (admin view only) / 明文密码（仅管理员视图）",
    )

    class Meta:
        verbose_name = "User profile / 用户资料"
        verbose_name_plural = "User profiles / 用户资料"

    def __str__(self):
        return f"{self.user.username} - {self.role}"


class Hall(models.Model):
    MAX_HALLS = 25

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


class Exhibition(models.Model):
    """Тематическая выставка / 主题展览"""
    name = models.CharField(max_length=140, verbose_name="Exhibition name / 展览名称")
    code = models.CharField(max_length=30, unique=True, verbose_name="Exhibition code / 展览编号")
    category = models.CharField(max_length=50, blank=True, verbose_name="Category / 展览类型")
    hall = models.ForeignKey(
        Hall,
        on_delete=models.CASCADE,
        related_name="exhibitions",
        verbose_name="Hall / 所属展厅",
    )
    description = models.TextField(blank=True, verbose_name="Description / 介绍")
    start_date = models.DateField(verbose_name="Start date / 开始日期")
    end_date = models.DateField(verbose_name="End date / 结束日期")
    is_featured = models.BooleanField(default=False, verbose_name="Featured / 首页推荐")
    is_active = models.BooleanField(default=True, verbose_name="Active / 是否开放")

    class Meta:
        verbose_name = "Exhibition / 展览"
        verbose_name_plural = "Exhibitions / 展览"

    def __str__(self):
        return self.name


class Ticket(models.Model):
    """Тип билета, привязанный к выставке / 票种（关联具体展览）"""
    exhibition = models.ForeignKey(
        Exhibition,
        on_delete=models.CASCADE,
        related_name="tickets",
        verbose_name="Exhibition / 所属展览",
    )
    name = models.CharField(max_length=80, verbose_name="Ticket name / 票种名称")
    code = models.CharField(max_length=30, unique=True, verbose_name="Ticket code / 票种编号")
    ticket_type_code = models.CharField(
        max_length=20, default="adult", verbose_name="Ticket type / 票种类型",
    )
    price = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Price / 价格")
    description = models.TextField(blank=True, verbose_name="Description / 说明")
    is_active = models.BooleanField(default=True, verbose_name="Active / 是否可售")

    class Meta:
        verbose_name = "Ticket / 票种"
        verbose_name_plural = "Tickets / 票种"

    def __str__(self):
        return f"{self.name} ({self.price})"


class Order(models.Model):
    STATUS_CREATED = "created"
    STATUS_CONFIRMED = "confirmed"
    STATUS_CANCELLED = "cancelled"
    STATUS_REJECTED = "rejected"

    STATUS_CHOICES = [
        (STATUS_CREATED, "Created / 已创建"),
        (STATUS_CONFIRMED, "Confirmed / 已确认"),
        (STATUS_CANCELLED, "Cancelled / 已取消"),
        (STATUS_REJECTED, "Rejected / 已退回"),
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
    exhibition = models.ForeignKey(
        Exhibition,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="orders",
        verbose_name="Exhibition / 展览",
    )
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
        verbose_name="Ticket / 票种",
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
    ticket_type = models.CharField(
        max_length=30,
        default="adult",
        verbose_name="Ticket type / 票种",
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name="Quantity / 数量")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_CREATED,
        verbose_name="Status / 状态",
    )
    reject_reason = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Rejection reason / 退回理由",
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
    is_placed = models.BooleanField(default=False, verbose_name="Placed on map / 已拖入地图")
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


class Payment(models.Model):
    """Платёж по заказу / 订单支付（课程阶段模拟支付）"""
    STATUS_PAID = "paid"
    STATUS_PENDING = "pending"
    STATUS_REFUNDED = "refunded"
    STATUS_CHOICES = [
        (STATUS_PAID, "Paid / 已支付"),
        (STATUS_PENDING, "Pending / 待支付"),
        (STATUS_REFUNDED, "Refunded / 已退款"),
    ]

    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        related_name="payment",
        verbose_name="Order / 订单",
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Amount / 金额")
    method = models.CharField(max_length=40, default="mock", verbose_name="Method / 支付方式")
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PAID,
        verbose_name="Status / 支付状态",
    )
    paid_at = models.DateTimeField(auto_now_add=True, verbose_name="Paid at / 支付时间")

    class Meta:
        verbose_name = "Payment / 支付"
        verbose_name_plural = "Payments / 支付"

    def __str__(self):
        return f"Payment #{self.pk} - Order #{self.order_id}"


class Review(models.Model):
    """Отзыв посетителя о выставке или экспонате / 展览或展品评价"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="User / 用户",
    )
    exhibition = models.ForeignKey(
        Exhibition,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Exhibition / 展览",
    )
    exhibit = models.ForeignKey(
        Exhibit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviews",
        verbose_name="Exhibit / 展品",
    )
    rating = models.PositiveSmallIntegerField(default=5, verbose_name="Rating / 评分")
    comment = models.TextField(blank=True, verbose_name="Comment / 评论")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created at / 时间")

    class Meta:
        verbose_name = "Review / 评审"
        verbose_name_plural = "Reviews / 评审"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Review #{self.pk} - {self.exhibition.name}"
