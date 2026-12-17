# Crunchbase Basic API

## Overview

- **Endpoint base:** `https://api.crunchbase.com/api/v4/`
- **Auth:** API key (`user_key` query parameter or `X-cb-user-key` header — both confirmed by the official docs data.crunchbase.com/docs/using-the-api)
- **Free tier:** No self-serve free purchase/trial found as of 2026-08-17. The official docs directly send you to "Contact us to explore API pricing" — the Full API is only under an Enterprise/Applications license, custom price. A "Crunchbase Basic" plan limited to a subset of "Basic APIs" is mentioned — its price is not published anywhere
- **Paid:** not confirmed as of 2026-08-17. Neither "$99/mo Basic" (our old figure) nor "$49/mo" (from external reconnaissance) appeared on the official pages about.crunchbase.com/products/data-licensing and data.crunchbase.com/docs/using-the-api — both send you to a sales conversation with no figures. Both numbers most likely refer to the **Crunchbase Pro** subscription (a web search/export platform) — a different product, not the Data API
- **Docs:** https://data.crunchbase.com/docs/getting-started
- **Coverage:** Startup data — funding rounds, founders, acquisitions, valuations
- **Verified:** 2026-08-17

## What it returns

JSON with organization data, funding events, people, news.

## Auth setup

1. https://about.crunchbase.com/products/data-licensing → "Contact us" (self-serve not found as of 2026-08-17; `www.crunchbase.com/api` from the old version of this file now blocks a direct curl request — 403)
2. `export CRUNCHBASE_API_KEY="..."`

## Query patterns

### Organization details

```
GET /entities/organizations/{uuid}?field_ids=name,short_description,founded_on,total_funding_amount&user_key={key}
```

### Search organizations

```
POST /searches/organizations
Body: {
  "query": [{"type": "predicate", "field_id": "industries", "operator_id": "includes", "values": ["fintech"]}],
  "field_ids": ["name", "short_description", "total_funding_amount"],
  "limit": 50
}
```

### Funding rounds

```
GET /entities/funding_rounds/{uuid}
```

## Example queries for deepdive

**Phase 4 — competitive landscape:**

```
POST /searches/organizations
{
  "query": [
    {"type": "predicate", "field_id": "industries", "operator_id": "includes", "values": ["prediction markets"]},
    {"type": "predicate", "field_id": "founded_on", "operator_id": "gte", "values": ["2018-01-01"]}
  ],
  "field_ids": ["name", "total_funding_amount", "investor_identifiers", "founded_on"],
  "limit": 50
}
```

## Limitations

- **Paid** for serious use, price on request from sales (custom, not published)
- A free trial is not mentioned in the current public docs (not confirmed as of 2026-08-17, it was in the old version of this file)
- Data quality is better for US/EU startups, weaker for Asia

## Combine with

- **OpenCorporates** — for company registry data (⚠️ no longer free — paid since 2026, from £2250/year, or a grant application for journalists/NGOs; see `opencorporates.md`)
- **PitchBook** — alternative (paid, comprehensive)
- **AngelList/Wellfound** — for startup jobs

## Fallback

- HTML scrape Crunchbase profiles
- Latka SaaS revenue database
- Company's own about page + LinkedIn
