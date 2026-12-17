# European Medicines Agency (EMA)

## Overview

- **API:** EMA has no official REST API — data comes through scraping + downloadable datasets
- **Bulk data:** https://www.ema.europa.eu/en/medicines/download-medicine-data
- **Coverage:** All EU-approved drugs + safety updates

## What's available

No REST API, but there are:

1. **EPAR (European Public Assessment Reports)** — PDF per drug
2. **Medicine database** — searchable web interface
3. **Downloadable CSV** — periodically updated

## Workflow

For the agent: use WebFetch on EMA pages.

### Find drug

```
WebFetch: https://www.ema.europa.eu/en/medicines/human/EPAR/{drug-name}
```

### Search

```
WebFetch: https://www.ema.europa.eu/en/medicines?search_api_views_fulltext={query}
```

## Use cases

- EU regulatory status drug
- EPAR scientific assessment
- Safety updates / pharmacovigilance

## Combine with

- **FDA Drugs@FDA** — for the US equivalent
- **ClinicalTrials.gov** — for trial context
- **PubMed** — for literature

## Notes

- EMA — slower data publication than FDA
- Critical for understanding that EU drug approval ≠ FDA approval
