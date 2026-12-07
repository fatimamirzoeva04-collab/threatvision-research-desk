"""Fetch a web page, extract its main text, and store a dated snapshot.

Rules this module follows:
- Check robots.txt first and respect it.
- Never guess. If a page can't be fetched or read, record the failure and why.
- Store exactly the text we read, so later steps can cite it and prove a quote
  really appears in the source.
"""

import hashlib
import sqlite3
import urllib.robotparser
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import requests
import trafilatura

from .config import FetchSettings
from .db import save_snapshot

HTML_TYPES = ("text/html", "application/xhtml+xml")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def robots_allows(url: str, session: requests.Session, settings: FetchSettings) -> bool:
    """Return True if the site's robots.txt allows our client to fetch this URL.

    Following the robots.txt standard (RFC 9309):
    - robots.txt missing (4xx): allowed.
    - server error or unreachable: treat as disallowed, to be safe.
    """
    robots_url = urljoin(url, "/robots.txt")
    try:
        resp = session.get(
            robots_url,
            headers={"User-Agent": settings.user_agent},
            timeout=settings.timeout_seconds,
        )
    except requests.RequestException:
        return False
    if 400 <= resp.status_code < 500:
        return True
    if resp.status_code >= 500:
        return False
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(resp.text.splitlines())
    return parser.can_fetch(settings.user_agent, url)


def fetch_and_store(
    url: str,
    conn: sqlite3.Connection,
    settings: FetchSettings | None = None,
    session: requests.Session | None = None,
) -> dict:
    """Fetch one URL, save a snapshot row (success or failure), and return it."""
    settings = settings or FetchSettings()
    session = session or requests.Session()
    record = {
        "url": url,
        "domain": urlparse(url).netloc.lower(),
        "fetched_at": _now(),
    }

    if not robots_allows(url, session, settings):
        record.update(status="blocked_by_robots", error="robots.txt disallows this URL, or it could not be checked")
        record["id"] = save_snapshot(conn, record)
        return record

    try:
        resp = session.get(
            url,
            headers={"User-Agent": settings.user_agent},
            timeout=settings.timeout_seconds,
            stream=True,
        )
        # Read in pieces so a huge file can't fill up memory.
        chunks, size = [], 0
        for chunk in resp.iter_content(chunk_size=65536):
            size += len(chunk)
            if size > settings.max_bytes:
                break
            chunks.append(chunk)
        body = b"".join(chunks)
    except requests.RequestException as exc:
        record.update(status="network_error", error=f"{type(exc).__name__}: {exc}")
        record["id"] = save_snapshot(conn, record)
        return record

    content_type = resp.headers.get("Content-Type", "").split(";")[0].strip().lower()
    record.update(final_url=resp.url, http_status=resp.status_code, content_type=content_type)

    if resp.status_code >= 400:
        record.update(status="http_error", error=f"HTTP {resp.status_code}")
    elif size > settings.max_bytes:
        record.update(status="too_large", error=f"over {settings.max_bytes} bytes")
    elif content_type not in HTML_TYPES:
        record.update(status="unsupported_type", error=f"content type {content_type!r} is not supported yet")
    else:
        html = body.decode(resp.encoding or "utf-8", errors="replace")
        text = trafilatura.extract(html, url=resp.url, include_comments=False) or ""
        meta = trafilatura.extract_metadata(html, default_url=resp.url)
        record.update(
            title=getattr(meta, "title", None),
            site_name=getattr(meta, "sitename", None),
            meta_date=getattr(meta, "date", None),
            text=text,
            text_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        )
        if len(text) < settings.min_text_chars:
            record.update(status="too_short", error=f"only {len(text)} characters of main text extracted")
        else:
            record["status"] = "ok"

    record["id"] = save_snapshot(conn, record)
    return record
