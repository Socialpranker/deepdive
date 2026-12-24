# Decision Walkthrough — Phase 8

## Contents

- Mechanics
- Artifact `<slug>/application.md`
- Global ledger — `~/.claude/research/applications_ledger.csv`
- Anti-patterns
- Phase 8 checklist

The final phase: the report is not "discussed" but **executed right now**. Applicability
is not asked about — it is tested by doing: the agent walks the user through the if-then forks of
the Decision Spec (Phase 1, `plan.md` §3), and either the decision is made, or it becomes
visible what is missing. This is the answer to the main failure of research: a methodologically clean
report that led nowhere because nobody tried to apply it.

**Mandatory at ALL depths** (`depth_gate: shallow`). Shallow is a truncated version:
one fork, 2 minutes. Model: main thread, opus/high — the quality of the questions here is as
critical as in reframing; this is a dialogue with the user, not a background task.

## Mechanics

Input: `memo.md` (Phase 6), `plan.md` §3 (Decision Spec), `claims.csv`, the final report.

1. **Open the memo.** Show the user the recommendation and the forks in one message — they
   respond to the grilling looking at the digest, not leafing through 40 pages.
2. **Walk through the forks one at a time** (one branch at a time, until resolved):
   > Fork 1: "if the research shows X → I do A". The research showed: <conclusion in one
   > line> [s03][s11], confidence high. Does the fork trigger? Your decision?
   Wait for the answer before the next fork. Not in a batch.
3. **Three outcomes per fork:**
   - **Decision made** → record the choice + a concrete next action with a date.
   - **Blocked by data** ("I can't decide because I don't know Z") → this is a
     concrete gap: one targeted gap wave (the Phase 5 mechanics, `deepdive-fetcher` on the hole,
     **max 1 round**) → return to the fork. The report is fixed, not mourned.
     Not closed — honestly `blocked: <what is missing>` in application.md.
   - **"Don't know / later"** → `deferred`, no pressing. This is a diagnostic, not a failure
     of the phase: if the user does not know why they commissioned it, that is a signal that the Decision Spec
     of Phase 1 was a formality. Offer once: narrow the question and re-prove it, or
     explicitly acknowledge the run as "curiosity". Record the answer, do not push further.
4. **Relevance interrogation** (1–2 questions after the forks, no more):
   - "If there were no report — what would you do instead?" (the "was there any point" test)
   - (if there are open questions / a risk register) "What of the unresolved blocks
     application right now?"
5. **Write `application.md`** (template below) and add a row to the global ledger.

**A map has no forks.** Show the filled table and walk the reader's next step from `plan.md` §3 ("pick three areas to pilot"): which areas are covered, which are thin, which were searched and are empty; which one to open deeper. A deeper look is the same gap wave, max 1 round, or a new run on that area. In `application.md` the verdict table gets one row per area the user reacted to.

## Artifact `<slug>/application.md`

```markdown
---
status: applied | partial | deferred | unused
date: 2026-XX-XX
applicability_ratio: 0.72        # claims mapped to forks / all key claims (from Z12)
---

# Application — <slug>

## Decision Spec (snapshot from plan.md §3)
Decision: <...>  Consumer → step: <...>
Forks: if <X> → <A>; if <Y> → <B>

## Verdict on forks
| Fork | Research showed | User's decision | Next action + date |
|---|---|---|---|
| X→A | X confirmed [s03][s11] | accepted: A | <action, deadline> |
| Y→B | not enough data (the gap wave did not close it) | blocked: <what is missing> | — |

## If there were no report
<the user's answer verbatim — this is a calibration of value, not rhetoric>

## Unused claims
<claims from Z12 not mapped to any fork — candidates for cutting from the scope of
the next research on this topic>
```

`status`: `applied` — ≥1 fork resolved into a decision; `partial` — part decided, part
blocked; `deferred` — the user postponed; `unused` — honestly recorded that there is
no application. **The gate (validate_phases.py) requires the file to exist with any
status** — not a decision made: autonomous runs are not blocked on a human,
the walkthrough in the user's absence writes `deferred` with prepared forks.

## Global ledger — `~/.claude/research/applications_ledger.csv`

```csv
slug, date, decision_spec, status, applicability_ratio
payments-provider-iskra, 2026-07-26, Y, applied, 0.83
edge-computing-map, 2026-07-20, N, unused, 0.20
```

One row per run, appended after application.md is written. Read by Phase 1 of the
next research: ≥2 in a row `unused`/`deferred` → show the user the pattern
("the last N researches did not lead to a decision — how is this one different?"). A chronic
failure of applicability is cured only by compounding, between runs.

## Anti-patterns

- ❌ Dumping all the questions in a batch. One fork at a time, wait for the answer.
- ❌ Pressing a user who honestly said "I don't know". One attempt with
  an offer to narrow — then `deferred` and full stop.
- ❌ Answering the forks FOR the user ("I think you would choose A"). The point of the phase is
  that a human verbalizes the application; an application thought up by the agent is the same
  dead report, only with an extra section.
- ❌ Skipping the phase "because it's obvious anyway". If it's obvious, the walkthrough takes two
  minutes and confirms it in writing in application.md.
- ❌ More than one gap wave per fork. Not closed after a round — `blocked`, honestly.
- ❌ Forgetting the ledger. Without a row in the ledger the next run will not see the pattern.

## Phase 8 checklist

- [ ] memo.md shown to the user before the questions
- [ ] Every Decision Spec fork resolved: accepted / blocked (after ≤1 gap wave) / deferred
- [ ] The "if there were no report" question asked (except in the truncated shallow — optional there)
- [ ] `application.md` written with status and applicability_ratio
- [ ] A row added to `~/.claude/research/applications_ledger.csv`
