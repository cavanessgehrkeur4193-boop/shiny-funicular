"""Verify the dedicated admin role: login entry, account CRUD, and permission boundary."""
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
from django.contrib.auth.models import User  # noqa: E402
from museums.models import UserProfile  # noqa: E402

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
        return e.code, e.read().decode("utf-8", "replace"), e.geturl()


def web_login(user, pwd, path="/login/"):
    o, cj = opener()
    csrf = csrf_of(o, cj, path)
    st, html, _ = post(o, csrf, path, {"username": user, "password": pwd})
    return o, st, html


def main():
    anon, cj = opener()
    html = get(anon, "/login/")[1]
    print("=== A. Login page entry ===")
    check("login page has exact hint", "管理员登录？" in html, True)
    check("hint links to /admin-login/", 'href="/admin-login/"' in html, True)

    print("=== B. Admin login page (username + password only) ===")
    st, html, _ = get(anon, "/admin-login/")
    check("GET /admin-login/ 200", st, 200)
    check("has username field", 'name="username"' in html, True)
    check("has password field", 'name="password"' in html, True)
    check("no register link", "/register/" not in html and "Зарегистрироваться" not in html, True)

    print("=== C. Registration cannot create admin ===")
    reg, rcj = opener()
    csrf = csrf_of(reg, rcj, "/register/")
    st, html, _ = post(reg, csrf, "/register/", {
        "username": "QA_BAD_ADMIN", "password1": "QaPass12345!", "password2": "QaPass12345!",
        "role": "admin", "phone": "",
    })
    check("register with role=admin rejected", (st, User.objects.filter(username="QA_BAD_ADMIN").exists()), (200, False))

    print("=== D. Separate login enforcement ===")
    _, st, _ = web_login("admin1", "admin12345", "/login/")
    check("admin rejected on normal /login/", st, 200)
    v, st, _ = web_login("visitor1", "visitor12345")
    check("visitor normal login ok", get(v, "/profile/")[0], 200)
    check("visitor cannot /admin-accounts/", get(v, "/admin-accounts/")[0], 403)
    s, st, _ = web_login("staff1", "staff12345")
    check("staff cannot /admin-accounts/", get(s, "/admin-accounts/")[0], 403)
    _, st, _ = web_login("visitor1", "visitor12345", "/admin-login/")
    check("visitor rejected on /admin-login/", st, 200)
    _, st, _ = web_login("staff1", "staff12345", "/admin-login/")
    check("staff rejected on /admin-login/", st, 200)

    a_nr, rcj = opener(no_redirect=True)
    csrf = csrf_of(a_nr, rcj, "/admin-login/")
    try:
        post(a_nr, csrf, "/admin-login/", {"username": "admin1", "password": "admin12345"})
    except urllib.error.HTTPError as e:
        check("admin /admin-login/ redirects", (e.code, e.headers.get("Location")), (302, "/admin-accounts/"))
    a, acj = opener()
    a_post = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(acj), NoRedirect())
    post(a, csrf_of(a, acj, "/admin-login/"), "/admin-login/",
         {"username": "admin1", "password": "admin12345"})
    csrf = csrf_of(a, acj, "/admin-accounts/")
    st, html, _ = get(a, "/admin-accounts/")
    check("admin GET /admin-accounts/ 200", st, 200)
    check("shows account table", "Имя / 用户名" in html, True)
    check("all 3 roles in create form", all(x in html for x in ("Посетитель / 游客", "Сотрудник музея / 博物馆员工", "Администратор / 管理员")), True)

    print("=== E. Admin permission boundary ===")
    for path in ["/management/", "/management/halls/", "/management/exhibits/",
                 "/management/orders/", "/management/stats/", "/orders/", "/profile/"]:
        check("admin GET " + path, get(a, path)[0], 403)
    check("admin1 is_staff=False", User.objects.get(username="admin1").is_staff, False)
    ao, acj2 = opener()
    ast, ahtml, _ = post(ao, csrf_of(ao, acj2, "/admin/login/"), "/admin/login/",
                         {"username": "admin1", "password": "admin12345", "next": "/admin/"})
    check("Django /admin/ rejects admin1", ("errornote" in ahtml and "Site administration" not in ahtml), True)

    print("=== F. Create accounts for all roles ===")
    created = []
    for suffix, role in [("V", "visitor"), ("S", "staff"), ("A", "admin")]:
        uname = "QA_ACC_" + suffix
        created.append(uname)
        st, _, _ = post(a_post, csrf, "/admin-accounts/", {
            "action": "create", "username": uname, "email": suffix.lower() + "@qa.local",
            "password1": "QaPass12345!", "password2": "QaPass12345!",
            "role": role, "phone": "13900000001",
        })
        check("create {} ({})".format(uname, role), st, 302)
        u = User.objects.filter(username=uname).first()
        p = getattr(u, "profile", None) if u else None
        check("persisted role " + role, bool(p and p.role == role and p.phone == "13900000001"), True)

    print("=== G. Inline edit of all account fields ===")
    target = User.objects.get(username="QA_ACC_V")
    st, _, _ = post(a_post, csrf, "/admin-accounts/", {
        "action": "edit_row", "user_id": str(target.pk),
        "username": "QA_ACC_V2", "password": "NewQaPass123!",
        "role": "staff", "email": "edited@qa.local", "phone": "13999999999",
        "is_active": "on",
    })
    check("inline edit redirects", st, 302)
    target.refresh_from_db()
    check("username changed", target.username, "QA_ACC_V2")
    check("role changed to staff", target.profile.role, "staff")
    check("email/phone updated", (target.email, target.profile.phone), ("edited@qa.local", "13999999999"))
    check("plain_password updated", target.profile.plain_password, "NewQaPass123!")
    check("new password works", get(web_login("QA_ACC_V2", "NewQaPass123!")[0], "/management/halls/")[0], 200)

    print("=== H. Self-demotion and duplicate username blocked ===")
    me = User.objects.get(username="admin1")
    st, html, _ = post(a, csrf, "/admin-accounts/", {
        "action": "edit_row", "user_id": str(me.pk),
        "username": "admin1", "password": "", "role": "visitor",
        "email": "admin1@qa.local", "phone": "", "is_active": "on",
    })
    check("self-demotion rejected", (st, "Нельзя понизить" in html), (200, True))
    me.refresh_from_db()
    check("own role still admin", me.profile.role, "admin")

    st, html, _ = post(a, csrf, "/admin-accounts/", {
        "action": "edit_row", "user_id": str(target.pk),
        "username": "staff1", "password": "", "role": "staff",
        "email": "edited@qa.local", "phone": "13999999999", "is_active": "on",
    })
    check("duplicate username rejected", (st, "уже занято" in html), (200, True))

    print("=== I. All fields shown inline in the list ===")
    st, html, _ = get(a, "/admin-accounts/")
    check("no separate edit page link", "?edit=" not in html, True)
    check("all fields editable in row", all(x in html for x in (
        'name="username"', 'name="password"', 'name="role"',
        'name="email"', 'name="phone"', 'name="is_active"', 'value="edit_row"')), True)
    for uname, pwd in [("visitor1", "visitor12345"), ("staff1", "staff12345"),
                       ("admin1", "admin12345"), ("QA_ACC_V2", "NewQaPass123!")]:
        check("list shows password for " + uname, (uname in html and pwd in html), True)
    check("list shows old email/phone", 'value="edited@qa.local"' in html and 'value="13999999999"' in html, True)

    # Edit without password: original password stays visible and valid
    v_user = User.objects.get(username="QA_ACC_V2")
    st, _, _ = post(a_post, csrf, "/admin-accounts/", {
        "action": "edit_row", "user_id": str(v_user.pk),
        "username": "QA_ACC_V2", "password": "", "role": "visitor",
        "email": "edited@qa.local", "phone": "13999999999", "is_active": "on",
    })
    check("edit without password redirects", st, 302)
    v_user.refresh_from_db()
    check("plain_password kept", v_user.profile.plain_password, "NewQaPass123!")
    check("old password still works", get(web_login("QA_ACC_V2", "NewQaPass123!")[0], "/orders/")[0], 200)

    check("created account password stored", User.objects.get(username="QA_ACC_S").profile.plain_password, "QaPass12345!")

    print("=== J. Inline password / inactive flag edit ===")
    qa_s = User.objects.get(username="QA_ACC_S")
    st, _, _ = post(a_post, csrf, "/admin-accounts/", {
        "action": "edit_row", "user_id": str(qa_s.pk),
        "username": "QA_ACC_S", "password": "InlinePass123!",
        "role": "staff", "email": "s@qa.local", "phone": "13900000001",
    })
    check("inline password edit redirects", st, 302)
    qa_s.refresh_from_db()
    check("inline password stored", qa_s.profile.plain_password, "InlinePass123!")
    check("unchecked is_active disables account", qa_s.is_active, False)
    o_dis, _, _ = web_login("QA_ACC_S", "InlinePass123!")
    check("disabled account cannot enter", "/login/" in get(o_dis, "/management/halls/")[2], True)

    st, html, _ = get(a, "/admin-accounts/")
    check("list input shows inline password", 'value="InlinePass123!"' in html, True)
    st, html, _ = post(a_post, csrf, "/admin-accounts/", {
        "action": "edit_row", "user_id": str(qa_s.pk),
        "username": "QA_ACC_S", "password": "short", "role": "staff",
        "email": "s@qa.local", "phone": "13900000001", "is_active": "on",
    })
    check("short inline password rejected", (st, "не короче 8" in html), (200, True))

    print("\nSUMMARY: {} passed, {} failed".format(PASSED, len(FAILURES)))
    if FAILURES:
        for f in FAILURES:
            print(" -", f)
        raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    finally:
        User.objects.filter(username__startswith="QA_").delete()
