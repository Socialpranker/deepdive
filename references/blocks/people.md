# PEOPLE blocks — people, teams, behavior

Blocks about the human dimension of the topic: personas, organizations, individuals, behaviors, incentives.

---

## P1 — `persona`

**When:** UX research, product analysis, customer-centric research.

**What is inside:** User profiles with needs, behaviors, pain points.

**Anti-pattern:** Demographic profiles without needs ("33 years old female") — do not work for design decisions. Use jobs-to-be-done framing.

**Composition:** Before `user-journey` if there is one. Custom for UX research.

**Template:**

```markdown
## Personas

### Persona 1: <name/role>
**Who:** <short description — role, context>
**Goals:** what they want to achieve
**Pain points:**
- <pain 1> — [s03]
- <pain 2>
**Current behaviors:**
- What they do now for their goals
**Tools they use:** <existing solutions>
**Decision criteria:** <how they choose tools>
**Source basis:** <interviews / surveys / app reviews — [s05]>

### Persona 2: <name/role>
...

### Anti-persona (who it is NOT for)
**Who this is:** ...
**Why it does not fit:** ...
```

---

## P2 — `team-org`

**When:** Competitor analysis, due diligence, organizational research.

**What is inside:** Team/organization structure, key roles, relationships.

**Anti-pattern:** Just a list of people without understanding their role in decision-making.

**Composition:** A supplement to `profile-card` for deep due diligence.

**Template:**

```markdown
## Team / Org structure

### <Company X>

**Total headcount:** N (as of <date>)

**Org structure:**
```
          ┌──────── CEO ────────┐
          │                     │
    ┌─────▼─────┐         ┌─────▼─────┐
    │  CTO      │         │   COO     │
    └─────┬─────┘         └───────────┘
          │
    ┌─────┴────────┬────────────┐
    ▼              ▼            ▼
  Eng (N)     ML (N)       Product (N)
```

**Key functional groups:**
- **Engineering** — N people, lead: <name>
- **ML** — N people, lead: <name>
- **Product** — N people, lead: <name>
- **GTM** — N people, lead: <name>

**Signals from structure:**
- ML team is growing fast → ML-driven roadmap
- No dedicated security → security as side responsibility
- Sales/CS ratio: <N/M> → product-led vs sales-led

**Hiring activity (last 6 months):**
- N new hires in <function>
- Specific roles: <list>
- What this means: <expansion in X area>

**Source:** [s07] (LinkedIn analysis), [s11] (job postings)
```

---

## P3 — `key-people`

**When:** Understanding the key people in an industry. Who stands behind what.

**What is inside:** Cards of people: bio, past projects, influence.

**Anti-pattern:** Too many people — a list without prioritization. Take the key ones (5-10), not everyone.

**Composition:** A supplement to `profile-card` or `landscape`. Deep due diligence.

**Template:**

```markdown
## Key people

### <Person 1 Name> — <current role>

**Bio:** <short bio>
**Prior:** <prev companies/projects>
**Education:** <if relevant>
**Achievements:** <what significant they reached>
**Influence:** <how much they influence the field — 1-5>
**Public presence:** Twitter @, blog, recent talks
**Conflict of interest considerations:** <if committed to a determined view>
**Source:** [s05]

### <Person 2 Name> — <role>
...

### Networks of key people
- <Person 1> and <Person 2> often collab — same alma mater
- <Person 3> is perceived as an opponent to the view of <Person 1>
- <Person 4> — emerging voice, appeared recently

### Where these people speak / publish
- <conferences>
- <publications>
- <podcasts>
```

---

## P4 — `user-journey`

**When:** UX, product design. When you need to understand the user's path.

**What is inside:** Steps + what the user does + what they feel + where the friction is.

**Anti-pattern:** Only actions without emotions — friction cannot be revealed.

**Composition:** After `persona`. Often combined.

**Template:**

```markdown
## User journey: <persona> achieving <goal>

### Step 1: <Awareness / Discovery>
**Trigger:** what made them start
**Action:** <what the user does>
**Touchpoints:** <where they interact — web/app/email>
**Emotion:** 😊 / 😐 / 😟 / 😡
**Friction:** <if any — what gets in the way>
**Source:** [s03]

### Step 2: <Consideration>
...

### Step 3: <Decision>
...

### Step 4: <Purchase / Sign-up / Commit>
...

### Step 5: <Onboarding>
...

### Step 6: <Active use>
...

### Step 7: <Retention / Churn>
...

### Pain points summary
- 🔴 Step 3 — biggest friction: <description> [s07]
- 🟡 Step 5 — onboarding too long
- 🟢 Step 6 — works smoothly

### Time investment
- Time to first value: <X minutes/hours>
- Total time to commit: <X days/weeks>
```

---

## P5 — `behavioral-patterns`

**When:** Behavioral analysis. Trading behavior, user behavior, market behavior.

**What is inside:** Behavior patterns of participants + their strength + triggers.

**Anti-pattern:** A description of behavior without an objective signal (how we know it is a pattern).

**Composition:** Custom for behavioral/economic research. After `persona` if there is one.

**Template:**

```markdown
## Behavioral patterns

### Pattern 1: <name>
**What they do:** <description of the behavior>
**When:** <trigger / conditions>
**Who:** <which participants>
**Sample:** N=<observed>
**Strength:** consistent | occasional | rare
**Direction:** rational | irrational | strategic
**Source:** [s07]

**Why this happens (hypotheses):**
- Incentive structure (see `incentive-structure`)
- Cognitive bias: <bias name>
- Information asymmetry
- Coordination dynamics

**Implications for X:** <what this means for our topic>

### Pattern 2: <name>
...

### Pattern 3: <name>
...

### Anti-patterns (what DOESN'T happen despite expectations)
- Nobody does <expected behavior> — why: ...
```

---

## P6 — `incentive-structure`

**When:** Game theory, market design, organizational analysis.

**What is inside:** Who gets what, what incentives each participant has.

**Anti-pattern:** Ignoring misaligned incentives. A conflict of interest is often the key to the explanation.

**Composition:** Before `behavioral-patterns`. Explains "why it is so".

**Template:**

```markdown
## Incentive structure

### Participants

| Actor | Receives | Pays | Net incentive | Strength |
|---|---|---|---|---|
| A | <gain> | <cost> | <direction> | high |
| B | <gain> | <cost> | <direction> | medium |
| C | <gain> | <cost> | <direction> | low |

### Detailed analysis

#### Actor A
- **Primary motive:** <what matters most for A>
- **What A optimizes:** <a specific metric>
- **Constraints:** <what they cannot do>
- **Conflict with whom:** <A vs B>
- **Source:** [s05]

#### Actor B
...

### Misalignments (where interests diverge)
- A vs B: A maximizes X, B maximizes ¬X
- Result: <observable conflict>

### Aligned incentives (where they converge)
- A and C both want Y
- Result: <observable cooperation>

### Equilibrium (if any)
- In the current system a stable state: <description>
- Causal model: <how some behaviors stabilize others>

### How to shift behavior
- Change an incentive: <if X changed, then A would do Y>
- Mechanism design: <leverage point>
```

---

## P7 — `expert-opinion`

**When:** Expert-driven validation. When experts' opinion is critical.

**What is inside:** An expert card with opinion and conflict of interest.

**Anti-pattern:** Accepting an expert's opinion without assessing conflicts. Experts are biased too.

**Composition:** In validation as a specific evidence type. An alternative to `evidence-graded` for qualitative claims.

**Template:**

```markdown
## Expert opinions

### Expert 1: <Name> — <credentials>

**Stated opinion:** <what they say, direct quote or close>
**Source:** [s05] (interview / talk / paper)
**Date:** <when said>

**Credentials:**
- N years in <field>
- Published in <journals>
- Position at <institution>

**Independence:**
- **Funded by:** <source — may be a conflict>
- **Affiliations:** <relevant ones>
- **Past stances:** <consistent / changed view recently>
- **Conflict of interest:** <yes/no/possible>

**Trust score:** A (independent + credentialed) | B (credentialed but conflicted) | C (anecdotal)

### Expert 2: <Name>
...

### Aggregate of expert opinions
- Consensus: <if any>
- Disagreement: <where>
- Independent vs conflicted ratio: <N/M>

### Caveats
- All experts in one school of thought → groupthink possible
- Experts of different schools → see `conflicting-evidence`
```
