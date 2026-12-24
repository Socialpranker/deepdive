## Phase 1. Reframing

**Model:** `main` at the session's effort (`model_routing.md`). The design decides what the whole run finds, so it is not handed to a subagent.

Goal: make sure we are searching for the right thing. Most bad research comes from bad questions, not bad search.

**Steps:**
0. Set the run language from the request and write `lang: ru|en|zh` at the top of `plan.md` §0 (`languages.md`: everything the user reads is written in it, including the §0 heading). Then copy the user's messages that started the run into `plan.md` §0 "Request verbatim" as `> ` lines, without editing; for an attached document add its path and, under the quotes, what it says about the question. Their answer to the card of Phase 3.7 goes there later too. The retelling from step 1 does not replace this block: subagents see only `plan.md`, and if it holds only a retelling, a wrong reading of the question reaches the report and there is nothing to check it against. On medium/deep `validate_phases.py` fails without this block.
1. Restate the question in your own words and mark what the request does not say as a guess.
2. Name the **purpose** (decide / check / map) and fill in the **Decision Spec**. Decide and check need ≥1 if-then fork; a map needs a reader and what they do with the table. Neither ⇒ downgrade to shallow out loud.
3. **Quick look** (medium/deep): 3–8 searches for the field's words, its own divisions, who publishes, what is disputed.
4. Draft `plan.md` §9: hypotheses that pass the four tests, or a coverage map with a closing condition per row. List separately what the web will not answer and how to find it out.
5. Do not interview the user here. Guesses go on the card of Phase 3.7 with one question. Ask at once only if the request cannot be searched at all.

Procedure, tests and a worked example: `question_reframing.md`.
