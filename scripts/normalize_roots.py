#!/usr/bin/env python3
"""Global `root:` clustering and normalization across isolated deepdive fetchers.

Problem: parallel fetchers do not see each other's output and may mint different
root strings for the same underlying primary document or report (e.g., `mckinsey-2025`
vs `mckinsey-report-2025`, or differing roots on the same canonical URL/DOI).
score_claims.py deduplicates roots by exact string equality, so unnormalized aliases
silently inflate independence.

This script clusters near-duplicate roots in `<run>/sources/NN_*.md`:
  1. Same canonical URL or normalized DOI with differing non-special `root:` values;
  2. Normalized token Jaccard similarity >= 0.65 AND compatible year tokens (when both
     contain 4-digit years, their year sets must intersect — so `mckinsey-2024` and
     `mckinsey-2025` do NOT falsely merge).

Special roots (`own`, `unclear`, `-`, `?`, empty) are never merged.
Writes `<run>/.verify/root_map.json`.

Usage:
    python scripts/normalize_roots.py --research-dir <run>
    python scripts/normalize_roots.py --research-dir <run> --write
    python scripts/normalize_roots.py --research-dir <run> --strict
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build_sources_csv import SOURCE_FILE_RE, parse_frontmatter  # noqa: E402
from runner.wiki import canonical_url  # noqa: E402

SPECIAL_ROOTS = frozenset({"", "-", "?", "own", "unclear"})
STOP_TOKENS = frozenset({"report", "study", "paper", "article", "doc", "docs", "blog", "post"})
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
TOKEN_RE = re.compile(r"[a-z0-9а-яё\u3400-\u9fff]+", re.IGNORECASE)
ROOT_LINE_RE = re.compile(r"^(root:[ \t]*)(.+?)([ \t]*)$", re.MULTILINE)


def _norm_doi(raw: str) -> str:
    s = (raw or "").strip().lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if s.startswith(prefix):
            s = s[len(prefix) :]
    return s.strip("/")


def _root_tokens(root: str) -> tuple[set[str], set[str]]:
    raw_tokens = {t.lower() for t in TOKEN_RE.findall(root)}
    years = {t for t in raw_tokens if YEAR_RE.fullmatch(t)}
    meaningful = {t for t in raw_tokens if t not in STOP_TOKENS}
    if not meaningful:
        meaningful = raw_tokens
    return meaningful, years


def _similar_roots(a: str, b: str) -> bool:
    ta, ya = _root_tokens(a)
    tb, yb = _root_tokens(b)
    if not ta or not tb:
        return False
    if ya and yb and not (ya & yb):
        return False
    union = ta | tb
    if not union:
        return False
    jaccard = len(ta & tb) / len(union)
    return jaccard >= 0.65


def analyze_roots(research_dir: Path) -> dict:
    sources_dir = research_dir / "sources"
    records: list[dict] = []
    if sources_dir.is_dir():
        for p in sorted(sources_dir.iterdir()):
            if not p.is_file() or not SOURCE_FILE_RE.match(p.name):
                continue
            text = p.read_text(encoding="utf-8", errors="replace")
            fm = parse_frontmatter(text)
            root = (fm.get("root") or "").strip()
            if root.lower() in SPECIAL_ROOTS:
                continue
            records.append(
                {
                    "file": p,
                    "filename": p.name,
                    "root": root,
                    "canon_url": canonical_url(fm.get("url") or "") if fm.get("url") else "",
                    "doi": _norm_doi(fm.get("doi") or ""),
                }
            )

    n = len(records)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x: int, y: int) -> None:
        rx, ry = find(x), find(y)
        if rx != ry:
            if rx < ry:
                parent[ry] = rx
            else:
                parent[rx] = ry

    for i in range(n):
        for j in range(i + 1, n):
            ri, rj = records[i], records[j]
            if ri["root"] == rj["root"]:
                union(i, j)
                continue
            same_url = bool(ri["canon_url"] and ri["canon_url"] == rj["canon_url"])
            same_doi = bool(ri["doi"] and ri["doi"] == rj["doi"])
            if same_url or same_doi or _similar_roots(ri["root"], rj["root"]):
                union(i, j)

    groups: dict[int, list[dict]] = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(records[i])

    clusters: list[dict] = []
    rewrites: dict[str, str] = {}
    for _, items in sorted(groups.items(), key=lambda kv: kv[0]):
        distinct_roots = list(dict.fromkeys(it["root"] for it in items))
        if len(distinct_roots) <= 1:
            continue
        canonical = items[0]["root"]
        aliases = [r for r in distinct_roots if r != canonical]
        for alias in aliases:
            rewrites[alias] = canonical
        clusters.append(
            {
                "canonical": canonical,
                "aliases": aliases,
                "files": [it["filename"] for it in items],
            }
        )

    return {
        "clusters": clusters,
        "rewrites": rewrites,
        "unnormalized_count": len(rewrites),
        "_records": records,
    }


def apply_rewrites(records: list[dict], rewrites: dict[str, str]) -> int:
    changed = 0
    if not rewrites:
        return 0
    for rec in records:
        new_root = rewrites.get(rec["root"])
        if not new_root or new_root == rec["root"]:
            continue
        p: Path = rec["file"]
        text = p.read_text(encoding="utf-8")
        parts = text.split("---", 2)
        if len(parts) < 3:
            continue
        updated_fm, count = ROOT_LINE_RE.subn(
            lambda m: f"{m.group(1)}{new_root}{m.group(3)}",
            parts[1],
            count=1,
        )
        if count:
            p.write_text(f"---{updated_fm}---{parts[2]}", encoding="utf-8")
            changed += 1
    return changed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--research-dir", required=True, type=Path)
    ap.add_argument("--write", action="store_true", help="Rewrite colliding root: values in sources/NN_*.md")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if unnormalized root aliases remain")
    args = ap.parse_args()

    d = args.research_dir
    if not d.is_dir():
        print(f"ERROR: not a directory: {d}")
        return 2

    res = analyze_roots(d)
    records = res.pop("_records")
    changed = 0
    if args.write and res["rewrites"]:
        changed = apply_rewrites(records, res["rewrites"])
        res["rewritten_files"] = changed
        res["unnormalized_count"] = 0

    verify_dir = d / ".verify"
    verify_dir.mkdir(exist_ok=True)
    (verify_dir / "root_map.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    if res["clusters"]:
        print(f"normalize_roots: {len(res['clusters'])} cluster(s), rewrites={res['rewrites']}")
    else:
        print("normalize_roots: no colliding root aliases detected")

    if args.strict and res["unnormalized_count"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
