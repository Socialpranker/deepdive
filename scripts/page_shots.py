#!/usr/bin/env python3
"""Pictures of the built page, for whoever wrote it to look at before handing it over.

    python3 scripts/build_report.py <run> --shots

The text checks do not see a heading broken in the middle of a word, an empty cover or a drawing
that says less than the sentence above it. The pictures land in `<run>/.build/look-*.png`: the first
screen of a laptop and of a phone, then the whole page cut into columns. Tablets and narrow windows are
not pictured, only measured: a page wider than the screen is named with the width it was seen at.
"""

from __future__ import annotations

import html
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCREENS = {"desktop": (1440, 900), "phone": (390, 844)}
COLUMNS = {"desktop": (2, 2000), "phone": (5, 1600)}
MEASURED = [(320, 640), (768, 1024), (960, 900), (1180, 820)]
GAP = 24
SCALE = 0.7
SECONDS = 60


def chrome_run(chrome: Path, size: tuple[int, int], address: str, *flags: str) -> str:
    window = f"--window-size={size[0]},{size[1]}"
    # WHY: without this switch the first screen is caught in the middle of the opening animation.
    still = "--force-prefers-reduced-motion"
    base = [str(chrome), "--headless", "--disable-gpu", "--hide-scrollbars", still, "--virtual-time-budget=3000"]
    return subprocess.run([*base, window, *flags, address], capture_output=True, text=True, timeout=SECONDS).stdout


def height_of(chrome: Path, page: Path, screen: str) -> int:
    found = re.search(r'<html[^>]*data-height="(\d+)"', chrome_run(chrome, SCREENS[screen], f"{page.as_uri()}#still", "--dump-dom"))
    return int(found[1]) if found else 0


def cut_off(chrome: Path, page: Path, size: tuple[int, int]) -> str:
    found = re.search(r'<html[^>]*data-over="(\d+)"', chrome_run(chrome, size, f"{page.as_uri()}#fit", "--dump-dom"))
    over = int(found[1]) if found else 0
    return f"on a screen {size[0]} px wide the page is cut on the right by {over} px" if over else ""


def sheet(page: Path, screen: str, height: int, first: int) -> tuple[str, tuple[int, int]]:
    width = SCREENS[screen][0]
    most, tall = COLUMNS[screen]
    tops = [k * tall for k in range(first, first + most) if k * tall < height]
    frames = "".join(
        f'<div style="width:{width}px;height:{min(tall, height - top)}px;overflow:hidden;flex:none">'
        f'<iframe src="{html.escape(page.as_uri())}#still" scrolling="no"'
        f' style="border:0;width:{width}px;height:{height}px;margin-top:-{top}px"></iframe></div>'
        for top in tops
    )
    size = (len(tops) * (width + GAP) - GAP, tall)
    return f'<!doctype html><body style="margin:0;display:flex;gap:{GAP}px;align-items:start;background:#888">{frames}', size


def shoot(page: Path, folder: Path, chrome: Path | None) -> tuple[list[Path], list[str]]:
    for old in folder.glob("look-*"):
        old.unlink()
    if chrome is None:
        return [], ["pictures of the page skipped: Chromium/Chrome not found"]
    try:
        heights = {screen: height_of(chrome, page, screen) for screen in SCREENS}
        jobs = [(folder / f"look-first-{s}.png", SCREENS[s], page.as_uri(), 1.0) for s in SCREENS]
        for screen, height in heights.items():
            most, tall = COLUMNS[screen]
            for n, first in enumerate(range(0, -(-height // tall), most), start=1):
                markup, size = sheet(page, screen, height, first)
                holder = folder / f"look-{screen}-{n}.html"
                holder.write_text(markup, encoding="utf-8")
                jobs.append((holder.with_suffix(".png"), size, holder.as_uri(), SCALE))
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda j: chrome_run(chrome, j[1], j[2], f"--force-device-scale-factor={j[3]}", f"--screenshot={j[0]}"), jobs))
            troubles = [t for t in pool.map(lambda size: cut_off(chrome, page, size), [*SCREENS.values(), *MEASURED]) if t]
    except (OSError, subprocess.TimeoutExpired) as exc:
        return [], [f"pictures of the page skipped: {exc}"]
    finally:
        for holder in folder.glob("look-*.html"):
            holder.unlink()
    shots = [target for target, *_ in jobs if target.is_file()]
    if len(shots) < len(jobs) or not all(heights.values()):
        troubles.append(f"{chrome.name} did not take every picture of the page")
    return shots, troubles
