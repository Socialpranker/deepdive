## Phase 1. Reframing

**Model:** `opus` / `high` (see `model_routing.md`). The quality of reframing determines the whole research — do not economize.

Goal: make sure we are searching for the right thing. Most bad research comes from bad questions, not bad search.

**Steps:**
0. Set the run language from the request and write `lang: ru|en|zh` at the top of `plan.md` §0 (`languages.md`: everything the user reads is written in it, including the §0 heading). Then copy the user's messages that started the run into `plan.md` §0 "Request verbatim" as `> ` lines, without editing. Their answers to the clarifying questions from step 5 go there later too. The retelling from step 1 does not replace this block: subagents see only `plan.md`, and if it holds only a retelling, a wrong reading of the question reaches the report and there is nothing to check it against. On medium/deep `validate_phases.py` fails without this block.
1. Rewrite the question in your own words: "I understand the task like this: …". This checks that the pictures match.
2. Assemble the **Decision Spec** (3 mandatory fields: the decision as verb+object+deadline / consumer→their next step / ≥1 if-then fork "shows X → I do A"). No fork at all ⇒ an honest downgrade to shallow "curiosity". Check `~/.claude/research/applications_ledger.csv` for a pattern of unapplied runs. Details — `question_reframing.md` item 2.
3. Formulate 2–4 refutable hypotheses. Not "study the topic" (that is not a hypothesis), but "X is better than Y on Z" (refutable).
4. Formulate the stopping criteria. Without them the research goes on forever.
5. If something is murky — ask ≤3 clarifying questions (the fifth triage criterion — the question "what will you do differently depending on the answer?" — is mandatory if the forks cannot be derived). If the user answers "don't know" — proceed with an explicit assumption.

See `question_reframing.md` for templates and push-back scenarios.
