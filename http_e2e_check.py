# -*- coding: utf-8 -*-
"""Реальная HTTP-проверка API (эмуляция OkHttp) / 真实 HTTP 连通验证（模拟 OkHttp）."""
import json
import urllib.request
import urllib.error

BASE = "http://127.0.0.1:8000"


def req(method, path, payload=None, token=None, host=None):
    headers = {"Accept": "application/json"}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Token " + token
    if host:
        headers["Host"] = host
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


print("=== РЕАЛЬНЫЕ HTTP-ЗАПРОСЫ / 真实 HTTP 请求 ===")
login_token = None
for label, method, path, payload, token, host in [
    ("GET /api/halls/", "GET", "/api/halls/", None, None, None),
    ("GET /api/halls/ (Host 10.0.2.2)", "GET", "/api/halls/", None, None, "10.0.2.2:8000"),
    ("GET /api/exhibits/?hall_id=2", "GET", "/api/exhibits/?hall_id=2", None, None, None),
    ("GET /api/markers/", "GET", "/api/markers/", None, None, None),
    ("POST /api/login/", "POST", "/api/login/",
     {"username": "visitor1", "password": "visitor12345"}, None, None),
    ("GET /api/orders/ (no token)", "GET", "/api/orders/", None, None, None),
]:
    status, body = req(method, path, payload, token, host)
    print("%-34s %s | code=%s | %s" % (label, status, body["code"], str(body["data"])[:120]))
    if label == "POST /api/login/":
        login_token = body["data"]["token"]

print("\n=== С ТОКЕНОМ / 带 Token 的真实请求 ===")
for label, method, path, payload in [
    ("GET /api/profile/", "GET", "/api/profile/", None),
    ("GET /api/orders/", "GET", "/api/orders/", None),
    ("POST /api/orders/", "POST", "/api/orders/",
     {"hall_id": 3, "visit_date": "2026-12-31", "time_slot": "14:00-16:00", "quantity": 1}),
]:
    status, body = req(method, path, payload, login_token)
    print("%-34s %s | code=%s | %s" % (label, status, body["code"], str(body["data"])[:140]))
print("\nHTTP E2E DONE")
