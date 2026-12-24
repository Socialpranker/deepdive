## Phase 3. Plan

**Model:** `opus` / `medium`. An architectural decision, documents all future choices.

Write to the file `<root>/<slug>/plan.md`. The plan is a document, not a conversation. If it is in chat — it will be lost later.

**Structure of plan.md** — 5 sections: HEADER → SCOPE → STRUCTURE → EXECUTION → TRACKING.

**Template of plan.md** (frontmatter + all sections 0–16, verbatim) — `references/plan_template.md`. Read on entering Phase 3, not earlier.

**Notes on using the template:**

1. **Frontmatter is critical** — machine-readable. Do not shorten the fields.
2. **User context (section 0)** — fill in BEFORE reframing or right after. Without it the rest is up in the air.
3. **Acceptance criteria (section 4)** — the most important. If you cannot formulate what counts as done — do not start the research.
4. **Search map (section 12)** — filled in here, before the gate, so that the user approves what exactly will be searched and where. Run every row of section 9 through `source_dispatch.md`, except the rows graded `none`. Rows → blocks and agents go into section 11.
5. **Notes during research (section 15)** — update during the process, not at the end. This is the documentation of decisions.
6. **Changelog (section 16)** — the user's answer at the gate; for an update also what changed against the previous version.

**Minimal plan.md** (if shallow and the topic is small) — these sections can be omitted:
- 0 (if obvious)
- 5 (if there is no existing)
- 10 (if there are no obvious risks)
- 11 (if a single subtopic)
- 16 (if initial)

But **mandatory:** 2, 3, 4, 7, 8, 9, 12, 13, 14.
