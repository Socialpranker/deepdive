---
name: deepdive
description: "Web research for a decision: a report with a source and a quote under every fact, counterarguments, a recommendation. Writes the report in the language of the request (Russian, English, Chinese). Use for: \"deepdive\", \"research this\", \"dig deep\", \"back it with data\", «deepdive», «сделай ресёрч», «исследуй», «копни глубоко», «обоснуй данными», 深入研究, 调研一下, 用数据论证. NOT for: a single fact, brainstorming, an answer from the project itself, a repo audit (zodchiy), the Claude API (claude-api)."
---

# Deepdive: meta-research with discipline

A source is a file of verbatim quotes; the report is Q&A. Run scripts from `~/.claude/skills/deepdive`: `uv run scripts/X.py`. Checks print the first 15 errors and 5 warnings; use `--verbose` only while fixing a specific one. N competitors on a fixed matrix is an ordinary table, not a deepdive.

## Run language

The run is written in the language of the request: Russian, English or Chinese. Decide it at Phase 1 and write `lang: ru|en|zh` in `plan.md` §0; the report, `memo.md`, `readout.md`, the HTML/PDF and your messages to the user follow it. Headings the gates check come from the table in `languages.md`; write them exactly as given there for the run language. Quotes stay in the source's language, file names and ledger fields stay as the templates spell them.

## Depth

Default is **medium**; shallow or deep only when the topic is plainly trivial or the decision is high-stakes. A request for "short" or a low-stakes question (choosing a library, checking one claim) goes to shallow: the report has no hypothesis table and no separate adversarial review section, only one or two lines on what would refute the conclusion. In the 2026-12-02 eval, a medium report on "SQLite or DuckDB, briefly" cost $1.30 against $0.36 for the model without the skill, and the judges picked the short answer 3 votes to 1. The mode with its reason, the models in a few words and how to change them ("all on opus", "cheap mode") go on the card of phase 3.7; on shallow one line names the mode. A request for a big or thorough research is planned as deep: the gate waits, so the user can refuse before anything is spent. `model_routing.md`.

| Mode | Sources | Fetcher agents | Subagents per run in total |
|---|---|---|---|
| shallow | 5–7 | 0 | 0 |
| medium | 25–30 (out of 60–100 candidates) | up to 4 | up to ≈18 (scout, candidate pool, Haiku passes, synthesizer, red team, closing round) |
| deep | 35–45 (out of ≥100 candidates) | up to 6 | up to ≈28 |

Do not start a subagent for what the main thread closes in a few calls or what a script computes.

## Before starting

1. Find the target folder and list its contents; a similar slug means ask "is this an update?"; read `CLAUDE.md` and `memory/MEMORY.md`: do not duplicate finished work.
2. Wiki of past runs: `uv run scripts/wiki_query.py --topic "<question>"`; an unresolved contradiction goes into `plan.md` as a question. `wiki.md`.
3. Folder: the research folder named in CLAUDE.md, or `research/`, `06_Деск-ресёрч/`, `docs/research/`; otherwise `research/` (there is a manifest), `06_Деск-ресёрч/` (documents only), `~/deepdive/<slug>/` (not a git repo). Slug: Latin letters, hyphens. Show the path once.

## Workflow: <!--gen:count:phases-->13<!--/gen--> phases

Contents and gates are in `phases.yaml` (step 6.9 is not a gate phase: the gate checks the `readout.md` artifact). Each phase's details are in its own file under `references/phases/`, indexed in `workflow.md`; on entering a phase read only its file. Open the skill's files with the Read tool, not with `cat`: a shell command returns a long file as a 2 KB preview, and on 2026-12-23 a run went on without nine tenths of the search phase. Executor: `main` is the main thread, `sub` a subagent.

1. **Reframing** [`main`]: the run language; purpose: **decide**, **check** or **map**; Decision Spec: the decision or use, consumer→next step, for decide and check ≥1 fork "shows X → I do A" (neither a fork nor a reader with a next step ⇒ shallow out loud). After a quick look at the field, decide and check get 2–4 hypotheses that pass four tests, a map gets areas with a closing condition each. What the web will not answer is written down now, with a way to find it out. `question_reframing.md`, `languages.md`
2. **Genre & blocks** [`main`]: genre and blocks; the user sees them in words on the card of phase 3.7. `genres.md`, `blocks/INDEX.md`
3. **Plan** [`main`]: `plan.md` §0–16, including the search map: for every hypothesis and area, what must be found, where, with which literal queries. `plan_template.md`, `source_dispatch.md`
3.5. **Capability Discovery** [`sub: explore-haiku`] (deep; on medium when the search map relies on a key): keys, APIs, fallback. `capability_discovery.md`
3.7. **Plan-review gate** [`main` + `sub: deepdive-scout`] (skipped on shallow): for a map and on deep, three scouts first draw up their own lists of areas without seeing the plan's rows. Then one card before the expensive Phase 4: what will be found out, what refutes it, where we look, what the web will not answer, what is left out, one alternative design, one question. Deep waits for an answer; medium waits when a guess about the purpose or the boundary could change the plan. This is the only point where a person steps in, and a subagent cannot ask. `plan_gate.md`
4. **Search + TTD-DR** [`main` + `sub: deepdive-fetcher` + `sub: deepdive-synthesizer`]: queries and channels from the approved search map (`plan.md` §12); when §3 names `Objects:`, first the list of those things from their catalogues (`found_objects.py` → `found.csv`), and "only", "nobody", "empty" are written only against it; candidate pool `candidates.csv` (`deepdive-fetcher` in candidates-only mode: `explore-haiku` has no WebSearch) on the "sphere × stance" matrix and ≥1 academic API, selection for reading by sphere quotas; after Round 1, `deepdive-synthesizer` in `draft_v0` mode builds a live draft along the Decision Spec forks or the areas of the map, and the second round denoises only the gaps it names (the `draft_v0` procedure is in the `deepdive-synthesizer` agent definition); numbers first through a registry/API; fetchers get disjoint id ranges and different search axes; every selected URL goes through `fetch_source.py` first (it saves the text for `check_source_quotes.py` and finds open copies of papers itself), WebFetch last and with `text: -`; whatever did not open is collected by `blocked_report.py`, and the main thread reads up to 10 important pages in the built-in browser (`p4_search.md` §4.2b); `state.md` is rewritten before each round (≤6 KB), otherwise the context accumulates the transcript. `subagents_v2.md`
5. **Claims-ledger** [`sub: explore-haiku`]: first `uv run scripts/normalize_roots.py --research-dir <run> --write` (merges duplicate `root:` from different fetchers), then `claims.csv`; status and confidence ceiling are computed by `score_claims.py --write`, not by the model (it overstates). `source_scoring.md`
5.5. **Evidence filter** [`sub: explore-haiku`] (medium/deep): relevance×authority; `unknown` is quarantined. `evidence_filter.md`
5.7. **Wiki cross-check** [`sub: explore-haiku`] (medium/deep): before synthesis; a conflict with past research means both positions go into the report. `wiki.md`
6. **Synthesis + red team** [`sub: deepdive-synthesizer` + `sub: deepdive-redteam`; shallow: `main`]: `outline.md` → report section by section → `numbers.csv` (shares, CAGR, CI are computed by code) → hostile roles (deep with contested hypotheses: `deepdive-redteam` as Pairwise Tournament) → closing round: the open pages that answer a gap the critics named are read now, up to 10, and every gap gets a row in `findings/closing.csv` (`closing_round.py`) → one remediation round for HIGH → `memo.md`. The synthesizer reads the full `sources/` with `used: Y` in a 1M window, `evidence/CN.md` serves as the quote index. Sources and blocks are read by the synthesizer; the main thread reads only its summary and `memo.md`. Finder ≠ fixer. `phases/p6_synthesis.md` "Orchestration", `adversarial_pass.md`
6.5. **Verify** [`sub: deepdive-verifier`, Opus/medium; cross-vendor: `GeminiProvider`] (medium/deep, Haiku as judge is forbidden): five axes → `.verify/*.json`; four check the report against the sources, the fifth (Question fit) checks the answer against `plan.md` §0 "Request verbatim"; the report is fixed, not the ledger. `runtime_verification.md`
6.9. **Human version** [`main`] (medium/deep): `readout.md` in the run language (the answer to the question first, the table of what was found second, advice only when the purpose is `decide` or the request asks for it) and `figures.csv` (the number that carries the answer goes on the color cover, a card that rests on three numbers of one unit gets a drawing), then the plain-language pass (`humanizer-ru` for a Russian run if installed, otherwise the checklist in `languages.md`), then the qualifier and Question fit axes on the finished text (`deepdive-verifier`: cutting drops conditions), then `uv run scripts/build_report.py <run> --shots` and a look at the pictures of the page. `report_export.md`
7. **Refresh targets + swarm post-processing** [`main`] (medium/deep): `refresh_targets.md`, then `collect_observations.py` → `update_priors.py` → `promote_candidates.py --track`; order and flags are in `swarm_postprocess.md`, read it before the first call.
8. **Decision walkthrough** [`main`] (always): go through the `memo.md` forks with the user; do not answer the forks for them. Outcome → `application.md`. `decision_walkthrough.md`

## Stop criteria: by content, not by budget

**Stop**: every row of `plan.md` §9 closed: a hypothesis confirmed or refuted by ≥3 sources of different types or marked "too little data", an area by its own closing condition or marked "searched, nothing found"; ≥1 search for the opposition ("X criticism / problems with X") worked through; 4+ source types; saturation: 5 sources in a row with no new `claim_id` and no new `root:` (count by files).
**Not a stop**: sources contradict each other (dig for the reason), all of one type, a counterargument left unexamined.
**Budget**: on medium/deep, red team (6), Verify (6.5), `readout.md` (6.9) and `finish.py` are never skipped or merged into one agent. With a money limit (`--max-budget-usd`), set aside ~40% for phases 6–Finish before Phase 4 and cut search rounds and the number of fetchers, not the late phases; a cut goes on the memo's `Cut:` line. N9 (2026-10-28) spent the budget on search and stopped before red team with `Cut: —`.
**Dead end**: the third search in a row gives sources with `total < 8` ⇒ stop, write "literature is weak" in Open Questions, propose an interview or an experiment.

## Finish-up

0. **Run `uv run scripts/finish.py --research-dir <root>/<slug>`** (`--offline` without network): it builds `sources.csv`, reconciles the ledger, runs liveness, writes to the wiki and finally runs `validate_phases.py --strict`. Red ⇒ a phase was skipped: finish it, rerun, and do not report "done" until green. Do not run the steps one by one: a skipped flag is a skipped phase.
1. To the person: one link to `<date>_<slug>.html` (desktop: `SendUserFile`), below it the PDF and the run folder; do not bring `memo.md` or the technical report into the chat.
2. A 5–8 line summary in the language of `readout.md`, without ledger codes: answer · what would change the decision · main counterargument · what we did not find · walkthrough outcome.
3. Propose 2–3 next research runs; if there is `memory/`, 1–3 memory candidates.

## Don'ts

Full wording and run artifacts: `phases/rules.md`.
- Do not skip 5.5, 5.7, red team (medium/deep) or Phase 8; do not start medium/deep without an if-then fork or a reader with a next step, and do not invent a fork for an overview; do not end on "it depends".
- Do not claim more confidence than `score_claims.py` gives: without a primary source no higher than `medium`, an unresolved `dissent` from a strong source = `contested`, do not copy `root:`/`discovery_path:`.
- A number without a producer and `data_as_of` does not go into `memo.md`; percentages and shares only in `numbers.csv` with a `formula`: the 6.5 axes do not check arithmetic.
- Go around WebFetch only through `uv run scripts/fetch_source.py` (`references/fetch_ladder.md`), not `curl`: the script reads robots.txt and strips prompt injection from the page.
- Do not put fetch agents on opus "for quality" (it raises the confidence of errors, not quality); the second round gets only gaps, not the neighbours' findings.
- Quote no more than 25 words verbatim from one source; a fact from memory is taken without a web check only if the chance it has changed is <10%.
- Do not skip the plain-language pass on `readout.md` and do not run it on the technical report; do not hand `memo.md` to a person instead of the page.

## Update mode

`update <slug>` / "update research X" / «обнови ресёрч X»: a delta, not a replay: `diffs/<date>_delta.md`, a new report only if the delta is substantial (the user decides), after the delta `wiki_ingest.py` and `wiki_pair.py build`. `refresh_protocol.md`

## References: read on entering a phase, not in advance

Files per phase are named above. Base for medium/deep: the current phase's file from `phases/`, `question_reframing.md`, `languages.md`, `plan_gate.md`, `genres.md` (<!--gen:count:genres-->6<!--/gen--> genres), `blocks/INDEX.md` (<!--gen:count:blocks-->106<!--/gen--> blocks), `channels.md` (<!--gen:count:channels-->29<!--/gen--> channels), `source_dispatch.md`, `model_routing.md`, `wiki.md`. Conditional: `awesome_lists_registry.md` (3.5), `stat_sources/INDEX.md` and `api_sources/INDEX.md` (<!--gen:count:api-->47<!--/gen-->+ endpoints; when a subquestion is quantitative, keys via env vars), `fetch_ladder.md` (4.2), `NOTES_dated.md` (dated facts).
