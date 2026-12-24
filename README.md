<div align="center">
<img src="assets/logo.svg" width="96" height="96" alt="deepdive logo">


# Deepdive

### A structured meta-research skill for Claude Code

**Stop ad-hoc Googling. Start documented investigation.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Compatible-d97757?style=flat-square)](https://claude.com/claude-code)
[![Skills](https://img.shields.io/badge/Anthropic-Agent%20Skills-d97757?style=flat-square)](https://docs.anthropic.com/claude/docs/skills)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen?style=flat-square)](CONTRIBUTING.md)
[![Auto-Validated](https://img.shields.io/badge/APIs-Auto--Validated%20Weekly-blueviolet?style=flat-square)](.github/workflows/catalog-sync.yml)
[![Stars](https://img.shields.io/github/stars/Socialpranker/deepdive?style=flat-square&logo=github)](https://github.com/Socialpranker/deepdive/stargazers)

<br>

**English** · **[中文](README.zh-CN.md)** · **[Русский](#на-русском)**

**[Docs](https://socialpranker.github.io/deepdive/)** · **[Install](#install-in-30-seconds)** · **[How it works](#how-it-works)** · **[Contribute](CONTRIBUTING.md)**

<br>

```
You: investigate the trade-offs between Postgres logical replication and CDC tooling

Claude:  ✓ Reframed your question (3 hypotheses) + decision spec: what you'll do with the answer
         ✓ Picked genre: decision (comparison + validation)
         ✓ Wrote plan.md (17 sections)
         ✓ Checked your env: 4 APIs available, 2 fallback to HTML
         ✓ Launched 4 sub-agents across 12 channels
         ✓ Saved 23 sources to sources/ with quotes, provenance-checked
         ✓ Ran adversarial pass (3 counter-arguments + an "execute this" role)
         ✓ Report ready: research/postgres-replication-vs-cdc/2026-05-21_decision.md
         ✓ Walked through your decision forks — you picked CDC tooling, logged to application.md
```

</div>

---

## What this is

A [Claude Code skill](https://docs.anthropic.com/claude/docs/skills) that turns **"research this topic"** into a **<!--gen:count:phases-->13<!--/gen-->-phase pipeline** with hypothesis testing, parallel sub-agent search, source triangulation, and adversarial review.

The output is a folder you can return to in a month. Every claim traces to a specific source file. The plan documents *why* you made every choice. No re-research needed.

> **New here?** Start with the [Quickstart](QUICKSTART.md) — install → invoke → first result in ~5 min.

Ask in Russian, English or Chinese: the run takes its language from the request and writes the report, `memo.md` and `readout.md` in that language. The skill's own instructions are in English; the heading table for all three languages is in [`references/languages.md`](references/languages.md).

<table>
<tr>
<th width="50%">Without this</th>
<th width="50%">With this</th>
</tr>
<tr>
<td>

One-shot prompt → wall of text

Sources lost in chat history

No way to detect bias

No reuse next time

Generic Google results

Sources include... *(vague)*

</td>
<td>

17-section `plan.md` documents every choice

Each source = file with verbatim quotes

Mandatory adversarial pass + opposition queries

Atomic theses in `findings/FN.md` reusable

<!--gen:count:channels-->29<!--/gen--> named channels + <!--gen:count:stat_sources-->460<!--/gen-->+ stat sources

Every claim → `[s12]` link → specific quote

</td>
</tr>
</table>

---

## Install in 30 seconds

<details open>
<summary><b>For Claude Code (CLI)</b></summary>

```bash
git clone https://github.com/Socialpranker/deepdive.git \
  ~/.claude/skills/deepdive
```

That's it. Now type any of these in a Claude Code session:
- "Investigate X"
- "Изучи тему" ("Study the topic")
- "Validate this hypothesis"
- "深入研究一下 X" ("Dig deep into X")

</details>

<details>
<summary><b>For Claude Desktop (Skills enabled)</b></summary>

```bash
# Clone
git clone https://github.com/Socialpranker/deepdive.git
cd deepdive

# Package as .skill bundle
zip -r ../deepdive.skill . -x ".*" -x "*.zip"

# Upload via Claude.app → Settings → Skills → Add Skill
```

</details>

<details>
<summary><b>For other LLMs (Codex, Gemini, local)</b></summary>

The <!--gen:count:phases-->13<!--/gen-->-phase methodology is portable. Load `SKILL.md` + `references/*.md` into the LLM's context manually. Skip the sub-agent parts and use separate chat sessions per subtopic.

[Full instructions →](#use-with-other-llms-codex-gemini-etc)

</details>

---

## How it works

The skill runs **<!--gen:count:phases-->13<!--/gen--> phases** in order:

| Phase | Name | What happens |
|:---:|:---|:---|
<!--gen:phases:table:en-->
| **1** | **Reframing** | opus / high |
| **2** | **Genre & block selection** | sonnet / medium |
| **3** | **Plan** | opus / medium |
| **3.5** | **Capability Discovery** | sonnet / low |
| **3.7** | **Plan-review gate** | sonnet / low |
| **4** | **Search** | sonnet / medium |
| **5** | **Claims-ledger + triangulation** | haiku / low |
| **5.5** | **Evidence filter** | sonnet / low |
| **5.7** | **Wiki reconcile** | sonnet / low |
| **6** | **Synthesis + multi-angle red team** | sonnet → opus on deep / high |
| **6.5** | **Verify** | opus / medium |
| **7** | **Refresh targets** | sonnet / medium |
| **8** | **Decision walkthrough** | opus / high |
<!--/gen-->

Each phase runs on a model matched to its task — Opus where reasoning multiplies (1/3/6), Haiku for the parallel fan-out (4). The skill announces the routing and an estimated cost up front, once.

Every phase is **transparent**: you see what's happening, you confirm key decisions, and you get a folder you can return to. Before any search fires, the **plan-review gate** (3.7) shows you one card: how it understood you, each hypothesis or area with the finding that would refute or close it, what exactly will be searched and where, what the web will not answer, what is left out, one alternative design and one question. Deep waits for your answer, medium waits when a guess about the purpose or the boundary could change the plan, shallow skips it. A wrong plan executed perfectly still produces a wrong report, and changing the plan costs one line.

Reframing (1) picks the design by purpose. **Decide** and **check** get 2–4 hypotheses, and each one has to be a single claim, to move a fork, to be refutable by a finding you can name, and to be answerable by something that was actually published. **Map** gets a table of areas against what the reader needs to know about each, with a closing condition per row. In 40 earlier runs only 10 of 143 hypotheses ended confirmed or refuted; in a hand-read sample most of the others joined several claims in one sentence or asked for numbers nobody publishes. Those questions are now listed before the search, together with a way to answer them: an interview, a measurement, a calculation.

Phase 4 (Search) isn't a single pass — it's a bounded loop with three cheap safeguards so it doesn't quietly waste budget or silently give up:
- **Cheap goal-check** — after each round, a Haiku pass tags every subquestion `met` / `partial` / `unmet` with a one-line reason. This is what the expensive Opus evaluation reads instead of re-deriving the gap from scratch, and it's what targets the next round's dispatch.
- **No-progress circuit breaker** — two consecutive rounds that add nothing new to the source pool stop the loop immediately, regardless of remaining budget. The unresolved thread goes to Open Questions instead of burning tokens chasing a dead end.
- **Least-to-most decomposition** — for layered questions ("X given Y"), subquestions are leveled `L1 → L2` instead of dispatched flat in parallel: L1 rounds run first, concrete facts they surface get carried forward, and L2 queries are launched already sharpened by that context. Independent subquestions still run flat.

Scoring (5) doesn't stop at the usual Credibility/Recency/Bias rating — it also flags **input-level skepticism**: a source that measures its own product, self-reports a benchmark, or is directly disputed by another collected source gets a strict `caveat:` marker (`vendor` / `self-reported` / `disputed:sNN`) *before* the claim reaches `claims.csv`, not after synthesis has already built on it. A claim whose key number carries that marker is capped at `confidence: medium` (or `low` for an unresolved dispute) — the same rule shape as primary-first sourcing. Vendor benchmarks are the numbers that most often get quietly repeated as fact; catching them on the way in, not in the red team pass at the end, is the point.

For medium/deep depth, the pipeline runs two more machine-checked passes most one-shot research skips entirely:
- **Evidence filter (5.5)** — a CRAG-style relevance classifier runs on every (claim, source) pair *before* synthesis and keeps only the quotes that actually support that specific claim. Dumping every found source into synthesis measurably hurts quality (Search-o1 dropped 33%→24% doing exactly that); this is the fix, not a nice-to-have.
- **Faithfulness verification (6.5)** — beyond checking that a cited link is alive, the skill checks that the source *entails* the claim it's attached to (RAGAS/ALCE-style claim⊨quote), and writes `SUPPORTED` / `PARTIAL` / `UNSUPPORTED` verdicts to `.verify/faithfulness.json`. Citation fabrication is common enough industry-wide — the Tow Center found a >60% error rate in AI-generated citations — that checking for it, not just for dead links, is a real differentiator.

None of this is enforced by discipline alone: `scripts/validate_phases.py` reads a finished run's `mode:` and checks that every phase mandatory for that mode actually left its file artifact (`plan.md`, `claims.csv`, `evidence/`, `.verify/*.json`, the dated report, ...). A skipped phase fails the check instead of silently passing — the model can't just claim "done." As of finish-up, this check is a **blocker, not a suggestion**: the skill won't report a research as done on a red gate, symmetrically to how a report isn't "done" without its verification header. `sources.csv` itself is now built the same deterministic way — `scripts/build_sources_csv.py` generates it from `sources/NN.md` frontmatter (with a `--check` mode for CI) instead of being assembled by hand each run.

A well-cited report that changes nothing is still a failure — the skill's answer to that is a **decision spine** running through the whole pipeline, not a bolt-on question at the end:

- **Reframing (1) captures a decision spec**, not just a topic: the action you'll take, who reads the report and what they do next, and, for a choice or a check, at least one falsifiable if-then fork ("if the research shows X, I do A"). An overview needs no fork, but it needs a reader with a next step. With neither, the skill downgrades to shallow "curiosity mode" with an explicit label instead of quietly running a full pipeline for a dead-end doc.
- **Sourcing (4-5) tracks provenance, not just source count.** A `root:` field on every source flags what it's actually retelling — ten articles quoting one press release are one voice, not ten, so triangulation now requires ≥2 distinct roots in addition to ≥3 sources and ≥2 types. A **snowball pass** also chains citations backward (to the primary study everyone's retelling) and forward (who's citing it since), catching sources no keyword query would surface.
- **Synthesis (6) produces `memo.md`** — a one-page decision memo (recommendation, resolved forks, 3 key numbers with sources, the main risk, next actions) designed to be the thing that actually enters your decision process, with the full report as its evidence base. A conditional recommendation mapped to your forks is required; an unconditional "it depends" is not an acceptable ending. An overview has no forks, so its memo says what the table shows and which areas are thin or empty, and no advice is added to it.
- **Red team (6) gets a fourth role — the Executor** — who plays your own decision-spec consumer and tries to actually act on the report using only its content, flagging every place a hedge phrase or a missing number blocks a real decision.
- **Decision walkthrough (8) is mandatory at every depth, including shallow.** The report isn't discussed, it's executed: the skill walks you through each fork one at a time ("research showed X [s03][s11] — does fork A fire? your call?") and logs the outcome — decided, blocked on missing data (one bounded gap-search, then honest `blocked`), or deferred — to `application.md`. A global ledger tracks whether past research actually led anywhere, and Phase 1 reads it back on your next research to flag a pattern of dead-end runs.

Want to compare models head-to-head? The [eval harness](eval/README.md) scores any run on 6 axes.

---

## What's inside

<table>
<tr>
<td width="33%" valign="top">

### <!--gen:count:blocks-->106<!--/gen--> Report Blocks

10 categories: **FRAME** · **EXPLAIN** · **COMPARE** · **MAP** · **VALIDATE** · **ANALYZE** · **CLOSE** · **PEOPLE** · **NUMBERS** · **CONTEXT**

Each block has its own template, anti-patterns, and composition rules.

[Block library →](references/blocks/INDEX.md)

</td>
<td width="33%" valign="top">

### <!--gen:count:channels-->29<!--/gen--> Search Channels

Named strategies with query patterns + paywall fallbacks:

`web-general` · `academic` · `preprint-servers` · `code-github` · `forum-discussion` · `news-current` · `industry-reports` · `regulatory-legal` · `competitive-signals` · `data-statistical-gov` · `product-analytics` · `crypto-analytics` · `api-direct` · *and more*

[Channels catalog →](references/channels.md)

</td>
<td width="33%" valign="top">

### <!--gen:count:stat_sources-->460<!--/gen-->+ Stat Sources

14 cross-industry + 19 industry categories. Each entry: URL · Type · Access · Quality · Limitations · Combine-with · Fallback.

Categories: `gov_macro` · `companies_public` · `crypto` · `health` · `education` · `climate_env` · `science` · 19 industries

[Sources catalog →](references/stat_sources/INDEX.md)

**Plus a signal registry:** 1072 endpoints verified live and filed by what question they answer — parliamentary APIs, advisory feeds, climate and macro endpoints. Loaded one file at a time, outside the base context budget.

[Registry →](references/registry/INDEX.md)

</td>
</tr>
<tr>
<td valign="top">

### 6 Report Genres

| Genre | When |
|:---|:---|
| `qa` | Open meta-research |
| `explainer` | "How does X work" |
| `decision` | "X or Y" |
| `landscape` | "Who's in this space" |
| `validation` | "Is X true" |
| `custom` | Hybrid, assembled per question |

[Genres →](references/genres.md)

</td>
<td valign="top">

### <!--gen:count:api-->47<!--/gen-->+ API Endpoints

Free no-auth APIs prioritized:

`Semantic Scholar` · `OpenAlex` · `CrossRef` · `arXiv` · `DefiLlama` · `CoinGecko` · `HN Algolia` · `World Bank` · `SEC EDGAR` · `ClinicalTrials.gov` · `PubMed` · `GDELT` · `NSF Awards` · `NIH RePORTER` · `Grants.gov` · `EPO Linked Open Data`

Patents and grants are first-class categories: `patents/` (USPTO ODP, EPO OPS, EPO LOD, WIPO) and `grants/` (NSF, NIH RePORTER, CORDIS, Grants.gov). Every entry carries a `Verified:` date — access terms rot, and a stale "free, no key" sends a run into a paywall.

Auth via env vars only — skill never asks for keys inline.

[API catalog →](references/api_sources/INDEX.md)

</td>
<td valign="top">

### Weekly Auto-Sync

GitHub Actions cron validates all endpoints + discovers upstream additions:

- HEAD-check <!--gen:count:api-->47<!--/gen-->+ APIs weekly
- Scan public-apis & awesome-public-datasets
- Auto-PR for dead endpoints
- Reports committed to `reports/` branch

[Workflow →](.github/workflows/catalog-sync.yml)

</td>
</tr>
<tr>
<td valign="top">

### Model Routing

Per-phase model selection — quality where it multiplies, cheap where it parallelizes:

- Reframing / plan / adversarial → **Opus**
- Sub-agent fan-out (search) → **Haiku** (cheap × N)
- Synthesis → **Sonnet/high**

Four medium runs on 2026-10-28, each capped at $6, cost $5.34–5.63. Override with `with all on opus` / `with cheap mode`.

[Routing →](references/model_routing.md)

</td>
<td valign="top">

### Eval Harness

Compare research quality across models. Same question, different configs, scored on 6 axes:

- Deterministic (script): citation integrity, source diversity, cost
- Semantic (LLM-judge): accuracy, coverage, adversarial honesty

Weighted sum with a **citation floor** — hallucinated sources can't win on depth. Verdict = quality per dollar.

[Eval →](eval/README.md)

</td>
<td valign="top">

### Citation Check

`check_citations.py` resolves every source URL — dead `OPEN` links flagged as likely hallucinations; transport flaps marked `UNKNOWN`, not penalized.

Ignores env proxies (`trust_env=False`). `--strict` for CI.

Verification runs four layers: **liveness** (does the source exist), **faithfulness** (does it actually entail the claim it's cited for), **qualifier preservation** (does the report still say what the ledger said), and **construct provenance** (do the frameworks, taxonomies and named "laws" the report uses exist outside it). Verdicts land in `.verify/*.json`, one producer per file.

The fourth layer exists because the first three all join on `claim_id` — and a fabricated *name* has none. That is the largest measured class of generation defect in research agents ([FINDER/DEFT](https://arxiv.org/abs/2512.01948): strategic content fabrication, 18.95% of errors), and it passes a citation check with every URL alive.

Numbers get two independent passes: `check_number_provenance.py` on **origin** (who produced the figure; does one value circulate across supposedly independent roots) and `check_number_arithmetic.py` on **computation** — every `derived` figure in `numbers.csv` is recomputed from its own declared `formula` + `inputs`, and `share` groups must sum to 100. A percentage computed in prose is otherwise never re-checked by anything.

[Check →](eval/check_citations.py)

</td>
<td valign="top">

### Phase-gate Validator

`scripts/validate_phases.py` reads a finished run's `mode:` frontmatter and checks that every phase mandatory for that depth left its file artifact — `plan.md`, `state.md`, `claims.csv`, `numbers.csv`, `outline.md`, `evidence/`, `.verify/*.json`, the dated report.

A skipped phase fails the check (`--strict` for CI) instead of the model just asserting "done" — it's a **finish-up blocker**, not advice. Machine insurance against the one failure mode a markdown methodology can't fix by discipline alone.

It also checks three things a missing-file test cannot: that `state.md` is a **rebuilt** round window (Known/Gaps/Next, size-capped) and not an appended second transcript; that every `triangulated`/`contested` claim is mapped to a section in `outline.md` — the **synthesis gap**, where retrieval succeeded and the finding never reached the report; and that no `unsourced` construct sits in the memo or TL;DR.

Its own inputs are machine-built too: `scripts/build_sources_csv.py` generates `sources.csv` deterministically from `sources/NN.md` frontmatter (`--check` for CI drift), and `eval/validate_structure.py` enforces the `caveat:` field as a strict enum (`-` / `vendor` / `self-reported` / `disputed:sNN`) instead of free text, so it stays greppable.

[Validator →](scripts/README.md)

</td>
</tr>
</table>

---

## Example folder

Sample output for a typical `decision`-genre research:

```
research/<topic-slug>/
├── plan.md                              # 17-section plan
├── state.md                             # Round window, rewritten each round
├── sources.csv                          # Index with C/R/B scoring
├── claims.csv                           # Claim ledger + triangulation status
├── numbers.csv                          # Every figure the report stands on
├── outline.md                           # section → block → claim_id map
├── sources/                             # One file per source
│   ├── 01_vendor-docs.md                # Primary, total=14
│   ├── 02_benchmark-paper.md            # Academic, total=12
│   ├── 03_industry-report.md            # Industry, total=13
│   ├── 04_forum-thread.md               # Forum, total=9 (opposition)
│   └── ... (19 more)
├── findings/
│   ├── F1_<atomic-thesis>.md            # confidence: high
│   └── F2_<atomic-thesis>.md            # confidence: medium
├── .verify/                             # One producer per file, many consumers
│   ├── authority.json                   # Phase 5.5 — who may assert this
│   ├── citations.json                   # Layer 1 — liveness
│   ├── faithfulness.json                # Layer 2 — entailment
│   ├── qualifiers.json                  # Layer 3 — scope drift
│   ├── constructs.json                  # Layer 4 — named-construct provenance
│   └── question_fit.json                # Layer 5 — answer vs the verbatim request
├── memo.md                              # One-page decision memo (always)
├── application.md                       # Decision walkthrough verdict (always)
├── 2026-05-21_decision.md               # Final report
├── readout.md                           # The same answer in plain words, for people
├── figures.csv                          # Its drawings: a form and rows of numbers.csv
├── 2026-05-21_<topic-slug>.html         # The page people read, built from the two above
└── 2026-05-21_<topic-slug>_full.pdf     # That page plus every claim and source (also .docx)
```

Final report structure (assembled from the blocks chosen in plan.md):

```markdown
## TL;DR
- Claim A holds under condition X [confidence: high]
- Claim B holds conditionally on threshold Y [confidence: medium]
- Claim C is disputed by opposition sources [confidence: low]

## Mental model
[How the underlying mechanism works...]

## Falsification criteria
What would disprove H1, H2, H3...

## Verdict conditional
Recommendation IF: <conditions met>
Different recommendation OTHERWISE: <conditions broken>

## Counter-arguments (steel-man)
CA1: "<the strongest opposing claim>" [source: s09]
     → Our answer: <conditions under which CA1 fails>
CA2: ...
```

Every claim is clickable to its source. A month later, you don't re-research — you read.

---

## Contribute

The catalog is most valuable when **it grows**. Easy contributions:

| Time | Type | Example |
|:---:|:---|:---|
| 15 min | Add a stat source | `Add SimilarWeb Pro to consumer_digital` |
| 15 min | Improve a query pattern | `Better arxiv channel queries for biology` |
| 30 min | New search channel | `Add patent-search with USPTO+EPO fallback` |
| 1-2h | New industry category | `Add industries/aerospace.md` |
| 2-4h | New report block | `Add decision-tree to compare.md` |
| Half-day | LLM adapter | `Add codex/ folder with adapted protocols` |

[Full contributing guide →](CONTRIBUTING.md)

[![Contributors](https://contrib.rocks/image?repo=Socialpranker/deepdive)](https://github.com/Socialpranker/deepdive/graphs/contributors)

---

## FAQ

<details>
<summary><b>How is this different from ChatGPT Deep Research / Perplexity?</b></summary>

Those are **products** — closed UI, fixed flow, opaque source selection. This is **open methodology** — you control every step, the protocol is markdown you can fork, the source catalog is yours to extend.

They also don't separate sources into files, don't do explicit triangulation, don't run adversarial passes, and don't produce reusable atomic theses. Nor do they filter evidence for relevance before synthesis (feeding a model everything you found measurably hurts quality — Search-o1 dropped from 33% to 24% accuracy doing that) or verify that a cited source actually *supports* the claim it's attached to, rather than just existing (faithfulness, not just liveness). Citation fabrication is common enough industry-wide — the Tow Center found a >60% error rate in AI-generated citations — that checking for it is a real differentiator, not a nice-to-have.

Honesty about sources goes further than checking they exist: scoring flags a source that's measuring its own product, self-reporting a benchmark, or directly disputed by another collected source, and caps the confidence of any claim resting on that number — *before* it ever reaches the report. Vendor benchmarks getting quietly repeated as fact is a market-wide problem; catching it on input, not as an afterthought, is the same honesty principle as faithfulness applied one step earlier.

</details>

<details>
<summary><b>Does it work without Claude Code CLI?</b></summary>

Yes — on Claude Desktop with Skills enabled. Also works manually with any LLM by loading the markdown files into context (see ["Use with other LLMs"](#use-with-other-llms-codex-gemini-etc) below).

</details>

<details>
<summary><b>What's a research output look like?</b></summary>

See the [example folder](#example-folder) above. TL;DR: a folder with `plan.md` + `sources/NN.md` per source + `findings/FN.md` atomic theses + final `<date>_<genre>.md` report.

Every claim in the final report links to a specific `sources/NN.md` file.

</details>

<details>
<summary><b>Why so many files? Isn't this overkill?</b></summary>

For a 5-minute "what's the latest X" question — yes. That's why `shallow` mode exists (5-7 sources, no sub-agents, ~15 min). The full machinery is for `medium` (half of 32 runs took 1.5–3 hours) and `deep` when you need to actually use the output for a decision.

The file-per-source structure is the key **reuse** mechanism. A single research often informs 3-5 future researches because you can cite individual `sources/NN.md` directly.

</details>

<details>
<summary><b>Is this just prompt engineering?</b></summary>

It's **structured methodology + curated catalog + reusable templates + automation**.

- The <!--gen:count:phases-->13<!--/gen-->-phase workflow forces discipline
- <!--gen:count:stat_sources-->460<!--/gen-->+ stat sources catalog is curated knowledge
- <!--gen:count:blocks-->106<!--/gen--> reusable blocks compose any report shape
- `scripts/validate_phases.py` machine-checks phase completeness, not just style
- A decision spec + mandatory walkthrough (phase 8) ties every research to an actual action, not just a document
- Weekly auto-validation keeps the catalog alive
- 25+ upstream awesome-lists give infinite discovery layer

Prompts are an implementation detail, not the value.

</details>

<details>
<summary><b>What stops the report from being unactionable — "well-researched but useless"?</b></summary>

The most common failure mode of open-ended research isn't bad sourcing, it's a report nobody knows what to do with. Three things guard against that specifically:

1. **Reframing won't accept a topic without a decision spec** — an action, a consumer, and at least one falsifiable if-then fork, or, for an overview, a reader with a next step. With neither there is no medium/deep run; it downgrades to a labeled shallow "curiosity" pass instead.
2. **Synthesis is banned from ending on "it depends"** without mapping the condition to one of your forks, and a fourth red-team role tries to actually *execute* the recommendation using only the report, flagging every hedge and missing number that blocks a real decision.
3. **Phase 8 (Decision walkthrough) is mandatory at every depth** — the skill walks you through your forks one at a time and logs whether each was decided, blocked on data, or deferred to `application.md`. A global ledger tracks unapplied research across sessions so the pattern doesn't repeat silently.

</details>

<details>
<summary><b>Can I use this commercially?</b></summary>

Yes — MIT licensed. Use it, modify it, integrate it into products. Attribution appreciated but not required.

</details>

---

### Use with other LLMs (Codex, Gemini, etc.)

The methodology is portable. ~70% of content is LLM-agnostic markdown templates.

| Component | Claude-specific | Universal |
|:---|:---:|:---:|
| `SKILL.md` frontmatter | ✓ | — |
| Sub-agent `Explore` type | ✓ | — |
| <!--gen:count:phases-->13<!--/gen-->-phase workflow | — | ✓ |
| <!--gen:count:blocks-->106<!--/gen--> report blocks | — | ✓ |
| <!--gen:count:channels-->29<!--/gen--> search channels | — | ✓ |
| <!--gen:count:stat_sources-->460<!--/gen-->+ stat sources | — | ✓ |

**To adapt:**
1. Load `SKILL.md` + relevant `references/*.md` into the LLM's context
2. Replace sub-agent parallelism with separate chat sessions per subtopic
3. Manage source files (`sources/NN.md`) externally — LLM produces content
4. PRs welcome for `codex/`, `gemini/`, `local/` adapters

---

<div align="center">

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=Socialpranker/deepdive&type=Date)](https://star-history.com/#Socialpranker/deepdive&Date)

</div>

---

<details>
<summary><h2>Overview</h2></summary>

**Deepdive** is a skill for [Claude Code](https://claude.com/claude-code) that turns "google this" into a disciplined <!--gen:count:phases-->13<!--/gen-->-phase process.

### What's inside

- **<!--gen:count:phases-->13<!--/gen--> workflow phases**: <!--gen:phases:list:ru-->Reframing → Genre & block selection → Plan → Capability Discovery → Plan-review gate → Поиск → Claims-ledger + триангуляция → Evidence-фильтр → Сверка с вики → Синтез + multi-angle red team → Verify → Refresh targets → Decision walkthrough<!--/gen-->
- **<!--gen:count:genres-->6<!--/gen--> report genres**: qa / explainer / decision / landscape / validation / custom
- **<!--gen:count:blocks-->106<!--/gen--> blocks** in 10 categories — reusable sections with templates and anti-patterns
- **<!--gen:count:channels-->29<!--/gen--> search channels** with a paywall fallback protocol (including api-direct)
- **<!--gen:count:stat_sources-->460<!--/gen-->+ statistical sources** in 14 cross-industry + 19 industry-specific categories
- **<!--gen:count:api-->47<!--/gen-->+ API endpoints** for programmatic access (free no-auth first)
- **plan.md** with 17 sections for transparency
- **Plan-review gate** (phase 3.7) — the only human-in-the-loop point before the expensive Phase 4: one card with the hypotheses or areas, what refutes or closes them, the literal search plan and one question is shown BEFORE the search; deep waits for an answer, medium waits when a guess about the purpose or the boundary could change the plan, shallow skips it
- **Multi-angle red team** of hostile roles (Skeptic/Contrarian/Gap-hunter) with severity triage (mandatory for medium/deep)
- **Evidence filter** (phase 5.5) — a CRAG classifier keeps/drops each (thesis, source) pair before synthesis: naively feeding in everything found lowers quality (Search-o1 33%→24%), and only relevant quotes from `evidence/` go into synthesis
- **Faithfulness verification** (phase 6.5, second layer) — besides liveness (is the link alive), the entailment "source ⊨ thesis" is checked (RAGAS decomposition + ALCE), with SUPPORTED/PARTIAL/UNSUPPORTED verdicts in `.verify/faithfulness.json`
- **No-progress circuit breaker** (phase 4) — 2 rounds in a row without new information → stop, and unresolved items go to Open Questions instead of burning the budget
- **Cheap goal-check** (phase 4) — Haiku marks each sub-question met/partial/unmet between rounds, steering the next round and making the expensive Opus evaluation cheaper
- **Least-to-most decomposition** (phase 4) — multi-step sub-questions ("X given Y") are laid out by levels L1→L2 with context accumulating between them instead of a flat parallel launch
- **Phase-gate validator** (`scripts/validate_phases.py`) — a machine check that every phase required for the mode left an artifact; a skipped phase fails the check
- **Decision Spec** (phase 1) — purpose (decide, check, map) / decision or use / consumer→step / ≥1 refutable if-then fork for a choice or a check; without a fork or a reader with a next step — an honest downgrade to shallow instead of a dead deep report
- **Provenance triangulation** (phases 4-5) — a `root:` field on every source + a snowball pass along citation chains; triangulation requires ≥2 distinct primary sources, not just ≥3 sources of different types (ten retellings of one press release are one voice)
- **`memo.md`** (phase 6, always) — a one-page decision memo: a recommendation without "it depends", resolved forks, key numbers with links, next actions (for an overview: what the table shows and where it is empty) — what actually enters your decision-making process
- **"Executor" role** in the red team (phase 6, medium/deep) — simulates the consumer from the Decision Spec and tries to carry out the decision from the report alone, catching evasive language and missing numbers
- **Decision walkthrough** (phase 8, always mandatory) — the report is not discussed but executed: the skill walks through the decision forks one by one and records the verdict (accepted / blocked by data / postponed) in `application.md`; the global ledger tracks whether your research leads to decisions at all
- **Weekly auto-validation** via GitHub Actions

### Installation

```bash
git clone https://github.com/Socialpranker/deepdive.git ~/.claude/skills/deepdive
```

Triggers: "проведи ресёрч" ("run research"), "изучи тему" ("study the topic"), "копни глубоко" ("dig deep"), "deep dive"

### Contributing

The catalog grows through PRs. The most valuable are new sources in `stat_sources/` and `api_sources/`. See [CONTRIBUTING.md](CONTRIBUTING.md).

</details>

---

<div align="center">

### Built by [Socialpranker](https://github.com/Socialpranker) · [MIT License](LICENSE) · [Roadmap](https://github.com/Socialpranker/deepdive/discussions)

**If this skill saves you time, [give it a star](https://github.com/Socialpranker/deepdive)** — it's the only metric I check.

</div>
