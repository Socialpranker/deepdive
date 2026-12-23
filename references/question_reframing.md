# Question Reframing — Phase 1 of deepdive

## Contents

- 1. Restate the question
- 2. Purpose and Decision Spec
- 3. Quick look at the field
- 4. Hypotheses: four tests
- 5. Coverage map
- 6. What the web will not answer
- 7. Questions to the user
- Worked example
- Anti-patterns
- Phase 1 checklist

Goal: before any search, settle what the answer is for, what exactly would settle it, and what the web cannot settle. Most bad research is a badly posed question carried out correctly.

The phase produces a draft of `plan.md` §3 (Decision Spec) and §9 (hypotheses and areas). The user sees it as one card at the gate (Phase 3.7, `plan_gate.md`).

## 1. Restate the question

"I understand the task like this: …". Name the object, the boundary (geography, period, audience) and what the user will hold in their hands at the end. Mark every part that the request does not say as a **guess**. The gate asks about guesses, not about what the user already said.

## 2. Purpose and Decision Spec

The purpose picks the design. Read it from what the user will do with the result, not from the topic.

| Purpose | Signal in the request | The run delivers | Design |
|---|---|---|---|
| **decide** | a step waits for the answer: which one, should we, how much | a recommendation per fork | hypotheses, item 4 |
| **check** | is it true, does it work, does it still hold | a verdict on the claim | hypotheses, item 4 |
| **map** | an overview, who does what, how X is used, material for a document or a product | a filled table: areas × what the reader needs about each | coverage map, item 5 |

A mixed request is a map first, then hypotheses about the one or two areas where the choice is made; its purpose is that of the last step, and §9 holds both kinds of rows. If the user splits the research into stages, plan only the stage they asked for, pick columns the next stage can reuse, and name the later stages under "Not included". The parts of a product or project they describe are not such stages: each part gets its rows.

**Objects** (`Objects:` in §3). Does the answer list, compare or count things (apps, firms, countries, laws, tools), or say that a place is empty or an idea is new? Name their kind by what they do: "phone apps that remind you of what you saved". Phase 4 then starts from the catalogues where such things are listed and writes down every one it meets, so that the choice and the words "only" and "nobody" rest on a list and not on what articles happen to mention. When the request or a law fixes the whole set (the countries of a region, the three tools to compare), write `closed-list: <kind: every member>`: no catalogue is searched, and each member still gets its row in the list and in the report's table. The apps or firms you happen to know are not a closed set. Write `-` and the reason only when the answer names no things (a mechanism, a threshold, a trend). In a run of December 2026 the searches returned 116 app pages, 20 were written down, 1 was read, and the report called the niche empty; six catalogue queries worded by what the app does found five direct rivals.

**Decision Spec** (goes into `plan.md` §3, reaches the card as the purpose line and as what changes if a hypothesis is wrong, is executed in Phase 8):

- **Decision or use**: verb + object, and a deadline if there is one. "Choose a payment provider by 15.08"; "show the board what exists before the budget is set". Not "understand the topic".
- **Consumer → next step**: who reads the report and what they physically do afterwards. Nobody named → the reader is the user; that is a default, not a guess. A next step the request does not name is a guess.
- **If-then forks**: for decide and check at least one, refutable: "if the research shows X, I do A; if Y, I do B". A map has no forks; write what the reader must be able to do with the filled table ("pick three areas to pilot").

A map is not a decision with the fork missing. Do not invent a fork for it: an invented fork turns the overview into advice nobody asked for. If a decide or check request gives no fork, write the one you assume and mark it a guess.

Downgrade to shallow, out loud, when there is neither a fork nor a reader with a next step. That is curiosity, and 5–7 sources answer it.

**Ledger check.** If `~/.claude/research/applications_ledger.csv` exists, read the last rows. ≥2 unapplied runs in a row (status `unused`/`deferred`) → show the pattern to the user: "the last N researches led to no next step; how is this one different?"

## 3. Quick look at the field (medium/deep)

3–5 searches by the main thread, up to 8 when the request spans several fields (products, rules, human behaviour), before any hypothesis or area is written. Find out:

- the words specialists use for the thing; they become the queries;
- how the field divides itself: a review article, a handbook's table of contents, the classification of a regulator or a professional society;
- who measures, registers or publishes here;
- what is disputed and what changed in the last year.

Hypotheses written from memory test what the model already believed, and a list of areas from memory has the same holes as the memory. Nothing from the quick look goes into `sources/` or claims; the papers, products and names it turned up go into §12 as leads. Skip it when the request or a past run already gives all four.

## 4. Hypotheses: four tests

2–4 hypotheses for decide and check; a map gets one only for a dispute (item 5). Each one passes all four tests; otherwise rewrite it or drop it.

1. **One claim.** Could one part turn out true and another false? Then it is two hypotheses. "And", "but", "so", "only when", "mainly X, not Y" usually mark the seam. A checklist ("one library covers all five needs") is one claim when only the whole list moves the fork.
2. **It moves a fork.** Name the fork that flips with the answer; in a map, the status or the cell that changes. Nothing changes → drop it, however interesting.
3. **A nameable finding refutes it**: a number with a threshold and the reason for that threshold, a clause, a product, a case. "Refuted if the data show otherwise" names nothing. Then ask what else could produce the finding you expect, and choose evidence that would look different if the hypothesis were false.
4. **Somebody could have published that finding.** Name who, and grade the row:
   - `direct`: someone measures or registers exactly this → search;
   - `proxy`: only something near it is published → write what the proxy will not show, and expect "partially" at best;
   - `none`: nobody publishes it (our users, our load, a firm's internal margins, which of two prompts works better) → do not search, move it to item 6.

Why these tests: in 40 runs of October–December 2026 only 10 of 143 hypotheses ended confirmed or refuted, 90 ended "partially", 43 "too little data". In a random sample of 60, 27 of the 35 "partially" had joined claims with different fates, and 14 of the 21 "too little data" had asked for something nobody publishes. A refutation line alone changed little: 8% decisive with it, 6% without.

Shape of the set:

- **Comparison** ("X or Y", "best of N"): one hypothesis per criterion that can flip the choice, the same criteria for every candidate.
- **Chain** ("how will X affect Y, given Z"): the later hypothesis takes the earlier answer as input; set the levels in `plan.md` §11.
- **One fact** ("how many", "when"): no hypotheses, this is shallow.

## 5. Coverage map

Rows are areas, columns are what the reader needs to know about each. The search fills only the rows that exist, so a missing row stays missing to the end.

**Rows.** Divide the field twice: by subject, the way specialists classify it (item 3), and by process, the reader's own work from the first contact to the last: what comes in at each step, what decision goes out. The areas that only one division shows are the ones usually forgotten. Keep a row where you expect nothing: searched and empty is a finding. At the gate three scouts draw up their own lists without seeing yours (`plan_gate.md` Step 2).

**How many.** The mode's sources have to feed the rows: about 2 per ordinary row, 5 per deep row, 3 per hypothesis. That makes around 10 rows on medium and 15 on deep. If the field has more, merge neighbours and name the rest under "Not included", or offer deep or two runs on the card.

**Columns.** Start with the words of the request. Then imagine one cell filled in, read it as the reader, and write down the next question it raises: it works → what does it take to start → what does it change. Keep the 3–5 columns the next step needs.

**Closed when.** Every row gets a condition that can fail: "≥2 named tools, each with a study or the note 'no study found'", and the grade of test 4: who publishes what closes it. Mark as **deep** the 2–4 rows that matter most for the next step; they get more sources than the rest. The same depth everywhere means depth nowhere.

A dispute the map runs into (sources disagree on whether it works) becomes a hypothesis and passes item 4; the purpose stays map.

## 6. What the web will not answer

Write it down before the search, with the way to find out:

| Nobody publishes | Way to find out |
|---|---|
| how our users, load or data behave | our own measurement, a query to the logs, an A/B test |
| why people leave, pay or refuse | 5–8 interviews, or coding of public reviews |
| real contract prices, a firm's margins | a request for a quote, a talk with a practitioner |
| which method wins on our task | a small experiment on our own cases |
| something that follows from known numbers | a calculation; search for its inputs instead |

If such an item decides the fork, propose it as part of the design next to the search. Found out at the end, it becomes one more open question.

## 7. Questions to the user

Do not interview the user before the card: a concrete draft is easier to correct than an abstract question is to answer. Turn unknowns into assumptions on the card and ask one question there, the one whose answer would change the most rows. Ask a second only when two guesses each change most of the rows, usually the purpose and the country.

Ask before the quick look only if the request cannot be searched at all: a key term has two unrelated meanings ("agent", "rust"), or the object is missing.

## Worked example

Request: "make a big overview of how libraries use AI, I need the areas, the tools and some proof that it works".

❌ Decision: choose 2–3 tools for a pilot (nobody said so). H1: AI in libraries is used mainly for cataloguing and chatbots, but the effect is not proven (three claims, no fork, no threshold). Search: `AI in libraries`, `AI in libraries criticism`, all subtopics alike.

✅ Purpose: map. Reader: head of a library network, a **guess**. Use: sees what exists in each part of the work.

| ID | Claim or area | Why the reader needs it | Refuted if / closed when | Web |
|---|---|---|---|---|
| Q1 **deep** | Cataloguing and subject indexing | the largest routine | ≥2 named systems, each with an error rate or "not measured" | direct: national libraries' project reports |
| Q2 | Text recognition of old prints | part of digitisation | ≥2 systems with accuracy by script | direct: recognition contests, papers |
| Q3 | Answering readers | seen by every visitor | ≥2 live services with usage numbers or "not published" | proxy: vendor cases, no independent count |
| … Q9 | Acquisition, shelving, access for blind readers, staff training, … | rows from the division by process | … | … |
| H1 | Machine indexing agrees with a cataloguer as often as two cataloguers agree with each other | decides whether Q1 can run without a person | a comparison on the same records where the machine agrees less often | direct: library science journals |

The web will not answer: whether our cataloguers will accept it → five interviews.

## Anti-patterns

- ❌ Start searching silently because "it's clear anyway".
- ❌ An invented fork on a request for an overview.
- ❌ A hypothesis that is a conclusion ("X is good because …") or a bundle ("X works, but only for Y, so Z").
- ❌ "All areas alike": one set of queries and one depth for every row.
- ❌ A list of areas written from memory and never compared with the field's own classification.
- ❌ An interview of six questions. The user will not fill it in.
- ❌ A vague "I'll understand better" accepted as a Decision Spec.

## Phase 1 checklist

- [ ] Restated the question, guesses marked
- [ ] Purpose chosen (decide / check / map), Decision Spec filled in, or an explicit downgrade to shallow
- [ ] `Objects:` filled in: the kind of things the answer names, or `-` and why
- [ ] Checked applications_ledger.csv, if present
- [ ] (medium/deep) Quick look done: words, divisions, who publishes, disputes
- [ ] Every hypothesis passed the four tests; every area has a "closed when"; the rows fit the mode's sources
- [ ] Listed what the web will not answer and how to find out
- [ ] Collected user context (who, why, what they already know) for §0 of `plan.md`

Next come the genre (Phase 2) and the plan with the search map (Phase 3).
