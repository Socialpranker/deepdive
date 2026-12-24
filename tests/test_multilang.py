"""A run in Russian, English or Chinese passes the same gates and fails them the same way.

Before scripts/i18n.py every gate looked for Russian headings only, so an English or
Chinese run failed «Запрос дословно», the verdict table and the memo line no matter
what it contained, and the default-pick check never looked at it at all.
"""
import importlib.util
import re
import sys
from pathlib import Path

import pytest

from .test_validate_phases import DESIGN, FULL_SET, make_run, run_validate

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import check_number_arithmetic as cna  # noqa: E402
import i18n  # noqa: E402
import score_claims  # noqa: E402
import validate_phases as vp  # noqa: E402

_spec = importlib.util.spec_from_file_location("check_numbers_ml", REPO / "eval" / "check_numbers.py")
check_numbers = importlib.util.module_from_spec(_spec)
sys.path.insert(0, str(REPO / "eval"))
_spec.loader.exec_module(check_numbers)

LANGS = ["ru", "en", "zh"]

RUN_TEXT = {
    "ru": {
        "request": "### Запрос дословно\n\n> стоит ли нам переходить на X\n",
        "verdicts": "| Гипотеза | Вердикт | Опора |\n|---|---|---|\n| H1 | подтверждена | s01 |\n",
        "card": "## Разбор\n- card\n",
        "readout": "## Ответ\n\nПереходить, если объем выше 10 ТБ [s01].\n",
        "memo": "# Memo\nРекомендация: переходить, если объем выше 10 ТБ [s01].\n",
        "item": "переходить ли на X",
    },
    "en": {
        "request": "### Request verbatim\n\n> should we move to X\n",
        "verdicts": "| Hypothesis | Verdict | Support |\n|---|---|---|\n| H1 | confirmed | s01 |\n",
        "card": "## Analysis\n- card\n",
        "readout": "## Answer\n\nMove if the volume is above 10 TB [s01].\n",
        "memo": "# Memo\nRecommendation: move if the volume is above 10 TB [s01].\n",
        "item": "should we move to X",
    },
    "zh": {
        "request": "### 原始请求\n\n> 我们是否应该迁移到 X\n",
        "verdicts": "| 假设 | 判定 | 依据 |\n|---|---|---|\n| H1 | 成立 | s01 |\n",
        "card": "## 分析\n- card\n",
        "readout": "## 回答\n\n如果数据量超过 10 TB，就迁移 [s01]。\n",
        "memo": "# 备忘录\n推荐：如果数据量超过 10 TB，就迁移 [s01]。\n",
        "item": "我们是否应该迁移到 X",
    },
}


def localized_run(tmp_path: Path, lang: str, mode: str = "deep") -> Path:
    d = make_run(tmp_path, mode=mode, phases=FULL_SET)
    t = RUN_TEXT[lang]
    (d / "plan.md").write_text(f"---\nmode: {mode}\nlang: {lang}\n---\nplan\n\n{t['request']}{DESIGN}", encoding="utf-8")
    report = next(d.glob("2026-*_*.md"))
    report.write_text(f"---\nmode: {mode}\n---\nbody\n\n{t['verdicts']}", encoding="utf-8")
    for p in (d / "sources").glob("*.md"):
        p.write_text(p.read_text(encoding="utf-8").replace("## Разбор\n- card\n", t["card"]), encoding="utf-8")
    (d / "readout.md").write_text(t["readout"], encoding="utf-8")
    (d / "memo.md").write_text(t["memo"], encoding="utf-8")
    fit = (d / ".verify" / "question_fit.json")
    fit.write_text(fit.read_text(encoding="utf-8").replace("переходить ли на X", t["item"]), encoding="utf-8")
    return d


@pytest.mark.parametrize("lang", LANGS)
def test_full_run_passes_in_every_language(tmp_path, lang):
    d = localized_run(tmp_path, lang)
    assert run_validate(d, "deep").errors == []
    card_warnings = [w for w in run_validate(d, "deep").warnings if "card" in w]
    assert all(w.startswith("1 of 35") for w in card_warnings)


@pytest.mark.parametrize("lang", LANGS)
def test_request_block_without_quote_fails_in_every_language(tmp_path, lang):
    d = localized_run(tmp_path, lang)
    heading = RUN_TEXT[lang]["request"].splitlines()[0]
    (d / "plan.md").write_text(f"---\nmode: deep\n---\n{heading}\n\n> <message>\n\n## 1\n", encoding="utf-8")
    errors = run_validate(d, "deep").errors
    assert any("holds no quoted text" in e for e in errors)


@pytest.mark.parametrize("lang", LANGS)
def test_missing_verdict_table_fails_in_every_language(tmp_path, lang):
    d = localized_run(tmp_path, lang)
    next(d.glob("2026-*_*.md")).write_text("---\nmode: deep\n---\nbody\n", encoding="utf-8")
    assert any("Verdict" in e for e in run_validate(d, "deep").errors)


@pytest.mark.parametrize("text,hits", [
    ("## Ответ\n\nБерите Fivetran.\n", 1),
    ("## Ответ\n\nЕсли объем мал, берите Fivetran.\n", 0),
    ("## Answer\n\nGo with Fivetran by default.\n", 1),
    ("## Answer\n\nIf the volume is small, go with Fivetran.\n", 0),
    ("## Answer\n\nGo with Fivetran [s01].\n", 0),
    ("## Answer\n\nThere is not enough data to say which one by default.\n", 0),
    ("**Recommendation:** pick Fivetran.\n", 1),
    ("## 回答\n\n情况复杂。默认选 Fivetran。\n", 1),
    ("## 回答\n\n如果数据量小，首选 Fivetran。\n", 0),
    ("## 回答\n\n默认选 Fivetran [s01]。\n", 0),
    ("**推荐**：直接选 Fivetran。\n", 1),
])
def test_unmeasured_default_in_every_language(text, hits):
    assert len(vp._default_sentences(text)) == hits


@pytest.mark.parametrize("memo", [
    "Не открылось: 3, из них за логином: 1",
    "Not opened: 3, of them behind a login: 1",
    "未能打开：3，其中需要登录：1",
    "未能打开: 3",
])
def test_not_opened_marker_in_every_language(tmp_path, memo):
    (tmp_path / "blocked.md").write_text("| 1 | s01 | u | w | n |\n", encoding="utf-8")
    (tmp_path / "memo.md").write_text(memo + "\n", encoding="utf-8")
    r = vp.Report()
    vp.check_not_opened_in_memo(tmp_path, r)
    assert r.errors == []


@pytest.mark.parametrize("line", [
    "Правки имеют приоритет над текстом выше.",
    "The corrections below take precedence; the TL;DR claim is replaced by the new figure.",
    "以下更正为准。",
])
def test_remediation_appendix_caught_in_every_language(line):
    assert vp.APPENDIX_RE.search(line)


@pytest.mark.parametrize("head,section", [
    ("ответ (tl;dr)", "answer"), ("answer", "answer"), ("tl;dr", "answer"), ("回答", "answer"),
    ("adversarial review", "adversarial_review"), ("对抗审查", "adversarial_review"),
])
def test_section_names_in_every_language(head, section):
    assert i18n.starts_with_any(head, section)


def test_fix_target_with_fullwidth_colon():
    assert vp.FIX_TARGET_RE.findall("- HIGH-1 → §回答，§价格：示例中的费率") == ["回答", "价格"]


@pytest.mark.parametrize("claim,compound", [
    ("Цена выросла на 30%. Спрос упал.", True),
    ("Price rose 30%; demand fell.", True),
    ("Price rose 30%.", False),
    ("价格上涨了30%。需求下降了。", True),
    ("价格上涨了30%；需求下降了", True),
    ("价格上涨了30%。", False),
])
def test_compound_claim_in_every_language(claim, compound):
    assert score_claims.is_compound(claim) is compound


@pytest.mark.parametrize("text,value", [
    ("рост на 5 п.п.", "5"),
    ("up 5 percentage points", "5"),
    ("提高了5个百分点", "5"),
    ("в 3 раза больше", "3"),
    ("增长了3倍", "3"),
])
def test_derived_shapes_in_every_language(text, value):
    assert value in cna.derived_shaped_numbers(text)


def test_chinese_numbers_are_seen_next_to_han_characters():
    found = {n["raw"]: n for n in check_numbers.numbers_in("收入增长30%，覆盖3家公司，市场规模约1.2亿。")}
    assert found["30%"]["suffix"] == "%"
    assert "3" in found
    assert 1.2e8 in found["1.2亿"]["values"]
    assert found["1.2亿"]["approx"] is True


def test_chinese_sentences_split_without_spaces():
    assert i18n.split_sentences("第一句。第二句！第三句") == ["第一句。", "第二句！", "第三句"]


@pytest.mark.parametrize("text,lang", [
    ("Стоит ли переходить на Snowflake в 2027 году?", "ru"),
    ("Should we move our warehouse to Snowflake in 2027?", "en"),
    ("我们 2027 年应该把数据仓库迁移到 Snowflake 吗？", "zh"),
    ("Сравни `dbt run` и https://example.com/very/long/english/path [s01]", "ru"),
])
def test_detect_lang(text, lang):
    assert i18n.detect_lang(text) == lang


def test_run_lang_prefers_declared_field(tmp_path):
    (tmp_path / "plan.md").write_text("---\nlang: zh\n---\n### Request verbatim\n\n> hello\n", encoding="utf-8")
    assert i18n.run_lang(tmp_path) == "zh"
    (tmp_path / "plan.md").write_text("### 原始请求\n\n> 我们是否应该迁移\n\n## 1\n", encoding="utf-8")
    assert i18n.run_lang(tmp_path) == "zh"


def test_languages_reference_lists_every_canonical_heading():
    # WHY: the model writes headings from references/languages.md and the gates read
    # scripts/i18n.py; a heading in one and not the other fails every run in that language.
    doc = (REPO / "references" / "languages.md").read_text(encoding="utf-8")
    missing = [
        f"{key}/{lang}: {i18n.heading(key, lang)}"
        for key in i18n.HEADINGS for lang in i18n.LANGS
        if i18n.heading(key, lang) not in doc
    ]
    missing += [
        f"card/{key}/{lang}: {label}"
        for key, by_lang in i18n.CARD_LABELS.items() for lang, label in by_lang.items()
        if not re.search(rf"(?<!\w){re.escape(label)}(?!\w)", doc)
    ]
    assert missing == []


# --- headings in another language than plan.md `lang:` ------------------------------


@pytest.mark.parametrize("lang,file,old,new,want", [
    ("en", "readout.md", "## Answer", "## Ответ", "Answer"),
    ("en", "plan.md", "### Request verbatim", "### Запрос дословно", "Request verbatim"),
    ("zh", "plan.md", "### 原始请求", "### Request verbatim", "原始请求"),
    ("zh", "readout.md", "## 回答", "## Answer", "回答"),
])
def test_heading_in_another_language_fails(tmp_path, lang, file, old, new, want):
    d = localized_run(tmp_path, lang)
    path = d / file
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    errors = [e for e in run_validate(d, "deep").errors if e.startswith(f"{file}: heading")]
    assert len(errors) == 1
    assert f"«{new.lstrip('# ')}»" in errors[0] and f"the run language is {lang}" in errors[0]
    assert f"write «{want}»" in errors[0]


def test_review_heading_shared_by_two_languages_fails_in_the_third(tmp_path):
    d = localized_run(tmp_path, "zh")
    report = next(d.glob("2026-*_*.md"))
    report.write_text(report.read_text(encoding="utf-8") + "\n## Adversarial review\n\n- none\n", encoding="utf-8")
    errors = [e for e in run_validate(d, "deep").errors if "Adversarial review" in e]
    assert errors and "ru/en" in errors[0] and "对抗审查" in errors[0]


def test_older_form_of_the_run_language_is_still_accepted(tmp_path):
    d = localized_run(tmp_path, "en")
    (d / "readout.md").write_text("## TL;DR\n\nMove if the volume is above 10 TB [s01].\n", encoding="utf-8")
    assert not any("heading" in e for e in run_validate(d, "deep").errors)


def test_run_without_lang_accepts_any_language_with_a_warning(tmp_path):
    d = localized_run(tmp_path, "en")
    (d / "plan.md").write_text(f"---\nmode: deep\n---\nplan\n\n{RUN_TEXT['ru']['request']}{DESIGN}", encoding="utf-8")
    (d / "readout.md").write_text(RUN_TEXT["ru"]["readout"], encoding="utf-8")
    r = run_validate(d, "deep")
    assert r.errors == []
    assert i18n.NO_LANG_WARNING in r.warnings


def test_not_opened_line_in_another_language_fails(tmp_path):
    d = localized_run(tmp_path, "en")
    (d / "blocked.md").write_text("| 1 | s01 | u | w | n |\n", encoding="utf-8")
    (d / "memo.md").write_text("Не открылось: 1\n", encoding="utf-8")
    r = vp.Report()
    vp.check_not_opened_in_memo(d, r)
    assert len(r.errors) == 1 and "«Not opened:»" in r.errors[0] and "run language is en" in r.errors[0]


def test_source_card_in_another_language_warns(tmp_path):
    d = localized_run(tmp_path, "en")
    p = next(p for p in sorted((d / "sources").glob("*.md")) if "## Analysis" in p.read_text(encoding="utf-8"))
    p.write_text(p.read_text(encoding="utf-8").replace("## Analysis", "## Разбор"), encoding="utf-8")
    r = run_validate(d, "deep")
    assert any("source card(s) not in the run language en" in w and p.name in w for w in r.warnings)


@pytest.mark.parametrize("text,key,langs", [
    ("Ответ (TL;DR)", "answer", ["ru"]),
    ("Adversarial review", "adversarial_review", ["ru", "en"]),
    ("Don't", "do", []),
    ("Don't", "dont", ["en"]),
    ("Open Questions", "open_questions", ["ru", "en"]),
])
def test_heading_langs(text, key, langs):
    assert i18n.heading_langs(text, key) == langs


@pytest.mark.parametrize("line", ["lang: zh", "lang：zh", "- **lang：** zh"])
def test_declared_lang_accepts_full_width_colon(line):
    assert i18n.declared_lang(line) == "zh"


def test_zh_run_declared_with_full_width_colon_still_fails_english_heading(tmp_path):
    d = localized_run(tmp_path, "zh")
    plan = d / "plan.md"
    plan.write_text(plan.read_text(encoding="utf-8").replace("lang: zh", "lang：zh").replace("### 原始请求", "### Request verbatim"),
                    encoding="utf-8")
    assert any("«Request verbatim» is en" in e for e in run_validate(d, "deep").errors)
