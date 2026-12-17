## Phase 6.9. Report export

**Executor:** `main`, no sub-agent. Mechanical assembly, no substantive decisions.

```bash
uv run scripts/build_report.py <run>
```

Builds `<date>_<genre>.md` into HTML, PDF and DOCX from a single source. In full —
`references/report_export.md`. Here — what the phase must leave behind and what it fails on.

**Leaves:** `<date>_<genre>.html`, `.pdf`, `.docx` in the run folder; figure SVGs in `.build/`.

**Fails on:**
- a `[sNN]` reference that is not in `sources.csv` — in 20 pages nobody finds a broken link by eye;
- a figure referencing a `num_id` outside `numbers.csv` — a chart is not entitled to claim more than the ledger;
- a mismatch "footnotes N, carried over M" — a silently lost footnote is indistinguishable from its absence.

`--no-strict` lifts the first two failures, but not the third.

**Register — 15–20 pages for one decision.** `memo.md` stays a separate page:
a single page that will certainly be read does not dissolve in twenty.
