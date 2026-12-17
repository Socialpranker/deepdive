# USPTO Open Data Portal (ODP)

## Overview

- **Endpoint base:** `https://api.uspto.gov/api/v1/`
- **Auth:** API key (`X-API-KEY` header) — requires a registered USPTO.gov account with a linked and verified ID.me account (identity verification, not just email registration)
- **Free tier:** free, but with weekly quotas (see Rate limit) and a noticeable onboarding barrier because of ID.me
- **Rate limit:** burst = 1 (no parallel requests per key), rate 4–15 req/sec depending on the call type; separately, weekly quotas: 5,000,000 calls/week across all metadata-retrieval APIs combined, 1,200,000 calls/week on the Patent File Wrapper Documents API, 20 downloads/year per file via the Bulk Datasets Downloads API (except XML, where the limit is higher), no more than 5 files per 10 sec from one IP. The quota resets on Sunday at midnight UTC
- **Docs:** https://data.uspto.gov/apis/getting-started , https://data.uspto.gov/apis/api-rate-limits , https://data.uspto.gov/apis/api-syntax-examples
- **Status page:** no separate status page found; see https://data.uspto.gov/support (FAQ/support)
- **Verified:** 2026-08-17

⚠️ External reconnaissance before this research assumed a limit of "45 req/min" — this was not confirmed. The real limit model is different: burst=1 + per-endpoint rate 4–15 req/sec + separate weekly quotas on three API categories (see above). Do not use the 45 req/min figure.

Live check 2026-08-17: `curl https://api.uspto.gov/api/v1/patent/applications/search?q=Utility` without a key → `HTTP 401` (the endpoint is alive, requires auth).

## What it returns

JSON. Patent applications and Patent File Wrapper data — application metadata, continuity data, transactions, patent term adjustment, foreign priority, assignments, documents (PDF/XML/DOC), as well as Bulk Datasets, PTAB Trials/Appeals/Interferences, Office Action texts and citations.

```json
{
  "patentFileWrapperDataBag": [
    {
      "applicationNumberText": "16123456",
      "applicationMetaData": {
        "inventionTitle": "Example Title",
        "filingDate": "2021-05-01",
        "applicationTypeLabelName": "Utility",
        "applicationStatusDescriptionText": "Patented Case"
      }
    }
  ]
}
```

## When to use

- Search and metadata of US patent applications (including pre-grant publications) by title, filing date, status, applicant
- Continuity data — links between parent/child applications
- Office Action texts and citations (grounds for rejection, cited prior art)
- PTAB proceedings (trials, appeals, interferences)
- Bulk download of Patent File Wrapper documents (PDF/XML/Word)

## When not to use

- A quick one-off lookup without readiness to go through USPTO.gov registration + ID.me verification (a process of at least several minutes, for non-US users a video call with ID.me)
- Full-text search over granted patents with claims/description text as the main task — Google Patents / Espacenet suit this better (see Combine with), ODP focuses on the file wrapper and metadata
- When you are not ready to partly disclose your identity through ID.me — for an organization this can be a blocker

## Auth setup

1. Create a USPTO.gov account: https://account.uspto.gov (email + confirmation by code, the code expires in 48 hours)
2. Create an ID.me account and pass identity verification (self-service or a live video call; for users outside the US a video call + documents in English are mandatory)
3. Link the USPTO.gov and ID.me accounts through "Manage API Key" in ODP, get the API key
4. In env: `export USPTO_ODP_API_KEY="..."`
5. The key does not expire if used at least once a year; after 90 days of non-use it is deleted automatically

Request: `-H 'X-API-KEY: <USPTO_ODP_API_KEY>'`

## Query patterns

### Simplified search (GET, query string)

```
GET /api/v1/patent/applications/search?q=Utility
GET /api/v1/patent/applications/search?q=applicationMetaData.inventionTitle:Apple*%20AND%20applicationMetaData.filingDate:[2021-01-01%20TO%202022-12-01]&offset=0&limit=25
```

### Advanced search (POST, JSON body, powered by OpenSearch)

```
POST /api/v1/patent/applications/search
{
  "q": "Nanobody",
  "filters": [
    {"name": "applicationMetaData.applicationTypeLabelName", "value": ["Utility"]}
  ],
  "rangeFilters": [
    {"field": "applicationMetaData.filingDate", "valueFrom": "2022-01-01", "valueTo": "2023-12-31"}
  ],
  "pagination": {"offset": 0, "limit": 25},
  "sort": [{"field": "applicationMetaData.filingDate", "order": "Desc"}]
}
```

### Documents for a given application

```
GET /api/v1/patent/applications/{applicationNumber}/documents
GET /api/v1/download/applications/{applicationNumber}/{documentId}.pdf
```

## Example queries

Real, officially documented (not checked live with a key — an API key is needed):

```
GET https://api.uspto.gov/api/v1/patent/applications/search?q=applicationMetaData.inventionTitle:Apple*%20AND%20applicationMetaData.filingDate:[2021-01-01%20TO%202022-12-01]&offset=0&limit=25
```

Live without a key confirms that the endpoint responds (401, not 404/timeout):

```
curl "https://api.uspto.gov/api/v1/patent/applications/search?q=Utility"
→ HTTP 401
```

## Limitations

- US applications/patents only (USPTO), no international coverage (use EPO/WIPO for that)
- Onboarding is heavy: ID.me verification is not just "get a key" but a full identity check
- Bulk document downloads are strictly quota-limited (20/year per file) — for large volumes use the Bulk Datasets Downloads API separately, not the Documents API
- Large files (>100 MB) are streamed with a delay of up to 60 sec, files >250 MB sometimes time out even after 10 minutes
- The API key is tied to one account, cannot be shared, parallel requests with one key are blocked

## Combine with

- **EPO OPS** (`epo_ops.md`) — for European equivalents and patent family
- **EPO Linked Open Data** (`epo_lod.md`) — for SPARQL queries over links between European patents
- **Google Patents / Espacenet** (via WebFetch) — for full-text search of claims/description in granted patents, if the ODP file-wrapper focus does not fit

## Fallback if API down or rate-limited

1. Wait for `Retry-After`/until the weekly quota resets (reset is Sunday 00:00 UTC)
2. Data without a key: https://data.uspto.gov offers direct download of bulk data products without an API key (slower, no programmatic search)
3. ⚠️ **PatentsView (`search.patentsview.org`) is dead** — the domain does not resolve (DNS failure, checked 2026-08-17), not just 410. PatentsView officially closed on 20 March 2026 and migrated its data to USPTO ODP bulk datasets. Do not try to use PatentsView as a fallback or alternative — it is the same ODP, only under the old URL.
4. WebFetch on https://ppubs.uspto.gov/pubwebapp/ (Patent Public Search UI) as a last resort for manual search
