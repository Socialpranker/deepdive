# Evidence Filter — Phase 5.5

## Contents

- What this does NOT touch
- When it triggers — depth_gate
- Mechanics — CRAG evaluator + relevant-only extraction
- Axis 2 — authority: is the source entitled to claim this
- Output — the `evidence/` layer
- Relation to `findings/` (deep)
- Anti-patterns
- Phase 5.5 checklist

A filter at the synthesis **input**, on two axes. Between Phase 5 (claims-ledger ready) and Phase 6 (synthesis), for each (claim, source) pair it decides:

1. **relevance** — *does the fragment relate to exactly this claim* (the whole pool of pairs);
2. **authority** — *is this source entitled to make such a claim* (load-bearing pairs only, see below).

Relevant quotes are moved into a separate `evidence/` layer, authority verdicts into `.verify/authority.json`; neither the whole pool of sources nor a source that is not entitled to carry a claim alone is fed into synthesis.

**Why.** Naively feeding everything found into synthesis *lowers* quality rather than raising it: Search-o1 showed a drop of 33%→24% on LiveCodeBench when irrelevant retrieved context went into the reasoning chain without a filter. CRAG (retrieval evaluator + decompose-then-recompose) consistently beats naive RAG on 4 datasets (e.g. Biography FActScore 59.2→74.1). Mechanics: a light relevance classifier discards noise BEFORE it blurs the synthesis.

**Symmetry with 6.5.** Phase 6.5 (Verify) checks the synthesis **output** — whether the source really confirms the written thesis (faithfulness). Phase 5.5 filters the **input** — which fragments are worth carrying into synthesis at all (relevance). Together they close both sides: do not drag extra in and do not let the unconfirmed out.

## What this does NOT touch

- **`sources/NN.md` are untouchable.** This is archival memory for reuse between researches (`source_scoring.md` directly forbids compressing/rewriting them). Phase 5.5 only reads them.
- **It does not duplicate scoring (Phase 5).** `total` (credibility/recency/bias) is the quality of the source *as a whole*. 5.5 is the relevance of a *fragment to a specific claim*. Different axes: an authoritative source may contain a quote that does not relate to this claim; and vice versa.
- **It does not duplicate `hypothesis_evidence`.** That one classifies the relation to a hypothesis (supports/contradicts/partial/neutral). 5.5 gives a binary keep/drop per claim and cuts the volume of text.

## When it triggers — depth_gate

| Mode | Behavior |
|---|---|
| **shallow** | **Skip.** 5–7 sources — nothing to filter, no context overload. |
| **medium** | **Mandatory.** 25–30 sources — noise already blurs the synthesis. |
| **deep** | **Mandatory.** 25–35+ — without a filter the synthesis drowns; the effect is maximal here. |

## Mechanics — CRAG evaluator + relevant-only extraction

Executor: `sub: explore-haiku` (haiku / medium from the frontmatter, as in the `model_routing.md` matrix): two paired classifications over verbatim quotes; on low, Haiku 5.5 skips checks.

**Input:** the ready `claims.csv` (Phase 5) + `sources/NN.md` with `used: Y`.

For each row of `claims.csv` (claim) and each of its sources from the `sources` column:

1. **Relevance classifier (CRAG evaluator).** Read the source's `Key quotes` and ask: "does at least one quote of this source support exactly this claim?" Three outcomes with an explicit threshold:
   - **Correct (relevant)** — there is ≥1 quote directly relating to the claim → keep, extract those quotes.
   - **Ambiguous** — the quotes touch the topic but neither confirm nor refute the claim directly → keep with a `weak` mark, extract as context, not as evidence.
   - **Incorrect (irrelevant)** — no quote relates to the claim → **drop** this (claim, source) pair. The source stays in `sources/`, but does not go into synthesis *for this claim*.

2. **Relevant-only extraction (Search-o1 Reason-in-Documents / CRAG recompose).** For keep pairs — move only the relevant quotes into `evidence/`, not the whole file. "Decompose-then-recompose": from all of the source's `Key quotes` keep the subset that actually works for the claim.

3. **Correction trigger (optional, if the budget allows).** If after the filter a claim has **no relevant source left** (all dropped) — it is a signal that the claim rested on noise. Action: mark the claim `status: data-insufficient` in `claims.csv` OR (if the Phase 5 gap budget is not yet exhausted) one targeted follow-up search. Do not silently leave a claim without support.

**Calibration (important — a limitation of the method).** An LLM-as-evaluator in prompt mode systematically *overstates* relevance (self-grading bias, acknowledged in CRAG). Countermeasures: (a) the classifier judges by verbatim `Key quotes`, not by the summary; (b) in doubt — `Ambiguous`, not `Correct`; (c) drop requires an explicit "no quote relates", not "weakly relates".

## Axis 2 — authority: is the source entitled to claim this

Relevance asks "is this fragment about this claim?". Authority asks **"is
this source entitled to claim this?"**. These are different questions, and the second was
nowhere in the skill: the three verification layers (6.5 liveness / faithfulness / qualifiers) check
that the source **said** the quoted thing, and none checks **who it is and where it
got it from**. A content farm with a verbatim quote passes faithfulness perfectly.

The only protection so far is the `credibility` scale, and it is set by the very agent
that found the source and has already spent work on it (H7). A taste-based scale plus
a conflict of interest plus no re-check. The 5.5 classifier did not search for the source —
independence comes here for free.

**The verdict is issued RELATIVE TO the claim, not absolutely.** A forum is entitled to claim
"practitioners complain about X" and is not entitled to claim "market share is 34%". The same source
gets different verdicts for different claims.

### Perimeter — only load-bearing pairs (otherwise the layer will be switched off)

Running authority on all pairs is expensive and harmful: the layer will drown in hits, and
it will be switched off — exactly as the Layer 3 calibration in `runtime_verification.md` warns.
Run **only** the pairs where the source really carries weight:

- the claim goes into `memo.md`, F1 (TL;DR) or F9; **or**
- the claim contains a number; **or**
- the source is the only root of the claim (`roots` without a second value); **or**
- the source already has `caveat` ≠ `-`.

For medium this is usually 3–8 sources. Model — `sonnet`/low.

### Checklist (verifiable signs, NOT a scale)

Judge by signs that can be shown, not by impression — a taste-based scale
is itself the reason for overstating:

1. Is an author named and is their affiliation verifiable?
2. For a quantitative claim — is the methodology/sample described?
3. Is there a link to the primary source, and is it live? (reuse `eval/check_citations.py`, do not check by hand)
4. No signs of sponsored material / partner content / affiliate?
5. For academic — has the work been retracted? (Crossref / Retraction Watch — free)
6. No signs of content farm / machine generation: no author, no date, template structure, a stream of same-type pages?
7. The declared `origin_kind` matches what is visible in the text (a retelling of a report cannot be `measurement`)?

### Verdicts and fail-closed

| Verdict | When | Consequence |
|---|---|---|
| `qualified` | the signs are in place, the source is entitled to claim this | goes into synthesis as a full support |
| `unqualified-for-this-claim` | the source is not competent for this claim (a forum on market share, a vendor on its own figure) | cannot be the **sole** support of the claim; in `evidence/` it appears as context, not as evidence |
| `unknown` | not enough signs to decide | **quarantine, not a pass** |

**`unknown` is a quarantine.** The source stays in `sources/`, but cannot be
the sole support of a claim and does not give `confidence: high`. A protection that "silently passes"
on a mismatch is not a protection; checks in this skill have already died exactly this way.
Symmetric to the primary-first rule.

**The calibration asymmetry is as in relevance, but mirrored.** There, doubt → `Ambiguous`
(do not drop). Here, doubt → `unknown` (do not issue `qualified`). The general rule:
**doubt never gives a source more rights than it has proven, and never
takes away more than has been proven against it.** The right to discard is more dangerous than the right to keep —
and the more dangerous, the more capable the model: growth in capability gives a more confident action,
not a more correct judgment (Anthropic Frontier Red Team, 13.08.2026).

### Output — `.verify/authority.json`

The same I/O contract as 6.5: one file is the single source of truth, the
F10 header and the phase gate read it, nobody recomputes.

```json
{
  "generated_at": "2026-08-16",
  "scope": "load-bearing pairs only",
  "pairs": [
    {"claim_id": "C1", "source": "s07", "verdict": "qualified",
     "checks": {"named_author": true, "methodology": true, "primary_link_live": true,
                "sponsored": false, "retracted": false, "content_farm": false,
                "origin_kind_matches": true}, "note": "SEC filing, methodology in appendix B"},
    {"claim_id": "C1", "source": "s11", "verdict": "unknown",
     "checks": {"named_author": false, "methodology": false, "primary_link_live": null,
                "sponsored": null, "retracted": false, "content_farm": true,
                "origin_kind_matches": false},
     "note": "no author, no date, template structure; origin_kind claimed measurement but text retells s07"}
  ],
  "quarantined": ["s11"],
  "qualified_share": 0.71
}
```

## Output — the `evidence/` layer

A new folder `<slug>/evidence/`. One file per claim (not per source — the claim is the grouping axis here):

```
evidence/
├── C1.md        # relevant-only quotes for claim C1, grouped by source
├── C2.md
└── ...
```

Template `evidence/CN.md`:

```markdown
---
claim_id: C1
claim: "<claim text from claims.csv>"
kept_sources: [03, 07, 12]      # ids of sources that passed the filter
dropped_sources: [05, 09]        # filtered out as irrelevant for this claim
status: relevant | weak | data-insufficient
---

## C1 — <short claim>

### s03 (relevance: Correct · authority: qualified)
> "<verbatim relevant quote>" — [source](../sources/03_slug.md)

### s07 (relevance: Ambiguous · authority: unknown → quarantine)
> "<context quote>" — [source](../sources/07_slug.md)
```

The authority axis is set only for pairs that fell into the perimeter (load-bearing); for the rest
the field is omitted — the absence of a mark means "not checked", not "qualified".

**Synthesis (Phase 6) reads `evidence/CN.md`, not the whole `sources/` pool** — for medium/deep. For shallow (5.5 skipped) synthesis reads `sources/NN.md` as before. A spot check against `sources/NN.md` on disputed points remains (Phase 6 step 1 already requires it).

**`evidence/CN.md` is also the input to Phase 6.5 Layer 2 (faithfulness).** The claim↔quote link that 5.5 makes is exactly the pairs the faithfulness check needs ("does the source really confirm the thesis"). Phase 6.5 reads `evidence/CN.md` rather than rescanning `sources/` to decide which quote goes with which claim (that would duplicate 5.5's work). `claim_id` is the shared join key. So one 5.5 artifact serves both synthesis (input) and verification (6.5). See `references/runtime_verification.md` → Layer 2.

## Relation to `findings/` (deep)

The existing `findings/` layer (deep, Phase 6) is an aggregation of *conclusions* (atomic theses). `evidence/` is filtered *raw material* (relevant-only quotes) per claim. Order for deep: `sources/` → **5.5 evidence/** → synthesis → `findings/`. For medium: `sources/` → **5.5 evidence/** → synthesis (without findings/). `evidence/` makes the findings synthesis cleaner, it does not replace it.

## Anti-patterns

- ❌ Rewriting/trimming `sources/NN.md`. This is an archive. The filter writes to `evidence/`, does not touch the source.
- ❌ Filtering by credibility/`total` instead of relevance. An authoritative source ≠ relevant to this claim.
- ❌ Dropping a pair on "weakly relates". Drop only on "no quote relates to the claim"; doubt → Ambiguous/keep.
- ❌ Silently keeping a claim whose sources are all filtered out. → `data-insufficient` or a follow-up search.
- ❌ Running 5.5 on shallow. Few sources — nothing to filter, only friction.
- ❌ Classifying by summary. Judge by verbatim `Key quotes` (self-grading on a retelling overstates even more).
- ❌ **Treating `unknown` in authority as "good enough".** It is a quarantine: not the sole support, not `high`. A check that silently passes when signs are lacking is equivalent to its absence.
- ❌ **Running authority on all pairs.** The perimeter is load-bearing pairs. A layer with a high false-positive rate gets switched off entirely, and then neither it nor what it was installed for works.
- ❌ Issuing an authority verdict "in general", with no tie to a claim. A source may be fit for one thesis and unfit for the neighboring one.
- ❌ Recomputing verdicts in F10 or the rubric. The single source is `.verify/authority.json`, like `citations.json`/`faithfulness.json` for 6.5.
- ❌ Fixing `unqualified` by lowering the requirements on the claim instead of finding a proper source.

## Phase 5.5 checklist

- [ ] Mode medium/deep (shallow → skip)
- [ ] For each (claim, source) pair — a relevance classifier Correct/Ambiguous/Incorrect over verbatim quotes
- [ ] Irrelevant pairs dropped for this claim (the source stayed in `sources/`)
- [ ] Relevant-only quotes moved into `evidence/CN.md` (per claim)
- [ ] A claim with no relevant source → `data-insufficient` or a targeted follow-up search
- [ ] The perimeter of load-bearing pairs defined (memo/F1/F9, numbers, sole root, `caveat` ≠ `-`)
- [ ] For each load-bearing pair — an authority verdict by the checklist of signs (not by impression)
- [ ] Verdicts written to `.verify/authority.json`, quarantines listed in `quarantined`
- [ ] No claim rests alone on a source with `unknown`/`unqualified-for-this-claim`
- [ ] `sources/NN.md` not changed
- [ ] Synthesis (Phase 6) directed to read `evidence/`, not the whole pool of sources
