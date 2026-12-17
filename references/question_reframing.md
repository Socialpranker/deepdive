# Question Reframing — Phase 1 of deepdive

Goal: before any search, make sure we are looking for the right thing. Most bad research is badly posed questions, not bad search.

## What the phase does

1. **Rewrite the question in your own words.** Start with "I understand the task like this: …". This is not politeness, it is a check: do you see the same thing the user said?

2. **Assemble the Decision Spec — a structural contract instead of a one-line "decision".** Motive: the main failure of research is not bad search but a report that leads nowhere, because the author does not know what they will do with the answer. Three mandatory fields (they go into `plan.md` §0, are shown at gate 3.7, are executed in Phase 8):
   - **Decision/action**: verb + object + deadline ("choose a payment provider by 15.08"). Not "understand the topic".
   - **Consumer and their next step**: who reads the report and what they physically do afterwards (commits the choice themselves / an investor reads 1 page / a colleague embeds it in their document).
   - **If-then forks** (≥1, refutable): "if the research shows X — I do A; if Y — I do B".

   **The fork test is strict.** No if-then fork at all ⇒ the research will change nothing ⇒ an honest downgrade to shallow "curiosity" mode with an explicit note in plan.md — without the heavy pipeline. This is not a punishment but a saving: the deep budget is not spent on a doc that leads nowhere. A vague answer (no verb/artifact/deadline) → one push-back, then an assumption marked "application is the agent's hypothesis, not confirmed by the user".

   **Ledger check.** If `~/.claude/research/applications_ledger.csv` exists — read the last rows before reframing. ≥2 unapplied runs in a row (status `unused`/`deferred`) → show the pattern to the user: "the last N researches did not lead to a decision — here are their unformulated specs; how is this one different?"

3. **Formulate hypotheses.** 2–4 of them. A hypothesis is a statement that data can refute. Not "study the topic" (that is not a hypothesis), but "X is better than Y by criterion Z" (can be refuted).

3.5. **Multi-perspective decomposition (STORM) — for coverage.** Besides hypotheses, generate N perspective personas; each looks at the topic from its own angle and gives its own set of sub-questions. Different perspectives → different questions → wider coverage BEFORE the search. This is *proactive* coverage: it complements the post-hoc gap-hunter (R3 from Phase 6), does not duplicate it. Gate: shallow — skip; medium — 2–3 personas; deep — 3–5. Example personas: practitioner-adopter / skeptic-critic / economist (cost) / historian of the field (how we got to the current state) / bearer of the opposing school. The personas' sub-questions go to Phase 3 (plan → subtopic↔blocks) and Phase 4 (search). Anti-pattern: clone personas asking the same question — if the perspectives do not give DIFFERENT sub-questions, there are fewer of them than it seems.

3.6. **Router by question profile — classify the type, it steers the decomposition.** Do not choose the splitting method "by feel" — first determine which type the question leans toward, because the type dictates both the form of the decomposition and the priority channels. This is a heuristic, not a rigid tree: a question can mix types — then take the dominant one and mark the admixture.

   | Question type | Signal | Decomposition | Channel emphasis |
   |---|---|---|---|
   | **Factual** | "how many / when / what is X" — a point fact | Flat: 1–3 independent sub-questions, in parallel. Least-to-most NOT needed | primary + academic |
   | **Multi-step** | "how will X affect Y, **given** Z" / "what follows from A for B" — the answer of an early link is needed by a later one | **Least-to-most (F6)**: levels L1→L2 with accumulated carried context. NOT a flat parallel list | depends on the links |
   | **Relational** | "how are X and Y connected", "who influences whom", networks/hierarchies/dependencies | Sub-questions around *links*, not entities; look for explicit graphs/relation tables | code-github, industry-reports, primary |
   | **Comparative** | "X vs Y", "which to choose", "best of N" | Sub-questions = comparison axes (the same for all candidates) → matrix C1/C7; opposition-queries on each are mandatory | competitive-signals + independent reviews |
   | **Landscape/mapping** | "map of the field X", "who the players are", "how the market works" | Sub-questions = segments/dimensions of the field; profiles M1-M12 | broad multi-channel, discovery patterns |

   Announce the chosen type in one line in the reframing ("the question is multi-step → least-to-most L1→L2"). The type also suggests the **depth mode**: a pure factual question leans toward shallow, a multi-step/comparative high-stakes one toward deep. The router does NOT replace `source_dispatch.md` (Phase 4.0, matches the sub-question topic to channels) — the router chooses the *splitting method* BEFORE the sub-questions exist; dispatch distributes the finished sub-questions across channels.

4. **Formulate stopping criteria.** What counts as a "sufficient answer". Without them the research goes on to infinity.

5. **Clarification triage — decide whether questions are needed, by criteria (not "always ask").** This is the first step of the Plan-review gate (Phase 3.7, see `plan_gate.md`). Ask 1–3 questions ONLY if: the decision this supports cannot be derived; a key term is ambiguous and changes the scope; the frame (time/geo/audience/industry) is unclear and this changes the search; they ask to "compare/choose" without a criterion. Otherwise say "scope is clear, starting" and ask no questions: an extra question on an unambiguous request is friction. If the user says "don't know" — move on with an explicit assumption: "Then I assume that …". At most 3 questions, then an assumption.

   **The fifth criterion is mandatory and independent of the four above:** if no if-then fork of the Decision Spec (item 2) can be derived from the request and context — ask "What will you do differently depending on the answer?" even when the other criteria are silent. You can pass all four (the decision seems derivable, the term is unambiguous) and still not understand how the result connects to action — this is exactly how inapplicable reports are born. This question does not count as "extra friction": without a fork, research by definition changes nothing.

## Reformulation templates

**Bad:** "Расскажи про data warehouse решения." (Tell me about data warehouse solutions.)
**Good:** "I understand the task like this: you want to compare 4–5 leading data warehouse platforms in order to choose the stack for a new analytics project. Hypotheses: (1) Snowflake's main advantage is the separation of compute/storage, (2) BigQuery's is serverless and GCP integration, (3) ClickHouse's is cost at large volumes. Stopping criterion: 3 independent confirmations per hypothesis. The decision this supports: which platform to take as the baseline."

**Bad:** "Что там с edge computing?" (What's up with edge computing?)
**Good:** "I understand it like this: you want a map of the edge computing industry — who the players are, which use cases dominate, where the boundary with cloud lies. Hypotheses: (1) the niche "AI inference at edge" is consolidating around three vendors, (2) the IoT segment is fragmented by verticals, (3) the telecom 5G driver matters more than industrial. Decision: where it makes sense to build a product."

## Push back scenarios

If the user gave a request that is too general with no explicit decision — do NOT start the research right away. Answer like this:

> Before digging in — two questions (or three, if needed).
>
> 1. What decision should this research support? (If it is just curiosity — say so, I will do a shallow one in 15 minutes.)
> 2. Is there already a hypothesis we are testing? Or do you want a map of the field with no priority?
> 3. (If applicable) What is the project context — is it for a specific project/decision, or a standalone topic?

If the user does not answer — do not get stuck. Move on with an explicit assumption and the note "assumption accepted unilaterally, may be revised".

## Anti-patterns

- ❌ Silently start googling because "it's clear anyway".
- ❌ Ask 6+ clarifying questions and wait. The user will not fill all of that in.
- ❌ Formulate hypotheses "positively" ("X is good because …") — that is not a hypothesis, it is a conclusion. A hypothesis must be refutable.
- ❌ Not fix a stopping criterion. Then the research goes on until the model gets tired.
- ❌ Accept a vague "I'll understand better / I'll make a decision" as a Decision Spec. Without verb+object+deadline and at least one if-then fork it is not a decision but an excuse — push back once, then an explicit assumption.
- ❌ Launch medium/deep without a single if-then fork "out of respect for the request". No fork — no application; an honest shallow is cheaper than a dead deep report.

## Phase 1 checklist

- [ ] Rewrote the question in my own words
- [ ] Assembled the Decision Spec: decision (verb+object+deadline) + consumer and their next step + ≥1 if-then fork — OR an explicit downgrade to shallow "curiosity"
- [ ] Checked applications_ledger.csv (if present) for a pattern of unapplied runs
- [ ] Formulated 2–4 refutable hypotheses
- [ ] (medium/deep) Generated 2–5 perspective personas and their sub-questions for coverage
- [ ] Defined stopping criteria
- [ ] Clarification triage: asked ≤ 3 clarifications OR explicitly decided "scope is clear, not asking"
- [ ] Collected user context (who, why, what baseline knowledge — for section 0 of plan.md)
- [ ] Ready to move to phase 2 (genre selection — choosing the report genre)

After phase 2 comes phase 3 (the plan), into which we carry everything collected here + the genre + blocks. Everything collected here (reframing + hypotheses + personas + stop criterion) is what the **Plan-review gate (Phase 3.7, `plan_gate.md`)** will show the user before the search starts.
