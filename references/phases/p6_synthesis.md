## Phase 6. Synthesis + multi-angle red team

### Orchestration (the main thread reads only this section)

Medium/deep: synthesis runs in the `deepdive-synthesizer` subagent, so that sources, `evidence/` and `blocks/*.md` do not settle in the main thread's window. Shallow: the main thread performs the "Order" below itself.

1. `deepdive-synthesizer`, mode `draft`; brief: run path, depth, date. The main thread does not open `sources/`, `evidence/` and `blocks/` itself.
2. Run the check command from the synthesizer's answer. Red ⇒ one more `draft` with the error text in the brief.
3. Red team per `adversarial_pass.md`: the roles are `deepdive-redteam` with the path to the draft. The main thread triages the findings and writes the log `findings/redteam_<date>.md` (lines `HIGH-1 …`, `MED-2 …`), then the snapshot `cp <date>_<genre>.md findings/draft_pre_remediation.md`.
4. `deepdive-synthesizer`, mode `remediate`, with the path to the log: one remediation of each HIGH in the body of the report (not as a postscript) and `memo.md`. The check command again: it matches each HIGH against the changed section.
5. Of the Phase 6 artifacts the main thread reads only `memo.md`: it is needed for 6.9 and Phase 8.

Steps 1–5 and 7 of the "Order" below are the instruction to the synthesizer, step 6 is for the main thread.

**Input from 5.7:** `same-claim-conflict` verdicts are a disagreement with a PAST research run, and it must get into the report: both positions with their `as_of` and roots, `confidence` no higher than `medium`, without an arbiter — `contested`. The mechanics are the same as for `dissent` in Phase 5, only the opposing side lies in the wiki, not in this run. A cut triggered by `MAX_ADJUDICATED` — as a line in `Cut:` of the memo. See `wiki.md`.

**Model:** the red team goes through `deepdive-redteam`, the model and effort are taken from its frontmatter (Opus 5.5, `high`) in both medium and deep. Synthesis assembly — `sub: deepdive-synthesizer` (`opus` / `high`, its own context). Do not economize on the red team — this is where Haiku/Sonnet do a soft pushback without a real attack on the hypotheses.

**Order:**
1. Re-read ALL `sources/NN.md` with `used: Y`. Do not synthesize from memory. For **deep**: the `findings/` layer is mandatory — synthesis goes from `findings/` + `claims.csv`, a spot check of `sources/NN.md` only on disputed points. For shallow/medium — as before, re-read the used sources in full.
2. Re-read `plan.md` (genre, blocks, §9 hypotheses and areas, §3 Decision Spec, §0 user context) and `claims.csv` (status/confidence of each thesis).
3. Load the needed category files `blocks/*.md` (only those needed for the chosen blocks). Progressively — not all at once.
4. For each hypothesis — collect the supporting/refuting quotes. Optionally move large ones to `findings/FN.md` (see `blocks/close.md`, block Z6).
4.5. **Fix `outline.md`** (medium/deep) — a table `| section | block | claims |` from `plan.md` §8/§11 plus the actual `claims.csv`, that is, from what was really found. It is also the index for the addressed selection at step 5 and the input of three machine checks (`validate_phases.py`: a section without a claim, a nonexistent `claim_id`, **a `triangulated`/`contested` claim outside the report** = synthesis gap). Template and rules — `synthesis_outline.md`.
5. Assemble the draft `<date>_<genre>.md` **section by section per `outline.md`**: for each section pull in only its `claim_id`s from `claims.csv` and its `evidence/CN.md`, not the whole pool (citation accuracy drops where there is the most context — the same principle by which 5.5 does not give synthesis irrelevant quotes, but at the section level). Each block — per the template from its category file. Three cross-cutting synthesis rules (apply to all blocks, not only the TL;DR):
   - **Numbers with a comparison anchor.** A key number without a comparison base is forbidden: "The market is $4.5B" — not enough. "The market is $4.5B — three times smaller than the neighboring segment X, growing three times faster than the industry average" — fits. Anchor: vs base / vs neighbor / vs dynamics over time.
   - **Conditions of applicability.** Each conclusion comes with an explicit "when it holds, when it does not", not a bare statement.
   - **A single run is not a difference.** A number from a single run of one's own measurement is not reported as an established difference ("60 times more expensive") without a confidence interval or an explicit note "single run, no CI". One's own measurement that entered the conclusions carries `caveat: self-reported` (the confidence ceiling is `medium`, see `source_scoring.md`), and all its files share one `root` (one measurement = one voice, not three).
   - **Confidence from claims.csv.** Each TL;DR (F1) item carries its own `confidence` (high/medium/low), taken from the corresponding row of `claims.csv` — not invented by eye during synthesis.
   - **Every row of `plan.md` §9 is closed** (medium/deep, gate `validate_phases.py`): one table row that starts with its id. Hypotheses: `| Hypothesis | Verdict | Support |`, the verdict — confirmed | refuted | partially | little data. Areas of a map: `| Area | Status | Support |`, the status — covered | thin | searched, nothing found. Then the map itself: areas × the columns of §9.
   - **Anti-bias: no measurement — no default.** If the variable on which the choice depends (price at our volume, latency, number of people) is not measured by any source, there is no "default" recommendation: only conditional forks + the cheapest way to learn the variable. Each option is described in its strongest form, as its advocate would describe it. Gate: "по умолчанию" ("by default") in the "Answer" or the "Recommendation" line without `[sNN]` in the same sentence — a `validate_phases.py` error. Benchmark 2026-10-28: 6 of 6 runs advised "Fivetran по умолчанию" ("Fivetran by default") without a single price figure — this is the model's prior opinion, not a conclusion.
   - **Ban on an "it depends" finale.** Research that ends with "it depends on circumstances" is useless by definition. If an unambiguous recommendation is impossible — there must be a conditional one, mapped onto the Decision Spec forks: "priority — cost → X; speed → Y". "It depends" without resolved conditions = an unclosed acceptance criterion, not a finale.
   - Block Z12 `so-what-for-you` (see `blocks/close.md`) is assembled at this same step from `plan.md` §3 (Decision Spec) and §0 (user context) + `claims.csv` — key claims are mapped onto the decision forks (in a map, onto its areas), the applicability ratio is computed; a projection of the conclusions onto the user's case, before `actionable-next-steps`.
6. **Multi-angle red team** (see `adversarial_pass.md`) — draft → claim ledger (an internal list of falsifiable theses for the red team, not to be confused with the file `claims.csv`) → N hostile roles (Skeptic/Contrarian/Gap-hunter/Executor) as `general-purpose` sub-agents → severity triage → ONE round of HIGH remediation → final. Depth gate: shallow=R1 inline, medium=R1+R2+R4, deep=R1+R2+R3+R4. Defects → counter-arguments (`Z1`) + Open Questions; the log in `findings/redteam_<date>.md`. Do not mask disagreement. The 5th adversarial question (see `adversarial_pass.md`): are there numbers without a comparison anchor, conclusions without a Z12 projection, recommendations without trade-off/kill-criteria?
7. **Assemble `memo.md` — a one-page decision memo.** What enters the consumer's process is not a 40-page report but one page; the report is the evidence base under it. Contents: the recommendation (unambiguous or conditional by forks), the resolution of the Decision Spec if-then forks, 3 key numbers with [sNN] and `as_of`, the main risk, next actions, **the "what was cut" line**. For a map, instead of the recommendation and the forks: what the table shows in three lines, the thin and empty areas by name, and which areas to look at first for the reader's next step.

   **The "what was cut" line is mandatory if the run narrowed itself.** Research has two legal ways to quietly shrink the task: a downgrade to shallow (no if-then fork at all) and the no-progress circuit breaker (2 rounds without new information). Both are correct — and both must be loud, otherwise the user gets a lighter version of their question without knowing it. Format — one line:

   ```
   Cut: circuit breaker at round 3 (Q4 "switching cost" without data) · the mode stayed medium.
   ```

   If nothing was cut — write it as `Cut: —`. A metric that can be improved by stopping doing the work is not a metric: the share of `triangulated` grows if hard claims are dumped into Open Questions, so it is read only together with coverage, and a narrowing is announced aloud.

   **The "Not opened" line is mandatory if `blocked.md` is not empty.** A selected and unread source narrows the base the same way a cut round does, so the memo names its number: `Not opened: 7, of which behind a login or subscription: 3 (list in blocked.md)`. The ready line is printed by `scripts/blocked_report.py --research-dir <run>`; the gate checks that the line is present.

   Numbers in the memo obey the fail-closed provenance rule: a number with `origin_kind: unknown`, `chain_len ≥ 2` or without `data_as_of` does not get in here (see `source_scoring.md` "Provenance of a number"); `check_number_provenance.py` checks this by machine. Written AFTER the red team (the HIGH remediation is already accounted for). Always mandatory; in shallow — tiny (5–10 lines). A Phase 6 artifact, checked by the phase-gate.
8. If the system has `anthropic-skills:humanizer-ru` — run the final report through it.
9. Save the final report.
