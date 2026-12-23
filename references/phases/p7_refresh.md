## Phase 7. Refresh targets generation (medium/deep — mandatory)

**Model:** `sonnet` / `medium`. A mechanical pass over the final report that extracts entities, numbers, hypotheses.

**Why:** this file is the **entry point for future `update <slug>` runs**. Without it every update spends time re-discovering "what to track in this topic at all".

**Steps:**
1. Read the final `<date>_<genre>.md` + `plan.md`.
2. Extract **entities** from blocks M2 (profile-cards), M5 (white-spaces), C1-C5 (compare matrices): specific companies/projects with URLs.
3. Extract **numbers** from blocks N1-N8: specific FRED series IDs, World Bank indicators, industry estimate refs.
4. Extract **topic markers** from the plan: GitHub topics from awesome_lists_registry discovery, OpenAlex concept IDs.
5. Extract the **rows of section 9** (`H…`, `Q…`) from plan.md with the final verdict or status from the report; thin and empty areas go first.
6. Write to `<root>/<slug>/refresh_targets.md` using the **Z11** template from `blocks/close.md`.

**Refresh candidates — additional source:**

- **Carry-forward deviations.** Read `deviations.md` for `not_pursued` records with a
  `carry_forward` field; each is a first-class refresh-target candidate (an angle the
  search loop identified but could not pursue within budget/depth).

**Output:** the file `refresh_targets.md` next to `plan.md`. Used by later `update <slug>` runs — see `refresh_protocol.md`.

**Anti-patterns:** see block Z11 in `blocks/close.md`.
