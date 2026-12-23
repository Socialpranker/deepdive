# Genres — block presets

## Contents

- How to use
- Search channels by genre
- Stat sources by genre
- Genre selection heuristic
- qa — open research
- explainer — "how X works"
- decision — "which to choose, X or Y"
- landscape — "map of the field"
- validation — "is X true"
- custom — assembled for the question
- Composition rules

Six genres of the final report. Five standard ones are block presets. The sixth is custom (assembled for the question).

## How to use

1. After reframing (Phase 1) the skill determines the genre from the wording of the question.
2. The genre and the blocks go into `plan.md` §7 and §8. The user sees them in words on the card at the gate ("What you will get", `plan_gate.md`) and corrects them there.
3. The final `<date>_<genre>.md` is built from the blocks in the given order.

## Search channels by genre

See `channels.md` for the full catalog of <!--gen:count:channels-->29<!--/gen--> channels. Here — the recommended mix per genre.

| Genre | Primary channels | Secondary | Use sparingly |
|---|---|---|---|
| **explainer** | web-general, academic, wikipedia-references, code-github | books-literature, video-talks, expert-individual | social-twitter |
| **decision** | web-general, forum-discussion, industry-reports, code-github (tech) | expert-individual, surveys-polls, podcasts | conference-proceedings |
| **landscape** | competitive-signals, news-current, industry-reports, product-analytics | patents, forum-discussion, trade-associations, industry-specific | social-twitter |
| **validation** | academic, preprint-servers, conference-proceedings | forum-discussion (opposition), expert-individual, surveys-polls, archive-historical | patents |
| **qa** | web-general + 2-3 per subtopic | varies | — |
| **custom** | for the selected blocks | varies | — |

## Stat sources by genre

See `stat_sources/INDEX.md`. Relevant categories:

| Genre | Relevant stat_sources categories |
|---|---|
| **explainer** | core/science.md, core/gov_macro.md (if macro), industries/<industry>.md (if industry) |
| **decision** | core/consulting_industry.md, core/consumer_digital.md (for tech), industries/<industry>.md, core/companies_public.md (for evaluating a public company) |
| **landscape** | core/companies_private.md, core/companies_public.md, core/consulting_industry.md, industries/<industry>.md |
| **validation** | core/science.md (retractions, replications), core/health.md (if medical), core/gov_macro.md (for quantitative claims) |
| **qa** | varies by subtopic |
| **custom** | for the selected blocks (`data-table` → numbers categories, `risk-register` → relevant industry, etc.) |

## Genre selection heuristic

The purpose from Phase 1 decides first (`phases/p2_genre.md` step 2); the wording refines it:

| Signals in the question | Genre |
|---|---|
| "как устроен", "как работает", "что такое", "расскажи про устройство", "mental model" (how it is built, how it works, what is, tell me about the structure) | **explainer** |
| "что выбрать", "X или Y", "какой лучше", "брать ли", "куда вложить", "какую купить" (which to choose, X or Y, which is better, whether to take it, where to invest, which to buy) | **decision** |
| "карта", "кто делает", "игроки в", "landscape", "competitive", "кто пишет про" (map, who makes, players in, who writes about) | **landscape** |
| "правда ли", "работает ли", "эффективен ли", "вредно ли", "действительно ли", "миф или факт" (is it true, does it work, is it effective, is it harmful, is it really, myth or fact) | **validation** |
| "изучи", "разбери", "копни" (study, analyze, dig into), an open question without an explicit genre, a series of related Qs | **qa** |
| "по показателям", "по метрикам", "по критериям" (by indicators, by metrics, by criteria), a mix of genres, non-standard | **custom** |

If the signals point to several genres, take the one that fits the purpose, otherwise custom.

**The consumer overrides the topic.** Signals from the wording are only the first filter; the final form is dictated by the Decision Spec from Phase 1 (`plan.md` §3): **form = a function of the consumer's process, not of the topic type**. The same question "market map of X" for an investor reading one page before a meeting is a decision-memo with a compare matrix, not a 40-page landscape; for oneself-in-the-archive — a full landscape. Check before fixing the genre: "will the consumer from the Decision Spec be able to take their next step on receiving a document of this form?" If not — the genre was chosen for the topic, not for the application; change it.

---

## qa — open research

**When:** A series of related questions, meta-research, a topic without an explicit genre.

**Required blocks:** `tldr`, `qa-list`, `map-of-sources`, `metadata`. For medium/deep — also mandatory: `background` [F9], `so-what-for-you` [Z12], `actionable-next-steps` [Z4] (optional if the purpose is `map`), `confidence-summary` [Z7].

**Recommended order:**
```
1.  tldr                      [F1]
2.  background                [F9]
3.  decision-context          [F2]   (if there is a decision)
4.  qa-list                   [A3]   ← main section
5.  hypotheses-outcome        [A4]   (if the plan had hypotheses)
6.  counter-arguments         [Z1]   (medium/deep)
7.  open-questions            [Z2]
8.  next-research             [Z3]
9.  confidence-summary        [Z7]
10. so-what-for-you           [Z12]  (before Z4)
11. actionable-next-steps     [Z4]
12. map-of-sources            [Z5]
13. findings-index            [Z6]   (if any)
14. metadata                  [F5]
```

**Optional additions:**
- `key-finding-callout` [F6] if there is one dominant insight

---

## explainer — "how X works"

**When:** To understand how the topic works, a mental model, not a decision.

**Required blocks:** `tldr`, `mental-model`, `stepwise`, `map-of-sources`, `metadata`. For medium/deep — also mandatory: `background` [F9], `so-what-for-you` [Z12], `actionable-next-steps` [Z4] (optional if the purpose is `map`), `confidence-summary` [Z7].

**Recommended order:**
```
1.  tldr                      [F1]
2.  background                [F9]
3.  prerequisites             [E8]   (if the reader needs it)
4.  glossary-mini             [E2]   ← terms before the diagram
5.  mental-model              [E1]   ← diagram of how it is built
6.  stepwise                  [E4]   ← how it works
7.  variants                  [E5]   (if there are implementation options)
8.  worked-example            [E6]   (for education-style)
9.  common-confusions         [E7]
10. failure-modes             [E10]  (for technical topics)
11. edge-cases                [E11]  (optional)
12. design-rationale          [E12]  (for an architecture explainer)
13. counter-arguments         [Z1]
14. open-questions            [Z2]
15. next-research             [Z3]
16. confidence-summary        [Z7]
17. so-what-for-you           [Z12]  (before Z4)
18. actionable-next-steps     [Z4]
19. map-of-sources            [Z5]
20. metadata                  [F5]
```

**Subset for deep technical:**
- + `flow-diagram` [E13] or `state-machine` [E14] instead of stepwise
- + `analogy` [E9] for very complex topics
- + `tech-stack-context` [X6] for a tech foundation

**Optional additions:**
- `historical-context` [X4] if "how we got here" matters

---

## decision — "which to choose, X or Y"

**When:** Comparing options to make a decision. With an explicit recommendation.

**Required blocks:** `tldr`, `decision-context`, `options-matrix`, `recommendation-conditional`, `map-of-sources`, `metadata`. For medium/deep — also mandatory: `background` [F9], `so-what-for-you` [Z12], `confidence-summary` [Z7].

**Recommended order:**
```
1.  tldr                      [F1]
2.  background                [F9]
3.  executive-summary         [F7]   (optional, for stakeholders)
4.  decision-context          [F2]   ← decision frame
5.  options-matrix            [C1]
6.  weighted-score            [C2]   (if the criteria are not equal)
7.  feature-matrix            [C10]  (for product decisions)
8.  pros-cons-each            [C9]   (alternative to matrix for quick)
9.  best-fit-when             [C3]
10. trade-offs                [C5]
11. reversibility-stakes      [C4]
12. cost-benefit              [C8]   (for financial)
13. risk-register             [A6]   (for risky ones)
14. pre-mortem                [C7]   (high-stakes)
15. migration-path            [C11]  (if reversible)
16. decision-tree             [C12]  (for complex multi-condition)
17. kill-criteria             [C13]
18. counter-arguments         [Z1]
19. recommendation-conditional [C6]  ← final recommendation
20. confidence-summary        [Z7]
21. so-what-for-you           [Z12]  (before Z4)
22. actionable-next-steps     [Z4]
23. assumptions-log           [Z8]
24. open-questions            [Z2]
25. next-research             [Z3]
26. map-of-sources            [Z5]
27. metadata                  [F5]
```

**Subsets:**
- **Quick decision (shallow):** tldr + decision-context + pros-cons-each + best-fit-when + recommendation-conditional + sources + metadata
- **High-stakes (deep):** all blocks + pre-mortem + kill-criteria

---

## landscape — "map of the field"

**When:** Players/solutions in a field, without a priority of choice.

**Required blocks:** `tldr`, `scope`, `categories`, `profile-card`, `map-of-sources`, `metadata`. For medium/deep — also mandatory: `background` [F9], `so-what-for-you` [Z12], `actionable-next-steps` [Z4] (optional if the purpose is `map`), `confidence-summary` [Z7].

**Recommended order:**
```
1.  tldr                      [F1]
2.  background                [F9]
3.  scope                     [F3]   ← boundaries of the map
4.  categories                [M1]   ← division of the field
5.  profile-card × N          [M2]   ← player cards by category
6.  key-people                [P3]   (for deep landscapes)
7.  positioning-map           [M3]
8.  value-chain               [M8]   (industry analysis)
9.  network-graph             [M9]   (relationships)
10. funding-tree              [M10]  (startup ecosystem)
11. geographic-distribution   [M11]  (geo-distributed)
12. lifecycle-stage           [M12]
13. trends                    [M4]
14. white-spaces              [M5]   (for product strategy)
15. ecosystem                 [X7]   (broader context)
16. counter-arguments         [Z1]
17. open-questions            [Z2]
18. next-research             [Z3]
19. update-triggers           [Z10]  ← a landscape goes stale quickly
20. confidence-summary        [Z7]
21. so-what-for-you           [Z12]  (before Z4)
22. actionable-next-steps     [Z4]
23. map-of-sources            [Z5]
24. metadata                  [F5]
```

**Subsets:**
- **Minimal landscape:** tldr + scope + categories + profile-cards + trends + sources + metadata
- **Investment-focused:** + funding-tree + key-people + lifecycle-stage + white-spaces

---

## validation — "is X true"

**When:** Checking a claim. With a verdict.

**Required blocks:** `tldr`, `claim-precise`, `falsification-criteria`, `evidence-graded`, `verdict-conditional`, `map-of-sources`, `metadata`. For medium/deep — also mandatory: `background` [F9], `so-what-for-you` [Z12], `confidence-summary` [Z7].

**Recommended order:**
```
1.  tldr                      [F1]
2.  background                [F9]
3.  claim-precise             [F4]   ← precise wording
4.  scope                     [F3]   ← where applicable
5.  base-rates                [V4]   (for probabilistic claims)
6.  falsification-criteria    [V1]   ← BEFORE evidence
7.  evidence-graded           [V2]   ← FOR/AGAINST
8.  conflicting-evidence      [V3]   (if any)
9.  replication-status        [V7]   (for scientific claims)
10. sample-size-analysis      [V8]   (for quantitative)
11. methodology-critique      [V9]   (deep)
12. expert-opinion            [P7]   (if expert-driven)
13. bayesian-update           [V10]  (for probabilistic)
14. verdict-conditional       [V5]   ← main verdict
15. what-would-change-verdict [V6]
16. common-confusions         [E7]   (a claim is often confused with X)
17. counter-arguments         [Z1]
18. confidence-summary        [Z7]
19. so-what-for-you           [Z12]  (before Z4)
20. actionable-next-steps     [Z4]   (what to do with this verdict)
21. assumptions-log           [Z8]
22. open-questions            [Z2]
23. next-research             [Z3]
24. map-of-sources            [Z5]
25. metadata                  [F5]
```

**Subsets:**
- **Quick validation:** tldr + claim-precise + falsification-criteria + evidence-graded + verdict-conditional + sources + metadata
- **Scientific validation:** all + methodology-critique + replication-status + sample-size

---

## custom — assembled for the question

**When:** The question fits none of the standard genres. Hybrid questions. Specific analytical tasks.

**Required (always):** `tldr`, `map-of-sources`, `metadata`. For medium/deep — also mandatory: `background` [F9], `so-what-for-you` [Z12], `actionable-next-steps` [Z4] (optional if the purpose is `map`), `confidence-summary` [Z7].

**Block selection heuristic:**

The skill looks at the signals in the question:

| Signal | Add block |
|---|---|
| "по показателям / метрикам / KPI" (by indicators / metrics / KPI) | `data-table` [A1], `metric-tracker` [N1] |
| "топ N", "лучшие", "ранжируй" (top N, the best, rank) | `ranked-list` [M7] |
| "как X эволюционировал", "история X" (how X evolved, history of X) | `timeline` [A2], `historical-context` [X4], `genealogy` [M6] |
| "риски X", "опасности" (risks of X, dangers) | `risk-register` [A6], `failure-modes` [E10] |
| "SWOT X", "strengths/weaknesses" | `swot` [A5] или `swot-extended` [A11] |
| "макро среда", "среда" (macro environment, environment) | `pestle` [A12] |
| "стоит ли инвестировать", "cost / benefit" (is it worth investing) | `cost-benefit` [C8], `unit-economics` [N4] |
| "конкуренты + показатели" (competitors + indicators; as in my case) | `data-table` + `profile-card` + `trends` + `competitors` mix |
| "команда", "кто работает", "структура" (team, who works, structure) | `team-org` [P2], `key-people` [P3] |
| "пользователи / клиенты" (users / customers) | `persona` [P1], `user-journey` [P4] |
| "почему так / root cause" (why so / root cause) | `5-whys` [A10], `dependency-graph` [A7] |
| "узкие места", "bottleneck" (bottlenecks) | `bottleneck-analysis` [A8] |
| "силы за и против изменения" (forces for and against change) | `force-field` [A9] |
| "до и после" (before and after) | `before-after` [A13] |
| "forecast / прогноз" (forecast) | `forecast` [N7] + `historical-data` [N8] |
| «market size / TAM» | `market-sizing` [N2] |
| "regulatory / законы" (regulatory / laws) | `regulatory` [X1] |
| "culturally / по культурам" (culturally / by cultures) | `cultural-context` [X3] + `geo-context` [X2] |
| "политика / sanctions / geopolitics" (politics / sanctions / geopolitics) | `political-context` [X5] |
| "экосистема" (ecosystem) | `ecosystem` [X7] |
| "mental model / устройство" (mental model / structure; as part of a hybrid) | + `mental-model` [E1] + `glossary-mini` [E2] |
| "выбор" (choice; as part of a hybrid) | + `options-matrix` [C1] + `recommendation-conditional` [C6] |

**Base scaffolding for custom:**
```
1. tldr [F1]
2. background [F9]
3. scope [F3] (if boundaries matter)
4. <blocks selected by the heuristic>
5. counter-arguments [Z1]
6. open-questions [Z2]
7. next-research [Z3]
8. confidence-summary [Z7]
9. so-what-for-you [Z12] (before actionable-next-steps)
10. actionable-next-steps [Z4]
11. map-of-sources [Z5]
12. metadata [F5]
```

### Examples of ready custom sets

**Competitors by indicators:**
```
[tldr, scope, data-table, profile-card×N, trends, counter-args, open-q, next-research, sources, metadata]
```

**Hybrid explainer + decision (like "how X works and what to choose"):**
```
[tldr, mental-model, glossary-mini, stepwise, options-matrix, best-fit-when,
recommendation-conditional, counter-args, sources, metadata]
```

**Risk analysis for a decision:**
```
[tldr, decision-context, risk-register, failure-modes, force-field, pre-mortem,
actionable-next-steps, sources, metadata]
```

**Cost-benefit personal decision:**
```
[tldr, scope, cost-benefit, pros-cons-each, decision-tree, recommendation-conditional,
actionable-next-steps, sources, metadata]
```

**Historical deep-dive:**
```
[tldr, scope, timeline, historical-context, genealogy, key-people, mental-model,
counter-args, open-q, sources, metadata]
```

**Behavioral analysis:**
```
[tldr, scope, persona, user-journey, behavioral-patterns, incentive-structure,
counter-args, open-q, sources, metadata]
```

---

## Composition rules

### What is always there
- `tldr` [F1] — the first block (but written LAST)
- `map-of-sources` [Z5] — mandatory
- `metadata` [F5] — last (footer)
- For medium/deep in ALL genres — mandatory: `background` [F9], `so-what-for-you` [Z12], `actionable-next-steps` [Z4] (optional if the purpose is `map`), `confidence-summary` [Z7] (see the genre sections above).

### Mutually exclusive (do not use together)
- `glossary-mini` OR `glossary-full` OR `glossary-link` — choose ONE
- `swot` OR `swot-extended` — not both
- `options-matrix` without weights OR `weighted-score` — usually one (but both are acceptable for a full decision)
- `mental-model` OR `flow-diagram` OR `state-machine` — choose by the type of system

### Dependency order
- `glossary-*` comes BEFORE `mental-model` (terms before the diagram)
- `background` [F9] comes RIGHT AFTER `tldr`/before `scope` — the "why the question" context before the frame and the content
- `scope` BEFORE the main blocks (frame before content)
- `claim-precise` BEFORE `falsification-criteria` BEFORE `evidence-graded`
- `base-rates` BEFORE `evidence-graded` (prior before update)
- `counter-arguments` AFTER the main content, BEFORE closing
- `recommendation-conditional` AFTER all comparison blocks
- `so-what-for-you` [Z12] AFTER `confidence-summary`/`map-of-sources` sections, but BEFORE `actionable-next-steps` [Z4] — first the projection onto the case, then the concrete actions

### Density rules
- Shallow report: 5-9 blocks
- Medium report: 9-15 blocks
- Deep report: 15-25 blocks
- Do not breed blocks for plumage. Only if each answers a specific part of the question.
