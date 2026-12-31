# Agent query contract demos (Task 3.3 — prototype)

Prototype of the graph + PostGIS join contract for task 3.3 and the non-spatial twin. Demonstrates the binding agent rules from `context.md` and the Byron vs Snowy Valleys thin-data test:
- **Quantitative geometry in PostGIS, semantics/provenance/coverage status in graph** (`context.md` decision 3 and `docs/store-split-onepager.md`).
- **MISSING is NOT ABSENT**: non-overlap with mapped polygons is only `"outsideMappedLayer"` when that layer type has verified `completeOpen` coverage. Under `partialOpen` (Snowy Valleys flood planning areas today) non-overlap returns `"coverageUnknown"` with an explicit scope explanation — never an unqualified "no communities are exposed".
- **Licence gating (C3)**: verified open-licensed tables are queried by default. The licence-pending Byron flood scratch table is never queried by default; `--include-licence-pending-scratch` runs it only with `licencePending` coverage status and loud `DO_NOT_PUBLISH` warnings.
- **Staleness surfaced (C6)**: every service carries `lastConfirmed`, computed `ageDays`, and a `staleWarning` flag (prototype default threshold 180 days, configurable constant in script — formal threshold belongs to 0.1 / 2.1 policy).
- **Provenance on every result**: `trustTier`, `promotionState`, `confidence`, `assertedBy`, `syntheticData` flag, and licence come from SPARQL against Fuseki named graphs, not hardcoded in Python.

## Ontology/schema status (important)

`context.md` and `todo-sequence.md` require ontology schema changes to go through the RFC process and keep agent edits to core ontology out of scope. **This prototype does NOT modify `ontology/*.ttl`.** It uses proposed `cr:` predicates under the repo's existing placeholder namespace `https://crkg.example.org/ontology/core#` (`cr:trustTier`, `cr:promotionState`, `cr:lastConfirmed`, `cr:LayerCoverage`, `cr:coverageStatus`, `cr:syntheticData`, `cr:supportsElderlyResidents`, etc.) **as candidates for 2.1 / 2.2 / RFC review**, and the `L2` tag on demo fixtures represents simulated community submissions (`cr:syntheticData true`), not real community evidence.

## Files

- `service_provenance.sparql` — fetches service provenance, `lastConfirmed`, and `supportsElderlyResidents` from Fuseki named graphs for a list of canonical service IRIs (`__SERVICE_VALUES__` placeholder replaced with validated `<iri>` tokens).
- `layer_coverage.sparql` — fetches `cr:LayerCoverage` records (`scopeKey`, `layerType`, `coverageStatus`, `coveredScopeLabel`, `checkedAt`) from the graph. Coverage status is queried from the graph, not baked into SQL.
- `spatial_exposure.sql` — PostGIS query returning `ST_Intersects` overlap and nearest polygon distance (in metres via geography distance within radius) for given service point IRIs.
- `demo_3_3_contract.py` — executable end-to-end runner using `.venv` `httpx` + `psycopg` + system PostGIS (`localhost:55434`) and Fuseki (`localhost:3030/crkg`).

## Run

Requires the stores up (`docker compose up -d`) and the L0.5 tables loaded (`pipelines/load_postgis.py`, plus Snowy Valleys FPA layers extracted by `pipelines/range_zip.py` — see main `README.md`).

```bash
source .venv/bin/activate
python queries/demo_3_3_contract.py
# Optional internal-only scratch check with loud licence warnings:
python queries/demo_3_3_contract.py --include-licence-pending-scratch
# Save JSON for inspection (write outside repo):
python queries/demo_3_3_contract.py --json-out /tmp/crkg_3_3_demo.json
# Remove demo data (demo named graph + demo_3_3_service_points PostGIS table):
python queries/demo_3_3_contract.py --cleanup
```

## What the script touches in stores (isolation & synthetic labels)

- PostGIS: creates/truncates **only** `demo_3_3_service_points` (4 synthetic points, SRID 7844). L0.5 tables are **read-only** for this script.
- Fuseki: `PUT`s **only** named graph `<https://crkg.example.org/graphs/demo-3-3>` (~58 triples, tagged `cr:syntheticData true` and Turtle description `"SYNTHETIC DEMO GRAPH..."`). The default graph containing `cr-core.ttl` (4 triples) is untouched and verified unchanged after runs.

## How this maps to task 3.3

- Spatial question ("which communities exposed to flood / hazard, and what do we know about shelter capacity?"): PostGIS filters spatial candidates with `ST_Intersects` / distance, graph hydrates with provenance, tier, confidence, promotion state, and `coverageStatus` of the specific hazard layer for the region. Current local flood layers are only Snowy Valleys township FPA extents (partialOpen) — the demo surfaces that limit explicitly, which is the intended 3.3 behaviour for Snowy Valleys rather than a bug.
- Non-spatial twin ("services supporting elderly residents... how current is that information?"): `supportsElderlyResidents` in SPARQL and `[elderly-support]` marker in output identify candidate services (add `FILTER(?elderSupport = true)` to `service_provenance.sparql` or filter on `supportsElderlyResidents` when restricting to that cohort), with `lastConfirmed` age and `staleWarning` alongside hazard overlap.
- Remaining for production 3.3 (after Phase 0.5 / 0.7 and Phase 2 RFCs): replace placeholder namespace with canonical IRIs, ingest real service records (after C3 licence clearance and partner `lastConfirmed` verification), benchmark end-to-end latency against 0.6.2 target on chosen 0.7 platform (C9), and implement community-level aggregation rather than individual-point-only outputs if the demo asks about communities.
