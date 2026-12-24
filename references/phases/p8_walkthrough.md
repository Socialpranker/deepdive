## Phase 8. Decision walkthrough (always mandatory, including shallow)

**Model:** main thread, `opus` / `high` — the quality of the questions is critical, as in Phase 1.

The report is not "discussed" but executed: the agent shows `memo.md` and walks
the user through the if-then forks of the Decision Spec one at a time — "the research showed X [s03][s11]
— does fork A trigger? your decision?". Outcomes per fork: **accepted** (decision + next
action with a date) / **blocked by data** (one targeted gap wave, max 1 round →
a second pass, if not closed — honestly `blocked`) / **deferred** (`deferred`, no
pressing). A map has no forks: walk the reader's next step over the covered, thin and empty areas. Full mechanics, the `application.md` template, the global ledger and anti-patterns
are in `references/decision_walkthrough.md`.

**Output:** `<slug>/application.md` (any status — the gate requires the file, not an accepted
decision) + a row in `~/.claude/research/applications_ledger.csv`.

## Checklist after Phase 8

- [ ] **ALL acceptance criteria from plan.md (section 4) are met** — each checkbox has evidence (a file, script output)
- [ ] All `sources/NN.md` have a correct frontmatter (scoring, channel, access filled in)
- [ ] `sources.csv` is updated, total recalculated
- [ ] `claims.csv` is filled — every row has a status; rows that are not triangulated went through the gap wave (see Phase 5, max 2 rounds) and are honestly marked `data-insufficient` if not closed
- [ ] No thesis with `confidence: high` violates the primary-first rule (without a primary source confidence ≤ medium)
- [ ] `plan.md` has `status: completed`
- [ ] `plan.md` section 15 (notes) is finalized — all important observations are documented
- [ ] `<date>_<genre>.md` is assembled from all blocks in `plan.md` → `blocks:`
- [ ] All required blocks for the genre are present (see `genres.md`)
- [ ] Every statement has a link to a specific [sNN] or is marked `[unconfirmed]`
- [ ] Channel coverage ≥3 different types (see plan.md section 14)
- [ ] Multi-angle red team is done (roles per the depth gate), Z1 counter-arguments are written, the log `findings/redteam_<date>.md` is created
- [ ] The outcome tables are filled — every row of plan.md section 9 (`H…`, `Q…`) has a verdict or a status
- [ ] The risk register from plan.md (section 10) is checked — risks that materialized are marked, did the mitigation work?
- [ ] Open questions are listed (Z2)
- [ ] Next research suggestions — 2–3 items (Z3)
- [ ] If update mode: the changelog (plan.md section 16) is finalized
- [ ] If there is `memory/` — memory candidates are proposed
- [ ] **`refresh_targets.md` is generated** (Phase 7, for medium/deep) — entities/numbers/hypotheses/topic markers are filled per the Z11 template
- [ ] **`memo.md` is assembled** (Phase 6, always) — a recommendation without "it depends", forks, 3 numbers with [sNN]+as_of, a risk, next actions; for a map, instead of the recommendation and the forks, what the table shows and the thin and empty areas
- [ ] **Decision walkthrough is done** (Phase 8, always) — forks are resolved (accepted/blocked/deferred), `application.md` is written with status and applicability_ratio
- [ ] A row is added to `~/.claude/research/applications_ledger.csv`
- [ ] Files are saved, the path is shown to the user as a markdown link
