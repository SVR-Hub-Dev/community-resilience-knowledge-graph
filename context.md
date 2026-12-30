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
  thin-data regions, run coverage audits, steward-source seed the gaps.
- Licenses and coverage claims MUST be verified at data.nsw.gov.au /
  data.gov.au before ingestion contracts are written (terms change).

## AGENT OPERATING RULES

- Query canonical by default; lower tiers only when explicitly requested or
  when incident mode is active.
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
