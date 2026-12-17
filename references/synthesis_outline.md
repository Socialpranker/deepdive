# Synthesis outline — Phase 6, steps 4.5–5

Read in Phase 6 (medium/deep). Answers two questions: what to write per section and
how not to lose what was collected on the way into the report.

## Why a separate artifact when there is a plan

`plan.md` §8/§11 fixes the blocks and the subtopic mapping **before** the search. By Phase 6
something else is known: what was actually found, what was triangulated, what stayed `contested`.
A synthesis that goes straight from the plan writes a report about what was intended; a synthesis that goes from
`claims.csv` writes about what was found. `outline.md` is the plan brought in line with the
ledger, and at the same time a machine-readable map by which each section is written.

Revising the structure during the search is a legitimate operation (`phases/p4_search.md`, "Dynamic
outline revision", Phase 4, expensive-class budget). Here the result of that
revision is **fixed** in a checkable form.

## Format

```markdown
# Outline — <slug>
mode: medium

| section | block | claims |
|---|---|---|
| TL;DR | F1 | CL1; CL4; CL7 |
| How it works | E3 | CL2; CL3 |
| Comparison of approaches | C1 | CL5; CL6 |
| Counterarguments | Z1 | CL8 |
| Open questions | Z2 | — |
```

- One row = one report section. Row order = section order.
- `block` — the id of a block from `blocks/` (F1, E3, C1, Z1…), so that the template is taken from
  the category file rather than invented.
- `claims` — `claim_id`s separated by `;`. An empty cell (`—`) is allowed only for sections
  that by definition carry no claim: Z2 Open Questions, Z3 next research.
  Any substantive section without a `claim_id` is prose with no ledger behind it.

## Three machine checks (`validate_phases.py`)

| Check | What it catches |
|---|---|
| the section has ≥1 `claim_id` | a paragraph written "from oneself", with no row in the ledger |
| the `claim_id` exists in `claims.csv` | a reference to a claim that was renamed or never created |
| every `triangulated`/`contested` claim is mapped | **synthesis gap** — found, confirmed, not carried into the report |

The third is the only one that catches the loss of *work*, not a recording error: the class
"retrieval worked, organization failed". On deep it is a blocker, on medium a loud
warning (a medium run may legitimately move part of what it found into Open
Questions, but must do so explicitly, not silently).

A claim deliberately left out of the report is closed in one of two ways:
a row in Z2 Open Questions (and then it is mapped to the Z2 section) or by lowering its
status in the ledger if it actually did not hold up. Silent disappearance
is not an option.

## Writing by section, not by pool

Step 1 of Phase 6 rereads all `used: Y` sources — that stays: without the overall picture
the structure cannot be chosen. But **writing** a section while holding the whole pool in context means
writing it at the weakest attention: the more text in the window, the lower the accuracy
of citation, and citations are what the whole skill answers for.

Order per section:

1. Take its `claim_id`s from `outline.md`.
2. Pull ONLY those rows of `claims.csv` and the corresponding `evidence/CN.md`
   (relevant-only quotes, already filtered by Phase 5.5).
3. Write the section by the template of its block.
4. Move on to the next one. Not "collect everything and then lay it out".

This is the same principle as in 5.5 (do not give the synthesis anything irrelevant), applied at
the section level. `sources/NN.md` is opened selectively — at a disputed place, not as the
main input: that is what `evidence/` exists for.

## Anti-patterns

- ❌ An outline rewritten from `plan.md` §8 without checking against `claims.csv` — then it is not
  an index but a copy of the plan, and the synthesis gap is not visible.
- ❌ An "Other"/"Miscellaneous" section with a list of homeless claims: that is not placement, it is a
  dump. Either the claim carries a section, or it goes to Z2 with a reason.
- ❌ One `claim_id` in every section in a row: a sign that the claim is too general —
  split it in the ledger, do not smear it across the report.
- ❌ Writing by sections but pulling all of `evidence/` for each one — then the saving of
  attention does not happen, and the check passes.
- ❌ Appending a claim to the outline after the section is written, so that the gate turns
  green. The gate checks that the map matches the ledger; fitting the map to text that is already
  written is exactly what it protects against.
