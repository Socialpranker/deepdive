# Plan-review Gate — Phase 3.7

## Contents

- When it waits
- Step 1 — Check the design
- Step 2 — Scouts
- Step 3 — The card
- Step 4 — Handling the answer
- Anti-patterns
- Phase 3.7 checklist

The only point before the expensive Phase 4 where the user can change the research. They see one card: what will be found out, how, what will not be, and one question.

**Why.** Changing the plan is the cheapest lever on the result. In IDRBench (arXiv 2601.06676, January 2026, simulated users) one exchange at the planning stage gave the largest gain of any single stage: +2.1 of the +4.7 points all stages gave together for Gemini-2.5-Pro, +8.8 of +9.7 for Llama-4-Maverick. A wrong guess about the purpose costs the whole run; an answer costs the user one line.

## When it waits

| Mode | Behavior |
|---|---|
| **shallow** | No card. One line, "doing shallow on X, checking Y", then search. |
| **medium** | Show the card. **Wait** if a guess about the purpose or the boundary could change the columns or a third of the rows, or if something the web will not answer decides the fork. Otherwise go on without waiting. |
| **deep** | Show the card and **wait** for an explicit answer. |

Waiting means ending the turn with the question. If the harness has a question tool, ask through it, with your assumption as the first option. If nobody can answer (a scheduled or headless run), take the reading closest to the user's literal words, write `assumption, not confirmed` in `plan.md` §3 and go on.

## Step 1 — Check the design

`uv run scripts/validate_phases.py --research-dir <run> --design` checks that every row of `plan.md` §9 has a refutation or closing condition and a row with queries in §12. Fix what it names before showing anything.

What a script cannot see, check yourself against `question_reframing.md` items 4 and 5: one claim per hypothesis, somebody could have published the finding, areas come from the field's own classification and from the reader's process. A warning that the rows need more sources than the mode reads → merge rows, or offer deep on the card.

## Step 2 — Scouts (a map on medium or deep, any purpose on deep)

Phase 4 searches exactly where the plan points; whatever is not in the plan will not be found. In the Anthropic Frontier Red Team measurement on vulnerability search (2026-08-13) about half of a free swarm's findings lay outside the directories that agents with an assigned area had been pointed at. Scouts buy that second coverage before the plan is fixed.

Three `deepdive-scout` agents (Haiku, web search, no source files) in ONE message, one viewpoint each:

1. the person who does the work, step by step from the first contact to the last: what comes in at each step, what decision goes out;
2. the specialist who classifies the field: the sections of handbooks, reviews and professional societies, including the ones usually left out;
3. whoever has to get it running: buy or build, connect, get permission, pay, maintain.

**Do not show them the plan's rows.** On one plan (2026-12-23, equal searches) three scouts that saw the rows returned 16 "missing" ones, and all but one only refined what was there; three that did not see them named six areas the plan lacked, and six again on a second plan.

```
lang: <run language>
Research question: <main question>. The reader and their next step: <from §3>.
Your viewpoint: <one of the three>.
Your list is an independent second one; the caller compares it with the plan.

TASK: with 5–7 quick searches list the 12–20 areas a complete map of this field must have, seen from your viewpoint. One level: areas, not details of one area.
Return ONLY JSON:
{
  "areas": [{"area": "<name>", "why": "<what the reader loses without it>", "signal": "<URL or term that suggested it>"}],
  "wrong_framing": "<if the question is worded so that it leads away from the point, say so; otherwise null>",
  "unexpected_channels": ["<registry, community or publisher worth searching>"]
}
Do NOT save files. Do NOT collect sources.
```

For decide ask for the options and the criteria that can flip the choice instead of areas; for check, for the ways the claim could turn out false.

Compare the lists with §9 yourself, starting with the areas that two or three scouts named. An area the plan lacks becomes a row, a part of a neighbouring row or a column while the sources last (`question_reframing.md` item 5); the rest go by name into "Not included" on the card, where the user can bring them back. `wrong_framing` → recheck the question and the boundary. Nothing goes into `sources/` or claims: a scout confirms nothing, it raises questions. No subagents → run two searches per viewpoint yourself, list the areas the results name, and note in §15 that no second eye looked at the plan.

## Step 3 — The card

Written in the run language, for a person who has not seen `plan.md`: no phase numbers, no channel names in code font, no file sections. It fits one screen.

```
**How I understood it.** <object, boundary, purpose in one or two sentences>
**For whom and why.** <reader → next step> <(my guess), if the request does not say it>
**What you will get.** <one line; for a map it names the columns: "a table of 12 areas: tools, proof, what it takes to start"; when things are listed, also where the list comes from: "a table of apps from the App Store and Google Play: what each does, price, size">

| | Hypothesis (or area) | What refutes it (or when the row is closed) | What exactly I look for | Where |
|---|---|---|---|---|

**The web will not answer:** <item> → <way to find out>
**Not included:** <by name: areas from the scouts or the field's classification that did not fit, later stages, whatever else a reader might expect>
**Another design:** <one real alternative>, better if <condition>
**Size:** <mode>, ~<N> sources, ~<time>; <which models search, write and criticise, in a few words>; cheaper, deeper or other models on request

<One question, with the assumption I will go on with if there is no answer>
```

- The table carries every row of §9 except those graded `none`. More than ten → join ordinary rows into a line whose closing condition is true of each; hypotheses and **deep** rows keep lines of their own.
- Row `OBJ` opens the table: what goes on the list, the catalogues, the queries as they will be typed. The user knows the words of the field and corrects them here.
- A hypothesis gives its threshold with the reason for it and ends with what changes if it is wrong: "Postgres will hold 50 tasks a second, 200 times today's load. If not, we need a separate queue".
- "What exactly I look for" names an object ("inspection counts per site, before and after"), not a topic ("data on inspections").
- "Another design" differs in what will be found out, not in the number of sources: a map instead of a choice, one country in depth instead of ten in a line, an experiment of our own instead of a literature review.
- Time: half of 32 medium runs (October–December 2026) took 1.5–3 hours from the first source to the finished report, the median 106 minutes. Deep has a single measured run, 156 minutes: call it one run, not a norm. Price only if the run is billed per token: $5–6 for medium (four runs of 2026-10-28).
- A key we do not have and that leaves a row without a strong source is named in that row's "Where": what we use instead and what the key would add.
- Genre and blocks are not on the card and are not confirmed separately: "What you will get" says it in words.
- One question. It is about the guess whose answer changes the most rows; a second only when two guesses each change most of them. If nothing is a guess, there is no question; end with "Going to search; say if something should be different".

## Step 4 — Handling the answer

- **"Ok", or silence where the gate does not wait** → Phase 4.
- **Purpose, next step or boundary changed** → back to `question_reframing.md` item 2, redo §9 and §12, show only the rows that changed.
- **A row added, dropped or reworded** → edit §9 and §12, no second card.
- **"The other design"** → rebuild §9 and §12 for it.
- **Depth or models** ("cheap mode", "all on opus") → `model_routing.md`, reflect in `plan.md`.

Copy the user's answer into `plan.md` §0 "Request verbatim", and write in §16 `plan approved by the user <date>`, `edits: <what>` or `not confirmed: <which guess>`.

## Anti-patterns

- ❌ Showing the card and launching Phase 4 in the same turn when the gate waits.
- ❌ A guess about the purpose or the reader without the words "my guess". The user cannot correct what is not marked.
- ❌ Retelling `plan.md`: risk register, glossary, blocks, a routing table by phase.
- ❌ More than two questions, or a question about something the request already says.
- ❌ Scouts briefed with the plan's rows, or their areas dropped without a word on the card.
- ❌ An empty field shown as is. Go back and finish the phase.

## Phase 3.7 checklist

- [ ] `--design` is green, the four tests and the two divisions checked by eye
- [ ] (a map, deep) Three scouts asked without the plan's rows; every area they named is in §9 or in "Not included"
- [ ] Card shown: guesses marked, what the web will not answer, what is not included, one alternative design
- [ ] Waited where the mode or a guess requires it
- [ ] The answer is in §0 and §16 of `plan.md`
