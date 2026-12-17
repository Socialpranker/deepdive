# OECD SDMX API

## Overview

- **Endpoint base:** `https://sdmx.oecd.org/public/rest/`
- **Auth:** None
- **Free tier:** Unlimited
- **Docs:** https://data-explorer.oecd.org/
- **Coverage:** Developed countries — labor, trade, education, health, environment

## What it returns

SDMX-JSON (Statistical Data and Metadata Exchange standard) — complex but structured.

## Query patterns

```
GET /data/{dataflow}/{key}/all?startTime=2020&endTime=2024&dimensionAtObservation=AllDimensions&format=json
```

Examples:
- Unemployment: `GET /data/DSD_LFS@DF_IALFS_UNE_M/...`
- GDP: `GET /data/DSD_NAAG@DF_NAAG/...`

## Use cases

- Cross-country developed comparisons
- OECD-specific indicators (PISA, PIAAC scores)
- More frequent updates than World Bank

## Combine with

- **World Bank** — for developing countries
- **FRED** — for US details
- **Eurostat** — for EU specifics

## Notes

The SDMX format is hardcore. If you don't need bulk queries, it is easier to browse https://data.oecd.org/ and WebFetch specific tables.
