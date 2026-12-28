"""Verify right-side exhibit image and staff photo upload on every exhibit detail page."""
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
from django.conf import settings  # noqa: E402
from museums.models import Exhibit  # noqa: E402

BASE = "http://127.0.0.1:8000"
FAILURES = []
PASSED = 0

# Minimal valid 1x1 PNG
PNG_1PX = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)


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
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def csrf_of(o, cj, path):
    _, html = get(o, path)
    m = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
    return m.group(1) if m else next((c.value for c in cj if c.name == "csrftoken"), "")


def post_form(o, csrf, path, fields):
    data = dict(fields)
    data["csrfmiddlewaretoken"] = csrf
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        BASE + path, data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded", "Referer": BASE + path},
    )
    try:
        r = o.open(req, timeout=8)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def post_upload(o, csrf, path, filename, content, content_type="image/png"):
    boundary = "----MuseumQABoundary9f8e7d"
    parts = []
    for key, value in [("csrfmiddlewaretoken", csrf), ("action", "upload_image")]:
        parts.append(
            ("--{}\r\nContent-Disposition: form-data; name=\"{}\"\r\n\r\n{}\r\n".format(
                boundary, key, value
            )).encode("utf-8")
        )
    parts.append((
        "--{}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{}\"\r\n"
        "Content-Type: {}\r\n\r\n".format(boundary, filename, content_type)
    ).encode("utf-8") + content + b"\r\n")
    parts.append(("--{}--\r\n".format(boundary)).encode("utf-8"))
    body = b"".join(parts)
    req = urllib.request.Request(
        BASE + path, data=body,
        headers={
            "Content-Type": "multipart/form-data; boundary=" + boundary,
            "Referer": BASE + path,
        },
    )
    try:
        r = o.open(req, timeout=8)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def login(user, pwd, path="/login/"):
    o, cj = opener()
    csrf = csrf_of(o, cj, path)
    try:
        post_form(o, csrf, path, {"username": user, "password": pwd})
    except urllib.error.HTTPError:
        pass
    return o, cj


def main():
    anon, _ = opener()
    staff, scj = login("staff1", "staff12345")
    visitor, vcj = login("visitor1", "visitor12345")
    admin, acj = login("admin1", "admin12345", "/admin-login/")
    s_nr = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(scj), NoRedirect())

    exhibits = list(Exhibit.objects.all().order_by("pk"))
    check("at least 6 exhibit detail pages present", len(exhibits) >= 6, True)

    print("=== A. Right-side image on ALL exhibit detail pages ===")
    for e in exhibits:
        path = "/exhibits/{}/".format(e.pk)
        st, html = get(anon, path)
        check("anon {} 200".format(path), st, 200)
        check("anon {} photo img".format(path), "exhibit-photo-frame" in html and "Фотография экспоната" in html, True)
        check("anon {} no upload form".format(path), "upload_image" not in html, True)
        st, html = get(staff, path)
        check("staff {} 200".format(path), st, 200)
        check("staff {} upload form".format(path), 'value="upload_image"' in html and 'enctype="multipart/form-data"' in html, True)
        check("staff {} single lower card".format(path),
              "exhibit-lower-card" in html and "exhibit-detail-layout" not in html, True)
        check("staff {} upload in lower card".format(path),
              html.find("exhibit-lower-card") < html.find('value="upload_image"') < html.find("Аудиогид"), True)
        check("visitor {} no upload form".format(path), "upload_image" not in get(visitor, path)[1], True)
        check("admin {} no upload form".format(path), "upload_image" not in get(admin, path)[1], True)

    print("=== B. Staff upload, preview & permissions ===")
    target = exhibits[0]
    path = "/exhibits/{}/".format(target.pk)
    original_url = target.image_url
    original_file = None
    original_bytes = None
    if original_url.startswith("/static/museums/uploads/"):
        candidate = settings.BASE_DIR / "museums" / original_url.lstrip("/")
        if candidate.is_file():
            original_file = candidate
            original_bytes = candidate.read_bytes()
    uploaded_path = None
    try:
        csrf = csrf_of(staff, scj, path)
        v_csrf = csrf_of(visitor, vcj, path)
        a_csrf = csrf_of(admin, acj, path)
        expected_before = original_url or "/static/museums/img/default_exhibit.png"
        check("current photo shown before upload",
              expected_before in get(anon, path)[1], True)

        st, _ = post_upload(visitor, v_csrf, path, "qa.png", PNG_1PX)
        check("visitor upload forbidden", st, 403)
        st, _ = post_upload(admin, a_csrf, path, "qa.png", PNG_1PX)
        check("admin upload forbidden", st, 403)

        st, html = post_upload(staff, csrf, path, "bad.txt", b"not an image", "text/plain")
        check("bad extension rejected", (st, "Допустимы только" in html), (200, True))
        st, html = post_upload(staff, csrf, path, "fake.png", b"not a real png")
        check("fake PNG content rejected", (st, "не является изображением" in html), (200, True))
        st, html = post_upload(staff, csrf, path, "big.png", PNG_1PX + b"x" * (5 * 1024 * 1024))
        check("oversize upload rejected", (st, "слишком большой" in html), (200, True))

        st, _, = post_upload(s_nr, csrf, path, "qa_photo.png", PNG_1PX)
        check("valid upload redirects", st, 302)
        target.refresh_from_db()
        uploaded_path = target.image_url
        check("image_url saved under uploads", uploaded_path.startswith("/static/museums/uploads/exhibit_"), True)
        check("uploaded file exists on disk",
              (settings.BASE_DIR / "museums" / uploaded_path.lstrip("/")).is_file(), True)
        st, _ = get(anon, uploaded_path)
        check("uploaded image served over HTTP", st, 200)
        check("detail page renders uploaded image", uploaded_path in get(anon, path)[1], True)
        check("detail page shows uploaded label", "Загруженное фото" in get(anon, path)[1], True)
        check("API returns uploaded image", uploaded_path in get(anon, "/api/exhibits/{}/".format(target.pk))[1], True)

        # Re-upload replaces previous file (no orphan left behind)
        first_file = settings.BASE_DIR / "museums" / uploaded_path.lstrip("/")
        st, _ = post_upload(s_nr, csrf, path, "qa_photo2.png", PNG_1PX)
        check("re-upload redirects", st, 302)
        target.refresh_from_db()
        check("old uploaded file cleaned up", first_file.exists(), False)
        check("new upload path differs", target.image_url != uploaded_path, True)
    finally:
        if target:
            target.refresh_from_db()
            new_url = target.image_url
            Exhibit.objects.filter(pk=target.pk).update(image_url=original_url)
            if new_url.startswith("/static/museums/uploads/"):
                f = settings.BASE_DIR / "museums" / new_url.lstrip("/")
                if f.is_file():
                    f.unlink()
        if original_file is not None and original_bytes is not None:
            original_file.write_bytes(original_bytes)

    print("=== C. Data restored ===")
    check("image_url restored", Exhibit.objects.get(pk=target.pk).image_url, original_url)
    expected_uploads = [original_file.name] if original_file else []
    actual_uploads = sorted(f.name for f in (settings.BASE_DIR / "museums" / "static" / "museums" / "uploads").glob("*"))
    check("only original upload remains", actual_uploads, expected_uploads)

    print("\nSUMMARY: {} passed, {} failed".format(PASSED, len(FAILURES)))
    if FAILURES:
        for f in FAILURES:
            print(" -", f)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
