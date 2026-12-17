# Grants.gov Search2 API

## Overview

- **Endpoint base:** `https://api.grants.gov/v1/api/`
- **Auth:** None for `search2` and `fetchOpportunity`. Separate endpoints (submission, applicant-only) require an API key via a Help Desk ticket — not relevant to search
- **Free tier:** Unlimited, no registration
- **Rate limit:** Not documented for `search2`/`fetchOpportunity` (10 requests in a row without a pause during the check passed with no 429). **Do not confuse** with the separate, newer beta API `api.simpler.grants.gov` — it officially declares 60 req/min / 10 000 req/day per key, but that is a different service with different auth (`X-API-Key`), not search2
- **Docs:** https://grants.gov/api/api-guide, https://grants.gov/api/common/search2
- **Status page:** There is no dedicated status page. Announcements of planned work — https://grants-gov.blogspot.com
- **Coverage:** Current/future US federal funding opportunities (posted, forecasted) + closed/archived. Archived status is confirmed going back at least to 2004 (72 887 hits for an empty query with the archived filter, the oldest found — 2004)
- **Verified:** 2026-08-17

## What it returns

JSON with a list of funding opportunities (not awarded grants — these are competitions/announcements).

```json
{
  "errorcode": 0,
  "msg": "Webservice Succeeds",
  "data": {
    "hitCount": 67,
    "oppHits": [{
      "id": "103313",
      "number": "NOAA-OAR-CPO-2012-2003041",
      "title": "Climate Program Office for FY 2012",
      "agencyCode": "DOC",
      "agency": "Department of Commerce",
      "openDate": "07/06/2011",
      "closeDate": "",
      "oppStatus": "posted",
      "docType": "synopsis",
      "cfdaList": ["11.431"]
    }]
  }
}
```

## When to use

- Find open/upcoming competitions for US federal grants by topic, agency, eligibility
- Monitor new funding opportunities for a specific organization/field
- Check the status of a specific opportunity number
- Unlike NSF Awards / NIH RePORTER — these are **future opportunities**, not a history of money awarded

## When not to use

- You need grants already awarded (who received them, how much) — Grants.gov does NOT provide this, use `grants/nsf_awards.md` or `grants/nih_reporter.md`
- You need high throughput with a guaranteed SLA/limits — consider the beta `api.simpler.grants.gov` with a key (in development as of 2026-08-17, the schema may change)
- EU/non-US grants — not covered, see `grants/cordis.md`

## Auth setup

Not needed for `search2`. No key is required, no env var is needed.

## Query patterns

### Keyword search (POST)

```
POST /v1/api/search2
Content-Type: application/json

{"keyword": "climate", "rows": 25}
```

### Filter by competition status

```json
{"keyword": "", "oppStatuses": "forecasted|posted", "rows": 25}
```

### Filter by agency and funding category

```json
{"keyword": "research", "agencies": "NSF", "fundingCategories": "ST", "rows": 25}
```

### Pagination

```json
{"keyword": "climate", "rows": 25, "startRecordNum": 25}
```

### Get a specific opportunity (fetchOpportunity)

```
POST /v1/api/fetchOpportunity
{"opportunityId": "103313"}
```

## Example queries

**Checked 2026-08-17, response 200, hitCount 67:**

```
POST https://api.grants.gov/v1/api/search2
{"keyword": "climate", "rows": 2}
```

**Checked 2026-08-17, response 200, hitCount 72887 (archived filter without keyword):**

```
POST https://api.grants.gov/v1/api/search2
{"keyword": "", "oppStatuses": "archived", "rows": 3, "sortBy": "openDate|asc"}
```

## Limitations

- US federal opportunities only — does not cover state/local/private grants
- Provides competition announcements, NOT data on awarded grants — that requires NSF/NIH-specific APIs
- There is no official rate limit — risk of unexpected throttling under aggressive use; for a serious production integration Grants.gov recommends a separate key-based gateway
- In places the response schema resembles a legacy SOAP wrapper in JSON (`errorcode`/`msg`/`token`) — not a clean REST design

## Combine with

- **NSF Awards API** (`grants/nsf_awards.md`) — after a competition has closed and grants are awarded, look for them here
- **NIH RePORTER** (`grants/nih_reporter.md`) — the same for NIH funding opportunities → awarded grants
- **CORDIS** (`grants/cordis.md`) — the EU equivalent for tracking down already funded projects after a competition
- **SEC EDGAR** (`financial/sec_edgar.md`) — if the grant recipient is a public company, for financial context

## Fallback if API down or rate-limited

1. Retry with a pause — no public Retry-After found, wait manually
2. HTML search via https://grants.gov/search-grants (the same dataset as the UI)
3. RSS/email alerts via https://grants.gov (subscription to specific categories — not for the agent, but useful to the user)
