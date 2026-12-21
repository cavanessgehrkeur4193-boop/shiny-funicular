from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import redirect, render

from .decorators import admin_required, staff_required, visitor_required
from .forms import RegisterForm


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
    """Вход в систему. / 系统登录。"""
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            auth_login(request, form.get_user())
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


# Пользовательские страницы / 用户端页面
home = page(
    "Главная / 首页",
    "Здесь посетитель входит в систему музея. / 游客从这里进入博物馆系统。",
    [],
    template="museums/home.html",
)

hall_list = page(
    "Список залов / 展厅列表",
    "Все залы музея. / 博物馆的所有展厅。",
    [],
    template="museums/hall_list.html",
)

hall_detail = page(
    "Детали зала / 展厅详情",
    "Подробная информация об одном зале. / 单个展厅的详细信息。",
    [],
    template="museums/hall_detail.html",
)

exhibit_list = page(
    "Список экспонатов / 展品列表",
    "Каталог экспонатов музея. / 展品目录。",
    [],
    template="museums/exhibit_list.html",
)

exhibit_detail = page(
    "Детали экспоната / 展品详情",
    "Информация об экспонате и аудиогид. / 展品信息和语音导览。",
    [],
    template="museums/exhibit_detail.html",
)

order_create = page(
    "Создание заказа / 创建订单",
    "Форма бронирования посещения. / 参观预约表单。",
    [],
    template="museums/order_create.html",
)

order_list = page(
    "Мои заказы / 我的订单",
    "Заказы, созданные посетителем. / 游客创建的订单。",
    [],
    template="museums/order_list.html",
)

profile = page(
    "Профиль / 个人中心",
    "Профиль пользователя. / 用户个人中心。",
    [],
    template="museums/profile.html",
)

map_page = page(
    "Интерактивная карта / 互动地图",
    "Статичное изображение в виде 3D-карты с наклоном 47°. / 用静态图片模拟 47 度 3D 地图。",
    [
        "фиксированный наклон 47° / 固定 47 度",
        "масштабирование и перетаскивание / 缩放和拖拽",
        "вертикальные таблички залов / 垂直展厅标牌",
    ],
    template="museums/map.html",
)

# Административные страницы / 管理端页面
management_home = page(
    "Главная админки / 管理首页",
    "Главная страница для сотрудника музея и администратора. / 博物馆员工和管理员的管理首页。",
    [],
    template="museums/management_home.html",
)

management_halls = page(
    "Управление залами / 展厅管理",
    "Создание и изменение залов. / 新增和修改展厅。",
    [],
    template="museums/management_halls.html",
)

management_exhibits = page(
    "Управление экспонатами / 展品管理",
    "Изменение данных экспонатов. / 修改展品信息。",
    [],
    template="museums/management_exhibits.html",
)

management_orders = page(
    "Управление заказами / 订单管理",
    "Обработка заказов и смена статуса. / 处理订单和修改状态。",
    [],
    template="museums/management_orders.html",
)

management_markers = page(
    "Метки карты / 地图标注管理",
    "Положение меток, аватары и описания. / 标注位置、头像和说明。",
    [],
    template="museums/management_markers.html",
)

management_users = page(
    "Пользователи и роли / 用户与角色",
    "Управление пользователями и ролями. / 用户与角色管理。",
    [],
    template="museums/management_users.html",
)

management_stats = page(
    "Статистика / 统计",
    "Простая статистика заказов. / 简单订单统计。",
    [],
    template="museums/management_stats.html",
)

# Ограничение доступа по ролям / 按角色限制访问
# Пользовательские страницы require login / 用户端页面要求登录
order_create = visitor_required(order_create)
order_list = visitor_required(order_list)
profile = visitor_required(profile)

# Страницы управления — сотрудник и администратор / 管理端页面 — 员工和管理员
management_home = staff_required(management_home)
management_halls = staff_required(management_halls)
management_exhibits = staff_required(management_exhibits)
management_orders = staff_required(management_orders)
management_markers = staff_required(management_markers)
management_stats = staff_required(management_stats)

# Пользователи и роли — только администратор / 用户与角色 — 仅管理员
management_users = admin_required(management_users)
