#!/usr/bin/env python3
"""
Check that every quote in sources/NN_*.md really occurs in the fetched text.

A source file is evidence only through its verbatim quotes, and until now nothing
compared them with the page: validate_phases counted `>` lines. On 59 past runs
(16.12.2026) 121 of 661 quotes that had a saved text next to them were not found
in it. So a quote counts only when its words occur, in order, in the text the
fetcher saved; a source left with fewer than two such quotes is thin and is not a
triangulation leg (validate_phases.collect_thin_sources).

Which text: the source's `text:` frontmatter field (written by fetch_source.py:
the extracted markdown, or the `.txt` it extracts from a PDF). `text: -` means no
text was saved (WebFetch returns a model's retelling, not the page), so its quotes
cannot be checked. A source file without a `text:` key predates this check and is
left to the old quote count.

Matching ignores case, punctuation, markdown links and markup, line breaks and PDF
hyphenation; an ellipsis (`...`, `…`) splits a quote into parts that must each
occur. Nothing fuzzier: a paraphrase is what this check exists to catch.

Usage:
    python scripts/check_source_quotes.py --research-dir <run>          # report, exit 1 on a miss
    python scripts/check_source_quotes.py sources/05_x.md sources/06_y.md   # fetcher, right after writing
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

MIN_QUOTES = 2
# WHY: a part shorter than this occurs in almost any text, so it neither proves
# nor disproves a quote («и», «2024», «Yes.»): such parts are skipped, not counted.
MIN_PART_WORDS = 3
QUOTE_ID_RE = re.compile(r"^\[(q\d+)\]\s*")
QUOTED_RE = re.compile(r"«([^»]+)»|“([^”]+)”|„([^“”]+)[“”]")
STRAIGHT_QUOTED_RE = re.compile(r'"([^"]+)"')
ATTRIBUTION_RE = re.compile(
    r"^(Источник|Source|Раздел|Section|Page|Стр\.?|Перевод|Translation|来源|出处|章节|页|翻译|译文)\s*[:：]",
    re.IGNORECASE,
)
ELLIPSIS_RE = re.compile(r"\.\.\.|…|\[\s*\.\.\.\s*\]")
MD_LINK_RE = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
# WHY: "p < 0.001" is not a tag. Read as one, it swallowed 20,000 characters of a paper up to the next ">",
# and its true quotes were reported as missing (2026-12-23).
TAG_RE = re.compile(r"</?[A-Za-z!][^<>]*>")
HYPHEN_BREAK_RE = re.compile(r"(\w)-\s*\n\s*(\w)")
NON_WORD_RE = re.compile(r"[\W_]+", re.UNICODE)
TEXT_KEY_RE = re.compile(r"^text:[ \t]*(.*?)[ \t]*$", re.MULTILINE)


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = HYPHEN_BREAK_RE.sub(r"\1\2", s)
    s = MD_LINK_RE.sub(r"\1", s)
    s = TAG_RE.sub(" ", s)
    s = NON_WORD_RE.sub(" ", s.lower())
    return f" {s.strip()} "


def split_front(text: str) -> tuple[str, str]:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            return parts[1], parts[2]
    return "", text


def key_quotes_section_or_body(body: str) -> str:
    m = re.search(r"^##\s+Key quotes[^\n]*\n(.*?)(?=^##\s|\Z)", body, re.MULTILINE | re.DOTALL)
    return m.group(1) if m else body


def blockquote_blocks(text: str) -> list[list[str]]:
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(">"):
            current.append(s.lstrip(">").strip())
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


def is_attribution(line: str) -> bool:
    return line.startswith(("*", "—", "-", "_")) or bool(ATTRIBUTION_RE.match(line))


def extract_quotes(body: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for block in blockquote_blocks(key_quotes_section_or_body(body)):
        lines = [ln for ln in block if ln]
        if not lines:
            continue
        m = QUOTE_ID_RE.match(lines[0])
        qid = m.group(1) if m else f"q{len(out) + 1}"
        if m:
            lines[0] = lines[0][m.end():]
        joined = " ".join(ln for ln in lines if not is_attribution(ln))
        # WHY: old files put a translation, a page number or "Источник: ..." on the
        # next `>` line; only the text inside the quote marks is the author's words.
        spans = [a or b or c for a, b, c in QUOTED_RE.findall(joined)]
        if not spans and joined.startswith('"'):
            spans = STRAIGHT_QUOTED_RE.findall(joined)
        quote = " … ".join(spans) if spans else joined
        if quote.strip():
            out.append((qid, quote))
    return out


class Match(Enum):
    FOUND = "found"
    MISSING = "missing"
    TOO_SHORT_TO_DECIDE = "undecided"


def match_quote(quote: str, norm_text: str) -> Match:
    parts = [normalize(p) for p in ELLIPSIS_RE.split(quote)]
    parts = [p for p in parts if len(p.split()) >= MIN_PART_WORDS]
    if not parts:
        return Match.TOO_SHORT_TO_DECIDE
    return Match.FOUND if all(p in norm_text for p in parts) else Match.MISSING


def resolve_text_path(raw: str, run_dir: Path) -> Path | None:
    # WHY: fetch_source prints an absolute path, and a run folder may be moved or
    # copied later; the basename in .fetch/ keeps such a run checkable.
    p = Path(raw).expanduser()
    for cand in (p, run_dir / p, run_dir / ".fetch" / p.name):
        if cand.is_file():
            return cand
    return None


def read_text_file(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="ignore")


@dataclass
class SourceCheck:
    file: str
    has_text_key: bool
    text_path: str = "-"
    error: str = ""
    found: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    undecided: list[str] = field(default_factory=list)

    @property
    def verified(self) -> int:
        return len(self.found)

    @property
    def thin(self) -> bool:
        return self.has_text_key and self.verified < MIN_QUOTES


def check_source(path: Path, run_dir: Path) -> SourceCheck:
    front, body = split_front(path.read_text(encoding="utf-8"))
    m = TEXT_KEY_RE.search(front)
    res = SourceCheck(file=path.name, has_text_key=bool(m))
    if not m:
        return res
    raw = m.group(1).strip().strip("\"'")
    if raw in ("", "-"):
        res.error = "text: - (no saved page text, quotes cannot be checked)"
        return res
    tp = resolve_text_path(raw, run_dir)
    if tp is None:
        res.error = f"text file not found: {raw}"
        return res
    res.text_path = str(tp)
    norm = normalize(read_text_file(tp))
    for qid, q in extract_quotes(body):
        bucket = {Match.FOUND: res.found, Match.MISSING: res.missing,
                  Match.TOO_SHORT_TO_DECIDE: res.undecided}[match_quote(q, norm)]
        bucket.append(qid)
    return res


def run_dir_of(source_file: Path) -> Path:
    return source_file.resolve().parent.parent


def check_run(run_dir: Path) -> list[SourceCheck]:
    sd = run_dir / "sources"
    if not sd.is_dir():
        return []
    return [check_source(p, run_dir) for p in sorted(sd.glob("*.md"))]


def problems(results: list[SourceCheck]) -> list[str]:
    out = []
    for r in results:
        if not r.has_text_key:
            continue
        if r.error:
            out.append(f"{r.file}: {r.error}")
        if r.missing:
            out.append(f"{r.file}: not in the page text: {', '.join(r.missing)} — copy the quote "
                       f"from {r.text_path} word for word or delete it")
        if not r.error and r.verified < MIN_QUOTES:
            out.append(f"{r.file}: {r.verified} checked quote(s), {MIN_QUOTES} needed — the source is thin")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path, help="source files to check")
    ap.add_argument("--research-dir", type=Path)
    args = ap.parse_args()
    if bool(args.files) == bool(args.research_dir):
        ap.error("give either --research-dir or source files")
    if args.research_dir:
        if not args.research_dir.is_dir():
            print(f"ERROR: not a directory: {args.research_dir}")
            return 2
        results = check_run(args.research_dir)
    else:
        results = [check_source(f, run_dir_of(f)) for f in args.files]
    checked = [r for r in results if r.has_text_key]
    errs = problems(results)
    for e in errs:
        print(f"ERROR: {e}")
    total = sum(len(r.found) + len(r.missing) for r in checked)
    found = sum(len(r.found) for r in checked)
    legacy = len(results) - len(checked)
    tail = f"; {legacy} source(s) without `text:` left to the old quote count" if legacy else ""
    print(f"{'FAIL' if errs else 'OK'} — {found} of {total} quotes found in page text "
          f"across {len(checked)} source(s){tail}")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
