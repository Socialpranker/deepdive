"""Tests for scripts/stamp_sources.py."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import stamp_sources as st  # noqa: E402

META = {
    "url": "https://b.org/open.pdf", "resolved_from": "https://doi.org/10.1/x", "route": "openalex-oa",
    "access": "OPEN", "fetch_tier": "http", "verdict": "ok", "content_kind": "pdf",
    "fetched": "2026-12-16", "content_sha256": "abc", "snapshot": "/r/.fetch/s01.snapshot.bin",
    "text": "/r/.fetch/s01.txt", "robots_unreachable": False, "robots_overridden": False,
    "robots_ai_disallowed": [],
}


def make_run(tmp_path: Path, meta: dict, url: str) -> Path:
    d = tmp_path / "run"
    (d / "sources").mkdir(parents=True)
    (d / ".fetch").mkdir()
    (d / ".fetch" / "s01.json").write_text(json.dumps(meta), encoding="utf-8")
    (d / "sources" / "01_x.md").write_text(
        f"---\nid: s01\nurl: {url}\ntype: Academic\naccess: full\nfetch_tier: webfetch\n"
        "hypothesis_evidence:\n  H1: supports\n---\n\n# X\n\n> [q1] «a»\n", encoding="utf-8")
    return d


def front(d: Path) -> str:
    return (d / "sources" / "01_x.md").read_text(encoding="utf-8").split("---")[1]


def test_fetch_fields_replace_handwritten_ones_in_place(tmp_path):
    d = make_run(tmp_path, META, "https://doi.org/10.1/x")
    assert st.stamp_file(d / "sources" / "01_x.md", st.load_metas(d))
    f = front(d)
    assert "access: OPEN" in f and "access: full" not in f
    assert "fetch_tier: http" in f and "webfetch" not in f
    assert "text: /r/.fetch/s01.txt" in f
    assert "content_kind: pdf" in f
    assert "fetch_note: open copy via openalex-oa: https://b.org/open.pdf" in f
    assert "  H1: supports" in f
    assert (d / "sources" / "01_x.md").read_text().endswith("> [q1] «a»\n")


def test_stamping_twice_changes_nothing(tmp_path):
    d = make_run(tmp_path, META, "https://doi.org/10.1/x")
    metas = st.load_metas(d)
    st.stamp_file(d / "sources" / "01_x.md", metas)
    once = (d / "sources" / "01_x.md").read_text()
    st.stamp_file(d / "sources" / "01_x.md", metas)
    assert (d / "sources" / "01_x.md").read_text() == once


def test_json_of_another_page_is_not_used(tmp_path):
    d = make_run(tmp_path, META, "https://other.org/page")
    assert not st.stamp_file(d / "sources" / "01_x.md", st.load_metas(d))
    assert "access: full" in front(d)


def test_old_json_without_text_points_at_the_saved_markdown(tmp_path):
    old = {k: v for k, v in META.items() if k not in ("text", "resolved_from", "route")}
    old.update(url="https://a.org/p", content_kind="html", out="/r/.fetch/s01.md")
    d = make_run(tmp_path, old, "https://a.org/p")
    st.stamp_file(d / "sources" / "01_x.md", st.load_metas(d))
    assert "text: /r/.fetch/s01.md" in front(d)
