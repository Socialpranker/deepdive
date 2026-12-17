# EXPLAIN blocks — explaining how it works

Blocks for the explainer genre and any research where you need to explain how X works.

---

## E1 — `mental-model`

**When:** Explainer, always. Technical topics.

**What is inside:** An ASCII diagram of the structure + 3-5 key entities with short definitions.

**Anti-pattern:** A detailed UML/architecture diagram. A mental model is a simplification, not a full specification.

**Composition:** After `tldr`, before `stepwise`. If there is a `glossary-mini` — after it (the reader first sees the terms, then the diagram).

**Template:**

```markdown
## Mental model

How it works in one sentence: <X consists of A, B, C; A and B communicate through D>.

```
                   ┌─────────┐
                   │  USER   │
                   └────┬────┘
                        │ HTTP
                        ▼
            ┌───────────────────┐
            │   API Gateway     │
            └─────┬─────────┬───┘
                  │         │
            ┌─────▼─┐   ┌──▼────┐
            │ Auth  │   │ Data  │
            │ svc   │   │ svc   │
            └───────┘   └───┬───┘
                            │
                       ┌────▼────┐
                       │ Postgres│
                       └─────────┘
```

**Key entities:**
- **USER** — the consumer of the API
- **API Gateway** — a single entry point, routing + rate limit
- **Auth service** — issues/validates JWT
- **Data service** — business logic and work with the DB
- **Postgres** — the single state store
```

---

## E2 — `glossary-mini`

**When:** Explainer, always. Any report with specific vocabulary.

**What is inside:** 5-10 terms with a one-phrase definition.

**Anti-pattern:** Expanding definitions into paragraphs — `glossary-full` is for that. Duplicating commonly known terms.

**Composition:** Before `mental-model` (the reader knows the terms before the diagram). Excludes `glossary-full` and `glossary-link`.

**Template:**

```markdown
## Glossary (mini)

- **<Term 1>** — <definition in one phrase>
- **<Term 2>** — <definition>
- **<Term 3>** — <definition>
- **<Term 4>** — <definition>
- **<Term 5>** — <definition>
```

---

## E3 — `glossary-full`

**When:** Custom, for topics with complex terminology where definitions need context.

**What is inside:** Expanded definitions with examples and links between terms.

**Anti-pattern:** Using it instead of `glossary-mini` when a short one is enough. This is for specially term-heavy research.

**Composition:** Excludes `glossary-mini`. After `mental-model` (the diagram gives context).

**Template:**

```markdown
## Glossary (full)

### <Term 1>

**Definition:** <2-3 sentences>

**Example:** <a specific example of use>

**Not to be confused with:** <a similar term> — the difference is that <…>

**Related to:** [<Term 2>](#term-2), [<Term 5>](#term-5)

---

### <Term 2>

...
```

---

## E4 — `stepwise`

**When:** Explainer for sequential processes. Any mechanism that unfolds over time.

**What is inside:** Numbered steps of how the mechanism works.

**Anti-pattern:** Steps that are too general ("first a request, then a response"). Each step must have substance.

**Composition:** After `mental-model`. Before `variants` or `worked-example`.

**Template:**

```markdown
## How it operates (step by step)

1. **<Step 1>** — <what happens, who initiates, what data is passed> [s03]

2. **<Step 2>** — <…> [s07]
   - Sub-step A: <detail>
   - Sub-step B: <detail>

3. **<Step 3>** — <…> [s07]

4. **<Step 4>** — <…> [s12]

5. **<Step 5>** — <completion>

**Latency of this path:** <if applicable>
**Bottleneck:** <where it usually slows down, if applicable>
```

---

## E5 — `variants`

**When:** Explainer when X has several implementations or variants.

**What is inside:** A table of variants with where each is found and the differences.

**Anti-pattern:** Including rare/historical variants without separating them from the mainstream. Make it explicit: "common" vs "rare/historical".

**Composition:** After `stepwise`. Before `failure-modes` if present.

**Template:**

```markdown
## Implementation options

### Common variants

| Option | Where it occurs | How it differs | Source |
|---|---|---|---|
| A (canonical) | <products> | basic implementation | [s01] |
| B | <product X> | + optimization Y | [s05] |
| C | <product Z> | uses D instead of A | [s09] |

### Rare / historical

| Option | Where | Why it matters now |
|---|---|---|
| Legacy X | old systems | still in N% of products |
```

---

## E6 — `worked-example`

**When:** Explainer for education-style research. When theory without an example does not stick.

**What is inside:** A real scenario walked through all the steps.

**Anti-pattern:** An example that is too abstract ("foo bar baz"). Take a real system/case.

**Composition:** After `stepwise` or `variants`. Makes the abstraction concrete.

**Template:**

```markdown
## Worked example

**Scenario:** <a specific real case>

**Step 1:** <what happens in this example>
- Input: <specific data>
- What the system does: <a specific action>
- Output: <a specific result>

**Step 2:** ...

**Step 3:** ...

**Result:** <the final outcome + what is important to notice>

**What the example teaches:** <the main takeaway> [s07]
```

---

## E7 — `common-confusions`

**When:** Explainer when the topic is often confused. Validation for subtle claims.

**What is inside:** A list of "X ≠ Y" with an explanation of how they differ.

**Anti-pattern:** Solving trivial confusions ("X does not mean Y when Y is simply a different word"). Only real confusions.

**Composition:** After all the explainer blocks, before the `closing` section.

**Template:**

```markdown
## Common confusions

### <Main point: X is not Y>

**People often think:** <the mistaken notion>
**In fact:** <the truth> [s05]
**Where the confusion comes from:** <the cause — terminological overlap, marketing, etc>

### <Confusion 2>

**People often think:** ...
**In fact:** ...

### <Confusion 3>

...
```

---

## E8 — `prerequisites`

**When:** Technical topics with a complex background where nothing is clear without it.

**What is inside:** A list of what you need to know before reading, with links to where to catch up.

**Anti-pattern:** A long list of prerequisites to avoid explaining it yourself. This is not an excuse from the explainer.

**Composition:** At the very start, before `tldr` or right after it.

**Template:**

```markdown
## Prerequisites

Before reading, it is desirable to understand:

- **<Concept 1>** — what it is and why. If you don't know: [reference](url).
- **<Concept 2>** — at what level it is needed: it is enough to know <minimal>.
- **<Concept 3>** — optional, but will help.

If you are new to the topic — start with [start-with](url) and then come back here.
```

---

## E9 — `analogy`

**When:** Complex technical topics. When it is easier for the reader through something familiar.

**What is inside:** An analogy from a familiar domain + explicit limits of the analogy.

**Anti-pattern:** An analogy without stating where it breaks — the reader will fill in the wrong thing.

**Composition:** After `mental-model`. Not instead of it.

**Template:**

```markdown
## Analogy

**X is like Y**, only <the key difference>.

| Aspect of Y (familiar) | Aspect of X (our topic) |
|---|---|
| ... | ... |
| ... | ... |

**Where the analogy breaks:**
- Y does A, X does not do A
- X has B, which Y does not have

**Use the analogy for:** understanding the high-level structure.
**Do NOT use it for:** predicting behavior in edge cases.
```

---

## E10 — `failure-modes`

**When:** Technical explainer. Debugging. Any system where it is important to understand how it breaks.

**What is inside:** Typical failure scenarios, their signs, how to fix.

**Anti-pattern:** Describing only theoretical failures without observed evidence. Take real incidents/postmortems.

**Composition:** After `stepwise` or `worked-example`. Before `closing`.

**Template:**

```markdown
## Failure modes

### FM1: <Failure scenario name>

**Symptoms:** <what the user / operator sees>
**What happens inside:** <root cause>
**Frequency:** rare | occasional | common
**How to fix:** <first action> [s09]
**How to prevent:** <design / monitoring>

### FM2: <Name>

...

### FM3: <Name>

...
```

---

## E11 — `edge-cases`

**When:** Technical explainer for systems with extensive edge cases.

**What is inside:** Edge scenarios and the system's behavior in them.

**Anti-pattern:** Dumping failure modes and edge cases into one block. Edge cases are within the scope of normal operation, failure modes are failures.

**Composition:** After `stepwise`. Before `failure-modes` (logical order: normal → edge → failure).

**Template:**

```markdown
## Edge cases

### EC1: <Scenario>

**When it arises:** <condition>
**What the system does:** <expected behavior> [s05]
**What it does NOT do (but is sometimes expected to):** <disappointment>

### EC2: <Scenario>

...
```

---

## E12 — `design-rationale`

**When:** Architecture explainer. Explaining "why it was designed exactly this way".

**What is inside:** Design decisions + alternatives that were considered + why they were not chosen.

**Anti-pattern:** Post-hoc rationalization — "we chose X because it is the best". Take real ADRs / design docs.

**Composition:** After `mental-model` and `stepwise`. A deep analysis for those who want to understand "why".

**Template:**

```markdown
## Design rationale

### Decision 1: <key design choice>

**What was chosen:** A
**Alternatives:** B, C, D
**Why A:** <specific reasons> [s07]
**Trade-off:** <what was lost>
**ADR / source of the decision:** <link if any>

### Decision 2: ...
```

---

## E13 — `flow-diagram`

**When:** Process explainer. A flow of data or of a process with many branches.

**What is inside:** A Mermaid `flowchart` is the main form. ASCII is a fallback when the document is not built (a reply in chat, a draft without `build_report.py`).

**Anti-pattern:** Cutting a diagram into two "because there are many nodes" — nodes are cut by `mmdc`, not by the author; split when one diagram holds two different questions. A diagram without a `%% caption:` line — the reader does not know what they are looking at.

**Composition:** Instead of `mental-model` for processes, not static systems. Or as an addition.

**Template:**

````markdown
## Flow

```mermaid
%% caption: request path from intake to response
flowchart TD
  A[Request] --> B{Validate}
  B -->|ok| C[Authz]
  B -->|fail| D[4xx]
  C --> E{Rate limit}
  E -->|ok| F[Handler]
  E -->|over| G[429]
  F --> H[(Primary DB)]
  H --> K[Response]
  D --> K
  G --> K
```

**Description of the branches:**
- **Validate fail:** <what happens>
- **Rate limit over:** <what happens>
- ...
````

**Rendering:** `scripts/build_report.py` cuts the fence out before pandoc, hands it to `mmdc`, and pastes the SVG as "Diagram N" into HTML/PDF/DOCX. A diagram the renderer did not take fails the build — it will not go into the document as a hole. Renderer installation — `references/report_export.md`.

---

## E14 — `state-machine`

**When:** Technical systems with state. Where it is important to understand transitions.

**What is inside:** States + transitions + triggers + invariants.

**Anti-pattern:** A graph without triggers — it is unclear when what happens. Every transition must have a trigger.

**Composition:** After `mental-model`. An alternative to `stepwise` for stateful systems.

**Template:**

```markdown
## State machine

**States:**
- `INIT` — initial
- `PENDING` — waiting for X
- `ACTIVE` — normal operation
- `PAUSED` — suspended
- `FAILED` — error, requires manual intervention
- `DONE` — final

**Transitions:**

| From | To | Trigger | Conditions |
|---|---|---|---|
| INIT | PENDING | `start()` called | resources allocated |
| PENDING | ACTIVE | data received | data valid |
| PENDING | FAILED | timeout 30s | — |
| ACTIVE | PAUSED | `pause()` | — |
| PAUSED | ACTIVE | `resume()` | not in maintenance window |
| ACTIVE | DONE | task complete | — |
| ACTIVE | FAILED | exception | unrecoverable |

**Invariants:**
- In `ACTIVE` there is always an active connection
- `FAILED` — manual recovery only
- `DONE` — terminal state, no transitions out
```
