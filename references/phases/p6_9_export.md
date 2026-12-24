## Phase 6.9. Human version and export

**Executor:** `main`, no sub-agent. Read `references/report_export.md` in full before writing: it holds the
template, the core of each genre and the forms of drawings.

1. Write `readout.md` from the template: the answer up to 110 words, a card up to 100. Cut examples and repetition,
   not the conditions of a claim ("Short, but still true"). Fill in `evidence_kind`, `plain` and `detail` in
   `claims.csv` (`source_scoring.md`): the evidence base in the PDF is assembled from them.
2. Write `figures.csv`: the number that carries the answer goes on the cover (row `cover`; `cover: words` only if
   nothing was measured or counted), every card that rests on three or more numbers of one unit gets a drawing. A count
   of our own gets a row in `numbers.csv` with `members`.
3. Plain-language pass over both files, then one `deepdive-verifier` call on the finished text: Layer 3 against the claims
   and quotes, Layer 5 against the request. Fix what drifted, check the changed places again.
4. Build and look:

```bash
uv run scripts/build_report.py <run> --shots
```

Open `.build/look-*.png` with the Read tool, fix the text and `figures.csv`, build again.

**Leaves:** `<date>_<slug>.html` (the page) and `<date>_<slug>_full.{pdf,docx}` for the human, `<date>_<genre>.html` for the
specialist, `README.md` with the map of the folder, pictures of the page in `.build/`.

**Fails on:**
- a `[sNN]` reference that is not in `sources.csv` — in 20 pages nobody finds a broken link by eye;
- a drawing with a `num_id` outside `numbers.csv` — it is not entitled to claim more than the ledger;
- a page without a cover, or without a single drawing while there is something to draw;
- an answer or a card over the limit;
- a mismatch "footnotes N, carried over M" — a silently lost footnote is indistinguishable from its absence.

`--no-strict` is for looking at a draft, not for handing over: it turns broken references, a missing cover or drawing and
long texts into warnings. A number outside the ledger and a lost footnote stop the build anyway.

**Register of the technical report — 15–20 pages for one decision.** `memo.md` stays a separate page:
a single page that will certainly be read does not dissolve in twenty.
