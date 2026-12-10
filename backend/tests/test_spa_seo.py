"""What search engines may index: prerendered public pages on portfyl.com only,
the app shell never, nothing on any other host. See spa_serving.py and
docs/superpowers/plans/2026-11-09-portfyl-seo.md (Wave 1, S3)."""

from __future__ import annotations

import json
import os
import pathlib

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

import spa_serving
from main import _spa_file_response


@pytest.fixture
def dist(tmp_path):
    (tmp_path / "index.html").write_text("<!doctype html><div id=root></div>", encoding="utf-8")
    (tmp_path / "robots.txt").write_text("User-agent: *\nDisallow: /api/\n", encoding="utf-8")
    (tmp_path / "sitemap.xml").write_text("<urlset/>", encoding="utf-8")
    (tmp_path / "logo.png").write_bytes(b"png")
    pages = tmp_path / "prerendered"
    (pages / "en").mkdir(parents=True)
    (pages / "de").mkdir()
    (pages / "index.html").write_text("<h1>Vaše investice.</h1>", encoding="utf-8")
    (pages / "en" / "index.html").write_text("<h1>Your investments.</h1>", encoding="utf-8")
    (pages / "de" / "index.html").write_text("<h1>Deine Investments.</h1>", encoding="utf-8")
    (tmp_path / ".vite").mkdir()
    (tmp_path / ".vite" / "manifest.json").write_text("{}", encoding="utf-8")
    return str(tmp_path)


PUBLIC = spa_serving.PUBLIC_HOST


@pytest.mark.parametrize(("path", "page"), [("", "prerendered/index.html"), ("en/", "prerendered/en/index.html"), ("de/", "prerendered/de/index.html")])
def test_public_pages_are_prerendered_and_indexable_on_the_public_host(dist, path, page):
    response = _spa_file_response(path, dist, host=PUBLIC)

    assert response.path.replace("\\", "/").endswith(page)
    assert "x-robots-tag" not in response.headers
    assert response.headers["cache-control"] == "no-cache"


@pytest.mark.parametrize(("path", "query", "location"), [("en", "", "/en/"), ("de", "utm_source=x", "/de/?utm_source=x")])
def test_a_page_has_one_url_the_slashless_form_redirects(dist, path, query, location):
    response = _spa_file_response(path, dist, host=PUBLIC, query=query)

    assert response.status_code == 301
    assert response.headers["location"] == location


@pytest.mark.parametrize("path", ["dashboard", "login", "terms", "fr/", "en/extra", "nonsense"])
def test_every_other_route_gets_the_noindex_app_shell(dist, path):
    response = _spa_file_response(path, dist, host=PUBLIC)

    assert response.path.endswith("index.html")
    assert "prerendered" not in response.path
    assert response.headers["x-robots-tag"] == spa_serving.NOINDEX


# The public /demo was retired on 2026-11-18 (the landing page has five mini
# demos instead). Old links, bookmarks and indexed URLs get a 301 to "/".
RETIRED_DEMO_PATHS = ["demo", "demo/", "demo/allocation", "demo/stock/MSFT"]
PREVIEW_HOST = "portfyl-812512242326.europe-west1.run.app"


@pytest.mark.parametrize("host", [PUBLIC, PREVIEW_HOST, "localhost"])
@pytest.mark.parametrize("path", RETIRED_DEMO_PATHS)
def test_the_retired_demo_redirects_to_the_home_page(dist, host, path):
    target = spa_serving.resolve(path, dist, host=host)

    assert target.redirect == "/"
    assert target.file is None and target.body is None
    if host == PUBLIC:
        assert "X-Robots-Tag" not in target.headers
    else:
        assert target.headers["X-Robots-Tag"] == spa_serving.NOINDEX


@pytest.mark.parametrize("host", [PUBLIC, PREVIEW_HOST, "localhost"])
@pytest.mark.parametrize("path", RETIRED_DEMO_PATHS)
def test_the_retired_demo_redirect_keeps_the_query(dist, host, path):
    target = spa_serving.resolve(path, dist, host=host, query="utm_source=x")

    assert target.redirect == "/?utm_source=x"


@pytest.mark.parametrize("path", ["demolition", "demo.png", "demos", "demo-extra/allocation", "en/demo", "xdemo/allocation"])
def test_paths_that_only_look_like_the_retired_demo_are_unchanged(dist, path):
    (pathlib.Path(dist) / "demo.png").write_bytes(b"png")
    target = spa_serving.resolve(path, dist, host=PUBLIC)

    assert target.redirect is None
    if path == "demo.png":
        assert target.file.endswith("demo.png")
        assert "X-Robots-Tag" not in target.headers
    else:
        assert target.file.endswith("index.html") and "prerendered" not in target.file
        assert target.headers["X-Robots-Tag"] == spa_serving.NOINDEX


@pytest.mark.parametrize("path", RETIRED_DEMO_PATHS)
def test_the_tracker_host_leaves_demo_to_the_app(dist, path):
    target = spa_serving.resolve(path, dist, host=spa_serving.TRACKER_HOST)

    assert target.redirect is None
    assert target.file.endswith("index.html") and "prerendered" not in target.file
    assert target.headers["X-Robots-Tag"] == spa_serving.NOINDEX


@pytest.mark.parametrize("path", ["prerendered/en/index.html", "prerendered/index.html", ".vite/manifest.json"])
def test_build_bookkeeping_is_not_served_as_a_page(dist, path):
    response = _spa_file_response(path, dist, host=PUBLIC)

    assert response.path.endswith("index.html") and "prerendered" not in response.path
    assert response.headers["x-robots-tag"] == spa_serving.NOINDEX


def test_robots_and_sitemap_are_real_files_on_the_public_host(dist):
    robots = _spa_file_response("robots.txt", dist, host=PUBLIC)
    sitemap = _spa_file_response("sitemap.xml", dist, host=PUBLIC)

    assert robots.path.endswith("robots.txt")
    assert sitemap.path.endswith("sitemap.xml")
    assert "x-robots-tag" not in robots.headers


@pytest.mark.parametrize("host", [spa_serving.TRACKER_HOST, "portfyl-812512242326.europe-west1.run.app", "localhost", ""])
def test_other_hosts_disallow_everything_and_are_noindex(dist, host):
    robots = _spa_file_response("robots.txt", dist, host=host)
    logo = _spa_file_response("logo.png", dist, host=host)

    assert robots.body.decode() == spa_serving.DISALLOW_ALL_ROBOTS
    assert robots.headers["x-robots-tag"] == spa_serving.NOINDEX
    assert logo.headers["x-robots-tag"] == spa_serving.NOINDEX


def test_the_tracker_host_never_gets_the_landing_html(dist):
    response = _spa_file_response("", dist, host=spa_serving.TRACKER_HOST)

    assert response.path.endswith("index.html") and "prerendered" not in response.path
    assert response.headers["x-robots-tag"] == spa_serving.NOINDEX


def test_preview_hosts_still_render_landing_pages_but_noindex(dist):
    response = _spa_file_response("en/", dist, host="portfyl-812512242326.europe-west1.run.app")

    assert response.path.replace("\\", "/").endswith("prerendered/en/index.html")
    assert response.headers["x-robots-tag"] == spa_serving.NOINDEX


def test_path_traversal_cannot_leave_dist(dist):
    response = _spa_file_response("../secret.txt", dist, host=PUBLIC)

    assert response.path.endswith("index.html")


@pytest.mark.parametrize(
    ("headers", "host"),
    [
        ({"host": "portfyl.com"}, "portfyl.com"),
        ({"host": "PORTFYL.com:443"}, "portfyl.com"),
        ({"host": "portfyl-1.europe-west1.run.app", "x-forwarded-host": "app.portfyl.com"}, "app.portfyl.com"),
        ({"x-forwarded-host": "app.portfyl.com, proxy.internal"}, "app.portfyl.com"),
        ({}, ""),
    ],
)
def test_request_host_prefers_the_worker_forwarded_host(headers, host):
    assert spa_serving.request_host(headers) == host


def test_the_spa_fallback_route_applies_the_rules_end_to_end(dist):
    """The real FastAPI route, not just the helper: host and query come from the request."""
    app = FastAPI()

    @app.get("/{full_path:path}")
    def spa(full_path: str, request: Request):
        return _spa_file_response(full_path, dist, host=spa_serving.request_host(request.headers), query=request.url.query)

    client = TestClient(app)
    landing = client.get("/en/", headers={"host": "portfyl.com"})
    redirect = client.get("/de?x=1", headers={"host": "portfyl.com"}, follow_redirects=False)
    tracker = client.get("/", headers={"host": "portfyl-1.run.app", "x-forwarded-host": "app.portfyl.com"})
    retired_demo = client.get("/demo/allocation", headers={"host": "portfyl.com"}, follow_redirects=False)
    retired_demo_query = client.get("/demo?utm_source=x", headers={"host": "portfyl.com"}, follow_redirects=False)

    assert retired_demo.status_code == 301 and retired_demo.headers["location"] == "/"
    assert retired_demo_query.status_code == 301 and retired_demo_query.headers["location"] == "/?utm_source=x"
    assert landing.status_code == 200 and "Your investments." in landing.text
    assert "x-robots-tag" not in landing.headers
    assert redirect.status_code == 301 and redirect.headers["location"] == "/de/?x=1"
    assert tracker.headers["x-robots-tag"] == spa_serving.NOINDEX and "Vaše" not in tracker.text


def test_security_txt_is_a_real_text_file_not_the_app_shell(dist):
    """RFC 9116: /.well-known/security.txt must be text/plain (utf-8), the
    file itself (not the SPA HTML fallback), and indexable on the public host."""
    well_known = pathlib.Path(dist) / ".well-known"
    well_known.mkdir()
    (well_known / "security.txt").write_text(
        "Contact: mailto:support@portfyl.com\nExpires: 2027-10-22T00:00:00.000Z\n",
        encoding="utf-8",
    )
    app = FastAPI()

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"])
    def spa(full_path: str, request: Request):
        return _spa_file_response(full_path, dist, host=spa_serving.request_host(request.headers), query=request.url.query)

    client = TestClient(app)
    public = client.get("/.well-known/security.txt", headers={"host": PUBLIC})
    head = client.head("/.well-known/security.txt", headers={"host": PUBLIC})
    preview = client.get("/.well-known/security.txt", headers={"host": PREVIEW_HOST})

    assert public.status_code == 200
    assert public.headers["content-type"] == "text/plain; charset=utf-8"
    assert public.text.startswith("Contact: mailto:support@portfyl.com")
    assert "<div id=root>" not in public.text
    assert "x-robots-tag" not in public.headers
    assert head.status_code == 200 and head.headers["content-type"] == "text/plain; charset=utf-8"
    # Other hosts stay noindex like every other file, but still serve the text.
    assert preview.headers["content-type"] == "text/plain; charset=utf-8"
    assert preview.headers["x-robots-tag"] == spa_serving.NOINDEX


# Content pages (guides, broker pages, explainers): prerendered by the cloud
# build into prerendered/<path>/, exactly like the landing pages. The server
# keeps no list of them; a page is public when its index.html exists.
CONTENT_PAGES = {
    "sledovani-portfolia-trading-212": "Sledování portfolia",
    "en/trading-212-portfolio-tracker": "Trading 212 portfolio tracker",
}


@pytest.fixture
def content_dist(dist):
    for path, heading in CONTENT_PAGES.items():
        directory = pathlib.Path(dist) / "prerendered" / path
        directory.mkdir(parents=True)
        (directory / "index.html").write_text(f"<h1>{heading}</h1>", encoding="utf-8")
    return dist


def _is_app_shell(response, dist):
    return pathlib.Path(response.path) == pathlib.Path(dist) / "index.html"


@pytest.mark.parametrize("slug", CONTENT_PAGES)
def test_content_pages_are_prerendered_and_indexable_on_the_public_host(content_dist, slug):
    response = _spa_file_response(f"{slug}/", content_dist, host=PUBLIC)

    assert response.path.replace("\\", "/").endswith(f"prerendered/{slug}/index.html")
    assert "x-robots-tag" not in response.headers
    assert response.headers["cache-control"] == "no-cache"


@pytest.mark.parametrize(("slug", "query", "location"), [
    ("sledovani-portfolia-trading-212", "", "/sledovani-portfolia-trading-212/"),
    ("en/trading-212-portfolio-tracker", "utm_source=x", "/en/trading-212-portfolio-tracker/?utm_source=x"),
])
def test_a_content_page_has_one_url_the_slashless_form_redirects(content_dist, slug, query, location):
    response = _spa_file_response(slug, content_dist, host=PUBLIC, query=query)

    assert response.status_code == 301
    assert response.headers["location"] == location
    assert "x-robots-tag" not in response.headers


@pytest.mark.parametrize("path", ["sledovani-portfolia-trading-212//", "en/trading-212-portfolio-tracker///"])
def test_extra_trailing_slashes_redirect_to_the_one_url(content_dist, path):
    response = _spa_file_response(path, content_dist, host=PUBLIC)

    assert response.status_code == 301
    assert response.headers["location"] == f"/{path.rstrip('/')}/"


@pytest.mark.parametrize("host", [PREVIEW_HOST, "localhost", ""])
def test_content_pages_render_but_are_noindex_on_other_hosts(content_dist, host):
    page = _spa_file_response("en/trading-212-portfolio-tracker/", content_dist, host=host)
    redirect = _spa_file_response("sledovani-portfolia-trading-212", content_dist, host=host)

    assert page.path.replace("\\", "/").endswith("prerendered/en/trading-212-portfolio-tracker/index.html")
    assert page.headers["x-robots-tag"] == spa_serving.NOINDEX
    assert redirect.status_code == 301
    assert redirect.headers["x-robots-tag"] == spa_serving.NOINDEX


@pytest.mark.parametrize("path", ["sledovani-portfolia-trading-212/", "sledovani-portfolia-trading-212", "en/trading-212-portfolio-tracker/"])
def test_the_tracker_host_never_gets_content_pages(content_dist, path):
    response = _spa_file_response(path, content_dist, host=spa_serving.TRACKER_HOST)

    assert response.status_code == 200
    assert _is_app_shell(response, content_dist)
    assert response.headers["x-robots-tag"] == spa_serving.NOINDEX


@pytest.mark.parametrize("path", [
    "neexistuje/",                                    # not built, so not public
    "Sledovani-Portfolia-Trading-212/",               # one lowercase URL only
    "sledovani-portfolia-trading-212/extra/",         # a page has no sub-URLs
    "sledovani-portfolia-trading-212.html",           # looks like a file
    "en/sledovani-portfolia-trading-212/",            # the language prefix is part of the path
    "en//trading-212-portfolio-tracker/",             # empty segment
    "en/./trading-212-portfolio-tracker/",            # dot segment
    "prerendered/sledovani-portfolia-trading-212/",   # build output is never a URL
    "prerendered/sledovani-portfolia-trading-212/index.html",
    "en/trading-212-portfolio-tracker/index.html",
])
def test_only_the_exact_built_path_is_a_content_page(content_dist, path):
    response = _spa_file_response(path, content_dist, host=PUBLIC)

    assert response.status_code == 200
    assert _is_app_shell(response, content_dist)
    assert response.headers["x-robots-tag"] == spa_serving.NOINDEX


def test_content_pages_do_not_change_the_landing_or_demo_rules(content_dist):
    landing = spa_serving.resolve("en/", content_dist, host=PUBLIC)
    demo = spa_serving.resolve("demo/allocation", content_dist, host=PUBLIC)

    assert landing.file.replace("\\", "/").endswith("prerendered/en/index.html")
    assert demo.redirect == "/"


def test_the_spa_fallback_route_serves_content_pages_end_to_end(content_dist):
    app = FastAPI()

    @app.get("/{full_path:path}")
    def spa(full_path: str, request: Request):
        return _spa_file_response(full_path, content_dist, host=spa_serving.request_host(request.headers), query=request.url.query)

    client = TestClient(app)
    page = client.get("/en/trading-212-portfolio-tracker/", headers={"host": "portfyl.com"})
    redirect = client.get("/sledovani-portfolia-trading-212?x=1", headers={"host": "portfyl.com"}, follow_redirects=False)
    tracker = client.get("/sledovani-portfolia-trading-212/", headers={"host": "portfyl-1.run.app", "x-forwarded-host": "app.portfyl.com"})
    unknown = client.get("/sledovani-portfolia/", headers={"host": "portfyl.com"})

    assert page.status_code == 200 and "Trading 212 portfolio tracker" in page.text
    assert "x-robots-tag" not in page.headers
    assert redirect.status_code == 301 and redirect.headers["location"] == "/sledovani-portfolia-trading-212/?x=1"
    assert tracker.headers["x-robots-tag"] == spa_serving.NOINDEX and "Sledování" not in tracker.text
    assert unknown.headers["x-robots-tag"] == spa_serving.NOINDEX and "Sledování" not in unknown.text


# --- Real 404 for paths the app does not serve (dist/app-routes.json) ---

APP_ROUTES = ["/", "/dashboard", "/en", "/settings", "/stock/:ticker", "/onboarding/preview"]


@pytest.fixture
def routed_dist(dist):
    (pathlib.Path(dist) / "app-routes.json").write_text(json.dumps(APP_ROUTES), encoding="utf-8")
    return dist


@pytest.mark.parametrize("path", ["dashboard", "settings", "settings/", "Settings", "stock/AAPL", "stock/BRK.B", "onboarding/preview/"])
def test_a_path_the_app_serves_keeps_status_200(routed_dist, path):
    response = _spa_file_response(path, routed_dist, host=spa_serving.TRACKER_HOST)

    assert response.status_code == 200
    assert response.path.endswith("index.html")


@pytest.mark.parametrize("path", ["nonsense", "settings/extra", "stock", "stock/A/B", "dashboard//", "fr/"])
def test_an_unknown_path_gets_the_app_shell_with_status_404(routed_dist, path):
    response = _spa_file_response(path, routed_dist, host=PUBLIC)

    assert response.status_code == 404
    assert response.path.endswith("index.html")
    assert "prerendered" not in response.path
    assert response.headers["x-robots-tag"] == spa_serving.NOINDEX


def test_the_404_body_is_the_app_shell_so_react_can_draw_the_page(routed_dist):
    app = FastAPI()

    @app.get("/{full_path:path}")
    def fallback(full_path: str, request: Request):
        return _spa_file_response(full_path, routed_dist, host=spa_serving.TRACKER_HOST)

    client = TestClient(app)
    missing = client.get("/no-such-page")
    known = client.get("/stock/AAPL")

    assert missing.status_code == 404
    assert missing.text == "<!doctype html><div id=root></div>"
    assert known.status_code == 200


def test_without_the_route_list_every_path_keeps_status_200(dist):
    response = _spa_file_response("nonsense", dist, host=PUBLIC)

    assert response.status_code == 200


def test_an_unreadable_route_list_is_ignored(dist):
    (pathlib.Path(dist) / "app-routes.json").write_text("not json", encoding="utf-8")

    assert _spa_file_response("nonsense", dist, host=PUBLIC).status_code == 200


def test_prerendered_pages_real_files_and_redirects_are_unaffected_by_the_route_list(routed_dist):
    assert _spa_file_response("en/", routed_dist, host=PUBLIC).status_code == 200
    assert _spa_file_response("de/", routed_dist, host=PUBLIC).status_code == 200
    assert _spa_file_response("robots.txt", routed_dist, host=PUBLIC).status_code == 200
    assert _spa_file_response("logo.png", routed_dist, host=PUBLIC).status_code == 200
    assert _spa_file_response("en", routed_dist, host=PUBLIC).status_code == 301
    assert _spa_file_response("demo/x", routed_dist, host=PUBLIC).status_code == 301
    assert _spa_file_response("robots.txt", routed_dist, host="localhost").status_code == 200


def test_a_rebuilt_route_list_is_read_again(dist):
    routes = pathlib.Path(dist) / "app-routes.json"
    routes.write_text(json.dumps(["/"]), encoding="utf-8")
    assert _spa_file_response("settings", dist, host=PUBLIC).status_code == 404

    routes.write_text(json.dumps(["/", "/settings"]), encoding="utf-8")
    os.utime(routes, ns=(1, 2_000_000_000))
    assert _spa_file_response("settings", dist, host=PUBLIC).status_code == 200


# --- /assets: hashed Vite files are cached for a year, everything else revalidates ---

IMMUTABLE = "public, max-age=31536000, immutable"


@pytest.fixture
def assets_client(dist):
    assets = pathlib.Path(dist) / "assets"
    assets.mkdir()
    (assets / "index-AbC123.js").write_text("console.log(1)", encoding="utf-8")
    app = FastAPI()
    app.mount("/assets", spa_serving.ImmutableStaticFiles(directory=str(assets)), name="assets")

    @app.get("/{full_path:path}")
    def fallback(full_path: str, request: Request):
        return _spa_file_response(full_path, dist, host=PUBLIC)

    return TestClient(app)


def test_hashed_assets_are_cached_for_a_year_and_immutable(assets_client):
    response = assets_client.get("/assets/index-AbC123.js")

    assert response.status_code == 200
    assert response.headers["cache-control"] == IMMUTABLE


def test_a_revalidated_asset_keeps_the_immutable_header(assets_client):
    etag = assets_client.get("/assets/index-AbC123.js").headers["etag"]
    response = assets_client.get("/assets/index-AbC123.js", headers={"if-none-match": etag})

    assert response.status_code == 304
    assert response.headers["cache-control"] == IMMUTABLE


def test_a_missing_asset_is_a_plain_404_that_is_never_cached_as_immutable(assets_client):
    response = assets_client.get("/assets/index-Gone99.js")

    assert response.status_code == 404
    assert "immutable" not in response.headers.get("cache-control", "")


def test_the_app_shell_and_other_files_still_revalidate(assets_client):
    for path in ("/", "/settings", "/logo.png"):
        assert assets_client.get(path).headers["cache-control"] == "no-cache", path


def test_an_unknown_path_is_a_404_for_head_too_and_never_immutable(dist):
    (pathlib.Path(dist) / "app-routes.json").write_text(json.dumps(["/", "/settings"]), encoding="utf-8")
    assets = pathlib.Path(dist) / "assets"
    assets.mkdir()
    app = FastAPI()
    app.mount("/assets", spa_serving.ImmutableStaticFiles(directory=str(assets)), name="assets")

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"])
    def fallback(full_path: str, request: Request):
        return _spa_file_response(full_path, dist, host=PUBLIC)

    client = TestClient(app)
    for method in ("get", "head"):
        missing = getattr(client, method)("/wp-login.php")
        assert missing.status_code == 404, method
        assert missing.headers["cache-control"] == "no-cache", method
        assert missing.headers["x-robots-tag"] == spa_serving.NOINDEX, method
        assert getattr(client, method)("/settings").status_code == 200, method
