"""Tests for scripts/blocked_report.py and the memo «Не открылось:» gate."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import blocked_report as br  # noqa: E402
import validate_phases as vp  # noqa: E402

PAGE = "The median migration took 14 days across the 212 teams we surveyed. " \
       "Cost was dominated by reindexing, not by the copy itself.\n"
QUOTES = "\n## Key quotes\n\n> [q1] «The median migration took 14 days across the 212 teams»\n\n" \
         "> [q2] «Cost was dominated by reindexing, not by the copy itself.»\n"


def source(d: Path, nn: str, url: str, access="OPEN", text="-", body=QUOTES):
    (d / "sources" / f"{nn}_x.md").write_text(
        f"---\nid: s{nn}\nurl: {url}\naccess: {access}\ntext: {text}\n---\n{body}", encoding="utf-8")


def make_run(tmp_path: Path) -> Path:
    d = tmp_path / "run"
    (d / "sources").mkdir(parents=True)
    (d / ".fetch").mkdir()
    (d / ".fetch" / "s01.md").write_text(PAGE, encoding="utf-8")
    source(d, "01", "https://ok.org/a", text=".fetch/s01.md")
    source(d, "02", "https://paywall.com/b", access="paywalled-abstract-only")
    source(d, "03", "https://ok.org/c", text=".fetch/s01.md", body=QUOTES.replace("14 days", "15 days"))
    (d / ".fetch" / "s04.json").write_text(json.dumps(
        {"url": "https://shield.io/d", "verdict": "antibot", "access": "closed"}), encoding="utf-8")
    (d / "candidates.csv").write_text(
        "url,title,selected\n"
        "https://www.ok.org/a/,A,Y\n"
        "https://shield.io/d,D,Y\n"
        "https://forum.net/e,E,Y\n"
        "https://skip.org/f,F,N\n", encoding="utf-8")
    return d


@pytest.mark.parametrize("lang,not_saved", [
    ("ru", "отобран, но не сохранён"),
    ("en", "selected but not saved"),
    ("zh", "已选中但未保存"),
])
def test_rows_say_what_happened_and_what_to_do(tmp_path, lang, not_saved):
    rows = {r.url: r for r in br.build_rows(make_run(tmp_path), lang)}
    assert "https://ok.org/a" not in rows
    assert "https://skip.org/f" not in rows
    assert rows["https://paywall.com/b"].next_step == br.NEXT_LOGIN
    assert rows["https://ok.org/c"].next_step == br.NEXT_QUOTES
    assert rows["https://shield.io/d"].next_step == br.NEXT_BROWSER
    assert "antibot" in rows["https://shield.io/d"].what
    assert rows["https://forum.net/e"].what == not_saved
    assert len(rows) == 4


def test_write_and_count(tmp_path, monkeypatch, capsys):
    d = make_run(tmp_path)
    monkeypatch.setattr(sys, "argv", ["blocked_report.py", "--research-dir", str(d), "--write"])
    assert br.main() == 0
    assert br.blocked_count(d) == 4


def test_memo_must_say_what_did_not_open(tmp_path):
    d = make_run(tmp_path)
    (d / "blocked.md").write_text(br.render(br.build_rows(d)), encoding="utf-8")
    (d / "memo.md").write_text("Рекомендация: X.\nУрезано: —\n", encoding="utf-8")
    r = vp.Report()
    vp.check_not_opened_in_memo(d, r)
    assert r.errors and "4 unread" in r.errors[0]
    (d / "memo.md").write_text("Рекомендация: X.\nНе открылось: 4 ссылки, 1 за логином (blocked.md).\n", encoding="utf-8")
    r = vp.Report()
    vp.check_not_opened_in_memo(d, r)
    assert r.errors == []


def test_empty_list_needs_no_memo_line(tmp_path):
    d = tmp_path / "run"
    (d / "sources").mkdir(parents=True)
    (d / "blocked.md").write_text(br.render([]), encoding="utf-8")
    (d / "memo.md").write_text("Рекомендация: X.\n", encoding="utf-8")
    r = vp.Report()
    vp.check_not_opened_in_memo(d, r)
    assert r.errors == []


@pytest.mark.parametrize("lang,line", [
    ("ru", "Не открылось: 2, из них за логином или подпиской: 1 (список в blocked.md)"),
    ("en", "Not opened: 2, of them behind a login or subscription: 1 (list in blocked.md)"),
    ("zh", "未能打开：2，其中需要登录或订阅：1（列表见 blocked.md）"),
])
def test_memo_line_counts_rows_behind_a_login(lang, line):
    rows = [br.Row("https://a.org", "auth-wall", br.NEXT_LOGIN, "s01"),
            br.Row("https://b.org", "antibot", br.NEXT_BROWSER, "-")]
    assert br.memo_line(rows, lang) == line


@pytest.mark.parametrize("lang", ["ru", "en", "zh"])
def test_memo_line_in_any_language_satisfies_the_gate(tmp_path, lang):
    d = make_run(tmp_path)
    rows = br.build_rows(d, lang)
    (d / "blocked.md").write_text(br.render(rows, lang), encoding="utf-8")
    (d / "memo.md").write_text("X.\n" + br.memo_line(rows, lang) + "\n", encoding="utf-8")
    r = vp.Report()
    vp.check_not_opened_in_memo(d, r)
    assert not r.errors


def test_open_pdf_without_saved_text_is_sent_back_to_the_fetcher(tmp_path):
    d = tmp_path / "run"
    (d / "sources").mkdir(parents=True)
    (d / "sources" / "01_x.md").write_text(
        "---\nid: s01\nurl: https://ok.org/a.pdf\naccess: OPEN\ncontent_kind: pdf\ntext: -\n---\n" + QUOTES,
        encoding="utf-8")
    assert [r.next_step for r in br.build_rows(d)] == [br.NEXT_PDF]
