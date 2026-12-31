# One-pager for IT/governance: why two stores (graph + PostGIS) — Task 0.4.1 draft

- Status: **DRAFT briefing note for 0.4.1**. Formal sign-off (`0.4.2`) and boundary contract (`0.4.3`) are human decisions and remain open. Local dev containers exist (`docker-compose.yml`), which is a convenience, not sign-off.

## The decision requested

Approve a two-store architecture with explicit boundary ownership:

- **Graph store (RDF/OWL, SHACL, SKOS, named graphs / RDF-star)** — owns **identity, semantics, provenance, qualitative relations, licences, trust tiers, and non-spatial facts**.
- **PostGIS (PostgreSQL + PostGIS)** — owns **quantitative geometry and spatial computation only** (polygons, linework, raster footprints if needed, buffers, intersections, routing, nearest-neighbour).

## Why each store, and why one store fails

| Store | What it is good at (project need) | Why it cannot carry the whole project alone |
| --- | --- | --- |
| **Graph store** | Open-world semantics (`owl:` classes/properties, SKOS vocabularies for community extension terms per `context.md`); statement-level provenance/confidence (`assertedBy`, `confidence`, `promotionState`, `validFrom`/`validTo`, `cr:contested`); coexistence of conflicting L0/L2/L3 assertions via named graphs without last-write-wins; SHACL schema/triage validation; non-spatial domain modelling (`cr-organisation` ABN-keyed, `cr-service` hours/eligibility/staleness, `cr-event` recurrence/cancellation). | Quantitative spatial compute in a graph store is slow/non-standard across engines and would be locked into vendor-specific spatial indexes (our 0.7.2 check found only *partial/core* GeoSPARQL in Fuseki/RDF4J/Oxigraph). R-tree spatial joins, accurate CRS-area buffers, and nearest-shelter routing are native, mature SQL/PostGIS operations. |
| **PostGIS** | Authoritative geometry storage in GDA2020 (EPSG:7844) with metric projections (EPSG:9473 GDA2020 Australian Albers, or MGA2020 zones); indexed `ST_Intersects`, `ST_Buffer`, `ST_DWithin`, spatial NN search, and spatial overlays for 3.1 reconciliation; ACID, simple ops, `psycopg` connectivity. | Has no native ontology/RDF semantics, OWL/SKOS reasoning, RDF-star statement metadata, or portable provenance/conflict model. Storing L2 community corrections as rows that update L0 geometry tables would violate **NO OVERWRITE** (`context.md` #2) — PostGIS tables default to latest-state semantics. Putting all ontology/provenance/conflict logic into SQL columns produces a bespoke ontology in relational tables that no semantic agent can query with standard SPARQL. |

**Explicit non-spatial scope note for sign-off (per 0.4.1)**: the graph will hold **non-spatial data** — services (hours, eligibility, cost, accessibility, languages, contact channels, `lastConfirmed`/`validTo`), organisations (ABN-keyed, sensitivity flags), events (planned + incident recurrence/cancellation), and census/attribute summaries (non-identifying aggregates with licence/tier tags). **PostGIS stays geometry-only** (plus minimal spatial join keys and geometry provenance ID — no parallel copy of service business rules).

## What crosses the boundary (draft for boundary contract 0.4.3)

Shared join key: the **canonical entity URI** (e.g. address keyed by G-NAF `ADDRESS_DETAIL_PID`, parcel by `cadid`, service by our minted service UUID). Every spatial feature in PostGIS carries `entity_iri TEXT PRIMARY KEY` (or composite `(entity_iri, valid_from)` for versioned geometry snapshots) + `geometry(Geometry, 7844)` + `source_layer` + `source_id` + `observed_at`.

| Flow | Direction & mechanism | Rules |
| --- | --- | --- |
| Ingestion → PostGIS | Pipeline loads raw geometries to staging PostGIS tables via `COPY` / `psycopg`, sets explicit SRID 7844 (transform on load with `ST_Transform` from source CRS). | Never store G-NAF gap geocodes or LGA-centroid unmapped incident markers as true parcel/point locations without `geocode_reliability` / `location_precision` flag (verified risks in 1.1). |
| Ingestion → Graph | Pipeline creates canonical entity IRIs + non-spatial triples + qualitative spatial links (`geo:hasGeometry` WKT **centroid/label point only** or coarse bbox for display, tagged tier + provenance). | Geometry in graph is a *reference convenience*, never authoritative for area/buffer/distance queries. Keep `geometryVersion` / hash aligned with PostGIS. |
| Spatial query ("communities exposed to flood without nearby shelter") | 1. Graph query selects candidate service/shelter sets, trust tiers, promotion states, temporal mode (L3 vs L0 under TA-1) → returns entity IRIs + filters. 2. PostGIS executes geometric intersection (`ST_Intersects`/`ST_DWithin` buffer on transformed/projected geometry) over matching feature layers → returns matching entity IRIs + metric distances. 3. Graph hydrates returned IRIs with provenance, tier, `cr:contested`, and licence attribution for the answer. | **Quantitative geometry compute only in PostGIS** (binding `context.md` rule). Do not run buffers/intersections inside SPARQL as the system of record. Filter by tier/sensitivity **before** geometry step so restricted points never leak via spatial probes. |
| Updates / diffs | Quarterly/monthly source refresh diffs in pipeline → updates versioned L0 rows in PostGIS (`valid_to` or snapshot table) and appends/retires assertions in tier-specific named graph in graph store. | Never overwrite L0 geometry in place without snapshot/rollback (`0.9.3` diff rollback); NO OVERWRITE for L2/L3 contestations. |

## Boundary costs to be honest about (for IT/governance)

1. **Two consistency domains**: graph and PostGIS can temporarily disagree after partial ingestion failure → mitigate with idempotent run IDs, transactional stage-then-publish per source run, and reconciliation check (`count of PostGIS entities by source_run_id == count in graph named graph for run`) before publishing a new snapshot. Cross-store two-phase commit is **not** proposed (too heavy for pilot).
2. **Identity hand-off errors**: if entity IRI mapping (G-NAF PID ↔ `cadid`) is wrong, spatial answers attach to wrong service → bridge mappings live in graph as assertions with their own confidence and provenance, tested in 3.1 spike before production reliance.
3. **Operational load**: two services to back up and restore together (`0.9.1` C10 tested-restore drills must cover **both** stores plus graph-to-PostGIS run manifest so restores are point-in-time consistent).

## Sign-off block (complete at 0.4.2 / 0.4.3 — currently open)

- Decision-maker (name / job title): ______________________  Date: __________
- Veto-holders consulted (IT security, privacy, legal/licensing, emergency mgmt, community governance): ______________________
- Operational owner for graph store: __________  Operational owner for PostGIS: __________
- Boundary contract accepted as section above, with amendments: ______________________
