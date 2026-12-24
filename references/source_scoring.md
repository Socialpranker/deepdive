# Source Scoring — source rating system

## Contents

- Credibility scale (trustworthiness)
- Recency scale (timeliness)
- Bias scale (neutrality)
- Total and filter
- Entry skepticism — vendor / self-reported / disputed (before claims-ledger)
- Provenance — the `root:` field (anti-circular-reporting)
- Provenance of a number — `origin_kind` / `origin_url` / `data_as_of` / `chain_len`
- Arithmetic of a number — `numbers.csv`
- Triangulation
- Claims-ledger — `claims.csv`
- File sources/NN_slug.md — template
- Template for an entry in sources.csv
- Anti-patterns

Every collected source is rated on three axes, 1–5. The sum (max 15) decides whether the source goes into the basis of the conclusions.

## Credibility scale (trustworthiness)

- **5** — Primary source: an official document of a museum/institute, a peer-reviewed article, an original study with open data, a talk by a practitioner-author.
- **4** — Authoritative trade media with fact-checking: ICOM, Museum-iD, specialised academic journals without peer review, association reports.
- **3** — General quality press: Guardian, NYTimes, Kommersant, RBC — with a working editorial office. Books from reputable publishers.
- **2** — An expert's personal blog, named but not peer-reviewed. Case studies with a marketing slant. Unauthorised press releases.
- **1** — A forum, a rumour aggregator, an anonymous post, AI-generated content, pages with an obvious proxy goal (sell something, win back traffic).

## Recency scale (timeliness)

Applied by default. If the topic is historical, record that in the plan and skip this scale or adapt it.

- **5** — Published <1 year ago
- **4** — 1–3 years
- **3** — 3–5 years
- **2** — 5–10 years
- **1** — >10 years (if the topic is current)

## Bias scale (neutrality)

- **5** — Scientific/independent. Discloses methodology, sources, limitations. Ready to admit the opposite.
- **4** — Neutral trade press. Has an editorial policy but sees several sides.
- **3** — Mainstream with a known slant. Writes within its own frame but checks facts.
- **2** — A lobbying position. States the goal "defend the interests of X", openly or not.
- **1** — Open propaganda / fraudulent interest. Ignores opposing data. The goal is manipulation.

## Total and filter

**Total = Credibility + Recency + Bias** (from 3 to 15). Computed by `scripts/build_sources_csv.py`
from the three axes; a `total:` in frontmatter that differs from the sum is overwritten in `sources.csv`.

- **12–15** — basis of the conclusions. Cite directly.
- **8–11** — supporting sources. Use as reinforcement, but not as the only basis for a thesis.
- **7 and below** — supplementary material. Do NOT draw conclusions from it. You may mention it as "an opinion is also found that …". `score_claims.py` does not count such a source as a triangulation arm.

## Entry skepticism — vendor / self-reported / disputed (before claims-ledger)

The Bias scale above catches a general slant, but NOT the specific trap of quantitative conclusions:
**a source that measures its own product, publishes a self-reported benchmark, or
whose figure is directly disputed by another source.** The red team in Phase 6 catches this late —
when the thesis is already in the conclusions. Mark it at entry, while scoring each source, BEFORE
it gets into `claims.csv`.

**`caveat:` is a strict enum, exactly one of:** `-` · `vendor` · `self-reported` ·
`disputed:sNN` (NN is the number of the disputing source). **No free text in the
field** — write the explanation ("why vendor", "what exactly is disputed") in the BODY of the file
(the "Author context" or "What the source gives" section), not in the field value. Free
text in `caveat:` breaks machine processing (you cannot grep by enum, `eval/validate_structure.py`
will warn) and breaks the CSV with commas. An outdated source is NOT a caveat (the Recency
scale exists for that); a caveat is only about a vendor conflict / self-report / dispute.

- **`vendor`** — the source sells what it measures (a vendor benchmark "our product vs
  a competitor", a case study with a marketing slant). Not forbidden, but its **magnitude** (not
  the direction) is unreliable. Triangulate the direction with an independent source.
- **`self-reported`** — a figure from the author's own measurement without independent replication
  (a claimed SOTA on their own benchmark, "we reached X%").
- **`disputed:sNN`** — another collected source (sNN) directly disputes this figure/conclusion.
  The discrepancy is a finding in itself: do not silently pick the "right" side, show the dispute.

Write the marker in the `caveat:` field of the source's frontmatter (`sources/NN.md`) and carry it into the
claims-ledger (see below). The rule is symmetric to primary-first: **a thesis whose key
quantitative anchor is marked `vendor`/`self-reported`/`disputed` does not get
`confidence: high`** — the ceiling is `medium`, and `disputed` without an independent arbiter →
`low` + an explicit caveat in the report. This is a cheap filter at entry, NOT a full adversarial
pass (that stays in Phase 6) — the goal is for the synthesis to know from the start which
figure not to trust as the only basis.

## Provenance — the `root:` field (anti-circular-reporting)

Ten URLs retelling one press release are one voice, not ten. The `root:` field
in frontmatter is filled by the fetch agent **at the moment of reading the source** (the same
H7 principle as scoring: whoever read it marks it):

- **`own`** — the source produced the material itself: its own study, reporting with
  its own interviews, an official filing, a dataset.
- **`<root id>`** — the source retells/quotes someone else's material: a short stable
  identifier of the root (`press-release-acme-2026-03`, `study-smith-2024`,
  `gartner-mq-2025`). The same root in different sources is the **same string**,
  otherwise root deduplication does not work.

Filling rule: if the source's key facts trace back to one external
material, that is its root. If the source compiles from many places with its own
analysis, `own`. Do not leave it empty: not knowing where the data comes from is also a signal, write
`unclear` and lower credibility.

**`own` is a class, not an identifier.** Two independent studies both honestly
get `own`, and when counting roots they are TWO different roots, not one. So when
comparing roots, `own` in different sources counts as different roots — unless
it is the same material (see the rule on own measurements below).
`unclear` is not counted as a root at all when counting: unknown origin
does not confirm independence.

**Own measurements: one experiment = one root.** Results of your own test bench, run or
experiment get a common root of the form `own-lab-<slug>` —
**the same string for all files of one experiment**, however many files
the results are spread over (latency, injections, extraction — that is one
bench, not three sources). The rule is symmetric to the rule about retelling a press release:
three slices of one run are one voice, not three.

A consequence to apply deliberately: **an own measurement cannot give
`triangulated` alone** — however many files it takes up, the root is one, and the
row gets `single-root` (confidence ceiling `medium`) until
external confirmation appears. A measurement that went into the conclusions without an external root must
carry `caveat: self-reported` (see "Entry skepticism" above).

The field goes into `sources.csv` (column `root`) and works in the Phase 5 triangulation rule:
status `triangulated` requires **≥2 different roots** among the confirming sources
(see `phases/p5_claims.md`). Otherwise `single-root`: formally there are many sources, in fact
one voice.

## Provenance of a number — `origin_kind` / `origin_url` / `data_as_of` / `chain_len`

`root` answers the question "whose material is this". For **numbers** that is not enough: the skill
checks that the source is quoted correctly (Phase 6.5 faithfulness), but nowhere
checks **where the source got the figure and whether it has the right to state it**. A junk site
with a verbatim quote passes faithfulness perfectly. Hence four fields, mandatory
for any source whose number you intend to use:

| Field | What it means | How people get it wrong |
|---|---|---|
| `origin_kind` | WHICH act produced the number | a retelling of a report is marked `measurement` |
| `origin_url` | the producing document | they put the URL of the page where they read it |
| `data_as_of` | the date of the DATA | they put the article's publication date |
| `chain_len` | length of the retelling chain | they put 0 "by default" |

**Fail-closed rule.** `origin_kind: unknown` **or** `chain_len ≥ 2` **or**
`data_as_of: unknown` ⇒ the number is **not included** in `memo.md`, the TL;DR (F1) and block F9, and
a thesis resting on it does not get `confidence: high`. Not "the model will decide" — it is checked
by the script `scripts/check_number_provenance.py` over `claims.csv` and `sources/`.

Unknown origin is a quarantine, not a pass. Symmetric to the primary-first rule: the skill already refuses to give `high`
without a primary source; here
it refuses to give a number a platform without a traceable producer.

This hits the class that neither `recency` nor `bias` catches: the **zombie figure** —
a number that has circulated online for years while the original source is dead or never existed. A
2026 reprint has an honest `recency: 5`, an honest `bias: 4` and a substantive
quote; the only thing that gives it away is the inability to name the document that produced the
number and the date of the measurement.

**Do not go to the web for numbers if there is a registry.** If a metric is covered by a catalogue
(`stat_sources/`, `api_sources/`), a web article with that figure cannot be a root —
it is a pointer to the root. The rule is enforced when the search map is built (`source_dispatch.md`):
quantitative sub-question → the primary channel must be a registry/API. It is cheaper not to
filter junk at the output than to produce it at the input.

## Arithmetic of a number — `numbers.csv`

Provenance answers "where the number comes from". It does not answer **"does it add up"**. A percentage,
share, growth, ratio is the result of a calculation, and a calculation done in prose
is repeated by no one: the report prints `34.2%`, and all later layers check whether the
SOURCE is quoted correctly, not whether the division is correct. Transposed digits
(`34.2` → `43.2`), shares that do not sum to 100%, and growth computed from the wrong base
pass liveness, faithfulness and qualifier preservation straight through.

So all numbers the report stands on are declared in machine-readable form, and
derived ones are **recomputed by a script**: `scripts/check_number_arithmetic.py`.

**Schema of `numbers.csv`** (run root, next to `claims.csv`; medium/deep —
mandatory, shallow — if the memo has at least one derived number):

| Field | Meaning |
|---|---|
| `num_id` | `N1`, `N2`, ... continuous numbering |
| `value` | the number as printed in the report (`34.2`) |
| `unit` | `%`, `$B`, `ms`, `x`, `-` |
| `kind` | STRICT enum: `verbatim` (the source states this number itself) \| `derived` (we computed it) \| `share` (a share within a group, must be `%`) |
| `formula` | arithmetic over the names from `inputs` (`a/b*100`, `(b-a)/a*100`); `-` for `verbatim`/`share`. Only `+ - * / **` and parentheses |
| `inputs` | `a=1710[s03]; b=5000[s03]` — name=value[source]; each input number carries its own `[sNN]` |
| `group` | for `kind: share` — the name of the group over which shares are summed (`browsers`); otherwise `-` |
| `claim_id` | the `claims.csv` row this number carries, or `-` |
| `sources` | source ids separated by `;` |
| `as_of` | date of the DATA (same semantics as in `claims.csv`) |
| `label` | optional: what the number is, in words for a human |
| `members` | optional, for our own count: what was counted, separated by `;`. Ids from `found.csv`; what is not there (areas, countries, studies) is named in words |

**What the script checks:**

1. `derived` — recomputes `formula` over `inputs` and compares with `value`. Tolerance: 1%
   relative or 0.05 absolute (rounding to an integer is not a defect,
   transposing digits is a defect). "Found 80, 31 of them do X" is our own count: `formula: -`,
   and `value` must equal the length of the list in `members`.
2. `share` — shares of one `group` must give 100 ± 0.5.
3. **Fail-closed:** a number of a derived FORM (`%`, `×`, `pp`, "N times") in
   `memo.md` that has no row in `numbers.csv` is an error. Nobody has recomputed an unregistered
   derived number.
4. Hygiene: `kind` from the enum, `num_id` unique, `sources` non-empty, `claim_id`
   resolves in `claims.csv`, a `derived` row has both `formula` and `inputs`. A row with `members` needs
   neither sources nor a formula: it names every object it counted.

**A number taken verbatim is also registered** — as `verbatim`. Otherwise rule 3
cannot tell "the source said so" from "we computed it and did not check", and fail-closed
would have to be weakened to a warning. The requirement is symmetric to the one already in
`memo.md`: three key numbers with `[sNN]` and `as_of`.

This is NOT a duplicate of provenance: `check_number_provenance.py` judges **origin**
(`origin_kind`, `chain_len`, circulation of the value across different roots),
`check_number_arithmetic.py` judges the **calculation**. A number can have flawless
provenance and still not add up.

## Triangulation

Every statement in the final conclusions must be confirmed by **at least 3 independent sources of different types AND at least 2 different primary sources (`root:`)**. For example, you cannot support a thesis with three articles by one author in one publication — that is one voice, not three. Likewise you cannot with three publications retelling one press release — count roots, not URLs.

If there are ≥ 3 sources but all of one type (for example, only media), mark it "needs confirmation by a primary source".

If there are no opponents of the position at all among the sources, that is a signal. Possibly:
- The topic is poorly researched (then say so honestly: "there is little literature on the topic, conclusions are preliminary").
- An echo chamber / we are searching badly (then a separate search with the opposite query).

## Claims-ledger — `claims.csv`

Starting with this version, triangulation is tracked not only "in the head" during synthesis but in a separate
ledger artifact next to `sources.csv`. It is filled in Phase 5 (see `phases/p5_claims.md`)
from index rows and claim candidates returned by the fetch sub-agents (see
`subagents_v2.md`) — each agent itself notices which thesis its
sub-topic confirms and passes a candidate row, rather than leaving it to "remember at the end".

**Schema:**

| Field | Meaning |
|---|---|
| `claim_id` | `CL1`, `CL2`, ... continuous numbering |
| `claim` | the thesis in one line |
| `hypothesis` | `H1`-`H4` or `-` if the thesis is not tied to a hypothesis of the plan |
| `sources` | source ids separated by `;` (`s01;s07;s12`) |
| `source_types` | types separated by `;`, same order as `sources` (`primary;academic;industry`) |
| `roots` | roots separated by `;`, same order as `sources` (`own;study-smith-2024;own`) — taken from `root:` in each source's frontmatter; needed for the third triangulation condition |
| `paths` | discovery paths separated by `;`, same order as `sources` — taken from `discovery_path:`; needed for the fourth condition |
| `status` | `triangulated` \| `contested` \| `weak` \| `single-type` \| `single-root` \| `single-path` \| `contradicted` \| `data-insufficient` |
| `confidence` | `high` \| `medium` \| `low` |
| `primary_source` | `Y` \| `N` — whether the sources include at least one Credibility=5 primary |
| `source_caveat` | `-` \| `vendor` \| `self-reported` \| `disputed:sNN` — the entry-skepticism marker (see above); anything other than `-` lowers the confidence ceiling |
| `dissent` | ids of sources CONTRADICTING this thesis, separated by `;` (`s12;s19`), or `-`. Filled from `dissent`/`contradictions` in the sub-agents' JSON |
| `as_of` | date of the DATA of the thesis's key number (`2025-Q3`), `unknown` if there is a number but no date, `-` if the thesis is not quantitative |

**Header contract.** The columns above are in exactly this order; after them only `claim_class`, `evidence_kind`, `plain`, `detail` are allowed. `numbers.csv` has the columns from its schema in that order, plus the optional `label` and `members`. Otherwise `validate_phases.py` is red at any depth: the audit found 26 variants of the `numbers.csv` header, and a rule that did not find its column silently did not fire.

**`claim_class`** — `empirical` (default) | `documentary`. Documentary is a thesis about the content of a document ("152-FZ requires parental consent", "the Pro plan costs $20"): high on one primary source is legitimate, the document itself is the evidence. On a secondary retelling of the document the ceiling is medium, as for everything. An empirical thesis about the world (growth, effect, share) is never documentary, even if taken from a report.

**The script computes.** `status`, `confidence` (as a ceiling), `source_types`, `roots`, `paths`, `primary_source` are filled by `scripts/score_claims.py --write` from `sources.csv`; the model does not set them. A triangulation arm is a unique normalised URL (without `www`, fragment and utm tags), not a thin source and not `total < 8`. `root: own` in different sources are different roots, `unclear` is not a root. An empty `root:`/`discovery_path:` counts as one shared "unknown": independence that nobody recorded is not independence. One row is one statement: `;` or two sentences in `claim` is a compound thesis, finish is red.

**Mechanical triangulation:** `status: triangulated` ⟺ ≥3 sources **AND** ≥2 different
types **AND** ≥2 different roots (`root:`) **AND** ≥2 different discovery paths
(`discovery_path:`). This is checked by counting the fields `sources`/`source_types`/`roots`/`paths`,
not by re-reading the content — so it is counted by `score_claims.py --write`, not by the model (`model_routing.md`, Phase 5).

**A thin source is not a triangulation arm.** A file with fewer than 2 verbatim
quotes or with `access:` PARTIAL/closed/paywalled/abstract-only does not enter the count of the four
conditions: re-fetch with the ladder (`scripts/fetch_source.py`) or lower the status
of the thesis. `validate_phases.py` gives an error if `triangulated` rests only on
such sources.

The third condition (roots) is not optional: without it ten URLs retelling one
press release pass as ten votes.

**The fourth condition (discovery paths) is against search conformism.** The first three
count how different the sources themselves are; none looks at how different
the ways they were *searched for* are. Sub-agents get one prompt template, one model and one search
index — their trajectories are correlated by construction (Anthropic Frontier Red Team,
13.08.2026: agents are "low-variance", and when context/scaffold/model coincide
the actions coincide — 18 of 30 picked the same branch name). Three sources of different
types and roots, pulled out with one wording from one channel, are one sample
from one distribution, not three votes. All sources with one `discovery_path` ⇒
`single-path`, confidence ceiling `medium`.

The full breakdown of statuses when conditions are not met is in `phases/p5_claims.md` "Triangulation rule";
here and there the wording must match verbatim on all four conditions.

**Dissent rule (protection of the minority).** Triangulation is by construction a
majority rule: three sources beat one. In research that is often wrong — a lone
regulatory filing is right against three retellings in the trade press. The second
epistemic failure is exactly the opposite of the first: credulity is punished by
triangulation, but a **hidden profile** (the decisive information is held by only
one participant while the group converges on shared knowledge) is *created* by triangulation.
One skepticism regulator does not fix both — an explicit carrier of disagreement is needed:

- `dissent` ≠ `-` and among the contradicting ones there is a source with `type: Primary` **or**
  `credibility ≥ 4` ⇒ status **`contested`**, not `triangulated`, whatever the
  majority. The confidence ceiling is `medium`.
- `contested` must get into the report with **both** positions, with an explicit basis
  for the choice ("position A accepted because s07 is a primary filing, and s03/s11/s14
  reduce to press release s02"), and not be averaged into one wording.
- Dissent can be dismissed only on the merits: show a methodological error
  in the dissenting source or find independent confirmation of the majority
  (another root AND another path). Lowering the `credibility` of the dissenter so that the
  rule does not fire is fitting the ledger to the desired conclusion.
- An empty `dissent` on a claim in a contested topic is suspicious in itself: it means
  the opposition was not searched for. It is an input to the gap wave, not a sign of strength.

**Primary-first rule:** `confidence: high` is allowed ONLY if `primary_source: Y`.
Without a primary source the ceiling is `medium`, even if formally triangulated by
count and variety of types. Reason: three secondary retellings of the same
primary fact easily create an illusion of independent confirmation.

**Caveat rule (symmetric to primary-first):** if `source_caveat` ≠ `-`, the confidence
ceiling is `medium` (for `vendor`/`self-reported`), and `disputed:sNN` without an independent
arbiter → `low` + a caveat in the report. A thesis's key quantitative anchor
on a vendor/self-reported/disputed figure is unreliable in magnitude — the synthesis must know this
before the conclusions, not learn it from the red team.

**Example:**

```csv
claim_id,claim,hypothesis,sources,source_types,roots,paths,status,confidence,primary_source,source_caveat,dissent,as_of
CL1,"Postgres logical replication handles N nodes without external tooling",H1,s01;s07;s12,primary;industry;academic,own;study-smith-2024;own,academic|logical replication N nodes|en;web-general|postgres multi-master 2026|en;forum-discussion|pgsql-hackers replication|en,triangulated,high,Y,-,-,-
CL2,"CDC tooling adds >200ms p99 latency at scale",H2,s09;s14,industry;industry,own;own,web-general|CDC latency benchmark|en;web-general|CDC latency benchmark|en,single-type,medium,N,-,-,2025-Q2
CL3,"Vendor X claims zero-downtime migration",-,s22,industry,own,web-general|vendor X migration|en,weak,low,N,vendor,-,-
CL4,"Product Z beats competitors 3.4x on benchmark",H3,s31,industry,own,web-general|product Z benchmark|en,weak,low,N,disputed:s33,s33,2025-Q4
CL5,"Adoption of X doubled year over year",H1,s18;s19;s27,industry;general-media;industry,press-release-acme-2026-03;press-release-acme-2026-03;press-release-acme-2026-03,web-general|X adoption growth|en;news-current|X adoption|en;web-general|X adoption growth|en,single-root,medium,N,-,-,2026-Q1
CL6,"The regulator permits practice Y without restrictions",H2,s41;s44;s52,industry;general-media;industry,assoc-brief-2026;assoc-brief-2026;own,web-general|Y regulation|en;news-current|Y permitted|en;web-general|Y practice|en,contested,medium,N,-,s60,2026-Q2
```

`CL6` shows the dissent rule at work: three sources, two types, formally almost
triangulated, but `s60` (the regulator's primary document) contradicts them ⇒
`contested`, both positions go into the report. In `CL2` all sources were found with one query in
one channel: the `paths` coincide, the independence is imaginary.

**Three columns for the human version** (appended to the end of the row; old runs without them still assemble, but with a warning):

| Column | What | Example |
|---|---|---|
| `evidence_kind` | type of material: `fact` (fact, event) · `study` (research) · `position` (position, opinion — who speaks and their interest) · `product` (product, price, offer) · `case` (case, incident) · `norm` (norm, rule) · `absence` (searched — not found) | `product` |
| `plain` | the same thesis for a person without context: one phrase, no codes and no skill jargon | "Continuous checking with a public badge is already on sale — at least 4 products for $9–50 a month" |
| `detail` | the line required by the type: for `study` — method, sample, weak spot; for `position` — who and their interest; for `product` — who, for whom, when checked; for `absence` — where searched | "VibeLegit, VibeSafely and others. They check security, not business rules" |

Numbers get no kind — they are already in `numbers.csv`; there are also two optional columns: `label` — what the number is, in words, and `members` — the counted objects.

**Holes (status ≠ triangulated) → gap wave.** See `phases/p5_claims.md` "Gap wave": a targeted
`deepdive-fetcher` on the specific hole, at most 2 rounds, otherwise honestly
`status: data-insufficient`.

## File sources/NN_slug.md — template

Each source = a separate file. This is the research's long-term memory — a month later you come back and see quotes with metadata without rereading the report.

Numbering is continuous (`01`, `02`, ...). The slug in the file name is short, on the topic of the source.

The header fields fall into two groups. The fetch fields (`access`, `fetched`, `fetch_tier`, `fetch_note`, `content_kind`, `content_sha256`, `snapshot`, `text`) are written by `scripts/stamp_sources.py` from `.fetch/*.json`, which `fetch_source.py --meta` saves; do not rewrite them by hand. The model fills in only the judgement fields: type, scores, root, discovery path, link to hypotheses. Do not write the sum of scores (`total`): `build_sources_csv.py` computes it from the three axes.

The `text:` field is mandatory. It is the path to the saved page text (`.fetch/sNN.md` for HTML, `.fetch/sNN.txt` for a PDF with a text layer), and `check_source_quotes.py` uses it to check that each quote is in the text verbatim. If the text is not saved (the page was taken through WebFetch, which returns a retelling, or the PDF turned out to be a scan), write `text: -`: the quotes of such a source cannot be checked, and it counts as thin, that is, it is not a triangulation arm.

```markdown
---
id: s03
url: https://example.com/article
title: <Title>
author: <Author Name>
date: 2024-03-15
language: en
type: Primary                    # STRICT enum: Primary | Academic | Industry-media | General-media | Expert-blog | Forum | Other
channel: web-general             # from channels.md (web-general | academic | preprint-servers | code-github | forum-discussion | ...)
credibility: 5
recency: 4
bias: 4                          # neutrality scale: 5 = independent/scientific, 1 = propaganda
caveat: -                        # STRICT enum: - | vendor | self-reported | disputed:sNN. Explanation goes in the body of the file
root: own                        # own | short id of the original source ("study-smith-2024")
discovery_path: web-general|EU vertical farming yield 2025|en   # <channel>|<exact query>|<language>
origin_kind: -                   # for sources with numbers: measurement | registry | filing | survey | model-estimate | secondary | unknown | -
origin_url: -                    # URL of the document that produced the number; `-` if not found
data_as_of: -                    # date of the data (2025-Q3), not of publication; unknown | -
chain_len: 0                     # 0 produced the number itself, 1 retelling of the primary, 2+ retelling of a retelling
used: Y                          # Y basis of the conclusions, N context only
hypothesis_evidence:
  H1: supports                   # supports | contradicts | partial | neutral, reason in one phrase in the "Analysis"
  Q3: contradicts                # an area row: the thing failed, was withdrawn or showed no effect
# written below by stamp_sources.py
access: OPEN                     # OPEN | PARTIAL | PAYWALLED | paywalled-abstract-only | closed | archive-restored | GRAY-AREA-SOURCE
fetched: 2026-05-21
fetch_tier: http                 # http | browser | browser-pane | webfetch
fetch_note: -                    # - | open copy via <route>: <url> | AI exception in robots | robots-disallowed, operator-overridden
content_kind: html               # html | pdf | feed | text
content_sha256: <hash>
snapshot: <run>/.fetch/s03.snapshot.bin
text: <run>/.fetch/s03.md        # `-` if the page text is not saved
---

# <Title>

## Summary
2–4 sentences in your own words: what the source says on the topic.

## Key quotes

> [q1] "Direct quote — verbatim, as in the saved text."
> *— Section 2, page 34*

> [q2] "Second quote. Mark an omission inside with … and take at least three words on each side."
> *— Section "Methodology"*

## Analysis

- **Rows:** H1 supports, because q1 directly states X; Q3 contradicts, the hospital stopped using the tool (q2).
- **Claim type:** measurement | opinion | marketing, for the thesis we rely on.
- **Method and data:** how it was obtained (measurement, sample N, survey, a single company's case, "in our experience"); if there is no method, say so.
- **Where applicable:** version, scale, industry, year; where the conclusion no longer works.
- **Modality verbatim:** "may", "typically", "in our tests", as in the original, without strengthening.
- **Limitations and the author's interest:** who the author is, what they sell, what the source did not check.

## Related sources

- s07 — same author, another publication (risk of double counting in triangulation)
- s12 — opposing position
```

Copy the quote from the saved text, not from memory and not from a retelling: `check_source_quotes.py` compares it with the text ignoring case, punctuation and line breaks, but the words must match. The `[qN]` number is needed so that the check report names a specific quote. Take ±1 sentence of context when without it modality or conditions are lost.

The card is written by `sonnet` in batches of 5–8 files after fetch (`phases/p4_search.md` 4.1); the fetcher on `haiku` does not fill it in. The sections "Supports hypotheses" and "Contradicts" were removed on 16.12.2026: they duplicated `hypothesis_evidence`.

## Template for an entry in sources.csv

An index of all sources, updated as they are added.

```csv
№,URL,Title,Type,Channel,Access,Author,Date,Credibility,Recency,Bias,Total,Used,File,Note
1,https://vam.ac.uk/...,V&A Open Storage,Primary,web-general,OPEN,V&A Curator,2023-11,5,4,4,13,Y,sources/01_vam-open-storage.md,Direct source
2,https://museum-id.com/...,Museum-iD article,Industry-media,industry-reports,OPEN,J. Smith,2024-02,4,5,4,13,Y,sources/02_museum-id.md,Supports H1
3,https://reddit.com/...,Reddit thread,Forum,forum-discussion,OPEN,anon,2024-09,1,5,3,9,N,sources/03_reddit.md,Public reaction only
```

`Type`: Primary / Academic / Industry-media / General-media / Expert-blog / Forum / Other.
`Channel`: a value from channels.md (web-general / academic / preprint-servers / code-github / etc).
`Access`: OPEN / PARTIAL / paywalled-abstract-only / closed / archive-restored.

## Anti-patterns

- ❌ Accepting the first source found without rating it.
- ❌ Using forum quotes as proof of a thesis.
- ❌ Taking a 5-10-year-old news item on a fast-changing topic.
- ❌ Citing one author as "independent confirmation" in several different publications — that is one voice.
- ❌ Marking a source "total 12+" without recounting — recount explicitly.
- ❌ Paraphrasing quotes in `sources/NN.md` — verbatim only.
- ❌ Compressing all sources into one file — you lose search, reuse, and the link from the report.
- ❌ Setting `confidence: high` in `claims.csv` without a primary source — violates the primary-first rule, even if formally there are 3+ sources of different types.
- ❌ Leaving a `claims.csv` row without a status after the first pass — run the gap wave (Phase 4.5), at most 2 rounds, then honestly `data-insufficient`.
