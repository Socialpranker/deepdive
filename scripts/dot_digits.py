#!/usr/bin/env python3
"""A number drawn with an exact number of dots: 128 is laid out from 128 of them.

Every dot can then stand for one found object, so the figure on the cover is the data and
not a decoration beside it. 71% is laid out from 100 dots, 71 of them filled. Digits are bars
on a grid, like on a scoreboard; the search goes over stroke widths and digit sizes, and
rounded corners take up the last few dots.
"""

from __future__ import annotations

import functools

# WHY: below 48 dots the strokes are one dot thin and the number stops being the loudest thing on the
# page; above 400 a dot is smaller than 3 px on a phone and nobody can point at it.
SMALLEST, LARGEST = 48, 400

STROKES = ((1, 1), (2, 1), (2, 2), (3, 2), (3, 3), (4, 3), (4, 4))
TALLEST = 33

Cell = tuple[int, int]


def _digit(ch: str, w: int, h: int, post_w: int, bar_h: int) -> tuple[set[Cell], list[Cell], list[Cell]]:
    def bar(y: int, x0: int = 0) -> set[Cell]:
        return {(x, y + j) for j in range(bar_h) for x in range(x0, w)}

    def post(x: int, y0: int, y1: int) -> set[Cell]:
        return {(x + i, y) for i in range(post_w) for y in range(y0, y1)}

    def hole(y0: int, y1: int) -> list[Cell]:
        wide_enough = right - post_w >= 4 and y1 - y0 >= 2
        return [(post_w, y0), (right - 1, y1), (right - 1, y0), (post_w, y1)] if wide_enough else []

    right, low, mid = w - post_w, h - bar_h, (h - bar_h) // 2
    hook = bar_h + max(1, round((mid - bar_h) * 0.55))
    tl, tr, bl, br = (0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)
    waist = mid + (bar_h - 1) // 2
    left_post, right_post = post(0, 0, h), post(right, 0, h)
    if ch == "0":
        return bar(0) | bar(low) | left_post | right_post, [tl, br, tr, bl], hole(bar_h, low - 1)
    if ch == "1":
        flag_w = max(1, post_w - (post_w > 2))
        flag = {(x, y) for x in range(flag_w) for y in range(flag_w - x, flag_w + bar_h)}
        return post(flag_w, 0, h) | flag, [], []
    if ch == "2":
        cells = bar(0) | post(0, 0, hook) | post(right, 0, mid + bar_h) | bar(mid) | post(0, mid, h) | bar(low)
        return cells, [tl, tr, (w - 1, mid + bar_h - 1), (0, mid)], [(right - 1, bar_h), (post_w, low - 1), (post_w, mid + bar_h), (right - 1, mid - 1)]
    if ch == "3":
        cells = bar(0) | post(0, 0, hook) | right_post | bar(mid, max(1, w // 3)) | post(0, h - hook, h) | bar(low)
        return cells, [tr, br, tl, bl, (w - 1, waist)], [(right - 1, bar_h), (right - 1, low - 1)]
    if ch == "4":
        return post(0, 0, mid + bar_h) | bar(mid) | right_post, [], [(post_w, mid - 1)]
    if ch == "5":
        cells = bar(0) | post(0, 0, mid + bar_h) | bar(mid) | post(right, mid, h) | post(0, h - hook, h) | bar(low)
        return cells, [(w - 1, mid), br, bl], [(right - 1, mid + bar_h), (right - 1, low - 1)]
    if ch == "6":
        cells = bar(0) | left_post | bar(mid) | post(right, mid, h) | bar(low) | post(right, 0, hook)
        return cells, [tl, br, bl, tr, (w - 1, mid)], hole(mid + bar_h, low - 1)
    if ch == "7":
        foot, steps = max(1, w // 4), max(1, h - bar_h - 1)
        leg = {
            (min(max(round(right + (foot - right) * k / steps) + i, 0), w - 1), bar_h + k)
            for k in range(h - bar_h)
            for i in range(post_w)
        }
        return bar(0) | leg, [tr], [(right - 1, bar_h), (0, bar_h)]
    if ch == "8":
        cells = bar(0) | bar(mid) | bar(low) | left_post | right_post
        return cells, [tl, br, tr, bl, (0, waist), (w - 1, waist)], hole(bar_h, mid - 1) + hole(mid + bar_h, low - 1)
    cells = bar(0) | post(0, 0, mid + bar_h) | bar(mid) | right_post | bar(low) | post(0, h - hook, h)
    return cells, [br, tl, tr, bl, (0, mid + bar_h - 1)], hole(bar_h, mid - 1)


@functools.lru_cache(None)
def _faces() -> list[tuple[int, int, int, int, dict]]:
    out = []
    for post_w, bar_h in STROKES:
        for w in range(2 * post_w + 1 + (post_w == 1), 6 * post_w + 5):
            for h in range(3 * bar_h + 4, TALLEST + 1):
                if not 0.44 <= w / h <= 0.8:
                    continue
                digits = {}
                for ch in "0123456789":
                    cells, outer, inner = _digit(ch, w, h, post_w, bar_h)
                    fillable = post_w > 1 and bar_h > 1
                    digits[ch] = (
                        cells,
                        [p for p in dict.fromkeys(outer) if p in cells],
                        [p for p in dict.fromkeys(inner) if p not in cells and 0 <= p[0] < w] if fillable else [],
                    )
                out.append((w, h, post_w, bar_h, digits))
    return out


@functools.lru_cache(None)
def layout(n: int, text: str = "") -> tuple[list[Cell], int, int] | None:
    if not SMALLEST <= n <= LARGEST:
        return None
    best = None
    for w, h, post_w, bar_h, digits in _faces():
        parts = [digits[ch] for ch in text or str(n)]
        full, can_cut, can_fill = (sum(len(p[k]) for p in parts) for k in range(3))
        if not full - can_cut <= n <= full + can_fill:
            continue
        cut = min(can_cut, full - n + can_fill)
        fill = n - full + cut
        off_shape = abs(w / h - 0.6) * 6 + abs((post_w + 0.35 * bar_h) / w - 0.42) * 7
        thin = (w == 2 * post_w + 1) * 0.5 + (post_w == 1) * 0.6
        uneven = (can_cut - cut) * 0.16 + min(fill, can_fill - fill) * 0.1
        score = off_shape + thin + uneven
        if best is None or score < best[0]:
            best = (score, post_w, h, cut, fill, parts)
    if best is None:
        return None
    _, post_w, h, cut, fill, parts = best

    def corners(kind: int, k: int) -> set[tuple[int, Cell]]:
        in_turn = [(q, c) for i in range(8) for q, p in enumerate(parts) for c in p[kind][i : i + 1]]
        return set(in_turn[:k])

    gone, added = corners(1, cut), corners(2, fill)
    gap = max(1, (post_w + 1) // 2)
    out: list[Cell] = []
    x = 0
    for q, (cells, _, _) in enumerate(parts):
        shape = {c for c in cells if (q, c) not in gone} | {c for k, c in added if k == q}
        out += [(x + i, j) for i, j in sorted(shape)]
        x += max(i for i, _ in cells) + 1 + gap
    return out, x - gap, h
