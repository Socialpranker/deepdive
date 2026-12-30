# Model Routing — which Claude model to use at each step

## Contents

- Principles
- Matrix: phase × subtask → executor + effort
- Routing for sub-agents (Phase 4.1)
- Cost economics
- Effort: what we control and what we don't
- How to pass the model to the `Agent` tool
- How to report to the user
- Override mechanics
- Anti-patterns

**When it is used:** at the start of each phase you choose the executor and effort to fit the nature of the task. Simple work (search, reading, extraction, classification) goes to sub-agents on Haiku 5.5 (cheap, fast). Complex reasoning and architectural decisions go to `main` (Opus) or `sub: deepdive-redteam`.

**Why:** without explicit routing a sub-agent inherits the main thread's model (currently Opus 5.6); a forgotten `model` parameter = an expensive call. This is **expensive for mass simple work** (URL search, scoring, dedupe) and **weak for critical moments** (reframing, adversarial pass).

---

## Principles

1. **More expensive does not mean better.** A simple task on Opus = a waste of tokens. A complex one on Haiku = a weak result.
2. **Effort matters more than the model.** On the same model different `effort` values give different results: Sonnet/high can be better than Opus/low for a middle-complexity task.
3. **Parallelism is a reason for a cheap model.** If we launch 5 sub-agents in Phase 4, they must be `sub: deepdive-fetcher` (Haiku), not on Opus. Otherwise the cost of the research is multiplied by 5.
4. **Final deliverables are a reason for an expensive model.** Phase 1 reframing, Phase 6 red team and synthesis are where quality is multiplied across the whole research. Do not economize.
5. **Main thread vs sub-agent.** The main thread (`main`, where the user lives) is Opus. Sub-agents can be much cheaper — they have a narrow task with a fixed output.
6. **Economics: Opus is many times more expensive than Haiku 5.5** (multipliers — in Cost economics below and in NOTES.md). Do not economize on critical single calls (reframing, adversarial) — economize on fan-out (N parallel sub-agents in Phase 4 and in the gap wave).

---

## Matrix: phase × subtask → executor + effort

> **The main session is Opus 5.6 (effort `medium`; the date of the switch — `NOTES_dated.md`).** The `main` executor is the model of the main session (Opus 5.6); a separate model is not chosen for it. If the session was explicitly raised to Fable 5.1 — **do not switch down**, Fable covers the `main` cells. The `sub: …` executors are sub-agents via `Agent`, independent of the session model. For agents from `~/.claude/agents/` (`deepdive-*`, `explore-haiku`) the model and effort are written in the frontmatter, and the call does not pass them: a per-call value overrides the frontmatter, and then the agent's setting is changed in two places, and they diverge silently. Only built-in types (`general-purpose`) get `model` and `effort` per-call. Never use Fable in sub-agents (for the price see NOTES.md, and the slicing has already been done by the main thread).
>
> **Cyber and bio topics.** The main thread (Opus 5.6) can return `stop_reason: refusal`. Do not switch its model to get around the refusal and do not repeat the same prompt: rewrite the request once in a defensive framing, and if it is refused again, tell the user. Sub-agents have their own filters: Haiku 5.5 has its own cyber classifier and no fallback (NOTES.md, "Orchestration", Security block). Fetch on such topics goes through `sub: deepdive-fetcher` (Haiku from the frontmatter), and Haiku may refuse (`stop_reason: refusal`). The same rule applies to it: do not hand the refused subtask to another model. Rewrite the brief once in a defensive framing and call `deepdive-fetcher` again; if it refuses again, leave the subtask open, record the gap in the report and tell the user.

Executor glossary: `main` (the main thread's model, Opus); `sub: deepdive-scout` (Haiku); `sub: deepdive-fetcher` (Haiku); `sub: deepdive-redteam` (Opus, high); `sub: deepdive-synthesizer` (Opus, high, writes the report); `sub: explore-haiku` (Haiku, read-only); `sub: general-purpose` (writing tasks only, outside those listed).

| Phase | Subtask | Executor | Effort | Rationale |
|---|---|---|---|---|
| **Pre-discover** | Reading CLAUDE.md, checking existing research | `main` | inherit | Main thread, no need to switch |
| **Phase 1** | Reframing — rewording the question, formulating hypotheses | `main` | inherit (medium) | `medium` is the default of Opus 5.6 and the starting point its guide advises. xhigh — only if a measurement showed a gain |
| **Phase 2** | Genre selection, block selection | `main` | medium | A decision based on the preset table from genres.md |
| **Phase 3** | Plan composition (17 sections) | `main` | medium | An architectural decision, documents all future choices |
| **Phase 3.5** | Capability discovery — env vars audit, mapping | `sub: explore-haiku` | medium | Haiku 5.5 on low skips searches and checks |
| **Phase 3** | Search map — running the rows of section 9 through the matrix, before the gate | `main` | medium | Lookup in `source_dispatch.md` + writing to plan.md section 12 |
| **Phase 4.1** | Launch sub-agents (web search, simple lookups) | `sub: deepdive-fetcher` | medium | A narrow task and JSON output. Cheap × N agents. Scores itself, see Phase 5 |
| **Phase 4.1** | Launch sub-agents (reading long sources, extracting quotes) | `sub: deepdive-fetcher` | medium | The Haiku 5.5 window is 1M (NOTES.md), long sources fit |
| **Phase 4.1** | Launch sub-agents (api-direct: curl + jq + parse) | `sub: deepdive-fetcher` | medium | Bash work + mechanical JSON parsing |
| **Phase 4.1** | Launch sub-agents (code analysis in a repository) | `sub: deepdive-fetcher` | medium | The fetcher collects facts and paths; conclusions about causes are drawn by `main` |
| **Phase 4.2** | Fetch + dedup (main thread) | `main` | medium | Manages sub-agents, aggregates results |
| **Phase 4** | Goal-check between rounds — per-subquestion `goal_status` met/partial/unmet + gap | `main` | low | Names the gap so that the evaluation works from a diagnosis rather than deriving it from scratch. Labels only, makes no decisions |
| **Phase 4.3** | Save sources to files | `sub: deepdive-fetcher` | medium | The fetch agent itself writes into its own range of numbers, see `subagents_v2.md` |
| **Phase 4.5** | Gap wave — targeted agents on gaps in `claims.csv` (status ≠ triangulated), at most 2 rounds | `sub: deepdive-fetcher` | medium | A narrow task "find one more source of type X for claim Y" — an expensive model is not needed |
| **Phase 5** | Scoring (credibility/recency/bias by rubric) | *(built into Phase 4.1, see above)* | — | A separate pass is not launched — it is scored by the agent that read the source |
| **Phase 4** | List of objects `found.csv` when `plan.md` §3 names `Objects:` — catalogue queries and marks | `main`: `found_objects.py` | medium | A script does the queries; how close each thing is to the question is a judgment the whole answer stands on |
| **Phase 4** | Candidate pool `candidates.csv` (title+snippet, academic APIs, snowball) — without reading (medium/deep) | `sub: deepdive-fetcher`, candidates-only mode | medium (frontmatter) | Selection by snippets needs no reasoning, but the pool is assembled by searching through APIs, and on low Haiku 5.5 skips searches; the expensive part is reading, which the fetchers do |
| **Phase 5** | Triangulation check over `claims.csv` (mechanical: ≥3 sources AND ≥2 types AND ≥2 `root:` roots → triangulated) | `main`: `score_claims.py --write` | — | The rule is mechanical, a script counts it; no agent is needed |
| **Phase 3.7** | Scouts inside the plan gate — three independent lists of areas, drawn up without seeing the plan's rows | `sub: deepdive-scout` | medium (frontmatter) | A short reconnaissance without recording sources, does not create a separate phase. A map on medium or deep, any purpose on deep; see `plan_gate.md` step 2 |
| **Phase 5.5** | Evidence filter: relevance × authority on load-bearing pairs | `sub: explore-haiku` | medium | Two paired classifications on verbatim quotes; on low Haiku skips checks |
| **Phase 6** | Multi-angle red team — N hostile roles as sub-agents (deep: R1–R5; medium: R1+R2+R4, +R5 on dissent) | `sub: deepdive-redteam` | high | **A strong model is mandatory here.** Attacking the hypotheses (Skeptic/Contrarian/Gap-hunter/Executor/Minority advocate) requires real reasoning, not pattern matching. The value comes from the DIFFERENCE OF ROLES and isolation of contexts, not from the model class — not "raise everyone to opus" but to separate the roles |
| **Phase 6** | Closing round — reading the open pages that answer the gaps the critics named, up to 10 | `sub: deepdive-fetcher`; `main` sorts the gaps (`closing_round.py`) | medium | Reading by address is cheap; which gap a page can close is a judgment |
| **Phase 6.5** | Verify — liveness + faithfulness of quotes | `sub: explore-haiku` | medium | Entailment claim⊨quote is a judgment; on low Haiku skips checks |
| **Phase 6** | Synthesis — assembling the report from blocks | `sub: deepdive-synthesizer` | high | The long context of all sources + blocks + plan is held by the subagent, it does not enter the main thread |
| **Phase 6** | Final report write-up (language, style, cleanup) | `main` | medium | Quality writing |
| **Phase 8** | Decision walkthrough — executing the report by the Decision Spec forks with the user | `main` | high | The main thread, not a sub-agent. The quality of the questions multiplies into the applicability of the whole research — as in Phase 1, do not economize |

Phase 6 red-team: deep → `sub: deepdive-redteam` (all five roles R1–R5); medium → `sub: deepdive-redteam` (R1+R2+R4, +R5 on dissent); shallow → R1 inline, runs on `main` (without a sub-agent). Synthesis/chairman → `sub: deepdive-synthesizer` (medium/deep), `main` on shallow. Cost: +4–5 sub-agents per deep report (≈ cheap relative to search).

---

## Routing for sub-agents (Phase 4.1)

In Phase 4.1, N (2-5) sub-agents are launched in parallel. Each gets a narrow subtask. All fetch and gap agents are `sub: deepdive-fetcher` (model `haiku`, effort `medium`, both from the agent's frontmatter; do not pass them in the `Agent` call). A deviation from the default is by subtask type:

| Sub-agent subtask type | Signals | Executor | Model / Effort |
|---|---|---|---|
| Web search + extract metadata (URL/title/date/snippet) | primary channel = `web-general`, `news-current`, `forum-discussion` | `sub: deepdive-fetcher` | haiku / medium |
| Read long source + extract pinned quotes | the subtask requires reading 5-10 long pages | `sub: deepdive-fetcher` | haiku / medium (1M window) |
| Academic paper search + abstracts | primary channel = `academic`, `preprint-servers` | `sub: deepdive-fetcher` | haiku / medium |
| API-direct request + parse JSON | primary channel = `api-direct` (FRED, World Bank, etc.) | `sub: deepdive-fetcher` | haiku / medium |
| Gap wave (targeted search for a claim) | status ≠ triangulated in `claims.csv` | `sub: deepdive-fetcher` | haiku / medium |
| Code analysis (clone + grep + understand) | primary channel = `code-github` + impl-question | `sub: deepdive-fetcher` collects facts and paths; conclusions about causes — `main` | haiku / medium |
| Scraping a site with pagination/state | primary channel = `competitive-signals` + scraping | `sub: deepdive-fetcher`; on failure — `sub: general-purpose` with `model: "sonnet"`, `effort: "high"` and the fetcher's instruction in the brief (Haiku is weaker in agentic tasks, see NOTES.md) | haiku / medium |
| Heavy reasoning sub-task (rare) | the sub-question "evaluate the trade-offs between X and Y", not just fact gathering | `main` | — |

**Default for a sub-agent** if unsure → `sub: deepdive-fetcher` (haiku / medium).

> **The quality of Haiku 5.5 on fetch has not been measured.** The choice of Haiku rests on prices and NOTES.md, not on a measurement for this skill. The check is on the first real run: the share of verbatim quotes that passed `check_number_provenance` and the verify axis faithfulness. If the share is noticeably lower than Sonnet's on the same subtopic, change `model` in the frontmatter of `deepdive-fetcher`, do not pass `sonnet` in every call.

**Scoring is built in.** Each fetch sub-agent scores the source itself in the same call (reads → sets credibility/recency/bias → writes `sources/NN.md` into its own range of numbers; the fetch agent needs `Write`, so `sub: deepdive-fetcher`, not `explore-haiku` — see `subagents_v2.md`). There is no separate scoring pass.

---

## Cost economics

Model prices change faster than this file is rewritten — check the current ones through
the `claude-api` skill (it auto-syncs), not from memory. The price snapshot is dated in `NOTES_dated.md`:

| Model | Model ID | Alias in `Agent` | Input $/1M | Output $/1M | Context | Ratio vs Haiku |
|---|---|---|---|---|---|---|
| Haiku 5.5 | `claude-haiku-5-5` | `haiku` | $0.10 (≤100k prompt; above $0.50) | $0.50 (≤100k; above $2.50) | 1M | 1× |
| Sonnet 5.6 | `claude-sonnet-5-6` | `sonnet` | $2.00 | $10.00 | 1M | 20× |
| Opus 5.6 | `claude-opus-5-6` | `opus` | $4.00 | $20.00 | 1M | 40× |
| Opus 5 | `claude-opus-5` | — (by explicit ID only) | $5.00 | $25.00 | 1M | 50× |
| Fable 5.2 | `claude-fable-5-2` | `fable` | $8.00 | $40.00 | 1M | 80× nominally |

The ratio is computed from Haiku 5.5 at the ≤100k prompt rate (prices — NOTES.md). Haiku 5.5: accepts effort (default `medium`), 128K output, the tokenizer gives ~+30% tokens vs 4.5; exact specifications — NOTES.md.

**The main shift: Haiku 5.5 is tens of times cheaper than Opus.** Keeping Opus on Phase 1/Phase 6 is still pennies against the search; economize on fan-out (N sub-agents in Phase 4), not on these phases.

**Fable 5.2: cache read $0.20/MTok** (the pricing page, checked 23.11.2026), so on workloads with a reusable cache the effective price is below nominal. We do not use older Fable (Ivan's decision, 23.11.2026). This does not affect sub-agents: we do not let Fable into them anyway, and `subagentPromptCacheTtl: 1h` in settings.json works for all.

**Read the Effort in the matrix below as the desired depth, not as a session policy.** The policy (`CLAUDE.md` § Models; date — `NOTES_dated.md`): default `medium`, `xhigh` only on the irreversible. The `high`/`xhigh` cells in the matrix are justified where a phase error carries over to the whole research (Phase 1 reframing, Phase 6 red-team) — this is exactly the class "irreversible within the task". For the other cells, when in doubt lower rather than raise.

**The window is no longer a reason for Sonnet.** Haiku 5.5 has a 1M context, like the others (NOTES.md), so the subtask "read 5-10 long pages" stays with `sub: deepdive-fetcher`. Sonnet — only where Haiku does not cope in quality (agentic code, multi-criteria gates).

**Do not set Fable 5.2 as the main orchestrator.** Only on the user's explicit request and only for multi-day runs; in deepdive its price does not pay off in any phase.

## Effort: what we control and what we don't

Since Claude Code v2.1.292 the `Agent` tool accepts **`model` and `effort`**. The controllable levers:

- **main thread** — `/effort` in the session (`low`/`medium`/`high`/`xhigh`/`max`);
- **`deepdive-*` and `explore-haiku` sub-agents** — the model and effort in the frontmatter of the agent file; the Effort column of the matrix repeats the frontmatter for them and is not passed in the call. If they diverge — fix the frontmatter, not the call;
- **built-in sub-agents** (`general-purpose`) — `model` + `effort` per-call; without them they inherit the session's model and effort;
- **`Workflow` scripts** — `agent()` with `opts.effort`, as before.

`xhigh` is the working maximum for coding and agentic tasks; `max` is greedy and prone to overthinking. For deepdive: `xhigh` — only on a phase where a measurement showed a gain (effort levels on Opus 5.6 are not equal to those on 5.5, so measurements made on 5.5 do not carry over), `max` — not appropriate anywhere (research is limited by the quality of sources, not by the depth of one model's reasoning).

**Illustration (deep, ~5 sub-agents):** Phase 4 on 5×`deepdive-fetcher` (Haiku 5.5) costs pennies against Opus (prices — NOTES.md). The rule is architectural (narrow task = cheap model, do not economize on Phase 1/6), not about price.

(Check the current prices.)

---

## How to pass the model to the `Agent` tool

The deepdive agents take the model and effort from their frontmatter, the call names only the type:

```
Agent({
  subagent_type: "deepdive-fetcher",   // haiku / medium from the frontmatter; fetch+save needs Write
  description: "...",
  prompt: "..."
})
```

For a built-in type the model and effort are passed explicitly (example — escalating fetch after Haiku failed on quality; a `stop_reason: refusal` is not escalated, see "Cyber and bio topics"):

```
Agent({
  subagent_type: "general-purpose",
  model: "sonnet",
  effort: "high",
  description: "...",
  prompt: "... format and rules — read ~/.claude/agents/deepdive-fetcher.md ..."
})
```

A built-in type without `model` inherits the main thread's model (currently Opus 5.6); a forgotten `model` parameter = an expensive call.

---

## How to report to the user

On the card at the gate (Phase 3.7, `plan_gate.md`), in the "Size" line, in a few words: "cheap Haiku agents search, Opus writes and criticises". The user must be able to say "no, run everything on Opus" before the expensive phase starts. The table by phase is shown only when they ask for it.

Price only if the run is billed per token. Four medium runs on 2026-10-28, each capped at $6, cost $5.34–5.63; a full run on Opus has not been measured.

---

## Override mechanics

The user can explicitly override:

```
> deepdive X with all on opus
```

Then the router is ignored, and **all** phases and sub-agents go to Opus. The price is higher, OK for high-stakes decisions.

Similarly:
- `... with cheap mode` → everything on Haiku where possible, Sonnet only on Phase 1/6
- `... with default routing` (or nothing) → the matrix above

---

## Anti-patterns

**❌ Running the Phase 6 adversarial on Haiku.** Adversarial is critical thinking. Haiku here will be a soft pushback without a real attack on the hypotheses. Only `sub: deepdive-redteam` (Opus/high).

**❌ Running 5 parallel sub-agents all on Opus.** This multiplies the price by 5 without justification. Sub-agents with a narrow task — `deepdive-fetcher` (Haiku).

**❌ Raising Phase 4.1 fetch agents to Opus "for quality".** It is not only about price. A model's capability is orthogonal to its "prosociality" in a multi-agent configuration (Anthropic Frontier Red Team, 13.08.2026): a stronger model does not coordinate better — it acts more confidently and faster in its own way. A fetch agent has `Write` and an isolated context, that is, the right to act without supervision; on a stronger model it is not the search quality that grows but the cost of an error — a more confidently chosen wrong interpretation of the subtopic, a more confidently set `root`, a more confidently discarded source. The boundaries (the id range fixed by dispatch, the mandatory fields) hold quality better than the model class.

**❌ Treating `xhigh`/`max` as a free improvement.** A higher effort means a longer trajectory and a greater tendency to overthink. On Phase 4 this is directly harmful: the agent needs to gather sources under a fixed strategy, not reinvent it.

**❌ Not telling the user about routing.** Transparency of savings is a **feature**, not an Easter egg. Say once at the start which routing and the estimated cost.

**❌ Ignoring the override.** If the user said "everything on Opus" — obey, do not "optimize behind their back".

**❌ Hardcoded routing "always one model everywhere".** This loses the benefit of Haiku on simple work and of Opus on critical work.
