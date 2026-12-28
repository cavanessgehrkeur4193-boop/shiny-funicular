# -*- coding: utf-8 -*-
"""Проверка JSON API / JSON 接口自测脚本."""
import json
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "museum.settings")
import django

django.setup()

from django.test import Client

c = Client()
POST = "application/json"


def show(label, resp):
    try:
        body = json.loads(resp.content.decode("utf-8"))
    except Exception:
        body = resp.content.decode("utf-8", "replace")
    text = json.dumps(body, ensure_ascii=False)
    print("%-28s %s | %s" % (label, resp.status_code, text[:220]))
    return body


print("=== GET (публичные / 公开) ===")
r_halls = show("GET /api/halls/", c.get("/api/halls/"))
r_exhibits = show("GET /api/exhibits/?hall_id=2", c.get("/api/exhibits/?hall_id=2"))
show("GET /api/exhibits/3/", c.get("/api/exhibits/3/"))
show("GET /api/markers/", c.get("/api/markers/"))

print("\n=== Без токена / 无 Token ===")
show("GET /api/orders/", c.get("/api/orders/"))
show("GET /api/profile/", c.get("/api/profile/"))
show("POST /api/orders/", c.post("/api/orders/", "{}", content_type=POST))

print("\n=== LOGIN ===")
r_login = show("POST /api/login/", c.post(
    "/api/login/",
    json.dumps({"username": "visitor1", "password": "visitor12345"}),
    content_type=POST,
))
token = r_login["data"]["token"]
auth = {"HTTP_AUTHORIZATION": "Token " + token}

print("\n=== С токеном / 带 Token ===")
show("GET /api/profile/", c.get("/api/profile/", **auth))
show("GET /api/orders/", c.get("/api/orders/", **auth))
show("POST /api/orders/", c.post(
    "/api/orders/",
    json.dumps({"hall_id": 1, "visit_date": "2026-12-30", "time_slot": "14:00-16:00", "quantity": 2}),
    content_type=POST,
    **auth,
))
show("GET /api/orders/ (after)", c.get("/api/orders/", **auth))

print("\n=== REGISTER ===")
show("POST /api/register/", c.post(
    "/api/register/",
    json.dumps({"username": "kotlin_demo", "password": "demo12345", "phone": "13900000003"}),
    content_type=POST,
))
show("BAD TOKEN", c.get("/api/profile/", HTTP_AUTHORIZATION="Token 1.123.badsig"))
print("\nAPI TEST DONE")
