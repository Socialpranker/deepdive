# Scripts

Automation for catalog maintenance — plus run-time tooling for a run (`build_sources_csv.py`, `validate_phases.py`).

## finish.py

One finish-up command: `python scripts/finish.py --research-dir research/<slug> [--mode medium] [--offline]`.
Runs build_sources_csv → check_citations (into `.verify/citations.json`) → wiki_ingest →
check_number_provenance --strict → check_number_arithmetic --strict → validate_phases --strict,
never stopping early; exit 1 if any step failed. `--offline` skips the liveness check.

## search_query.py

Direct call to one of the four search engines with a free tier — a second search trajectory, independent of
the harness WebSearch (see `references/capability_discovery.md`,
`references/source_dispatch.md`):

```bash
python3 scripts/search_query.py --engine {auto,brave,tavily,exa,firecrawl} [--qclass <qclass>] --query "..." [--n 10] [--json]
```

`--engine auto` takes the first engine with a key from the order for `--qclass` (table
`ENGINE_ROUTES`, described in `references/source_dispatch.md`) and prints the choice to stderr.
When `~/.claude/deepdive-state/priors.json` has a cell `search-engine-2/<engine>|<qclass>`
for at least one engine with a key, the choice is made by Thompson sampling over the priors; an engine with no
observations draws from Beta(1, 1) and keeps being explored. Each result in `--json`
carries a `channel` field (`search-engine-2/<engine>`) for `discovery_path`.
An unknown or omitted `--qclass` gives the order of the `qualitative` class. With no
key at all — exit 2 with a list of all variables.

The key is read from env: `BRAVE_SEARCH_API_KEY`, `TAVILY_API_KEY`, `EXA_API_KEY`, `FIRECRAWL_API_KEY`. Without a
key — exit 2 with the variable name. HTTP error — exit 1. One retry on a transport
drop, timeout 20s. Without `--json` it prints `NN  title — url` line by line;
`--json` — a normalized list `{rank, title, url, snippet, engine, fetched_at}`.

## build_sources_csv.py

Builds the run's `sources.csv` from the `sources/NN.md` frontmatter — deterministically, instead of
manual grep|sed. `sources/NN.md` is the source of truth; the CSV is an index read by
`check_citations.py`, `validate_structure.py`, `score_run.py`. Columns are lowercase
to match the contract of these readers (REQUIRED `url,title`; RECOMMENDED `type,channel`).

```bash
python scripts/build_sources_csv.py --research-dir research/<slug>
python scripts/build_sources_csv.py --research-dir research/<slug> --check   # exit 1 if stale (CI)
python scripts/build_sources_csv.py --lint sources/05_x.md sources/06_y.md      # exit 1 on a value outside the enum
```

Enum fields (`type`, `caveat`, `origin_kind`, `access`, `fetch_tier`, `used`) are normalized to
the canon by case and quotes. Outside the enum: on build — WARN (archived runs still build,
`finish.py` does not go red), in `--lint` — an error; `--lint` runs the fetcher after writing.
`total` is computed as credibility + recency + bias.

Run as step 0 of finish-up (see `SKILL.md`), before `validate_phases.py`.

## validate_phases.py

Phase gate for a completed run: checks that every phase mandatory for the mode
left its artifact. Catches "the model skipped a phase" — the skill's main failure mode
(the methodology is executed only by the model's discipline). It is not a format validator
(`eval/validate_structure.py`) and not a quality score (`eval/score_run.py`) — it checks
phase completeness only. Reads `phases.yaml` via `phases_manifest` (without its own YAML parser).

```bash
python scripts/validate_phases.py --research-dir research/<slug>            # auto-detect mode from frontmatter
python scripts/validate_phases.py --research-dir research/<slug> --mode deep
python scripts/validate_phases.py --research-dir research/<slug> --strict   # exit 1 on error (for CI)
python scripts/validate_phases.py --research-dir research/<slug> --json
```

Mandatory set by mode: shallow — `plan.md`, `sources/` or `sources.csv`,
`claims.csv`, final report; medium/deep — plus `evidence/`, `.verify/*.json`,
`refresh_targets.md`. Run as step 1 of finish-up (see `SKILL.md`).

## validate_endpoints.py

Health-check all API endpoints in `references/api_sources/`.

```bash
pip install -r scripts/requirements.txt
python scripts/validate_endpoints.py
```

Output: `scripts/output/endpoints_report.md`

Flags:
- `--json` — also write JSON report
- `--strict` — exit code 1 if any endpoint dead (for CI)

## sync_catalog.py

Discover potential additions from upstream awesome-lists.

```bash
python scripts/sync_catalog.py
python scripts/sync_catalog.py --upstream public-apis  # specific upstream
python scripts/sync_catalog.py --limit 50  # show more per upstream
```

Output: `scripts/output/sync_report.md`

## Manual workflow

```bash
# Weekly maintenance ritual:
python scripts/validate_endpoints.py
python scripts/sync_catalog.py

# Review outputs in scripts/output/
# Fix dead endpoints, propose additions via PR
```

## Automated via GitHub Actions

See `.github/workflows/catalog-sync.yml` — runs every Sunday at 03:00 UTC.

On schedule:
1. Validate all endpoints
2. Discover upstream additions
3. If dead endpoints found OR significant new additions → open PR with reports
4. Otherwise: just commit reports to `scripts/output/`

## Output directory

`scripts/output/` is `.gitignored` for local runs. GitHub Actions commits reports to a dedicated `reports/` branch.
