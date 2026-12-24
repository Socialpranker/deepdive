# Run post-processing — collecting Bayesian swarm observations

Read at the end of a medium/deep run (after Phase 7, before Phase 8 or right after it).

Works on the run's finished artifacts, nothing needs to be written by hand. `run_id` = the run's `<slug>`, the same in all four calls. Mechanics — `docs/specs/2026-08-18-bayesian-swarm-design.md`.

**1. Observations — a separate call for EACH row** of the search map (`plan.md` §12), with its `qclass` and the channels actually requested (primary + secondary + fallback, if a fallback was needed):

```
python3 scripts/collect_observations.py --research-dir <root>/<slug> --run-id <slug> \
  --requested academic=scientific-claim,data-statistical-gov=scientific-claim
```

A single list for the whole run is not allowed: `--requested` is parsed into a dictionary keyed by channel, and one channel with a different `qclass` in one line silently overwrites the first pair. Separate calls append independently.

If a sub-question was also searched through a second engine, add its channel to the same call: `--requested academic=scientific-claim,search-engine-2/exa=scientific-claim`. The channel name is taken from the stderr of `search_query.py` and matches the first field of `discovery_path` of the sources found this way. Without this pair the engine gets no observations, and `--engine auto` will keep choosing from the static table.

**2. Priors:** `python3 scripts/update_priors.py`. A fraction of a second, call it after every run: without it the observations do not reach `priors.json` and the next run will not see the statistics.

**3. Ad-hoc sources** — found through Discovery patterns (`source_dispatch.md`), not from the catalog (`api_sources/`, `stat_sources/`, `registry/`), and which became the `root` or an unresolved `dissent` of at least one claim. `url` and the first segment of `discovery_path` (this is the channel) are from `sources/NN.md`, `qclass` is from §12. Dead at the time of the run — the same call with `--dead`.

```
python3 scripts/promote_candidates.py --track https://api.example.org/v1 \
  --channel api-direct --qclass market-size --run-id <slug>
```

**4. Once every few runs:** `python3 scripts/promote_candidates.py --write` — prints the promotion (≥3 pieces of evidence in ≥3 different runs, live endpoint, the channel prior has not degraded) and the demotion (dead for ≥3 runs in a row). Without `--write` it only prints; with `--write` it writes to `references/api_sources/promoted/` — **check `git diff`, commit by hand**, the script never commits.

The allocator of the free budget beyond the mandatory minimum is `update_priors.py --qclass <the sub-question's qclass>` when choosing a channel beyond Primary/Secondary; caveats — `source_dispatch.md` §"Prior when choosing a channel beyond the mandatory minimum".

