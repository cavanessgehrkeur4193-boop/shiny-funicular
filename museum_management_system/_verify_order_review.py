"""Verify staff order approval / rejection with reason across accounts."""
import http.cookiejar
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

import django

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "museum.settings")
django.setup()
from museums.models import Hall, Order  # noqa: E402

BASE = "http://127.0.0.1:8000"
FAILURES = []
PASSED = 0


def check(label, actual, wanted):
    global PASSED
    ok = actual == wanted
    print("  [{}] {:58s} got={} want={}".format("OK" if ok else "FAIL", label, actual, wanted))
    if ok:
        PASSED += 1
    else:
        FAILURES.append(label)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def opener(no_redirect=False):
    cj = http.cookiejar.CookieJar()
    handlers = [urllib.request.HTTPCookieProcessor(cj)]
    if no_redirect:
        handlers.append(NoRedirect())
    return urllib.request.build_opener(*handlers), cj


def get(o, path, headers=None):
    req = urllib.request.Request(BASE + path, headers=headers or {})
    try:
        r = o.open(req, timeout=8)
        return r.status, r.read().decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), e.headers.get("Location", e.geturl())


def csrf_of(o, cj, path):
    _, html, _ = get(o, path)
    m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
    return m.group(1) if m else next((c.value for c in cj if c.name == "csrftoken"), "")


def post(o, csrf, path, fields):
    data = dict(fields)
    data["csrfmiddlewaretoken"] = csrf
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        BASE + path, data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded", "Referer": BASE + path},
    )
    try:
        r = o.open(req, timeout=8)
        return r.status, r.read().decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), e.headers.get("Location", e.geturl())


def login(user, pwd, path="/login/"):
    o, cj = opener()
    csrf = csrf_of(o, cj, path)
    try:
        post(o, csrf, path, {"username": user, "password": pwd})
    except urllib.error.HTTPError:
        pass
    return o, cj


def main():
    base_ids = set(Order.objects.values_list("pk", flat=True))
    created_ids = []
    anon, _ = opener()
    anon_nr, _ = opener(no_redirect=True)
    staff, scj = login("staff1", "staff12345")
    visitor, vcj = login("visitor1", "visitor12345")
    visitor2, vcj2 = login("visitor2", "visitor22345") if Order.objects.filter(user__username="visitor2").exists() else (None, None)
    admin, acj = login("admin1", "admin12345", "/admin-login/")
    s_nr = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(scj), NoRedirect())
    v_nr = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(vcj), NoRedirect())

    hall = Hall.objects.filter(is_active=True).order_by("pk").first()
    csrf_orders = csrf_of(staff, scj, "/management/orders/")
    csrf_v_create = csrf_of(visitor, vcj, "/orders/create/")

    print("=== A. Role access to /management/orders/ ===")
    st, _, url = get(anon_nr, "/management/orders/")
    check("anonymous redirected to login", (st, "/login/" in url), (302, True))
    check("visitor forbidden", get(visitor, "/management/orders/")[0], 403)
    check("admin forbidden", get(admin, "/management/orders/")[0], 403)
    st, html, _ = get(staff, "/management/orders/")
    check("staff GET 200", st, 200)
    check("shows approve and reject buttons", "Подтвердить / 通过" in html and "Вернуть / 退回" in html, True)
    check("shows sold-out preset", "Продажи закончились / 已售完" in html, True)
    check("shows maintenance preset", "Зал на техническом обслуживании / 展厅维护中" in html, True)
    for code in ("created", "confirmed", "cancelled", "rejected"):
        check("status filter link " + code, "?status=" + code in html, True)

    print("=== B. Web order submission by visitor ===")
    st, _, url = post(v_nr, csrf_v_create, "/orders/create/", {
        "hall": str(hall.pk), "visit_date": date.today().isoformat(),
        "time_slot": "09:00-12:00", "quantity": "2",
    })
    check("visitor web order redirects to /orders/", (st, url.endswith("/orders/")), (302, True))
    order = Order.objects.filter(user__username="visitor1").exclude(pk__in=base_ids).order_by("-pk").first()
    check("order created in DB", order is not None, True)
    if order is None:
        raise SystemExit(1)
    created_ids.append(order.pk)
    check("initial status created", order.status, Order.STATUS_CREATED)
    check("staff sees new order", "#{}".format(order.pk) in get(staff, "/management/orders/")[1], True)
    check("staff sees real hall from DB", hall.name in get(staff, "/management/orders/")[1], True)
    check("visitor create form uses real halls", hall.name in get(visitor, "/orders/create/")[1], True)
    check("visitor sees own order", "#{}".format(order.pk) in get(visitor, "/orders/")[1], True)
    check("other visitor cannot see order", "#{}".format(order.pk) not in get(visitor2, "/orders/")[1] if visitor2 else True, True)

    print("=== C. Staff approve ===")
    st, _, _ = post(s_nr, csrf_orders, "/management/orders/", {
        "action": "approve", "order_id": str(order.pk),
    })
    check("approve redirects", st, 302)
    order.refresh_from_db()
    check("status confirmed", order.status, Order.STATUS_CONFIRMED)
    check("reject_reason empty", order.reject_reason, "")
    check("visitor sees confirmed", "confirmed / 已通过" in get(visitor, "/orders/")[1], True)

    print("=== D. Staff reject with reason ===")
    st, html, _ = post(staff, csrf_orders, "/management/orders/", {
        "action": "reject", "order_id": str(order.pk),
    })
    check("reject without reason rejected", (st, "Укажите причину возврата" in html), (200, True))
    order.refresh_from_db()
    check("status unchanged after empty reason", order.status, Order.STATUS_CONFIRMED)

    st, _, _ = post(s_nr, csrf_orders, "/management/orders/", {
        "action": "reject", "order_id": str(order.pk),
        "reason_preset": "Продажи закончились / 已售完", "reason_custom": "",
    })
    check("reject sold-out redirects", st, 302)
    order.refresh_from_db()
    check("status rejected", order.status, Order.STATUS_REJECTED)
    check("sold-out reason saved", order.reject_reason, "Продажи закончились / 已售完")
    check("visitor sees sold-out reason", "Продажи закончились / 已售完" in get(visitor, "/orders/")[1], True)
    check("staff page shows reason", "Продажи закончились / 已售完" in get(staff, "/management/orders/?status=rejected")[1], True)
    check("stats page shows rejected count", "Возвращено / 已退回" in get(staff, "/management/stats/")[1], True)

    # API returns reject_reason to Android client (HMAC Token auth)
    req = urllib.request.Request(
        BASE + "/api/login/",
        data=json.dumps({"username": "visitor1", "password": "visitor12345"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    login_json = json.loads(urllib.request.urlopen(req, timeout=8).read().decode("utf-8"))
    token = login_json["data"]["token"]
    _, api_html, _ = get(anon, "/api/orders/list/", {"Authorization": "Token " + token})
    api_orders = json.loads(api_html)["data"]
    api_order = next((x for x in api_orders if x["id"] == order.pk), None)
    check("API includes reject_reason",
          bool(api_order and api_order.get("reject_reason") == "Продажи закончились / 已售完"
               and api_order.get("status") == "rejected"), True)

    st, _, _ = post(s_nr, csrf_orders, "/management/orders/", {
        "action": "reject", "order_id": str(order.pk),
        "reason_preset": "Зал на техническом обслуживании / 展厅维护中", "reason_custom": "",
    })
    check("reject maintenance redirects", st, 302)
    order.refresh_from_db()
    check("maintenance reason saved", order.reject_reason, "Зал на техническом обслуживании / 展厅维护中")
    check("visitor sees maintenance reason", "Зал на техническом обслуживании / 展厅维护中" in get(visitor, "/orders/")[1], True)

    st, _, _ = post(s_nr, csrf_orders, "/management/orders/", {
        "action": "reject", "order_id": str(order.pk),
        "reason_preset": "Другая причина / 其他原因", "reason_custom": "Билеты закончились на этот слот / 该时段票已售罄",
    })
    check("reject custom reason redirects", st, 302)
    order.refresh_from_db()
    check("custom reason saved", order.reject_reason, "Билеты закончились на этот слот / 该时段票已售罄")

    print("=== E. Re-approve, cancel protection & permission isolation ===")
    st, _, _ = post(s_nr, csrf_orders, "/management/orders/", {
        "action": "approve", "order_id": str(order.pk),
    })
    check("re-approve rejected order", st, 302)
    order.refresh_from_db()
    check("status confirmed again", order.status, Order.STATUS_CONFIRMED)
    check("reason cleared on approve", order.reject_reason, "")

    order.status = Order.STATUS_CANCELLED
    order.save(update_fields=["status"])
    st, html, _ = post(staff, csrf_orders, "/management/orders/", {
        "action": "approve", "order_id": str(order.pk),
    })
    check("cannot approve cancelled", (st, "отменённый пользователем" in html), (200, True))
    st, html, _ = post(staff, csrf_orders, "/management/orders/", {
        "action": "reject", "order_id": str(order.pk), "reason_preset": "Продажи закончились / 已售完",
    })
    check("cannot reject cancelled", (st, "отменённый пользователем" in html), (200, True))
    check("visitor POST approve forbidden", post(visitor, csrf_of(visitor, vcj, "/management/orders/"),
          "/management/orders/", {"action": "approve", "order_id": str(order.pk)})[0], 403)

    print("=== F. Cleanup ===")
    for oid in created_ids:
        Order.objects.filter(pk=oid).delete()
    check("QA orders removed", set(Order.objects.values_list("pk", flat=True)) == base_ids, True)

    print("\nSUMMARY: {} passed, {} failed".format(PASSED, len(FAILURES)))
    if FAILURES:
        for f in FAILURES:
            print(" -", f)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
