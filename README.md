# Research Desk (prototype)

An evidence-first research and content assistant, built as a prototype for ThreatVision.
Nothing it produces is published automatically. Every draft needs human approval.

## Setup (Windows PowerShell, run once)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

## Run the tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Check your API key (needed from Step 2)

```powershell
.\.venv\Scripts\python.exe -m research_desk check-key
```

This never prints the full key, and it costs nothing (it only lists the available models).

## Step 1: fetch sources and store snapshots

```powershell
.\.venv\Scripts\python.exe -m research_desk fetch https://example.com/some-article
```

Every attempt, including failures, is saved in `data/research.db` with one of these statuses:

| Status | Meaning |
|---|---|
| ok | Main text extracted and stored |
| http_error | The site returned an error, such as 404 |
| blocked_by_robots | robots.txt disallows us, or it couldn't be checked |
| unsupported_type | Not an HTML page, such as a PDF (support comes later) |
| too_large | Page over about 5 MB |
| too_short | Too little text: a paywall, a JavaScript-only page, or an empty page |
| network_error | The site couldn't be reached |

`meta_date` is whatever date the page's metadata claims. It is **not verified**, and it is
often a creation date or a template default rather than the publication date.

## Layout

```
research_desk/
  config.py    settings, read from the environment and .env
  db.py        SQLite schema and helpers
  fetcher.py   robots.txt check, download, text extraction, snapshot
  __main__.py  command line
tests/         automated tests, using a local test server with no internet
data/          local database (not committed)
```
