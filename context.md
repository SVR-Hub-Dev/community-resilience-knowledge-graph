# PROJECT CONTEXT — Community Resilience Knowledge Graph (NSW)

## OBJECTIVE

Design and govern a single source of truth (SSoT) for community resilience in
New South Wales: a knowledge graph integrating authoritative government data
with community-contributed ground truth, consumable by AI agents and skills.

## CORE ARCHITECTURAL DECISIONS (binding)

1. TRUST TIERS: All data is tagged by tier. Never merge tiers silently.
   - L0: Mirrored authoritative state/federal sources (read-only, full provenance)
   - L1: Integrated/derived (canonical identity spine, cached spatial relations)
   - L2: Community layer (corrections, exceptions, gaps)
   - L3: Incident-time reports (live, lowest authority, short retention)
2. NO OVERWRITE: L2/L3 assertions create exception records that CONTEST L0
   assertions. They never replace them. Both remain queryable with provenance.
3. STORE DIVISION: Graph DB (RDF/OWL, SHACL, SKOS, GeoSPARQL, RDF-star)
   owns identity/semantics/provenance/qualitative relations. PostGIS owns all
   quantitative geometry (buffers, intersections, routing, NN search).
4. TEMPORALITY: Every assertion carries valid time and transaction time.
   Temporal authority rule: during declared incidents, L3 wins for "current
   state" queries; L0 wins for planning baselines. State this rule in answers.
5. CONFIDENCE: Every assertion carries confidence + assertedBy + promotion
   state. Agents must surface tier and provenance when answering.

## TEST LGAs (project-owner scope decision 2026-12-30)

Two complementary test LGAs replace a single-pilot design; they are chosen as
contrasts, not ranked against one another:

- **Byron Shire (ASGS LGA code `11350`)**: data-rich baseline test LGA. Rich council
  FeatureServers, downloadable CC BY bushfire-prone-land layer, open municipal
  amenity layers. Baseline for pilot volume estimates (0.6.1).
- **Snowy Valleys (ASGS LGA code `17080` at selection)**: deliberately data-thin test
  LGA — very few council-published open spatial layers, partial township-level flood
  studies with fragmented licences, and sparse machine-readable community service
  listings. Purpose: develop and test strategies for coping with sparse data layers
  (`docs/thin-data-strategy.md`), where data-poor councils otherwise get either
  confident wrong answers or excluded from SSoT benefits.
- **Snowy Valleys de-amalgamation (in progress at 2026-12-30)**: council resolved to
  de-amalgamate; referendum passed 29 Nov 2025 (confirmed 16 Dec 2025); Chief
  Transition Officer appointed March 2026 to split back into **Tumut** and
  **Tumbarumba** LGAs. Proclamation date/new LGA codes must be monitored via NSW OLG.
  LGA boundaries and LGA codes are therefore time-varying (`validFrom`/`validTo`):
  never store a static LGA code or council name as the sole identity of a service,
  organisation, or place. Anchor identity on canonical URIs + address/locality/ABN
  and compute `withinLga` dynamically via PostGIS at query valid time.

## PRODUCTION POSTURE (0.5.1 decision 2026-12-31)

Pilot infrastructure IS the **nucleus of production** (project-owner decision,
task 0.5.1). Migration safety is therefore mandatory from the start (task 0.5.2):
no identity, schema, or store shortcuts that cannot survive scale-up or engine
upgrade. Binding rules MS-1..MS-10 are written down in
`docs/production-migration-safety.md`; highlights:
- Canonical entity IRIs never encode mutable attributes (LGA code, council name,
  postcode, suburb string) or unverified-persistence external IDs. External IDs
  (G-NAF PID, `cadid`, ABN, ASGS code) attach as time-bounded identifier properties
  on stable SSoT-minted entity IRIs; split/merge lineage explicit, history kept.
- Core ontology changes via RFC with `owl:deprecated` across N releases; PostGIS
  schema changes follow expand–migrate–contract; no in-place destructive rewrites
  of assertion history (transaction-time versioning + `run_id`).
- Named-graph staging → validate → atomic publish for graph loads; idempotent diff
  refresh with run manifests and manifest-based rollback; coordinated graph+PostGIS
  backups proven by restore drills (C10) before public traffic.
- Sensitivity separation by named graph and PostGIS schema grants (not just query
  filters); licence-gate check before publishing any run (no unverified licences).

Production-nucleus architecture does NOT waive external launch-readiness gates
(licences C3, 0.1.5 policy ratification, 0.2 temporal rule sign-off, 1.5 Byron
partner, 0.7 platform and 0.8/0.9 access & backup decisions).

## DATA ENVIRONMENT (NSW/AU)

- Abundant free authoritative baselayers exist: ABS ASGS boundaries + Census,
  G-NAF addressing (quarterly), NSW cadastre, ELVIS/DEA elevation & imagery,
  SEED environmental portal, ACNC charity register.
- GAP: Flood extents and bushfire-prone-land mapping are council-level in NSW
  (Planning Portal). Treat council data as quasi-authoritative (tier L0.5).
- Most sources are CC-BY: per-assertion attribution metadata is mandatory.
- Source layers update on schedules (G-NAF quarterly, ASGS ~5-yearly):
  diff-based change detection and ID reconciliation are core pipeline duties.

## COMMUNITY-GOVERNED EVOLUTION

- Promotion pipeline: open layer → automated triage (SHACL + spatial sanity +
  dedup) → corroboration (independent sources weighted over reputation scores)
  → staging (marked community-verified) → canonical (steward/rule promoted).
- Ontology changes: RFC-style proposals, committee review, quarterly releases,
  deprecation policy (old terms live N releases with owl:deprecated).
- New community terms enter a SKOS extension vocabulary; only durable terms
  enter the core ontology.
- Feedback loop is mandatory: every community submission gets visible status.

## GOVERNANCE PRINCIPLES

- Promotion rules are written down and immutable without committee decision.
- Conflicts: keep both assertions, tag contested. Never last-write-wins.
- Equity: crowdsourced data underrepresents non-contributing groups; flag
  thin-data regions, run coverage audits, steward-source seed the gaps. Snowy
  Valleys is the designated thin-data test LGA for these mechanisms.
- Thin-data rule (MISSING is NOT ABSENT): unpublished, licence-blocked, viewer-only,
  or partially covered layers are explicit coverage assertions (`coverageStatus` +
  spatial coverage footprint), never evidence that no hazard or no service exists.
  Do not lower promotion/corroboration rules silently to compensate for low
  submission volume in a thin-data LGA — use steward-seeded sources, independent
  corroboration still defined by 0.1, and visible data-gap caveats.
- Licenses and coverage claims MUST be verified at data.nsw.gov.au /
  data.gov.au before ingestion contracts are written (terms change).

## AGENT OPERATING RULES

- Query canonical by default; lower tiers only when explicitly requested or
  when incident mode is active.
- Surface layer-coverage status alongside tier/provenance in partial or thin-data
  regions. Never phrase an absence inside partial coverage as "no communities are
  exposed to hazard"; phrase as "none found within mapped coverage (coverage is
  partial: ...)". See `docs/thin-data-strategy.md`.
- When assertions conflict across tiers, present both with tier + provenance
  - timestamps; never silently resolve.
- Spatial compute goes through the geometry skill (PostGIS), not the graph.
- Schema edits to the core ontology are out of scope for agents; propose via
  the ontology RFC process.

## KEY RISK (organizational, not technical)

SSoT projects fail on ownership and governance, not technology. Identity
collision handling, feedback latency, representation bias, and ambiguous
promotion rules are the documented failure modes. Plan for paid domain
stewards from the start.
