# Private companies & startups

Sources for private companies, startups, funding data. Private companies have no SEC filings — you have to work with indirect signals + specialized vendors.

## Tier 1 — Full entries

### Crunchbase

**URL:** https://www.crunchbase.com/
**Type:** Vendor
**Access:** PARTIAL (profile basics free, deep data paywalled)

**What's inside:**
- Company profiles (founders, founded date, location, brief)
- Funding rounds (date, amount, lead investor, valuation if disclosed)
- Acquisitions
- People profiles (founders, executives)
- Investor profiles

**When to use:**
- Profile-card block for startup landscape
- Funding history claims
- Investor portfolio analysis
- Acquisition history

**How to use:**
- Company URL: `crunchbase.com/organization/<slug>`
- Investor URL: `crunchbase.com/organization/<vc-slug>/recent_investments`
- Search pattern: `<company> crunchbase`
- Partial data visible without account

**Data quality:**
- Credibility: B (vendor, depends on submissions)
- Coverage bias toward English-speaking, recent
- Funding amounts often estimated

**Limitations:**
- Many fields paywalled
- Self-reported by companies (over-claim possible)
- Older data may be stale
- Misses non-VC-funded businesses

**Combine with:**
- LinkedIn (company size, hiring)
- TechCrunch (funding announcements with detail)
- Company website (verify claims)

**Fallback if blocked:**
- TechCrunch / VentureBeat for funding announcements
- AngelList for startup basic info
- SEC EDGAR S-1 if pre-IPO

---

### Wellfound (AngelList Talent)

**URL:** https://wellfound.com/ (formerly AngelList)
**Type:** Vendor
**Access:** PARTIAL — the homepage and the `/jobs` listing return HTTP 200 (a marketing shell), but `/company/<slug>` returns HTTP 403 "Security Check" (Cloudflare bot-challenge, header `cf-mitigated: challenge`). On `/jobs` the real vacancies are loaded by a client-side GraphQL request behind the same Cloudflare Turnstile — `apolloState` is empty in the source HTML, there is no data without passing the JS challenge.

**What's inside:**
- Startup company pages (mostly tech)
- Job postings (hiring signal!)
- Founders/team
- Some funding info

**When to use:**
- Startup tech landscape
- Hiring signal (what skills companies need)
- Early-stage startup discovery

**How to use:**
- Company: `wellfound.com/company/<slug>`
- Jobs: `wellfound.com/jobs`
- Search pattern: `<company> angellist OR wellfound`

**Data quality:**
- Credibility: B
- Tech-startup focus

**Limitations:**
- The main data (company pages, the real list of vacancies) is closed by the Cloudflare bot-challenge — programmatic access without passing the JS challenge gets only the marketing shell or 403
- There is no official public API; on the web there are only unofficial scraper services (Apify and the like), their ToS status and reliability were not checked
- Even with manual browser access the coverage is skewed toward tech startups

**Combine with:**
- LinkedIn for broader hiring
- Crunchbase for funding

**Fallback if blocked:**
- Y Combinator's own job board `workatastartup.com/jobs` — checked with a live request 2026-08-17, HTTP 200, real vacancy listings (no challenge). Covers only the YC portfolio (narrower than all of Wellfound), but closes the same use case — hiring signal for early-stage startups
- For funding/company basics — Crunchbase (see above) or SEC EDGAR for pre-IPO

**Verified:** 2026-08-17

---

### Latka SaaS Database

**URL:** https://getlatka.com/saas-companies
**Type:** Vendor (founded by Nathan Latka)
**Access:** OPEN (self-reported)

**What's inside:**
- 4000+ SaaS companies with self-reported MRR, ARR, churn, CAC
- Founder interviews (long-form)
- Growth journey data

**When to use:**
- SaaS benchmark research
- Specific SaaS company revenue (if self-reported)
- Unit economics comparison

**How to use:**
- Browse `getlatka.com/saas-companies`
- Founder interviews on Latka's site
- Search pattern: `<company> latka saas`

**Data quality:**
- Credibility: C (self-reported, no verification)
- BUT: useful as starting point + reality check

**Limitations:**
- Only companies that opted in
- Self-reported numbers may be inflated
- Cross-check critical claims

---

### Indie Hackers

**URL:** https://www.indiehackers.com/products
**Type:** Community
**Access:** OPEN

**What's inside:**
- Indie founder products + self-reported revenue
- Founder interviews and milestones
- Community Q&A

**When to use:**
- Indie/small business landscape
- Bootstrap success stories
- Niche tools landscape

**How to use:**
- Product pages: `indiehackers.com/product/<slug>`
- Interviews: `indiehackers.com/interviews`

**Data quality:**
- Credibility: C (self-reported but transparent)
- Authenticity: high (small community, founders honest)

---

## Tier 2 — Brief entries

### PitchBook
**URL:** pitchbook.com — **PAYWALL** (but summaries often appear in press releases). Workaround: search `<topic> pitchbook` for articles citing it.

### CB Insights Research
**URL:** cbinsights.com/research — **PARTIAL** (research reports free, full data paywall). Annual State of Venture report — OPEN.

### Tracxn
**URL:** tracxn.com — **PARTIAL** (basic profiles free). Sector taxonomies.

### Y Combinator Companies
**URL:** ycombinator.com/companies — **OPEN**. YC portfolio with funding, status. `<YC batch>` filter available.

### Sifted (European startups)
**URL:** sifted.eu — **OPEN** articles. European startup ecosystem coverage.

### TechCrunch (funding announcements)
**URL:** techcrunch.com/category/startups — **OPEN**. Major funding rounds announced here first. Search: `<company> techcrunch funding`.

### Failory (failed startups)
**URL:** failory.com/failed-startups — **OPEN**. Database of startup failures with reasons. Useful for pre-mortem block.

### StartupBlink
**URL:** startupblink.com — **OPEN**. Global startup ecosystem rankings by city/country.

---

## Local / Regional registries (for private companies)

A big advantage — many countries require private companies to publish their accounts.

### EU registries
- **UK Companies House** (see companies_public.md) — uniquely requires private filings — OPEN
- **Germany Bundesanzeiger** (see companies_public.md) — OPEN
- **France BODACC** — `bodacc.fr` — OPEN, business announcements
- **Italy Registro Imprese** — `registroimprese.it` — PARTIAL
- **Spain Registro Mercantil** — `rmc.es` — PARTIAL

### Russia / CIS
- **EGRUL** — `egrul.nalog.ru` — OPEN, basic registry
- **SPARK-Interfax** — `spark-interfax.ru` — PARTIAL (deep data paywall)
- **Kontur.Focus** — `focus.kontur.ru` — PARTIAL
- **Rusprofile** — `rusprofile.ru` — OPEN partial

### Asia
- **Japan Corporate Number** — `houjin-bangou.nta.go.jp` — OPEN
- **Singapore ACRA** — `acra.gov.sg/data-services` — OPEN
- **India MCA21** — `mca.gov.in` — PARTIAL
- **HK Companies Registry** — `cr.gov.hk` — PARTIAL

### Americas
- **Brazil Receita Federal** (CNPJ) — `solucoes.receita.fazenda.gov.br` — OPEN basic
- **Mexico** — varies by state

---

## VC funds and investors

### Y Combinator Top Companies
**URL:** `ycombinator.com/topcompanies` — OPEN. Top YC alumni companies.

### National Venture Capital Association
**URL:** `nvca.org/research` — OPEN annual reports.

### Invest Europe (EU VC)
**URL:** `investeurope.eu` — OPEN reports.

### Pitchbook NVCA Venture Monitor (US quarterly VC report)
**URL:** Search `<quarter> NVCA Venture Monitor` — OPEN PDF released quarterly.

---

## Self-reported revenue / SaaS databases

### Microconf
**URL:** microconf.com/state-of-independent-saas — annual state of independent SaaS — OPEN

### OpenView SaaS Benchmarks
**URL:** openviewpartners.com/blog — OPEN. Annual SaaS benchmarks report.

### Bessemer State of the Cloud
**URL:** bvp.com/insights/state-of-the-cloud-<year> — OPEN annual.

---

## Quick reference

| What we look for | Source |
|---|---|
| Startup funding history | Crunchbase + TechCrunch |
| UK private company financials | Companies House |
| EU private company financials | National registry |
| SaaS self-reported numbers | Latka + Indie Hackers + OpenView benchmarks |
| Hiring signal | LinkedIn + Wellfound |
| Reasons for failed startups | Failory |
| YC portfolio | YC companies page |
| EU startup ecosystem | Sifted + Invest Europe |
| Global startup ecosystem ranking | StartupBlink |
| Specific founder | LinkedIn + Crunchbase person + Latka/Indie Hackers interview |

## Combining patterns

**Startup due diligence (no SEC equivalent):**
Crunchbase (funding) + LinkedIn (hiring/team) + TechCrunch (announcements) + national registry (if EU) + founder interviews (Latka/IndieHackers if SaaS)

**Startup landscape:**
Crunchbase + CB Insights research + Sifted (if EU) + StartupBlink (ecosystem) + Failory (death rate context)

**SaaS benchmarks:**
OpenView + Bessemer State of the Cloud + Latka self-reports + Microconf

## What CANNOT be found about private companies

Acknowledge the limits honestly:
- Exact revenue for most private companies (estimates only)
- Profit margins (not published)
- Customer concentration
- Internal financials (cost structure)
- Real cap table (if not leaked)

For these — `access: closed` in sources, acknowledge in `gaps`.
