# -*- coding: utf-8 -*-
import json
import os
import urllib.request

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "museum.settings")
import django

django.setup()

from django.contrib.auth import get_user_model
from django.test import Client
from museums.models import Order, UserProfile

c = Client()
POST = "application/json"
get_user_model().objects.filter(username="api_test_u").delete()


def req(method, path, payload=None, token=None):
    h = {}
    data = None
    if payload is not None:
        data = json.dumps(payload)
        h["content_type"] = POST
    if token:
        h["HTTP_AUTHORIZATION"] = "Token " + token
    r = getattr(c, method.lower())(path, data=data, **h)
    try:
        body = json.loads(r.content.decode("utf-8"))
    except Exception:
        body = r.content[:60]
    return r.status_code, body


checks = []
for label, method, path, payload, token in [
    ("default hall image", "get", "/api/halls/", None, None),
    ("default exhibit image", "get", "/api/exhibits/", None, None),
    ("default avatar", "get", "/api/markers/", None, None),
    ("search q=编钟", "get", "/api/search/?q=%E7%BC%96%E9%92%9F", None, None),
    ("dynasty filter", "get", "/api/exhibits/?dynasty=%E6%88%98%E5%9B%BD", None, None),
    ("login visitor1", "post", "/api/login/", {"username": "visitor1", "password": "visitor12345"}, None),
]:
    st, body = req(method, path, payload, token)
    if label == "login visitor1":
        tok = body["data"]["token"]
        print("%-24s %s | role=%s" % (label, st, body["data"]["role"]))
    else:
        print("%-24s %s | %s" % (label, st, str(body["data"])[:150]))
    checks.append(st in (200, 201))

st, body = req("post", "/api/register/",
               {"username": "api_test_u", "password": "test12345", "email": "t@museum.local"})
print("%-24s %s | email=%s" % ("register with email", st, body["data"]["email"]))
checks.append(st == 201 and body["data"]["email"] == "t@museum.local")

st, body = req("post", "/api/profile/", {"phone": "13911112222", "email": "new@museum.local"}, tok)
print("%-24s %s | phone=%s email=%s perms=%s" % (
    "profile update", st, body["data"]["phone"], body["data"]["email"], body["data"]["permissions"]))
checks.append(st == 200 and body["data"]["phone"] == "13911112222")

st, body = req("post", "/api/orders/", {
    "hall_id": 2, "visit_date": "2026-12-31", "time_slot": "14:00-16:00",
    "ticket_type": "student", "quantity": 2}, tok)
print("%-24s %s | ticket_type=%s" % ("order with ticket_type", st, body["data"]["ticket_type"]))
checks.append(st == 201 and body["data"]["ticket_type"] == "student")
Order.objects.filter(pk=body["data"]["id"]).delete()

st, body = req("get", "/api/permissions/", None, tok)
print("%-24s %s | %s" % ("permissions as visitor", st, body["message"]))
checks.append(st == 403)

U = get_user_model()
admin, _ = U.objects.get_or_create(username="admin1")
orig_staff, orig_super = admin.is_staff, admin.is_superuser
admin.set_password("admin12345")
admin.is_staff = True
admin.is_superuser = True
admin.save()
UserProfile.objects.update_or_create(user=admin, defaults={"role": UserProfile.ROLE_ADMIN})
_, b = req("post", "/api/login/", {"username": "admin1", "password": "admin12345"})
admin_tok = b["data"]["token"]
st, body = req("get", "/api/permissions/", None, admin_tok)
print("%-24s %s | %s" % ("permissions as admin", st, body["data"]))
checks.append(st == 200 and "staff" in body["data"])
admin.is_staff, admin.is_superuser = orig_staff, orig_super
admin.save()

st, body = req("get", "/api/stats/", None, None)
print("%-24s %s | %s" % ("stats", st, body["data"]))
checks.append(st == 200 and "orders_total" in body["data"])

for img in ("default_exhibit.png", "default_hall.png", "default_avatar.png"):
    r = urllib.request.urlopen("http://127.0.0.1:8000/static/museums/img/" + img, timeout=8)
    content = r.read()
    print("%-24s %s | %d bytes" % ("static " + img, r.status, len(content)))
    checks.append(r.status == 200 and len(content) > 100)

U.objects.filter(username="api_test_u").delete()
print("\nALL_PASS:", all(checks), "(%d/%d)" % (sum(checks), len(checks)))
