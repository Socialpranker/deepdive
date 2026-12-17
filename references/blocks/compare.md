# COMPARE blocks — comparison and choice

Blocks for the decision genre and any research where options need to be compared.

---

## C1 — `options-matrix`

**When:** Decision. Comparing options by criteria without weights.

**What is inside:** A table of options × criteria. A numeric score of 1-5 or a qualitative one.

**Anti-pattern:** All criteria are treated as equal — in reality one or two decide. If the criteria are not equal, take `weighted-score`.

**Composition:** After `decision-context`. Before `weighted-score` if you want both (matrix + scoring).

**Template:**

```markdown
## Options matrix

| Criterion | Option A | Option B | Option C |
|---|---|---|---|
| Latency | 5 | 3 | 4 |
| Cost | 3 | 5 | 4 |
| Dev velocity | 4 | 5 | 3 |
| Reliability | 5 | 4 | 4 |
| Vendor lock-in (less is better) | 4 | 2 | 5 |
| **Sum** | **21** | **19** | **20** |

**Score legend:** 5=Best-in-class, 4=Strong, 3=Average, 2=Below average, 1=Weak/Missing.

**What is not in the matrix (because it is the same for all):** ...
```

---

## C2 — `weighted-score`

**When:** Decision when the criteria have different weights.

**What is inside:** Options × criteria × weights → weighted total.

**Anti-pattern:** Hiding the weights in footnotes. The weights must be transparent and open to discussion.

**Composition:** After `decision-context`. An alternative to or an addition to `options-matrix`.

**Template:**

```markdown
## Weighted score

Weights by the priorities from decision-context:

| Criterion | Weight | A score | A weighted | B score | B weighted | C score | C weighted |
|---|---|---|---|---|---|---|---|
| Latency | 3 | 5 | 15 | 3 | 9 | 4 | 12 |
| Cost | 2 | 3 | 6 | 5 | 10 | 4 | 8 |
| Dev velocity | 2 | 4 | 8 | 5 | 10 | 3 | 6 |
| Reliability | 3 | 5 | 15 | 4 | 12 | 4 | 12 |
| **Weighted total** | | | **44** | | **41** | | **38** |

**Rationale for the weights:**
- Latency × 3 — the critical path of the product (see [s05])
- Cost × 2 — important, but not blocking
- ...

**Sensitivity:** if Latency is changed to ×2, the ranking does not change (A=37, B=38, C=34) — the choice of A is robust.
```

---

## C3 — `best-fit-when`

**When:** Decision, always. For each option — the conditions under which it is the right one.

**What is inside:** For each option, a set of "take if..." conditions.

**Anti-pattern:** "X is always better" — almost never true. Every option is optimal under some conditions.

**Composition:** After `options-matrix` or `weighted-score`. Before `trade-offs`.

**Template:**

```markdown
## Best fit when

### Option A — take if:
- Critical path = latency
- The team already knows stack A
- Ready to accept <trade-off>
- Budget ≥ X

### Option B — take if:
- Critical path = cost
- This is an MVP or an early stage
- The team is mixed, a low entry barrier is needed
- Can live with <trade-off>

### Option C — take if:
- Need to avoid vendor lock-in
- A regulator requires <constraint>
- ...
```

---

## C4 — `reversibility-stakes`

**When:** Decision. Especially high-stakes and hard-to-reverse ones.

**What is inside:** Reversibility (one-way vs two-way door per Bezos) + stakes level + what is needed for a rollback.

**Anti-pattern:** Not assessing reversibility is the main cause of regret. A two-way door can be decided quickly, a one-way door never.

**Composition:** After `options-matrix`. Before `recommendation-conditional`.

**Template:**

```markdown
## Reversibility & stakes

### Option A
- **Reversibility:** two-way door (can roll back within <time>)
- **Stakes:** medium
- **What is needed for a rollback:** <specific actions + cost>
- **Point of no return:** <when it becomes one-way>

### Option B
- **Reversibility:** one-way door
- **Stakes:** high
- **What is needed for a rollback:** only a rebuild from scratch, ~<time> ~$<cost>
- **Mitigation:** run a pilot on 10% before the full commit

### Option C
- **Reversibility:** two-way door
- **Stakes:** low
- **What is needed for a rollback:** trivial
```

---

## C5 — `trade-offs`

**When:** Decision, always. An honest talk about what you lose by choosing each option.

**What is inside:** For each option — what you do NOT get, what you give up.

**Anti-pattern:** Weak trade-offs ("there are some difficulties"). Every trade-off is specific, with a number if possible.

**Composition:** After `best-fit-when`. Before `recommendation-conditional`.

**Template:**

```markdown
## Trade-offs (honest)

### Choosing A — you lose:
- The B ecosystem of integrations (~50 ready connectors)
- The team's experience in Y (there is a learning curve of ~3 months)
- <specific number / fact>

### Choosing B — you lose:
- The latency advantage (B is 80ms slower at P95) [s07]
- Flexibility of customization
- Long-term cost optimization (B is vendor-locked, prices growing 15% YoY)

### Choosing C — you lose:
- Community and docs (C is a small project, little documentation)
- Hiring pool (few people know it)
```

---

## C6 — `recommendation-conditional`

**When:** Decision, the final block. A clear recommendation with conditions.

**What is inside:** "Take X if Y, otherwise Z" — a format for different conditions.

**Anti-pattern:** "It depends on circumstances" without listing the circumstances. If it depends — list explicitly on what.

**Composition:** After all the comparison blocks. Before `actionable-next-steps`.

**Template:**

```markdown
## Recommendation

**Take A** if at least 2 of 3 hold:
- Latency = critical path
- A team of ≥ 5 people with experience in Y
- Budget ≥ $X per month

**Otherwise take B** if:
- MVP / early stage
- Budget < $X
- Ready to accept <trade-off>

**Otherwise take C** (default fallback):
- Neither A nor B fits
- Maximum independent control is needed

**When the recommendation changes:**
- If latency stops being critical → A loses the lead
- If regulator Z appears in our jurisdiction → C moves up
- If $X+ of funding appears → A becomes the default
```

---

## C7 — `pre-mortem`

**When:** Decision, high-stakes. Before committing to the decision.

**What is inside:** "Imagine that a year from now the decision has failed — why?" A list of failure causes.

**Anti-pattern:** A superficial list ("bugs happen"). Every cause is a specific failure mechanism.

**Composition:** Before `recommendation-conditional` — it may change the recommendation.

**Template:**

```markdown
## Pre-mortem

**Scenario:** in 12 months the decision is judged to have failed. Possible causes:

### Scenario A: <technical failure>
**What happened:** <specific mechanism>
**Probability:** low | medium | high
**Mitigation:** <what can be done in advance>
**Indicators (what will warn in advance):** ...

### Scenario B: <team failure>
**What happened:** ...
**Probability:** ...

### Scenario C: <market shift>
...

### Scenario D: <vendor / partner>
...

**The scariest scenario:** <specific>. Mitigation: <what must be done BEFORE the start>.
```

---

## C8 — `cost-benefit`

**When:** Custom, for financial decisions or time investment. Any where there are explicit costs and benefits in comparable units.

**What is inside:** A structured cost vs benefit with allowed ranges.

**Anti-pattern:** Counting only tangible costs without opportunity cost. Time is also a cost.

**Composition:** For financial decisions instead of `options-matrix` or as an addition.

**Template:**

```markdown
## Cost-benefit

### Costs (per <period>)

| Category | Low estimate | High estimate | Source |
|---|---|---|---|
| Time | 80 hours | 160 hours | <rationale> |
| Money direct | $5000 | $12000 | [s03] |
| Opportunity cost | <what you will not do> | <what you will not do> | — |
| **Total** | **$X** | **$Y** | |

### Benefits (per <period>)

| Category | Low | High | Confidence | Source |
|---|---|---|---|---|
| Revenue uplift | $10k | $50k | medium | [s07] |
| Time saved | 100h | 300h | high | [s11] |
| Strategic value | — | — | low (qualitative) | — |

### Net
- **Pessimistic (low benefits, high costs):** -$2k = net negative
- **Realistic (mid):** +$15k
- **Optimistic (high benefits, low costs):** +$50k

### Break-even
- Break-even point: <condition>
- Time to break-even: <months>
```

---

## C9 — `pros-cons-each`

**When:** Quick decision, light-weight reports. When a matrix is overkill.

**What is inside:** Pro/Con lists for each option.

**Anti-pattern:** Do not use in high-stakes research — too superficial. For quick takes.

**Composition:** An alternative to `options-matrix` for shallow decision research.

**Template:**

```markdown
## Pros & Cons

### Option A
**Pros:**
- ✅ ... [s03]
- ✅ ...
- ✅ ...

**Cons:**
- ❌ ... [s07]
- ❌ ...

### Option B
**Pros:**
- ✅ ...
- ✅ ...

**Cons:**
- ❌ ...
- ❌ ...
```

---

## C10 — `feature-matrix`

**When:** Product comparison. When comparing products by the presence of features.

**What is inside:** A Features × Products table (✅ present / ❌ absent / 🟡 partial / 💰 paid).

**Anti-pattern:** A long list of features without prioritization. Features are divided into core (must-have) and nice-to-have.

**Composition:** An addition to `options-matrix` for a product decision. After it.

**Template:**

```markdown
## Feature matrix

### Core features (must-have)

| Feature | Product A | Product B | Product C |
|---|---|---|---|
| <feature 1> | ✅ | ✅ | 🟡 partial |
| <feature 2> | ✅ | ❌ | ✅ |
| <feature 3> | 💰 paid only | ✅ | ✅ |
| <feature 4> | ✅ | ✅ | ❌ |

### Nice-to-have

| Feature | A | B | C |
|---|---|---|---|
| <feature 5> | ✅ | ❌ | ❌ |
| <feature 6> | 🟡 | ✅ | ✅ |

**Coverage:**
- A: 4/4 core (75% all)
- B: 3/4 core (62% all)
- C: 3/4 core (62% all)
```

---

## C11 — `migration-path`

**When:** Decision where reversibility is possible but takes effort. "If A fails, how do we migrate to B?"

**What is inside:** Migration steps A→B with time and risk.

**Anti-pattern:** Hiding migration costs. They are part of the decision.

**Composition:** After `reversibility-stakes`. Makes reversibility concrete.

**Template:**

```markdown
## Migration paths

### A → B (if decision A fails)
1. **Preparation** (~<time>): <what needs to be done>
2. **Pilot migration** (~<time>): <part of the data/functionality>
3. **Full cutover** (~<time>): <…>
4. **Rollback option until the end**: yes/no

**Risks:**
- ⚠️ Data loss risk: low | medium | high
- ⚠️ Downtime: <time>
- ⚠️ Customer impact: ...

**Total cost:** <time> + $<cost>

### A → C (alternative path)
...
```

---

## C12 — `decision-tree`

**When:** Complex multi-condition decisions. When "if X — A, if Y — B" has more than 2 branches.

**What is inside:** An ASCII decision tree or a text structure.

**Anti-pattern:** A tree with >7 leaves becomes unreadable. If so — simplify the question or split it into 2 trees.

**Composition:** Can replace `recommendation-conditional` for complex cases. Or supplement it.

**Template:**

```markdown
## Decision tree

```
Q1: Is this a high-stakes decision (revert >$50k)?
├─ Yes: Q2: Regulated domain?
│       ├─ Yes → Option C (compliance-first)
│       └─ No:  Q3: Team ≥ 5 senior?
│               ├─ Yes → Option A
│               └─ No  → Option B (managed service)
└─ No:  Q4: Latency critical?
        ├─ Yes → Option A (regardless of size)
        └─ No  → Option B (cheaper, simpler)
```

**Rationale for the nodes:**
- The Q1 stakes threshold of $50k is justified: [s05]
- Q3 "5 senior" — a practical observation: [s11]
```

---

## C13 — `kill-criteria`

**When:** Decision for risky decisions. "When to drop each option".

**What is inside:** For each option — the indicators at which it must be killed and a switch made.

**Anti-pattern:** Sunk cost — continuing with an option after clear kill-signals. Kill criteria must be pre-stated.

**Composition:** After `recommendation-conditional`. Before `actionable-next-steps`.

**Template:**

```markdown
## Kill criteria

### Option A — kill if:
- Latency has not improved after <effort> of work
- Cost overruns >50% of the estimate
- 2+ months to production without visible progress
- **Then:** migrate to B along the migration-path above

### Option B — kill if:
- The vendor raised prices >30%
- The API became unstable (>5 breaking changes a year)
- **Then:** migrate to A with a budget allocation

### Option C — kill if:
- Compliance stopped being a constraint
- **Then:** freedom to choose between A and B
```
