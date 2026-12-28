# -*- coding: utf-8 -*-
"""JSON API для Android-клиента / 面向 Android 客户端的 JSON 接口.

Все ответы имеют единый вид: {"code": 0, "message": "...", "data": ...}.
Авторизация: заголовок Authorization: Token <token> / 请求头携带 Token。
Токен подписан SECRET_KEY, таблица в БД не требуется / 签名令牌无需新增数据表。
"""
import hashlib
import hmac
import json
import time
from datetime import date

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Exhibit, Exhibition, Hall, MapMarker, Order, Payment, Review, Ticket, UserProfile

TOKEN_TTL = 7 * 24 * 3600  # 7 дней / 7 天
User = get_user_model()


def ok(data=None, message="ok", status=200):
    return JsonResponse({"code": 0, "message": message, "data": data}, status=status)


def err(message, status=400, code=1):
    return JsonResponse({"code": code, "message": message, "data": None}, status=status)


def _sign(payload):
    secret = settings.SECRET_KEY.encode("utf-8")
    return hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()[:24]


def issue_token(user):
    ts = str(int(time.time()))
    payload = f"{user.pk}.{ts}"
    return f"{payload}.{_sign(payload)}"


def user_from_token(token):
    if not token:
        return None
    parts = token.split(".")
    if len(parts) != 3:
        return None
    user_id, ts, sig = parts
    try:
        issued = int(ts)
    except ValueError:
        return None
    if time.time() - issued > TOKEN_TTL or issued > time.time() + 60:
        return None
    if not hmac.compare_digest(sig, _sign(f"{user_id}.{ts}")):
        return None
    try:
        user = User.objects.get(pk=int(user_id), is_active=True)
    except (User.DoesNotExist, ValueError):
        return None
    return user


def auth_user(request):
    """Вернуть пользователя по заголовку Authorization: Token <token>."""
    header = request.META.get("HTTP_AUTHORIZATION", "")
    if header.startswith("Token "):
        token = header[6:].strip()
    elif header.startswith("Bearer "):
        token = header[7:].strip()
    else:
        token = ""
    return user_from_token(token)


def body_json(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return None


DEFAULT_HALL_IMG = "/static/museums/img/default_hall.png"
DEFAULT_EXHIBIT_IMG = "/static/museums/img/default_exhibit.png"
DEFAULT_AVATAR_IMG = "/static/museums/img/default_avatar.png"
TICKET_TYPES = ("adult", "student", "senior")


def asset_url(request, url, default_path):
    """Вернуть абсолютный URL картинки; если пусто — изображение по умолчанию."""
    path = url or default_path
    if path.startswith("http://") or path.startswith("https://"):
        return path
    if not path.startswith("/"):
        path = "/static/museums/img/" + path
    return request.build_absolute_uri(path)


def hall_dict(h, request=None):
    return {
        "id": h.pk,
        "name": h.name,
        "code": h.code,
        "description": h.description,
        "floor": h.floor,
        "image_url": asset_url(request, h.image_url, DEFAULT_HALL_IMG),
        "map_x": h.map_x,
        "map_y": h.map_y,
        "is_active": h.is_active,
    }


def exhibit_dict(e, request=None):
    return {
        "id": e.pk,
        "hall_id": e.hall_id,
        "hall_name": e.hall.name,
        "name": e.name,
        "code": e.code,
        "dynasty": e.dynasty,
        "description": e.description,
        "image_url": asset_url(request, e.image_url, DEFAULT_EXHIBIT_IMG),
        "audio_url": e.audio_url,
        "is_published": e.is_published,
    }


def exhibition_dict(x, request=None):
    return {
        "id": x.pk,
        "name": x.name,
        "code": x.code,
        "category": x.category,
        "hall_id": x.hall_id,
        "hall_name": x.hall.name,
        "description": x.description,
        "start_date": x.start_date.isoformat(),
        "end_date": x.end_date.isoformat(),
        "is_featured": x.is_featured,
        "image_url": asset_url(request, "", DEFAULT_HALL_IMG),
    }


def ticket_dict(t):
    return {
        "id": t.pk,
        "exhibition_id": t.exhibition_id,
        "name": t.name,
        "code": t.code,
        "ticket_type_code": t.ticket_type_code,
        "price": str(t.price),
        "description": t.description,
    }


def order_dict(o):
    return {
        "id": o.pk,
        "hall_id": o.hall_id,
        "hall_name": o.hall.name,
        "exhibition_id": o.exhibition_id,
        "exhibition_name": o.exhibition.name if o.exhibition_id else "",
        "ticket_id": o.ticket_id,
        "exhibit_id": o.exhibit_id,
        "visit_date": o.visit_date.isoformat(),
        "time_slot": o.time_slot,
        "ticket_type": o.ticket_type,
        "quantity": o.quantity,
        "status": o.status,
        "reject_reason": o.reject_reason,
        "created_at": o.created_at.isoformat(),
    }


def payment_dict(p):
    return {
        "id": p.pk,
        "order_id": p.order_id,
        "amount": str(p.amount),
        "method": p.method,
        "status": p.status,
        "paid_at": p.paid_at.isoformat(),
    }


def review_dict(r):
    return {
        "id": r.pk,
        "user_id": r.user_id,
        "username": r.user.username,
        "exhibition_id": r.exhibition_id,
        "exhibit_id": r.exhibit_id,
        "rating": r.rating,
        "comment": r.comment,
        "created_at": r.created_at.isoformat(),
    }


@csrf_exempt
@require_http_methods(["POST"])
def api_register(request):
    """POST /api/register/ — регистрация посетителя / 注册访客."""
    data = body_json(request)
    if data is None:
        return err("Invalid JSON / JSON 格式错误")
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    phone = str(data.get("phone", "")).strip()
    email = str(data.get("email", "")).strip()
    if not username or not password:
        return err("username and password are required / 用户名和密码必填")
    if User.objects.filter(username=username).exists():
        return err("User already exists / 用户名已存在", status=409)
    user = User.objects.create_user(username=username, password=password, email=email)
    profile = UserProfile.objects.create(
        user=user,
        role=UserProfile.ROLE_VISITOR,
        phone=phone,
        plain_password=password,
        permissions=["view_halls", "view_exhibits", "create_order", "view_own_orders"],
    )
    return ok(
        {
            "token": issue_token(user),
            "user_id": user.pk,
            "role": profile.role,
            "email": user.email,
            "phone": profile.phone,
        },
        "registered",
        status=201,
    )


@csrf_exempt
@require_http_methods(["POST"])
def api_login(request):
    """POST /api/login/ — вход по логину и паролю / 登录."""
    data = body_json(request)
    if data is None:
        return err("Invalid JSON / JSON 格式错误")
    user = authenticate(
        request,
        username=str(data.get("username", "")).strip(),
        password=str(data.get("password", "")),
    )
    if user is None:
        return err("Invalid credentials / 用户名或密码错误", status=401)
    role = getattr(getattr(user, "profile", None), "role", UserProfile.ROLE_VISITOR)
    return ok({"token": issue_token(user), "user_id": user.pk, "role": role}, "logged in")


@require_http_methods(["GET"])
def api_halls(request):
    """GET /api/halls/ — список открытых залов / 展厅列表."""
    halls = Hall.objects.filter(is_active=True).order_by("pk")
    return ok([hall_dict(h, request) for h in halls])


@require_http_methods(["GET"])
def api_exhibits(request):
    """GET /api/exhibits/?hall_id=1&dynasty=...&q=... —展品列表与筛选."""
    qs = Exhibit.objects.filter(is_published=True).select_related("hall").order_by("pk")
    hall_id = request.GET.get("hall_id")
    if hall_id:
        try:
            qs = qs.filter(hall_id=int(hall_id))
        except ValueError:
            return err("Invalid hall_id / 展厅编号无效")
    dynasty = request.GET.get("dynasty", "").strip()
    if dynasty:
        qs = qs.filter(dynasty__icontains=dynasty)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(name__icontains=q) | qs.filter(description__icontains=q)
    return ok([exhibit_dict(e, request) for e in qs])


@require_http_methods(["GET"])
def api_exhibit_detail(request, exhibit_id):
    """GET /api/exhibits/<id>/ — карточка экспоната / 展品详情."""
    try:
        e = Exhibit.objects.select_related("hall").get(pk=exhibit_id, is_published=True)
    except Exhibit.DoesNotExist:
        return err("Exhibit not found / 展品不存在", status=404)
    return ok(exhibit_dict(e, request))


@require_http_methods(["GET"])
def api_search(request):
    """GET /api/search/?q=ключ — нечёткий поиск залов и экспонатов / 模糊搜索."""
    q = request.GET.get("q", "").strip()
    if not q:
        return ok({"halls": [], "exhibits": [], "exhibitions": []})
    halls = Hall.objects.filter(is_active=True).filter(
        name__icontains=q
    ) | Hall.objects.filter(is_active=True).filter(description__icontains=q)
    exhibits = Exhibit.objects.filter(is_published=True).select_related("hall").filter(
        name__icontains=q
    ) | Exhibit.objects.filter(is_published=True).select_related("hall").filter(
        description__icontains=q, dynasty__icontains=q
    )
    exhibitions = Exhibition.objects.filter(is_active=True).select_related("hall").filter(
        name__icontains=q
    ) | Exhibition.objects.filter(is_active=True).select_related("hall").filter(
        description__icontains=q, category__icontains=q
    )
    return ok({
        "halls": [hall_dict(h, request) for h in halls.distinct()],
        "exhibits": [exhibit_dict(e, request) for e in exhibits.distinct()],
        "exhibitions": [exhibition_dict(x, request) for x in exhibitions.distinct()],
    })


@require_http_methods(["GET"])
def api_exhibitions(request):
    """GET /api/exhibitions/?category=&hall_id=&featured=1&q= — список выставок / 展览列表."""
    qs = Exhibition.objects.filter(is_active=True).select_related("hall").order_by("pk")
    category = request.GET.get("category", "").strip()
    if category:
        qs = qs.filter(category__icontains=category)
    hall_id = request.GET.get("hall_id")
    if hall_id:
        try:
            qs = qs.filter(hall_id=int(hall_id))
        except ValueError:
            return err("Invalid hall_id / 展厅编号无效")
    if request.GET.get("featured") == "1":
        qs = qs.filter(is_featured=True)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(name__icontains=q) | qs.filter(description__icontains=q)
    return ok([exhibition_dict(x, request) for x in qs])


@require_http_methods(["GET"])
def api_exhibition_detail(request, exhibition_id):
    """GET /api/exhibitions/<id>/ — карточка выставки с билетами / 展览详情与票种."""
    try:
        x = Exhibition.objects.select_related("hall").get(pk=exhibition_id, is_active=True)
    except Exhibition.DoesNotExist:
        return err("Exhibition not found / 展览不存在", status=404)
    data = exhibition_dict(x, request)
    data["tickets"] = [ticket_dict(t) for t in x.tickets.filter(is_active=True)]
    return ok(data)


@require_http_methods(["GET"])
def api_tickets(request):
    """GET /api/tickets/?exhibition_id=1 — типы билетов / 票种列表."""
    qs = Ticket.objects.filter(is_active=True).select_related("exhibition").order_by("pk")
    exhibition_id = request.GET.get("exhibition_id")
    if exhibition_id:
        try:
            qs = qs.filter(exhibition_id=int(exhibition_id))
        except ValueError:
            return err("Invalid exhibition_id / 展览编号无效")
    return ok([ticket_dict(t) for t in qs])


@csrf_exempt
@require_http_methods(["GET", "POST"])
def api_reviews(request):
    """GET/POST /api/reviews/ — отзывы о выставке / 展览评价（POST 需要 Token）."""
    if request.method == "POST":
        user = auth_user(request)
        if user is None:
            return err("Unauthorized / 未登录或令牌失效", status=401)
        data = body_json(request)
        if data is None:
            return err("Invalid JSON / JSON 格式错误")
        try:
            exhibition = Exhibition.objects.get(pk=int(data.get("exhibition_id")))
        except (Exhibition.DoesNotExist, TypeError, ValueError):
            return err("Exhibition not found / 展览不存在")
        try:
            rating = int(data.get("rating", 5))
            if rating < 1 or rating > 5:
                raise ValueError
        except (TypeError, ValueError):
            return err("rating must be 1..5 / 评分应为 1–5")
        exhibit = Exhibit.objects.filter(pk=data.get("exhibit_id"), hall=exhibition.hall).first() if data.get("exhibit_id") else None
        r = Review.objects.create(
            user=user, exhibition=exhibition, exhibit=exhibit,
            rating=rating, comment=str(data.get("comment", "")).strip(),
        )
        return ok(review_dict(r), "review created", status=201)
    qs = Review.objects.select_related("user", "exhibition").order_by("-created_at")
    exhibition_id = request.GET.get("exhibition_id")
    if exhibition_id:
        qs = qs.filter(exhibition_id=exhibition_id)
    return ok([review_dict(r) for r in qs])


@csrf_exempt
@require_http_methods(["GET", "POST"])
def api_payments(request):
    """GET/POST /api/payments/ — статус оплаты заказа / 订单支付（模拟，需要 Token）."""
    user = auth_user(request)
    if user is None:
        return err("Unauthorized / 未登录或令牌失效", status=401)
    if request.method == "POST":
        data = body_json(request)
        if data is None:
            return err("Invalid JSON / JSON 格式错误")
        try:
            order = Order.objects.get(pk=int(data.get("order_id")), user=user)
        except (Order.DoesNotExist, TypeError, ValueError):
            return err("Order not found / 订单不存在")
        amount = data.get("amount")
        if amount is None:
            amount = order.ticket.price * order.quantity if order.ticket_id else order.quantity * 50
        p, _ = Payment.objects.update_or_create(
            order=order,
            defaults={"amount": amount, "method": str(data.get("method", "mock")),
                      "status": Payment.STATUS_PAID},
        )
        order.status = Order.STATUS_CONFIRMED
        order.save(update_fields=["status"])
        return ok(payment_dict(p), "paid")
    qs = Payment.objects.filter(order__user=user).select_related("order").order_by("-paid_at")
    return ok([payment_dict(p) for p in qs])


@csrf_exempt
@require_http_methods(["GET", "POST"])
def api_order_create(request):
    """POST /api/orders/ — создание заказа; GET /api/orders/ — список заказов.
    创建订单 / 订单列表（需要 Token）."""
    if request.method == "GET":
        return api_order_list(request)
    user = auth_user(request)
    if user is None:
        return err("Unauthorized / 未登录或令牌失效", status=401)
    data = body_json(request)
    if data is None:
        return err("Invalid JSON / JSON 格式错误")
    hall = None
    if data.get("hall_id"):
        try:
            hall = Hall.objects.get(pk=int(data.get("hall_id")), is_active=True)
        except (Hall.DoesNotExist, TypeError, ValueError):
            return err("Hall not found / 展厅不存在")
    try:
        visit_date = date.fromisoformat(str(data.get("visit_date", "")))
    except ValueError:
        return err("visit_date must be YYYY-MM-DD / 日期格式应为 YYYY-MM-DD")
    time_slot = str(data.get("time_slot", "10:00-12:00")).strip()[:50]
    ticket_type = str(data.get("ticket_type", "adult")).strip()
    if ticket_type not in TICKET_TYPES:
        return err("ticket_type must be adult/student/senior / 票种无效")
    try:
        quantity = int(data.get("quantity", 1))
        if quantity < 1 or quantity > 20:
            raise ValueError
    except (TypeError, ValueError):
        return err("quantity must be 1..20 / 数量应为 1–20")
    exhibition = None
    if data.get("exhibition_id"):
        exhibition = Exhibition.objects.filter(pk=data.get("exhibition_id")).first()
    ticket = None
    if data.get("ticket_id"):
        ticket = Ticket.objects.filter(pk=data.get("ticket_id"), is_active=True).first()
        if ticket is not None:
            exhibition = exhibition or ticket.exhibition
            hall = ticket.exhibition.hall
    elif exhibition is not None:
        ticket = exhibition.tickets.filter(is_active=True).first()
    if ticket is not None and ticket.ticket_type_code:
        ticket_type = ticket.ticket_type_code
    if hall is None:
        hall = (ticket.exhibition.hall if ticket is not None else
                (exhibition.hall if exhibition is not None else None))
    if hall is None:
        return err("Hall not found / 展厅不存在")
    exhibit = None
    if data.get("exhibit_id"):
        exhibit = Exhibit.objects.filter(pk=data.get("exhibit_id"), hall=hall).first()
    order = Order.objects.create(
        user=user,
        hall=hall,
        exhibition=exhibition,
        ticket=ticket,
        exhibit=exhibit,
        visit_date=visit_date,
        time_slot=time_slot,
        ticket_type=ticket_type,
        quantity=quantity,
        status=Order.STATUS_CREATED,
    )
    return ok(order_dict(order), "order created", status=201)


@require_http_methods(["GET"])
def api_order_list(request):
    """GET /api/orders/ — заказы текущего пользователя / 当前用户订单列表（需要 Token）."""
    user = auth_user(request)
    if user is None:
        return err("Unauthorized / 未登录或令牌失效", status=401)
    orders = Order.objects.filter(user=user).select_related("hall").order_by("-created_at")
    return ok([order_dict(o) for o in orders])


@require_http_methods(["GET"])
def api_markers(request):
    """GET /api/markers/ — метки интерактивной карты / 地图头像坐标."""
    markers = MapMarker.objects.select_related("hall").filter(
        hall__is_active=True, is_placed=True
    ).order_by("pk")
    result = []
    for m in markers:
        result.append({
            "hall_id": m.hall_id,
            "hall_name": m.hall.name,
            "code": m.hall.code,
            "x": m.label_x,
            "y": m.label_y,
            "avatar_url": asset_url(request, m.avatar_url, DEFAULT_AVATAR_IMG),
            "short_description": m.short_description,
        })
    return ok(result)


@csrf_exempt
@require_http_methods(["GET", "POST"])
def api_profile(request):
    """GET/POST /api/profile/ — просмотр и изменение профиля / 查看与修改资料."""
    user = auth_user(request)
    if user is None:
        return err("Unauthorized / 未登录或令牌失效", status=401)
    profile = getattr(user, "profile", None)
    if request.method == "POST":
        data = body_json(request)
        if data is None:
            return err("Invalid JSON / JSON 格式错误")
        if "phone" in data and profile is not None:
            profile.phone = str(data.get("phone", "")).strip()[:20]
            profile.save(update_fields=["phone"])
        if "email" in data:
            user.email = str(data.get("email", "")).strip()
            user.save(update_fields=["email"])
    return ok({
        "user_id": user.pk,
        "username": user.username,
        "role": getattr(profile, "role", UserProfile.ROLE_VISITOR),
        "phone": getattr(profile, "phone", ""),
        "email": user.email,
        "permissions": getattr(profile, "permissions", []),
    })


@csrf_exempt
@require_http_methods(["GET", "POST"])
def api_permissions(request):
    """GET/POST /api/permissions/ — список разрешений по ролям / 角色权限列表（管理员）."""
    user = auth_user(request)
    if user is None:
        return err("Unauthorized / 未登录或令牌失效", status=401)
    role = getattr(getattr(user, "profile", None), "role", UserProfile.ROLE_VISITOR)
    if role != UserProfile.ROLE_ADMIN:
        return err("Forbidden / 需要管理员权限", status=403)
    if request.method == "POST":
        data = body_json(request)
        target_role = str(data.get("role", "")).strip() if data else ""
        perms = data.get("permissions") if data else None
        if target_role not in (UserProfile.ROLE_VISITOR, UserProfile.ROLE_STAFF,
                               UserProfile.ROLE_ADMIN) or not isinstance(perms, list):
            return err("Invalid role or permissions / 角色或权限列表无效")
        UserProfile.objects.filter(role=target_role).update(permissions=perms)
    result = {}
    for r in (UserProfile.ROLE_VISITOR, UserProfile.ROLE_STAFF, UserProfile.ROLE_ADMIN):
        p = UserProfile.objects.filter(role=r).exclude(permissions=[]).first()
        result[r] = p.permissions if p else []
    return ok(result)


@require_http_methods(["GET"])
def api_stats(request):
    """GET /api/stats/ — статистика заказов и продаж / 参观与售票统计."""
    orders = Order.objects.all()
    by_hall = {}
    by_type = {}
    for o in orders:
        by_hall[o.hall.name] = by_hall.get(o.hall.name, 0) + 1
        by_type[o.ticket_type] = by_type.get(o.ticket_type, 0) + o.quantity
    return ok({
        "orders_total": orders.count(),
        "orders_confirmed": orders.filter(status=Order.STATUS_CONFIRMED).count(),
        "orders_created": orders.filter(status=Order.STATUS_CREATED).count(),
        "orders_cancelled": orders.filter(status=Order.STATUS_CANCELLED).count(),
        "orders_rejected": orders.filter(status=Order.STATUS_REJECTED).count(),
        "tickets_total": sum(by_type.values()),
        "exhibitions_total": Exhibition.objects.filter(is_active=True).count(),
        "payments_total": Payment.objects.count(),
        "reviews_total": Review.objects.count(),
        "by_hall": by_hall,
        "by_ticket_type": by_type,
    })
