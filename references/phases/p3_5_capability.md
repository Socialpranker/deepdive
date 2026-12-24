## Phase 3.5. Capability Discovery

**Model:** `explore-haiku` / `medium`. A mechanical pass over env vars and tables.

**Optional** for shallow. On medium: when the search map relies on a key. **Mandatory** for deep.

Between planning and the start of search — a sanity check: what is actually available to us?

See `capability_discovery.md` for the detailed workflow. Short version:

### Step 1: Audit env vars

Check that the env vars for the API keys planned in plan.md section 12 exist:

```
$FRED_API_KEY, $GITHUB_TOKEN, $NEWSAPI_KEY, ...
```

The full list — `capability_discovery.md` section "Step 1".

### Step 2: Map subtopics to capabilities

For each subtopic → a table: planned source × status (`authenticated` / `open-no-auth` / `fallback` / `unavailable`).

### Step 3: Discover unknown gaps

If the plans do not cover the whole topic — fall back to `awesome_lists_registry.md` for discovery:

```
for subtopic X:
  if not found in my catalog → find the upstream awesome-list
  → WebFetch its README
  → identify 1-3 candidates → add as ad-hoc in plan.md
```

### Step 4: Hand the result to the gate

Nothing is asked here: the user answers once, on the card (Phase 3.7). A missing key that leaves a row without a strong source goes into that row's "Where" cell on the card, with what we use instead and what the key would add. The rest stays in section 12.

### Step 5: Update plan.md

Add a "Capabilities check" block under the table of `plan.md` section 12 (search map), and replace the sources that turned out unavailable in the table itself:

```markdown
**Capabilities check (Phase 3.5):**
- ✅ FRED API: authenticated, will use directly
- ⚠ Brave Search: no key → fallback to standard WebSearch
- ❓ Niche topic — using ad-hoc API from public-apis registry
```
