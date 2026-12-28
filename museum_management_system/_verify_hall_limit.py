"""Verify hall creation page and the 25-hall cap."""
import http.cookiejar
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

import django

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "museum.settings")
django.setup()
from museums.models import Hall  # noqa: E402

BASE = "http://127.0.0.1:8000"
FAILURES = []
PASSED = 0


def check(label, actual, wanted):
    global PASSED
    ok = actual == wanted
    print("  [{}] {:56s} got={} want={}".format("OK" if ok else "FAIL", label, actual, wanted))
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


def get(o, path):
    try:
        r = o.open(BASE + path, timeout=8)
        return r.status, r.read().decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), e.geturl()


def login(user, pwd, no_redirect=False):
    o, cj = opener(no_redirect=no_redirect)
    st, html, _ = get(o, "/login/")
    m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
    token = m.group(1) if m else next((c.value for c in cj if c.name == "csrftoken"), "")
    data = urllib.parse.urlencode(
        {"csrfmiddlewaretoken": token, "username": user, "password": pwd}
    ).encode("utf-8")
    req = urllib.request.Request(
        BASE + "/login/", data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded", "Referer": BASE + "/login/"},
    )
    try:
        o.open(req, timeout=8)
    except urllib.error.HTTPError as e:
        if e.code != 302:
            raise
    return o, next((c.value for c in cj if c.name == "csrftoken"), token)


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


def main():
    original = Hall.objects.count()
    print("=== Baseline ===")
    print("  Existing halls:", original, "MAX_HALLS:", Hall.MAX_HALLS)
    check("MAX_HALLS == 25", Hall.MAX_HALLS, 25)

    print("=== Access control ===")
    anon, _ = opener(no_redirect=True)
    try:
        st = anon.open(BASE + "/management/halls/", timeout=8).status
        loc = ""
    except urllib.error.HTTPError as e:
        st, loc = e.code, e.headers.get("Location", "")
    check("anonymous redirect to /login/", (st, "/login/" in loc), (302, True))
    v, _ = login("visitor1", "visitor12345")
    check("visitor forbidden", get(v, "/management/halls/")[0], 403)

    s, csrf = login("staff1", "staff12345")
    st, html, _ = get(s, "/management/halls/")
    check("staff GET 200", st, 200)
    check("counter shows baseline", "{} / 25".format(original) in html, True)
    check("real hall name in table", "楚文化厅" in html, True)
    check("create form present", 'name="code"' in html and 'name="name"' in html, True)

    print("=== Create a hall ===")
    s_nr, csrf_nr = login("staff1", "staff12345", no_redirect=True)
    st, html, url = post(s_nr, csrf_nr, "/management/halls/", {
        "code": "QA_HALL_99",
        "name": "Тестовый зал / 测试展厅",
        "floor": "3",
        "description": "Проверка создания / 创建功能验证",
        "map_x": "40",
        "map_y": "60",
        "is_active": "on",
    })
    check("POST redirects after create", (st, url.endswith("/management/halls/")), (302, True))
    s, csrf = login("staff1", "staff12345")
    check("hall count +1", Hall.objects.count(), original + 1)
    created = Hall.objects.filter(code="QA_HALL_99").first()
    check("new hall persisted", bool(created and created.floor == "3" and created.map_x == 40), True)
    st, html, _ = get(s, "/management/halls/")
    check("counter updated", "{} / 25".format(original + 1) in html, True)
    check("new hall visible", "Тестовый зал / 测试展厅" in html, True)

    print("=== Duplicate code rejected ===")
    st, html, _ = post(s, csrf, "/management/halls/", {
        "code": "QA_HALL_99", "name": "Дубликат / 重复", "floor": "1",
        "description": "", "map_x": "50", "map_y": "50",
    })
    check("duplicate POST returns 200 with error", (st, "уже существует" in html), (200, True))
    check("count unchanged after duplicate", Hall.objects.count(), original + 1)

    print("=== Cap at 25 ===")
    need = 25 - Hall.objects.count()
    for i in range(need):
        Hall.objects.create(code="QA_CAP_{:02d}".format(i), name="QA Cap {}".format(i))
    check("filled to 25", Hall.objects.count(), 25)
    st, html, _ = get(s, "/management/halls/")
    check("counter shows 25 / 25", "25 / 25" in html, True)
    check("limit notice visible", "Лимит достигнут / 已达上限" in html, True)
    check("create form hidden", 'name="code"' not in html, True)
    st, html, _ = post(s, csrf, "/management/halls/", {
        "code": "QA_OVER_LIMIT", "name": "Over / 超限", "floor": "1",
        "description": "", "map_x": "50", "map_y": "50",
    })
    check("POST over cap rejected", (st, "Достигнут лимит" in html), (200, True))
    check("count still 25", Hall.objects.count(), 25)

    print("=== Cleanup ===")
    Hall.objects.filter(code__startswith="QA_").delete()
    check("restored baseline", Hall.objects.count(), original)

    print("\nSUMMARY: {} passed, {} failed".format(PASSED, len(FAILURES)))
    if FAILURES:
        for f in FAILURES:
            print(" -", f)
        raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    finally:
        Hall.objects.filter(code__startswith="QA_").delete()
