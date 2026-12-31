# Production posture and migration-safety constraints (Tasks 0.5.1 and 0.5.2)

- **Decision (0.5.1):** decided by project owner on **2026-12-31** — **pilot infrastructure is the nucleus of production**, not a throwaway spike. Recorded in `docs/decision-log.md` and `context.md`.
- **Migration-safety constraint (0.5.2):** set below (`MS-1` to `MS-10`) per task 0.5.2 ("set a migration-safety constraint: no schema shortcuts that can't survive scale-up").
- **Scope meaning:** infrastructure being production-nucleus means schema, identity, provenance, storage layout, and operations must survive scale-up and promote cleanly without rebuild-from-scratch migrations. It does **not** assert that external public launch is ready today: launch-readiness gates (§3 below) still apply before serving community/public production traffic.

## 1. Non-negotiable distinction: durable contracts vs replaceable internals

Production-nucleus allows internal components (graph engine version, container images, specific PostGIS version) to be upgraded or swapped **behind stable contracts**, while the following contracts are durable from the start:
- Canonical entity IRIs and their lifecycle lineage.
- Provenance, trust-tier, and conflict (`cr:contested`) invariants (`context.md` rules 1–5).
- Ontology namespace/version policy and temporal validity semantics (`validFrom`/`validTo`, transaction time).
- Licence and sensitivity labelling on every assertion.
- Stable query contract (`0.8.1`) rather than direct client dependence on store-internal tables/files.

## 2. Migration-safety constraints MS-1 … MS-10 (task 0.5.2)

### MS-1 — Canonical IRIs never encode mutable attributes or unverified-persistence IDs
- Mint **SSoT-owned stable IRIs** (e.g. UUID-based IRI per entity: `https://<canonical-namespace>/id/{uuid}` once namespace decided; placeholder namespace until then, migrated by one-time explicit mapping before first external identifier publication).
- External source identifiers (`ADDRESS_DETAIL_PID`, cadastre `cadid`, ABN, ASGS code + edition, LGA code) are stored as **typed, time-bounded identifier properties** (`cr:identifier` / `skos:notation` with scheme + `validFrom`/`validTo`), **never** as the sole IRI string of a durable entity.
- Rationale verified in our research: G-NAF PIDs are retired (Nov 2026 retired ~19,000 QLD addresses); `cadid` cross-release persistence is untested (3.1); Snowy Valleys LGA `17080` is de-amalgamating into Tumut/Tumbarumba; councils rename endpoints; postcodes/localities change.
- On split, merge, or retirement of a real-world entity: create new entity IRI(s) with explicit lineage predicates (`prov:wasDerivedFrom` / `prov:wasRevisionOf`) and close `validTo` on superseded identifier bindings — **never overwrite or delete an old IRI silently**. Old IRIs remain resolvable and queryable with historical validity.

### MS-2 — Core ontology changes only via RFC with versioned deprecation
- Core ontology changes go through `context.md` RFC process and **quarterly releases** — no ad-hoc breaking renames of class/predicate IRIs in production data.
- Deprecated terms remain queryable for **N releases** with `owl:deprecated` and an explicit replacement link (`rdfs:seeAlso` or `cr:replacedByTerm`) and a tested data-migration script (`2.1` / `3.4` rehearsal tests this exact path early).
- Changes to shape/property cardinality that existing production rows could violate must run SHACL impact checks before deploy and either backfill/migrate data or stage rule in dry-run mode (`warning` severity) before `Violation` enforcement.

### MS-3 — Append/version by transaction time; never overwrite canonical history
- Corrections and refreshed source extracts create new transaction-time versions or new named-graph snapshots; prior assertions are retired by `validTo`/supersession rather than destructively rewritten (`context.md` NO OVERWRITE extends from L2 contesting L0 to operational refresh too).
- Every assertion and every PostGIS versioned geometry row carries `run_id` and provenance (`sourceUrl`, retrieval timestamp, source checksum/release tag, licence identifier/version/URL, attribution string).
- Graph load uses **immutable staged version graph → validate (SHACL + counts + boundary checks) → atomic manifest pointer switch**. **Never overwrite/`PUT`/`DROP+ADD` a published named graph URI in place while readers query it** — concurrency tests on 2026-12-31 observed intermittent partial counts during in-place replacement on Fuseki TDB2. Instead write each refresh run into a **new immutable versioned named graph** (`.../graphs/run/{runId}`), validate, then atomically `DELETE`/`INSERT` a single pointer triple in a tiny manifest named graph; the mediation/query layer resolves the pointer **once per request** and queries that fixed immutable graph IRI. Verified whole-snapshot reads (zero partial counts, zero reader errors) on both Fuseki 6.4 and RDF4J 6.1 under 10 concurrent readers (see `graph-store-spike-results.md`).

### MS-4 — Expand–migrate–contract database/schema changes (PostGIS and config)
- PostGIS DDL changes that break old readers in one step are forbidden:
  1. **Expand:** add new columns/tables (nullable or defaulted) and backfill without removing old fields.
  2. **Migrate/dual-read:** deploy readers that handle old and new, run backfill/validation.
  3. **Contract (later release only):** drop/rename legacy columns once all readers and exports are verified off them.
- Graph configuration and inference rule changes are versioned and deployed behind a test namespace/staging dataset first.

### MS-5 — Explicit CRS and spatially computed administrative membership
- Canonical storage SRID in PostGIS is **`7844` (GDA2020)**; source SRIDs (`28355`, `4283`, `3857`, EPSG:9473) are stored on source metadata and converted on load (`ST_Transform` / `ogr2ogr -t_srs` — never treating GDA94 and GDA2020 as identical given ~1.8 m offset).
- Quantitative spatial operations always run in PostGIS with explicit metric projection (`EPSG:9473` GDA2020 Australian Albers for statewide areas/distances or appropriate MGA2020 zone) — never on Web Mercator `Shape__Area` or raw lon/lat degrees.
- Region/LGA membership is **computed from geometry valid at query time** (time-versioned LGA boundary rows with `valid_from`/`valid_to`); never stored as immutable LGA name/code strings on orgs or services. This is mandatory for surviving Snowy Valleys de-amalgamation.

### MS-6 — Reproducible, diff-based ingestion with tested rollback
- Every ingestion run writes a **run manifest** (input URLs, licence terms snapshot URL, file SHA-256s, row counts, validation report reference, start/end timestamps) retained independently of the store.
- Ingestion is **idempotent per run ID** and diff-based (add/change/retire lists, not blind wipe of canonical tier history). Withdrawals from authoritative sources (e.g. ACNC weekly withholding) are applied as explicit retirement/tombstone events within the refresh cycle, while honouring NO OVERWRITE auditability for non-sensitive history — note: legally withheld records are excluded from public/current serving even if historical audit requires tombstone-only retention (steward-approved privacy rule; never retain legally withheld personal details in public graphs).
- **Rollback (`0.9.3`)**: rolling back a bad run = reverting published graph-set pointers to prior run manifest + reverting PostGIS `current_run` reference (or dropping failed run tables) — never manual ad-hoc `DELETE` without manifest.

### MS-7 — Sensitivity and privacy separation physically and structurally
- `sensitivityLevel` (`open`, `restricted`, `aggregated-only`) maps to **separate named graphs and separate PostGIS schemas** (or separate views with row-level security): open query roles do not have SQL grants / SPARQL named-graph permissions on `restricted` graphs/schemas. Application-code filtering alone is not sufficient in production-nucleus (`0.8.2` integration).
- Automated PII / sensitivity gate runs before promotion to any published graph. Small-cell suppression (`k ≥ 5` proposed — confirm at 0.1.5) enforced in code before aggregates are written.

### MS-8 — Coordinated backups and restore drills (C10 / 0.9.1)
- Graph snapshots and PostGIS dumps are taken **by run manifest** so a restore puts both stores at compatible data versions (never restoring one store to a newer date than the other without reconciliation).
- **No production read traffic before at least one documented restore drill on a clean volume passes** (C10). Quarterly restore drills thereafter. L3 retention (`0.9.2`) is configured so short-lived incident reports don't silently bloat backups beyond policy.

### MS-9 — Portability across graph-store engines behind query contract (`0.7.2` link)
- Pipelines emit standard RDF serialisations (Turtle / N-Quads / TriG) and SPARQL 1.1 / Graph Store HTTP operations; PostGIS access uses standard SQL through a single repository module.
- Non-standard vendor extensions (e.g. proprietary reasoning flags, store-specific SPARQL functions) are confined to a **named adapter/config layer** documented in `docs/store-config-notes.md` (or inline `fuseki-config.ttl` documented), never spread through application code — so migrating to another shortlisted store under `0.5.2` does not rewrite pipelines or query clients (`0.8.1` mediation layer recommended for agents rather than exposing raw store endpoints publicly).

### MS-10 — Licence gating enforced in storage layout and publication checks
- Only assertions with an explicitly verified open licence (`licenceStatus` verified, licence URL + version + required attribution recorded) may be published to production read graphs/views.
- Licence-pending or non-open source extracts live **only** in gitignored `data/` and clearly isolated local scratch tables (`scratch_*` prefix, DB roles without public access). A pre-publication check (SQL + SPARQL assertion count check) must assert **zero** production published records with `licenceStatus != verified` or `licence` matching `PENDING_*`/`notspecified`/`3rd party` before promoting a run. Current example to keep out of production publish: `scratch_byron_flood_planning_licence_pending` (`PENDING_CONFIRMATION_DO_NOT_PUBLISH`) and Snowy Valleys Adelong `3rd party licence` GIS.

## 3. Production launch-readiness gates (still open — do NOT block internal production-nucleus build)

These are **not** reopening 0.5.1; they are conditions for turning production-nucleus infrastructure on for external community/public queries and submissions:

| Gate | Ref | Current status (2026-12-31) |
| --- | --- | --- |
| Store-split formal approval & boundary contract | 0.4.2 / 0.4.3 | Draft one-pager `store-split-onepager.md` ready; IT/governance sign-off still open. |
| Promotion policy ratified (thresholds, steward job titles, sensitivity k-threshold, expiry date) | 0.1.5 | Draft `promotion-rules.md` ready; committee ratification open. |
| Temporal authority rule validated with emergency-management stakeholder & SES feed confirmed | 0.2.2 / 0.2.3 / 0.8.3 | Draft `temporal-authority-rule.md` ready (RFS feed verified; open SES machine feed unconfirmed). |
| Pilot scale envelope numbers agreed (max concurrent agents, 3.3 latency target) and environments/promotion path | 0.6.2 / 0.6.3 | **0.6.2 SET (owner confirmed 2026-12-31): 10 concurrent agents, p95 < 5s 3.3 latency, ~2M triple benchmark load.** Still open: 0.6.3 dev/staging/prod environments and promotion path. |
| Platform/hosting/ops stack decisions (hosting, store choice, PostGIS hosting, orchestration, containerisation) | 0.7.1–0.7.5 | Shortlist verified (`graph-store-shortlist.md`); formal store choice & ops owner open. Local compose is dev baseline only. |
| Agent access layer & auth (public read vs mediation API; sensitivity enforcement) | 0.8.1–0.8.4 | Open — do not expose raw local Fuseki/Postgres ports to public internet. |
| Backup cadence, L3 retention, diff rollback cadence | 0.9.1–0.9.3 | Policy days/cadences open; MS-8 restore drill must pass before public launch. |
| Cost envelope & IT/governance package sign-off with named store owners | 0.10.1–0.10.2 | Open. |
| Source licences cleared for all published layers | C3 / 1.2 | Byron bushfire CC BY 3.0 AU and SV FPA CC BY 4.0 verified; **Byron flood polygons licence-pending, SV BPL unresolved, Adelong vectors `3rd party`**. Council emails drafted in `outreach-drafts.md` — send/track replies. |
| Community partner in both test LGAs | 1.5 | Snowy Valleys confirmed (The Resilience Hub Incorporated); **Byron partner still to confirm**. |
