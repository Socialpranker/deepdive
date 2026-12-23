#!/usr/bin/env python3
"""The look of the human page: the cover, the sections, the cards, the tables.

`build_readout.py` checks the text and turns it into plain HTML, this module only arranges it.
DOCX has no layout, so it is built from the same plain HTML without this step.
"""

from __future__ import annotations

import base64
import html
import json
import re
from itertools import groupby
from pathlib import Path

import i18n
import report_charts

ASSETS = Path(__file__).resolve().parents[1] / "assets"
FONTS = (
    ("Fira Sans Extra Condensed", 800, "fira-sans-extra-condensed-800.woff2"),
    ("Fira Sans Extra Condensed", 900, "fira-sans-extra-condensed-900.woff2"),
    ("Golos Text", 400, "golos-text-400.woff2"),
    ("Golos Text", 600, "golos-text-600.woff2"),
)
# WHY: the first is the surface under large ink text, the second is the same hue as a mark on the grey page,
# darkened until it passes 3:1 there.
COLORS = {
    "orange": ("#F75E33", "#EC5A31"),
    "green": ("#00A661", "#009E5C"),
    "blue": ("#0F94FA", "#0E8DEF"),
    "pink": ("#F55884", "#EA547E"),
}
DEFAULT_COLOR = "orange"

TEXT: dict[str, dict] = {
    "ru": {
        "signs": {"solid": ["да", "есть"], "half": ["частично"], "ring": ["нет"], "dashed": ["не указано", "неизвестно"]},
        "hint": "Имя видно, если навести курсор на точку.",
        "sources": "источников в исследовании: {n}",
        "cover_from": "Источник чисел на обложке: ",
        "cover_numbers": "Числа на обложке: ",
        "asked": "Вопрос, как его задали",
    },
    "en": {
        "signs": {"solid": ["yes"], "half": ["partly", "partial"], "ring": ["no"], "dashed": ["not stated", "unknown"]},
        "hint": "Hover over a dot to see the name.",
        "sources": "{n} sources in the study",
        "cover_from": "Source of the cover numbers: ",
        "cover_numbers": "Cover numbers: ",
        "asked": "The question, as it was asked",
    },
    "zh": {
        "signs": {"solid": ["是", "有"], "half": ["部分"], "ring": ["否", "无"], "dashed": ["未说明", "未知"]},
        "hint": "将鼠标移到圆点上可查看名称。",
        "sources": "研究共参考 {n} 个来源",
        "cover_from": "封面数字来源：",
        "cover_numbers": "封面数字：",
        "asked": "原始问题",
    },
}
SIGN = {word: mark for t in TEXT.values() for mark, words in t["signs"].items() for word in words}
SIGN_CLASS = ' class="sign"'

KEYS = (
    "answer", "found", "do", "dont", "what_changes_decision", "unknowns", "args_for", "args_against", "against",
    "glossary", "options", "map", "white_space", "what_is_changing", "what_changes_verdict", "how_it_works",
    "common_confusions", "questions", "findings", "open_questions",
)
TWINS = {"do": "dont", "args_for": "args_against"}
SHELVES = ("options", "map", "how_it_works", "questions", "findings")
ROWS = ("unknowns", "open_questions", "what_changes_decision", "what_changes_verdict", "common_confusions", "glossary")
LONGEST_LEAD, LONGEST_SMALL_LEAD = 220, 330
FEWEST_SIGNS, MOST_SIGNS, LONGEST_SIGN = 3, 8, 32
SHORT_TITLE = 45

CJK = re.compile(r"[　-〿㐀-䶿一-鿿豈-﫿＀-￯]")
TAG = re.compile(r"<(/?)([a-zA-Z][\w-]*)[^>]*?(/?)>")
VOID = {"br", "hr", "img", "col", "wbr", "input"}
SHORT_WORD = re.compile(r"(?<![\w&;’'-])([^\W\d_]{1,2}) (?=\S|\Z)")
UNBROKEN = re.compile(r"\d+(?:[.,]\d+)?–\d+(?:[.,]\d+)?|(?<![\w.-])[A-Za-z0-9][A-Za-z0-9.+]*(?:-[A-Za-z0-9.+]+)+(?![\w-])")
LONGEST_UNBROKEN = 18
SENTENCE_END = re.compile(
    r'[.!?…]["»”)]*(?:\s*<sup class="refs">.*?</sup>)?(?=\s+(?:<[^>]+>)*["«“(]?[A-ZА-ЯЁ0-9])|[。！？](?:<sup class="refs">.*?</sup>)?',
    re.S,
)
ABBREVIATIONS = {"напр", "рис", "стр", "тыс", "млн", "млрд", "руб", "vs", "etc", "approx", "inc", "ltd", "dr", "fig"}
CARD = re.compile(r'<article class="card([^"]*)" id="([^"]*)">(.*)</article>', re.S)


def plain(markup: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r'<sup class="refs">.*?</sup>', "", markup, flags=re.S))).strip()


def width(text: str) -> float:
    return sum(2.2 if CJK.match(c) else 1 for c in text)


def bind(markup: str) -> str:
    parts = re.split(r"(<[^>]+>)", markup)
    parts[::2] = [SHORT_WORD.sub("\\1\u00a0", p) for p in parts[::2]]
    return "".join(parts)


def keep_together(markup: str) -> str:
    parts = re.split(r"(<[^>]+>)", markup)
    parts[::2] = [
        UNBROKEN.sub(lambda m: f'<span class="nb">{m[0]}</span>' if len(m[0]) <= LONGEST_UNBROKEN else m[0], p) for p in parts[::2]
    ]
    return "".join(parts)


def blocks(body: str) -> list[str]:
    out, depth, start = [], 0, 0
    for m in TAG.finditer(body):
        if m[3] or m[2].lower() in VOID:
            continue
        depth += -1 if m[1] else 1
        if depth == 0:
            out.append(body[start : m.end()].strip())
            start = m.end()
    tail = body[start:].strip()
    return out + ([tail] if tail else [])


def tag_of(block: str) -> str:
    m = re.match(r"<([a-z][a-z0-9]*)", block)
    return m[1] if m else ""


def inside(block: str) -> str:
    return re.sub(r"^<[^>]+>|</[^>]+>$", "", block)


def is_wide(block: str) -> bool:
    return tag_of(block) in ("figure", "div")


def has_wide(markup: str) -> bool:
    return "<figure" in markup or '<div class="table' in markup


def longest_unit(text: str) -> float:
    units = re.split(r"[ -]+", CJK.sub(" ", bind(text)))
    return max((width(u) * (0.88 if "\u00a0" in u else 1) for u in units), default=1)


def heading(tag: str, markup: str) -> str:
    size = width(plain(markup))
    size_class = "a" if size <= 70 else "b" if size <= 110 else "c"
    return f'<{tag} class="{size_class}" style="--word:{longest_unit(plain(markup)):.0f}">{bind(markup)}</{tag}>'


def first_sentence(markup: str) -> tuple[str, str]:
    for m in SENTENCE_END.finditer(markup):
        lead = markup[: m.end()]
        if any(len(re.findall(rf"<{t}[\s>]", lead)) != lead.count(f"</{t}>") for t in ("strong", "em", "b", "a", "code")):
            continue
        last = re.search(r"([^\W\d_]+)\.$", plain(lead))
        if last and (len(last[1]) <= 2 or last[1].lower() in ABBREVIATIONS):
            continue
        return lead.strip(), markup[m.end() :].strip()
    return markup.strip(), ""


def wrapped(parts: list[str], cls: str) -> str:
    out = []
    for wide, run in groupby(parts, key=is_wide):
        run = list(run)
        columns = f' style="--n:{min(len(run), 3)}"' if cls == "notes" else ""
        out += run if wide else [f'<div class="{cls}"{columns}>{"".join(run)}</div>']
    return "".join(out)


def confidence_dots(markup: str) -> str:
    on, off = '<i class="on"></i>', "<i></i>"
    dots = {"high": on * 3, "medium": on * 2 + off, "low": on + off * 2, "contested": on + off}
    return re.sub(r'(<span class="conf (\w+)">)', lambda m: m[1] + dots.get(m[2], ""), markup)


def lay_card(block: str) -> str:
    cls, anchor, inner = CARD.fullmatch(block).groups()
    parts = blocks(inner)
    meta = parts.pop(0) if parts[0].startswith('<div class="card-meta"') else ""
    return lay_step(parts, cls, f' id="{anchor}"', confidence_dots(meta))


def lay_step(parts: list[str], cls: str = "", anchor: str = "", meta: str = "") -> str:
    title, *parts = parts
    split = next((k for k, b in enumerate(parts) if is_wide(b)), len(parts))
    drawn = " drawn" if parts[split:] else ""
    brief = " brief" if width(plain(title)) <= SHORT_TITLE else ""
    say = "".join(parts[:split]) + meta
    return (
        f'<article class="card{cls}{drawn}{brief}"{anchor}><div class="top">{heading(tag_of(title), inside(title))}'
        f'<div class="say">{say}</div></div>{wrapped(parts[split:], "say")}</article>'
    )


def lay_steps(parts: list[str]) -> str:
    starts = [k for k, b in enumerate(parts) if tag_of(b) == "h3"]
    steps = [lay_step(parts[a:b]) for a, b in zip(starts, [*starts[1:], len(parts)])]
    return wrapped(parts[: starts[0]], "notes") + f'<div class="cards one">{"".join(steps)}</div>'


def lay_cards(parts: list[str], cls: str) -> str:
    out = []
    for is_card, run in groupby(parts, key=lambda b: tag_of(b) == "article"):
        run = list(run)
        if is_card:
            laid = "".join(map(lay_card, run))
            cols = 1 if has_wide(laid) else {1: 1, 2: 2, 4: 2}.get(len(run), 3)
            one = " one" if cols == 1 else ""
            out.append(f'<div class="cards{one}" style="--cols:{cols}">{laid}</div>')
        else:
            out.append(wrapped(run, cls))
    return "".join(out)


def lay_map(parts: list[str]) -> str:
    out, group = [], []
    for block in parts + ["<h3></h3>"]:
        if tag_of(block) == "h3" and group:
            titled = tag_of(group[0]) == "h3"
            body = lay_cards(group[titled:], "notes")
            out.append(f'<div class="group">{group[0] if titled else ""}{body}</div>')
            group = []
        group.append(block)
    return "".join(out)


def items_of(parts: list[str]) -> list[str] | None:
    if not parts or any(tag_of(b) not in ("ul", "ol") for b in parts):
        return None
    items = [inside(li) for ul in parts for li in blocks(inside(ul))]
    return [re.sub(r"^<p>(.*?)</p>", r"\1 ", i, count=1, flags=re.S).strip() for i in items]


def lay_row(item: str, mark: str, term: bool) -> str:
    strong = re.match(r"<strong>(.*?)</strong>[\s.:：—–-]*", item, re.S)
    if strong and (term or len(plain(strong[1])) >= 12):
        title, rest = strong[1].rstrip(" .:："), item[strong.end() :]
        rest = rest[:1].upper() + rest[1:] if term else rest
    else:
        title, rest = first_sentence(item)
        title = re.sub(r"[.。]((?:<sup class=\"refs\">.*?</sup>)?)$", r"\1", title)
    bullet = report_charts.bullet(mark) if mark else ""
    return f'<li>{bullet}{heading("h3", title)}{f"<div>{rest}</div>" if rest else ""}</li>'


def lay_acts(items: list[str], mark: str) -> str:
    return f'<ul class="acts">{"".join(f"<li>{report_charts.bullet(mark)}<div>{i}</div></li>" for i in items)}</ul>'


def is_confidence(block: str) -> bool:
    return bool(i18n.words_re("confidence").match(plain(block)))


def lay_answer(parts: list[str], about: list[str]) -> str:
    sure = [b for b in parts if is_confidence(b)]
    text = [b for b in parts if b not in sure]
    if text and tag_of(text[0]) == "p":
        lead, rest = first_sentence(inside(text[0]))
        lead = re.sub(r'((?:<sup class="refs">.*?</sup>)+)([.!?…。！？])$', r"\2\1", lead)
        size = width(plain(lead))
        if size <= LONGEST_SMALL_LEAD:
            small = " long" if size > LONGEST_LEAD else ""
            text[:1] = [f'<p class="lead{small}">{bind(lead)}</p>'] + ([f"<p>{rest}</p>"] if rest else [])
    split = next((k for k, b in enumerate(text) if is_wide(b)), len(text))
    side = "".join(about[:1] + sure + about[1:])
    return (
        f'<div class="top"><div class="say">{"".join(text[:split])}</div><div class="about">{side}</div></div>'
        + wrapped(text[split:], "say")
    )


def lay_section(key: str, title: str, parts: list[str], about: list[str]) -> str:
    h2 = f"<h2>{bind(title)}</h2>"
    kind = (f"s s-{key}" if key else "s") + (" shelf" if key in SHELVES else "")
    items = items_of(parts)
    if key == "answer":
        h2, body = f'<h2 class="vh">{title}</h2>', lay_answer(parts, about)
    elif key in ("do", "dont") and items:
        body = lay_acts(items, "solid" if key == "do" else "ring")
    elif key in ROWS and items:
        mark = "dashed" if key in ("unknowns", "open_questions") else ""
        rows = "".join(lay_row(i, mark, key == "glossary") for i in items)
        body = f'<ul class="rows{" terms" if key == "glossary" else ""}">{rows}</ul>'
    elif key == "map":
        body = lay_map(parts)
    elif any(tag_of(b) == "article" for b in parts):
        body = lay_cards(parts, "notes")
    elif key == "how_it_works" and any(tag_of(b) == "h3" for b in parts):
        body = lay_steps(parts)
    elif key == "found":
        body = wrapped(parts, "notes")
    else:
        kind, body = f"{kind} free", wrapped(parts, "say")
    return f'<section class="{kind}">{h2}{body}</section>'


def sign_of(cell: str) -> str:
    return SIGN.get(plain(cell).lower().rstrip(".。"), "")


def sign_cell(cell: str) -> str:
    refs = "".join(re.findall(r'<sup class="refs">.*?</sup>', cell, re.S))
    return f'<div>{report_charts.bullet(sign_of(cell))}<span class="vh">{html.escape(plain(cell))}</span>{refs}</div>'


def lay_table(m: re.Match) -> str:
    rows = [re.findall(r"<t[hd]([^>]*)>(.*?)</t[hd]>", r, re.S) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", m[0], re.S)]
    head = rows.pop(0) if "<thead" in m[0] else []
    if not rows:
        return m[0]
    columns = max(map(len, rows))
    signs = {k for k in range(1, columns) if len(rows) > 1 and all(len(r) > k and sign_of(r[k][1]) for r in rows)}
    answered = [not signs and len(r) > 2 and all(sign_of(c) for _, c in r[1:]) for r in rows]

    top = "".join(f'<th scope="col"{a}{SIGN_CLASS if k in signs else ""}>{bind(c)}</th>' for k, (a, c) in enumerate(head))
    body, used = [], {}
    for row, whole_row in zip(rows, answered):
        cells = [f'<th scope="row">{row[0][1]}</th>']
        for k, (attrs, cell) in enumerate(row[1:], start=1):
            label = html.escape(plain(head[k][1]), quote=True) if k < len(head) else ""
            if k in signs or whole_row:
                used[plain(cell).lower().rstrip(".。")] = True
                cells.append(f'<td data-label="{label}"{attrs}{SIGN_CLASS}>{sign_cell(cell)}</td>')
            else:
                cells.append(f'<td data-label="{label}"{attrs}><div>{cell}</div></td>')
        body.append(f"<tr>{''.join(cells)}</tr>")
    order = sorted(used, key=lambda w: report_charts.MARKS.index(SIGN[w]))
    legend = "".join(f"<span>{report_charts.bullet(SIGN[w])}{html.escape(w)}</span>" for w in order)
    legend = f'<p class="legend" aria-hidden="true">{legend}</p>' if legend else ""
    thead = f"<thead><tr>{top}</tr></thead>" if head else ""
    names = [plain(head[k][1]) for k in signs] if head else []
    fits = FEWEST_SIGNS <= len(names) <= MOST_SIGNS and max(map(width, names)) <= LONGEST_SIGN
    kind = f' matrix" style="--signs:{len(signs)}' if fits else ""
    return f'<div class="table{kind}"><table>{thead}<tbody>{"".join(body)}</tbody></table>{legend}</div>'


def with_band(body: str) -> str:
    figures = list(re.finditer(r'<figure class="fig f-(\w+)"[^>]*>.*?<div class="face', body, re.S))
    if not figures:
        return body
    chosen = next((f for f in figures if f[1] == "wall"), figures[-1])
    return body[: chosen.end()] + " band" + body[chosen.end() :]


def layout(body: str, about: list[str]) -> str:
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    body = with_band(re.sub(r"<table.*?</table>", lay_table, keep_together(body), flags=re.S))
    intro, *parts = re.split(r"(?=<h2[\s>])", body)
    out, twin = [], ""
    if intro.strip():
        out.append(f'<section class="s"><div class="say">{intro}</div></section>')
    laid = []
    for part in parts:
        h2, *rest = blocks(part)
        title = inside(h2)
        typed = plain(title).replace("’", "'")
        key = next((k for k in KEYS if i18n.heading_langs(typed, k)), "")
        laid.append((key, lay_section(key, title, rest, about)))
    for k, (key, section) in enumerate(laid):
        follows, beside = laid[k + 1] if k + 1 < len(laid) else ("", "")
        if TWINS.get(key) and TWINS[key] == follows and not has_wide(section + beside):
            twin = section
        elif twin:
            out.append(f'<div class="twin">{twin}{section}</div>')
            twin = ""
        else:
            out.append(section)
    return "\n".join(out)


def cover(title: str, fig: dict | None, nums: dict[str, dict], page: report_charts.Page) -> str:
    size = width(title)
    one, two = (18, 36) if fig is None else (30, 64)
    lines = 1 if size <= one else 2 if size <= two else 3
    longest = longest_unit(title)
    chars = size if lines == 1 else max(longest, size / lines * 1.2)
    kind = ["", " two", " three"][lines - 1]
    style = f'style="--chars:{chars:.1f};--word:{max(longest, 5):.0f}"'
    text = keep_together(bind(html.escape(title)))
    if fig is None:
        return f'<header class="cover plain{kind}"><div class="in"><h1 {style}>{text}</h1></div></header>'
    rows = report_charts.resolve(fig, nums)
    number, key, form = report_charts.count_parts(rows, page, report_charts.COVER)
    said = html.escape(f"{report_charts.phrase(rows[0], page.lang)} {rows[0]['label']}".strip())
    goes_on = f'<p class="of" style="--word:{max(longest_unit(rows[0]["label"]), 5):.0f}" aria-hidden="true">{report_charts.words(rows[0])}</p>'
    return (
        f'<header class="cover{kind}"><div class="in"><h1 {style}>{text} <span class="vh">{said}</span></h1>'
        f'<div class="count {form}"><div aria-hidden="true">{number}</div><div class="tell">{goes_on}{key}</div></div></div></header>'
    )


def about_lines(
    meta: dict, title: str, sources: int, fig: dict | None, nums: dict[str, dict], page: report_charts.Page, has_names: bool
) -> list[str]:
    words = TEXT[page.lang]
    when = report_charts.human_date(meta.get("date") or "", page.lang)
    comma = "，" if page.lang == "zh" else ", "
    by = comma.join(x for x in (when, words["sources"].format(n=sources) if sources else "") if x)
    out = [f"<p><strong>{html.escape(title)}</strong></p>" if fig else ""]
    out.append(f'<p class="by">{html.escape(by)}</p>' if by else "")
    if fig:
        origin = report_charts.provenance(report_charts.resolve(fig, nums), page)
        listed = origin.removeprefix(page.say("source"))
        line = words["cover_from"] + listed if listed != origin else words["cover_numbers"] + origin[:1].lower() + origin[1:]
        out.append(f'<p class="by">{html.escape(line)}</p>' if origin else "")
    out.append(f'<p class="hint">{words["hint"]}</p>' if has_names else "")
    return out


def asked(question: str, lang: str) -> str:
    return f'<p class="asked"><b>{TEXT[lang]["asked"]}</b><br>{html.escape(question)}</p>' if question else ""


def who_is_who(page_html: str, objects: dict[str, list[str]]) -> str:
    used = dict.fromkeys(re.findall(r'data-i="([^"]+)"', page_html))
    if not used:
        return ""
    data = json.dumps({html.unescape(i): objects[html.unescape(i)] for i in used}, ensure_ascii=False, separators=(",", ":"))
    return '<script type="application/json" id="who">' + data.replace("<", "\\u003c") + "</script>"


def script() -> str:
    return f'<script>{(ASSETS / "readout.js").read_text(encoding="utf-8")}</script>'


def css(color: str) -> str:
    faces = "".join(
        f'@font-face{{font-family:"{family}";font-weight:{weight};font-display:swap;'
        f'src:url(data:font/woff2;base64,{base64.b64encode((ASSETS / "fonts" / name).read_bytes()).decode()}) format("woff2")}}'
        for family, weight, name in FONTS
    )
    theme = "".join((ASSETS / name).read_text(encoding="utf-8") for name in ("readout.css", "figures.css"))
    surface, mark = COLORS.get(color, COLORS[DEFAULT_COLOR])
    return f"{faces}\n{theme}\n:root{{--surface:{surface};--mark:{mark}}}"
