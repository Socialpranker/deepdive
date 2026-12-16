#!/usr/bin/env python3
"""
Write the fetch fields of sources/NN_*.md from .fetch/*.json, so no model copies them.

The source template had 27 frontmatter fields and a Haiku fetcher filled all of
them by hand; on 59 past runs (16.12.2026) `access` alone took about 20 values
outside its enum ("full", "free", "WebFetch"...). Fields a fetch already knows
(access, fetched, fetch_tier, content_sha256, snapshot, text, content_kind,
fetch_note) now come from the JSON that fetch_source.py writes with --meta; the
model keeps only the judgement fields.

A JSON is used only when its url or resolved_from is the source's url: a file
name alone could pair a source with another page's fetch.

Usage:
    python scripts/stamp_sources.py --research-dir <run>
    python scripts/stamp_sources.py <run>/sources/05_x.md ...
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blocked_report import URL_KEYS, url_key  # noqa: E402
from fetch_source import frontmatter_lines  # noqa: E402

KEY_LINE_RE = re.compile(r"^([a-z0-9_]+):")


def load_metas(run_dir: Path) -> dict[str, dict]:
    by_url: dict[str, dict] = {}
    fd = run_dir / ".fetch"
    for p in sorted(fd.rglob("*.json")) if fd.is_dir() else []:
        try:
            meta = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if isinstance(meta, dict) and meta.get("verdict") == "ok" and "access" in meta:
            for k in URL_KEYS:
                if meta.get(k):
                    by_url[url_key(meta[k])] = meta
    return by_url


def stamped_front(front: str, fields: dict[str, str]) -> str:
    lines = front.strip("\n").splitlines()
    done = set()
    for i, line in enumerate(lines):
        m = KEY_LINE_RE.match(line)
        if m and m.group(1) in fields and m.group(1) not in done:
            lines[i] = f"{m.group(1)}: {fields[m.group(1)]}"
            done.add(m.group(1))
    lines += [f"{k}: {v}" for k, v in fields.items() if k not in done]
    return "\n" + "\n".join(lines) + "\n"


def stamp_file(path: Path, metas: dict[str, dict]) -> bool:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return False
    _, front, body = text.split("---", 2)
    url = re.search(r"^url:[ \t]*(\S+)", front, re.MULTILINE)
    meta = metas.get(url_key(url.group(1))) if url else None
    if not meta:
        return False
    if "text" not in meta:
        # WHY: JSON written before 16.12.2026 has no `text`, but for a page saved as
        # markdown the saved file is the text, so old runs become checkable too.
        textual = meta.get("content_kind", "html") in ("html", "text", "feed")
        meta = {**meta, "text": meta.get("out", "-") if textual else "-"}
    fields = dict(line.split(": ", 1) for line in frontmatter_lines(meta).splitlines())
    new = "---" + stamped_front(front, fields) + "---" + body
    if new != text:
        path.write_text(new, encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--research-dir", type=Path)
    args = ap.parse_args()
    if bool(args.files) == bool(args.research_dir):
        ap.error("give either --research-dir or source files")
    if args.research_dir:
        run_dir, files = args.research_dir, sorted((args.research_dir / "sources").glob("*.md"))
    else:
        run_dir, files = args.files[0].resolve().parent.parent, args.files
    metas = load_metas(run_dir)
    stamped = [f.name for f in files if stamp_file(f, metas)]
    unstamped = [f.name for f in files if f.name not in stamped]
    print(f"stamped {len(stamped)} source(s) from .fetch/*.json")
    if unstamped:
        print("no fetch JSON for (fill access/fetched/fetch_tier/text by hand, `text: -` "
              "if no page text was saved): " + ", ".join(unstamped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
