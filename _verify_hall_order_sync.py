"""Verify visitor order pages stay in sync with staff hall edits."""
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
    try:
        r = o.open(urllib.request.Request(BASE + path, headers=headers or {}), timeout=8)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def csrf_of(o, cj, path):
    _, html = get(o, path)
    m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
    return m.group(1) if m else next((c.value for c in cj if c.name == "csrftoken"), "")


def post(o, csrf, path, fields):
    data = dict(fields)
    data["csrfmiddlewaretoken"] = csrf
    req = urllib.request.Request(
        BASE + path, data=urllib.parse.urlencode(data).encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded", "Referer": BASE + path},
    )
    try:
        r = o.open(req, timeout=8)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def login(user, pwd, path="/login/"):
    o, cj = opener()
    post(o, csrf_of(o, cj, path), path, {"username": user, "password": pwd})
    return o, cj


def main():
    base_halls = set(Hall.objects.values_list("pk", flat=True))
    base_orders = set(Order.objects.values_list("pk", flat=True))
    code = "QA-SYNC-HALL"
    name1 = "QA Синхронизация зала / 同步测试展厅 A"
    name2 = "QA Переименованный зал / 同步改名展厅 B"
    staff, scj = login("staff1", "staff12345")
    visitor, vcj = login("visitor1", "visitor12345")
    staff_nr = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(scj), NoRedirect())
    visitor_nr = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(vcj), NoRedirect())
    csrf_halls = csrf_of(staff, scj, "/halls/")
    csrf_create = csrf_of(visitor, vcj, "/orders/create/")

    hall = None
    order = None
    try:
        print("=== A. Staff creates hall -> visitor sees it ===")
        st, _ = post(staff_nr, csrf_halls, "/halls/", {
            "action": "create_hall_row", "code": code, "name": name1,
            "floor": "3", "description": "sync test", "map_x": "40", "map_y": "40", "is_active": "on",
        })
        check("staff creates hall", st, 302)
        hall = Hall.objects.get(code=code)
        check("visitor /orders/create/ lists new hall", name1 in get(visitor, "/orders/create/")[1], True)
        check("visitor /halls/ card shows new hall", name1 in get(visitor, "/halls/")[1], True)

        print("=== B. Visitor submits order for that hall ===")
        st, _ = post(visitor_nr, csrf_create, "/orders/create/", {
            "hall": str(hall.pk), "visit_date": date.today().isoformat(),
            "time_slot": "12:00-15:00", "quantity": "1",
        })
        check("visitor order created", st, 302)
        order = Order.objects.filter(user__username="visitor1").exclude(pk__in=base_orders).order_by("-pk").first()
        check("order linked to new hall", bool(order and order.hall_id == hall.pk), True)
        check("visitor /orders/ shows name1", name1 in get(visitor, "/orders/")[1], True)
        check("staff /management/orders/ shows name1", name1 in get(staff, "/management/orders/")[1], True)

        print("=== C. Staff renames hall -> existing order updates immediately ===")
        st, _ = post(staff_nr, csrf_halls, "/halls/", {
            "action": "edit_hall_row", "hall_id": str(hall.pk), "code": code,
            "name": name2, "floor": "3", "description": "sync test",
            "map_x": "40", "map_y": "40", "is_active": "on",
        })
        check("staff renames hall", st, 302)
        check("visitor /orders/ shows name2", name2 in get(visitor, "/orders/")[1], True)
        check("visitor /orders/ no longer shows name1", name1 not in get(visitor, "/orders/")[1], True)
        check("visitor /orders/create/ shows name2", name2 in get(visitor, "/orders/create/")[1], True)
        check("visitor /halls/ card shows name2", name2 in get(visitor, "/halls/")[1], True)
        check("staff /management/orders/ shows name2", name2 in get(staff, "/management/orders/")[1], True)
        check("staff /management/stats/ shows name2", name2 in get(staff, "/management/stats/")[1], True)

        req = urllib.request.Request(
            BASE + "/api/login/",
            data=json.dumps({"username": "visitor1", "password": "visitor12345"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        token = json.loads(urllib.request.urlopen(req, timeout=8).read().decode("utf-8"))["data"]["token"]
        _, api_halls = get(visitor, "/api/halls/", {"Authorization": "Token " + token})
        _, api_orders = get(visitor, "/api/orders/list/", {"Authorization": "Token " + token})
        check("Android /api/halls/ shows name2",
              any(h["name"] == name2 for h in json.loads(api_halls)["data"]), True)
        check("Android /api/orders/list/ shows name2",
              any(o["hall_name"] == name2 for o in json.loads(api_orders)["data"]), True)

        print("=== D. Staff closes hall -> removed from order form, kept on existing order ===")
        st, _ = post(staff_nr, csrf_halls, "/halls/", {
            "action": "edit_hall_row", "hall_id": str(hall.pk), "code": code,
            "name": name2, "floor": "3", "description": "sync test",
            "map_x": "40", "map_y": "40",
        })
        check("staff closes hall", st, 302)
        check("closed hall hidden from /orders/create/", name2 not in get(visitor, "/orders/create/")[1], True)
        check("existing order still shows current hall name", name2 in get(visitor, "/orders/")[1], True)
    finally:
        if order:
            Order.objects.filter(pk=order.pk).delete()
        if hall:
            Hall.objects.filter(pk=hall.pk).delete()

    print("=== E. Restored ===")
    check("halls restored", set(Hall.objects.values_list("pk", flat=True)) == base_halls, True)
    check("orders restored", set(Order.objects.values_list("pk", flat=True)) == base_orders, True)
    check("no static hall names in order templates", all(
        x not in open(os.path.join(os.path.dirname(__file__), "museums", "templates", "museums", t), encoding="utf-8").read()
        for t in ("order_create.html", "order_list.html", "management_orders.html")
        for x in ("Зал древней цивилизации", "Зал керамики", "Зал сокровищ")
    ), True)

    print("\nSUMMARY: {} passed, {} failed".format(PASSED, len(FAILURES)))
    if FAILURES:
        for f in FAILURES:
            print(" -", f)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
