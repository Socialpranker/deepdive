#!/usr/bin/env python3
"""
findings/closing.csv: what became of every gap the critics named, before the final text.

In 16 of 36 runs of October-December 2026 not one page was read after the critics' log, and
about a quarter of the «what we don't know» items on the final pages asked for an open page:
a register, a law, a price list. This round reads such pages. What money, people, a measurement
or closed data would answer stays an open question, once a try has shown that no open page does.

    init     one row per HIGH of the last red-team log and per open question of the draft;
             run it after the snapshot findings/draft_pre_remediation.md:
             closing_round.py init --research-dir <run>
    mark     what closes the gap and how it went, one per line on stdin as
             id | closes_by | result | source | what was tried
             (MED-3 is accepted too and gets a row of its own):
             closing_round.py mark --research-dir <run> < rows.txt
                 HIGH-1 | text
                 HIGH-2 | page | closed | s31 | https://example.org/register
                 OQ-4 | page | not found | | https://example.org/prices, "x price list 2026"
                 OQ-5 | people | | | "x pilot participants 2026"
    status   the rows and what is still to do; exit 1 while something is
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import i18n  # noqa: E402
from quiet import CAP_ERRORS, capped  # noqa: E402

CLOSING = "findings/closing.csv"
PRE_REMEDIATION = "findings/draft_pre_remediation.md"
COLUMNS = ("id", "gap", "closes_by", "tried", "result", "source")
PAGE = "page"
TEXT = "text"
CLOSES_BY = (TEXT, PAGE, "measurement", "people", "paid", "closed-data")
CLOSED, OVER_CAP = "closed", "over the cap"
RESULTS = (CLOSED, "not found", "not opened", OVER_CAP)
PAGE_CAP = 10
GAP_LIMIT = 240

FINDING_RE = re.compile(r"^\W*(HIGH|H|MED|M)-(\d+)\b\W*(.*)$", re.M)
LEVELS = {"H": "HIGH", "M": "MED"}
HEADING_RE = re.compile(r"^(#{2,4}) +(.+)$")
TOP_BULLET_RE = re.compile(r"^(?:[-*]|\d+[.)]) +(.+)$")
SOURCE_FILE_RE = re.compile(r"^[sS]?(\d+)_")
URL_RE = re.compile(r"https?://[^\s,;|]+")
TRIED_RE = re.compile(r"https?://|«[^»]+»|\"[^\"]+\"|“[^”]+”|「[^」]+」")


def last_log(run: Path) -> Path | None:
    return max((run / "findings").glob("redteam_*.md"), default=None)


def findings(log: str, level: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for prefix, number, text in FINDING_RE.findall(log):
        if LEVELS.get(prefix, prefix) == level:
            found.setdefault(f"{level}-{int(number)}", text)
    return dict(sorted(found.items(), key=lambda item: int(item[0].split("-")[1])))


def open_questions(draft: str) -> list[str]:
    forms = [form.casefold() for form in i18n.all_forms("open_questions")]
    questions: list[str] = []
    section_level = 0
    for line in draft.splitlines():
        if m := HEADING_RE.match(line):
            level = len(m.group(1))
            if any(form in m.group(2).casefold() for form in forms):
                section_level = level
            elif level <= section_level:
                section_level = 0
        elif section_level and (m := TOP_BULLET_RE.match(line)):
            questions.append(m.group(1))
    return questions


def gaps_of(run: Path) -> dict[str, str]:
    log, draft = last_log(run), run / PRE_REMEDIATION
    gaps = findings(log.read_text(encoding="utf-8"), "HIGH") if log else {}
    if draft.is_file():
        questions = open_questions(draft.read_text(encoding="utf-8"))
        gaps |= {f"OQ-{i}": text for i, text in enumerate(questions, 1)}
    return gaps


def load(run: Path) -> dict[str, dict[str, str]]:
    path = run / CLOSING
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8", newline="") as fh:
        rows = [{c: (row.get(c) or "").strip() for c in COLUMNS} for row in csv.DictReader(fh)]
    return {row["id"]: row for row in rows}


def save(run: Path, rows: dict[str, dict[str, str]]) -> None:
    path = run / CLOSING
    path.parent.mkdir(exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows.values())
    os.replace(tmp, path)


def new_row(gap_id: str, text: str) -> dict[str, str]:
    return dict.fromkeys(COLUMNS, "") | {"id": gap_id, "gap": text.replace("**", "").strip()[:GAP_LIMIT]}


def row_problem(row: dict[str, str], source_numbers: set[int]) -> str:
    if row["closes_by"] not in CLOSES_BY:
        return f"closes_by is '{row['closes_by'] or 'empty'}', needs one of {', '.join(CLOSES_BY)}"
    if row["closes_by"] == TEXT or row["result"] == OVER_CAP:
        return ""
    tried = TRIED_RE.search(row["tried"])
    if row["closes_by"] != PAGE:
        return "" if tried else (f"'{row['closes_by']}' with nothing tried — look for an open page first (a register, a law, a study), "
                                 "then write its address or the query in quotes")
    if row["result"] not in RESULTS:
        return f"an open page may close it, result is '{row['result'] or 'empty'}' — read the page, then one of {', '.join(RESULTS)}"
    if row["result"] == CLOSED:
        numbers = {int(n) for n in re.findall(r"s(\d+)", row["source"])}
        return "" if numbers and numbers <= source_numbers else f"closed by '{row['source'] or 'nothing'}', no such file in sources/"
    return "" if tried else f"'{row['result']}' without the address, or the query in quotes, that was tried"


def problems(run: Path) -> list[str]:
    gaps, rows = gaps_of(run), load(run)
    if not gaps:
        return []
    if not rows:
        return [f"{CLOSING} missing — the critics' log and the draft's open questions name {len(gaps)} gaps, and nobody tried "
                f"to close them (closing_round.py init, phases/p6_synthesis.md 'Closing round')"]
    found = []
    if missing := [gap_id for gap_id in gaps if gap_id not in rows]:
        found.append(f"{CLOSING}: no row for {', '.join(missing)} (closing_round.py init adds them)")
    source_numbers = {int(m.group(1)) for p in (run / "sources").glob("*.md") if (m := SOURCE_FILE_RE.match(p.name))}
    found += [f"{CLOSING} {row['id']}: {why}" for row in rows.values() if (why := row_problem(row, source_numbers))]
    pages = {url for row in rows.values() if row["closes_by"] == PAGE for url in URL_RE.findall(row["tried"])}
    skipped = [row["id"] for row in rows.values() if row["result"] == OVER_CAP]
    if skipped and len(pages) < PAGE_CAP:
        found.append(f"{CLOSING}: {', '.join(skipped)} put aside as '{OVER_CAP}' after {len(pages)} pages, the cap is {PAGE_CAP}")
    return found


def cmd_init(run: Path) -> int:
    rows = load(run)
    added = {gap_id: new_row(gap_id, text) for gap_id, text in gaps_of(run).items() if gap_id not in rows}
    save(run, rows | added)
    print(f"{CLOSING}: {len(rows) + len(added)} rows, {len(added)} new")
    return cmd_status(run)


def cmd_mark(run: Path) -> int:
    rows, log = load(run), last_log(run)
    medium = findings(log.read_text(encoding="utf-8"), "MED") if log else {}
    unknown = []
    for line in filter(None, map(str.strip, sys.stdin)):
        gap_id, *cells = (cell.strip() for cell in line.split("|", 4))
        if gap_id in medium and gap_id not in rows:
            rows[gap_id] = new_row(gap_id, medium[gap_id])
        if gap_id not in rows:
            unknown.append(gap_id)
            continue
        closes_by, result, source, tried = (*cells, "", "", "", "")[:4]
        rows[gap_id] |= {"closes_by": closes_by, "result": result, "source": source, "tried": tried}
    save(run, rows)
    for gap_id in unknown:
        print(f"ERROR: no {gap_id} in {CLOSING} or among the MED findings of the log", file=sys.stderr)
    return max(cmd_status(run), 1 if unknown else 0)


def cmd_status(run: Path) -> int:
    rows = load(run)
    for row in rows.values():
        print("\t".join((row["id"], row["closes_by"] or "?", row["result"] or "-", row["source"] or "-", row["gap"][:150])))
    todo = problems(run)
    for line in capped((f"  TODO  {p}" for p in todo), CAP_ERRORS, verbose=False):
        print(line)
    print(f"closed by a page: {sum(r['result'] == CLOSED for r in rows.values())} of "
          f"{sum(r['closes_by'] == PAGE for r in rows.values())}; still to do: {len(todo)}")
    return 1 if todo else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("init", "mark", "status"))
    ap.add_argument("--research-dir", required=True, type=Path)
    args = ap.parse_args()
    if not args.research_dir.is_dir():
        print(f"ERROR: not a directory: {args.research_dir}", file=sys.stderr)
        return 2
    return {"init": cmd_init, "mark": cmd_mark, "status": cmd_status}[args.command](args.research_dir)


if __name__ == "__main__":
    sys.exit(main())
