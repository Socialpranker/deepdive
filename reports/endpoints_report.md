# API Endpoints Validation Report

Generated: 2026-12-13 17:04:22 UTC

## Summary

- **Total files:** 47
- ✅ **Alive:** 25
- ❌ **Dead:** 18
- ⚠ **No endpoint extracted:** 4

## Details

| File | URL | Status | Response (ms) |
|---|---|---|---|
| `references/api_sources/academic/arxiv.md` | `https://export.arxiv.org/api/query` | ❌ TIMEOUT | 0.0 |
| `references/api_sources/crypto/coingecko.md` | `https://api.coingecko.com/api/v3/` | ❌ 404 | 80.5 |
| `references/api_sources/crypto/defillama.md` | `https://api.llama.fi` | ❌ 404 | 151.4 |
| `references/api_sources/crypto/dune.md` | `https://api.dune.com/api/v1/` | ❌ 404 | 222.9 |
| `references/api_sources/domain_specific/clinicaltrials.md` | `https://clinicaltrials.gov/api/v2/` | ❌ 404 | 33.2 |
| `references/api_sources/financial/fred.md` | `https://api.stlouisfed.org/fred/` | ❌ 404 | 212.6 |
| `references/api_sources/financial/oecd.md` | `https://sdmx.oecd.org/public/rest/` | ❌ 404 | 139.4 |
| `references/api_sources/financial/world_bank.md` | `https://api.worldbank.org/v2/` | ❌ TIMEOUT | 0.0 |
| `references/api_sources/grants/nih_reporter.md` | `https://api.reporter.nih.gov/v2/` | ❌ 404 | 114.3 |
| `references/api_sources/grants/nsf_awards.md` | `https://api.nsf.gov/services/v1/` | ❌ 404 | 39.6 |
| `references/api_sources/news/currents.md` | `https://api.currentsapi.services/v1/` | ❌ 404 | 193.4 |
| `references/api_sources/news/gdelt.md` | `https://api.gdeltproject.org/api/v2/` | ❌ TIMEOUT | 0.0 |
| `references/api_sources/news/newsapi.md` | `https://newsapi.org/v2/` | ❌ 404 | 74.5 |
| `references/api_sources/patents/epo_lod.md` | `https://data.epo.org/linked-data/query` | ❌ 404 | 775.5 |
| `references/api_sources/search/exa.md` | `https://api.exa.ai` | ❌ 404 | 87.8 |
| `references/api_sources/social/hn_algolia.md` | `https://hn.algolia.com/api/v1/` | ❌ 404 | 63.8 |
| `references/api_sources/stats/eurostat.md` | `https://ec.europa.eu/eurostat/api/dissemination/` | ❌ 404 | 265.8 |
| `references/api_sources/stats/un_data.md` | `https://data.un.org/ws/rest/` | ❌ 404 | 386.1 |
| `references/api_sources/domain_specific/ema.md` | `—` | ⚠ NO_ENDPOINT_IN_FILE | 0 |
| `references/api_sources/grants/cordis.md` | `—` | ⚠ NO_ENDPOINT_IN_FILE | 0 |
| `references/api_sources/patents/wipo.md` | `—` | ⚠ NO_ENDPOINT_IN_FILE | 0 |
| `references/api_sources/social/lemmy.md` | `—` | ⚠ NO_ENDPOINT_IN_FILE | 0 |
| `references/api_sources/academic/crossref.md` | `https://api.crossref.org` | ✅ 200 | 26.2 |
| `references/api_sources/academic/openalex.md` | `https://api.openalex.org` | ✅ 200 | 25.6 |
| `references/api_sources/academic/semantic_scholar.md` | `https://api.semanticscholar.org/graph/v1` | ✅ 200 | 366.6 |
| `references/api_sources/code/github.md` | `https://api.github.com` | ✅ 200 | 14.6 |
| `references/api_sources/code/npm.md` | `https://registry.npmjs.org/` | ✅ 200 | 21.1 |
| `references/api_sources/code/pypi.md` | `https://pypi.org/pypi/` | ✅ 200 | 18.5 |
| `references/api_sources/code/stackexchange.md` | `https://api.stackexchange.com/2.3/` | ✅ 400 | 61.2 |
| `references/api_sources/companies/companies_house.md` | `https://api.company-information.service.gov.uk/` | ✅ 401 | 314.9 |
| `references/api_sources/companies/crunchbase.md` | `https://api.crunchbase.com/api/v4/` | ✅ 401 | 194.0 |
| `references/api_sources/companies/opencorporates.md` | `https://api.opencorporates.com/v0.4/` | ✅ 200 | 277.5 |
| `references/api_sources/crypto/etherscan.md` | `https://api.etherscan.io/api` | ✅ 200 | 99.9 |
| `references/api_sources/domain_specific/nasa.md` | `https://api.nasa.gov/` | ✅ 200 | 275.6 |
| `references/api_sources/domain_specific/openweather.md` | `https://api.openweathermap.org/data/` | ✅ 401 | 33.8 |
| `references/api_sources/domain_specific/pubmed.md` | `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/` | ✅ 400 | 26.8 |
| `references/api_sources/financial/alpha_vantage.md` | `https://www.alphavantage.co/query` | ✅ 200 | 37.2 |
| `references/api_sources/financial/sec_edgar.md` | `https://data.sec.gov/` | ✅ 403 | 189.7 |
| `references/api_sources/grants/grants_gov.md` | `https://api.grants.gov/v1/api/` | ✅ 403 | 30.5 |
| `references/api_sources/patents/epo_ops.md` | `https://ops.epo.org/3.2/rest-services/` | ✅ 403 | 287.1 |
| `references/api_sources/patents/uspto_odp.md` | `https://api.uspto.gov/api/v1/` | ✅ 403 | 18.1 |
| `references/api_sources/search/brave_search.md` | `https://api.search.brave.com/res/v1/` | ✅ 422 | 191.5 |
| `references/api_sources/search/serpapi.md` | `https://serpapi.com/search.json` | ✅ 401 | 24.9 |
| `references/api_sources/search/tavily.md` | `https://api.tavily.com` | ✅ 200 | 18.7 |
| `references/api_sources/search/you_com.md` | `https://api.ydc-index.io` | ✅ 403 | 15.7 |
| `references/api_sources/social/reddit.md` | `https://www.reddit.com/` | ✅ 403 | 16.6 |
| `references/api_sources/stats/census_us.md` | `https://api.census.gov/data/` | ✅ 200 | 54.8 |

## Action items

Dead endpoints need investigation:
- `references/api_sources/academic/arxiv.md`: TIMEOUT for `https://export.arxiv.org/api/query`
- `references/api_sources/crypto/coingecko.md`: 404 for `https://api.coingecko.com/api/v3/`
- `references/api_sources/crypto/defillama.md`: 404 for `https://api.llama.fi`
- `references/api_sources/crypto/dune.md`: 404 for `https://api.dune.com/api/v1/`
- `references/api_sources/domain_specific/clinicaltrials.md`: 404 for `https://clinicaltrials.gov/api/v2/`
- `references/api_sources/financial/fred.md`: 404 for `https://api.stlouisfed.org/fred/`
- `references/api_sources/financial/oecd.md`: 404 for `https://sdmx.oecd.org/public/rest/`
- `references/api_sources/financial/world_bank.md`: TIMEOUT for `https://api.worldbank.org/v2/`
- `references/api_sources/grants/nih_reporter.md`: 404 for `https://api.reporter.nih.gov/v2/`
- `references/api_sources/grants/nsf_awards.md`: 404 for `https://api.nsf.gov/services/v1/`
- `references/api_sources/news/currents.md`: 404 for `https://api.currentsapi.services/v1/`
- `references/api_sources/news/gdelt.md`: TIMEOUT for `https://api.gdeltproject.org/api/v2/`
- `references/api_sources/news/newsapi.md`: 404 for `https://newsapi.org/v2/`
- `references/api_sources/patents/epo_lod.md`: 404 for `https://data.epo.org/linked-data/query`
- `references/api_sources/search/exa.md`: 404 for `https://api.exa.ai`
- `references/api_sources/social/hn_algolia.md`: 404 for `https://hn.algolia.com/api/v1/`
- `references/api_sources/stats/eurostat.md`: 404 for `https://ec.europa.eu/eurostat/api/dissemination/`
- `references/api_sources/stats/un_data.md`: 404 for `https://data.un.org/ws/rest/`