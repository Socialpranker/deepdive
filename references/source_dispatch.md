# Source Dispatch — how to choose channels and sources for a sub-question

## Contents

- Principles
- Matrix: typical sub-question → channels
- Registry-first: numbers are not fetched from the web
- Registry — verified addresses per signal
- Where objects are listed
- Discovery patterns — when the catalog is not enough
- Decomposition recipes — typical topic decompositions
- When to go into repositories explicitly
- Output: the search map in plan.md §12
- Prior when choosing a channel beyond the mandatory minimum
- Anti-patterns

**When used:** in Phase 3, before the gate, so that the user approves what will be searched and where. Run **each row of `plan.md` section 9** (hypothesis or area, a "sub-question" below) through this file and write the decision into the search map, section 12. Rows graded `none` are not searched.

**What it does:** turns a sub-question ("what is the market share of X in the EU") into an **ordered list of channels and concrete sources**: primary → secondary → fallback. Without it Claude guesses "where to get the data" from scratch every time.

---

## Principles

1. **The source is chosen per sub-question, not per topic as a whole.** The topic "vertical farming market in EU" decomposes into 5-8 sub-questions, and each gets its own dispatch.
2. **Every sub-question → at least 2 channels of different types** (the triangulation requirement from Phase 5). A single channel is already a flag for the adversarial pass.
3. **Primary = expected to be the strongest by credibility/recency.** Secondary = independent check. Fallback = if primary is unavailable.
4. **Open APIs > HTML scraping.** If `api_sources/` has an API for the sub-question, it is primary. HTML only when there is no API.
5. **Awesome-lists and repositories are discovery, not a finite catalog.** Use them when your catalog does not cover the topic (see the "Discovery patterns" section below).

---

## Matrix: typical sub-question → channels

Signals in the sub-question → primary/secondary/fallback channels. Channels come from `channels.md`, concrete APIs from `api_sources/`, stats from `stat_sources/`.

| Signal in the sub-question | Primary channel | Secondary | Fallback |
|---|---|---|---|
| "market size of X", "market size" | `industry-reports` (Statista alt, IBISWorld free, McKinsey/BCG/Bain public reports) | `data-statistical-gov` (FRED, World Bank, Eurostat industry codes) | `web-general` + `competitive-signals` (top players' annual reports) |
| "trend of X over time", "time series" | `api-direct` (FRED, World Bank, OECD, Eurostat) | `data-statistical-gov` (national statistics sites) | `news-current` (GDELT for a qualitative chronology) |
| "is X true scientifically" | `academic` (OpenAlex, Semantic Scholar) + `preprint-servers` (arXiv, bioRxiv, medRxiv, SSRN) | Cochrane reviews + Crossref for citations | `web-general` for popular science |
| "who are the players in the X space" | `competitive-signals` (Crunchbase, OpenCorporates, Companies House) | `code-github` (for tech) + `industry-reports` | `forum-discussion` (Reddit, HN — community knowledge about the players) |
| "which apps do X, what users praise and complain about" | `product-analytics` (App Store and Google Play search, app pages) | `forum-discussion` (Reddit, Product Hunt) | `web-general` (reviews, developers' sites) |
| "X in country Y" | `data-statistical-gov` of country Y (national statistics office, central bank) | `api-direct` (World Bank, IMF, OECD by country code) | `news-current` + local press |
| "how X works technically" | `code-github` (reference implementations) + `academic` (foundational papers) | `forum-discussion` (Stack Exchange, technical blogs) | `web-general` (official product docs) |
| "which approach, library or tool fits task X" | `code-github` (docs, open issues and releases of each candidate) | `forum-discussion` + `expert-individual` (teams that run it or have left it) | `web-general` (comparison posts, vendor pages) |
| "recent changes in X", "recent" | `news-current` (NewsAPI, GDELT, Currents) + `industry-reports` | `forum-discussion` (Reddit, HN — discussions of the news) | `api-direct` regulatory feeds |
| "regulation of X in jurisdiction Y" | `regulatory-legal` (regulator of country Y, EUR-Lex for EU, CFR for US) | `news-current` (legal press, Law360, Reuters Legal) | `academic` (legal scholarship) |
| "performance of X", "benchmark" | `code-github` (paperswithcode, lmarena, leaderboards) + `academic` | `forum-discussion` (HN threads, Reddit r/MachineLearning, ML twitter) | `news-current` |
| "sentiment / public opinion" | `forum-discussion` (Reddit, HN Algolia, Twitter API) | `news-current` + `competitive-signals` (reviews aggregators) | Survey data via `data-statistical-gov` (Pew, Eurobarometer) |
| "adoption / usage data" | `product-analytics` (SimilarWeb, App Annie, Sensor Tower public data) | `code-github` (for open source — stars/downloads via PyPI/npm stats) | `industry-reports` |
| "price / cost of X", pricing | official sites + `web-general` | `competitive-signals` (price comparison sites) | `forum-discussion` (reddit threads about pricing) |
| "crypto/DeFi project X" | `crypto-analytics` (DefiLlama, Etherscan, Dune) + `api-direct` (CoinGecko) | `code-github` (project repo + audits) | `forum-discussion` (Crypto Twitter, r/cryptocurrency, governance forums) |
| "health/clinical X" | `api-direct` (PubMed, ClinicalTrials.gov, EMA: `api_sources/domain_specific/`) | `academic` (Cochrane, OpenAlex) | `news-current` (medical press, STAT, Endpoints) |
| «environmental / climate X» | `data-statistical-gov` (NASA, NOAA, ESA, Copernicus, IEA) | `academic` (Nature, Science) + `api-direct` (OpenWeather) | `news-current` (climate journalism) |
| «job market / hiring X» | `data-statistical-gov` (BLS, Eurostat labor) | `competitive-signals` (LinkedIn — HTML, Glassdoor) | `industry-reports` (HR firms — Korn Ferry, Mercer) |
| «philosophical / qualitative / framework» | `academic` + `web-general` (long-form essays — substack, blogs, books online) | `forum-discussion` (LessWrong, Marginal Revolution, philosopher's stone) | own community archives |

**A second search engine as a separate axis.** If the env has `BRAVE_SEARCH_API_KEY` / `TAVILY_API_KEY` / `EXA_API_KEY` / `FIRECRAWL_API_KEY` (see `capability_discovery.md`), add a `search-engine-2` axis regardless of the matrix row, via `scripts/search_query.py --engine auto --qclass <qclass of the sub-question> --query "..."`, in addition to `web-general`/the harness WebSearch. This does not replace Primary/Secondary from the matrix; it is an additional independent search trajectory. The overlap with WebSearch is written to `plan.md` §15 as `overlap_rate`.

**Which engine `--engine auto` takes:** the first one with a key, in the order for the `qclass` (`ENGINE_ROUTES` in `search_query.py`). Scientific and conceptual classes start with exa, fresh ones (`recent-change`, `sentiment`, `crypto`) with tavily → brave, factual ones with tavily → exa. The choice is printed to stderr; write it into §12. For sources from this axis set `search-engine-2/<engine>` as the channel in `discovery_path` (printed in the same place): swarm post-processing uses it to count each engine's yield, and once there are statistics for a class, `auto` picks the engine by priors, not by the table.

**If a sub-question matches no row**, act by default: `web-general` + `academic` + `news-current` at minimum. And **immediately record in plan.md section 12 that the dispatch was ad-hoc**; this is a signal for Phase 6 (adversarial) that coverage may have been weak.

---

## Registry-first: numbers are not fetched from the web

**Rule.** The sub-question is quantitative (the answer is a number: size, share, price, rate, term)
⇒ the **primary channel must be `api-direct` or `data-statistical-gov`**, that is,
a registry, dataset or official reporting. A web article with a figure cannot be the root of a number; it is
a pointer to the root.

Two rows of the matrix above lead elsewhere. "Market size of X" names `industry-reports`: for a
number the registry is searched first and the industry report comes second. "Price / cost of X"
names official sites: a product's list price exists only on the seller's own page, so that page is
its registry (`origin_kind: registry`, `data_as_of` the day it was read); tariffs and market
averages follow the rule.

**Why.** It is cheaper not to produce garbage at the input than to filter it at the output. Web search
returns the SEO top, and the figures there live their own life: market-sizing from firms that sell
reports; "74% of companies..." from a 2011 slide deck whose original source is dead;
a vendor benchmark retold by four publications. Neither `recency` nor `bias` catches them:
a fresh reprint gets honest scores on both scales.

**How to execute:**

1. Mark each sub-question: quantitative / qualitative.
2. For a quantitative one, check coverage in `stat_sources/INDEX.md` and
   `api_sources/INDEX.md` BEFORE assigning channels. If you found an endpoint, it is primary and the web
   goes to fallback.
3. Write the concrete endpoint into `plan.md` §12 (not "FRED" but the series), so the sub-agent
   does not look for it again.
4. If there is no coverage, say so: "metric M is not covered by a registry, taking from secondary sources,
   `origin_kind: secondary`". This is an honest result; it must be visible, not
   masked by a confident figure.

**Checked mechanically.** A number that reaches the conclusions from a web source when
a covering endpoint exists is a discipline defect, not a matter of taste:
`scripts/check_number_provenance.py` flags the source by `origin_kind`/`chain_len`, and the
fail-closed rule will not let such a number into `memo.md`.

**Anti-pattern:** take a figure from an article, then "confirm" it with three other
articles. That is not triangulation but a print run of one root; the `≥2 roots` rule and the
circulation detector catch exactly this case.

---

## Registry — verified addresses per signal

`references/registry/` — 1072 addresses with an access mark (free / key / User-Agent) by signal type: science, regulatory (parliamentary APIs), markets, technology, security, climate_health, society, registries, open_source_releases. If you need a fresh feed or a direct endpoint that is not in `api_sources/`, open ONE file for the topic, not the INDEX. The credibility in the table is a reconnaissance label, not a Phase 5.5 result; the shelf life of the list is months, and a dead address is cured by the usual fallback.

## Where objects are listed

For row `OBJ` of `plan.md` §12, when §3 names `Objects:`. A catalogue holds the things themselves; a web search returns texts about the best known of them. So the list starts from a catalogue, and articles only add to it.

`found_objects.py search` queries four catalogues without a key and writes every result into `found.csv`; everything else goes in with `add`, one `name | url | what it does` per line on stdin.

| Objects | Start with | Then |
|---|---|---|
| phone apps | `search --in appstore --country <the user's market>`, again with `us` | `search --in googleplay`, the same countries |
| libraries, agents, command-line tools | `search --in github`, `search --in npm` | PyPI, crates.io, the extension store of the program they plug into |
| web services | the category page on G2, Capterra, AlternativeTo, Product Hunt | "alternatives to <one you found>" |
| licensed firms (banks, clinics, carriers) | the regulator's register, all of its pages | the member list of the association |
| other companies | the member list of the association, the exhibitor list of the main fair, the YC directory | portfolios of the funds that invest in the field |
| a set the request or a law fixes (`closed-list:` in §3): countries of a region, tools to compare | every member at once, `add --via closed-list` | — |
| laws, standards, programmes | the list on the site of the regulator or the standards body | a handbook or a law firm's overview |
| datasets, models | Hugging Face, Kaggle, data.europa.eu | papers that use them |

Studies and articles are sources, not objects; their pool is `candidates.csv`.

**Queries name the job, not a product.** A catalogue matches the words of a name and a subtitle, not the meaning. So the first queries are the bare job in two to four words, as such a thing would call itself: `save links reminders`, `remind me later links`. Two or three of them in English and as many in the language of the market, each with another verb or another word for the thing. Details of the request (a platform, a format, "AI") come after them, one per query. In the run of 2026-12-23 nearly every query carried such a detail, and the list held 50 direct App Store apps. Thirteen short queries then found 95 more, the two above 38 of them; with "reels" added, `save links reminders` loses the closest app from first place to nowhere in fifty.

A web search takes the person's own phrase: "remind me about posts I saved". A product's name goes into a query only after it has turned up: "alternatives to <name>".

## Discovery patterns — when the catalog is not enough

The `stat_sources/` + `api_sources/` + `registry/` catalog covers the basic domains, but **rare topics** (niche industries, esoteric academic fields, region-specific topics) require searching for *new sources* at runtime. Algorithm:

### 1. GitHub topic search
```
https://github.com/topics/<keyword>
https://github.com/search?q=topic:<keyword>+sort:stars
```
**Why:** to find:
- `awesome-<keyword>` repositories — curated lists of sources
- Open-source datasets on the topic
- Tools/libraries (which means there is an API or ETL pipeline)

**Example:** topic "satellite imagery" → `github.com/topics/satellite-imagery` → `awesome-satellite-imagery-datasets` → 30+ dataset links that are not in our catalog.

### 2. Awesome-lists registry
`references/awesome_lists_registry.md` already contains 25+ curated lists. **First** check it for the topic:
- Tier 1: `public-apis`, `awesome-public-datasets` (universal)
- Tier 2: domain-specific (finance, science, crypto, health)
- Tier 3-4: niche and aggregators

### 3. HuggingFace + Kaggle datasets
```
https://huggingface.co/datasets?search=<topic>
https://www.kaggle.com/datasets?search=<topic>
```
**Why:** ready-made datasets for ML/analysis. They often contain already cleaned data + source metadata.

### 4. PyPI / npm / crates search
```
https://pypi.org/search/?q=<topic>
https://www.npmjs.com/search?q=<topic>
```
**Why:** libraries often:
- Wrap someone else's API → which means there is an API
- Include bundled datasets
- Document where to get the data

**Example:** topic "satellite imagery" → PyPI search `satellite` → `sentinelsat` → Copernicus Open Access Hub API.

### 5. Data portals (government / EU)
- `data.gov` — US federal datasets
- `data.europa.eu` — EU open data portal
- `data.gouv.fr`, `data.gov.uk` and other national portals
- `data.worldbank.org/data-catalog` — the full WB catalog

**Why:** authoritative sources for government statistics, regulatory data, demographics.

### 6. Academic dataset registries
- `datadryad.org` — research datasets
- `zenodo.org` — multi-domain scientific datasets
- `figshare.com` — supplementary data for papers
- `re3data.org` — registry of research data repositories

**Why:** if the topic is academic and you need the raw data behind the papers.

### 7. Industry-specific registries
As needed — sector-specific:
- Healthcare: NIH BioLINCC, GHDx, IHME
- Finance: BIS, IMF datamapper, FSB
- Climate: NASA NEX, NOAA Climate Data Online, IEA datasets
- Crypto: Dune dashboards, Messari, Glassnode (paid)

If the topic is narrow, ask the USER whether they have a hint.

---

## Decomposition recipes — typical topic decompositions

Not every sub-question is visible from the wording. These recipes are **typical breakdowns of large topics**. Compare the matching one with your section 9: a line you have no row for is either a missing row or a deliberate cut. An overview of a field ("how X is used in Y") has no recipe, its rows come from `question_reframing.md` item 5.

### «Market analysis of X»
1. **Size & growth** → industry-reports + gov_macro
2. **Segmentation** → industry-reports + competitive-signals
3. **Top players** → competitive-signals (Crunchbase/OpenCorporates) + code-github if tech
4. **Recent news / events** → news-current (NewsAPI/GDELT last 6mo)
5. **Academic context** → academic on underlying tech/practice
6. **Consumer sentiment** → forum-discussion (Reddit, HN) if consumer-facing
7. **Regulatory landscape** → regulatory-legal per relevant jurisdictions
8. **Forecasts** → industry-reports + osebene mention of which analyst houses cover this (Gartner, IDC, Forrester)

### «Is X true / does X work»
1. **Foundational claim** → academic (peer-reviewed)
2. **Systematic reviews / meta-analyses** → Cochrane, PROSPERO
3. **Counter-evidence / replication failures** → preprint-servers, retraction-watch
4. **Real-world adoption / case studies** → industry-reports, code-github if tool
5. **Critics / sceptics** → academic critiques + forum-discussion (LessWrong, EA forum)
6. **Mechanism / how it would work** → academic + technical blogs

### «How does X work»
1. **Reference paper / original source** → academic
2. **Implementations / code** → code-github (paperswithcode, official repos)
3. **Tutorials & explanations** → web-general (long-form blogs) + forum-discussion
4. **Variations / extensions** → academic + preprint-servers (recent papers cite original)
5. **Limitations / failure modes** → forum-discussion + adversarial paper search
6. **Benchmarks / performance** → code-github (leaderboards) + academic

### «Should I do X» (decision genre)
1. **What does X actually involve** → web-general (vendor docs) + academic if available
2. **Cost / ROI** → industry-reports + forum-discussion (real practitioners)
3. **Risk factors** → academic on failure modes + news-current (recent failures)
4. **Alternatives** → competitive-signals + academic comparisons
5. **Who's done it (case studies)** → industry-reports + competitive-signals
6. **What experts say** → academic + people-focused (specific authorities)
7. **Counter-arguments** → critical sources, forum-discussion (skeptics)

### «Landscape: who's in X space»
1. **Top by market share / revenue** → industry-reports + competitive-signals
2. **Top by funding / valuation** → competitive-signals (Crunchbase)
3. **Top by tech / academic citations** → academic + code-github
4. **Recent entrants** → competitive-signals (Crunchbase recent) + news-current
5. **Dying / exiting** → news-current (acquisitions, shutdowns) + competitive-signals
6. **Open-source ecosystem** → code-github (topics, awesome-lists)
7. **Geographic distribution** → industry-reports + national stat sources per region

### "Validation: is it true that [claim]"
1. **Original source of claim** → find the original source in news/academic/blogs
2. **Primary evidence** → academic + data-statistical-gov
3. **Counter-evidence** → academic critiques + retracted-papers DB
4. **Independent replication** → preprint-servers + academic
5. **Who else makes this claim** → web-general (citation chain)
6. **Who disputes it and why** → forum-discussion + academic adversarial
7. **What it would take to falsify** → reasoning + academic methodology

---

## When to go into repositories explicitly

The `code-github` source via `WebFetch` or the GitHub API (`GITHUB_TOKEN` if present) is primary in these cases:

1. **The topic mentions a technical tool:** "open source", "library", "framework", "protocol", "standard"
2. **"How X works" where X is an algorithm/practice:** there is a high chance of a reference implementation
3. **Dataset search:** `topic:dataset`, `topic:open-data`, `topic:public-data`
4. **Curated list search:** the `awesome-<topic>` repo naming convention
5. **Benchmarks:** `topic:benchmark`, `topic:leaderboard`
6. **Implementations of academic papers:** add `paperswithcode` or look for a repo named after the paper

What to look for in a repository:
- **README** — description, purpose, datasets used, methodology
- **stars + recent commits** — proxy for quality and activity (Phase 5 scoring)
- **issues** — known problems, edge cases, what does not work (optional for adversarial)
- **discussions / wiki** — best practices, FAQ
- **CITATION.cff** or `papers/` — formal references to the work

**Do not go into a repo just because you can.** Only if you expect data or code there that is relevant to the sub-question.

---

## Output: the search map in plan.md §12

One table row per row of section 9:

| ID | What must be found | Where: primary → secondary → fallback | Queries | qclass |
|---|---|---|---|---|
| H1 | production cost per kg of lettuce, vertical farm against greenhouse, same country and year | `academic` (OpenAlex, "controlled environment agriculture") → `industry-reports` → `forum-discussion` (r/verticalfarming) | `vertical farm lettuce production cost per kg greenhouse comparison` · `vertical farm bankruptcy energy cost per kg` | `pricing` |
| Q1 | area or output of vertical farms in the EU, by country and year | `data-statistical-gov` (Eurostat, protected cultivation) → `industry-reports` → `competitive-signals` (annual reports of the growers) | `Eurostat greenhouse protected cultivation area by country` · `vertical farming Europe production tonnes 2025` · `vertical farm closures Europe 2025` | `market-size` |
| Q2 | which permits and subsidies apply to a vertical farm in Germany and Italy | `regulatory-legal` (EUR-Lex, CAP) → `web-general` (the two ministries) → `news-current` | `CAP Verordnung Vertical Farming Förderung` · `agricoltura verticale autorizzazione fuori suolo` · `vertical farm excluded from CAP payments` | `regulation` |

Rules for a row:

- **What must be found is an object, not a topic**: a number with its unit and boundary, a clause, a product with a study, a list. A fetcher that gets "data on costs" returns ten pages about costs.
- **Queries: 2–3 literal strings, as they will be typed**, in the words from the quick look and in the language the evidence is published in (a German ministry in German, an FDA register in English). One of them looks for the opposite result: the closure, the withdrawal, the study that found no effect.
- **Row `OBJ`** (§3 names `Objects:`, not a `closed-list:`): the catalogues and queries from "Where objects are listed", ≥3 queries.
- **Where**: two channels of different types before the fallback; a concrete registry, series or endpoint instead of a bare channel name when there is one.
- Below the table: what Discovery found, and which rows have no strong channel.

### The `qclass` field

Each sub-question gets a `qclass`, the class by which channel-yield statistics
accumulate. It is set together with the dispatch decision and written in §12 next to the channels:

`market-size` · `time-series` · `scientific-claim` · `players` · `country-stat` ·
`how-it-works` · `recent-change` · `regulation` · `benchmark` · `sentiment` ·
`adoption` · `pricing` · `crypto` · `health` · `climate` · `jobs` · `qualitative`

A class corresponds to a matrix row above; "which approach, library or tool fits" takes
`how-it-works`. A sub-question that matches no row
gets `qclass: qualitative` and is marked ad-hoc, as it is now.

Without this map Phase 4 is chaotic searching.

---

## Prior when choosing a channel beyond the mandatory minimum

Primary and Secondary from the matrix above are the mandatory part of coverage. It holds
triangulation (≥2 channels of different types) and is never moved by the prior: ignoring
the matrix in favor of "the channel with the best statistics" is a way to quietly break the independence
of sources.

**When the question of an additional channel comes up** — not of replacing Primary/Secondary:
depth=deep requires broader coverage of the sub-question · a deviation trigger fired
(`unexpected_finding`/`contradiction`, see Phase 4 in `SKILL.md`) and one more
round is needed · the matrix Fallback looks like a weak option for the specific topic.

**How to decide:**

```
python3 scripts/update_priors.py --qclass <qclass of the current sub-question>
```

Prints all known channels of this `qclass`, ranked by posterior mean
(0..1, higher is better — gave more evidence in past runs), without the top-20 cut: the cut
is appropriate there for a general overview, not for a single class, where the sample is small anyway.
Take the channel with the highest value among those not yet used in this sub-question.
An empty output means there is no prior for this `qclass` yet; act by the matrix as usual.

**Do not replace Primary/Secondary with this step.** It decides only about an extra channel
beyond the mandatory minimum. The matrix and the registry-first rule (above) are stronger than any
accumulated statistics: they close a systematic error (the web as a source
of numbers), while the prior merely ranks empirical yield.

**How these statistics appear at all** — `SKILL.md`, section "Post-processing
of a run — collecting Bayesian swarm observations": after Phase 7 each run writes
observations for the channels actually used, and ad-hoc sources found here through Discovery
patterns that became a `root`/`dissent` of a claim are registered as
candidates for promotion to the catalog by the same step.

---

## Anti-patterns

**❌ "Just googling"** — `web-general` as the only channel before the fallback. Where the matrix names it in Primary, it stands next to a named channel or site; otherwise you did not run the topic through dispatch.

**❌ One channel per sub-question** — violates the triangulation requirement of Phase 5. At least 2 channels of different types.

**❌ Ignoring the awesome-lists registry** — it exists so that the catalog is not finite. Always check it if the topic is narrow.

**❌ Going into repositories without a reason** — `code-github` is primary only when the sub-question is about code/a tool/a dataset. Not for "find something on the topic".

**❌ Not recording the dispatch in plan.md** — without the record Phase 6 adversarial cannot check coverage.

**❌ Using paid sources when free ones exist** — if the user has no Statista/Crunchbase/Bloomberg key, do not build the strategy around them. Free first, paid if free is not enough.

**❌ Substituting the prior for Primary/Secondary** — the prior ranks only the extra channel beyond the mandatory minimum (see above). The mandatory part of the matrix is never moved by the prior, otherwise the swarm will learn to go where it is already strong, and the growth points will never be rechecked.
