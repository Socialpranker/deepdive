# Plan-review Gate — Phase 3.7

## Contents

- When it triggers — strictness by mode
- Step 1 — Clarification triage (inherited from Phase 1)
- Step 1.5 — Scout pass (medium — optional, deep — recommended)
- Step 2 — Plan-review block (what to show)
- Step 3 — Handling the answer
- Anti-patterns
- Phase 3.7 checklist

The only human-in-the-loop checkpoint before the expensive Phase 4 (Search). Show the user a condensed plan and let them approve or correct it — BEFORE tokens are spent on sub-agents.

**Why.** Editing the plan before execution is the cheapest quality lever. In Gemini Deep Research, the review/edit of the plan is called the "biggest lever over output quality"; open_deep_research (`allow_clarification`), OpenAI (two-step clarifier→research) and dzhng/deepdive do the same before the start. Bad research is almost always a correctly executed wrong plan. The gate catches the "the model understood the wrong thing" mismatch in seconds, not in 30 minutes and the whole budget.

**Also — enforcement.** The gate naturally checks that Phases 1–3 were really done: if there is nothing to show (no hypotheses, no genre, no channels) — the phase was skipped. Do not assemble a block from empty fields — go back and finish the phase.

## When it triggers — strictness by mode

| Mode | Gate behavior |
|---|---|
| **shallow** | **Skip.** Low-stakes, the topic is familiar — do not slow down. At most one line "doing shallow on X, hypothesis Y" and straight to search. |
| **medium** | **Soft.** Show the plan block, ask for confirmation in one line, but do not block hard: if the user does not object — continue. Do not wait forever. |
| **deep** | **Hard. Show the plan block and WAIT for an explicit "Ok" (or edits).** Do not launch Phase 4 sub-agents until the user has answered. High-stakes/expensive — the cost of a wrong plan is maximal, the cost of a pause is negligible. |

The mode is determined in Phase 1 (shallow/medium/deep). The gate inherits it and does not ask separately.

## Step 1 — Clarification triage (inherited from Phase 1)

Clarification is NOT "always ask questions". It is a decision on *whether they are needed*, by explicit criteria. The triage is done in Phase 1 (see `question_reframing.md`), the gate only checks that it took place.

**Ask 1–3 clarifying questions ONLY if at least one holds:**
- The decision that the research supports cannot be derived (what changes depending on the answer is unclear).
- A key term is ambiguous and changes the whole scope ("agent" = an AI agent or a legal agent? "rust" = the language or corrosion?).
- The frame is unclear: time horizon, geography, audience, industry — and this radically changes the search.
- The user asks to "compare/choose" but gave no selection criterion.
- **No if-then fork of the Decision Spec can be derived** ("shows X → I do A") — this criterion is mandatory and independent of the others: ask "what will you do differently depending on the answer?" (see `question_reframing.md` item 2, item 5).

**Do NOT ask questions (say "scope is clear, proceeding") if:**
- The decision and the frame can be derived from the request or the project context (CLAUDE.md, memory).
- The question is specific and unambiguous.
- Already asked 3 questions — move on with an explicit assumption.

Wording when no questions are needed (modeled on the open_deep_research verification-message):
> Scope is clear: [one line of what I understood]. No clarifications needed — moving on to the plan.

Wording when they are needed (≤3, from the `question_reframing.md` push-back):
> Before digging in — [1–3 questions]. If you don't answer — I'll proceed with the assumption "…".

## Step 1.5 — Scout pass (medium — optional, deep — recommended)

**Why.** Phase 4 is partitioning: agents search exactly where the plan points. Whatever is not in the plan will not be found at all. A measurement by the Anthropic Frontier Red Team on vulnerability search (2026-08-13) showed the price of this: a swarm with a shared forum found 266 findings against 21 for partitioned agents, with an overlap of only 12 — **about half of the swarm's findings fell outside the directories the independent agents were pointed at**. This is not "the swarm is better", these are different coverages: partitioning searches as directed, the swarm itself decides where to dig.

The scout pass buys a second coverage cheaply — before the plan is fixed.

**How.** 3–4 sub-agents `deepdive-scout` (Haiku, web search: WebSearch/WebFetch, does not write source files), launched in ONE message, a short budget.

The scout's task is **not sources but questions**:

```
Research topic: <main question>.
Our plan currently covers the subtopics: <list from plan.md §11>.

TASK: in 5-7 quick searches find what is MISSING from this list.
Return ONLY JSON:
{
  "missing_subquestions": [{"question": "<sub-question>", "why": "<why it changes the conclusion>", "signal": "<what suggested it: source/term/dispute>"}],
  "wrong_framing": "<if the question is worded so that it leads away from the point — say so; otherwise null>",
  "unexpected_channels": ["<channel/community/registry that is not in the plan>"]
}
Do NOT save files. Do NOT collect sources. We are looking for holes in the plan, not material.
```

**Output** — edits to `plan.md` (sections 11 and 12) and a line in the plan block below: "the scout found N uncovered sub-questions, added K". Zero entries in `sources/`.

**Anti-patterns:**
- ❌ Giving the scout `general-purpose` and allowing it to write `sources/NN.md` — that is Phase 4 out of turn, the ids have not been handed out yet.
- ❌ Dragging the scout's findings into claims — the scout confirms nothing, it raises questions.
- ❌ Running the scout on shallow — 5-7 sources do not pay for a separate phase.

## Step 2 — Plan-review block (what to show)

One compact block. Do not retell the whole `plan.md` — only what the user can really correct and what determines the outcome. Format:

```
📋 Research plan — <slug>  [<mode>]

Question (as understood): <one-line reframing>

Decision Spec:
  Decision: <verb + object + deadline>
  Consumer → next step: <who reads it and what they do afterwards>
  Forks: if <X> → <A>; if <Y> → <B>

Genre: <qa/explainer/decision/landscape/validation/custom — a form fitted to the consumer's process>, blocks: <2–4 key ones>

Hypotheses:
  H1: <falsifiable>
  H2: <falsifiable>
  H3: <falsifiable>   (2–4 of them)

Perspective personas (medium/deep): <practitioner / skeptic / economist …>

Search channels: <3–6 primary channels from source_dispatch: web / arXiv / GitHub / FRED …>
Stop criterion: <when I consider the answer sufficient>

Routing: <phases×models, estimated cost> — see model_routing
```

Then — an explicit fork question (the text depends on the mode):
- **deep:** `Ok? Or correct — hypotheses / scope / channels / depth? (waiting for an answer before searching)`
- **medium:** `If ok — I'm going to search. Want to correct something — say so now.`

Also always offer the routing override shortcuts: `"всё на opus" (everything on opus) / "cheap mode" / "default"`.

## Step 3 — Handling the answer

- **"Ok" / silence (medium)** → Phase 4.
- **Edit of scope/question** → return to Phase 1, rewrite reframing + hypotheses, rewrite `plan.md`, show the block again (for deep — wait again).
- **Edit of hypotheses** → update the hypotheses section in `plan.md`, without rerunning all of Phase 1.
- **Edit of channels/depth** → update section 12 (sourcing strategy) and/or the mode; if the mode changed — recompute whether the gate is skipped.
- **Routing override** ("всё на opus" (everything on opus) / "cheap") → apply to model_routing, reflect it in plan.md, continue.

After approval — write into `plan.md` section 16 (changelog): `plan approved by the user <date>` (or `edits: <what>`). This records that the gate really fired.

## Anti-patterns

- ❌ Showing the gate and immediately, without waiting for an answer, launching Phase 4 sub-agents (for deep). A gate without waiting = not a gate.
- ❌ Dumping the whole `plan.md` (5 sections, risk register, glossary). The user will not read it — show only the fork items.
- ❌ Asking clarification questions when the scope is obvious. An extra question on an unambiguous request is friction, not benefit.
- ❌ Blocking on shallow. Low-stakes research must not wait for confirmation.
- ❌ Assembling a plan block from empty fields (no hypotheses / no channels) and showing it as is. An empty field = an unfinished phase, go back and finish it.

## Phase 3.7 checklist

- [ ] Determined the mode (inherited from Phase 1) → shallow skips the gate
- [ ] The clarification triage took place (questions asked OR explicitly said "scope is clear")
- [ ] Decision Spec filled in (decision+deadline / consumer→step / ≥1 fork) OR a downgrade to shallow "curiosity" recorded
- [ ] Assembled a compact plan-review block (question / Decision Spec / genre / hypotheses / channels / stop / routing)
- [ ] Showed the fork according to the mode (deep — wait; medium — softly)
- [ ] (deep) Waited for an explicit answer before launching Phase 4
- [ ] Reflected the approval/edits in plan.md section 16
