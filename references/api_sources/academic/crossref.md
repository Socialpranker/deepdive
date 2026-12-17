# CrossRef API

## Overview

- **Endpoint base:** `https://api.crossref.org`
- **Auth:** None (mailto param recommended for politeness pool)
- **Free tier:** Unlimited
- **Rate limit:** ~50 req/sec sustained (politely)
- **Docs:** https://api.crossref.org/swagger-ui/index.html
- **Coverage:** 130M+ DOIs across journals, books, conferences

## What it returns

JSON with metadata by DOI — bibliographic data, references, funders, licenses.

```json
{
  "DOI": "10.1234/example",
  "title": ["Paper title"],
  "author": [{"given": "John", "family": "Doe", "ORCID": "..."}],
  "container-title": ["Journal Name"],
  "published-print": {"date-parts": [[2024, 3, 15]]},
  "is-referenced-by-count": 42,
  "reference": [{"DOI": "10.1234/ref1"}, ...],
  "URL": "https://doi.org/10.1234/example"
}
```

## When to use

- **DOI resolution** — single source of truth for DOI → metadata
- Citation validation — check that the paper actually exists
- Reference parsing — get the references from an article
- Funding analysis — find papers funded by a specific grant/agency

## When not to use

- Search by topic — Semantic Scholar is better for search UX
- Full texts — CrossRef has only metadata
- Abstracts — not always available through CrossRef

## Auth setup

Not needed. Politeness:

```
GET /works/{DOI}?mailto=your@email.com
```

## Query patterns

### Get work by DOI

```
GET /works/10.1234/example
```

### Search

```
GET /works?query={query}&rows=20
```

### Filter

```
GET /works?query={query}&filter=from-pub-date:2020,until-pub-date:2024,type:journal-article&rows=20
```

### Get journal info

```
GET /journals/{ISSN}
```

### Funding lookup

```
GET /works?filter=funder:10.13039/100000001&rows=20
# (NSF funder ID)
```

## Example queries for deepdive

**Phase 4 — validate DOI from source:**

```
GET /works/10.1093/pq/pqz044
# Returns metadata, check title matches what source claimed
```

**Phase 4 — get references list:**

```
GET /works/10.1093/pq/pqz044?select=reference
```

**Phase 4 — find papers funded by specific source:**

```
GET /works?filter=funder:10.13039/501100000780&rows=100&select=title,author,published-print,DOI
# ID 501100000780 = EU Commission
```

## Useful filters

- `from-pub-date:2020`
- `until-pub-date:2024`
- `type:journal-article` (or `book-chapter`, `proceedings-article`)
- `has-funder:true`
- `has-references:true`
- `has-orcid:true`
- `from-deposit-date:2024-01-01` (recently added to CrossRef)

## Limitations

- Metadata only — no full text
- Abstracts inconsistent — depends on publisher
- Coverage is weaker in social sciences vs STEM

## Combine with

- **Semantic Scholar** — for abstracts + concepts
- **OpenAlex** — for the citation graph
- **Unpaywall** — for open access PDF URLs

## Fallback if API down or rate-limited

1. DOI resolution through the doi.org redirect
2. OpenAlex `/works/doi:{doi}`
3. Direct WebFetch DOI URL

## Notes

- CrossRef — the standard source of truth for DOIs
- Ideal for validating existing references
- Does not cover arXiv preprints (a preprint has no DOI without a journal publication)
- Used as a backbone for other APIs (Semantic Scholar, OpenAlex enrich CrossRef data)
