"""Tests for the fetcher, using a tiny local web server (no internet needed).

Each test page represents a real-world situation: a normal article, a missing
page, a robots.txt block, a PDF we can't read yet, and a near-empty page.
"""

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from research_desk.config import FetchSettings
from research_desk.db import connect, latest_snapshot
from research_desk.fetcher import fetch_and_store

ARTICLE_SENTENCE = "The state legislature approved a school safety grant program on March 3, 2026."

ARTICLE_HTML = f"""<!doctype html><html><head>
<title>School Safety Grant Approved</title>
<meta property="article:published_time" content="2026-03-04">
</head><body><nav>Home | News</nav><article>
<h1>School Safety Grant Approved</h1>
<p>{ARTICLE_SENTENCE}</p>
<p>{"Officials said the program funds security upgrades at public schools. " * 8}</p>
<p>{"Applications open in the fall, according to the education department. " * 6}</p>
</article><footer>Contact us</footer></body></html>"""

PAGES = {
    "/robots.txt": (200, "text/plain", "User-agent: *\nDisallow: /private/\n"),
    "/article": (200, "text/html; charset=utf-8", ARTICLE_HTML),
    "/private/page": (200, "text/html", ARTICLE_HTML),
    "/report.pdf": (200, "application/pdf", "%PDF-1.4 fake"),
    "/empty": (200, "text/html", "<html><body><p>Loading...</p></body></html>"),
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, ctype, body = PAGES.get(self.path, (404, "text/html", "not found"))
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):  # Keep test output quiet.
        pass


@pytest.fixture(scope="module")
def server():
    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


@pytest.fixture
def conn(tmp_path):
    return connect(tmp_path / "test.db")


SETTINGS = FetchSettings(timeout_seconds=5)


def test_good_article_is_stored_with_exact_text(server, conn):
    rec = fetch_and_store(f"{server}/article", conn, SETTINGS)
    assert rec["status"] == "ok"
    assert rec["title"] == "School Safety Grant Approved"
    # The exact sentence must be in the stored text, so it can be quoted later.
    assert ARTICLE_SENTENCE in rec["text"]
    # Navigation and footer clutter should be removed.
    assert "Contact us" not in rec["text"]
    assert rec["meta_date"] == "2026-03-04"
    assert len(rec["text_sha256"]) == 64


def test_snapshot_is_saved_in_database(server, conn):
    url = f"{server}/article"
    rec = fetch_and_store(url, conn, SETTINGS)
    row = latest_snapshot(conn, url)
    assert row["id"] == rec["id"]
    assert row["text"] == rec["text"]


def test_missing_page_is_recorded_not_guessed(server, conn):
    rec = fetch_and_store(f"{server}/does-not-exist", conn, SETTINGS)
    assert rec["status"] == "http_error"
    assert rec["http_status"] == 404
    assert not rec.get("text")


def test_robots_txt_is_respected(server, conn):
    rec = fetch_and_store(f"{server}/private/page", conn, SETTINGS)
    assert rec["status"] == "blocked_by_robots"
    assert not rec.get("text")


def test_pdf_is_flagged_as_unsupported(server, conn):
    rec = fetch_and_store(f"{server}/report.pdf", conn, SETTINGS)
    assert rec["status"] == "unsupported_type"


def test_near_empty_page_is_flagged(server, conn):
    rec = fetch_and_store(f"{server}/empty", conn, SETTINGS)
    assert rec["status"] == "too_short"


def test_unreachable_site_is_recorded(conn):
    # Port 9 on localhost is almost never open, so the connection fails fast.
    rec = fetch_and_store("http://127.0.0.1:9/page", conn, SETTINGS)
    # robots.txt can't be checked either, so we refuse to fetch (safe default).
    assert rec["status"] == "blocked_by_robots"
