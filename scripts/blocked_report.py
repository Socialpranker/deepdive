#!/usr/bin/env python3
"""
List what a run meant to read and could not, with the next step for each: blocked.md.

On 59 past runs (16.12.2026) 321 of 2593 sources were read partly or not at all and
167 selected candidates were dropped with a note like "403" or "paywall", and none
of it reached the reader: the report looked as if the evidence had been complete.
This list feeds three things: the main thread's pass in the app's built-in browser
(p4_search.md §4.2b), the sites where only the user's own login helps, and the
memo line «Not opened:» (in the run language, scripts/i18n.py) that the gate requires
when the list is not empty.

What counts as not read:
  * a candidate with selected=Y whose URL no source file carries;
  * a source file that is thin (validate_phases.collect_thin_sources: access
    PARTIAL/closed/paywalled, or fewer than two quotes found in the page text);
  * a fetch whose .fetch/*.json verdict is not ok and that no full source covers.

Usage:
    python scripts/blocked_report.py --research-dir <run>            # print
    python scripts/blocked_report.py --research-dir <run> --write    # -> blocked.md
    python scripts/blocked_report.py --research-dir <run> --lang zh  # override plan.md lang
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_source_quotes  # noqa: E402
import i18n  # noqa: E402
import validate_phases as vp  # noqa: E402

BLOCKED_FILE = "blocked.md"
URL_KEYS = ("url", "origin_url", "resolved_from")

NEXT_LOGIN, NEXT_BROWSER, NEXT_PDF, NEXT_QUOTES = "login", "browser", "pdf", "quotes"

TEXT: dict[str, dict[str, str]] = {
    "ru": {
        "title": "Что не открылось",
        "empty": "Всё отобранное прочитано.",
        "summary": "{n} ссылок прочитаны не полностью или не прочитаны; из них {login} требуют входа или подписки.",
        "header": "| # | Источник | URL | Что случилось | Следующий шаг |",
        "memo": "{marker} {n}, из них за логином или подпиской: {login} (список в {file})",
        "quotes_missing": "{n} цитат нет в тексте страницы",
        "thin": "источник тонкий: access {access}",
        "thin_fetch": ", загрузка: {verdict}",
        "selected": "отобран, но не сохранён",
        "selected_fetch": ": загрузка {verdict}",
        "fetch": "загрузка: {verdict}",
        NEXT_LOGIN: "нужен вход пользователя или подписка: открыть самому или дать доступ",
        NEXT_BROWSER: "встроенный браузер приложения (p4_search.md §4.2b)",
        NEXT_PDF: "PDF без сохранённого текста: скачать заново через fetch_source.py (текст ляжет в .txt) "
                  "или читать Read по страницам",
        NEXT_QUOTES: "цитаты не найдены в тексте страницы: переписать дословно или удалить",
    },
    "en": {
        "title": "What did not open",
        "empty": "Everything selected was read.",
        "summary": "{n} links were read partly or not at all; {login} of them need a login or a subscription.",
        "header": "| # | Source | URL | What happened | Next step |",
        "memo": "{marker} {n}, of them behind a login or subscription: {login} (list in {file})",
        "quotes_missing": "{n} quotes are not in the page text",
        "thin": "thin source: access {access}",
        "thin_fetch": ", fetch: {verdict}",
        "selected": "selected but not saved",
        "selected_fetch": ": fetch {verdict}",
        "fetch": "fetch: {verdict}",
        NEXT_LOGIN: "needs the user's login or a subscription: open it yourself or grant access",
        NEXT_BROWSER: "the app's built-in browser (p4_search.md §4.2b)",
        NEXT_PDF: "PDF with no saved text: fetch again with fetch_source.py (the text lands in .txt) "
                  "or Read it page by page",
        NEXT_QUOTES: "quotes not found in the page text: copy them verbatim or delete them",
    },
    "zh": {
        "title": "未能打开的内容",
        "empty": "所有选中的来源都已读取。",
        "summary": "{n} 个链接未读完或未读取；其中 {login} 个需要登录或订阅。",
        "header": "| # | 来源 | URL | 发生了什么 | 下一步 |",
        "memo": "{marker}{n}，其中需要登录或订阅：{login}（列表见 {file}）",
        "quotes_missing": "{n} 条引文不在页面文本中",
        "thin": "来源内容不足：access {access}",
        "thin_fetch": "，抓取：{verdict}",
        "selected": "已选中但未保存",
        "selected_fetch": "：抓取 {verdict}",
        "fetch": "抓取：{verdict}",
        NEXT_LOGIN: "需要用户登录或订阅：自行打开或提供访问权限",
        NEXT_BROWSER: "应用内置浏览器（p4_search.md §4.2b）",
        NEXT_PDF: "PDF 没有保存文本：用 fetch_source.py 重新下载（文本存入 .txt）或用 Read 逐页读取",
        NEXT_QUOTES: "页面文本中找不到引文：逐字重抄或删除",
    },
}


def text(lang: str, key: str, **kw: object) -> str:
    return TEXT[lang if lang in TEXT else i18n.DEFAULT_LANG][key].format(**kw)

LOGIN_VERDICTS = {"auth-wall"}
LOGIN_ACCESS = ("paywalled",)


def url_key(url: str) -> str:
    p = urlsplit(url.strip())
    host = p.netloc.lower().removeprefix("www.")
    return f"{host}{p.path.rstrip('/')}" + (f"?{p.query}" if p.query else "")


@dataclass
class Row:
    url: str
    what: str
    next_step: str
    source: str = "-"


def read_front(p: Path) -> dict[str, str]:
    front, _ = vp._split_frontmatter(p.read_text(encoding="utf-8"))
    out = {}
    for line in front.splitlines():
        m = re.match(r"^([a-z_]+):\s*(.*?)\s*$", line)
        if m:
            out[m.group(1)] = m.group(2).strip("\"'")
    return out


def load_fetch_meta(d: Path) -> dict[str, dict]:
    by_url: dict[str, dict] = {}
    fd = d / ".fetch"
    if not fd.is_dir():
        return by_url
    for p in sorted(fd.rglob("*.json")):
        try:
            meta = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if not isinstance(meta, dict):
            continue
        for k in URL_KEYS:
            if meta.get(k):
                by_url[url_key(meta[k])] = meta
    return by_url


def next_step_for(verdict: str, access: str) -> str:
    # WHY: fetch_source writes access `closed` for an anti-bot page too, and that
    # one the built-in browser often opens; so a known verdict decides first.
    if verdict:
        return NEXT_LOGIN if verdict in LOGIN_VERDICTS else NEXT_BROWSER
    return NEXT_LOGIN if access.lower().startswith(LOGIN_ACCESS) else NEXT_BROWSER


def build_rows(d: Path, lang: str | None = None) -> list[Row]:
    lang = lang or i18n.run_lang(d)
    rows: list[Row] = []
    fetch_meta = load_fetch_meta(d)
    thin, _ = vp.collect_thin_sources(d)
    covered: set[str] = set()

    sd = d / "sources"
    for p in sorted(sd.glob("*.md")) if sd.is_dir() else []:
        m = vp.SOURCE_ID_FILE_RE.match(p.name)
        if not m:
            continue
        front = read_front(p)
        keys = {url_key(front[k]) for k in URL_KEYS if front.get(k, "-") not in ("", "-")}
        sid = thin.get(m.group(1).lstrip("0") or "0")
        if not sid:
            covered |= keys
            continue
        meta = next((fetch_meta[k] for k in keys if k in fetch_meta), {})
        access = front.get("access", "-")
        verdict = meta.get("verdict", "")
        quote_check = check_source_quotes.check_source(p, d)
        if quote_check.missing and not access.lower().startswith(vp.THIN_ACCESS_PREFIXES):
            what, step = text(lang, "quotes_missing", n=len(quote_check.missing)), NEXT_QUOTES
        else:
            what = text(lang, "thin", access=access) + (text(lang, "thin_fetch", verdict=verdict) if verdict else "")
            no_text = front.get("text", "-") == "-"
            step = NEXT_PDF if front.get("content_kind") == "pdf" and no_text else next_step_for(verdict, access)
        rows.append(Row(front.get("url", "-"), what, step, sid))
        covered |= keys

    cpath = d / "candidates.csv"
    if cpath.is_file():
        with cpath.open(encoding="utf-8", newline="") as fh:
            for c in csv.DictReader(fh):
                url = (c.get("url") or "").strip()
                if (c.get("selected") or "").strip().upper() != "Y" or not url:
                    continue
                k = url_key(url)
                if k in covered or any(r.url != "-" and url_key(r.url) == k for r in rows):
                    continue
                meta = fetch_meta.get(k, {})
                verdict = meta.get("verdict", "")
                what = text(lang, "selected") + (text(lang, "selected_fetch", verdict=verdict) if verdict else "")
                rows.append(Row(url, what, next_step_for(verdict, meta.get("access", ""))))
                covered.add(k)

    for k, meta in fetch_meta.items():
        if k in covered or meta.get("verdict") in (None, "ok"):
            continue
        url = meta.get("resolved_from") or meta.get("url", "-")
        if any(r.url != "-" and url_key(r.url) == url_key(url) for r in rows):
            continue
        rows.append(Row(url, text(lang, "fetch", verdict=meta["verdict"]), next_step_for(meta["verdict"], meta.get("access", ""))))
        covered.add(k)
    return rows


def render(rows: list[Row], lang: str = i18n.DEFAULT_LANG) -> str:
    if not rows:
        return f"# {text(lang, 'title')}\n\n{text(lang, 'empty')}\n"
    login = sum(r.next_step == NEXT_LOGIN for r in rows)
    lines = [
        f"# {text(lang, 'title')}",
        "",
        text(lang, "summary", n=len(rows), login=login),
        "",
        text(lang, "header"),
        "|---|---|---|---|---|",
    ]
    for i, r in enumerate(rows, 1):
        lines.append(f"| {i} | {r.source} | {r.url} | {r.what} | {text(lang, r.next_step)} |")
    return "\n".join(lines) + "\n"


def blocked_count(d: Path) -> int:
    p = d / BLOCKED_FILE
    if not p.is_file():
        return 0
    return sum(1 for line in p.read_text(encoding="utf-8").splitlines() if re.match(r"^\|\s*\d+\s*\|", line))


def memo_line(rows: list[Row], lang: str = i18n.DEFAULT_LANG) -> str:
    login = sum(r.next_step == NEXT_LOGIN for r in rows)
    marker = i18n.heading("not_opened", lang)
    return text(lang, "memo", marker=marker, n=len(rows), login=login, file=BLOCKED_FILE)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--research-dir", required=True, type=Path)
    ap.add_argument("--write", action="store_true", help=f"write {BLOCKED_FILE} into the run")
    ap.add_argument("--lang", choices=i18n.LANGS, help="run language (default: plan.md `lang:`)")
    args = ap.parse_args()
    if not args.research_dir.is_dir():
        print(f"ERROR: not a directory: {args.research_dir}")
        return 2
    lang = args.lang or i18n.run_lang(args.research_dir)
    rows = build_rows(args.research_dir, lang)
    page = render(rows, lang)
    if args.write:
        (args.research_dir / BLOCKED_FILE).write_text(page, encoding="utf-8")
        print(f"{BLOCKED_FILE}: {blocked_count(args.research_dir)} row(s)")
    else:
        sys.stdout.write(page)
    if rows:
        print(memo_line(rows, lang))
    return 0


if __name__ == "__main__":
    sys.exit(main())
