from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden

from .models import UserProfile


def _role_required(allowed_roles):
    """Декоратор проверки роли. Сначала требуется вход в систему.

    角色检查装饰器，先要求登录。
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(request, *args, **kwargs):
            profile = getattr(request.user, "profile", None)
            if profile is None or profile.role not in allowed_roles:
                return HttpResponseForbidden(
                    "Недостаточно прав. / 权限不足。"
                )
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator


def visitor_required(view_func):
    """Посетитель или сотрудник музея. / 游客或博物馆员工。"""
    return _role_required(
        [UserProfile.ROLE_VISITOR, UserProfile.ROLE_STAFF]
    )(view_func)


def staff_required(view_func):
    """Только сотрудник музея. / 仅博物馆员工。"""
    return _role_required([UserProfile.ROLE_STAFF])(view_func)


def admin_required(view_func):
    """Только администратор. / 仅管理员。"""
    return _role_required([UserProfile.ROLE_ADMIN])(view_func)
