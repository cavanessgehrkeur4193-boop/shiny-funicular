import os
import secrets
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.db.models import ProtectedError
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from .decorators import admin_required, staff_required, visitor_required
from .forms import AdminAccountCreateForm, HallCreateForm, RegisterForm
from .models import Exhibit, Exhibition, Hall, MapMarker, Order, Payment, Review, Ticket, UserProfile


def register(request):
    """Регистрация нового пользователя. / 新用户注册。"""
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("login")
    else:
        form = RegisterForm()
    return render(
        request,
        "museums/register.html",
        {
            "form": form,
            "title": "Регистрация / 注册",
            "description": "Создание учётной записи посетителя или сотрудника. / 创建游客或员工账号。",
        },
    )


def login(request):
    """Вход посетителя и сотрудника. / 游客与员工登录。"""
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            profile = getattr(user, "profile", None)
            if profile and profile.role == UserProfile.ROLE_ADMIN:
                form.add_error(
                    None,
                    "Администратор входит через отдельную страницу. / 管理员请从「管理员登录？」入口登录。",
                )
            else:
                auth_login(request, user)
                return redirect("profile")
    else:
        form = AuthenticationForm()
    return render(
        request,
        "museums/login.html",
        {
            "form": form,
            "title": "Вход / 登录",
            "description": "Вход в систему по логину и паролю. / 用账号密码登录系统。",
        },
    )


def admin_login(request):
    """Отдельный вход только для администратора. / 管理员专属登录（仅用户名与密码）。"""
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            profile = getattr(user, "profile", None)
            if profile and profile.role == UserProfile.ROLE_ADMIN:
                auth_login(request, user)
                return redirect("admin_accounts")
            form.add_error(
                None,
                "Доступ только для администратора. / 仅管理员账号可从此入口登录。",
            )
    else:
        form = AuthenticationForm()
    return render(
        request,
        "museums/admin_login.html",
        {
            "form": form,
            "title": "Вход администратора / 管理员登录",
            "description": "Вход по имени пользователя и паролю. Регистрация администратора недоступна. / 仅用用户名和密码登录，管理员不可注册。",
            "hide_register": True,
        },
    )


def logout_view(request):
    """Выход из системы. / 退出登录。"""
    auth_logout(request)
    return redirect("home")


def page(title, description, features, template="museums/prototype.html"):
    """Создаёт view, который открывает отдельный шаблон страницы.

    创建 view，打开对应的独立页面模板。
    """
    def view(request, **kwargs):
        context = {
            "title": title,
            "description": description,
            "features": features,
        }
        # Пробрасываем параметры URL (hall_id, exhibit_id) в шаблон.
        # 把 URL 参数（hall_id、exhibit_id）传进模板。
        context.update(kwargs)
        return render(request, template, context)

    return view


DEFAULT_AVATAR_IMG = "/static/museums/img/default_avatar.png"
DEFAULT_HALL_IMG = "/static/museums/img/default_hall.png"


def _is_staff_user(request):
    """Проверка роли сотрудника музея. / 判断当前用户是否为博物馆员工。"""
    if not request.user.is_authenticated:
        return False
    profile = getattr(request.user, "profile", None)
    return bool(profile and profile.role == UserProfile.ROLE_STAFF)


def _ensure_marker(hall):
    """Готовит аватар зала для карты при создании зала.
    新建展厅时自动生成可拖入地图的展馆头像。
    """
    marker, created = MapMarker.objects.get_or_create(hall=hall)
    if created:
        marker.label_x = hall.map_x
        marker.label_y = hall.map_y
        marker.avatar_url = DEFAULT_AVATAR_IMG
        marker.short_description = (hall.description or "")[:200]
        marker.is_placed = False
        marker.save()
    return marker


def hall_list(request):
    """Список залов; сотрудник добавляет, изменяет и удаляет залы. / 展厅列表；员工增删改。"""
    halls = Hall.objects.all().order_by("code")
    is_staff = _is_staff_user(request)
    error = ""
    if request.method == "POST" and not is_staff:
        return HttpResponseForbidden("Недостаточно прав. / 权限不足。")
    if is_staff and request.method == "POST":
        action = request.POST.get("action")
        if action == "delete_hall_row":
            hall = get_object_or_404(Hall, pk=request.POST.get("hall_id"))
            try:
                hall.delete()
                return redirect("hall_list")
            except ProtectedError:
                error = (
                    "Нельзя удалить зал, связанный с заказами. "
                    "/ 存在关联订单的展厅不能删除。"
                )
        elif action == "create_hall_row":
            code = request.POST.get("code", "").strip()
            name = request.POST.get("name", "").strip()
            try:
                map_x = int(request.POST.get("map_x", 50))
                map_y = int(request.POST.get("map_y", 50))
            except (TypeError, ValueError):
                map_x, map_y = None, None
            problems = []
            if Hall.objects.count() >= Hall.MAX_HALLS:
                problems.append("Достигнут лимит: не более {} залов. / 已达上限：最多 {} 个展厅。".format(
                    Hall.MAX_HALLS, Hall.MAX_HALLS))
            if not code or not name:
                problems.append("Код и название обязательны. / 编号与名称必填。")
            elif Hall.objects.filter(code=code).exists():
                problems.append("Такой код уже существует. / 编号已存在。")
            if map_x is None or map_y is None:
                problems.append("Координаты должны быть числами. / 坐标必须是数字。")
            if problems:
                error = " ".join(problems)
            else:
                hall = Hall.objects.create(
                    code=code,
                    name=name,
                    floor=request.POST.get("floor", "").strip(),
                    description=request.POST.get("description", "").strip(),
                    map_x=map_x,
                    map_y=map_y,
                    is_active=bool(request.POST.get("is_active")),
                )
                _ensure_marker(hall)
                return redirect("hall_list")
        elif action == "edit_hall_row":
            hall = get_object_or_404(Hall, pk=request.POST.get("hall_id"))
            code = request.POST.get("code", "").strip()
            name = request.POST.get("name", "").strip()
            try:
                map_x = int(request.POST.get("map_x", 50))
                map_y = int(request.POST.get("map_y", 50))
            except (TypeError, ValueError):
                map_x, map_y = None, None
            problems = []
            if not code or not name:
                problems.append("Код и название обязательны. / 编号与名称必填。")
            elif Hall.objects.filter(code=code).exclude(pk=hall.pk).exists():
                problems.append("Такой код уже существует. / 编号已存在。")
            if map_x is None or map_y is None:
                problems.append("Координаты должны быть числами. / 坐标必须是数字。")
            if problems:
                error = " ".join(problems)
            else:
                hall.code = code
                hall.name = name
                hall.floor = request.POST.get("floor", "").strip()
                hall.description = request.POST.get("description", "").strip()
                hall.map_x = map_x
                hall.map_y = map_y
                hall.is_active = bool(request.POST.get("is_active"))
                hall.save()
                return redirect("hall_list")
    return render(
        request,
        "museums/hall_list.html",
        {
            "title": "Список залов / 展厅列表",
            "description": "Все залы музея. / 博物馆的所有展厅。",
            "halls": halls,
            "hall_limit": Hall.MAX_HALLS,
            "is_staff": is_staff,
            "error": error,
        },
    )


def hall_detail(request, hall_id):
    """Детали зала из БД. / 从数据库读取的展厅详情。"""
    hall = get_object_or_404(Hall, pk=hall_id)
    return render(
        request,
        "museums/hall_detail.html",
        {
            "title": "Детали зала / 展厅详情",
            "description": "Подробная информация об одном зале. / 单个展厅的详细信息。",
            "hall": hall,
            "exhibits": hall.exhibits.all().order_by("code"),
            "hall_id": hall_id,
        },
    )


def exhibit_list(request):
    """Список экспонатов; сотрудник добавляет, изменяет и удаляет экспонаты. / 展品列表；员工增删改。"""
    exhibits = Exhibit.objects.select_related("hall").all().order_by("code")
    halls = Hall.objects.all().order_by("code")
    is_staff = _is_staff_user(request)
    error = ""
    if request.method == "POST" and not is_staff:
        return HttpResponseForbidden("Недостаточно прав. / 权限不足。")
    if is_staff and request.method == "POST":
        action = request.POST.get("action")
        if action == "delete_exhibit_row":
            exhibit = get_object_or_404(Exhibit, pk=request.POST.get("exhibit_id"))
            try:
                exhibit.delete()
                return redirect("exhibit_list")
            except ProtectedError:
                error = "Нельзя удалить экспонат, связанный с заказами. / 存在关联订单的展品不能删除。"
        elif action == "create_exhibit_row":
            code = request.POST.get("code", "").strip()
            name = request.POST.get("name", "").strip()
            problems = []
            if not code or not name:
                problems.append("Код и название обязательны. / 编号与名称必填。")
            elif Exhibit.objects.filter(code=code).exists():
                problems.append("Такой код уже существует. / 编号已存在。")
            try:
                hall = Hall.objects.get(pk=request.POST.get("hall"))
            except (Hall.DoesNotExist, ValueError):
                hall = None
                problems.append("Зал не найден. / 展厅不存在。")
            if problems:
                error = " ".join(problems)
            else:
                Exhibit.objects.create(
                    code=code, name=name, hall=hall,
                    dynasty=request.POST.get("dynasty", "").strip(),
                    description=request.POST.get("description", "").strip(),
                    image_url=request.POST.get("image_url", "").strip(),
                    audio_url=request.POST.get("audio_url", "").strip(),
                    is_published=bool(request.POST.get("is_published")),
                )
                return redirect("exhibit_list")
        elif action == "edit_exhibit_row":
            exhibit = get_object_or_404(Exhibit, pk=request.POST.get("exhibit_id"))
            code = request.POST.get("code", "").strip()
            name = request.POST.get("name", "").strip()
            problems = []
            if not code or not name:
                problems.append("Код и название обязательны. / 编号与名称必填。")
            elif Exhibit.objects.filter(code=code).exclude(pk=exhibit.pk).exists():
                problems.append("Такой код уже существует. / 编号已存在。")
            try:
                hall = Hall.objects.get(pk=request.POST.get("hall"))
            except (Hall.DoesNotExist, ValueError):
                hall = None
                problems.append("Зал не найден. / 展厅不存在。")
            if problems:
                error = " ".join(problems)
            else:
                exhibit.code = code
                exhibit.name = name
                exhibit.hall = hall
                exhibit.dynasty = request.POST.get("dynasty", "").strip()
                exhibit.description = request.POST.get("description", "").strip()
                exhibit.image_url = request.POST.get("image_url", "").strip()
                exhibit.audio_url = request.POST.get("audio_url", "").strip()
                exhibit.is_published = bool(request.POST.get("is_published"))
                exhibit.save()
                return redirect("exhibit_list")
    return render(
        request,
        "museums/exhibit_list.html",
        {
            "title": "Список экспонатов / 展品列表",
            "description": "Каталог экспонатов музея. / 展品目录。",
            "exhibits": exhibits,
            "halls": halls,
            "is_staff": is_staff,
            "error": error,
        },
    )


DEFAULT_EXHIBIT_IMG = "/static/museums/img/default_exhibit.png"
EXHIBIT_UPLOAD_DIR = settings.BASE_DIR / "museums" / "static" / "museums" / "uploads"
EXHIBIT_UPLOAD_URL = "/static/museums/uploads/"
MAX_EXHIBIT_IMAGE_BYTES = 5 * 1024 * 1024
IMAGE_SIGNATURES = {
    ".png": lambda b: b.startswith(b"\x89PNG\r\n\x1a\n"),
    ".jpg": lambda b: b.startswith(b"\xff\xd8\xff"),
    ".jpeg": lambda b: b.startswith(b"\xff\xd8\xff"),
    ".gif": lambda b: b.startswith((b"GIF87a", b"GIF89a")),
    ".webp": lambda b: b.startswith(b"RIFF") and b[8:12] == b"WEBP",
}


def _save_exhibit_image(exhibit, uploaded):
    """Сохранить загруженное фото экспоната и вернуть его URL.
    保存展品上传图片并返回可访问的 URL。
    """
    ext = os.path.splitext(uploaded.name or "")[1].lower()
    if ext not in IMAGE_SIGNATURES:
        raise ValueError(
            "Допустимы только PNG, JPG, JPEG, GIF, WEBP. / 仅支持 PNG、JPG、JPEG、GIF、WEBP 图片。"
        )
    if uploaded.size > MAX_EXHIBIT_IMAGE_BYTES:
        raise ValueError(
            "Файл слишком большой (максимум 5 МБ). / 文件过大（最大 5 MB）。"
        )
    head = uploaded.read(16)
    uploaded.seek(0)
    if not IMAGE_SIGNATURES[ext](head):
        raise ValueError(
            "Файл не является изображением. / 文件内容不是有效图片。"
        )
    os.makedirs(EXHIBIT_UPLOAD_DIR, exist_ok=True)
    filename = "exhibit_{}_{}{}".format(
        exhibit.pk, secrets.token_hex(6), ext
    )
    with open(EXHIBIT_UPLOAD_DIR / filename, "wb+") as dest:
        for chunk in uploaded.chunks():
            dest.write(chunk)
    old = exhibit.image_url or ""
    if old.startswith(EXHIBIT_UPLOAD_URL):
        old_path = settings.BASE_DIR / "museums" / "static" / old[len("/static/"):]
        if old_path.is_file():
            old_path.unlink()
    return EXHIBIT_UPLOAD_URL + filename


def exhibit_detail(request, exhibit_id):
    """Детали экспоната с фото справа и загрузкой фото сотрудником.
    展品详情；右侧显示图片，员工可上传新图片。
    """
    exhibit = get_object_or_404(
        Exhibit.objects.select_related("hall"), pk=exhibit_id
    )
    is_staff = _is_staff_user(request)
    error = ""
    if request.method == "POST":
        if not is_staff:
            return HttpResponseForbidden("Недостаточно прав. / 权限不足。")
        if request.POST.get("action") == "upload_image":
            uploaded = request.FILES.get("image")
            if not uploaded:
                error = "Выберите файл изображения. / 请选择要上传的图片文件。"
            else:
                try:
                    exhibit.image_url = _save_exhibit_image(exhibit, uploaded)
                    exhibit.save(update_fields=["image_url"])
                    return redirect("exhibit_detail", exhibit_id=exhibit.pk)
                except ValueError as exc:
                    error = str(exc)
    return render(
        request,
        "museums/exhibit_detail.html",
        {
            "title": "Детали экспоната / 展品详情",
            "description": "Информация об экспонате, фото и аудиогид. / 展品信息、图片与语音导览。",
            "exhibit": exhibit,
            "exhibit_id": exhibit_id,
            "image_url": exhibit.image_url or DEFAULT_EXHIBIT_IMG,
            "is_staff": is_staff,
            "error": error,
        },
    )


# Пользовательские страницы / 用户端页面
home = page(
    "Главная / 首页",
    "Здесь посетитель входит в систему музея. / 游客从这里进入博物馆系统。",
    [],
    template="museums/home.html",
)

TIME_SLOTS = ("09:00-12:00", "12:00-15:00", "15:00-18:00")
REJECT_REASON_PRESETS = (
    "Продажи закончились / 已售完",
    "Зал на техническом обслуживании / 展厅维护中",
    "Выбранное время недоступно / 所选时段不可预约",
    "Экспозиция временно закрыта / 展陈临时关闭",
)
REJECT_REASON_OTHER = "Другая причина / 其他原因"


@visitor_required
def order_create(request):
    """Создание заказа посетителем в веб-версии. / 游客在网页端提交订单。"""
    halls = Hall.objects.filter(is_active=True).order_by("code")
    error = ""
    if request.method == "POST":
        problems = []
        try:
            hall = Hall.objects.get(pk=request.POST.get("hall"), is_active=True)
        except (Hall.DoesNotExist, ValueError, TypeError):
            hall = None
            problems.append("Выберите открытый зал. / 请选择开放中的展厅。")
        try:
            visit_date = date.fromisoformat(request.POST.get("visit_date", "").strip())
        except ValueError:
            visit_date = None
            problems.append("Укажите корректную дату. / 请选择正确的参观日期。")
        time_slot = request.POST.get("time_slot", "").strip()
        if time_slot not in TIME_SLOTS:
            problems.append("Выберите временной интервал. / 请选择参观时间段。")
        try:
            quantity = int(request.POST.get("quantity", "1").strip())
            if quantity < 1 or quantity > 20:
                raise ValueError
        except ValueError:
            quantity = 1
            problems.append("Количество должно быть от 1 до 20. / 数量需为 1 到 20。")
        if problems:
            error = " ".join(problems)
        else:
            Order.objects.create(
                user=request.user,
                hall=hall,
                visit_date=visit_date,
                time_slot=time_slot,
                quantity=quantity,
                ticket_type="adult",
                status=Order.STATUS_CREATED,
            )
            return redirect("order_list")
    return render(
        request,
        "museums/order_create.html",
        {
            "title": "Создание заказа / 创建订单",
            "description": "Форма бронирования посещения. / 参观预约表单。",
            "halls": halls,
            "time_slots": TIME_SLOTS,
            "today": date.today().isoformat(),
            "error": error,
        },
    )


@visitor_required
def order_list(request):
    """Заказы текущего пользователя, включая причину возврата. / 当前用户的订单及退回理由。"""
    orders = Order.objects.filter(user=request.user).select_related(
        "hall", "exhibition", "ticket", "exhibit"
    ).order_by("-created_at")
    return render(
        request,
        "museums/order_list.html",
        {
            "title": "Мои заказы / 我的订单",
            "description": "Заказы, созданные пользователем, и решения сотрудника. / 本人订单及员工审核结果。",
            "orders": orders,
        },
    )

profile = page(
    "Профиль / 个人中心",
    "Профиль пользователя. / 用户个人中心。",
    [],
    template="museums/profile.html",
)

def _auto_route(markers):
    """Автоматический маршрут от входа по ближайшему залу.
    从入口出发按最近邻自动生成参观路线。
    """
    stops = [{"name": "Вход / 入口", "x": 50, "y": 92, "entrance": True}]
    remaining = list(markers)
    current = (50, 92)
    while remaining:
        nxt = min(remaining, key=lambda m: (m["x"] - current[0]) ** 2 + (m["y"] - current[1]) ** 2)
        stops.append(nxt)
        remaining.remove(nxt)
        current = (nxt["x"], nxt["y"])
    return stops


def map_page(request):
    """Интерактивная карта 47°: вертикальные аватары, перетаскивание и автомаршрут.
    47° 互动地图：头像垂直斜面、拖入放置、自动生成路线。
    """
    is_staff = _is_staff_user(request)
    error = ""
    saved = ""
    if request.method == "POST":
        if not is_staff:
            return HttpResponseForbidden("Недостаточно прав. / 权限不足。")
        action = request.POST.get("action")
        if action == "place_marker":
            hall = get_object_or_404(Hall, pk=request.POST.get("hall_id"), is_active=True)
            try:
                x = int(request.POST.get("x", ""))
                y = int(request.POST.get("y", ""))
            except (TypeError, ValueError):
                x, y = None, None
            if x is None or y is None or not (5 <= x <= 95 and 5 <= y <= 95):
                error = (
                    "Координаты должны быть числами от 5 до 95. "
                    "/ 坐标需为 5 到 95 之间的数字。"
                )
            else:
                marker = _ensure_marker(hall)
                marker.label_x, marker.label_y, marker.is_placed = x, y, True
                if not marker.avatar_url:
                    marker.avatar_url = DEFAULT_AVATAR_IMG
                marker.save()
                hall.map_x, hall.map_y = x, y
                hall.save(update_fields=["map_x", "map_y"])
                saved = (
                    "Аватар размещён на карте, маршрут перестроен автоматически. "
                    "/ 头像已放置，路线已自动更新。"
                )
        elif action == "unplace_marker":
            marker = get_object_or_404(MapMarker, hall_id=request.POST.get("hall_id"))
            marker.is_placed = False
            marker.save(update_fields=["is_placed"])
            saved = (
                "Аватар возвращён в панель, маршрут перестроен автоматически. "
                "/ 头像已移回待放区，路线已自动更新。"
            )
    halls = Hall.objects.filter(is_active=True).order_by("code")
    markers, dock = [], []
    for h in halls:
        m = _ensure_marker(h)
        item = {
            "hallId": h.pk,
            "code": h.code,
            "name": h.name,
            "x": m.label_x,
            "y": m.label_y,
            "avatar": m.avatar_url or DEFAULT_AVATAR_IMG,
            "desc": m.short_description or (h.description or "")[:120],
            "url": "/halls/{}/".format(h.pk),
        }
        (markers if m.is_placed else dock).append(item)
    route = _auto_route(markers)
    return render(
        request,
        "museums/map.html",
        {
            "title": "Интерактивная карта / 互动地图",
            "description": "Статичное изображение в виде 3D-карты с наклоном 47°. / 用静态图片模拟 47 度 3D 地图。",
            "features": [
                "фиксированный наклон 47° / 固定 47 度",
                "масштабирование и перетаскивание / 缩放和拖拽",
                "вертикальные аватары и автоматический маршрут / 垂直头像与自动路线",
            ],
            "is_staff": is_staff,
            "markers": markers,
            "dock": dock,
            "route": route,
            "error": error,
            "saved": saved,
        },
    )

# Административные страницы / 管理端页面
management_home = page(
    "Главная админки / 管理首页",
    "Главная страница для сотрудника музея и администратора. / 博物馆员工和管理员的管理首页。",
    [],
    template="museums/management_home.html",
)

@staff_required
def management_halls(request):
    """Список залов и создание нового зала (до 25). / 展厅列表与创建（上限 25）。"""
    halls = Hall.objects.all().order_by("code")
    hall_count = halls.count()
    hall_limit = Hall.MAX_HALLS
    form = HallCreateForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        hall = form.save()
        _ensure_marker(hall)
        return redirect("management_halls")
    return render(
        request,
        "museums/management_halls.html",
        {
            "title": "Управление залами / 展厅管理",
            "description": "Просмотр и создание залов музея. / 查看与创建博物馆展厅。",
            "halls": halls,
            "hall_count": hall_count,
            "hall_limit": hall_limit,
            "form": form,
        },
    )

management_exhibits = page(
    "Управление экспонатами / 展品管理",
    "Изменение данных экспонатов. / 修改展品信息。",
    [],
    template="museums/management_exhibits.html",
)

@staff_required
def management_orders(request):
    """Заказы всех аккаунтов: подтвердить или вернуть с причиной.
    所有账号提交的订单：员工可通过或退回并给出理由。
    """
    status_choices = Order.STATUS_CHOICES
    valid_statuses = {s for s, _ in status_choices}
    status_filter = request.GET.get("status", "").strip()
    if status_filter not in valid_statuses:
        status_filter = ""
    orders = Order.objects.select_related(
        "user", "hall", "exhibition", "ticket", "exhibit"
    ).order_by("-created_at")
    if status_filter:
        orders = orders.filter(status=status_filter)
    error = ""
    if request.method == "POST":
        action = request.POST.get("action")
        order = get_object_or_404(Order, pk=request.POST.get("order_id"))
        if action == "approve":
            if order.status == Order.STATUS_CANCELLED:
                error = (
                    "Заказ, отменённый пользователем, нельзя подтвердить. "
                    "/ 用户已取消的订单不能通过。"
                )
            else:
                order.status = Order.STATUS_CONFIRMED
                order.reject_reason = ""
                order.save(update_fields=["status", "reject_reason"])
                return redirect("management_orders")
        elif action == "reject":
            if order.status == Order.STATUS_CANCELLED:
                error = (
                    "Заказ, отменённый пользователем, нельзя вернуть. "
                    "/ 用户已取消的订单不能退回。"
                )
            else:
                preset = request.POST.get("reason_preset", "").strip()
                custom = request.POST.get("reason_custom", "").strip()
                reason = custom or ("" if preset == REJECT_REASON_OTHER else preset)
                if not reason:
                    error = (
                        "Укажите причину возврата (например: продажи закончились, "
                        "зал на техническом обслуживании). "
                        "/ 请填写退回理由（如：已售完、展厅维护中）。"
                    )
                elif len(reason) > 200:
                    error = (
                        "Причина слишком длинная (до 200 символов). "
                        "/ 退回理由不能超过 200 字。"
                    )
                else:
                    order.status = Order.STATUS_REJECTED
                    order.reject_reason = reason
                    order.save(update_fields=["status", "reject_reason"])
                    return redirect("management_orders")
    counts = {s: Order.objects.filter(status=s).count() for s in valid_statuses}
    status_filters = [
        {"code": code, "label": label, "count": counts[code]}
        for code, label in status_choices
    ]
    return render(
        request,
        "museums/management_orders.html",
        {
            "title": "Управление заказами / 订单管理",
            "description": "Обработка заказов всех учётных записей: подтвердить или вернуть с причиной. / 处理所有账号提交的订单：通过或退回并说明理由。",
            "orders": orders,
            "counts": counts,
            "status_filters": status_filters,
            "status_choices": status_choices,
            "status_filter": status_filter,
            "reject_presets": REJECT_REASON_PRESETS,
            "reject_other": REJECT_REASON_OTHER,
            "error": error,
        },
    )

@staff_required
def management_markers(request):
    """Настройка аватаров залов на карте. / 展厅地图头像与坐标管理。"""
    error = ""
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "save_marker":
            hall = get_object_or_404(Hall, pk=request.POST.get("hall_id"), is_active=True)
            try:
                x = int(request.POST.get("label_x", ""))
                y = int(request.POST.get("label_y", ""))
            except (TypeError, ValueError):
                x, y = None, None
            if x is None or y is None or not (5 <= x <= 95 and 5 <= y <= 95):
                error = "Координаты X / Y: числа от 5 до 95. / X、Y 需为 5 到 95 的数字。"
            else:
                marker = _ensure_marker(hall)
                marker.label_x, marker.label_y = x, y
                marker.avatar_url = request.POST.get("avatar_url", "").strip() or DEFAULT_AVATAR_IMG
                marker.short_description = request.POST.get("short_description", "").strip()[:200]
                marker.is_placed = bool(request.POST.get("is_placed"))
                marker.save()
                hall.map_x, hall.map_y = x, y
                hall.save(update_fields=["map_x", "map_y"])
                return redirect("management_map_markers")
    rows = []
    for h in Hall.objects.filter(is_active=True).order_by("code"):
        m = _ensure_marker(h)
        rows.append({"hall": h, "marker": m})
    return render(
        request,
        "museums/management_markers.html",
        {
            "title": "Метки карты / 地图标注管理",
            "description": "Положение меток, аватары и описания. / 标注位置、头像和说明。",
            "rows": rows,
            "error": error,
        },
    )

@admin_required
def management_users(request):
    """Старый адрес раздела пользователей. / 旧的用户管理入口，转到账号管理页。"""
    return redirect("admin_accounts")


@admin_required
def admin_accounts(request):
    """Создание и редактирование аккаунтов прямо в списке. / 在账号列表内新增与修改账号。"""
    users = User.objects.select_related("profile").order_by("id")
    is_create_post = request.method == "POST" and request.POST.get("action") == "create"
    create_form = AdminAccountCreateForm(request.POST if is_create_post else None)
    error = ""

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "create" and create_form.is_valid():
            create_form.save()
            return redirect("admin_accounts")

        if action == "edit_row":
            target = get_object_or_404(User, pk=request.POST.get("user_id"))
            username = request.POST.get("username", "").strip()
            role = request.POST.get("role", "")
            email = request.POST.get("email", "").strip()
            phone = request.POST.get("phone", "").strip()
            is_active = bool(request.POST.get("is_active"))
            new_pwd = request.POST.get("password", "").strip()
            valid_roles = (
                UserProfile.ROLE_VISITOR,
                UserProfile.ROLE_STAFF,
                UserProfile.ROLE_ADMIN,
            )
            problems = []
            if not username:
                problems.append("Имя пользователя обязательно. / 用户名必填。")
            elif User.objects.filter(username=username).exclude(pk=target.pk).exists():
                problems.append("Такое имя уже занято. / 用户名已存在。")
            if role not in valid_roles:
                problems.append("Недопустимая роль. / 角色无效。")
            if new_pwd and len(new_pwd) < 8:
                problems.append("Пароль должен быть не короче 8 символов. / 密码至少 8 位。")
            if target.pk == request.user.pk and (
                role != UserProfile.ROLE_ADMIN or not is_active
            ):
                problems.append(
                    "Нельзя понизить или отключить собственный аккаунт. "
                    "/ 不能降级或停用当前管理员自己的账号。"
                )
            if problems:
                error = " ".join(problems)
            else:
                target.username = username
                target.email = email
                target.is_active = is_active
                if new_pwd:
                    target.set_password(new_pwd)
                target.save()
                profile, _ = UserProfile.objects.get_or_create(user=target)
                profile.role = role
                profile.phone = phone
                if new_pwd:
                    profile.plain_password = new_pwd
                profile.save()
                return redirect("admin_accounts")

    return render(
        request,
        "museums/admin_accounts.html",
        {
            "title": "Управление аккаунтами / 账号管理",
            "description": "Добавление и изменение аккаунтов всех ролей прямо в списке. / 在列表中直接增加与修改所有角色的账号。",
            "users": users,
            "create_form": create_form,
            "error": error,
        },
    )

def management_stats(request):
    """Статистика посещений и продаж из реальных таблиц БД. / 基于真实数据的参观与售票统计。"""
    orders = Order.objects.select_related("hall", "exhibition", "ticket")
    by_hall = {}
    by_exhibition = {}
    by_ticket_type = {}
    tickets_sold = 0
    for o in orders:
        by_hall[o.hall.name] = by_hall.get(o.hall.name, 0) + 1
        if o.exhibition_id:
            by_exhibition[o.exhibition.name] = by_exhibition.get(o.exhibition.name, 0) + 1
        by_ticket_type[o.ticket_type] = by_ticket_type.get(o.ticket_type, 0) + o.quantity
        tickets_sold += o.quantity
    paid_amount = sum((p.amount for p in Payment.objects.all()), Decimal("0.00"))
    return render(
        request,
        "museums/management_stats.html",
        {
            "title": "Статистика / 统计",
            "description": "Статистика посещений и продаж по данным базы. / 基于数据库真实数据的参观与售票统计。",
            "orders_total": orders.count(),
            "orders_created": orders.filter(status=Order.STATUS_CREATED).count(),
            "orders_confirmed": orders.filter(status=Order.STATUS_CONFIRMED).count(),
            "orders_cancelled": orders.filter(status=Order.STATUS_CANCELLED).count(),
            "orders_rejected": orders.filter(status=Order.STATUS_REJECTED).count(),
            "exhibits_total": Exhibit.objects.count(),
            "exhibitions_total": Exhibition.objects.count(),
            "tickets_total": Ticket.objects.count(),
            "tickets_sold": tickets_sold,
            "payments_total": Payment.objects.count(),
            "reviews_total": Review.objects.count(),
            "paid_amount": paid_amount,
            "by_hall": sorted(by_hall.items(), key=lambda kv: -kv[1]),
            "by_exhibition": sorted(by_exhibition.items(), key=lambda kv: -kv[1]),
            "by_ticket_type": sorted(by_ticket_type.items(), key=lambda kv: -kv[1]),
        },
    )

# Ограничение доступа по ролям / 按角色限制访问
# Пользовательские страницы require login / 用户端页面要求登录
# (order_create / order_list декорированы при объявлении / 已在定义处加装饰器)
profile = visitor_required(profile)

# Страницы управления — сотрудник и администратор / 管理端页面 — 员工和管理员
management_home = staff_required(management_home)
management_exhibits = staff_required(management_exhibits)
# management_orders декорирован при объявлении / 已在定义处加装饰器
management_markers = staff_required(management_markers)
management_stats = staff_required(management_stats)

# Управление аккаунтами — только администратор / 账号管理 — 仅管理员
# (декоратор @admin_required применён при объявлении / 装饰器已加在函数定义处)
