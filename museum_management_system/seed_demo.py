# -*- coding: utf-8 -*-
"""Демонстрационные данные / 演示种子数据（повторный запуск безопасен / 可重复运行）.

Запуск: py -3.9 seed_demo.py
"""
import os
import sys
from datetime import date

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "museum.settings")
import django

django.setup()

from django.contrib.auth import get_user_model
from museums.models import Exhibit, Exhibition, Hall, MapMarker, Order, Payment, Review, Ticket, UserProfile

User = get_user_model()

HALLS = [
    ("H01", "Зал «Цзинская культура» / 楚文化厅", "1 этаж / 一楼",
     "История и артефакты царства Чу / 楚国历史与文物", 28, 42, 22, 45),
    ("H02", "Зал маркиза И из Цзэн / 曾侯乙展厅", "1 этаж / 一楼",
     "Коллекция маркиза И из Цзэн / 曾侯乙墓出土文物", 55, 38, 55, 40),
    ("H03", "Зал «Колокола Цзэнхоуи» / 编钟演奏厅", "2 этаж / 二楼",
     "Древние музыкальные инструменты / 古代乐器展", 72, 62, 72, 64),
]

EXHIBITS = [
    ("E01", "H01", "Бронзовый сосуд-дин / 青铜鼎", "Чуньцю / 春秋",
     "Ритуальный сосуд из бронзы / 青铜礼器", ""),
    ("E02", "H01", "Нефритовая подвеска / 玉佩", "Чжаньго / 战国",
     "Нефритовое украшение знати / 贵族玉饰", ""),
    ("E03", "H02", "Колокол маркиза И / 曾侯乙编钟", "Чжаньго / 战国",
     "Набор из 65 бронзовых колоколов / 65 件青铜编钟", ""),
    ("E04", "H02", "Бронзовый барабан / 青铜鼓座", "Чжаньго / 战国",
     "Ритуальный барабанный стенд / 青铜鼓座", ""),
    ("E05", "H03", "Древняя флейта / 古笛", "Чжаньго / 战国",
     "Музыкальный инструмент из бамбука / 竹制乐器", ""),
    ("E06", "H03", "Каменные колокола / 石磬", "Чжаньго / 战国",
     "Каменные ударные инструменты / 石制打击乐器", ""),
]


def main():
    halls = {}
    for code, name, floor, desc, mx, my, lx, ly in HALLS:
        hall, _ = Hall.objects.get_or_create(
            code=code,
            defaults={
                "name": name,
                "floor": floor,
                "description": desc,
                "map_x": mx,
                "map_y": my,
                "is_active": True,
            },
        )
        halls[code] = hall
        MapMarker.objects.update_or_create(
            hall=hall,
            defaults={
                "label_x": lx,
                "label_y": ly,
                "avatar_url": "/static/museums/img/default_avatar.png",
                "short_description": name.split("/")[-1].strip(),
                "is_placed": True,
            },
        )
    for extra in Hall.objects.filter(is_active=True).exclude(code__in=[h[0] for h in HALLS]):
        MapMarker.objects.get_or_create(
            hall=extra,
            defaults={
                "label_x": extra.map_x,
                "label_y": extra.map_y,
                "avatar_url": "/static/museums/img/default_avatar.png",
                "short_description": (extra.description or "")[:200],
                "is_placed": False,
            },
        )

    for code, hall_code, name, dynasty, desc, audio in EXHIBITS:
        Exhibit.objects.get_or_create(
            code=code,
            defaults={
                "hall": halls[hall_code],
                "name": name,
                "dynasty": dynasty,
                "description": desc,
                "audio_url": audio,
                "is_published": True,
            },
        )

    visitor, created = User.objects.get_or_create(username="visitor1")
    if created:
        visitor.set_password("visitor12345")
        visitor.save()
    UserProfile.objects.update_or_create(
        user=visitor,
        defaults={"role": UserProfile.ROLE_VISITOR, "phone": "13800000001",
                  "plain_password": "visitor12345"},
    )

    staff, created = User.objects.get_or_create(username="staff1")
    if created:
        staff.set_password("staff12345")
        staff.save()
    UserProfile.objects.update_or_create(
        user=staff,
        defaults={"role": UserProfile.ROLE_STAFF, "phone": "13800000002",
                  "plain_password": "staff12345"},
    )

    admin, created = User.objects.get_or_create(username="admin1")
    if created:
        admin.set_password("admin12345")
        admin.save()
    UserProfile.objects.update_or_create(
        user=admin,
        defaults={"role": UserProfile.ROLE_ADMIN, "phone": "13800000003",
                  "plain_password": "admin12345"},
    )

    # Выставки и билеты / 展览与票种
    ex1, _ = Exhibition.objects.get_or_create(
        code="EX01",
        defaults={
            "name": "Выставка «Золото древнего Чу» / 楚文化珍宝展",
            "category": "археология / 考古",
            "hall": halls["H01"],
            "description": "Бронзовые сосуды, нефритовые изделия и предметы быта царства Чу.",
            "start_date": date(2026, 9, 1),
            "end_date": date(2027, 3, 1),
            "is_featured": True,
        },
    )
    ex2, _ = Exhibition.objects.get_or_create(
        code="EX02",
        defaults={
            "name": "Выставка «Колокола маркиза И» / 曾侯乙编钟特展",
            "category": "музыка / 音乐",
            "hall": halls["H02"],
            "description": "Древние музыкальные инструменты и ритуальные бронзовые изделия.",
            "start_date": date(2026, 10, 1),
            "end_date": date(2027, 2, 28),
            "is_featured": True,
        },
    )
    t1, _ = Ticket.objects.get_or_create(
        code="T-EX02-ADULT",
        defaults={"exhibition": ex2, "name": "Взрослый билет / 成人票",
                  "ticket_type_code": "adult", "price": "50.00"},
    )
    t2, _ = Ticket.objects.get_or_create(
        code="T-EX02-STUDENT",
        defaults={"exhibition": ex2, "name": "Студенческий билет / 学生票",
                  "ticket_type_code": "student", "price": "25.00"},
    )
    Ticket.objects.get_or_create(
        code="T-EX01-ADULT",
        defaults={"exhibition": ex1, "name": "Взрослый билет / 成人票",
                  "ticket_type_code": "adult", "price": "40.00"},
    )

    order, _ = Order.objects.get_or_create(
        user=visitor,
        hall=halls["H02"],
        visit_date=date(2026, 12, 28),
        time_slot="10:00-12:00",
        defaults={
            "exhibition": ex2, "ticket": t1, "ticket_type": "adult",
            "quantity": 2, "status": Order.STATUS_CONFIRMED,
        },
    )
    Payment.objects.get_or_create(
        order=order,
        defaults={"amount": "100.00", "method": "mock", "status": Payment.STATUS_PAID},
    )
    Review.objects.get_or_create(
        user=visitor,
        exhibition=ex2,
        defaults={"rating": 5, "comment": "Отличная экспозиция и удобная карта залов."},
    )

    # Права по умолчанию / 默认角色权限（F-19）
    visitor.email = "visitor1@museum.local"
    visitor.save(update_fields=["email"])
    role_perms = {
        UserProfile.ROLE_VISITOR: ["view_halls", "view_exhibits", "create_order", "view_own_orders"],
        UserProfile.ROLE_STAFF: ["manage_halls", "manage_exhibits", "manage_orders", "manage_markers"],
        UserProfile.ROLE_ADMIN: ["manage_accounts"],
    }
    for profile in UserProfile.objects.all():
        if not profile.permissions:
            profile.permissions = role_perms.get(profile.role, [])
            profile.save(update_fields=["permissions"])

    print("SEED OK:",
          "halls=%d" % Hall.objects.count(),
          "exhibits=%d" % Exhibit.objects.count(),
          "exhibitions=%d" % Exhibition.objects.count(),
          "tickets=%d" % Ticket.objects.count(),
          "markers=%d" % MapMarker.objects.count(),
          "orders=%d" % Order.objects.count(),
          "payments=%d" % Payment.objects.count(),
          "reviews=%d" % Review.objects.count(),
          "users=%d" % User.objects.count())
    print("DEMO LOGIN: visitor1 / visitor12345 ; staff1 / staff12345")
    print("ADMIN LOGIN (/admin-login/): admin1 / admin12345")


if __name__ == "__main__":
    main()
