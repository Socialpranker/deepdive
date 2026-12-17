# Semantic Scholar API

## Overview

- **Endpoint base:** `https://api.semanticscholar.org/graph/v1`
- **Auth:** None required (optional API key for higher rate limits)
- **Free tier:** Unlimited, rate-limited to ~100 req/min unauthenticated
- **With key:** Higher limits (request at https://www.semanticscholar.org/product/api)
- **Docs:** https://api.semanticscholar.org
- **Coverage:** 200M+ papers across all academic disciplines

## What it returns

JSON with paper metadata, abstracts, citations, references, fields of study, embeddings.

```json
{
  "paperId": "...",
  "title": "...",
  "abstract": "...",
  "authors": [{"name": "...", "authorId": "..."}],
  "year": 2024,
  "venue": "...",
  "citationCount": 142,
  "referenceCount": 56,
  "fieldsOfStudy": ["Computer Science", "Economics"],
  "openAccessPdf": {"url": "https://..."}
}
```

## When to use

- **Academic search** — primary tool for scholarly research
- Citation graph — find what cited paper X
- Reference list — find what paper X cites
- Field-of-study filter — find papers only in economics, ML, etc.

## When not to use

- Non-academic topics (news, blogs, products)
- Only preprints without peer review are needed (use arXiv directly)

## Auth setup

Works without a key. If high rate limits are needed:

1. https://www.semanticscholar.org/product/api → request key
2. In env: `export SEMANTIC_SCHOLAR_API_KEY="..."`
3. Header: `x-api-key: {key}`

## Query patterns

### Search papers

```
GET /paper/search?query={query}&limit=20&fields=title,abstract,authors,year,citationCount,openAccessPdf
```

### Paper details by ID

```
GET /paper/{paperId}?fields=title,abstract,authors,citations,references
```

### Get citations of paper

```
GET /paper/{paperId}/citations?fields=title,authors,year,abstract
```

### Get references of paper

```
GET /paper/{paperId}/references?fields=title,authors,year
```

### Author lookup

```
GET /author/search?query={name}&fields=name,affiliations,papers
```

### Batch lookup (up to 500 IDs)

```
POST /paper/batch
{
  "ids": ["paperId1", "paperId2", ...],
  "fields": "title,abstract,authors"
}
```

## Example queries for deepdive

**Phase 4 — literature scan:**

```
GET /paper/search?query=prediction+markets+market+microstructure&limit=30&fieldsOfStudy=Economics,Computer+Science&fields=title,abstract,year,citationCount,openAccessPdf&year=2020-2026
```

**Phase 4 — find citing papers (validation):**

```
GET /paper/{seminal-paper-id}/citations?limit=50&fields=title,abstract,year,citationCount
```

**Phase 4 — find references (build context):**

```
GET /paper/{recent-paper-id}/references?limit=100&fields=title,authors,year
```

## Limitations

- Coverage is weaker in social sciences and humanities than in CS/biology
- Abstract is not always available for old papers
- `openAccessPdf` is not always present (paywalled)

## Combine with

- **OpenAlex** — for citation network analysis (a more complete graph)
- **arXiv** — for recent CS/physics preprints without a paywall
- **CrossRef** — for DOI lookup
- **PubMed** — for biomedicine

## Fallback if API down or rate-limited

1. OpenAlex (similar coverage, free, no key)
2. CrossRef for DOI metadata
3. Google Scholar through SerpAPI
4. Direct arXiv API for CS/math/physics

## Notes

- The most convenient academic API — structured, free, no key
- The `openAccessPdf` field is critical — it gives links to free full-text copies (often preprint versions of paywalled articles)
- Idiomatic for the deepdive workflow
