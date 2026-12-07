"""Command line entry point.

Usage:
    python -m research_desk fetch URL [URL ...]
    python -m research_desk check-key
"""

import argparse

from .config import db_path
from .db import connect
from .fetcher import fetch_and_store


def main() -> None:
    parser = argparse.ArgumentParser(prog="research_desk")
    sub = parser.add_subparsers(dest="command", required=True)
    fetch_cmd = sub.add_parser("fetch", help="fetch URLs and store text snapshots")
    fetch_cmd.add_argument("urls", nargs="+")
    sub.add_parser("check-key", help="check the Anthropic API key without showing it")
    args = parser.parse_args()

    if args.command == "check-key":
        from .keycheck import check_key

        ok, message = check_key()
        print(("OK: " if ok else "NOT READY: ") + message)
        raise SystemExit(0 if ok else 1)

    conn = connect(db_path())
    for url in args.urls:
        rec = fetch_and_store(url, conn)
        chars = len(rec.get("text") or "")
        print(f"[{rec['status']}] {url}")
        print(f"    title: {rec.get('title')}")
        print(f"    page date (unverified): {rec.get('meta_date')}  |  text: {chars} chars  |  snapshot id: {rec['id']}")
        if rec.get("error"):
            print(f"    note: {rec['error']}")
    print(f"\nSaved to {db_path()}")


if __name__ == "__main__":
    main()
