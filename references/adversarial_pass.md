# Adversarial pass — multi-angle red team (Phase 6)

## Contents

- 0. Scope (stated honestly)
- 1. Orchestration
- 2. Roles
- 3. Severity triage (structural verdicts, NOT 1–5 scores)
- 4. Link to the rest of the skill

Replaces the single self-critique. Principle: critique is more reliable than
voting and works inside one model family, because the ROLE varies, not the
weights (multi-agent debate; devil's advocate against sycophancy). 1–5 scores are NOT
used — LLM judges have length/position/self-preference bias.

## 0. Scope (stated honestly)

All roles are one model family, so shared blind spots remain.
- CATCHES: overclaim (the source does not prove the thesis), theses with <3 independent
  sources, coverage gaps, an ignored counter-hypothesis, selection bias,
  fitting to the user, numbers without a comparison anchor, conclusions with no projection onto
  the user's case (Z12), recommendations without trade-off/kill-criteria.
- DOES NOT CATCH: shared factual hallucinations (they are correlated). Those are held by
  triangulation (Phase 5) and the optional cross-vendor 6.5.
→ the red team SUPPLEMENTS triangulation, it does not replace it.

## 1. Orchestration

1. Draft: the synthesis model writes `<date>_<genre>.md`.
2. Claim ledger: extract the key falsifiable theses + their links to sources/NN.md.
3. Launch IN PARALLEL (in one message), one sub-agent per role:
   - subagent_type = deepdive-redteam (read-only, Opus, effort high; a judgment
     task, not a search task — finder ≠ fixer: it makes no edits to files).
   - input: path to the draft + the sources/ folder + role prompt + output schema.
   - roles do NOT see each other (independent context).
   - model: `deepdive-redteam` (Opus, high) for medium and deep; shallow — R1 inline on `main`.
4. Triage: merge defects, dedupe, severity (section 3). Log `findings/redteam_<date>.md`, one line per finding: `HIGH-1 <role>: <defect>`, `MED-2 …`, `LOW-3 …`. Then a snapshot of the draft: `cp <date>_<genre>.md findings/draft_pre_remediation.md`.
5. Closing round, then remediation — ONE of each (a cap against an endless loop):
   - The closing round (`phases/p6_synthesis.md`, "Orchestration" step 4) reads the open pages that answer a HIGH or an open question, up to 10, and records every gap in `findings/closing.csv`.
   - HIGH → fix the body section where the wrong thesis stands, and every place where it is repeated (TL;DR/"Answer", the verdict table, confidence), with what the round found. An explicit caveat in the section itself is for a gap the round tried and could not close, or one that needs money, people, a measurement or closed data.
   - MED → into counter-arguments / caveats.
   - LOW → optional.
   There is NO recursive red-teaming of the fixes; closing a HIGH is visible in the report diff.
   **A postscript "the corrections below take priority" is forbidden.** N4 and N6 (2026-10-28) appended the remediation at the end but left the TL;DR and verdicts as they were: the report contradicted its own audit, and a reader of the first page got the refuted version.
6. Finder ≠ fixer: the synthesis model (chairman) fixes, not the same role.
7. Output: the `## Adversarial review` section in the report — a registry only, with no new claims: `- HIGH-1 → §<section heading>[, §<another>]: what was changed` or `- HIGH-2 → Open Questions: why it was not closed`. `validate_phases.py` checks every HIGH from the log against this registry and verifies that the named section differs from `findings/draft_pre_remediation.md`.

## 2. Roles

Gate: shallow = only R1 inline (no sub-agent); medium = R1+R2+R4+R5 (R5 — if `claims.csv` has at least one row with `dissent` ≠ `-` or status `contested`); deep = R1+R2+R3+R4+R5 mandatory.

R1 — Skeptic / fact-checker:
  "A hostile reviewer. For each key thesis find: (a) support from <3
  independent sources of different types; (b) overclaim; (c) numbers/dates/names without a
  reference to sources/NN.md; (d) differences derived from a SINGLE run of
  our own measurement and presented as established ('X is 60 times more expensive than Y'), without
  a confidence interval or an explicit 'single run' mark; (e) if our own
  measurement went into the conclusions — read the experiment's CODE, not only its
  result: the number may be an artifact of the test bench itself (a constant inside the
  measured block, a detector tuned on its own fixtures); (f) if the run has
  found.csv — every sentence that says only, nobody, nothing exists, a free
  niche: look for a row that refutes it, including rows marked adjacent and off
  whose description says otherwise. A direct row nobody read that may refute the
  sentence is HIGH, closed by reading its page. Without found.csv such a sentence
  must say what it rests on ('none of the 30 sources we read'). Rows:
  thesis → defect → severity → how to close it. Do not praise."

R2 — Advocate of the opposing hypothesis:
  "Build the strongest case AGAINST the main conclusion. What would refute it? Did
  we look for that? What alternative explains the facts equally well? Finish with CONCRETE
  opposition queries — they go into the stop-criteria."

R3 — Gap hunter + anti-sycophancy:
  "What is absent but relevant to the decision? Check: (a) fitting to the user's
  expectations; (b) selection bias (all sources of one type/camp);
  (c) uncovered stakeholders/scenarios/costs/risks; (d) whether there are numbers without a
  comparison anchor (a bare "$4.5B" with no base), conclusions with no projection onto the user's
  case (the Z12 so-what-for-you block is empty or perfunctory), recommendations
  without trade-off/kill-criteria."

R4 — Executor (a test of applicability, not of the text):
  "You are the consumer from the Decision Spec (plan.md §3: who reads it and what they do next).
  EXECUTE the decision using ONLY the report and memo.md: go through every if-then
  fork and try to make a choice. Every place where you get stuck is a finding: the
  needed number is missing; there is no recommendation; a recommendation without conditions of applicability;
  a fork that cannot be resolved from the collected data. A map has no forks: take the step
  that §3 names under "The reader can" with the filled table in hand; an empty area or cell
  you need for it is a finding, a missing recommendation is not. Plus a hedge lint on memo.md and the TL;DR:
  every occurrence of evasive wording ("may help", "worth considering",
  "in some cases", "potentially", "it depends" with no resolved conditions)
  is a finding: either make it concrete (direction + magnitude
  + condition + date), or honestly move it to Open Questions. Do not judge style — judge whether
  the consumer can take their next step from this document."
  Difference from R3(d): R3 looks for gaps in the text; R4 simulates execution — it starts from
  the Decision Spec forks, not from the report, so it catches non-executability that
  reading does not show.

R5 — Minority advocate (mandatory for deep, recommended for medium):
  "You defend a lone source against the consensus. Read `claims.csv` and take
  every row where `dissent` ≠ `-`, plus every source whose position did NOT make it into
  the report. For each: (a) build the strongest version of the minority position; (b) name
  what must be true for it to be right and the majority wrong; (c) check whether
  the majority reduces to one root or one discovery path — then it is not a
  majority but one voice in three copies; (d) separately check numerical theses:
  whose source is closer to the producer of the number (`origin_kind`, `chain_len`), not to its
  retelling. Your directive: **the group's consensus is not an argument**, and your
  private information may be decisive. Do not soften: if after checking the
  minority is right, say plainly that the report's conclusion must change."
  Why a separate role. R1 (Skeptic) is tuned against credulity — it demands MORE
  confirmations. But there are two epistemic failures, and they are opposite: the first punishes
  excess credulity, the second requires believing a lone voice against the majority
  (Anthropic Frontier Red Team, 13.08.2026: the "hidden profile" task does not saturate
  even for top models — discussion converges on what everyone already knows). One
  skepticism regulator fixes one thing and breaks the other; R1 and R5 are two regulators with
  opposite settings, and they cannot be combined in one agent.

## 3. Severity triage (structural verdicts, NOT 1–5 scores)

| Severity | Criterion | Action |
|---|---|---|
| HIGH | a load-bearing thesis with <3 sources; OR overclaim; OR a strong unrefuted counter-finding | blocks the final → the closing round; a caveat only if it could not close the gap |
| MED  | a secondary thesis with weak support; selection bias; an uncovered cost/stakeholder | into counter-arguments / caveats |
| LOW  | wording, a weak hedge, a small gap | optional |

## 4. Link to the rest of the skill

- stop-criteria: R2's opposition queries = fulfilment of "≥1 targeted search for the opposition".
- blocks/close.md: defects → counter-arguments + Open Questions (a HIGH without closure → Open Questions "not enough data"); numbers-without-anchor / empty-Z12 / recommendations-without-trade-off from R3(d) → edits to blocks F9/Z12 or the matching N/A blocks of the synthesis, not a separate section.
- plan.md risk register: unresolved HIGHs.
- refresh_targets.md: R2's counter-hypotheses → hypotheses-to-track.
- claims.csv: HIGH defects about overclaim/<3 sources overlap with status ≠ triangulated — the red team may highlight a row that the gap wave (Phase 5) did not close.
- R5 findings: a confirmed minority position → the `claims.csv` row is moved to `contested`, both positions go into the report with an explicit basis for the choice (see the dissent rule in `source_scoring.md`). If R5 showed that the majority reduces to one root or one discovery path, that is a HIGH: the status was issued by mistake, recompute the triangulation instead of appending a caveat. **Fixing the ledger to suit the report is not allowed in the reverse direction either:** lowering the `credibility` of the dissenting source so that the dissent rule does not fire is fitting.
- R4 findings: a Decision Spec fork that cannot be resolved from the data (in a map: the step from §3 that cannot be taken with the table) → HIGH (closing round, or an explicit blocked); hedge language in memo/TL;DR → MED (make it concrete or move it to Open Questions). Phase 8 (`decision_walkthrough.md`) inherits unresolved R4 findings as candidates for `blocked` — the walkthrough must not "open" them again.
