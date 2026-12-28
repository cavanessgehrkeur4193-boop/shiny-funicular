"""Live HTTP audit of the Django backend against the teacher's requirements."""
import http.cookiejar
import json
import re
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8000"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def make_opener(no_redirect=False):
    cj = http.cookiejar.CookieJar()
    handlers = [urllib.request.HTTPCookieProcessor(cj)]
    if no_redirect:
        handlers.append(NoRedirect())
    return urllib.request.build_opener(*handlers), cj


def get(opener, path):
    try:
        r = opener.open(BASE + path, timeout=8)
        return r.status, r.read().decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), e.geturl()


def post_form(opener, cj, path, data):
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        BASE + path,
        data=body,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": BASE + path,
        },
    )
    try:
        r = opener.open(req, timeout=8)
        return r.status, r.read().decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), e.geturl()


def web_login(user, pwd, path="/login/"):
    opener, cj = make_opener()
    status, html, _ = get(opener, path)
    token = ""
    for c in cj:
        if c.name == "csrftoken":
            token = c.value
    m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
    if m:
        token = m.group(1)
    status, _, url = post_form(
        opener, cj, path,
        {"csrfmiddlewaretoken": token, "username": user, "password": pwd},
    )
    return opener, status, url


def api_json(opener, path, token=None):
    headers = {}
    if token:
        headers["Authorization"] = "Token " + token
    req = urllib.request.Request(BASE + path, headers=headers)
    try:
        r = opener.open(req, timeout=8)
        return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw


def main():
    anon, _ = make_opener()
    failures = []
    passed = 0

    def expect(label, actual, wanted):
        nonlocal passed
        ok = actual == wanted
        print("  [{}] {:52s} got={} want={}".format("OK" if ok else "FAIL", label, actual, wanted))
        if ok:
            passed += 1
        else:
            failures.append(label)

    print("=== A. Public HTML pages (anonymous) ===")
    for path in ["/", "/halls/", "/halls/1/", "/exhibits/", "/exhibits/1/",
                 "/map/", "/register/", "/login/", "/admin/login/"]:
        st, _, _ = get(anon, path)
        expect("GET " + path, st, 200)

    print("=== B. Protected HTML pages (anonymous -> login redirect) ===")
    no_redir, _ = make_opener(no_redirect=True)
    for path in ["/orders/create/", "/orders/", "/profile/", "/management/",
                 "/management/halls/", "/management/exhibits/", "/management/orders/",
                 "/management/map-markers/", "/management/users/", "/management/stats/"]:
        try:
            st = no_redir.open(BASE + path, timeout=8).status
            loc = ""
        except urllib.error.HTTPError as e:
            st, loc = e.code, e.headers.get("Location", "")
        expect("GET " + path, (st, "/login/" in loc), (302, True))

    print("=== C. Role permission matrix ===")
    v, st, url = web_login("visitor1", "visitor12345")
    expect("visitor1 login", st, 200)
    expect("visitor GET /orders/", get(v, "/orders/")[0], 200)
    expect("visitor GET /profile/", get(v, "/profile/")[0], 200)
    expect("visitor GET /management/", get(v, "/management/")[0], 403)
    expect("visitor GET /management/users/", get(v, "/management/users/")[0], 403)

    s, st, url = web_login("staff1", "staff12345")
    expect("staff1 login", st, 200)
    expect("staff GET /management/", get(s, "/management/")[0], 200)
    expect("staff GET /management/halls/", get(s, "/management/halls/")[0], 200)
    expect("staff GET /management/stats/", get(s, "/management/stats/")[0], 200)
    expect("staff GET /management/users/", get(s, "/management/users/")[0], 403)

    a, st, url = web_login("admin1", "admin12345", "/admin-login/")
    expect("admin1 /admin-login/", st, 200)
    expect("admin GET /admin-accounts/", get(a, "/admin-accounts/")[0], 200)
    expect("admin GET /management/users/ (redirect)", get(a, "/management/users/")[0], 200)
    expect("admin GET /management/stats/", get(a, "/management/stats/")[0], 403)
    expect("admin redirected away from /admin/", "/admin/login/" in get(a, "/admin/")[2], True)

    print("=== D. Public JSON API ===")
    for path in ["/api/halls/", "/api/exhibits/", "/api/exhibits/1/", "/api/markers/",
                 "/api/exhibitions/", "/api/exhibitions/1/", "/api/tickets/",
                 "/api/search/?q=%E5%95%86", "/api/stats/", "/api/reviews/"]:
        st, data = api_json(anon, path)
        expect("GET " + path, (st, data.get("code") if isinstance(data, dict) else "?"), (200, 0))

    print("=== E. Authenticated JSON API + HMAC token ===")
    # login is POST; do a real POST
    req = urllib.request.Request(
        BASE + "/api/login/",
        data=json.dumps({"username": "visitor1", "password": "visitor12345"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    r = anon.open(req, timeout=8)
    login_data = json.loads(r.read().decode("utf-8"))
    token = login_data.get("data", {}).get("token", "")
    expect("POST /api/login/", (r.status, login_data.get("code"), bool(token)), (200, 0, True))
    expect("GET /api/orders/list/ (no token)", api_json(anon, "/api/orders/list/")[0], 401)
    expect("GET /api/profile/ (no token)", api_json(anon, "/api/profile/")[0], 401)
    for path in ["/api/orders/list/", "/api/profile/", "/api/payments/", "/api/stats/"]:
        st, data = api_json(anon, path, token)
        expect("GET " + path + " (token)", (st, data.get("code") if isinstance(data, dict) else "?"), (200, 0))
    expect("GET /api/permissions/ (visitor token)", api_json(anon, "/api/permissions/", token)[0], 403)
    req_a = urllib.request.Request(
        BASE + "/api/login/",
        data=json.dumps({"username": "admin1", "password": "admin12345"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    admin_token = json.loads(anon.open(req_a, timeout=8).read().decode("utf-8"))["data"]["token"]
    st, data = api_json(anon, "/api/permissions/", admin_token)
    expect("GET /api/permissions/ (admin token)", (st, data.get("code")), (200, 0))

    print("=== F. Static default images ===")
    for p in ["/static/museums/img/default_hall.png",
              "/static/museums/img/default_exhibit.png",
              "/static/museums/img/default_avatar.png"]:
        expect("GET " + p, get(anon, p)[0], 200)

    print("\nSUMMARY: {} passed, {} failed".format(passed, len(failures)))
    if failures:
        print("FAILURES:")
        for f in failures:
            print(" -", f)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
