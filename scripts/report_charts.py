#!/usr/bin/env python3
"""Figures of a report, drawn from `numbers.csv` and `figures.csv`.

The guarantee: a number that is not in `numbers.csv` cannot be drawn. A figure names
`num_id`s, values and provenance come from the ledger, an unknown id fails the build.

Forms, by the job the data does:
    count    a whole and its parts, every object is a dot; also the cover of the page
    fields   which share of the same objects has each feature
    groups   the same objects sorted into piles
    flow     objects going from one state to another, one line each
    columns  how many per period
    wall     sizes that differ ten times and more
    share    percentages out of a hundred
    bar      amounts by category, close in size
    dot      one measure across objects, a missing value stays visible
    slope    one measure at two moments
    line     one measure over time, three points and more

A figure is HTML with small SVGs for the marks. Labels stay HTML, so they wrap on a phone,
in the narrow column of the technical report and in print.
"""

from __future__ import annotations

import csv
import html
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

import dot_digits
import found_objects

COVER = "cover"
EMPTY = {"", "-", "—", "unknown", "n/a"}
MARKS = ("solid", "lit", "half", "ring", "dashed", "off")
DEFAULT_MARKS = ("solid", "ring", "dashed")
WITH_A_WHOLE = ("count", "fields")
QUARTER_OR_HALF = re.compile(r"(\d{4})-(?:Q([1-4])|H([12]))")
PERIOD = re.compile(r"(\d{4}(?:-\d\d)?)(?:\.\.|/|–|-(?=\d{4}))(\d{4}(?:-\d\d)?)")
ENDED = re.compile(r"[.!?…:。！？：](?:[\"»”)]|&quot;)*$")
MOST_NAMED = dot_digits.SMALLEST - 1
# WHY: advance widths of the headline font in em, measured in assets/fonts. Digits run from .41 to .53.
EMS = {"%": 0.76, ",": 0.22, ".": 0.23, " ": 0.17, "\u00a0": 0.17}
MOST_DOTS = dot_digits.LARGEST
SOURCES_SHOWN = 6
# WHY: in em of ems(). On a 390 px screen three cells are 106 px wide each and two are 167 px. The text is 15 px,
# on the color band 27 px, because small text on it is hard to read.
WORD_ON_PHONE = {3: 6.1, 2: 9.6}
WORD_IN_BAND = 6.2
# WHY: on paper the color band is 620 px wide and its text is 14 pt. Few columns make it taller than half a sheet.
WORD_IN_PRINTED_BAND = {5: 5.5, 4: 7.2, 3: 10, 2: 15.7}
WORD_IN_ROW = 28
CIRCLE = 1.6
LONGEST_ON_A_LINE = 7

LABELS: dict[str, dict[str, str]] = {
    "ru": {
        "source": "Источник: ",
        "many_sources": "из {n} источник{ending}",
        "as_of": "данные на {span}",
        "undated": "часть без даты",
        "span": "данные за {span}",
        "years": "{first}–{last} годы",
        "year": "{year} год",
        "derived": "наш подсчет",
        "no_data": "нет данных",
        "of_them": "из них",
        "rest": "остальные",
        "each_of": "Каждая точка это один объект из {n}.",
        "each": "Каждая точка это один объект.",
        "worth": "Одна точка это {n}.",
        "less": "меньше одной точки",
        "points": "{n} п. п.",
        "quarter": "{n}-й квартал {year}",
        "half1": "первое полугодие {year}",
        "half2": "второе полугодие {year}",
        "same": "Цветом выделены те же {n}, что и на обложке.",
    },
    "en": {
        "source": "Source: ",
        "many_sources": "{n} sources",
        "as_of": "data as of {span}",
        "undated": "some undated",
        "span": "data for {span}",
        "years": "{first}–{last}",
        "year": "{year}",
        "derived": "our count",
        "no_data": "no data",
        "of_them": "of them",
        "rest": "the rest",
        "each_of": "Each dot is one object out of {n}.",
        "each": "Each dot is one object.",
        "worth": "One dot is {n}.",
        "less": "less than one dot",
        "points": "{n} pp",
        "quarter": "Q{n} {year}",
        "half1": "first half of {year}",
        "half2": "second half of {year}",
        "same": "The same {n} as on the cover are in color.",
    },
    "zh": {
        "source": "来源：",
        "many_sources": "{n} 个来源",
        "as_of": "数据截至 {span}",
        "undated": "部分未注明日期",
        "span": "数据覆盖 {span}",
        "years": "{first}–{last} 年",
        "year": "{year} 年",
        "derived": "我们的统计",
        "no_data": "无数据",
        "of_them": "其中",
        "rest": "其余",
        "each_of": "每个点代表 {n} 个对象中的一个。",
        "each": "每个点代表一个对象。",
        "worth": "每个点代表 {n}。",
        "less": "不足一个点",
        "points": "{n} 个百分点",
        "quarter": "{year}年第{n}季度",
        "half1": "{year}年上半年",
        "half2": "{year}年下半年",
        "same": "彩色的点与封面上的 {n} 个相同。",
    },
}

MONTHS = {
    "ru": "январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь".split(),
    "en": "January February March April May June July August September October November December".split(),
}


class FigureError(Exception):
    pass


@dataclass(frozen=True)
class Page:
    lang: str = "ru"
    human: bool = False
    names: dict[str, str] = field(default_factory=dict)
    accent: frozenset[str] = frozenset()

    def say(self, key: str, **values) -> str:
        return LABELS[self.lang][key].format(**values)

    def sentences(self, parts: list[str]) -> str:
        stop, gap = ("。", "") if self.lang == "zh" else (".", " ")
        *before, last = [p for p in parts if p] or [""]
        return gap.join([p if ENDED.search(p) else p + stop for p in before] + [last])


esc = html.escape


def ems(text: str) -> float:
    return sum(EMS.get(c, 1.0 if ord(c) > 0x2E80 else 0.5) for c in text)


def num(v, lang: str = "ru") -> str:
    text = f"{v:.10g}" if isinstance(v, float) else str(v).strip()
    m = re.fullmatch(r"([-−]?)(\d+)(?:\.(\d+))?", text)
    if not m:
        return text.replace(".", ",") if lang == "ru" and re.search(r"\d", text) else text
    sign, whole_part, rest = m.groups()
    if len(whole_part) > (4 if lang == "ru" else 3):
        whole_part = f"{int(whole_part):,}".replace(",", "\u00a0" if lang == "ru" else ",")
    return ("−" if sign else "") + whole_part + ((("," if lang == "ru" else ".") + rest) if rest else "")


def human_date(value: str, lang: str) -> str:
    value = value.strip()
    if m := PERIOD.fullmatch(value):
        return ("–" if m[1].isdigit() and m[2].isdigit() else " – ").join(human_date(end, lang) for end in m.groups())
    if m := QUARTER_OR_HALF.fullmatch(value):
        return LABELS[lang]["quarter" if m[2] else f"half{m[3]}"].format(n=m[2], year=m[1])
    m = re.fullmatch(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", value)
    if not m or (m[2] and not 1 <= int(m[2]) <= 12):
        return value
    year, month, day = m.groups()
    if not month:
        return year
    if lang == "zh":
        return f"{year}年{int(month)}月" + (f"{int(day)}日" if day else "")
    if day:
        return f"{day}.{month}.{year}" if lang == "ru" else f"{int(day)} {MONTHS['en'][int(month) - 1]} {year}"
    return f"{MONTHS[lang][int(month) - 1]} {year}"


def load_numbers(run: Path) -> dict[str, dict]:
    path = run / "numbers.csv"
    if not path.exists():
        raise FigureError(f"{path} does not exist: nothing to draw from")
    with open(path, encoding="utf-8") as fh:
        return {r["num_id"]: r for r in csv.DictReader(fh)}


def load_figures(run: Path) -> list[dict]:
    path = run / "figures.csv"
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def split_field(value: str | None) -> list[str]:
    return [x.strip() for x in (value or "").split(";")]


def number_ids(fig: dict) -> list[str]:
    return [i for i in split_field(fig.get("numbers")) if i]


def members(row: dict) -> list[str]:
    return [m for m in split_field(row.get("members")) if m not in EMPTY]


RUN_CODE = re.compile(r"(?:O|CL|N)\d+|s\d{2,3}")


def check_members(nums: dict[str, dict], known: set[str]) -> list[str]:
    problems = []
    for nid, row in nums.items():
        ids = members(row)
        if not ids:
            continue
        if len(set(ids)) != len(ids):
            problems.append(f"{nid}: members names the same object twice")
        if (row.get("value") or "").strip() != str(len(ids)):
            problems.append(f"{nid}: value is {row.get('value')}, members lists {len(ids)}")
        lost = [m for m in ids if m not in known and RUN_CODE.fullmatch(m)]
        if lost:
            problems.append(f"{nid}: found.csv has no {', '.join(lost[:5])}; what is not in the list of objects is named in words")
    return problems


def resolve(fig: dict, nums: dict[str, dict]) -> list[dict]:
    ids = number_ids(fig)
    if not ids:
        raise FigureError(f"{fig.get('fig_id')}: empty numbers field")
    missing = [i for i in ids if i not in nums]
    if missing:
        raise FigureError(
            f"{fig.get('fig_id')}: numbers.csv has no {', '.join(missing)} — "
            "a number without a ledger row is not drawn"
        )
    labels, notes, marks = (split_field(fig.get(k)) for k in ("labels", "notes", "marks"))
    unknown = [m for m in marks if m and m not in MARKS]
    if unknown:
        raise FigureError(f"{fig.get('fig_id')}: unknown marks {', '.join(unknown)}; available: {', '.join(MARKS)}")
    for column, values in (("labels", labels), ("notes", notes), ("marks", marks)):
        if len(values) > len(ids):
            raise FigureError(
                f"{fig.get('fig_id')}: {column} has {len(values)} values for {len(ids)} numbers; "
                "`;` only separates values, inside a text write a comma"
            )
    # WHY: a writer gave marks to the parts alone, every mark moved to the number before it, and nothing complained (2026-12-23).
    if fig.get("form") in WITH_A_WHOLE and any(marks) and len(marks) < len(ids):
        raise FigureError(
            f"{fig.get('fig_id')}: marks has {len(marks)} values for {len(ids)} numbers; "
            f"the first belongs to the whole and may stay empty: `{';' * (len(ids) - len(marks))}{';'.join(marks)}`"
        )

    def at(values: list[str], i: int) -> str:
        return values[i] if i < len(values) else ""

    return [
        dict(nums[nid], label=at(labels, i) or (nums[nid].get("label") or ""), note=at(notes, i), mark=at(marks, i))
        for i, nid in enumerate(ids)
    ]


def amount(row: dict) -> float:
    try:
        return float((row.get("value") or "").replace("−", "-"))
    except ValueError:
        raise FigureError(f"{row.get('num_id')}: {row.get('value')!r} is not a number") from None


def whole(row: dict) -> int:
    v = amount(row)
    if v != int(v) or v < 0:
        raise FigureError(f"{row.get('num_id')}: {row.get('value')} cannot be laid out in dots, it is not a count")
    return int(v)


SIGN_BEFORE = ("$", "€", "£", "¥")


def unit_of(row: dict) -> str:
    unit = (row.get("unit") or "").strip()
    return "" if unit in EMPTY else unit


def phrase(row: dict, lang: str) -> str:
    unit, value = unit_of(row), num(row.get("value") or "", lang)
    if unit in SIGN_BEFORE and value[:1].isdigit():
        return unit + value
    return value + ("" if unit.startswith("%") or not unit else "\u00a0") + unit


def sources_of(rows: list[dict]) -> list[str]:
    return list(dict.fromkeys(s for r in rows for s in split_field(r.get("sources")) if s not in EMPTY))


def dates_of(rows: list[dict], page: Page) -> str:
    dates = sorted({d for r in rows if (d := (r.get("as_of") or "").strip()) not in EMPTY})
    if not dates:
        return ""
    if not page.human:
        return page.say("as_of", span=dates[0] if len(dates) == 1 else f"{dates[0]} … {dates[-1]}")
    if len(dates) == 1 and not PERIOD.fullmatch(dates[0]):
        return page.say("as_of", span=human_date(dates[0], page.lang))
    years = sorted(y for d in dates for y in re.findall(r"\b\d{4}\b", d))
    if not years:
        return ""
    first, last = years[0], years[-1]
    span = page.say("year", year=first) if first == last else page.say("years", first=first, last=last)
    return page.say("span", span=span)


def provenance(rows: list[dict], page: Page) -> str:
    srcs = sources_of(rows)
    derived = [r for r in rows if r.get("kind") == "derived"]
    parts = []
    if page.human and len(srcs) > SOURCES_SHOWN:
        ending = "а" if len(srcs) % 10 == 1 and len(srcs) % 100 != 11 else "ов"
        parts.append(page.say("many_sources", n=len(srcs), ending=ending))
    elif srcs:
        parts.append(page.say("source") + ("" if page.human else ", ").join(f"[{s}]" for s in srcs))
    if dates := dates_of(rows, page):
        parts.append(dates)
        parts += [page.say("undated")] * any((r.get("as_of") or "").strip() in EMPTY for r in rows)
    if page.human:
        parts += [page.say("derived")] * bool(derived)
        line = ("，" if page.lang == "zh" else ", ").join(parts)
        return line[:1].upper() + line[1:]
    parts += [f"{r['num_id']} = {r['formula']}" for r in derived if (r.get("formula") or "") not in EMPTY]
    return " · ".join(parts)


@dataclass(frozen=True)
class Seat:
    mark: str
    who: str = ""


def seats(total: int, everyone: list[str], parts: list[dict], where: str) -> list[list[Seat]]:
    blocks: list[dict] = []
    loose = {"mark": "off", "n": total, "who": everyone, "lit": 0, "lit_who": []}
    for row in parts:
        n, who = whole(row), members(row)
        if row["mark"] == "lit":
            parent = blocks[-1] if blocks else loose
            if n > parent["n"]:
                raise FigureError(f"{where}: {row['num_id']} is {n}, more than the {parent['n']} it belongs to")
            parent["lit"], parent["lit_who"] = n, who
        else:
            blocks.append({"mark": row["mark"], "n": n, "who": who, "lit": 0, "lit_who": []})
    taken = sum(b["n"] for b in blocks)
    if taken + loose["lit"] > total:
        raise FigureError(f"{where}: the parts add up to {taken + loose['lit']}, the whole is {total}; mark a nested part `lit`")
    seated = {m for b in blocks for m in b["who"]}
    loose |= {"n": total - taken, "who": [m for m in everyone if m not in seated]}
    if loose["lit"]:
        blocks.insert(0, loose | {"mark": "solid"})
    elif loose["n"]:
        blocks.append(loose)
    out = []
    for b in blocks:
        plain = [m for m in b["who"] if m not in b["lit_who"]]
        lit_who = b["lit_who"] + [""] * (b["lit"] - len(b["lit_who"]))
        plain += [""] * (b["n"] - b["lit"] - len(plain))
        out.append([Seat("lit", m) for m in lit_who] + [Seat(b["mark"], m) for m in plain[: b["n"] - b["lit"]]])
    return out


def draw_dot(x: float, y: float, mark: str, attrs: str = "") -> str:
    if mark == "half":
        arc = f"M{x:g} {y - 0.42:g}A.42 .42 0 0 0 {x:g} {y + 0.42:g}Z"
        return f'<g class="d half"{attrs}><circle cx="{x:g}" cy="{y:g}" r=".36"/><path d="{arc}"/></g>'
    r = ".36" if mark in ("ring", "dashed") else ".42"
    return f'<circle class="d {mark}" cx="{x:g}" cy="{y:g}" r="{r}"{attrs}/>'


def dots_svg(placed: list[tuple[float, float, Seat]], w: float, h: float, label: str, page: Page, home: int = 0) -> str:
    digits = dot_digits.layout(home) if page.human and home else None
    out = []
    for k, (x, y, seat) in enumerate(placed):
        attrs = f' data-i="{esc(seat.who)}"' if page.human and seat.who in page.names else ""
        if digits:
            cells, dw, dh = digits
            scale = min(w / dw, h / dh) * 0.92
            hx, hy = cells[k % len(cells)]
            dx = (w - scale * dw) / 2 + (hx + 0.5) * scale - 0.5 - x
            dy = (h - scale * dh) / 2 + (hy + 0.5) * scale - 0.5 - y
            attrs += f' style="--x:{dx:.1f}px;--y:{dy:.1f}px;--n:{k}"'
        out.append(draw_dot(x, y, seat.mark, attrs))
    moving = " move" if digits else ""
    return (
        f'<svg class="dots{moving}" style="--c:{w:g}" viewBox="-.5 -.5 {w:g} {h:g}" role="img" aria-label="{esc(label)}">'
        + "".join(out)
        + "</svg>"
    )


def in_digits(layout: tuple, blocks: list[list[Seat]], label: str, page: Page) -> str:
    cells, w, h = layout
    cells = sorted(cells)
    placed, start = [], 0
    for block in blocks:
        own = sorted(cells[start : start + len(block)], key=lambda c: (-c[1], c[0]))
        placed += [(x, y, seat) for (x, y), seat in zip(own, block)]
        start += len(block)
    return dots_svg(placed, w, h, label, page).replace('class="dots"', 'class="dots digits"')


PERCENT_SIGN = 0.47


def in_num(drawing: str, layout: tuple | None = None, beside: float = 0) -> str:
    shape = f' style="--r:{layout[1] / layout[2] + beside:.3f}"' if layout else ""
    return f'<div class="num"{shape}>{drawing}</div>'


def pile(block: list[Seat], cols: int, rows: int) -> list[tuple[float, float, Seat]]:
    return [(k % cols, rows - 1 - k // cols, seat) for k, seat in enumerate(block)]


def accent_first(ids: list[str], page: Page) -> list[str]:
    return sorted(ids, key=lambda m: m not in page.accent)


def seat_of(who: str, page: Page, mark: str = "solid") -> Seat:
    return Seat("lit" if mark == "solid" and who in page.accent else mark, who)


def longest_word(texts: list[str]) -> float:
    return max((ems(w) for t in texts for w in t.split()), default=0)


def grid_of(cells: list[str], cls: str, numbers: list[str], word: float, in_cell: int = 1) -> str:
    k = len(cells)
    wide = k if k <= 5 else math.ceil(k / 2)
    middle = k if k * in_cell <= 3 or word * k * in_cell <= WORD_IN_ROW else math.ceil(k / 2)
    narrow = k if k <= 3 else 2 if k % 2 == 0 else 3
    while narrow > 1 and word > WORD_ON_PHONE[narrow]:
        narrow -= 1
    in_band = min(narrow, 2 if word <= WORD_IN_BAND else 1)
    printed = next(n for n in (k, math.ceil(k / 2), 1) if n == 1 or word <= WORD_IN_PRINTED_BAND.get(n, 0))
    style = f"--k:{wide};--l:{middle};--m:{narrow};--b:{in_band};--p:{printed};--ems:{max(map(ems, numbers)):.2f}"
    return f'<div class="grid {cls}" style="{style}">{"".join(cells)}</div>'


def word_under(rows: list[dict]) -> float:
    return longest_word([r[k] for r in rows for k in ("label", "note")])


def bullet(mark: str) -> str:
    return f'<i class="o {mark}"></i>'


def name_list(block: list[Seat], page: Page) -> str:
    names = [page.names.get(s.who, "") for s in block]
    column = min(max(map(ems, names)), max(longest_word(names), LONGEST_ON_A_LINE))
    items = "".join(f"<li>{bullet(s.mark)}<span>{esc(name)}</span></li>" for s, name in zip(block, names))
    return f'<ul class="who" style="--w:{column:g}">{items}</ul>'


def big(row: dict, page: Page, with_unit: bool = True) -> str:
    return f'<b class="v">{esc(phrase(row, page.lang) if with_unit else num(row.get("value") or "", page.lang))}</b>'


def words(row: dict) -> str:
    note = f'<span class="nt">{esc(row["note"])}</span>' if row.get("note") else ""
    return (f'<span class="lb">{esc(row["label"])}</span>' if row.get("label") else "") + note


def worth(biggest: float, most: int) -> int:
    step = 1
    while True:
        for k in (1, 5):
            if biggest / (step * k) <= most:
                return step * k
        step *= 10


def with_marks(parts: list[dict]) -> list[dict]:
    plain = iter(DEFAULT_MARKS)
    return [dict(r, mark=r["mark"] or next(plain, "solid")) for r in parts]


def countable(rows: list[dict]) -> bool:
    values = [amount(r) for r in rows]
    return all(v == int(v) and v >= 0 for v in values) and 0 < values[0] <= MOST_DOTS and not unit_of(rows[0]).startswith("%")


def whole_percent(row: dict) -> int:
    v = amount(row)
    return int(v) if unit_of(row).startswith("%") and v == int(v) and 0 < v <= 100 else 0


def typed_number(row: dict, page: Page) -> str:
    unit = unit_of(row)
    beside = "" if len(unit) > 2 and not unit.startswith("%") else unit
    text = phrase(dict(row, unit=beside), page.lang)
    below = f'<p class="un">{esc(unit)}</p>' if unit and not beside else ""
    low = " low" if "," in text else ""
    return f'<p class="huge{low}" style="--ems:{ems(text):.2f}"><b class="v">{esc(text)}</b></p>{below}'


def key_of(items: list[str]) -> str:
    return f'<ul class="parts">{"".join(items)}</ul>' if items else ""


def count_parts(rows: list[dict], page: Page, where: str) -> tuple[str, str, str]:
    total, parts = rows[0], with_marks(rows[1:])
    label = ", ".join(phrase(r, page.lang) + " " + r["label"] for r in rows)
    if not countable(rows):
        key = key_of([f'<li class="part">{bullet(r["mark"])}<span>{big(r, page)} {words(r)}</span></li>' for r in parts])
        if percent := whole_percent(total):
            filled = [[Seat("solid")] * percent, [Seat("ring")] * (100 - percent)]
            layout = dot_digits.layout(100, str(percent))
            digits = in_digits(layout, filled, label, page) + '<b class="v pc">%</b>'
            return in_num(digits, layout, beside=PERCENT_SIGN), key, "dotted"
        return in_num(typed_number(total, page)), key, "typed"
    typed = typed_number(dict(total, unit=""), page)
    n = whole(total)
    blocks = seats(n, members(total), parts, where)
    named = n <= MOST_NAMED and all(s.who in page.names for b in blocks for s in b)
    items = []
    lit_first = bool(parts) and parts[0]["mark"] == "lit"
    own = iter(blocks[lit_first:])
    for k, row in enumerate(parts):
        nested = k > 0 and row["mark"] == "lit"
        of_them = f"{page.say('of_them')} " if nested else ""
        text = f'<span>{of_them}<b class="v">{esc(num(row["value"], page.lang))}</b> {words(row)}</span>'
        if named and not nested:
            who = [s for s in blocks[0] if s.mark == "lit"] if lit_first and k == 0 else next(own)
            items.append(f'<li class="part all">{text}{name_list(who, page)}</li>')
        else:
            items.append(f'<li class="{"nested" if nested else "part"}">{bullet(row["mark"])}{text}</li>')
    rest = [s for s in blocks[0] if s.mark != "lit"] if lit_first else [s for b in own for s in b]
    if named and rest:
        head = f'<span><b class="v">{len(rest)}</b> <span class="lb">{page.say("rest")}</span></span>' if parts else ""
        items.append(f'<li class="part all">{head}{name_list(rest, page)}</li>')
    key = key_of(items)
    if layout := dot_digits.layout(n):
        return in_num(in_digits(layout, blocks, label, page), layout), key, "dotted"
    if named:
        return in_num(typed), key, "named"
    cols = math.ceil(math.sqrt(n * 1.6))
    grid = pile([s for b in blocks for s in b], cols, math.ceil(n / cols))
    return in_num(typed + dots_svg(grid, cols, math.ceil(n / cols), label, page)), key, "typed"


def form_count(rows: list[dict], fig: dict, page: Page) -> str:
    number, key, kind = count_parts(rows, page, fig["fig_id"])
    return f'<div class="count {kind}"><div>{number}<p class="of">{words(rows[0])}</p></div>{key}</div>'


def cell(drawing: str, row: dict, page: Page, with_unit: bool = False) -> str:
    return f'<div class="cell">{drawing}{big(row, page, with_unit)} {words(row)}</div>'


def form_fields(rows: list[dict], fig: dict, page: Page) -> str:
    total, features = rows[0], rows[1:]
    n = whole(total)
    if not features:
        raise FigureError(f"{fig['fig_id']}: form fields needs the whole and at least one feature")
    if n > MOST_DOTS:
        raise FigureError(f"{fig['fig_id']}: {n} objects do not fit in a field, draw percentages with form share")
    cols = math.ceil(math.sqrt(n * 0.92))
    height = math.ceil(n / cols)
    out = []
    for row in features:
        k, who = whole(row), accent_first(members(row), page)
        if k > n:
            raise FigureError(f"{fig['fig_id']}: {row['num_id']} is {k}, more than the whole {n}")
        lit = [seat_of(m, page, "lit" if row["mark"] == "lit" else "solid") for m in who]
        lit += [Seat(row["mark"] or "solid")] * (k - len(lit))
        rest = [Seat("off", m) for m in members(total) if m not in set(who)]
        rest += [Seat("off")] * (n - k - len(rest))
        svg = dots_svg(pile(lit + rest[: n - k], cols, height), cols, height, f"{row['label']}: {k} / {n}", page, home=n)
        out.append(cell(svg, row, page))
    return grid_of(out, "fields", [num(r["value"], page.lang) for r in features], word_under(features))


def form_groups(rows: list[dict], fig: dict, page: Page) -> str:
    sizes = [whole(r) for r in rows]
    if sum(sizes) > MOST_DOTS:
        raise FigureError(f"{fig['fig_id']}: {sum(sizes)} objects do not fit in groups, draw percentages with form share")
    blocks = []
    for row, n in zip(rows, sizes):
        who = accent_first(members(row), page)
        mark = row["mark"] or "solid"
        blocks.append([seat_of(m, page, mark) for m in who] + [Seat(mark)] * (n - len(who)))
    numbers = [num(n, page.lang) for n in sizes]
    if sum(sizes) <= MOST_NAMED and all(s.who in page.names for b in blocks for s in b):
        named = [f'<div class="cell">{big(r, page, False)} {words(r)}{name_list(b, page)}</div>' for r, b in zip(rows, blocks)]
        beside_circle = longest_word([page.names[s.who] for b in blocks for s in b]) + CIRCLE
        return grid_of(named, "groups named", numbers, max(word_under(rows), beside_circle))
    cols = max(3, math.ceil(math.sqrt(max(sizes) * 1.2)))
    height = math.ceil(max(sizes) / cols)
    out = [
        cell(dots_svg(pile(b, cols, height), cols, height, f"{r['label']}: {len(b)}", page, home=sum(sizes)), r, page)
        for r, b in zip(rows, blocks)
    ]
    return grid_of(out, "groups", numbers, word_under(rows))


def form_columns(rows: list[dict], fig: dict, page: Page) -> str:
    if len(rows) < 3:
        raise FigureError(f"{fig['fig_id']}: form columns needs at least 3 periods, got {len(rows)}")
    values = [whole(r) for r in rows]
    cols = max(1, round(36 / len(rows)) - 1)
    unit = worth(max(values), cols * 18)
    height = math.ceil(max(values) / unit / cols) or 1
    crowded = len(rows) > 12
    out = []
    for k, (row, v) in enumerate(zip(rows, values)):
        who = accent_first(members(row), page) if unit == 1 else []
        mark = row["mark"] or "solid"
        block = [seat_of(m, page, mark) for m in who] + [Seat(mark)] * (math.ceil(v / unit) - len(who))
        svg = dots_svg(pile(block, cols, height), cols, height, f"{row['label']}: {v}", page)
        shown = not crowded or v == max(values) or k == len(rows) - 1
        lift = (1 - math.ceil(len(block) / cols) / height) * 100
        top = f'<b class="v" style="--lift:{lift:.1f}%">{esc(num(v, page.lang))}</b>' if shown else ""
        out.append(f'<div class="col"><div class="stack">{svg}{top}</div>{words(row)}</div>')
    return f'<div class="columns{" crowded" if crowded else ""}" style="--cols:{len(rows)}">{"".join(out)}</div>'


def wall_svg(n: int, cols: int, uid: str) -> str:
    full, rest = divmod(n, cols)
    height = full + (rest > 0)
    rects = f'<rect width="{cols}" height="{full}" fill="url(#{uid})"/>' if full else ""
    rects += f'<rect y="{full}" width="{rest}" height="1" fill="url(#{uid})"/>' if rest else ""
    return (
        f'<svg viewBox="0 0 {cols} {height}" aria-hidden="true"><defs><pattern id="{uid}" width="1" height="1" '
        f'patternUnits="userSpaceOnUse"><circle class="d solid" cx=".5" cy=".5" r=".4"/></pattern></defs>{rects}</svg>'
    )


def form_wall(rows: list[dict], fig: dict, page: Page) -> str:
    values = [amount(r) for r in rows]
    if len(rows) < 2 or min(values) < 0:
        raise FigureError(f"{fig['fig_id']}: form wall needs at least 2 amounts, none below zero")
    unit = worth(max(values), 4000)
    out = []
    for k, (row, v) in enumerate(zip(rows, values)):
        n = round(v / unit)
        uid = f"{fig['fig_id']}-{k}"
        drawing = (
            f'<div class="wide">{wall_svg(n, 105, uid + "w")}</div><div class="thin">{wall_svg(n, 48, uid + "t")}</div>'
            if n
            else f'<p class="less">{bullet("ring")}{page.say("less")}</p>'
        )
        out.append(f'<div class="row"><p class="hd"><span class="lb">{esc(row["label"])}</span> <span class="nt">{esc(phrase(row, page.lang))}{", " + esc(row["note"]) if row["note"] else ""}</span></p>{drawing}</div>')
    return f'<div class="wall">{"".join(out)}</div>'


def spread(tops: list[float], least: float) -> list[float]:
    out = tops[:]
    for k in range(1, len(out)):
        out[k] = max(out[k], out[k - 1] + least)
    ceiling = 100 - least / 2
    for k in reversed(range(len(out))):
        out[k] = min(out[k], ceiling)
        ceiling = out[k] - least
    return out


def form_flow(rows: list[dict], fig: dict, page: Page) -> str:
    pairs = []
    for row in rows:
        a, arrow, b = (x.strip() for x in row["label"].partition(">"))
        if not (a and arrow and b):
            raise FigureError(f'{fig["fig_id"]}: form flow needs labels like "from > to", got {row["label"]!r}')
        pairs.append((a, b, whole(row), row["mark"] or "solid"))
    n = sum(p[2] for p in pairs)
    if not 0 < n <= MOST_DOTS:
        raise FigureError(f"{fig['fig_id']}: form flow draws 1 to {MOST_DOTS} objects, got {n}")
    height, gap = 100.0, 5.0

    def side(index: int) -> dict[str, dict]:
        names = list(dict.fromkeys(p[index] for p in pairs))
        step = (height - gap * (len(names) - 1)) / n
        out, y = {}, 0.0
        for name in names:
            size = sum(p[2] for p in pairs if p[index] == name)
            out[name] = {"n": size, "top": y, "next": y + step / 2, "step": step, "mid": y + size * step / 2}
            y += size * step + gap
        return out

    left, right = side(0), side(1)
    lines = []
    for a, b, k, mark in sorted(pairs, key=lambda p: (list(left).index(p[0]), list(right).index(p[1]))):
        for _ in range(k):
            y0, y1 = left[a]["next"], right[b]["next"]
            left[a]["next"] += left[a]["step"]
            right[b]["next"] += right[b]["step"]
            lines.append((mark, f"M0 {y0:.2f}C45 {y0:.2f} 55 {y1:.2f} 100 {y1:.2f}"))
    paths = "".join(f'<path class="{m}" d="{d}"/>' for m, d in sorted(lines, key=lambda x: x[0] == "lit"))
    label = ", ".join(f"{a} > {b}: {k}" for a, b, k, _ in pairs)
    svg = f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" role="img" aria-label="{esc(label)}" style="--n:{n}">{paths}</svg>'

    def ends(nodes: dict[str, dict], cls: str) -> str:
        tops = spread([v["mid"] for v in nodes.values()], least=min(17.0, 100 / len(nodes)))
        items = "".join(
            f'<li style="top:{top:.2f}%"><b class="v">{v["n"]}</b><span class="lb">{esc(name)}</span></li>'
            for top, (name, v) in zip(tops, nodes.items())
        )
        return f'<ul class="{cls}">{items}</ul>'

    return f'<div class="flow">{ends(left, "from")}{svg}{ends(right, "to")}</div>'


def waffle(value: float, page: Page, label: str, mark: str = "solid") -> str:
    lit = round(value)
    return dots_svg(pile([Seat(mark)] * lit + [Seat("off")] * (100 - lit), 10, 10), 10, 10, label, page)


def form_share(rows: list[dict], fig: dict, page: Page) -> str:
    groups: dict[str, list[str]] = {}
    for row in rows:
        v = amount(row)
        if not 0 <= v <= 100:
            raise FigureError(f"{fig['fig_id']}: {row['num_id']} is {row['value']}, form share draws 0 to 100")
        group, bar, variant = (x.strip() for x in row["label"].partition("|"))
        shown = dict(row, label=variant if bar else group, unit="%")
        svg = waffle(v, page, f"{shown['label']}: {phrase(shown, page.lang)}", row["mark"] or "solid")
        groups.setdefault(group if bar else "", []).append(cell(svg, shown, page, with_unit=True))
    numbers = [phrase(dict(r, unit="%"), page.lang) for r in rows]
    if list(groups) == [""]:
        return grid_of(groups[""], "shares", numbers, word_under(rows))
    out = [
        f'<div class="group">{f"<p class=gh>{esc(name)}</p>" if name else ""}<div class="pair">{"".join(cells)}</div></div>'
        for name, cells in groups.items()
    ]
    variants = [r["label"].partition("|")[2] for r in rows]
    return grid_of(out, "shares paired", numbers, longest_word(variants), in_cell=2)


def form_bar(rows: list[dict], fig: dict, page: Page) -> str:
    values = [amount(r) for r in rows]
    if min(values) < 0:
        raise FigureError(f"{fig['fig_id']}: form bar draws amounts from zero, {min(values):g} is below it")
    top = max(values) or 1
    out = "".join(
        f'<li><p>{words(r)}</p><i class="{r["mark"] or "solid"}" style="--w:{v / top * 100:.2f}%"></i>'
        f'<b class="v">{esc(phrase(r, page.lang))}</b></li>'
        for r, v in zip(rows, values)
    )
    return f'<ol class="bars">{out}</ol>'


def form_dot(rows: list[dict], fig: dict, page: Page) -> str:
    known = [amount(r) for r in rows if (r.get("value") or "") not in EMPTY]
    top = max(known, default=1) or 1
    out = []
    for r in rows:
        if (r.get("value") or "") in EMPTY:
            why = esc(r["note"] or page.say("no_data"))
            out.append(f'<li><p><span class="lb">{esc(r["label"])}</span></p><span class="rail none">{bullet("dashed")}</span><span class="nt">{why}</span></li>')
            continue
        out.append(
            f'<li><p>{words(r)}</p><span class="rail" style="--w:{amount(r) / top * 100:.2f}%">{bullet(r["mark"] or "solid")}</span>'
            f'<b class="v">{esc(phrase(r, page.lang))}</b></li>'
        )
    return f'<ol class="rails">{"".join(out)}</ol>'


def moment(row: dict, page: Page) -> str:
    return row["label"] or human_date((row.get("as_of") or "").strip(), page.lang)


def from_zero(values: list[float]) -> tuple[list[float], float]:
    lo, hi = min(*values, 0), max(*values, 0)
    ys = [100 - (v - lo) / ((hi - lo) or 1) * 86 for v in (*values, 0)]
    return ys[:-1], ys[-1]


def form_slope(rows: list[dict], fig: dict, page: Page) -> str:
    if len(rows) != 2:
        raise FigureError(f"{fig['fig_id']}: form slope needs exactly 2 numbers, got {len(rows)}")
    a, b = (amount(r) for r in rows)
    y, zero = from_zero([a, b])
    if all(unit_of(r).startswith("%") for r in rows):
        change = page.say("points", n=num(round(abs(b - a), 2), page.lang))
    else:
        change = f"{abs(b - a) / abs(a) * 100:.0f}%" if a else ""
    delta = f'<p class="delta {"up" if b > a else "down"}">{"+" if b > a else "−"}{change}</p>' if change and a != b else ""
    ends = [
        f'<p class="end" style="top:{y[k]:.1f}%"><b class="v">{esc(phrase(r, page.lang))}</b><span class="lb">{esc(moment(r, page))}</span></p>'
        for k, r in enumerate(rows)
    ]
    line = (
        f'<div class="run"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">'
        f'<path class="under" d="M0 {zero:.1f}V{y[0]:.1f}L100 {y[1]:.1f}V{zero:.1f}Z"/><path d="M0 {y[0]:.1f}L100 {y[1]:.1f}"/></svg>'
        f'<i style="left:0;top:{y[0]:.1f}%"></i><i class="lit" style="left:100%;top:{y[1]:.1f}%"></i>{delta}</div>'
    )
    return f'<div class="slope">{ends[0]}{line}{ends[1]}</div>'


def year_fraction(value: str) -> float | None:
    if m := QUARTER_OR_HALF.fullmatch(value.strip()):
        return int(m[1]) + ((int(m[2]) - 1) / 4 if m[2] else (int(m[3]) - 1) / 2)
    m = re.fullmatch(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", value.strip())
    return int(m[1]) + (int(m[2] or 1) - 1) / 12 + (int(m[3] or 1) - 1) / 365 if m else None


def form_line(rows: list[dict], fig: dict, page: Page) -> str:
    if len(rows) < 3:
        raise FigureError(f"{fig['fig_id']}: form line needs at least 3 points, got {len(rows)}")
    values = [amount(r) for r in rows]
    when = [year_fraction(r.get("as_of") or "") for r in rows]
    dated = None not in when and all(a < b for a, b in zip(when, when[1:]))
    last = len(rows) - 1
    xs = [(w - when[0]) / (when[-1] - when[0]) * 100 for w in when] if dated else [k / last * 100 for k in range(len(rows))]
    ys, zero = from_zero(values)
    told = {0, last, values.index(max(values))}
    path = "L".join(f"{x:.2f} {y:.2f}" for x, y in zip(xs, ys))
    points = "".join(
        f'<i class="{"lit" if k == last else ""}" style="left:{x:.2f}%;top:{y:.2f}%"></i>'
        + (
            f'<p class="tag{" start" if x < 12 else " finish" if x > 88 else ""}" style="left:{x:.2f}%;top:{y:.2f}%">'
            f'<b class="v">{esc(phrase(r, page.lang))}</b><span class="lb">{esc(moment(r, page))}</span></p>'
            if k in told
            else ""
        )
        for k, (r, x, y) in enumerate(zip(rows, xs, ys))
    )
    label = ", ".join(f"{moment(r, page)}: {phrase(r, page.lang)}" for r in rows)
    return (
        f'<div class="line"><svg viewBox="0 0 100 100" preserveAspectRatio="none" role="img" aria-label="{esc(label)}">'
        f'<path class="under" d="M0 {zero:.2f}L{path}L100 {zero:.2f}Z"/><path d="M{path}"/></svg>{points}</div>'
    )


FORMS = {
    "count": form_count,
    "fields": form_fields,
    "groups": form_groups,
    "flow": form_flow,
    "columns": form_columns,
    "wall": form_wall,
    "share": form_share,
    "bar": form_bar,
    "dot": form_dot,
    "slope": form_slope,
    "line": form_line,
}


def dot_means(form: str, rows: list[dict], page: Page) -> str:
    if form == "fields":
        return page.say("each_of", n=num(rows[0]["value"], page.lang))
    if form in ("count", "groups") and countable(rows):
        return page.say("each")
    if form == "share" or form == "count" and whole_percent(rows[0]):
        return page.say("worth", n="1%")
    if form in ("columns", "wall"):
        most = 4000 if form == "wall" else max(1, round(36 / len(rows)) - 1) * 18
        unit = worth(max(amount(r) for r in rows), most)
        if unit > 1:
            return page.say("worth", n=phrase(dict(rows[0], value=str(unit)), page.lang))
        return page.say("each")
    return ""


def form_of(fig: dict) -> str:
    form = (fig.get("form") or "").strip()
    if form not in FORMS:
        raise FigureError(f"{fig.get('fig_id')}: unknown form {form!r}; available: {', '.join(sorted(FORMS))}")
    if not (fig.get("title") or "").strip():
        raise FigureError(f"{fig.get('fig_id')}: empty title — a figure without a title is unreadable")
    return form


def render(fig: dict, nums: dict[str, dict], page: Page | None = None, order: str = "") -> str:
    page = page or Page()
    form = form_of(fig)
    rows = resolve(fig, nums)
    drawing = FORMS[form](rows, fig, page)
    under = [esc(fig["subtitle"])] if fig.get("subtitle") else []
    under += [esc(fig["legend"]) if fig.get("legend") else dot_means(form, rows, page)]
    if page.accent and form in ("fields", "groups", "columns") and "lit" not in [r["mark"] for r in rows] and ' lit"' in drawing:
        under.append(page.say("same", n=len(page.accent)))
    number = f"{order} " if order else ""
    head = f'<p class="fig-t">{number}{esc(fig["title"])}</p>'
    sub = page.sentences(under)
    head += f'<p class="fig-s">{sub}</p>' if sub else ""
    caption = f'<span class="cap">{esc(fig["caption"])}</span> ' if fig.get("caption") else ""
    return (
        f'<figure class="fig f-{form}" id="fig-{esc(fig["fig_id"])}"><div class="face">{head}<div class="plot">{drawing}</div></div>'
        f'<figcaption>{caption}<span class="src">{esc(provenance(rows, page))}</span></figcaption></figure>'
    )


def as_rows(fig: dict, nums: dict[str, dict], page: Page) -> tuple[str, list[tuple[str, str, str]]]:
    rows = resolve(fig, nums)
    units = {unit_of(r) for r in rows}
    unit = units.pop() if len(units) == 1 else ""
    # WHY: a noun changes with its number («4 приложения», «5 приложений»), the head of a column does not.
    in_head = "" if unit in SIGN_BEFORE or unit.startswith("%") else unit
    out = []
    for r in rows:
        label = re.sub(r"\s*\|\s*", ", ", r["label"]).replace(">", "→") or moment(r, page)
        empty = (r.get("value") or "") in EMPTY
        value = page.say("no_data") if empty else phrase(dict(r, unit="") if in_head else r, page.lang)
        out.append((label, value, r["note"]))
    return in_head, out


def as_table(fig: dict, nums: dict[str, dict], page: Page) -> str:
    form_of(fig)
    unit, rows = as_rows(fig, nums, page)
    with_notes = any(note for _, _, note in rows)
    head = f"<thead><tr><th></th><th>{esc(unit)}</th>{'<th></th>' if with_notes else ''}</tr></thead>" if unit else ""
    body = "".join(
        f"<tr><td>{esc(a)}</td><td><b>{esc(b)}</b></td>{f'<td>{esc(c)}</td>' if with_notes else ''}</tr>" for a, b, c in rows
    )
    caption = page.sentences([fig.get("caption") or "", provenance(resolve(fig, nums), page)])
    return f"<p><b>{esc(fig['title'])}</b></p><table>{head}<tbody>{body}</tbody></table><p>{esc(caption)}</p>"


def as_markdown(fig: dict, nums: dict[str, dict], page: Page) -> str:
    unit, rows = as_rows(fig, nums, page)
    body = "".join(f"| {a} | **{b}** | {c} |\n" for a, b, c in rows)
    return f"**{fig['title']}**\n\n| | {unit} | |\n|---|---|---|\n{body}\n{provenance(resolve(fig, nums), page)}\n"


def page_for(run: Path, figs: list[dict], nums: dict[str, dict], lang: str, human: bool) -> Page:
    names = {m: m for row in nums.values() for m in members(row)}
    names |= {o["id"]: found_objects.name_without_tagline(o["name"]) for o in found_objects.load(run)}
    cover = next((f for f in figs if f.get("fig_id") == COVER), None)
    accent: set[str] = set()
    if cover and human:
        accent = {m for r in resolve(cover, nums) if r["mark"] == "lit" for m in members(r)}
    return Page(lang=lang, human=human, names=names, accent=frozenset(accent))


def open_run(run: Path, lang: str, human: bool) -> tuple[list[dict], dict[str, dict], Page]:
    figs = load_figures(run)
    nums = load_numbers(run) if figs else {}
    return figs, nums, page_for(run, figs, nums, lang, human)


def in_text(figs: list[dict]) -> list[dict]:
    return [f for f in figs if f["fig_id"] != COVER]


def draw_all(run: Path, lang: str, human: bool, number: str = "") -> dict[str, str]:
    figs, nums, page = open_run(run, lang, human)
    return {f["fig_id"]: render(f, nums, page, number.format(num=k)) for k, f in enumerate(in_text(figs), start=1)}
