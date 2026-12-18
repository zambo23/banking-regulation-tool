"""Download De Nederlandsche Bank's supervision publications in English: each item's page and its files.

The listing (https://www.dnb.nl/en/publications/supervision-publications/) is rendered by JavaScript. Its
app (`<app-root dataId=... dataType="publications">`) posts {identifier, language, page, limit, ...} to
https://www.dnb.nl/api/publication and gets JSON back: per item a page URL, a title, a date, a label (the
publication type, e.g. "Supervision consultation"), tags and the attached files (`fileResults`). The
identifier is read from the listing page on every run, so a change on DNB's side is picked up.

The English listing holds about 25 items, almost all supervision consultations. Many have no file: their
text is the page itself. So each item gives one document for its page plus one per attached file:
- the page: the content column (`div.main-grid-layout__content`), which is byte-stable between requests,
  saved as a standalone HTML file;
- each file: saved as is, unless it is not in English. The English pages often attach the Dutch text (a
  draft "Regeling" or "Besluit"); src/language.py judges a PDF by its text, other files by their name. A
  file that is not English gets status "not English" and is never requested again.
The listing's last card is a link to DNB's archive ("Didn't find what you were looking for?"), without a
label; it is skipped.

Re-running the script is the update mechanism. A page is fetched on every run and a new version saved when
its content column changes. A file is fetched when its URL or listed date changes and saved as a new
version when its bytes differ. New versions get a _vN suffix and are logged in the "history" sheet. A link
DNB answers with 404 gets status "dead link", is not a failure, and is retried on the next run.

Usage:
    uv run src/download_dnb.py           # check every item, download new or changed pages and files
    uv run src/download_dnb.py --check   # only report what would change; download and write nothing
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
import time
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from language import is_not_english
from register import read_sheet, write_register

ROOT = Path(__file__).resolve().parent.parent
REGISTER_PATH = ROOT / "data" / "00-source" / "dnb_publications.xlsx"
DOWNLOAD_DIR = ROOT / "data" / "01-raw" / "dnb"

LISTING_URL = "https://www.dnb.nl/en/publications/supervision-publications/"
API_URL = "https://www.dnb.nl/api/publication"
PAGE_SIZE = 50
REQUEST_PAUSE_S = 1.0

USER_AGENT = "banking-regulation-tool/0.1 (DNB supervision publications downloader)"

NOT_ENGLISH = "not English"  # register status of a translation: its file is not kept, and it is not retried
DEAD_LINK = "dead link"      # DNB answers 404: recorded, not a failure, retried on the next run

DOCUMENT_COLUMNS = [
    "doc_id", "publication_date", "title", "label", "tags", "kind", "file_title", "file_date", "url",
    "page_url", "version", "sha256", "local_file", "status", "first_seen_at", "last_seen_at",
    "downloaded_at", "last_checked_at",
]
HISTORY_COLUMNS = [
    "doc_id", "version", "publication_date", "title", "file_title", "file_date", "url", "sha256",
    "local_file", "change_reason", "downloaded_at",
]

PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>{title}</title><link rel="canonical" href="{url}"></head>
<body>
{content}
</body>
</html>
"""


@dataclass
class Document:
    publication_date: str  # ISO date of the item
    title: str             # item title
    label: str             # publication type, e.g. "Supervision consultation"
    tags: str
    kind: str              # "page" or "file"
    url: str               # the page itself, or the file
    page_url: str
    file_title: str = ""
    file_date: str = ""    # ISO date listed for the file

    @property
    def doc_id(self) -> str:
        return hashlib.sha1(self.url.encode()).hexdigest()[:10]

    @property
    def extension(self) -> str:
        if self.kind == "page":
            return "html"
        name = urlsplit(self.url).path.rsplit("/", 1)[-1]
        return name.rpartition(".")[2].lower() if "." in name else "bin"

    @property
    def filename(self) -> str:
        return unquote(urlsplit(self.url).path.rstrip("/").rsplit("/", 1)[-1])


def iso_date(text: str) -> str:
    return datetime.strptime(text.strip(), "%d %B %Y").date().isoformat() if text and text.strip() else ""


def fetch(session: requests.Session, url: str, **kwargs) -> requests.Response:
    time.sleep(REQUEST_PAUSE_S)
    resp = session.request(kwargs.pop("method", "GET"), url, timeout=120, **kwargs)
    resp.raise_for_status()
    return resp


def scrape_documents(session: requests.Session) -> list[Document]:
    listing = fetch(session, LISTING_URL)
    app = BeautifulSoup(listing.text, "html.parser").select_one("app-root[dataid]")
    if app is None:
        raise RuntimeError("No <app-root dataId> on the listing page: the page layout may have changed")
    query = {"identifier": app["dataid"], "language": "en", "limit": str(PAGE_SIZE), "phrase": "", "filterData": {}}

    results, page, pages = [], 1, 1
    while page <= pages:
        data = fetch(session, API_URL, method="POST", json={**query, "page": str(page)}).json()
        results += data.get("resultData") or []
        pages = (data.get("pager") or {}).get("totalPages") or 1
        page += 1

    documents, seen = [], set()
    for r in results:
        if not r.get("label"):
            continue  # the closing "Didn't find what you were looking for?" card, a link to the archive
        page_url = r["url"]
        item = {"publication_date": iso_date(r.get("date")), "title": " ".join(r["name"].split()), "label": r["label"],
                "tags": ", ".join(t for t in r.get("tags") or [] if t != r["label"]), "page_url": page_url}
        candidates = [Document(**item, kind="page", url=page_url)]
        for f in r.get("fileResults") or []:
            candidates.append(Document(**item, kind="file", url=urljoin(page_url, f["url"]),
                                       file_title=" ".join((f.get("name") or "").split()),
                                       file_date=iso_date(f.get("date"))))
        for d in candidates:
            if d.url not in seen:
                seen.add(d.url)
                documents.append(d)
    if not documents:
        raise RuntimeError("No publications returned by the DNB API: the API may have changed")
    return documents


def page_content(html: bytes, document: Document) -> bytes:
    """The page's content column as a standalone HTML file: stable bytes, without the site's header and scripts."""
    column = BeautifulSoup(html, "html.parser").select_one("div.main-grid-layout__content")
    if column is None:
        raise RuntimeError("no content column on the page: the page layout may have changed")
    return PAGE_TEMPLATE.format(title=document.title, url=document.url, content=column).encode()


def file_path(document: Document, version: int) -> Path:
    stem = document.filename if document.kind == "page" else document.filename.rpartition(".")[0] or document.filename
    stem = re.sub(r"[^\w.-]+", "_", stem).strip("_")[:80]
    date = document.publication_date if document.kind == "page" else document.file_date or document.publication_date
    return DOWNLOAD_DIR / date[:4] / f"{date}_{stem}_{document.doc_id}_v{version}.{document.extension}"


def relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="report changes without downloading or writing")
    args = parser.parse_args()

    now = datetime.now().isoformat(timespec="seconds")
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT

    print(f"Reading {LISTING_URL}")
    documents = scrape_documents(session)
    print(f"  {len({d.page_url for d in documents})} publications listed, "
          f"{sum(d.kind == 'file' for d in documents)} attached files")

    previous = {r["doc_id"]: r for r in read_sheet(REGISTER_PATH, "documents")}
    history = read_sheet(REGISTER_PATH, "history")
    rows, statuses, failures, seen = [], Counter(), 0, set()

    for document in documents:
        prev = previous.get(document.doc_id)
        row = dict(prev) if prev else {"doc_id": document.doc_id, "version": 0, "first_seen_at": now}
        seen.add(document.doc_id)
        rows.append(row)
        local = ROOT / row["local_file"] if row.get("local_file") else None
        reason, status = "", ""

        try:
            if prev and prev.get("status") == NOT_ENGLISH and prev.get("url") == document.url:
                status = NOT_ENGLISH  # a translation found earlier: never requested again
            else:
                if not prev or not prev.get("local_file"):
                    reason = "new"
                elif local is None or not local.exists():
                    reason = "local file missing"
                elif document.kind == "page":
                    reason = "check page"  # pages carry no date of change: compare their content
                elif document.file_date != (prev.get("file_date") or ""):
                    reason = "file date changed"

                if reason and (not args.check or reason == "check page"):
                    content = fetch(session, document.url).content
                    if document.kind == "page":
                        content = page_content(content, document)
                    sha = hashlib.sha256(content).hexdigest()
                    if prev and sha == prev.get("sha256") and local and local.exists():
                        reason = ""  # same bytes: same version
                    elif reason == "check page":
                        reason = "page content changed"
                    if reason and document.kind == "file" and is_not_english(document.filename, content):
                        reason, status = "", NOT_ENGLISH  # English texts only: a translation is not saved
                    elif reason and not args.check:
                        version = max(int(row.get("version") or 0) + (0 if reason == "local file missing" else 1), 1)
                        path = file_path(document, version)
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_bytes(content)
                        row.update(version=version, sha256=sha, local_file=relative(path), downloaded_at=now)
                        history.append({**{c: row.get(c) for c in HISTORY_COLUMNS},
                                        "publication_date": document.publication_date, "title": document.title,
                                        "file_title": document.file_title, "file_date": document.file_date,
                                        "url": document.url, "change_reason": reason})
                status = status or (("new" if not prev or not prev.get("local_file") else "updated")
                                    if reason else "up-to-date")
        except requests.HTTPError as exc:
            if exc.response is not None and exc.response.status_code == 404:
                status = DEAD_LINK  # DNB's own broken link: recorded, not a failure
            else:
                failures += 1
                status = f"error: {exc}"
                print(f"  ! {document.title[:70]}: {exc}", file=sys.stderr)
        except (requests.RequestException, RuntimeError) as exc:
            failures += 1
            status = f"error: {exc}"
            print(f"  ! {document.title[:70]}: {exc}", file=sys.stderr)

        row.update(publication_date=document.publication_date, title=document.title, label=document.label,
                   tags=document.tags, kind=document.kind, file_title=document.file_title,
                   file_date=document.file_date, url=document.url, page_url=document.page_url,
                   status=status, last_seen_at=now, last_checked_at=now)
        statuses[status.split(":")[0]] += 1
        repeated = status in (NOT_ENGLISH, DEAD_LINK) and prev and prev.get("status") == status  # known: stay quiet
        if status != "up-to-date" and not repeated:
            name = document.file_title if document.kind == "file" else document.title
            print(f"  {status:10} {document.kind:4} {document.publication_date} {name[:80]}"
                  + (f"  ({reason})" if reason else ""))

    for doc_id, r in previous.items():
        if doc_id not in seen:
            r.update(status="not listed", last_checked_at=now)
            rows.append(r)
            statuses["not listed"] += 1
            print(f"  not listed {r.get('kind') or '':4} {r['publication_date']} {(r.get('file_title') or r['title'])[:80]}")

    print("  " + ", ".join(f"{n} {s}" for s, n in statuses.items()))
    if args.check:
        print("Nothing written (--check)")
        return 0

    rows.sort(key=lambda d: (d["publication_date"], d["title"], d["kind"] != "page", d.get("file_title") or ""),
              reverse=True)
    write_register(REGISTER_PATH, {"documents": (DOCUMENT_COLUMNS, rows), "history": (HISTORY_COLUMNS, history)})
    print(f"Register written to {relative(REGISTER_PATH)}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
