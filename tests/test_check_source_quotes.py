"""Tests for scripts/check_source_quotes.py and its effect on thin sources."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import check_source_quotes as cq  # noqa: E402
import validate_phases as vp  # noqa: E402

PAGE = """# Report

The effect held (p < 0.001).

The median migration took **14 days** across [the 212 teams](https://x.org/t)
we surveyed, and two thirds of them re-ran the backfill at least once.

Cost was dominated by re-
indexing, not by the copy itself.

Data: <https://x.org/data>
"""


def make_run(tmp_path: Path, body: str, text_line: str | None = "text: .fetch/s01.md") -> Path:
    d = tmp_path / "run"
    (d / "sources").mkdir(parents=True)
    (d / ".fetch").mkdir()
    (d / ".fetch" / "s01.md").write_text(PAGE, encoding="utf-8")
    front = ["---", "id: s01", "url: https://x.org/r", "access: OPEN"]
    if text_line is not None:
        front.append(text_line)
    front.append("---")
    (d / "sources" / "01_report.md").write_text("\n".join(front) + "\n" + body, encoding="utf-8")
    return d


GOOD_BODY = """
# Report

## Key quotes

> [q1] «The median migration took 14 days across the 212 teams we surveyed»
> *— Results*

> [q2] «Cost was dominated by reindexing, not by the copy itself.»

## Разбор
- card
"""


def test_verbatim_quotes_pass_through_markdown_and_hyphenation(tmp_path):
    d = make_run(tmp_path, GOOD_BODY)
    r = cq.check_source(d / "sources" / "01_report.md", d)
    assert r.found == ["q1", "q2"]
    assert r.missing == []
    assert not r.thin


def test_paraphrase_is_reported_with_its_id(tmp_path):
    body = GOOD_BODY.replace("two", "two").replace(
        "«Cost was dominated by reindexing, not by the copy itself.»",
        "«Most of the cost came from reindexing rather than copying.»",
    )
    d = make_run(tmp_path, body)
    r = cq.check_source(d / "sources" / "01_report.md", d)
    assert r.missing == ["q2"]
    assert r.thin
    assert any("q2" in p for p in cq.problems([r]))


def test_ellipsis_parts_are_matched_separately(tmp_path):
    body = GOOD_BODY.replace(
        "«The median migration took 14 days across the 212 teams we surveyed»",
        "«The median migration took 14 days … two thirds of them re-ran the backfill»",
    )
    d = make_run(tmp_path, body)
    assert cq.check_source(d / "sources" / "01_report.md", d).found == ["q1", "q2"]


def test_quotes_without_ids_are_numbered_in_order(tmp_path):
    d = make_run(tmp_path, GOOD_BODY.replace("[q1] ", "").replace("[q2] ", ""))
    assert cq.check_source(d / "sources" / "01_report.md", d).found == ["q1", "q2"]


def test_text_dash_makes_the_source_thin(tmp_path):
    d = make_run(tmp_path, GOOD_BODY, text_line="text: -")
    r = cq.check_source(d / "sources" / "01_report.md", d)
    assert r.thin and "cannot be checked" in r.error


def test_absolute_path_from_another_machine_falls_back_to_fetch_dir(tmp_path):
    d = make_run(tmp_path, GOOD_BODY, text_line="text: /Users/someone/old/run/.fetch/s01.md")
    assert not cq.check_source(d / "sources" / "01_report.md", d).thin


def test_legacy_source_without_text_key_is_not_checked(tmp_path):
    d = make_run(tmp_path, GOOD_BODY.replace("14 days", "15 days"), text_line=None)
    r = cq.check_source(d / "sources" / "01_report.md", d)
    assert not r.has_text_key and cq.problems([r]) == []


def test_collect_thin_sources_uses_the_quote_check(tmp_path):
    body = GOOD_BODY.replace("14 days", "15 days")
    d = make_run(tmp_path, body)
    thin, _ = vp.collect_thin_sources(d)
    assert thin == {"1": "s01"}


def test_collect_thin_sources_keeps_old_count_for_legacy_files(tmp_path):
    d = make_run(tmp_path, GOOD_BODY.replace("14 days", "15 days"), text_line=None)
    thin, _ = vp.collect_thin_sources(d)
    assert thin == {}


def test_cli_exit_codes(tmp_path, capsys, monkeypatch):
    d = make_run(tmp_path, GOOD_BODY)
    monkeypatch.setattr(sys, "argv", ["check_source_quotes.py", "--research-dir", str(d)])
    assert cq.main() == 0
    (d / "sources" / "01_report.md").write_text(
        (d / "sources" / "01_report.md").read_text().replace("14 days", "15 days"), encoding="utf-8"
    )
    assert cq.main() == 1
    assert "q1" in capsys.readouterr().out


def test_lines_under_a_quote_are_attribution_not_quotes():
    body = (
        "## Key quotes\n"
        "> «Shall only issue sender-constrained access tokens.»\n"
        "> Источник: раздел про авторизационный сервер\n\n"
        "> [q7] Context before. «The expiry is no longer than ten minutes.» Context after.\n"
        "> *— Section 4*\n\n"
        "> A quote with no marks that spans\n"
        "> two lines of the file\n"
    )
    assert cq.extract_quotes(body) == [
        ("q1", "Shall only issue sender-constrained access tokens."),
        ("q7", "The expiry is no longer than ten minutes."),
        ("q3", "A quote with no marks that spans two lines of the file"),
    ]


def test_straight_quotes_drop_the_comment_after_them():
    body = '> "When this happens, the payment is rejected outright." Там же, в списке причин.\n'
    assert cq.extract_quotes(body) == [("q1", "When this happens, the payment is rejected outright.")]
