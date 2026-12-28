# -*- coding: utf-8 -*-
import json
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "museum.settings")
import django

django.setup()

from django.contrib.auth import get_user_model
from django.test import Client
from museums.models import Exhibition, Order, Payment, Review, Ticket

c = Client()
POST = "application/json"


def req(method, path, payload=None, token=None):
    h = {}
    data = None
    if payload is not None:
        data = json.dumps(payload)
        h["content_type"] = POST
    if token:
        h["HTTP_AUTHORIZATION"] = "Token " + token
    r = getattr(c, method.lower())(path, data=data, **h)
    return r.status_code, json.loads(r.content.decode("utf-8"))


checks = []
_, b = req("post", "/api/login/", {"username": "visitor1", "password": "visitor12345"})
tok = b["data"]["token"]

for label, method, path, payload, token, ok_status in [
    ("exhibitions", "get", "/api/exhibitions/", None, None, 200),
    ("exhibitions featured", "get", "/api/exhibitions/?featured=1", None, None, 200),
    ("exhibitions category", "get", "/api/exhibitions/?category=%E9%9F%B3%E4%B9%90", None, None, 200),
    ("exhibition detail", "get", "/api/exhibitions/2/", None, None, 200),
    ("tickets", "get", "/api/tickets/?exhibition_id=2", None, None, 200),
    ("reviews", "get", "/api/reviews/?exhibition_id=2", None, None, 200),
    ("payments", "get", "/api/payments/", None, tok, 200),
    ("search exhibitions", "get", "/api/search/?q=%E7%BC%96%E9%92%9F", None, None, 200),
    ("stats", "get", "/api/stats/", None, None, 200),
]:
    st, body = req(method, path, payload, token)
    d = body["data"]
    if isinstance(d, list):
        info = "len=%d" % len(d)
    else:
        info = str(d)[:120]
    print("%-24s %s | %s" % (label, st, info))
    checks.append(st == ok_status)

st, body = req("post", "/api/orders/", {
    "exhibition_id": 1, "ticket_id": 1,
    "visit_date": "2026-12-31", "time_slot": "14:00-16:00", "quantity": 1,
}, tok)
if st != 201:
    print("ORDER ERROR:", st, body)
    raise SystemExit(1)
print("%-24s %s | exhibition=%s ticket=%s type=%s" % (
    "order via exhibition/ticket", st,
    body["data"]["exhibition_id"], body["data"]["ticket_id"], body["data"]["ticket_type"]))
checks.append(st == 201 and body["data"]["exhibition_id"] == 1 and body["data"]["ticket_id"] == 1)
order_id = body["data"]["id"]

st, body = req("post", "/api/payments/", {"order_id": order_id, "method": "mock"}, tok)
print("%-24s %s | amount=%s" % ("mock payment", st, body["data"]["amount"]))
checks.append(st == 200 and body["data"]["status"] == "paid")

st, body = req("post", "/api/reviews/", {
    "exhibition_id": 1, "rating": 4, "comment": "Тестовый отзыв",
}, tok)
print("%-24s %s | rating=%s" % ("create review", st, body["data"]["rating"]))
checks.append(st == 201)

# 清理测试产生的数据
Payment.objects.filter(order_id=order_id).delete()
Order.objects.filter(pk=order_id).delete()
Review.objects.filter(comment="Тестовый отзыв").delete()
print("\nALL_PASS:", all(checks), "(%d/%d)" % (sum(checks), len(checks)))
