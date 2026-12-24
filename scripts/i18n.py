#!/usr/bin/env python3
"""Run languages: the headings, labels and words the gates recognise in ru, en and zh.

A run is written in the language of the user's request (`lang:` in plan.md §0).
The instructions are English; the artifacts a person reads (technical report,
memo.md, readout.md, the HTML/PDF) are in the run language. Every script that
looks for a heading or a word in those artifacts takes it from this module, so a
new language is one column here plus tests, and no gate keeps a private list.

`references/languages.md` shows the same tables to the model; tests check that
every canonical heading below appears there.
"""

from __future__ import annotations

import re
from pathlib import Path

LANGS = ("ru", "en", "zh")
DEFAULT_LANG = "en"

# WHY: the first form per language is what the model writes; later forms stay
# accepted because runs made before this table used them.
HEADINGS: dict[str, dict[str, list[str]]] = {
    "request_verbatim": {"ru": ["Запрос дословно"], "en": ["Request verbatim"], "zh": ["原始请求"]},
    "answer": {"ru": ["Ответ"], "en": ["Answer", "TL;DR"], "zh": ["回答", "结论"]},
    "recommendation": {"ru": ["Рекомендация", "Рекомендации"], "en": ["Recommendation"], "zh": ["推荐"]},
    "adversarial_review": {
        "ru": ["Adversarial review", "Ремедиация"],
        "en": ["Adversarial review", "Remediation", "Red team"],
        "zh": ["对抗审查", "整改"],
    },
    "source_card": {"ru": ["Разбор"], "en": ["Analysis"], "zh": ["分析"]},
    "not_opened": {"ru": ["Не открылось:"], "en": ["Not opened:"], "zh": ["未能打开："]},
    "found": {"ru": ["Что нашлось"], "en": ["What was found"], "zh": ["找到了什么"]},
    "do": {"ru": ["Делать"], "en": ["Do"], "zh": ["应做"]},
    "dont": {"ru": ["Не делать"], "en": ["Don't"], "zh": ["不应做"]},
    "what_changes_decision": {
        "ru": ["Что поменяет решение"],
        "en": ["What would change the decision"],
        "zh": ["什么会改变决策"],
    },
    "unknowns": {"ru": ["Чего не знаем"], "en": ["What we don't know"], "zh": ["尚不清楚的"]},
    "against": {"ru": ["Что говорит против"], "en": ["What argues against"], "zh": ["反方论据"]},
    "glossary": {"ru": ["Словарь"], "en": ["Glossary"], "zh": ["术语表"]},
    "options": {"ru": ["Варианты"], "en": ["Options"], "zh": ["选项"]},
    "map": {"ru": ["Карта"], "en": ["Map"], "zh": ["格局图"]},
    "white_space": {"ru": ["Где пусто"], "en": ["White space"], "zh": ["空白地带"]},
    "what_is_changing": {"ru": ["Что меняется"], "en": ["What is changing"], "zh": ["正在发生的变化"]},
    "args_for": {"ru": ["Доводы за"], "en": ["Arguments for"], "zh": ["支持论据"]},
    "args_against": {"ru": ["Доводы против"], "en": ["Arguments against"], "zh": ["反对论据"]},
    "what_changes_verdict": {
        "ru": ["Что изменило бы вердикт"],
        "en": ["What would change the verdict"],
        "zh": ["什么会改变结论"],
    },
    "how_it_works": {"ru": ["Как устроено"], "en": ["How it works"], "zh": ["工作原理"]},
    "common_confusions": {"ru": ["Где обычно путают"], "en": ["Common confusions"], "zh": ["常见误解"]},
    "questions": {"ru": ["Вопросы"], "en": ["Questions"], "zh": ["问题"]},
    "findings": {"ru": ["Находки"], "en": ["Findings"], "zh": ["发现"]},
    "open_questions": {"ru": ["Открытые вопросы", "Open Questions"], "en": ["Open Questions"], "zh": ["开放问题"]},
}

WORDS: dict[str, dict[str, str]] = {
    "confidence": {"ru": r"уверенность", "en": r"confidence", "zh": r"置信度"},
    "hypothesis": {"ru": r"гипотез", "en": r"hypothes", "zh": r"假设"},
    "verdict": {"ru": r"вердикт", "en": r"verdict", "zh": r"判定"},
    "area": {"ru": r"област|сфер|направлен", "en": r"area", "zh": r"领域"},
    "status": {"ru": r"статус", "en": r"status", "zh": r"状态"},
    "nothing_found": {
        "ru": r"(?:искали[,;]?\s*)?(?:ничего\s+)?не (?:нашл|найден)|пусто",
        "en": r"(?:searched[,;]?\s*)?(?:nothing|not) found|empty",
        "zh": r"(?:(?:已搜索|搜索过)[，,；;]?\s*)?(?:未找到|没有找到|未发现)",
    },
    "default_pick": {
        "ru": r"по умолчанию|берите|выбирайте|начинать стоит|начните с|рекомендуем",
        "en": r"by default|go with|pick|choose|start with|we recommend",
        "zh": r"默认|首选|直接选|直接用|建议从|我们推荐",
    },
    "negated_default": {
        "ru": r"\bне\b[^.]*по умолчанию",
        "en": r"\bnot\b[^.]*by default",
        "zh": r"不[^。]*默认",
    },
    "condition": {"ru": r"\bесли\b", "en": r"\b(?:if|unless|when)\b", "zh": r"如果|若|假如|除非|一旦"},
    "budget_reason": {
        "ru": r"бюджет|деньг|дорог",
        "en": r"budget|money|expensive|cost",
        "zh": r"预算|费用|成本|太贵",
    },
    "appendix": {
        "ru": r"приоритет над текстом|заменяется на|поправки ниже|см\. ремедиац",
        "en": r"takes precedence over the text|is replaced by|corrections below|see remediation",
        "zh": r"以下更正为准|替换为|更正见下|见整改",
    },
}

CARD_LABELS: dict[str, dict[str, str]] = {
    "option": {"ru": "Вариант", "en": "Option", "zh": "选项"},
    "player": {"ru": "Игрок", "en": "Player", "zh": "参与者"},
    "for": {"ru": "За", "en": "For", "zh": "支持"},
    "against": {"ru": "Против", "en": "Against", "zh": "反对"},
    "question": {"ru": "Вопрос", "en": "Question", "zh": "问题"},
    "finding": {"ru": "Находка", "en": "Finding", "zh": "发现"},
}

_CJK = re.compile(r"[㐀-䶿一-鿿豈-﫿]")
_CYR = re.compile(r"[А-Яа-яЁё]")
_LAT = re.compile(r"[A-Za-z]")
_NOISE = re.compile(r"`[^`\n]*`|```.*?```|https?://\S+|\[s\d{2,3}\]|\{[^}\n]*\}", re.S)
# WHY: a plan written in Chinese gets a full-width colon, and an unread `lang：zh` turned
# the run-language heading gates off without a word.
_LANG_FIELD = re.compile(r"^\s*(?:[-*]\s*)?\**lang\**\s*[:：]\s*\**\s*([a-z]{2})\b", re.I | re.M)


def detect_lang(text: str) -> str:
    """Language of a text by script: Han characters, Cyrillic or Latin letters.

    A Han character carries about a word, a letter about a fifth of one, so Han
    counts five times. Code, URLs and [sNN] references are left out first: they
    are Latin in every run and would pull a Russian or Chinese text to English.
    """
    text = _NOISE.sub(" ", text)
    cjk, cyr, lat = len(_CJK.findall(text)), len(_CYR.findall(text)), len(_LAT.findall(text))
    if not cjk and not cyr and not lat:
        return DEFAULT_LANG
    scores = {"zh": cjk * 5, "ru": cyr, "en": lat}
    return max(scores, key=lambda k: scores[k])


def declared_lang(text: str) -> str | None:
    """`lang: xx` written in a file (plan.md §0 or readout.md frontmatter)."""
    m = _LANG_FIELD.search(text)
    if m and m.group(1).lower() in LANGS:
        return m.group(1).lower()
    return None


def run_lang(run_dir: Path, *fallback_texts: str) -> str:
    """Run language: `lang:` in plan.md, else detected from the given texts, else plan.md."""
    plan = run_dir / "plan.md"
    plan_text = plan.read_text(encoding="utf-8") if plan.is_file() else ""
    for text in (plan_text, *fallback_texts):
        found = declared_lang(text)
        if found:
            return found
    for text in fallback_texts:
        if text.strip():
            return detect_lang(text)
    m = re.search(r"^#{2,4}\s*(?:" + "|".join(map(re.escape, all_forms("request_verbatim"))) + r")\s*$"
                  r"(.*?)(?=^#)", plan_text, re.M | re.S)
    return detect_lang(m.group(1) if m else plan_text)


def plan_lang(run_dir: Path) -> str | None:
    """`lang:` in plan.md, or None for a run made before the field existed.

    The heading gates hold a run to its language only when it is declared: a guess
    from the text cannot tell a misplaced heading from the run's own.
    """
    plan = run_dir / "plan.md"
    return declared_lang(plan.read_text(encoding="utf-8")) if plan.is_file() else None


NO_LANG_WARNING = (
    "plan.md has no `lang:` line — headings are accepted in any language; "
    "add `lang: ru|en|zh` to plan.md §0 (references/languages.md)"
)


def all_forms(key: str, langs: tuple[str, ...] = LANGS) -> list[str]:
    """Every accepted form of a heading or marker in `langs`, all languages by default."""
    return [form for lang in langs for form in HEADINGS[key][lang]]


def heading(key: str, lang: str) -> str:
    """The form the model writes in `lang`."""
    return HEADINGS[key][lang if lang in LANGS else DEFAULT_LANG][0]


def heading_re(key: str, levels: str = "2,4") -> re.Pattern[str]:
    """A markdown heading line holding any accepted form of `key`, in any language."""
    alts = "|".join(map(re.escape, all_forms(key)))
    return re.compile(rf"^#{{{levels}}}\s*(?:{alts})\s*$", re.MULTILINE | re.IGNORECASE)


def heading_langs(text: str, key: str) -> list[str]:
    """Languages whose form of heading `key` starts `text`.

    A Latin form must end at a word boundary: «Do» is not the start of «Don't».
    """
    low = text.strip().casefold()
    found = []
    for lang in LANGS:
        for form in map(str.casefold, HEADINGS[key][lang]):
            if not low.startswith(form):
                continue
            if form[-1].isascii() and form[-1].isalpha() and low[len(form) :][:1].isalnum():
                continue
            found.append(lang)
            break
    return found


def wrong_lang(text: str, key: str, lang: str) -> str | None:
    """Why heading `text` is not heading `key` in run language `lang`; None when it is.

    None also when `text` is no form of `key` at all: a missing heading is the gate's own error.
    """
    found = heading_langs(text, key)
    if not found or lang in found:
        return None
    return (
        f"heading «{text.strip()}» is {'/'.join(found)}, the run language is {lang} "
        f"(plan.md `lang:`) — write «{heading(key, lang)}» (references/languages.md)"
    )


def starts_with_any(text: str, key: str) -> bool:
    """`text` (a heading, casefolded or not) starts with any accepted form of `key`."""
    low = text.strip().casefold()
    return any(low.startswith(form.casefold()) for form in all_forms(key))


def words_re(key: str, flags: int = re.IGNORECASE) -> re.Pattern[str]:
    """Any language's alternation for `key` as one regex."""
    return re.compile("|".join(f"(?:{WORDS[key][lang]})" for lang in LANGS), flags)


def contains_marker(text: str, key: str, langs: tuple[str, ...] = LANGS) -> bool:
    """A line marker such as «Не открылось:» in `langs`; ASCII and full-width colon alike."""
    norm = text.replace("：", ":")
    return any(form.replace("：", ":") in norm for form in all_forms(key, langs))


# WHY: Chinese puts no space after 。！？, so CJK punctuation ends a sentence by itself.
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|(?<=[。！？；])\s*|\n")


def split_sentences(text: str) -> list[str]:
    return [s for s in _SENTENCE_SPLIT.split(text) if s.strip()]
