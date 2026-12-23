#!/usr/bin/env python3
"""
found.csv: one row for every app, company, country or tool a run comes across.

In one run (2026-12-17) the searches returned 116 store pages, 20 were written down and
1 was read, and the report called the niche empty; six catalogue queries that named the
function, not a known product, found five direct rivals in minutes. So the catalogue is
queried by a script that writes down everything it gets, and choosing comes afterwards.

    search   query a catalogue, one row per result:
             found_objects.py search --research-dir <run> --in appstore --country us "save screenshots" "screenshot reminder"
    add      objects seen anywhere else, one per line on stdin as `name | url | what it does`:
             found_objects.py add --research-dir <run> --via web --query "best read later apps" < rows.txt
    mark     how close each one is (direct, adjacent, off, dup), its plan row, the source that covers it:
             found_objects.py mark --research-dir <run> direct=O1,O4-O9 Q2=O5 s12=O7 off=rest
    status   counts, and the direct objects nobody has read yet:
             found_objects.py status --research-dir <run>

Several agents may add at once: every write takes a lock.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path

FOUND = "found.csv"
COLUMNS = ("id", "name", "url", "what", "area", "weight", "via", "query", "fit", "source")
COUNTED = ("direct", "adjacent")
FITS = (*COUNTED, "off", "dup")
WEB = "web"
WHAT_LIMIT = 160
LOCK_TIMEOUT = 30
UA = {"User-Agent": "Mozilla/5.0 (compatible; deepdive)"}

CLOSED_LIST = re.compile(r"closed[ -]list\b", re.I)
NO_OBJECTS = re.compile(r"(?:[-—–]|none\b|n/a\b|нет\b|无)[\s,;:.—–-]*", re.I)


def plan_field(plan: str, name: str) -> str:
    m = re.search(rf"^[ \t]*(?:[-*][ \t]*)?\**{name}\**[ \t]*[:：][ \t]*\**[ \t]*(.*)$", plan, re.I | re.M)
    value = m.group(1).strip() if m else ""
    is_unfilled_template = value.startswith("<")
    return "" if is_unfilled_template else value


def plan_purpose(plan: str) -> str:
    m = re.match(r"(decide|check|map)(?![a-z])", plan_field(plan, "Purpose").lstrip("*` "), re.I)
    return m.group(1).lower() if m else ""


def has_objects(plan: str) -> bool:
    value = plan_field(plan, "Objects")
    return bool(value) and not NO_OBJECTS.match(value)


def is_closed_list(plan: str) -> bool:
    return bool(CLOSED_LIST.match(plan_field(plan, "Objects").lstrip("*` ")))


def says_why_no_objects(plan: str) -> bool:
    value = plan_field(plan, "Objects")
    return bool(NO_OBJECTS.match(value) and NO_OBJECTS.sub("", value, count=1))


# WHY: a store page has one id and many links, by country, language and referrer.
def object_key(url: str, name: str = "") -> str:
    parts = urllib.parse.urlsplit(url.strip())
    host = parts.netloc.lower().removeprefix("www.")
    if not host:
        return f"name:{name.strip().casefold()}"
    if host.endswith("apple.com") and (m := re.search(r"/id(\d+)", parts.path)):
        return f"appstore:{m.group(1)}"
    if host == "play.google.com" and (app := urllib.parse.parse_qs(parts.query).get("id")):
        return f"googleplay:{app[0]}"
    return f"{host}{parts.path.rstrip('/')}".lower()


def name_without_tagline(name: str) -> str:
    return re.split(r"\s*[:：|]\s*|\s+[-–—]\s+", name.strip(), maxsplit=1)[0].strip()


SOURCE_ID = re.compile(r"^[sS]?(\d+)_")
SOURCE_URL = re.compile(r"^(?:url|origin_url|resolved_from):\s*[\"']?(\S+?)[\"']?\s*$", re.M)


def pages_read(run: Path) -> dict[str, str]:
    by_key: dict[str, str] = {}
    for path in sorted((run / "sources").glob("*.md")):
        if m := SOURCE_ID.match(path.name):
            front = path.read_text(encoding="utf-8").split("\n---", 1)[0]
            for url in SOURCE_URL.findall(front):
                by_key.setdefault(object_key(url), f"s{int(m.group(1)):02d}")
    return by_key


def load(run: Path) -> list[dict[str, str]]:
    path = run / FOUND
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as fh:
        rows = [{c: (row.get(c) or "").strip() for c in COLUMNS} for row in csv.DictReader(fh)]
    read = pages_read(run)
    for row in rows:
        row["source"] = row["source"] or read.get(object_key(row["url"], row["name"]), "")
    return rows


def save(run: Path, rows: list[dict[str, str]]) -> None:
    tmp = run / f".{FOUND}.tmp"
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp, run / FOUND)


@contextmanager
def locked(run: Path):
    lock = run / f".{FOUND}.lock"
    deadline = time.monotonic() + LOCK_TIMEOUT
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
            break
        except FileExistsError:
            if time.monotonic() > deadline:
                raise SystemExit(f"ERROR: {lock} is held for over {LOCK_TIMEOUT} s; delete it if no agent is writing")
            time.sleep(0.1)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def append_unknown(rows: list[dict[str, str]], hits: list[dict[str, str]], via: str, query: str, area: str) -> list[dict[str, str]]:
    known = {object_key(r["url"], r["name"]): r for r in rows}
    number = max((int(r["id"][1:]) for r in rows if r["id"][1:].isdigit()), default=0)
    new = []
    for hit in hits:
        key = object_key(hit["url"], hit["name"])
        if row := known.get(key):
            if query not in row["query"].split(" | "):
                row["query"] = " | ".join(filter(None, (row["query"], query)))
            continue
        number += 1
        what = " ".join(hit.get("what", "").split())[:WHAT_LIMIT]
        row = dict.fromkeys(COLUMNS, "") | {
            "id": f"O{number}", "name": " ".join(hit["name"].split()), "url": hit["url"].strip(), "what": what,
            "area": area, "weight": hit.get("weight", ""), "via": via, "query": query,
        }
        known[key] = row
        rows.append(row)
        new.append(row)
    return new


def fetch(url: str) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as resp:
        return resp.read().decode("utf-8", "replace")


def search_appstore(query: str, country: str, limit: int) -> list[dict[str, str]]:
    args = urllib.parse.urlencode({"term": query, "entity": "software", "country": country, "limit": limit})
    return [
        {
            "name": a["trackName"], "url": a["trackViewUrl"].split("?")[0], "what": a.get("description", ""),
            "weight": f"{a.get('userRatingCount', 0)} ratings, {a.get('averageUserRating', 0):.1f} of 5 ({country})",
        }
        for a in json.loads(fetch(f"https://itunes.apple.com/search?{args}"))["results"]
    ]


PLAY_DATA = re.compile(r"AF_initDataCallback\(\{key: 'ds:4', hash: '\d+', data:(.*?), sideChannel: \{\}\}\);</script>", re.S)


# WHY: Google Play has no search API; the page carries its results as a nested list without field
# names, the same one google-play-scraper reads. A changed layout must fail loudly, not as «0 found».
def search_googleplay(query: str, country: str, limit: int) -> list[dict[str, str]]:
    args = urllib.parse.urlencode({"q": query, "c": "apps", "hl": "en", "gl": country.upper()})
    m = PLAY_DATA.search(fetch(f"https://play.google.com/store/search?{args}"))
    if not m:
        raise ValueError("the results are not where they used to be on the Google Play page")
    hits = []
    for section in json.loads(m.group(1))[0][1]:
        for item in (section[22][0] if len(section) > 22 and section[22] else []):
            app = item[0]
            installs = re.sub(r"\D", "", app[15] or "") or "0"
            score = f"{app[4][1]:.1f}" if app[4] and app[4][1] else "-"
            hits.append({
                "name": app[3], "url": f"https://play.google.com/store/apps/details?id={app[0][0]}",
                "what": html.unescape(re.sub(r"<[^>]+>", " ", (app[13] or ["", ""])[1] or "")),
                "weight": f"{installs}+ installs, {score} of 5 ({country})",
            })
    return hits[:limit]


def search_github(query: str, country: str, limit: int) -> list[dict[str, str]]:
    args = urllib.parse.urlencode({"q": query, "per_page": limit})
    return [
        {
            "name": r["full_name"], "url": r["html_url"], "what": r["description"] or "",
            "weight": f"{r['stargazers_count']} stars, last push {r['pushed_at'][:10]}",
        }
        for r in json.loads(fetch(f"https://api.github.com/search/repositories?{args}"))["items"]
    ]


def search_npm(query: str, country: str, limit: int) -> list[dict[str, str]]:
    args = urllib.parse.urlencode({"text": query, "size": limit})
    return [
        {
            "name": o["package"]["name"], "url": f"https://www.npmjs.com/package/{o['package']['name']}",
            "what": o["package"].get("description", ""),
            "weight": f"{(o.get('downloads') or {}).get('weekly', 0)} downloads a week",
        }
        for o in json.loads(fetch(f"https://registry.npmjs.org/-/v1/search?{args}"))["objects"]
    ]


CATALOGUES = {"appstore": search_appstore, "googleplay": search_googleplay, "github": search_github, "npm": search_npm}
# WHY: the App Store answers about 20 calls a minute and GitHub 10 without a key, then refuses.
PAUSE = {"appstore": 3, "github": 6}


def line_of(row: dict[str, str]) -> str:
    return "\t".join((row["id"], row["name"], row["weight"] or "-", row["what"][:110]))


def cmd_search(args) -> int:
    failed = 0
    for i, query in enumerate(args.queries):
        if i:
            time.sleep(PAUSE.get(args.catalogue, 1))
        try:
            hits = CATALOGUES[args.catalogue](query, args.country, args.limit)
        except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError, TypeError) as e:
            print(f"ERROR: {args.catalogue} «{query}»: {e}", file=sys.stderr)
            failed += 1
            continue
        with locked(args.research_dir):
            rows = load(args.research_dir)
            new = append_unknown(rows, hits, args.catalogue, query, args.area)
            save(args.research_dir, rows)
        print(f"{args.catalogue} «{query}»: {len(hits)} found, {len(new)} new")
        for row in new:
            print(line_of(row))
    return 1 if failed else 0


def cmd_add(args) -> int:
    hits, bad = [], []
    for line in filter(None, map(str.strip, sys.stdin)):
        name, url, what = (*(p.strip() for p in line.split("|", 2)), "", "")[:3]
        if name and (url == "-" or url.startswith(("http://", "https://"))):
            hits.append({"name": name, "url": "" if url == "-" else url, "what": what})
        else:
            bad.append(line)
    with locked(args.research_dir):
        rows = load(args.research_dir)
        new = append_unknown(rows, hits, args.via, args.query, args.area)
        save(args.research_dir, rows)
    print(f"{args.via} «{args.query}»: {len(hits)} given, {len(new)} new")
    for line in bad:
        print(f"ERROR: not `name | url | what it does` (url may be -): {line[:120]}", file=sys.stderr)
    return 1 if bad else 0


def rows_named(ids: str, rows: list[dict[str, str]]) -> list[dict[str, str]]:
    if ids == "rest":
        return [r for r in rows if not r["fit"]]
    by_id = {r["id"]: r for r in rows}
    wanted = []
    for part in ids.split(","):
        m = re.fullmatch(r"O(\d+)(?:-O?(\d+))?", part.strip())
        if not m:
            raise SystemExit(f"ERROR: «{part}» is not an id (O7), a range (O4-O9) or `rest`")
        wanted += [f"O{n}" for n in range(int(m.group(1)), int(m.group(2) or m.group(1)) + 1)]
    if unknown := [i for i in wanted if i not in by_id]:
        raise SystemExit(f"ERROR: no {', '.join(unknown)} in {FOUND}")
    return [by_id[i] for i in wanted]


def cmd_mark(args) -> int:
    with locked(args.research_dir):
        rows = load(args.research_dir)
        for assignment in args.assignments:
            key, _, ids = assignment.partition("=")
            column = ("fit" if key in FITS else "area" if re.fullmatch(r"[HQ]\d+", key)
                      else "source" if re.fullmatch(r"s\d{2,3}", key) else None)
            if column is None:
                raise SystemExit(f"ERROR: «{assignment}»: left of = goes {', '.join(FITS)}, a plan row (Q2) or a source (s12)")
            for row in rows_named(ids, rows):
                row[column] = key
        save(args.research_dir, rows)
    return cmd_status(args)


def weight_of(row: dict[str, str]) -> int:
    m = re.match(r"\d+", row["weight"])
    return int(m.group()) if m else 0


def counted(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return [r for r in rows if r["fit"] in COUNTED]


def unread_direct(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return sorted((r for r in rows if r["fit"] == "direct" and not r["source"]), key=weight_of, reverse=True)


def cmd_status(args) -> int:
    with locked(args.research_dir):
        rows = load(args.research_dir)
        save(args.research_dir, rows)
    fits = {fit: sum(r["fit"] == fit for r in rows) for fit in (*FITS, "")}
    direct_read = sum(r["fit"] == "direct" and bool(r["source"]) for r in rows)
    print(f"found {fits['direct'] + fits['adjacent']}: direct {fits['direct']} (read {direct_read}), adjacent {fits['adjacent']}; "
          f"off-topic {fits['off']}, duplicates {fits['dup']}, not marked {fits['']}")
    vias = sorted({r["via"] for r in rows})
    print("via: " + ", ".join(f"{v} {sum(r['via'] == v for r in rows)}" for v in vias))
    names: dict[str, list[str]] = {}
    for row in counted(rows):
        names.setdefault(name_without_tagline(row["name"]).casefold(), []).append(row["id"])
    if twins := [ids for ids in names.values() if len(ids) > 1]:
        print("same name, mark dup if it is one object: " + "; ".join("/".join(ids) for ids in twins))
    if unread := unread_direct(rows):
        print(f"direct and not read, {len(unread)}:")
        for row in unread:
            print(line_of(row) + f"\t{row['url'] or '-'}")
    return 0


MIN_OBJECTS_READ = {"medium": 12, "deep": 20}


def coverage_problems(run: Path, mode: str) -> list[tuple[str, str]]:
    rows = load(run)
    if not rows:
        return [("found", f"plan.md §3 names objects, but {FOUND} is missing or empty — the list comes first (phases/p4_search.md 4.1)")]
    problems = []
    if unmarked := sum(r["fit"] not in FITS for r in rows):
        problems.append(("found", f"{FOUND}: {unmarked} of {len(rows)} rows are not marked {'/'.join(FITS)} (found_objects.py mark)"))
    if all(r["via"] in ("", WEB) for r in rows):
        problems.append(("catalogue", f"{FOUND}: every row came from a web search, none from a catalogue, register or closed list "
                                      f"(source_dispatch.md, 'Where objects are listed')"))
    direct = [r for r in rows if r["fit"] == "direct"]
    # WHY: one «best of» article linked to ten objects is still one page read about them.
    read = len({r["source"] for r in direct if r["source"]})
    need = min(MIN_OBJECTS_READ[mode], len(direct))
    if read < need:
        problems.append(("objects", f"{FOUND}: {len(direct)} direct objects, {read} pages about them in sources/, {mode} needs ≥{need}"))
    return problems


def first_step(run: Path, plan: str) -> str:
    if not has_objects(plan) or load(run):
        return ""
    how = "add --via closed-list, every member at once" if is_closed_list(plan) else "search with the OBJ queries of §12"
    return (f"Next, after the plan is approved and before any other search: {FOUND} is empty, fill it with found_objects.py "
            f"{how} (phases/p4_search.md 4.1, 'Objects first'; open that file with the Read tool)")


def missing_from_page(run: Path, section: str) -> list[str]:
    rows = load(run)
    problems = []
    total = len(counted(rows))
    if total and not re.search(rf"(?<!\d){total}(?!\d)", section):
        problems.append(f"does not say how many objects were found ({total} in {FOUND})")
    text = section.casefold()
    unread = unread_direct(rows)
    if len(unread) > 15:
        if not re.search(rf"(?<!\d){len(unread)}(?!\d)", section):
            problems.append(f"does not say that {len(unread)} direct objects were found and not analysed")
    elif missing := [name_without_tagline(r["name"]) for r in unread if name_without_tagline(r["name"]).casefold() not in text]:
        problems.append(f"does not name the direct objects that were found and not analysed: {', '.join(missing)}")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    parsers = {name: sub.add_parser(name) for name in ("search", "add", "mark", "status")}
    for p in parsers.values():
        p.add_argument("--research-dir", required=True, type=Path)
    for name in ("search", "add"):
        parsers[name].add_argument("--area", default="", help="plan row the query is for (Q2)")
    s = parsers["search"]
    s.add_argument("--in", dest="catalogue", required=True, choices=sorted(CATALOGUES))
    s.add_argument("--country", default="us", help="two letters; App Store and Google Play only")
    s.add_argument("--limit", type=int, default=50)
    s.add_argument("queries", nargs="+", help="the bare job in 2–4 words, as the thing would call itself: \"save links reminders\"")
    a = parsers["add"]
    a.add_argument("--via", default=WEB, help=f"{WEB}, or the catalogue, register or closed list the rows come from")
    a.add_argument("--query", default="-")
    parsers["mark"].add_argument("assignments", nargs="+", metavar="KEY=IDS")
    args = ap.parse_args()
    if not args.research_dir.is_dir():
        print(f"ERROR: not a directory: {args.research_dir}", file=sys.stderr)
        return 2
    return {"search": cmd_search, "add": cmd_add, "mark": cmd_mark, "status": cmd_status}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
