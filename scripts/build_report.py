#!/usr/bin/env python3
"""Собрать прогон в две версии: техническую и человеческую.

Техническая — `<run>/<YYYY-MM-DD>_<genre>.md` плюс `numbers.csv`, `figures.csv`,
`sources.csv` -> `<YYYY-MM-DD>_<genre>.html` для агента и специалиста.
Человеческая — `readout.md` -> страница и полный PDF/DOCX, см. `build_readout.py`.
Руками ни один выход не поддерживается: расходящиеся файлы это разные отчёты,
а не один в нескольких видах.

Что делает сборка сверх конвертации:

* **Фигуры.** `report_charts.py` рисует их из ledger'а. Число без строки в
  `numbers.csv` нарисовать нельзя, сборка падает: рисунок не может утверждать
  больше таблицы чисел.
* **Сноски на поля.** Автор пишет обычные markdown-сноски `[^1]`; для HTML и PDF
  они переносятся на поле ровно напротив своей строки (аппарат Тафти). В 15–20
  страницах источник у каждого утверждения иначе превращается в беготню по концу
  документа. В DOCX поля недоступны — там сноски остаются сносками.
* **Приложение источников** генерируется из `sources.csv`, и каждая ссылка `[sNN]`
  в тексте резолвится в него. Битая ссылка роняет сборку: в 20-страничном
  документе её не находят глазами.

Техническая страница тихая (`assets/report.css`): тонированная бумага, колонка
62 знака, иерархия кеглем и ритмом. Человеческая (`assets/readout.css`) открывается
цветной обложкой с главным числом. Рисунки у них общие (`assets/figures.css`).

`--shots` снимает готовую страницу на экране компьютера и телефона
(`page_shots.py`), чтобы автор посмотрел на нее до сдачи.

Зависимости: pandoc (обязателен), Chromium/Chrome (для PDF и `--shots`).
"""

from __future__ import annotations

import argparse
import csv
import html
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import build_readout
import i18n
import mermaid_figures
import page_shots
import report_charts

SKILL = Path(__file__).resolve().parents[1]
CSS = SKILL / "assets" / "report.css"
FIGURES_CSS = SKILL / "assets" / "figures.css"

STR = {
    "ru": {"sources": "Источники", "untitled": "без названия", "fig": "Рис. {num}."},
    "en": {"sources": "Sources", "untitled": "untitled", "fig": "Fig. {num}."},
    "zh": {"sources": "来源", "untitled": "无标题", "fig": "图 {num}。"},
}

REPORT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_[a-z]+\.md$")

# WHY: a ready reference.docx would be a binary nobody can review, so pandoc's own styles are patched.
WORD_LOOK = {
    "word/theme/theme1.xml": [(r'<a:latin typeface="Aptos[^>]*>', '<a:latin typeface="Arial"/>')],
    "word/styles.xml": [
        (r'<w:color [^>]*w:themeColor="accent1"[^>]*/>', '<w:b /><w:color w:val="141210" />'),
        (r'(<w:docDefaults>.*?<w:sz w:val=")24(" />\s*<w:szCs w:val=")24', r"\g<1>22\g<2>22"),
        (r'(w:styleId="Title".*?)<w:jc w:val="center" />', r"\1"),
        (r'(w:styleId="Table" .*?)(<w:tblPr>)', r'\1<w:rPr><w:sz w:val="16" /><w:szCs w:val="16" /></w:rPr>\2'),
        (r'(<w:(?:left|right) w:type="dxa" w:w=")108"', r'\g<1>60"'),
    ],
    "word/document.xml": [
        (
            r"(</w:footnotePr>)\s*(</w:sectPr>)",
            r'\1<w:pgSz w:w="11906" w:h="16838" />'
            r'<w:pgMar w:top="1134" w:right="850" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0" />\2',
        )
    ],
}

# Only the standalone headless shell: launching the full Chrome.app on macOS
# steals focus and intercepts Dock clicks while the PDF prints.
PUPPETEER_SHELLS = Path.home() / ".cache/puppeteer/chrome-headless-shell"


class BuildError(Exception):
    pass


def find_report(run: Path) -> Path:
    hits = sorted(p for p in run.glob("*.md") if REPORT_RE.match(p.name))
    if not hits:
        raise BuildError(f"{run} has no file named YYYY-MM-DD_<genre>.md")
    return hits[-1]


def _shell_version(binary: Path) -> tuple[int, ...]:
    # <platform>-<version>/<platform-dir>/chrome-headless-shell, e.g. mac_arm-155.0.8059.84
    tail = binary.parents[1].name.rpartition("-")[2]
    return tuple(int(x) for x in tail.split(".") if x.isdigit())


def find_chrome() -> Path | None:
    shells = [p for p in PUPPETEER_SHELLS.glob("*/*/chrome-headless-shell") if p.is_file()]
    if shells:
        return max(shells, key=_shell_version)
    found = shutil.which("chrome-headless-shell") or shutil.which("chromium") or shutil.which("google-chrome")
    return Path(found) if found else None


def load_sources(run: Path) -> list[dict]:
    path = run / "sources.csv"
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def md_to_html(md_path: Path) -> str:
    """pandoc -> фрагмент HTML. Сноски пока обычные, на поля их уводит postprocess."""
    proc = subprocess.run(
        [
            "pandoc",
            str(md_path),
            "-f",
            "markdown+footnotes",
            "-t",
            "html5",
            "--no-highlight",
            # без этого pandoc переносит строки ВНУТРИ тега (`<a\nhref=...`),
            # и разбор по атрибутам молча теряет часть сносок
            "--wrap=none",
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise BuildError(f"pandoc could not build the HTML: {proc.stderr.strip()[:400]}")
    return proc.stdout


FOOTNOTE_REF = re.compile(
    r'<a\s(?=[^>]*class="footnote-ref")[^>]*?href="#fn(\d+)"[^>]*>.*?</a>', re.S
)
# Контейнер сносок у pandoc меняет ТЕГ между версиями: 2.x и 3.10 дают
# <section class="footnotes …">, а 3.1.x (он же в apt у ubuntu-latest) — <aside>.
# Привязка к <section> означала «сносок нет» на CI при живом документе.
FOOTNOTE_BLOCK = re.compile(
    r'<(section|aside|div)[^>]*class="[^"]*\bfootnotes\b[^"]*"[^>]*>.*?</\1>', re.S
)
# Атрибуты у <li> разнятся по версиям pandoc: 2.x пишет
# `<li id="fn1" role="doc-endnote">`, 3.x — просто `<li id="fn1">`. Привязка к
# точной форме тега давала ноль перенесённых сносок на ubuntu и единицу на macOS.
FOOTNOTE_ITEM = re.compile(r'<li\s(?=[^>]*\bid="fn(\d+)")[^>]*>(.*?)</li>', re.S)
FOOTNOTE_BACK = re.compile(r'<a\s(?=[^>]*class="footnote-back")[^>]*>.*?</a>', re.S)


def sidenotes(body: str) -> tuple[str, int]:
    """Перенести сноски на поле — каждую туда, где стоит её ссылка.

    Это и есть причина выбрать аппарат Тафти: источник виден, не покидая абзаца.
    Возвращает (html, сколько перенесено).
    """
    items = {}
    block = FOOTNOTE_BLOCK.search(body)
    if not block:
        if FOOTNOTE_REF.search(body):
            # Ссылки на сноски есть, а контейнера не видно — значит не совпал
            # разбор, а не «сносок нет». Без этой ветки такой случай возвращал
            # ноль и выглядел успехом (ровно так CI и пропускал pandoc 3.1.x).
            raise BuildError(
                "the text has footnote references but no footnote block was found — "
                "the HTML parsing is broken and every source would be lost silently"
            )
        return body, 0
    for num, content in FOOTNOTE_ITEM.findall(block.group(0)):
        text = FOOTNOTE_BACK.sub("", content)
        text = re.sub(r"</?p>", "", text).strip()
        items[num] = text

    if not items:
        # Блок сносок есть, а разобрать из него нечего — значит сломан разбор,
        # а не документ. Без этого отказа сборка отдаёт «0 сносок» и выглядит
        # успешной ровно там, где потеряла все источники сразу.
        raise BuildError(
            "a footnote block was found but none of its notes was parsed — "
            "the HTML parsing is broken and every source would be lost silently"
        )

    moved = 0

    def swap(m):
        nonlocal moved
        num = m.group(1)
        if num not in items:
            return m.group(0)
        moved += 1
        return f'<aside class="sidenote">{items[num]}</aside>'

    body = FOOTNOTE_REF.sub(swap, body)
    if moved != len(items):
        # Тихая потеря сноски неотличима от её отсутствия: текст выглядит целым,
        # а источник утверждения исчез. Поэтому отказ, а не предупреждение.
        raise BuildError(
            f"the document has {len(items)} footnotes, {moved} were moved to the margin — "
            "the HTML parsing is broken and some sources would be lost silently"
        )
    body = FOOTNOTE_BLOCK.sub("", body)
    return body, moved


SRC_REF = re.compile(r"\[(s\d{2,3})\]")


def link_sources(body: str, known: set[str]) -> tuple[str, list[str]]:
    """Превратить [sNN] в ссылку на приложение. Неизвестный id — собираем и роняем."""
    dangling: list[str] = []

    def swap(m):
        sid = m.group(1)
        if sid not in known:
            dangling.append(sid)
            return m.group(0)
        return f'<a class="ref" href="#{sid}">[{sid}]</a>'

    # Не трогать то, что уже внутри тега (атрибуты, подписи фигур в SVG).
    parts = re.split(r"(<[^>]+>)", body)
    for i in range(0, len(parts), 2):
        parts[i] = SRC_REF.sub(swap, parts[i])
    return "".join(parts), sorted(set(dangling))


def sources_appendix(rows: list[dict], lang: str = "ru") -> str:
    if not rows:
        return ""
    words = STR[lang]
    out = [
        '<section id="sources-appendix">',
        f'<h2><span class="num">A</span>{words["sources"]}</h2>',
        '<dl class="sources">',
    ]
    for r in rows:
        sid = html.escape(r.get("id") or r.get("source_id") or "")
        title = html.escape(r.get("title") or r.get("url") or words["untitled"])
        meta = " · ".join(
            filter(
                None,
                [
                    html.escape(r.get("type") or ""),
                    f"credibility {html.escape(r.get('credibility', ''))}"
                    if r.get("credibility")
                    else "",
                    f"as_of {html.escape(r.get('as_of') or r.get('date') or '')}"
                    if (r.get("as_of") or r.get("date"))
                    else "",
                    f"access {html.escape(r.get('access', ''))}"
                    if r.get("access")
                    else "",
                    f"tier {html.escape(r.get('fetch_tier', ''))}"
                    if r.get("fetch_tier")
                    else "",
                ],
            )
        )
        raw_url = r.get("url") or ""
        url = html.escape(raw_url)
        if build_readout.is_web_url(raw_url):
            link = f'<div class="meta"><a href="{url}">{url}</a></div>'
        else:
            link = f'<div class="meta">{url}</div>' if url else ""
        out.append(f'<dt id="{sid}">[{sid}]</dt>')
        out.append(f'<dd>{title}<div class="meta">{meta}</div>{link}</dd>')
    out += ["</dl>", "</section>"]
    return "\n".join(out)


FIG_TOKEN = re.compile(r"\{\{fig:([A-Za-z0-9_-]+)\}\}")


FIG_PARAGRAPH = re.compile(r"<p>((?:(?!</p>).)*\{\{fig:(?:(?!</p>).)*)</p>", re.S)


def inline_figures(body: str, drawn: dict[str, str]) -> tuple[str, list[str]]:
    """Заменить {{fig:F1}} на рисунок. Неизвестный id — собираем."""
    missing: list[str] = []

    def swap(m):
        if m.group(1) not in drawn:
            missing.append(m.group(1))
            return m.group(0)
        return drawn[m.group(1)]

    # WHY: a <figure> inside a <p> is invalid, the browser closes the paragraph and leaves an empty one behind.
    def split(m):
        return re.sub(r"<p>\s*</p>", "", "<p>" + FIG_TOKEN.sub(r"</p>\g<0><p>", m.group(1)) + "</p>")

    return FIG_TOKEN.sub(swap, FIG_PARAGRAPH.sub(split, body)), sorted(set(missing))


def wrap(body: str, title: str, css: str, lang: str = "ru") -> str:
    # WHY: комментарии CSS остаются в выходном HTML и попадают под хуки на «ё» и тире.
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
{css}
</style>
</head>
<body>
<div class="doc">
{body}
</div>
</body>
</html>"""


def to_pdf(html_path: Path, pdf_path: Path) -> str:
    """Собрать PDF. Пустая строка значит успех, иначе причина отказа."""
    chrome = find_chrome()
    if not chrome:
        return "Chromium/Chrome not found"
    proc = subprocess.run(
        [
            str(chrome),
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            f"file://{html_path}",
        ],
        capture_output=True,
        text=True,
    )
    if pdf_path.exists() and proc.returncode == 0:
        return ""
    tail = (proc.stderr or "").strip().splitlines()[-3:]
    return f"{chrome.name} found, but the run failed (exit code {proc.returncode}): " + " | ".join(tail)


def restyle(docx: Path) -> None:
    with zipfile.ZipFile(docx) as z:
        parts = {name: z.read(name) for name in z.namelist()}
    for name, changes in WORD_LOOK.items():
        text = parts[name].decode("utf-8")
        for old, new in changes:
            text = re.sub(old, new, text, flags=re.S)
        parts[name] = text.encode("utf-8")
    with zipfile.ZipFile(docx, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)


def to_docx(md_path: Path, docx_path: Path, build_dir: Path, tables: dict[str, str]) -> bool:
    """DOCX для правок и согласования, не для чтения: боковых полей в Word нет.

    Сноски здесь остаются настоящими сносками — это честнее, чем сплющить их
    в абзацы посреди текста.
    """
    md = md_path.read_text(encoding="utf-8")
    md = FIG_TOKEN.sub(lambda m: tables.get(m.group(1), ""), md)
    md = mermaid_figures.to_image_refs(md, build_dir)
    tmp = build_dir / "_docx_source.md"
    tmp.write_text(md, encoding="utf-8")
    proc = subprocess.run(
        [
            "pandoc",
            str(tmp),
            "-f",
            "markdown+footnotes",
            "-t",
            "docx",
            "--toc",
            "-o",
            str(docx_path),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print(f"  DOCX not built: {proc.stderr.strip()[:200]}", file=sys.stderr)
        return False
    restyle(docx_path)
    return True


def build(run: Path, formats: set[str], strict: bool = True) -> dict:
    if not shutil.which("pandoc"):
        raise BuildError("pandoc not found — no format can be built without it")
    report = find_report(run)
    report_text = report.read_text(encoding="utf-8")
    lang = i18n.run_lang(run, report_text)
    build_dir = run / ".build"
    build_dir.mkdir(parents=True, exist_ok=True)

    drawn = report_charts.draw_all(run, lang, human=False, number=STR[lang]["fig"])

    # Схемы вырезаются ДО pandoc: иначе ```mermaid уедет в <pre> как код.
    source, dias = mermaid_figures.tokenize(report_text)
    failed_dias: list[str] = []
    if dias and not strict and not mermaid_figures.renderer_available():
        # --no-strict: схема останется кодом в тексте, но документ соберётся
        dias, source_path = [], report
        failed_dias = ["mmdc not found — diagrams left as code"]
    elif dias:
        source_path = build_dir / "_source.md"
        source_path.write_text(source, encoding="utf-8")
        failed_dias = mermaid_figures.render(dias, build_dir, find_chrome())
    else:
        source_path = report

    body = md_to_html(source_path)
    body, moved = sidenotes(body)
    body, missing_figs = inline_figures(body, drawn)
    body, missing_dias = mermaid_figures.inline(body, build_dir, dias, lang)

    rows = load_sources(run)
    known = {r.get("id") or r.get("source_id") for r in rows}
    body, dangling = link_sources(body, {k for k in known if k})
    body += "\n" + sources_appendix(rows, lang)

    problems = []
    if missing_figs:
        problems.append(f"figures absent from figures.csv: {', '.join(missing_figs)}")
    if failed_dias:
        problems.append(f"diagrams mmdc did not render: {', '.join(failed_dias)}")
    if missing_dias:
        problems.append(f"diagrams without SVG: {', '.join(missing_dias)}")
    if dangling:
        problems.append(f"references to missing sources: {', '.join(dangling)}")
    if problems and strict:
        raise BuildError(
            "; ".join(problems)
            + " — a broken reference in a 20-page document is not found by eye, so the build fails"
        )

    css = CSS.read_text(encoding="utf-8") + FIGURES_CSS.read_text(encoding="utf-8")
    title = report.stem
    out = {
        "lang": lang,
        "figures": len(drawn),
        "diagrams": len(dias),
        "sidenotes": moved,
        "problems": problems,
        "files": [],
    }

    html_path = run / f"{report.stem}.html"
    html_path.write_text(wrap(body, title, css, lang), encoding="utf-8")
    out["files"].append(html_path)

    if "pdf" in formats:
        pdf_path = run / f"{report.stem}.pdf"
        pdf_error = to_pdf(html_path, pdf_path)
        if not pdf_error:
            out["files"].append(pdf_path)
        else:
            print(f"  PDF skipped: {pdf_error}", file=sys.stderr)
    if "docx" in formats:
        docx_path = run / f"{report.stem}.docx"
        figs, nums, page = report_charts.open_run(run, lang, human=False)
        tables = {f["fig_id"]: report_charts.as_markdown(f, nums, page) for f in report_charts.in_text(figs)}
        if to_docx(source_path, docx_path, build_dir, tables):
            out["files"].append(docx_path)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Build a run: the technical version (HTML) and the human one (HTML page + full PDF/DOCX)"
    )
    ap.add_argument("run", type=Path, help="run folder")
    ap.add_argument(
        "--formats",
        default="html,pdf,docx",
        help="formats of the human version, comma-separated: html,pdf,docx",
    )
    ap.add_argument(
        "--no-strict", action="store_true", help="do not fail on broken references and figures"
    )
    ap.add_argument("--shots", action="store_true", help="also take pictures of the human page: .build/look-*.png")
    args = ap.parse_args(argv)
    args.run = args.run.resolve()
    strict = not args.no_strict
    try:
        # Техническая версия — для агента и специалиста, ей хватает HTML со
        # сносками на полях. PDF и DOCX теперь несут человеческую версию.
        res = build(args.run, {"html"}, strict=strict)
        human = None
        if (args.run / build_readout.READOUT).exists():
            human = build_readout.build(args.run, set(args.formats.split(",")), strict=strict)
    # Запущенный скриптом, этот модуль — __main__, а build_readout импортирует
    # build_report заново: его BuildError — другой класс, и без второго имени
    # отказ сборки вылетал трейсбеком вместо строки «ОШИБКА».
    except (
        BuildError,
        build_readout.br.BuildError,
        report_charts.FigureError,
        mermaid_figures.MermaidError,
    ) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(
        f"  technical: figures {res['figures']} · diagrams {res['diagrams']}"
        f" · sidenotes {res['sidenotes']}"
    )
    for p in res["files"]:
        print(f"  {p.name}  {p.stat().st_size} B")
    for p in res["problems"]:
        print(f"  ⚠ {p}", file=sys.stderr)
    if human is None:
        print(
            f"  ⚠ no {build_readout.READOUT} — the human version was not built",
            file=sys.stderr,
        )
        build_readout.write_map(args.run, [], res["lang"])
        return 0
    print(f"  human ({human['genre']}): cards {human['findings']} · figures {human['figures']}")
    for p in human["files"]:
        print(f"  {p.name}  {p.stat().st_size} B")
    for p in human["problems"] + human["warnings"]:
        print(f"  ⚠ {p}", file=sys.stderr)
    m = build_readout.write_map(args.run, human["files"], human["lang"])
    if m:
        print(f"  run map: {m.name}")
    page = next((p for p in human["files"] if p.suffix == ".html"), None)
    if args.shots and page:
        shots, troubles = page_shots.shoot(page, args.run / ".build", find_chrome())
        for p in shots:
            print(f"  look at: {p.relative_to(args.run)}")
        for t in troubles:
            print(f"  ⚠ {t}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
