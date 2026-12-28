# -*- coding: utf-8 -*-
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "museum.settings")
django.setup()

from django.test import Client

c = Client()
r = c.post("/login/", {"username": "staff1", "password": "staff12345"})
print("staff login ->", r.status_code)
r = c.get("/management/stats/")
html = r.content.decode("utf-8")
print("stats page ->", r.status_code, "len", len(html))
for kw in ("Всего заказов", "Продано билетов", "Сумма оплат", "Выставки / 展览统计",
           "Продажи по типам билетов", "100,00", "Зал маркиза И из Цзэн"):
    print("  ", repr(kw), "->", kw in html)
assert r.status_code == 200
assert "Всего заказов" in html and "100,00" in html

c2 = Client()
c2.post("/login/", {"username": "visitor1", "password": "visitor12345"})
r2 = c2.get("/management/stats/")
print("visitor access ->", r2.status_code)
assert r2.status_code == 403
print("STATS_PAGE_OK")
