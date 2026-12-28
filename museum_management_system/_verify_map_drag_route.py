"""Verify hall avatar dock, drag-to-place, vertical billboards and auto route."""
import http.cookiejar
import json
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
from museums.models import Hall, MapMarker  # noqa: E402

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


def json_block(html, sid):
    m = re.search(r'<script id="%s" type="application/json">(.*?)</script>' % sid, html, re.S)
    return json.loads(m.group(1)) if m else None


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
    anon, _ = opener()
    staff, scj = login("staff1", "staff12345")
    visitor, vcj = login("visitor1", "visitor12345")
    admin, acj = login("admin1", "admin12345", "/admin-login/")
    staff_nr = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(scj), NoRedirect())
    csrf_map = csrf_of(staff, scj, "/map/")
    csrf_halls = csrf_of(staff, scj, "/halls/")
    csrf_markers_admin = csrf_of(staff, scj, "/management/map-markers/")
    code = "QA-MAP-HALL"
    hall = None

    print("=== A. Public map: vertical avatars + automatic route ===")
    st, html = get(anon, "/map/")
    check("anon GET /map/ 200", st, 200)
    check("vertical billboard css", "rotateX(-90deg)" in html, True)
    check("47 deg tilt", "rotateX(" in html and "TILT = 47" in html, True)
    check("route svg layer", 'id="routeLayer"' in html and "buildRoute" in html, True)
    check("auto route from entrance", "Вход / 入口" in html and "Автомаршрут" in html, True)
    check("guest sees no drag dock", "dock-item unplaced" not in html and "place_marker" not in html, True)
    check("guest POST place_marker forbidden",
          post(visitor, csrf_of(visitor, vcj, "/map/"), "/map/",
               {"action": "place_marker", "hall_id": "1", "x": "30", "y": "30"})[0], 403)
    check("admin POST place_marker forbidden",
          post(admin, csrf_of(admin, acj, "/map/"), "/map/",
               {"action": "place_marker", "hall_id": "1", "x": "30", "y": "30"})[0], 403)

    print("=== B. New hall creates draggable avatar in dock ===")
    st, _ = post(staff_nr, csrf_halls, "/halls/", {
        "action": "create_hall_row", "code": code, "name": "QA Новый зал / 新增测试展厅",
        "floor": "3", "description": "map drag test", "map_x": "45", "map_y": "45", "is_active": "on",
    })
    check("staff creates hall", st, 302)
    hall = Hall.objects.get(code=code)
    marker, _ = MapMarker.objects.get_or_create(hall=hall)
    check("avatar marker auto-created", marker.is_placed, False)
    check("avatar defaults to default image", marker.avatar_url, "/static/museums/img/default_avatar.png")

    st, html = get(staff, "/map/")
    check("staff GET /map/ 200", st, 200)
    check("new hall avatar in dock", 'data-hall="{}"'.format(hall.pk) in html and "dock-item unplaced" in html, True)
    check("drag-to-place script present", "screenToMap" in html and "saveMarker" in html, True)
    check("markers JSON is array", isinstance(json_block(html, "markers-data"), list), True)
    check("new hall not yet on map", hall.pk not in [x["hallId"] for x in json_block(html, "markers-data")], True)

    print("=== C. Drag-to-place + automatic route update ===")
    st, html = post(staff, csrf_map, "/map/", {
        "action": "place_marker", "hall_id": str(hall.pk), "x": "130", "y": "30",
    })
    check("invalid coords rejected", (st, "от 5 до 95" in html), (200, True))
    check("marker still unplaced", MapMarker.objects.get(hall=hall).is_placed, False)

    st, html = post(staff, csrf_map, "/map/", {
        "action": "place_marker", "hall_id": str(hall.pk), "x": "33", "y": "27",
    })
    check("place_marker renders updated map", st, 200)
    marker.refresh_from_db()
    hall.refresh_from_db()
    check("marker placed", marker.is_placed, True)
    check("marker coords saved", (marker.label_x, marker.label_y), (33, 27))
    check("hall coords synced", (hall.map_x, hall.map_y), (33, 27))
    check("hall now in map markers JSON", hall.pk in [x["hallId"] for x in json_block(html, "markers-data")], True)
    check("hall removed from dock", 'data-hall="{}"'.format(hall.pk) not in html, True)
    check("route rebuilt with new hall", "Автомаршрут / 自动路线: Вход / 入口" in html, True)

    req = urllib.request.Request(
        BASE + "/api/login/",
        data=json.dumps({"username": "visitor1", "password": "visitor12345"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    token = json.loads(urllib.request.urlopen(req, timeout=8).read().decode("utf-8"))["data"]["token"]
    _, api_json = get(anon, "/api/markers/", {"Authorization": "Token " + token})
    api_ids = [m["hall_id"] for m in json.loads(api_json)["data"]]
    check("Android /api/markers/ includes placed hall", hall.pk in api_ids, True)

    print("=== D. Return avatar to dock + management markers page ===")
    st, html = get(staff, "/management/map-markers/")
    check("management markers GET 200", st, 200)
    check("management markers lists QA hall", "QA Новый зал / 新增测试展厅" in html, True)
    check("visitor management markers forbidden", get(visitor, "/management/map-markers/")[0], 403)
    check("admin management markers forbidden", get(admin, "/management/map-markers/")[0], 403)
    st, _ = post(staff_nr, csrf_markers_admin, "/management/map-markers/", {
        "action": "save_marker", "hall_id": str(hall.pk), "avatar_url": "/static/museums/img/default_avatar.png",
        "label_x": "25", "label_y": "35", "is_placed": "on",
    })
    check("management save_marker redirects", st, 302)
    marker.refresh_from_db()
    check("management updated coords", (marker.label_x, marker.label_y), (25, 35))

    st, html = post(staff, csrf_map, "/map/", {"action": "unplace_marker", "hall_id": str(hall.pk)})
    check("unplace_marker renders map", st, 200)
    marker.refresh_from_db()
    check("marker back in dock", marker.is_placed, False)
    check("hall appears in dock again", 'data-hall="{}"'.format(hall.pk) in html, True)
    _, api_json = get(anon, "/api/markers/", {"Authorization": "Token " + token})
    check("Android /api/markers/ excludes unplaced", hall.pk not in [m["hall_id"] for m in json.loads(api_json)["data"]], True)

    print("=== E. Cleanup ===")
    if hall:
        MapMarker.objects.filter(hall=hall).delete()
        hall.delete()
    check("QA hall removed", set(Hall.objects.values_list("pk", flat=True)) == base_halls, True)

    print("\nSUMMARY: {} passed, {} failed".format(PASSED, len(FAILURES)))
    if FAILURES:
        for f in FAILURES:
            print(" -", f)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
