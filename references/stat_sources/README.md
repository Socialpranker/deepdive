# Stat sources catalog — README

How to use and extend the stat_sources catalog.

## Reading

1. The main thread or an agent first reads `INDEX.md` for navigation.
2. Decides which core/* and industries/* files are relevant.
3. Loads only those files (progressive loading — not the whole catalog).
4. Uses the entries in `plan.md` Information sourcing strategy.

## Writing each entry

Every entry has the same structure — this is a template. Do not deviate, otherwise compose-ability is lost:

- `URL` — the exact landing page (not the site's home page, if possible)
- `Type` — what type of organization it is (needed for bias assessment)
- `Access` — whether there is a paywall, whether there is a preview
- `What's inside` — which data specifically
- `When to use` — use cases (at least 2)
- `How to use` — how to navigate; a search pattern is mandatory
- `Data quality` — credibility / freshness / lag / methodology
- `Limitations` — what is NOT there; known biases
- `Combine with` — which sources are complementary
- `Fallback if blocked` — an alternative if the URL does not work

## When to update

- The source changed its URL → update immediately
- Access changed (was open, became paywalled, or vice versa) → update
- A significantly better alternative appeared → add it + mark the old one as "see also"
- A bias was revealed → add a note in Limitations

## When to add a new entry

Only if:
- The source will be used in ≥2 future researches
- It closes a gap (there is no similar one)
- It has a stable URL

Do not add one-off sources from a specific research. They live in that research's `sources/NN.md`.

## Category structure

**core/** — cross-industry sources.

**industries/** — industry-specific. One file per industry.

If a source serves several industries (like BLS — US labor across industries) — it goes in `core/gov_macro.md`, not in industries/. Industries/ is only for **industry-specific** sources.

## Quality grades

- **A (Credibility 5):** primary, peer-validated, official agency
- **B (Credibility 3-4):** industry-recognized, has methodology, transparent
- **C (Credibility 1-2):** self-reported, no methodology, marketing

## Licenses and legal

When adding a new source, record:
- License / terms of use (especially for bulk downloads)
- If scraping — what robots.txt says
- If the data is commercial — what the license says
- If the data is personal — privacy considerations

## Forbidden sources

DO NOT add to the catalog:
- Pirate sites (Sci-Hub, LibGen, Z-Library) — do not use, including as a fallback
- Sources with stolen data / leaked credentials
- Sources requiring obfuscation / impersonation

## Maintenance

Quarterly review:
- Check all URLs (link rot)
- Update freshness/lag for each source
- Add new sources for discovered gaps
- Archive outdated ones
