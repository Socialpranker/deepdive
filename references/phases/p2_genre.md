## Phase 2. Genre & block selection

**Model:** `main` / `medium`.

After reframing, before the plan — we determine which type of report we are building.

**Steps:**

1. Read `genres.md` — it has the heuristic for choosing the genre from signals in the question.
2. Start from the purpose set in Phase 1: decide → decision, check → validation, map → landscape, or custom when the rows are not players. Then refine by the heuristic:
   - "how it works" → explainer
   - "which to choose, X or Y" → decision
   - "map", "who makes it" → landscape
   - "is it true", "does it work" → validation
   - open-ended, a series of questions → qa
   - "by indicators", a mix, non-standard → custom

3. For a standard genre — take the block preset from `genres.md`.

4. For custom — assemble the list of blocks:
   - Base scaffolding: `tldr`, `scope` (if boundaries matter), `counter-arguments`, `open-questions`, `next-research`, `map-of-sources`, `metadata`.
   - A heuristic by signals in the question (see the `genres.md` table "Block selection heuristic").
   - If the question is hybrid (e.g. "how it works + which to choose") — combine blocks from both genres.

5. Record the set in `plan.md` §7 and §8 (Phase 3). Do not ask for a separate confirmation: the user sees the result in words on the card at the gate ("What you will get", `plan_gate.md`) and corrects it there.

**Do not load all the category files `blocks/*.md` at once.** Only those needed for the chosen blocks — after the plan phase.
