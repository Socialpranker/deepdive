# GDELT 2.0 API

## Overview

- **Endpoint base:** `https://api.gdeltproject.org/api/v2/`
- **Auth:** None
- **Free tier:** Unlimited
- **Docs:** https://blog.gdeltproject.org/gdelt-2-0-our-global-world-in-realtime/
- **Coverage:** Global news events, real-time, since 1979

## What it returns

JSON or CSV — events from 100+ countries, in 65 languages, on any topic. Includes sentiment scoring, location entities, mentioned organizations/people.

## Query patterns

### DOC search

```
GET /doc/doc?query={query}&mode=ArtList&format=json&maxrecords=250&timespan={N}d
```

### TimelineVol — frequency over time

```
GET /doc/doc?query={query}&mode=TimelineVol&timespan=1y&format=json
```

### Geographic events

```
GET /doc/doc?query={query}&mode=PointData&format=json
```

### Domain trends

```
GET /doc/doc?query={query}&mode=TimelineSourceCountry&timespan=1y&format=json
```

## Modes

- `ArtList` — list of matching articles
- `TimelineVol` — volume over time
- `TimelineTone` — sentiment over time
- `TimelineLang` — by language
- `TimelineSourceCountry` — by country
- `WordCloudImageWebTags` — image tag cloud
- `PointData` — geographic points

## Example queries for deepdive

**Phase 4 — global narrative tracking:**

```
GET /doc/doc?query=remote+work&mode=TimelineVol&timespan=2y&format=json
```

**Phase 4 — sentiment by country:**

```
GET /doc/doc?query=energy+transition&mode=TimelineTone&timespan=1y&format=json
```

## Use cases

- Macro narrative tracking (volume of coverage over time)
- Sentiment shifts
- Geographic spread of stories
- Multi-language news (useful for non-English research)

## Limitations

- Volume can be noisy (includes aggregators)
- Sentiment scoring is approximate, not perfect
- Does not return the full article — only metadata + URLs

## Combine with

- **NewsAPI** — for recent full text
- **Direct RSS feeds**
- **Brave Search news mode** — for targeted queries

## Notes

- GDELT is **research-grade** infrastructure (used by universities, journalists, governments)
- The best free news API for macro/longitudinal analysis
