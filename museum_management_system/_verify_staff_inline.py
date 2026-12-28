"""Verify staff inline editing on /halls/ and /exhibits/ pages."""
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
from museums.models import Exhibit, Hall, Order  # noqa: E402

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
    base_hall_count = Hall.objects.count()
    base_exhibit_count = Exhibit.objects.count()
    anon, _ = opener()
    print("=== A. Visitor / anonymous read-only ===")
    for path in ["/halls/", "/exhibits/", "/halls/1/", "/exhibits/1/"]:
        st, html, _ = get(anon, path)
        check("anon GET " + path, st, 200)
        check("no edit form " + path, "edit_hall_row" not in html and "edit_exhibit_row" not in html, True)
    check("halls page shows real DB hall", "楚文化厅" in get(anon, "/halls/")[1], True)
    check("exhibits page shows real DB exhibit", "青铜鼎" in get(anon, "/exhibits/")[1], True)
    v, vcj = login("visitor1", "visitor12345")
    check("visitor sees no hall editor", "edit_hall_row" not in get(v, "/halls/")[1], True)
    check("visitor sees no exhibit editor", "edit_exhibit_row" not in get(v, "/exhibits/")[1], True)

    a, _ = login("admin1", "admin12345", "/admin-login/")
    check("admin sees no hall editor", "edit_hall_row" not in get(a, "/halls/")[1], True)
    check("admin sees no exhibit editor", "edit_exhibit_row" not in get(a, "/exhibits/")[1], True)

    print("=== B. Staff inline editing on /halls/ ===")
    s, scj = login("staff1", "staff12345")
    csrf = csrf_of(s, scj, "/halls/")
    st, html, _ = get(s, "/halls/")
    check("staff GET /halls/ 200", st, 200)
    check("staff sees hall editor", "edit_hall_row" in html and 'name="name"' in html, True)
    check("staff still sees hall cards", 'class="grid"' in html and 'class="card"' in html, True)
    s_nr = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(scj), NoRedirect())

    hall = Hall.objects.get(code="H01")
    orig_hall = (hall.code, hall.name, hall.floor, hall.description, hall.map_x, hall.map_y, hall.is_active)
    try:
        st, _, _ = post(s_nr, csrf, "/halls/", {
            "action": "edit_hall_row", "hall_id": str(hall.pk),
            "code": "H01", "name": "QA Hall Renamed / 测试改名", "floor": "3",
            "description": "QA description", "map_x": "31", "map_y": "44", "is_active": "on",
        })
        check("hall edit redirects", st, 302)
        hall.refresh_from_db()
        check("hall fields updated", (hall.name, hall.floor, hall.description, hall.map_x, hall.map_y),
              ("QA Hall Renamed / 测试改名", "3", "QA description", 31, 44))
        check("detail page reflects edit", "QA Hall Renamed / 测试改名" in get(anon, "/halls/{}/".format(hall.pk))[1], True)
        st, html, _ = post(s, csrf, "/halls/", {
            "action": "edit_hall_row", "hall_id": str(hall.pk),
            "code": "H02", "name": "Dup / 重复", "floor": "1", "description": "",
            "map_x": "50", "map_y": "50", "is_active": "on",
        })
        check("duplicate hall code rejected", (st, "уже существует" in html), (200, True))
    finally:
        hall.code, hall.name, hall.floor, hall.description, hall.map_x, hall.map_y, hall.is_active = orig_hall
        hall.save()

    print("=== C. Staff inline editing on /exhibits/ ===")
    exhibit = Exhibit.objects.get(code="E01")
    orig_ex = (exhibit.code, exhibit.name, exhibit.hall_id, exhibit.dynasty,
               exhibit.description, exhibit.image_url, exhibit.audio_url, exhibit.is_published)
    st, html, _ = get(s, "/exhibits/")
    check("staff GET /exhibits/ 200", st, 200)
    check("staff sees exhibit editor", "edit_exhibit_row" in html and 'name="dynasty"' in html, True)
    check("staff still sees exhibit cards", 'class="grid"' in html and 'class="card"' in html, True)
    csrf = csrf_of(s, scj, "/exhibits/")
    try:
        st, _, _ = post(s_nr, csrf, "/exhibits/", {
            "action": "edit_exhibit_row", "exhibit_id": str(exhibit.pk),
            "code": "E01", "name": "QA Exhibit Renamed / 测试展品",
            "hall": str(Hall.objects.get(code="H02").pk), "dynasty": "Хань / 汉",
            "description": "QA exhibit description", "is_published": "on",
        })
        check("exhibit edit redirects", st, 302)
        exhibit.refresh_from_db()
        check("exhibit fields updated", (exhibit.name, exhibit.hall.code, exhibit.dynasty, exhibit.description),
              ("QA Exhibit Renamed / 测试展品", "H02", "Хань / 汉", "QA exhibit description"))
        check("exhibit detail reflects edit", "QA Exhibit Renamed / 测试展品" in get(anon, "/exhibits/{}/".format(exhibit.pk))[1], True)
        st, html, _ = post(s, csrf, "/exhibits/", {
            "action": "edit_exhibit_row", "exhibit_id": str(exhibit.pk),
            "code": "E02", "name": "Dup / 重复", "hall": str(exhibit.hall_id),
            "dynasty": "", "description": "", "is_published": "on",
        })
        check("duplicate exhibit code rejected", (st, "уже существует" in html), (200, True))
    finally:
        exhibit.code, exhibit.name, exhibit.hall_id, exhibit.dynasty, exhibit.description, \
            exhibit.image_url, exhibit.audio_url, exhibit.is_published = orig_ex
        exhibit.save()

    print("=== D. Staff create / delete on /halls/ and /exhibits/ ===")
    csrf_h = csrf_of(s, scj, "/halls/")
    csrf_e = csrf_of(s, scj, "/exhibits/")
    halls_html = get(s, "/halls/")[1]
    exhibits_html = get(s, "/exhibits/")[1]
    check("staff sees hall create form", "create_hall_row" in halls_html and "Новый зал" in halls_html, True)
    check("staff sees hall delete button", "delete_hall_row" in halls_html, True)
    check("staff sees hall limit counter", "/ 25" in halls_html, True)
    check("staff sees exhibit create form", "create_exhibit_row" in exhibits_html and "Новый экспонат" in exhibits_html, True)
    check("staff sees exhibit delete button", "delete_exhibit_row" in exhibits_html, True)
    check("visitor sees no create/delete", all(
        x not in get(v, "/halls/")[1] + get(v, "/exhibits/")[1]
        for x in ("create_hall_row", "delete_hall_row", "create_exhibit_row", "delete_exhibit_row")
    ), True)
    check("admin sees no create/delete", all(
        x not in get(a, "/halls/")[1] + get(a, "/exhibits/")[1]
        for x in ("create_hall_row", "delete_hall_row", "create_exhibit_row", "delete_exhibit_row")
    ), True)
    check("visitor POST create hall forbidden",
          post(v, csrf_of(v, vcj, "/halls/"), "/halls/",
               {"action": "create_hall_row", "code": "QA9", "name": "No", "map_x": "50", "map_y": "50"})[0],
          403)
    check("visitor POST delete exhibit forbidden",
          post(v, csrf_of(v, vcj, "/exhibits/"), "/exhibits/",
               {"action": "delete_exhibit_row", "exhibit_id": str(exhibit.pk)})[0],
          403)

    new_hall_code = "QA-HALL-DELETE-ME"
    try:
        st, _, _ = post(s_nr, csrf_h, "/halls/", {
            "action": "create_hall_row", "code": new_hall_code, "name": "QA New Hall / 新增展厅",
            "floor": "2", "description": "QA created", "map_x": "42", "map_y": "61", "is_active": "on",
        })
        check("create hall redirects", st, 302)
        created_hall = Hall.objects.get(code=new_hall_code)
        check("created hall in DB", (created_hall.floor, created_hall.map_x, created_hall.map_y, created_hall.is_active),
              ("2", 42, 61, True))
        check("created hall card shown", "QA New Hall / 新增展厅" in get(anon, "/halls/")[1], True)
        st, html, _ = post(s, csrf_h, "/halls/", {
            "action": "create_hall_row", "code": new_hall_code, "name": "Dup / 重复",
            "map_x": "50", "map_y": "50", "is_active": "on",
        })
        check("duplicate new hall code rejected", (st, "уже существует" in html), (200, True))
        st, html, _ = post(s, csrf_h, "/halls/", {
            "action": "create_hall_row", "code": "QA-BAD-COORD", "name": "Bad coord",
            "map_x": "abc", "map_y": "50", "is_active": "on",
        })
        check("non-numeric hall coords rejected", (st, "числами" in html), (200, True))
        st, _, _ = post(s_nr, csrf_h, "/halls/", {
            "action": "delete_hall_row", "hall_id": str(created_hall.pk),
        })
        check("delete hall redirects", st, 302)
        check("deleted hall gone from DB", Hall.objects.filter(pk=created_hall.pk).exists(), False)
        check("deleted hall gone from cards", "QA New Hall / 新增展厅" not in get(anon, "/halls/")[1], True)
    finally:
        Hall.objects.filter(code=new_hall_code).delete()

    # Hall with existing orders cannot be deleted (on_delete=PROTECT).
    protected_hall_id = Order.objects.values_list("hall_id", flat=True).first()
    if protected_hall_id:
        st, html, _ = post(s, csrf_h, "/halls/", {
            "action": "delete_hall_row", "hall_id": str(protected_hall_id),
        })
        check("protected hall delete blocked", (st, "нельзя удалить" in html.lower()), (200, True))

    # 25-hall cap on staff create form.
    fillers = []
    try:
        existing = Hall.objects.count()
        for n in range(max(0, Hall.MAX_HALLS - existing)):
            fillers.append(Hall.objects.create(
                code="QA-FILL-{:02d}".format(n), name="QA Filler {}".format(n),
                floor="1", description="", map_x=50, map_y=50, is_active=True,
            ))
        check("hall count reached limit", Hall.objects.count(), Hall.MAX_HALLS)
        st, html, _ = post(s, csrf_h, "/halls/", {
            "action": "create_hall_row", "code": "QA-OVER-LIMIT", "name": "Over limit",
            "map_x": "50", "map_y": "50", "is_active": "on",
        })
        check("staff create rejects 26th hall", (st, "Достигнут лимит" in html), (200, True))
        check("26th hall not created", Hall.objects.filter(code="QA-OVER-LIMIT").exists(), False)
    finally:
        for h in fillers:
            h.delete()

    new_ex_code = "QA-EX-DELETE-ME"
    try:
        st, _, _ = post(s_nr, csrf_e, "/exhibits/", {
            "action": "create_exhibit_row", "code": new_ex_code, "name": "QA New Exhibit / 新增展品",
            "hall": str(Hall.objects.get(code="H01").pk), "dynasty": " Цин / 清",
            "description": "QA created exhibit", "is_published": "on",
        })
        check("create exhibit redirects", st, 302)
        created_ex = Exhibit.objects.get(code=new_ex_code)
        check("created exhibit in DB", (created_ex.dynasty, created_ex.description, created_ex.is_published),
              ("Цин / 清", "QA created exhibit", True))
        check("created exhibit card shown", "QA New Exhibit / 新增展品" in get(anon, "/exhibits/")[1], True)
        st, html, _ = post(s, csrf_e, "/exhibits/", {
            "action": "create_exhibit_row", "code": new_ex_code, "name": "Dup / 重复",
            "hall": str(Hall.objects.get(code="H01").pk),
        })
        check("duplicate new exhibit code rejected", (st, "уже существует" in html), (200, True))
        st, html, _ = post(s, csrf_e, "/exhibits/", {
            "action": "create_exhibit_row", "code": "QA-BAD-HALL", "name": "Bad hall", "hall": "999999",
        })
        check("missing hall rejected on exhibit create", (st, "Зал не найден" in html), (200, True))
        st, _, _ = post(s_nr, csrf_e, "/exhibits/", {
            "action": "delete_exhibit_row", "exhibit_id": str(created_ex.pk),
        })
        check("delete exhibit redirects", st, 302)
        check("deleted exhibit gone from DB", Exhibit.objects.filter(pk=created_ex.pk).exists(), False)
        check("deleted exhibit gone from cards", "QA New Exhibit / 新增展品" not in get(anon, "/exhibits/")[1], True)
    finally:
        Exhibit.objects.filter(code=new_ex_code).delete()

    print("=== E. Data restored ===")
    check("hall restored", Hall.objects.get(pk=hall.pk).name, orig_hall[1])
    check("exhibit restored", Exhibit.objects.get(pk=exhibit.pk).name, orig_ex[1])
    check("hall count restored", Hall.objects.count(), base_hall_count)
    check("exhibit count restored", Exhibit.objects.count(), base_exhibit_count)
    check("no QA exhibits left", Exhibit.objects.filter(code__startswith="QA-").exists(), False)

    print("\nSUMMARY: {} passed, {} failed".format(PASSED, len(FAILURES)))
    if FAILURES:
        for f in FAILURES:
            print(" -", f)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
