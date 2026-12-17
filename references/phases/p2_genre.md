## Phase 2. Genre & block selection

**Model:** `sonnet` / `medium`.

After reframing, before the plan — we determine which type of report we are building.

**Steps:**

1. Read `genres.md` — it has the heuristic for choosing the genre from signals in the question.
2. Apply the heuristic:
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

5. Announce to the user in ONE line:
   ```
   "Genre: <genre>. Blocks: <list>. OK?"
   ```
   For example:
   ```
   "Genre: custom (competitors by indicators). Blocks: tldr, scope, data-table,
    profile-card×N, trends, counter-args, open-q, next-research, sources, metadata. OK?"
   ```

6. If the user edits — update the set.

7. Record the final set in `plan.md` (see Phase 3).

**Do not load all the category files `blocks/*.md` at once.** Only those needed for the chosen blocks — after the plan phase.
