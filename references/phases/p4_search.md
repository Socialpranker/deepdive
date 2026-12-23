## Phase 4. Search

**Model:** main thread `sonnet` / `medium`. Sub-agents — **different models** by subtask type (see `model_routing.md` section "Routing for sub-agents"): web/news/api-direct → `haiku`, academic/long-source → `sonnet`, heavy reasoning subtask → `opus`.

**Phase 4 is an orchestrator-driven loop, not a single salvo.** Round 1 executes the
approved plan (the search map). After *every* round the orchestrator evaluates the
aggregated results and may spend a bounded *deviation* to launch another round. The
plan stays authoritative as the starting point; deviations are bounded and recorded.

**Phase 4 = 4 steps in strict order (Round 1):** Search map → Candidates and selection → Fetch → Save. Do not launch without the map: the search will be chaotic.

### 4.0 Take the approved search map

The search map (`plan.md` section 12) was built in Phase 3 and approved at the gate. Before launching sub-agents:

1. Redo the dispatch (`source_dispatch.md`) for the rows the user changed at the gate.
2. For a row with no strong channel run the Discovery patterns (GitHub topics, awesome-lists registry, HuggingFace, PyPI/npm, data portals) and **record what you found** under "Discovery executed".
3. A row found necessary later goes into sections 9 and 12 first and only then into a search; tell the user about it in one line.

**Output 4.0:** every row of section 9 except `none` has a row in section 12. Without it 4.1 does not launch.

### 4.1 Candidates → selection → reading (medium/deep)

We select broadly and cheaply, read narrowly and deeply. Benchmark 2026-10-28: 6 of 6 runs read 16–19 sources from the first queries, Academic 0, 3–4 types.

**Objects first** (only when `plan.md` §3 names `Objects:`). The main thread builds the list before any other search:

- Run the queries of row `OBJ`: `uv run scripts/found_objects.py search --research-dir <run> --in appstore --country us "<query>" "<query>"`. Every result becomes a row of `found.csv`; what the script has no catalogue for goes in with `add` (`source_dispatch.md`, "Where objects are listed"). Then "alternatives to <name>" for the two or three closest.
- A `closed-list:` from §3 has nothing to search for: enter every member with `add --via closed-list`, mark it `direct`, go on to reading.
- `mark` every row: `direct` does the job from `Objects:`, `adjacent` does a part of it or does it for other people, `off`, `dup`.
- Go on with new queries, each with another verb or another word for the thing, until two in a row bring no new `direct` row. One dry query proves nothing: in the run of 2026-12-23 the third was dry at 79 direct apps, and the next ten brought 44 more. If the words run out first, note in `plan.md` §15 that the list is incomplete.
- From here on every agent that meets an object missing from the list adds it (`add --via web`), including the ones named inside a "best of" article: the article is one source, the ten things in it are ten objects.
- For reading take the direct ones first, the closest and the heaviest: ≥12 on medium, ≥20 on deep, or all of them if there are fewer, inside the same number of pages; in `candidates.csv` they get `sphere=object`. A page about an object that lives at another address (a country's law, a firm in a register) is linked with `mark s12=O7`.
- `status` prints the direct ones nobody has read. "Nobody", "only" and "empty" are written only against this list.

The academic quota is off when §9 has no `H` rows, and an object's own page is not vendor material for the quota. If the pages cannot be opened or one register page answers for all: `quota_waiver: objects — <why>`.

1. **Query matrix** before searching: start with the literal queries of section 12, then fill the empty cells. Rows — spheres (academic, primary, media, expert, practice), columns — stance toward the row's claim (for / against / neutral). Queries in EN and in the language of the user's market. One cell — 1–2 queries.
2. **Candidate pool** — `deepdive-fetcher` in candidates-only mode (`explore-haiku` has no WebSearch), only WebSearch and APIs, no WebFetch: 60–100 rows (deep ≥100) in `candidates.csv`, columns `url,title,snippet,channel,sphere,stance,vendor,round,target,selected`. ≥1 call to an academic API is mandatory (`api_sources/academic/`: openalex, semantic_scholar, arxiv, crossref; `channel` = the API name). Snowball goes here too: references and "cited by" of the 2–3 best candidates through OpenAlex/Semantic Scholar.
3. **Selection for reading** — the main thread works from the table, not from the texts: medium 25–30, deep 35–45, `selected=Y`. Reading quotas (gate `validate_phases.py`):

   | Sphere | Source `type` | Minimum |
   |---|---|---|
   | science | Academic | 2 |
   | primary sources (docs, standards, regulators) | Primary | 3 |
   | media | Industry-media / General-media | 2 |
   | expert articles and blogs | Expert-blog | 2 |
   | practice (incidents, forums, issues) | Forum | 2 |
   | against the claim | `hypothesis_evidence: contradicts` for any row, `H1` or `Q3` | 3 |
   | vendor (`caveat: vendor`, including a competitor's marketing) | — | no more than half |

   Retellings of one `root:` count as one source for the quotas. If a quota cannot be closed honestly (there is no science on the topic) — `quota_waiver: <key> — <why>` in `plan.md`, added **after** selection: the reason refers to something that is not in `candidates.csv`. Budget is not a reason. `count`, `candidates`, `round2` are not waived at all; the validator prints the other keys. The gate then warns instead of blocking, and the caveat goes into "What we don't know".
4. **Reading** — `deepdive-fetcher` (haiku) gets a list of selected URLs and an id range, not the topic: it searches only to replace a dead URL. Then `sonnet`/low, in batches of 5–8 files, fills in `## Analysis` in each (`source_scoring.md`, the file template); without the card the validator warns.
5. **A second round is mandatory**: after the first reading name the variable the decision depends on (from the Decision Spec forks: price at our volume, latency, number of people), or for a map the rows that are still open, **deep** ones first, and add ≥5 candidates with `round=2`, `target=<variable or row id>`. If a measurement is found — read it outside the quotas.

Shallow: the main thread does WebSearch+WebFetch itself and writes `sources/NN.md`, without `candidates.csv` and quotas.

### 4.2 Fetch & Dedup

- **Every selected URL goes first through `fetch_source.py`**, as a separate simple command (`references/fetch_ladder.md`): `uv run scripts/fetch_source.py <URL> -o <run>/.fetch/sNN.md --meta <run>/.fetch/sNN.json`. The script saves the full page text, and for DOI, PubMed, arXiv, GitHub and Discourse forums it goes to the open copy itself: full text in Europe PMC, the open version per OpenAlex, the arXiv PDF, the raw GitHub file, the forum's `/raw/<id>`. WebFetch returns a retelling, not the text, so quotes from it cannot be checked: use it only when the script did not get the page, and then the source has `text: -`.
- After writing the source files: `scripts/stamp_sources.py --research-dir <run>` (download fields from the json), `scripts/build_sources_csv.py --lint <files>`, `scripts/check_source_quotes.py <files>`. A quote that is not found — rewrite it verbatim from `text:` or delete it.
- For APIs from `api_sources/` — Bash + curl + jq if the response is large, otherwise WebFetch.
- If the source is behind a paywall and the wrapper did not find an open copy — the paywall fallback protocol in `channels.md` (preprint → archive → researchgate → …; pirate mirrors are not used).
- Cover ≥3 channels of different types for diversity of methodology (a Phase 5 triangulation requirement).
- Dedup by URL and by content (if two links lead to the same report — keep one with the better scoring).

#### Fetch ladder

The two-tier `fetch_source.py` (http → browser), open copies, exit codes, feed fallback instead of a dead
HTML, PDF handling, `main_content_only` as a prompt injection sanitizer — in full in
`references/fetch_ladder.md`.

### 4.2b What was not opened

After reading a round: `scripts/blocked_report.py --research-dir <run> --write`. It collects into `blocked.md` everything selected and not read: thin sources, `selected=Y` rows from `candidates.csv` without a file, downloads with a `verdict` other than `ok`. Each row has a next step.

- **The app's built-in browser**, main thread only (a subagent does not get it): up to 10 rows important for the decision, open through `mcp__Claude_Browser__navigate` and read with `mcp__Claude_Browser__get_page_text`. Save the text to `<run>/.fetch/sNN.md` via Write, in the source `fetch_tier: browser-pane`, `text: <run>/.fetch/sNN.md`, `access` by what you saw. The browser executes JavaScript and passes part of the anti-bot protection that an HTTP request does not pass.
- Do not bypass a captcha, a Cloudflare check or an account login. If the page asks for a login or a subscription: the row stays in the list with the note "user login needed". Show this list to the user in one line in the round report, it does not block the work.
- Rows that never opened stay in `blocked.md`; in Phase 6 their number goes into `memo.md` as a "Not opened: …" line (`p6_synthesis.md`), otherwise the gate fails.

### 4.3 Save sources

- Each source found → a separate file in `sources/SNN_<slug>.md` with a filled-in frontmatter: `channel:`, `access:`, `subquestion_ids: [Q1, Q3]`, `credibility/recency/bias`.
- No "we'll collect at the end" — write immediately after dedup.
- If a source covers several sub-questions — list all of them in the frontmatter via `subquestion_ids:`, do not duplicate the file.

**Output Phase 4 (Round 1):** the filled-in `sources/` folder + the updated `sources.csv` + "open gaps" flags in plan.md for sub-questions where ≥3 sources of different types could not be gathered.

### Round structure

1. **Round 1 = the plan.** Phase 4.0 (take the search map) → Phase 4.1 (candidate pool,
   selection by quotas, fetchers on the selected URLs) → 4.2 (dedup) → 4.3 (save sources). This always runs.
2. **Each sub-agent emits a `signals` block** in its JSON (in addition to sources):

   ```json
   {
     "subquestion_id": "Q3",
     "round": 1,
     "sources": [ ... ],
     "signals": {
       "empty_result":       { "fired": true,  "detail": "0 relevant hits on `academic`" },
       "unexpected_finding": { "fired": false, "detail": null },
       "contradiction":      { "fired": false, "detail": null },
       "citation_lead":      { "fired": true,  "detail": "S07 cites Gartner 2024, no link" }
     }
   }
   ```

   Sub-agents signal **generously** (high recall). They report observations; they do
   NOT decide to deviate.

3. **Cheap goal-check (after every round, `haiku` / low — before the Opus pass):** a
   non-thinking evaluator scores each subquestion against its *goal* (the "refuted if /
   closed when" cell of its row in `plan.md` section 9), not its sources.
   For every `subquestion_id` it emits a one-line `goal_status`:

   ```json
   { "subquestion_id": "Q3", "goal_status": "partial",
     "missing": "have the 2024 figure, no primary source and no pre-2020 baseline to compare" }
   ```

   `goal_status ∈ {met, partial, unmet}`; `missing` is a concrete gap phrase when not
   `met`. This is deer-flow's non-thinking evaluator: a Haiku pass that *names the gap*
   so the expensive Opus evaluation below works from a diagnosis instead of deriving one
   from scratch, and so the next round's dispatch targets the named gap rather than
   re-searching the whole subquestion. It decides nothing — it only labels. The Opus
   pass and the circuit breaker read these labels; a round where every subquestion is
   `met` and no trigger is justified ends the loop.

4. **Orchestrator evaluation (after every round, `strong` tier / Opus):**
   - Aggregate all sub-agent JSON for the round.
   - **Cross-agent contradiction scan** (cheap tier): scan the whole pool for sources
     that conflict — this catches contradictions no single sub-agent can see (each
     sees only its own subquestion).
   - Opus reviews flags + scan + aggregated output and selects which triggers are
     *justified* (strict precision — a sub-agent's `unexpected_finding` is a candidate,
     not an automatic spend).
   - **Trajectory sanity-check (cheap tier):** before pursuing an `unexpected_finding`
     or `citation_lead`, verify the *intermediate claim* that triggered it is itself
     backed by a real source. A round seeded by an unsupported intermediate claim
     compounds hallucination downstream (trajectory error) — drop the trigger and flag
     the originating source instead of spawning a search on a phantom.
   - **Query mutation (cheap tier):** aggregate the sub-agents' `query_performance`
     rows (see `subagents_v2.md`). For subquestions whose queries came back
     noise/empty, the next round's dispatch mutates the wording deliberately —
     RU↔EN language switch (Russian-relevant topics are invisible to English-only
     queries and vice versa), operators (`site:`, `filetype:pdf` for reports, quoted
     exact phrases, date ranges), practitioner vs academic terminology — instead of
     re-running the wording that already failed.
   - **Novelty rate (saturation signal):** share of the round's take that is
     genuinely new to the pool — new URL AND new `root:` AND new claim. Record the
     number in `deviations.md`. Novelty below ~20% is saturation: prefer ending the
     loop over spawning another round even if a justified trigger remains (record it
     as `not_pursued: saturation`). This is the graded companion to the binary
     no-progress circuit breaker below.
   - For each justified trigger, if budget for its class remains AND depth < limit:
     classify cheap/expensive, debit the counter, write a `deviations.md` record,
     and launch the next round. Otherwise write a `not_pursued` record.
5. **The loop ends** when no justified trigger remains, OR both budgets are exhausted,
   OR the depth limit is reached, OR the novelty rate signals saturation (step 4),
   OR the **no-progress circuit breaker** fires (see below). Then proceed to Phase 5.

### Round workspace — rebuild, not accumulation (`state.md`, medium/deep)

Sub-agents write to files, only index lines go to the main thread — but between rounds
the orchestrator keeps dragging the whole history (agents' JSON, goal-check, triggers,
contradiction scan) and by the third round decides "where next" in a window where the past
rounds have displaced the current instruction.

**Rule:** before each next round the main thread REWRITES (does not
append to) `state.md` — `## Known` (statuses of sub-questions as links to
`claim_id`/`[sNN]`) · `## Gaps` · `## Next`, budget ≤6 KB — and plans the round from
it, not from the transcript. The archive does not go anywhere: `sources/`, `deviations.md`,
`plan.md` §15. This does not cancel the ban on exchanging findings: the next round's agent
gets its own hole from `Gaps`, not others' `Known`. The template and anti-patterns —
`subagents_v2.md` ("Round workspace").

### Triggers (4) and their classes

| Trigger | Class | Meaning |
|---|---|---|
| `empty_result` | cheap (self-correction) | a planned channel returned nothing relevant |
| `citation_lead` | cheap (self-correction) | a source cites an unreachable primary source |
| `unexpected_finding` | expensive (scope-expansion) | an important angle outside the plan surfaced |
| `contradiction` | expensive (scope-expansion) | sources conflict |

*Self-correction finishes already-planned work (doesn't change scope) → generous
budget. Scope-expansion departs from the approved plan → hard ceiling.*

### Budget & depth (by research depth)

| Depth | cheap | expensive | depth (nesting) limit |
|---|---|---|---|
| shallow | 2 | 0 | 1 |
| medium | 4 | 1 | 1 |
| deep | 8 | 3 | 2 |

- `shallow expensive = 0`: a shallow `unexpected_finding`/`contradiction` is recorded
  `not_pursued: budget_exhausted`, never run. Self-correction still works on shallow.
- **Depth** = how many deviation-spawned rounds deep the current round is (Round 1 =
  depth 0). A deviation from a depth-limit round cannot spawn another.
- Debit is atomic, orchestrator-only, before launching the next round.

### No-progress circuit breaker

Budget/depth bound *how much* the loop may spend; the circuit breaker bounds *spinning
in place*. A deviation round can fire a trigger, cost budget, and return nothing the
pool didn't already have — two of those in a row means the loop is stuck, not
progressing. Stop before it drains the rest of the budget on a phantom.

**Rule:** after each deviation round the orchestrator (cheap tier) computes that round's
**progress delta**. A round makes progress if it added ≥1 *new* source (a URL not
already in `sources.csv`) OR resolved a triggering signal (an `empty_result` that now
has hits, a `citation_lead` whose primary was reached, a `contradiction` now
adjudicated). A round that adds only duplicate/near-duplicate sources and resolves
nothing is a **no-progress round**. **Two consecutive no-progress rounds → break the
loop immediately**, regardless of remaining budget or depth.

On break: record it in `deviations.md` (`type: circuit_breaker`, which rounds stalled,
which triggers were left unpursued) and carry the unresolved triggers into **Open
Questions** in the report (they are genuine gaps, not silent skips). Do not keep
re-launching the same starved subquestion hoping for a different result — one honest
"could not resolve within budget" beats three identical empty rounds.

Round 1 never counts toward the breaker (it *is* the plan, always executed). The
counter resets on any progress round, so alternating progress/no-progress does not
trip it — only a genuine two-round stall does.

### `deviations.md`

Written beside `plan.md` / `sources/`. One record per *considered* trigger (both
`pursued` and `not_pursued` — **exhausted budget/depth still leaves a record; never a
silent skip**), plus a `type: circuit_breaker` record if the no-progress breaker fired.
Phase 6 audits it; Phase 7 reads `not_pursued`/`carry_forward`.

### Dynamic outline revision (ScaffoldAgent)

The plan's block/outline (Phase 2 genre + `plan.md` §8) is the *starting* structure,
not a cage. If a round's aggregated evidence shows the planned outline no longer fits —
a whole dimension surfaced that no block covers, or a planned subtopic came back empty
across rounds — the orchestrator may spend **one expensive-class** deviation to revise
the outline: add/drop/reorder blocks, update `plan.md` §8 + §11, and record it in
`deviations.md` (`type: outline_revision`, before/after, reason). Gate: medium ≤1,
deep ≤2, shallow never (fixed outline). Don't silently rewrite structure — every
revision is a recorded, budgeted decision, same as any deviation. This keeps the report
shape adaptive to what the evidence actually is, not what we guessed at Phase 2.
