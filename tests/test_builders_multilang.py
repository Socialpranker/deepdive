"""The builders follow the run language: en and zh readouts lint clean and build with their own labels."""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_readout as rd  # noqa: E402
import build_report as br  # noqa: E402
import i18n  # noqa: E402
import mermaid_figures as mf  # noqa: E402
import readout_page  # noqa: E402
import report_charts as rc  # noqa: E402

needs_pandoc = pytest.mark.skipif(not br.shutil.which("pandoc"), reason="pandoc is required")
CYRILLIC = re.compile(r"[А-Яа-яЁё]")

TEXT = {
    "en": {
        "title": "Is there a niche",
        "question": "Is there room for a new product?",
        "answer": "No.\n\nConfidence: medium, one measurement.",
        "do": "- Wait.",
        "dont": "- Do not buy.",
        "changes": "- **If** the price drops, **then** revisit.",
        "unknown": "- Demand.",
        "price": "Price",
        "cheap": "cheap",
        "option_text": "Description of the option [s01][s02].",
        "against_title": "A practitioner disagrees",
        "against_text": "Opinion of the practitioner [s02].",
        "claim_plain": "The company acquired another one",
        "claim_other": "A practitioner is against",
        "unit": "$/mo",
        "price_label": "Price",
        "fig_title": "Price by option",
        "fig_caption": "price comparison",
        "source_title": "First source",
        "source_title_2": "Second source",
    },
    "zh": {
        "title": "是否存在细分市场",
        "question": "新产品还有空间吗？",
        "answer": "没有。\n\n置信度：中等，只有一次测量。",
        "do": "- 等待。",
        "dont": "- 不要购买。",
        "changes": "- **如果**价格下降，**就**重新评估。",
        "unknown": "- 需求。",
        "price": "价格",
        "cheap": "便宜",
        "option_text": "该选项的说明 [s01][s02]。",
        "against_title": "一位从业者持反对意见",
        "against_text": "从业者的意见 [s02]。",
        "claim_plain": "这家公司收购了另一家公司",
        "claim_other": "一位从业者表示反对",
        "unit": "美元/月",
        "price_label": "价格",
        "fig_title": "各选项的价格",
        "fig_caption": "价格对比",
        "source_title": "第一个来源",
        "source_title_2": "第二个来源",
    },
}


def readout(lang: str, *, confidence: bool = True, drop: str | None = None) -> str:
    t = TEXT[lang]
    answer = t["answer"] if confidence else t["answer"].split("\n\n")[0]
    option = i18n.CARD_LABELS["option"][lang]
    sections = {
        "answer": answer,
        "do": t["do"],
        "dont": t["dont"],
        "what_changes_decision": t["changes"],
        "unknowns": t["unknown"],
        "options": (
            f"| {option} | {t['price']} |\n|---|---|\n| A | {t['cheap']} |\n\n"
            f"### {option} A\n\n{t['option_text']}\n\n{{{{fig:F1}}}}"
        ),
        "against": f'### {t["against_title"]} {{.contested claims="CL2"}}\n\n{t["against_text"]}',
    }
    parts = []
    for key, body in sections.items():
        if key == drop:
            continue
        parts.append(f"## {i18n.heading(key, lang)}\n\n{body}\n")
    head = f'title: "{t["title"]}"\nquestion: "{t["question"]}"\ndate: 2026-09-29\ngenre: decision\ncover: words'
    return f"---\n{head}\n---\n\n" + "\n".join(parts)


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def make_run(tmp_path: Path, lang: str) -> Path:
    t = TEXT[lang]
    run = tmp_path / "niche-check"
    run.mkdir()
    write_csv(
        run / "sources.csv",
        [
            {"id": "s01", "url": "https://a.example/x", "title": t["source_title"], "author": "unknown",
             "date": "2026-09-01", "type": "Primary", "credibility": "5", "access": "OPEN", "used": "Y"},
            {"id": "s02", "url": "https://b.example/y", "title": t["source_title_2"], "author": "unknown",
             "date": "2026-08-01", "type": "Expert-blog", "credibility": "2", "access": "PARTIAL", "used": "Y"},
        ],
    )
    write_csv(
        run / "claims.csv",
        [
            {"claim_id": "CL1", "claim": "tech", "sources": "s01", "status": "triangulated",
             "confidence": "high", "source_caveat": "vendor", "dissent": "-", "as_of": "2026-09",
             "evidence_kind": "fact", "plain": t["claim_plain"], "detail": ""},
            {"claim_id": "CL2", "claim": "second", "sources": "s02", "status": "contested",
             "confidence": "low", "source_caveat": "-", "dissent": "s01", "as_of": "-",
             "evidence_kind": "position", "plain": t["claim_other"], "detail": ""},
        ],
    )
    write_csv(
        run / "numbers.csv",
        [
            {"num_id": "N1", "value": "9.5", "unit": t["unit"], "kind": "verbatim", "formula": "-",
             "claim_id": "CL1", "sources": "s01", "as_of": "2026-09-29", "label": t["price_label"]},
        ],
    )
    write_csv(
        run / "figures.csv",
        [
            {"fig_id": "F1", "form": "bar", "numbers": "N1", "labels": t["price_label"], "notes": "",
             "title": t["fig_title"], "subtitle": "", "caption": t["fig_caption"], "legend": ""},
        ],
    )
    (run / "readout.md").write_text(readout(lang), encoding="utf-8")
    return run



@pytest.mark.parametrize("lang", ["en", "zh"])
def test_canonical_readout_passes_lint(lang):
    md = readout(lang)
    meta, body = rd.split_frontmatter(md)
    assert rd.lint_structure(body, "decision", lang) == []
    assert rd.lint_structure(body, "decision") == []
    assert rd.lint_readout(body, lang) == []


def test_every_genre_core_is_expressed_in_i18n_keys():
    for keys in [rd.FRAME, *rd.GENRES.values()]:
        assert all(k in i18n.HEADINGS for k in keys)
    assert all(rule[0] in i18n.HEADINGS and rule[2] in i18n.CARD_LABELS for rule in rd.CARD_RULES)


def test_zh_readout_without_the_confidence_word_names_the_missing_piece():
    problems = rd.lint_structure(rd.split_frontmatter(readout("zh", confidence=False))[1], "decision", "zh")
    assert len(problems) == 1
    assert "回答" in problems[0] and "置信度" in problems[0]


@needs_pandoc
def test_zh_build_without_confidence_fails_with_that_message(tmp_path):
    run = make_run(tmp_path, "zh")
    (run / "readout.md").write_text(readout("zh", confidence=False), encoding="utf-8")
    with pytest.raises(br.BuildError, match="置信度"):
        rd.build(run, {"html"})


def test_missing_section_is_named_in_the_run_language():
    md = rd.split_frontmatter(readout("en", drop="what_changes_decision"))[1]
    assert rd.lint_structure(md, "decision", "en") == ['decision: missing section "What would change the decision"']
    md = rd.split_frontmatter(readout("zh", drop="options"))[1]
    assert any("选项" in p for p in rd.lint_structure(md, "decision", "zh"))


@needs_pandoc
def test_a_map_builds_without_advice_and_a_choice_does_not(tmp_path):
    run, t = make_run(tmp_path, "en"), TEXT["en"]
    md = readout("en")
    for key, body in (("do", t["do"]), ("dont", t["dont"]), ("what_changes_decision", t["changes"])):
        md = md.replace(f"## {i18n.heading(key, 'en')}\n\n{body}\n", "")
    (run / "readout.md").write_text(md, encoding="utf-8")
    plan = "lang: en\n\n## 3. Purpose and Decision Spec\n- **Purpose:** {}\n"
    (run / "plan.md").write_text(plan.format("map. Two disputed points are hypotheses."), encoding="utf-8")
    rd.build(run, {"html"})
    for purpose in ("decide", "decide | check | map"):
        (run / "plan.md").write_text(plan.format(purpose), encoding="utf-8")
        with pytest.raises(br.BuildError, match="What would change the decision"):
            rd.build(run, {"html"})


def test_do_heading_is_not_satisfied_by_dont():
    md = rd.split_frontmatter(readout("en", drop="do"))[1]
    assert any('"Do"' in p for p in rd.lint_structure(md, "decision", "en"))


def test_russian_headings_are_still_accepted_in_an_english_run():
    md = "## Ответ\n\nУверенность: низкая.\n\n## Делать\n\n- д\n\n## Не делать\n\n- н\n\n## Что поменяет решение\n\n- б\n\n## Чего не знаем\n\n- в\n\n## Находки\n\n## Что говорит против\n"
    assert rd.lint_structure(md, "custom", "en") == []


def test_jargon_list_follows_the_run_language():
    assert rd.lint_readout("The fork between the two options.", "en")
    assert rd.lint_readout("Triangulated across the ledger.", "en")
    assert rd.lint_readout("这里有一个分叉，见台账。", "zh")
    assert rd.lint_readout("见CL12。", "zh")
    assert rd.lint_readout("Вилка 2 и ledger.", "ru")
    assert rd.lint_readout("We fork the repository and claim nothing.", "ru") != rd.lint_readout("...", "ru")
    assert rd.lint_readout("Plain prose with claims and sources.", "en") == []
    assert rd.lint_readout("Дословной цитаты в источниках этого прогона нет.", "ru")
    assert rd.lint_readout("This run did not check the price.", "en")
    assert rd.lint_readout("本次运行未核查价格。", "zh")
    assert rd.lint_readout("Прогон тестов занял час, красная команда нашла дыру.", "ru") == []


PAGE_LABELS = {
    "en": {"lang": "en", "card": "Option 1", "specialist": "For specialists", "index": "Source index",
           "badge": "opinions differ"},
    "zh": {"lang": "zh", "card": "选项 1", "specialist": "供专业人士", "index": "来源索引",
           "badge": "意见不一"},
}
FULL_LABELS = {
    "en": ["Sources", "Evidence", "Facts and events", "Numbers", "9.5 $/mo", "data from the vendor itself"],
    "zh": ["来源", "证据库", "事实与事件", "数字", "9.5 美元/月", "供应商自己的数据"],
}


@needs_pandoc
@pytest.mark.parametrize("lang", ["en", "zh"])
def test_page_and_full_version_use_run_language_labels(tmp_path, lang, monkeypatch):
    monkeypatch.setattr(br, "to_pdf", lambda page, pdf: "the test needs no Chrome")
    run = make_run(tmp_path, lang)
    res = rd.build(run, {"html", "pdf", "docx"})
    assert res["problems"] == [] and res["lang"] == lang
    page = (run / "2026-09-29_niche-check.html").read_text(encoding="utf-8")
    full = (run / ".build" / "2026-09-29_niche-check_full.html").read_text(encoding="utf-8")
    want = PAGE_LABELS[lang]
    assert f'<html lang="{want["lang"]}">' in page and f'<html lang="{want["lang"]}">' in full
    for word in (want["card"], want["specialist"], want["index"], want["badge"]):
        assert word in page, word
    for word in FULL_LABELS[lang]:
        assert word in full, word
    for name, text in (("page", page), ("full", full)):
        assert not CYRILLIC.search(text), (name, CYRILLIC.search(text).group(0))


@needs_pandoc
@pytest.mark.parametrize("lang", ["en", "zh"])
def test_figures_and_run_map_follow_the_run_language(tmp_path, lang):
    run = make_run(tmp_path, lang)
    res = rd.build(run, {"html"})
    page = (run / "2026-09-29_niche-check.html").read_text(encoding="utf-8")
    drawing = page[page.index("<figure") : page.index("</figure>")]
    assert ("Source: " if lang == "en" else "来源：") in drawing and 'href="#s01"' in drawing
    assert "9.5" in drawing and "9,5" not in drawing
    assert not CYRILLIC.search(drawing)
    rd.write_map(run, res["files"], res["lang"])
    readme = (run / "README.md").read_text(encoding="utf-8")
    assert not CYRILLIC.search(readme)
    assert ("For people" if lang == "en" else "给读者") in readme


@needs_pandoc
@pytest.mark.parametrize("lang", ["en", "zh"])
def test_technical_report_follows_the_run_language(tmp_path, lang):
    run = make_run(tmp_path, lang)
    t = TEXT[lang]
    (run / "2026-09-29_decision.md").write_text(
        f"# {t['title']}\n\n{t['claim_plain']} [s01].[^a]\n\n[^a]: {t['against_text']}\n\n{{{{fig:F1}}}}\n",
        encoding="utf-8",
    )
    res = br.build(run, {"html"})
    assert res["lang"] == lang
    html = (run / "2026-09-29_decision.html").read_text(encoding="utf-8")
    assert f'<html lang="{lang}">' in html
    assert ("Fig. 1." if lang == "en" else "图 1。") in html
    assert ("Sources</h2>" if lang == "en" else "来源</h2>") in html
    assert not CYRILLIC.search(html)


def test_declared_language_beats_detection(tmp_path):
    (tmp_path / "plan.md").write_text("lang: zh\n", encoding="utf-8")
    assert i18n.run_lang(tmp_path, "Plain English text.") == "zh"



def test_decimal_separator_by_language():
    assert rc.num(9.5, "ru") == "9,5"
    assert rc.num(9.5, "en") == "9.5" and rc.num("9.5", "zh") == "9.5"


def test_diagram_caption_by_language(tmp_path):
    (tmp_path / "D1.svg").write_text("<svg/>", encoding="utf-8")
    dias = [{"dia_id": "D1", "caption": "x"}]
    assert "<b>Схема 1.</b>" in mf.inline("{{dia:D1}}", tmp_path, dias)[0]
    assert "<b>Diagram 1.</b>" in mf.inline("{{dia:D1}}", tmp_path, dias, "en")[0]
    assert "<b>示意图 1。</b>" in mf.inline("{{dia:D1}}", tmp_path, dias, "zh")[0]


def test_every_language_has_every_string():
    for table in (rd.TEXT, br.STR, rc.LABELS, readout_page.TEXT, mf.DIAGRAM_LABEL):
        assert set(table) == set(i18n.LANGS)
    for lang in i18n.LANGS:
        assert set(rd.TEXT[lang]) == set(rd.TEXT["ru"]), lang
        assert set(br.STR[lang]) == set(br.STR["ru"]), lang
        assert set(rc.LABELS[lang]) == set(rc.LABELS["ru"]), lang
        assert set(readout_page.TEXT[lang]) == set(readout_page.TEXT["ru"]), lang
        assert set(readout_page.TEXT[lang]["signs"]) == set(readout_page.TEXT["ru"]["signs"]), lang
        for key, value in rd.TEXT["ru"].items():
            if isinstance(value, dict):
                assert set(rd.TEXT[lang][key]) == set(value), (lang, key)
            if isinstance(value, list):
                assert len(rd.TEXT[lang][key]) == len(value), (lang, key)
        assert set(rd.JARGON) == set(i18n.LANGS)


def test_run_map_marker_of_another_language_is_ours(tmp_path):
    page = tmp_path / "2026-09-29_x.html"
    page.write_text("", encoding="utf-8")
    assert rd.write_map(tmp_path, [page], "ru") is not None
    assert rd.write_map(tmp_path, [page], "en") is not None
    assert "For people" in (tmp_path / "README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("lang,key,foreign", [("en", "answer", "ru"), ("zh", "options", "en")])
def test_section_in_another_language_fails_when_lang_is_declared(lang, key, foreign):
    own, other = i18n.heading(key, lang), i18n.heading(key, foreign)
    md = rd.split_frontmatter(readout(lang))[1].replace(f"## {own}\n", f"## {other}\n")
    assert rd.lint_structure(md, "decision", lang) == []
    problems = rd.lint_structure(md, "decision", lang, strict_lang=True)
    assert problems == [
        f"decision: heading «{other}» is {foreign}, the run language is {lang} "
        f"(plan.md `lang:`) — write «{own}» (references/languages.md)"
    ]


@needs_pandoc
def test_build_fails_on_russian_heading_in_declared_english_run(tmp_path):
    run = make_run(tmp_path, "en")
    (run / "plan.md").write_text("lang: en\n", encoding="utf-8")
    md = (run / "readout.md").read_text(encoding="utf-8").replace("## Answer\n", "## Ответ\n")
    (run / "readout.md").write_text(md, encoding="utf-8")
    with pytest.raises(br.BuildError, match="«Ответ» is ru, the run language is en"):
        rd.build(run, {"html"})


@needs_pandoc
def test_build_without_declared_lang_accepts_it_and_warns(tmp_path):
    run = make_run(tmp_path, "en")
    md = (run / "readout.md").read_text(encoding="utf-8").replace("## Answer\n", "## Ответ\n")
    (run / "readout.md").write_text(md, encoding="utf-8")
    out = rd.build(run, {"html"})
    assert out["problems"] == []
    assert i18n.NO_LANG_WARNING in out["warnings"]
