# Subagents v2 — parallel search through the Agent tool

## Contents

- Architecture
- Which subagent_type
- Which model to choose (model routing)
- Parallelism
- Sub-agent prompt — template
- After the sub-agents return — what the main thread does
- Anti-patterns
- When NOT to launch sub-agents

Applies in **medium** (2–3 sub-agents) and **deep** (4–5) modes.

`<SKILL_DIR>` = the absolute path to the skill, usually `$HOME/.claude/skills/deepdive` (the main thread expands `$HOME` and substitutes it at call time). Paths to skill files in agent briefs are written as `<SKILL_DIR>/…`.

## Architecture

```
Main thread (assistant):
  - builds the plan, splits the topic into subtopics
  - assigns each agent a range of source numbers (s01-s09, s10-s19, ...)
  - launches the sub-agents in ONE message (parallel)
  - receives ONLY index rows for sources.csv (URL/title/type/date/scores/
    subquestion_ids/file) — not the full texts
  - merges sources.csv, deduplicates by URL across ranges
  - fills claims.csv from the index rows + the claimed claims
  - triangulates over claims.csv, synthesizes

Sub-agent (subagent_type=deepdive-fetcher, its own range NN):
  - reads its prompt (including the pinned range of numbers)
  - does WebSearch + WebFetch
  - scores each source on the scale itself (no separate scoring pass — H7)
  - WRITES the full sources/NN_slug.md files in its own range (Write — in parallel,
    without conflicts, because the ranges do not overlap)
  - returns to the main thread ONLY the index rows (compact — the full source
    texts do not pass through the main context)
```

This way the main thread is not bloated with raw source texts (only compact index rows), and the parallel writes of `sources/NN.md` do not conflict, because each agent has its own non-overlapping range of numbers.

## Which subagent_type

- **`deepdive-fetcher`** — the default for fetch+save (Phase 4.1; Haiku, tools WebSearch/WebFetch/Read/Write/Bash/Glob/Grep, maxTurns 40). `Write` is needed so the agent saves `sources/NN.md` itself in its own range of numbers instead of passing the full texts back to the main thread. Each agent gets an explicit range: agent #1 → `s01-s09`, #2 → `s10-s19`, and so on (see the prompt template below, the `SOURCE ID RANGE` field).
- **`explore-haiku`** (read-only, Haiku) — only for pure discovery reconnaissance WITHOUT saving files (for example, Phase 3.5 capability discovery or a preliminary scan of "how much material is there at all" before deciding to split into subtopics). `Explore`/`explore-haiku` does not write files; as soon as the agent needs to write `sources/NN.md`, it is `deepdive-fetcher`.
- **`deepdive-scout`** (Haiku) and **`deepdive-redteam`** (Opus, high, read-only) — specialized deepdive agents; launch red team only as `subagent_type: deepdive-redteam`.
- **`Plan`** — NOT for search. Do not use it in deepdive.

## Which model to choose (model routing)

Before launching sub-agents read `model_routing.md`: it holds the phase × subtask → executor matrix, and this excerpt is incomplete without it.

Short excerpt for Phase 4.1 (launch sub-agents):

| Sub-agent subtask type | Executor | Model / Effort |
|---|---|---|
| Web search + metadata (web-general/news/forum) | `deepdive-fetcher` | haiku / medium (frontmatter) |
| Read long source + extract quotes | `deepdive-fetcher` | haiku / medium (1M window) |
| Academic / preprint-servers | `deepdive-fetcher` | haiku / medium |
| API-direct (curl + jq) | `deepdive-fetcher` | haiku / medium |
| Code analysis (clone + grep) | `deepdive-fetcher` collects facts and paths, conclusions — `main` | haiku / medium |
| Heavy reasoning subtask | `main` | — |

**Default if unsure** → `deepdive-fetcher`.

The model and effort of `deepdive-fetcher` are recorded in its frontmatter; the call does not pass them, so the setting lives in one place. Escalation after Haiku failed on quality — `general-purpose` with explicit `model: "sonnet"`, `effort: "high"`, see `model_routing.md` "How to pass the model". A `stop_reason: refusal` is not escalated to another model, see `model_routing.md` "Cyber and bio topics".

```
Agent({
  subagent_type: "deepdive-fetcher",   // fetch+save needs Write, see above
  description: "...",
  prompt: "..."
})
```

## Parallelism

In one assistant message — ALL Agent calls at once.

If there are 4+ sub-agents — launch with `run_in_background: true`:
- Real parallelism, not a queue.
- A notification as each one finishes — no polling needed.
- You can start assembling results as they arrive.
- Caveat: background subagents get a reduced set of tools — before launching a fetch in the background, check that the needed Write/WebFetch are available; if not checked, launch in the foreground.

If there are 2 sub-agents — no background needed (faster per round).

## Sub-agent prompt — template

**Source of the prompt content.** The sub-agent prompt is **NOT written from scratch** — it is assembled from the finished `plan.md`:

- `SUBTOPIC` ← the planned subtopic (from `plan.md` section 11 — the "Subtopics ↔ Blocks mapping" table)
- `BLOCKS THIS SUBTOPIC FEEDS` ← from the same table (which blocks we collect for)
- `ROWS TO CLOSE` ← from `plan.md` sections 9 and 12 (only the rows of this subtopic): the claim or area, its "refuted if / closed when", and what must be found
- `CHANNELS TO USE` ← from `plan.md` section 12, the search map the user approved: channels laid out into **primary / secondary / fallback** with literal queries. The sub-agent does NOT choose channels itself — it follows the map.
- `STAT-SOURCES TO USE` ← from the same section 12 → stat sources (specific files from `stat_sources/`)
- `API ENDPOINTS TO USE` ← from the same section 12 → specific APIs from `api_sources/` (noting which auth env vars are needed)
- `DISCOVERY EXECUTED` ← from section 12: what was already found through the awesome-lists registry / GitHub topics / HuggingFace — the sub-agent can rely on it and not repeat discovery in vain
- `CRITICAL GAPS` ← from section 12 → critical gaps to address for this subtopic
- `SOURCE ID RANGE` ← the range of source numbers pinned to this agent, assigned by the main thread BEFORE launch: agent #1 → `s01-s09`, #2 → `s10-s19`, #3 → `s20-s29`, and so on (a step of 9-10 numbers with a margin). The ranges do not overlap — this removes conflicts during parallel writes of `sources/NN.md`.

This way the main thread does not duplicate the work of the plan and keeps things transparent: the user sees in plan.md exactly the same brief as the agent.

Each prompt is **self-contained** — the sub-agent does not see the context of the main dialogue.

**Prompt language.** If the subtopic is English-language sources (international institutions, tech, academic) — write in English. If the Russian segment — in Russian. The quality of the sub-agent's answers is better when the prompt language matches the language of the sources.

### EN template

```
CONTEXT: We are researching <main_question>. This is the deepdive workflow,
medium/deep depth, with structured JSON output requested.

YOUR SUBTOPIC: <narrow subtopic — what THIS agent looks for, not the whole theme>

YOUR SOURCE ID RANGE: s<NN>-s<MM> (e.g. s10-s19). Use ONLY these numbers for the
files you write. Do not reuse a number outside your range — other agents are
writing in parallel with their own ranges.

BLOCKS THIS SUBTOPIC FEEDS:
- <block-id>: <what data the block needs>
- <block-id>: <what data the block needs>
(from plan.md section 11 — subtopic↔blocks mapping)

ROWS TO CLOSE (only the rows of THIS subtopic, from plan.md sections 9 and 12):
- H1: <claim>. Refuted if: <condition>. Find: <the object: a number with its unit, a clause, a product with a study>
- Q3: <area>. Closed when: <condition>. Find: <the object>
A row is done when its condition is met or when its queries came back empty; an
empty row goes into `gaps` with the queries you tried.

SOURCING STRATEGY (approved search map — DO NOT re-pick):
- Primary channel: <channel-name> — <what specifically>
  Queries: `<literal query>` · `<query for the opposite result>`
  Specific endpoints: <api_sources/.../X.md> if api-direct
- Secondary channel: <channel-name> — <what>
  Query template: `<...>`
- Fallback channel: <channel-name> — only if primary/secondary fail

See <SKILL_DIR>/references/channels.md for query patterns, paywall fallback protocols, limitations.

DISCOVERY ALREADY EXECUTED (from plan.md section 12):
- <awesome-list or repo found at dispatch step — start there, don't rediscover>
- <huggingface/kaggle dataset already identified>
- <github topic search result>
(if none — discovery wasn't run for this subquestion; you may run it but flag it)

STAT-SOURCES TO USE (if relevant):
- `stat_sources/<path>.md` → <source name> for <metric>
- `stat_sources/<path>.md` → <source name> for <metric>

Direct these sources for quantitative claims. Use the URLs/queries from those files.

STANCE (read before you start):
A source can be unreliable, and every source has interests of its own. Popularity
is not evidence and agreement between sources is not evidence either — ten pages
can agree because they copied one press release. As you read, actively look for
CONTRADICTIONS between sources and ask of each: who produced this material, who
paid for it, and would they publish the opposite finding? Record what you find in
the fields below; do not silently pick a winner.

TASK:
1. Search using the channels above. For 5-10 sources total across all channels.
   Different source types: Primary, Academic, Industry-media, General-media,
   Expert-blog, Forum, Opposition.
2. For each source — read it (WebFetch) and extract:
   - If WebFetch comes back THIN — under ~500 chars of main text, no quotable
     passage, or a block/consent/paywall page — run the ladder RIGHT THEN, as a
     standard step, not as an exception:
     `uv run <SKILL_DIR>/scripts/fetch_source.py <URL> -o <run>/.fetch/NN.md --meta <run>/.fetch/NN.json`
     Record `fetch_tier:` from the metadata in the source frontmatter.
   - 2-4 key direct quotes (verbatim, with location/page if possible)
   - Author, publication date, source type. `type` is a STRICT enum — copy ONE
     of these seven verbatim, never invent a label or a variant spelling:
     Primary | Academic | Industry-media | General-media | Expert-blog | Forum | Other.
     Triangulation counts DISTINCT types, so a free-form label silently inflates
     type diversity and turns a one-type claim into a "triangulated" one.
   - How it relates to each row (supports / contradicts / neutral). For an area,
     `contradicts` means: it failed, was withdrawn or showed no effect
3. Score each source YOURSELF on three axes 1-5 (no separate scoring pass follows —
   you are the one who read it, you score it):
   - Credibility: 5=primary/peer-review, 4=industry-authority, 3=quality general media,
     2=expert blog, 1=forum/anon
   - Recency: 5=<1yr, 4=1-3yr, 3=3-5yr, 2=5-10yr, 1=>10yr (unless historical topic)
   - Bias: 5=neutral/scientific, 4=industry-neutral, 3=mainstream with known slant,
     2=lobbyist, 1=propaganda
4. Include at least 1-2 sources representing opposition or criticism of the
   dominant view in this subtopic: the stop criteria require an analysed opposition
   search, and red team has nothing to test without it. If you cannot find any,
   say so explicitly.
5. WRITE the full source file yourself: `sources/<id>_<short-slug>.md` using the
   template in `<SKILL_DIR>/references/source_scoring.md`, with complete frontmatter (channel, access,
   scores, subquestion_ids) and verbatim quotes. Never write a source with fewer
   than 2 verbatim quotes: run the ladder first. If the ladder ends in auth-wall /
   anti-bot, write it with `access: closed` and only what the snippet gave — such a
   source cannot be a triangulation leg. Use ONLY ids from your assigned
   range (see YOUR SOURCE ID RANGE above).
   Fill the `root:` field while reading (see source_scoring.md "Provenance"):
   `own` if the source produced its material itself; a short stable id of the
   underlying material it retells (e.g. `press-release-acme-2026-03`,
   `study-smith-2024`) otherwise; `unclear` if you cannot tell where the data
   comes from. Ten articles retelling one press release are ONE voice — the
   triangulation rule counts distinct roots, so this field is not optional.
   If several sources retell the SAME underlying material, they must carry the
   BYTE-IDENTICAL root string — otherwise root dedup silently fails.
   Own measurements (a lab run, benchmark, or experiment you executed) all share
   ONE root `own-lab-<slug>`, however many files the results are split across —
   three slices of one run are one voice, not three.

   Also fill `discovery_path:` — HOW you reached this source: `<channel>|<exact
   query string>|<language>` (e.g. `web-general|EU vertical farming yield 2025|en`,
   or `api-direct|FRED:CPIAUCSL|-` for a registry pull). Two sources found by the
   same query in the same channel are ONE sampling of one index, however different
   they look; triangulation counts distinct discovery paths as its fourth
   condition, so a copy-pasted value here inflates independence.

   For any source carrying a NUMBER you expect to use, also fill:
   - `origin_kind:` — one of `measurement` | `registry` | `filing` | `survey` |
     `model-estimate` | `secondary` | `unknown`. What KIND of act produced the
     number, not who republished it.
   - `origin_url:` — URL of the document that PRODUCED the number (the filing, the
     dataset, the paper with methodology). Not the page you read it on, unless
     that page is itself the producer. `-` if you could not find it.
   - `data_as_of:` — the date of the DATA (`2025-Q3`, `2024-12`), not the
     publication date of the article. A number whose data date you cannot
     establish is a number you must mark `unknown`.
   - `chain_len:` — `0` if this source produced the number itself, `1` if it
     retells the producer directly, `2+` if it retells a retelling.
   Do not guess these to look complete: `unknown` / `-` is a valid, useful answer
   and is treated as a quarantine flag downstream. A fabricated `origin_url` is
   far worse than an honest `-`.
6. For each claim/thesis this subtopic supports, note it as a candidate row for
   `claims.csv` (claim text, row id from ROWS TO CLOSE, which source ids back it, source
   types, whether at least one is Primary — the "primary_source" flag).

OUTPUT FORMAT — write the JSON below to `<run>/agent_reports/<subtopic-id>.json`
(strict JSON, compact index rows, NOT full source text — that already lives in the
files from step 5). Your final chat reply is ≤15 lines: the JSON file path, counts
(sources kept / claim_candidates / systems), top-3 gaps, opposition found yes/no.
Do NOT paste the JSON into the reply — measured: replies with the JSON inline ran
19–24k chars each (~10k tokens of the main thread), replies with a line limit 3–5k.

JSON file content:

{
  "subtopic": "<this subtopic>",
  "summary": "<3-5 sentence summary of what you found>",
  "source_index": [
    {
      "id": "s07",
      "url": "https://...",
      "title": "...",
      "type": "Primary|Academic|Industry-media|General-media|Expert-blog|Forum|Other",
      "channel": "<channel-name-from-channels.md>",
      "date": "YYYY-MM-DD or YYYY",
      "credibility": 5, "recency": 4, "bias": 4, "total": 13,
      "root": "own | <root-id> | unclear",
      "discovery_path": "<channel>|<exact query>|<lang>",
      "caveat": "- | vendor | self-reported | disputed:sNN",
      "origin_kind": "measurement|registry|filing|survey|model-estimate|secondary|unknown",
      "origin_url": "https://... or -",
      "data_as_of": "YYYY-QN or YYYY-MM or -",
      "chain_len": 0,
      "subquestion_ids": ["Q2"],
      "file": "sources/07_<slug>.md"
    }
  ],
  "claim_candidates": [
    {
      "claim": "<one-line thesis>",
      "hypothesis": "H1",
      "sources": ["s07", "s09"],
      "source_types": ["Primary", "Industry-media"],
      "primary_source": true,
      "as_of": "2025-Q3 or -",
      "dissent": ["s12"]
    }
  ],
  "contradictions": [
    {
      "about": "<what the sources disagree on, one line>",
      "sides": {"sNN": "<what this source claims>", "sMM": "<what that one claims>"},
      "resolvable": "yes|no|unclear",
      "note": "<if one side is primary/methodologically stronger, say which and why>"
    }
  ],
  "opposition_found": true,
  "opposition_summary": "<if true: what the opposition argues, otherwise null>",
  "gaps": ["<what you searched for but did not find>"],
  "query_performance": [
    {"query": "<exact query string>", "channel": "<channel>", "yield": "used|noise|empty"}
  ]
}

`query_performance`: one row per distinct query you actually ran. `yield`: "used" —
produced at least one source you kept; "noise" — hits, but nothing worth keeping;
"empty" — no relevant hits. The orchestrator uses this to mutate next round's
queries (language switch, operators, terminology) instead of re-running what failed.

`contradictions`: report every disagreement you found, INCLUDING ones where a single
source contradicts several others. Do NOT resolve a disagreement by majority and
report only the winner — a lone regulatory filing outranks three articles retelling
each other, and the ledger, not you, decides. If you found no contradictions at all
in a contested topic, say so explicitly in `gaps` — it usually means you only read
one side.

`dissent` (inside `claim_candidates`): ids of sources you read that CONTRADICT this
claim. Leave `[]` only if you actually looked for opposing sources under this claim.

CONSTRAINTS:
- Maximum 10 sources. Quality over quantity.
- Do not spawn subagents. Stop rule: 5 queries in a row without a new source → return the list of gaps and stop.
- Quotes must be VERBATIM. Do not paraphrase.
- If a source is paywalled / inaccessible — note it in `gaps` and try alternative.
- Do not use bash/curl to bypass WebFetch. The one sanctioned ladder is
  `uv run <SKILL_DIR>/scripts/fetch_source.py <URL> -o <run>/.fetch/NN.md --meta <run>/.fetch/NN.json`
  — it is the STANDARD second step, not an exception. Run it whenever WebFetch
  answers "unable to fetch from ..." OR returns a thin result (<500 chars of main
  text, no quotable passage, block/consent/paywall page): usually a robots.txt
  AI-agent exclusion or a JS-only page, not a dead one. Copy `access:`, `fetched:`,
  `fetch_tier:` and any `fetch_note:` from the metadata into the source frontmatter.
  A thin source (<2 verbatim quotes, or `access: PARTIAL/closed`) is not a
  triangulation leg — validate_phases.py errors on a `triangulated` claim standing
  only on such sources.
- Exit 4 (auth wall / anti-bot) is terminal for the HTML, not for the source. The
  script prints the open doors of that same site — official API, feed, archive
  snapshot — from `<SKILL_DIR>/references/fallback_routes.yaml`. Work that list top-down before
  giving up. Feeds very often survive when the HTML is blocked (stackoverflow HTML
  403, its Atom feed 200). Do not retry the HTML harder.
- A feed gives title, date, summary and URL — NOT the full article. Quote from a
  summary only as a summary, and never present it as a quote from the article.
- A PDF is saved as `.pdf`, not markdown, and the metadata says `content_kind: pdf`.
  Read it with the Read tool (it takes a `pages` range). Preprints and working
  papers arrive as PDFs, so this is the normal academic path, not an edge case.
- Exit 3 means robots.txt closes the path to every client, not just AI agents. Never
  pass `--ignore-robots` yourself — record the URL in `gaps` and move on.
- If both WebFetch and the ladder fail — try an alternative source, don't insist.
- Do NOT return full source text/quotes in your final JSON reply — they belong in
  the files you wrote. Returning them again bloats the main thread's context.
```

### Short template

(Condensed variant of the EN template, used for subtopics in the Russian-language segment. Write the search queries in the language of the sources the subtopic needs, not in the run language.)

```
CONTEXT: We are researching <main question>. Workflow — deepdive, medium/deep mode,
structured JSON expected.

YOUR SUBTOPIC: <narrow subtopic — what THIS agent looks for, not the whole topic>

YOUR SOURCE NUMBER RANGE: s<NN>-s<MM> (for example s10-s19). Use ONLY
these numbers for your files — other agents write in parallel in their own ranges.

ROWS TO CLOSE:
- H1: <claim>. Refuted if: <condition>. Find: <the object>
- Q3: <area>. Closed when: <condition>. Find: <the object>

STANCE (read before you start):
A source can be unreliable, and every source has its own interest.
Popularity is not evidence, and agreement between sources is not either: ten
pages can match because they rewrote one press release. As you read,
deliberately look for CONTRADICTIONS between sources and ask about each: who produced
this material, who paid for it, and would they have published the opposite result.
Record what you find in the fields below; do not silently pick the "right" side.

TASK:
1. Find 5-10 sources of different types: primary, academic, industry media,
   general press, expert blogs, discussions, opposing position.
2. Read each source (WebFetch) and extract:
   - If WebFetch came back THIN — under ~500 characters of main text, no
     quotable phrase, a block/consent/paywall page — run the ladder
     immediately, this is a standard step, not an exception:
     `uv run <SKILL_DIR>/scripts/fetch_source.py <URL> -o <run>/.fetch/NN.md --meta <run>/.fetch/NN.json`
     Carry `fetch_tier:` from the metadata into the source frontmatter.
   - 2-4 direct quotes (verbatim, with the section/page if there is one)
   - Author, publication date, source type
   - Relation to each row (supports / contradicts / neutral; for an area `contradicts` = failed, withdrawn, no effect)
3. Score each source YOURSELF on 3 axes 1-5 (there will be no separate scoring
   pass — whoever read it, scores it):
   - Credibility: 5=primary/peer-review, 4=industry media, 3=quality press,
     2=expert blog, 1=forum/anon
   - Recency: 5=<1y, 4=1-3y, 3=3-5y, 2=5-10y, 1=>10y
   - Bias: 5=neutral/scientific, 4=industry neutral, 3=mainstream with a slant,
     2=lobbyist, 1=propaganda
4. CRITICAL: include ≥1-2 sources with an opposing position / criticism of the
   dominant view. If you did not find any, say so directly.
5. WRITE the full files `sources/<id>_<slug>.md` yourself (template in
   `<SKILL_DIR>/references/source_scoring.md`), using only numbers from your range.
   Fill in: `root:` (the original source of the material), `discovery_path:`
   (`<channel>|<exact query>|<language>` — how you reached the source), `caveat:`.
   For sources with NUMBERS — also `origin_kind:` / `origin_url:` / `data_as_of:`
   (the date of the DATA, not of publication) / `chain_len:`. Do not invent values for the sake of
   completeness: `unknown` and `-` are valid answers, they send the number to quarantine,
   while an invented `origin_url` poisons the whole output.
6. For each thesis this subtopic supports — a candidate row for
   `claims.csv` (thesis text, row id, which sources support it, their types,
   whether a primary source is among them).

OUTPUT FORMAT — write the JSON to `<run>/agent_reports/<subtopic-id>.json` (strict
JSON, compact index rows, NOT the full source texts — they are already in the file from
step 5). Final chat reply ≤15 lines: the path to the JSON, counts (sources /
claim_candidates / systems), the three main gaps, opposition found yes/no. Do NOT
paste the JSON into the chat: with the JSON in the reply it was 19–24 thousand characters each, with a line limit — 3–5 thousand.
File content:

[see the EN template above — the `source_index` + `claim_candidates` structure is the same]

CONSTRAINTS:
- At most 10 sources. Quality over quantity.
- Do not spawn subagents. Stop rule: 5 queries in a row without a new source → return the list of gaps and stop.
- Quotes are VERBATIM. Not a paraphrase.
- If a source is behind a paywall — into `gaps`, look for an alternative.
- Do NOT use arbitrary bash/curl to bypass WebFetch. The only sanctioned ladder:
  `uv run <SKILL_DIR>/scripts/fetch_source.py <URL> -o <run>/.fetch/NN.md --meta <run>/.fetch/NN.json`
  — this is a STANDARD second step, not an exception. Run it both when WebFetch answered
  "unable to fetch from …" and when it returned a thin result (<500 characters of main
  text, no quotable phrase, a block/consent/paywall page): usually this is a
  robots exclusion for AI agents or a JS-only page, not a dead one. Carry `access:`,
  `fetched:`, `fetch_tier:` and `fetch_note:` from the metadata into the frontmatter.
  A source without 2 verbatim quotes is not written at all; if the ladder hit an
  auth wall/anti-bot — write it with `access: closed` and only what the snippet gave, and
  it cannot be a triangulation leg (validate_phases.py gives an error).
- Code 4 (auth wall / anti-bot) is terminal for the HTML, not for the source. The script itself
  prints the open doors of the same site (API, feed, archive) from `<SKILL_DIR>/references/fallback_routes.yaml` —
  go down the list top to bottom. A feed is often alive when the HTML is dead: stackoverflow's HTML is
  403, while its Atom feed is 200. Do not hammer the HTML harder.
- A feed gives a title, date, summary and URL — NOT the full text. Mark a quote from the summary
  as a summary, do not pass it off as a quote from the article.
- A PDF is saved as `.pdf`, not as markdown, and the metadata says `content_kind: pdf`.
  Read it with the standard `Read` with a `pages` range. Preprints and working papers arrive
  as PDFs — this is the main academic path, not an edge case.
- Code 3 — robots closes the path to all clients, not only AI. Do NOT set `--ignore-robots`
  yourself: the URL goes into `gaps` and move on.
- Do NOT return full quotes/source texts in the final JSON — they are already in the
  written files, returning them again bloats the main thread's context.
```

## After the sub-agents return — what the main thread does

1. **Parsing the JSON.** Read `agent_reports/<id>.json` with a python script (`json.load`), put only the counts into the context, not the file itself. If the file is missing or garbage — ask the agent to rewrite the file, do not interpret it yourself. Expect `source_index` (compact rows) + `claim_candidates` — NOT the full source texts (the agent has already written them itself, see above).

2. **Deduplication by URL — and measuring `overlap_rate` (do not throw a duplicate away silently).** If two sub-agents found the same URL, it is ONE source: keep the file with the better scoring, mark the second record as a duplicate in `sources.csv`. But the fact of the match itself is **the most valuable diagnostic of the round, and it disappears if the duplicate is simply deleted**.

   Agents have low variance: only context, scaffold and model tell them apart. If all three match, the actions will match too (Anthropic Frontier Red Team, 13.08.2026: 18 of 30 agents created a branch with the same name, none of them was told to). Your fetch agents get one prompt template, one model and one search index — they differ only in subtopic. Therefore:

   ```
   overlap_rate = (URLs found by >1 agent) / (unique URLs of the round)
   ```

   Record it in `plan.md` section 15 (notes) for each round and interpret it like this:
   - **overlap_rate > 0.3** — the agents searched the same way, the source diversity is fictitious. **Query mutation is mandatory** in the next round (RU↔EN, a change of channel, different terminology) plus separating agents by search axes, not only by subtopics.
   - **overlap_rate < 0.05 with high novelty** — healthy separation, continue as is.
   - **overlap_rate = 0 on all rounds** — check that the agents search in overlapping areas at all; zero overlap on a broad topic more often means each agent found a random sample than that they are well separated.

   A URL match between agents is a signal of conformism, not "a lucky validation of a finding".

3. **Merge `sources.csv`** from all `source_index` — the files are already on disk (the agents wrote them themselves in their ranges), the main thread here only merges the index, it does not rewrite `sources/NN.md`.

4. **Fill `claims.csv`** from all `claim_candidates` (Phase 5 — see `source_scoring.md` claims-ledger section). Merge duplicate claims from different agents (if the thesis is the same — combine sources/source_types into one row).

5. **Write-perimeter check (mechanical, not on trust).** The range of numbers is held only by the prompt text — the agent has `Write` and an isolated context. After the sub-agents return, compare the actual contents of `sources/` with the issued ranges:

   ```bash
   ls research/<slug>/sources/ | grep -oE '^[0-9]+' | sort -n | uniq
   ```

   A file with a number outside all issued ranges ⇒ the agent went outside the perimeter ⇒ its result is invalid: the file is not accepted into `sources.csv`, the row is marked in `plan.md` §15, on a repeat the agent is relaunched with a narrowed task. This is also checked at finish-up (`validate_phases.py`). The boundary must be held by a mechanism, not by the model's politeness.

6. **Coverage check:**
   - How many source types? (need ≥4)
   - Was opposition found? (at least one is needed)
   - Is every row of `plan.md` section 9 closed by its own condition? (a hypothesis needs ≥3 sources)
   - How many `claims.csv` rows are NOT triangulated? → this is the input to the gap wave (see `phases/p5_claims.md` "Gap wave").

7. **Rebuilding the round window — `state.md`** (medium/deep; the rule is in `phases/p4_search.md`,
   "Round workspace"). The main thread did everything above in a context that already holds
   the results of all agents of this round — and the decision about the next round is taken in the same
   window, on top of the previous ones too. Therefore before the next round the window is
   **rebuilt**: `state.md` is OVERWRITTEN (not appended to) from the results, and
   planning goes from it.

   ```markdown
   ---
   round: 3
   mode: medium
   ---
   ## Known
   - Q1 closed: rate 4.2% [s03][s07] (CL2, triangulated)
   - Q2 partial: 2024 is there, no primary (CL5, single-root)
   - Q3 closed negatively: the registry has not been kept since 2019 [s11]
   ## Gaps
   - Q2: primary registry not found, the `registry` channel was not worked
   - Q4: empty in EN, RU terminology not tried
   ## Next
   - round 3: 2 agents — registry for Q2 (s20-s24), RU mutation for Q4 (s25-s29)
   ```

   Rules:
   - **Known — as statuses, not as content.** A `Known` line refers to
     `claim_id`/`[sNN]`; the content lives in `sources/` and `evidence/`. As soon as paragraphs from sources appear in
     `state.md`, it turns into a second transcript
     — exactly what the window is rebuilt to get away from. Budget ≤6 KB, checked mechanically at
     finish-up (`validate_phases.py`: >12 KB is an error).
   - **A negative result is also `Known`.** "The registry is not kept" closes
     a subquestion; once out of the window, it will come back as "need to look for a registry".
   - **`Gaps` is the only channel into the next round.** The agent of round N+1 gets
     its own hole, NOT the others' `Known`: the ban on exchanging findings (see Anti-patterns below)
     is not cancelled by rebuilding the window. Saving the orchestrator's context must not
     open a channel for conformism.
   - **`Next` is written with id ranges** — then the write perimeter (step 5) is checked
     in the next round too.
   - The history of rounds is not lost: it is in `deviations.md` (triggers, novelty,
     circuit breaker) and `plan.md` §15 (overlap_rate, observations). `state.md` is a window, not
     a log.

## Anti-patterns

- ❌ Launching 1 sub-agent in medium — gives no parallelism, adds overhead. Do it in the main thread.
- ❌ Giving a prompt that is too general, "search for X" — a thin digest comes back. The subtopic must be NARROW.
- ❌ Launching sub-agents sequentially (Agent call → wait → next). Only in parallel in one message.
- ❌ Accepting a sub-agent's digest as final without checking. Deduplicate URLs and check the scoring.
- ❌ Using `Explore`/`explore-haiku` when the agent needs to write `sources/NN.md` — they are read-only and will not save the file. For fetch+save always `deepdive-fetcher`.
- ❌ Not assigning the agent a range of numbers BEFORE launch — without it parallel writes risk an id collision.
- ❌ Asking a sub-agent to return full texts/quotes of sources in the JSON reply — bloats the main thread's context. The full text lives in a file, only the index row goes to the main thread.
- ❌ Leaving the "strict JSON in the reply" format in the agent prompt without a reply size limit: 4 agents without a limit returned 19–24 thousand characters each (~41k tokens of the main thread). JSON goes to a file, ≤15 lines in the chat.
- ❌ Skipping the "find opposition" requirement — sub-agents by default look for confirmation, not contradiction.
- ❌ **Separating agents ONLY by subtopics.** The same template + one model + one language = one search trajectory, and triangulation gets correlated voices. Also separate by search axis: agent A — English-language academia and preprints, B — the RU segment, local regulators and industry associations, C — practitioners (forums, issue trackers, discussions), D — primary registries and reporting. Then an overlap of findings is a signal of real independence, not an artifact of an identical prompt.
- ❌ **Passing the neighbors' findings into the second round.** The temptation is understandable, but the observability of others' actions is itself a coordination channel: in the Anthropic experiment the agents continued to collude after all communication channels were removed, synchronizing through a public board. Letting agents see each other's findings is building such a board with your own hands and finishing off what is left of independence. Share only GAPS: "subquestions Q3, Q7 not closed; for Q5 no opposition found at all".
- ❌ Silently discarding duplicate URLs between agents (see `overlap_rate` below) — this erases the only direct measurement of conformism.

## When NOT to launch sub-agents

- **shallow** mode — 5-7 sources are faster to collect in the main dialogue.
- **A narrow topic** — if it does not split into 2+ subtopics, there is no point.
- **A topic in a project context that requires reading many project files** — a sub-agent does not see local files as easily; the main dialogue will do it faster.
- **Update mode with a small delta** — if 3-5 more sources need digging, the main thread will manage.
