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

1. NO OVERWRITE: L2/L3 assertions create exception records that CONTEST L0
assertions. They never replace them. Both remain queryable with provenance.
2. STORE DIVISION: Graph DB (RDF/OWL, SHACL, SKOS, GeoSPARQL, RDF-star)
owns identity/semantics/provenance/qualitative relations. PostGIS owns all
quantitative geometry (buffers, intersections, routing, NN search).
3. TEMPORALITY: Every assertion carries valid time and transaction time.
Temporal authority rule: during declared incidents, L3 wins for "current
state" queries; L0 wins for planning baselines. State this rule in answers.
4. CONFIDENCE: Every assertion carries confidence + assertedBy + promotion
state. Agents must surface tier and provenance when answering.
5. NON-SPATIAL SCOPE: The graph covers non-spatial data too (services, orgs,
programs, census attributes, events). No personal data in the graph —
community submissions enter as assertions about the world, never about
identifiable individuals (see Cautions C5).

## DATA ENVIRONMENT (NSW/AU)

- Abundant free authoritative baselayers exist: ABS ASGS boundaries + Census,
G-NAF addressing (quarterly), NSW cadastre, ELVIS/DEA elevation & imagery,
SEED environmental portal, ACNC charity register.
- GAP: Flood extents and bushfire-prone-land mapping are council-level in NSW
(Planning Portal). Treat council data as quasi-authoritative (tier L0.5).
- Non-spatial sources: ACNC charity register (ABN-keyed), council service
listings, NSW/federal service directories, ABS census datapacks. No shared
ID scheme exists for services — canonical IDs are our burden.
- Most sources are CC-BY: per-assertion attribution metadata is mandatory.
- Source layers update on schedules (G-NAF quarterly, ASGS ~5-yearly):
diff-based change detection and ID reconciliation are core pipeline duties.

## COMMUNITY-GOVERNED EVOLUTION

- Promotion pipeline: open layer → automated triage (SHACL + domain sanity +
dedup) → corroboration (independent sources weighted over reputation
scores) → staging (marked community-verified) → canonical (steward/rule
promoted).
- Community data categories: spatial corrections; service corrections; gap
reports; local knowledge (informal gathering spots); capability/skills
inventories (consent-gated — see C5); narrative reports.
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
(Non-spatial community data is MORE bias-prone than spatial — see C4.)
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

- Non-spatial rules: never answer service-availability questions without

last-confirmed/validTo surfaced; never mix census aggregates with

individual-level claims; during incidents, "is X open/operating?" answers

from L3, not the L0.5 listing (temporal authority rule, non-spatial

reading).

## KEY RISK (organizational, not technical)

SSoT projects fail on ownership and governance, not technology. Identity

collision handling, feedback latency, representation bias, and ambiguous

promotion rules are the documented failure modes. Plan for paid domain

stewards from the start.

## SEQUENCED TODO

Sequencing principle: irreversible decisions come after evidence gathering —

the most common design mistake is locking the ontology before checking the

data. Items marked (verify) require live checks, not desk reasoning.

Scope amendment (2026-12-30, project owner decision): two complementary test LGAs

replace the single pilot-LGA design: **Byron Shire (`11350`)** (data-rich baseline

pilot) and **Snowy Valleys (`17080` at selection)** (deliberately data-thin test LGA

for sparse-layer coping strategies; also undergoing de-amalgamation into Tumut and

Tumbarumba). Where task text below says "pilot LGA", read as Byron for volume/baseline

sizing (0.6.1), and read as BOTH test LGAs for 1.2 hazard publication checks, 1.5

community partner scans, and 3.2/3.3 decision-forcing demos. Thin-data coping rules

live in `context.md` and `docs/thin-data-strategy.md`.

## Phase 0 — Decisions to lock before anything else

### 0.1 Trust-tier constitution & promotion policy

- [ ] 0.1.1 Write the promotion rules document: thresholds (e.g., N independent

corroborations for community→staging; steward sign-off for

staging→canonical), steward roles and named role-holders (job titles,

not names).

- [ ] 0.1.2 Write the conflict rule explicitly: both assertions retained, tagged

cr:contested, no last-write-wins, resolution path owned by whom.

- [ ] 0.1.3 Define the exception record lifecycle: submission → triage →

corroboration → staging → promotion/rejection, with the mandatory

feedback status at every step.

- [ ] 0.1.4 Extend the policy with two non-spatial additions: (a) a

SENSITIVITY axis orthogonal to authority tier — some community data

(skills/capability inventories, vulnerability-adjacent info) never

enters the open graph, only aggregated/pseudonymised; (b) a one-line

"no personal data in the graph" decision (see C5).

- [ ] 0.1.5 Ratify the one-page policy with the decision group (with an

expiry/review date, since it's provisional).

### 0.2 Temporal authority rule

- [ ] 0.2.1 Draft the rule as an operational statement: "during declared

incidents, L3 wins for current-state queries; L0 wins for planning

baselines" — including how "declared incident" is detected (NSW RFS/SES

feeds?) and how the graph/skill layer knows which mode is active.

Include the non-spatial reading: service/availability questions during

incidents answer from L3.

- [ ] 0.2.2 Identify the emergency-management stakeholder and run a structured

validation interview (bring one concrete conflict scenario to test the

rule against).

- [ ] 0.2.3 Record agreement/disagreement and any modification to the rule in

the decision log.

### 0.3 Test LGA selection (amended 2026-12-30: Byron + Snowy Valleys)

- [x] 0.3.1 Score 3–5 candidate LGAs against the criteria: published

flood/bushfire layers, ≥1 engaged community org, manageable size, data

publication quality. Add one non-spatial criterion: quality/availability

of council service listings. (Done 2026-12-30: 5 candidates scored in

`docs/pilot-lga-shortlist.md`; Snowy Valleys also verified as thin-data

contrast LGA, deliberately selected for low layer count rather than score.)

- [x] 0.3.2 For the top candidate, do a 30-minute portal check that its hazard

layers are actually downloadable (not "available on request"). (Byron bushfire

and flood GeoJSON downloads verified; Snowy Valleys flood study figure ZIP

download endpoints also verified by range request, partial township coverage

and mixed licences documented.)

- [x] 0.3.3 Select test LGAs (scope amended by project owner from "one LGA" to

two complementary test LGAs: **Byron Shire (`11350`)** and **Snowy Valleys

(`17080` at selection)**); record the rejected candidates and why, so

revisiting the choice is easy (`docs/pilot-lga-shortlist.md`).

### 0.4 Store split approval

- [ ] 0.4.1 Prepare a one-pager for IT/governance: why graph (identity,

semantics, provenance) + why PostGIS (quantitative geometry), why one

store fails, and the sync/boundary costs. Note explicitly that the

graph will hold non-spatial data (services, orgs, census attributes) —

PostGIS stays geometry-only.

- [ ] 0.4.2 Identify the decision-maker (and veto-holders) and get formal

sign-off, including who owns each store operationally.

- [ ] 0.4.3 Record the boundary contract: what lives where, what crosses the

boundary (e.g., GeoSPARQL ↔ PostGIS hand-off for spatial queries).

### 0.5 Pilot-vs-production decision

- [x] 0.5.1 Decide explicitly: is the pilot LGA infrastructure a throwaway

spike or the nucleus of production? This drives 0.6 sizing and is

expensive to reverse. **DECIDED 2026-12-31 by project owner: pilot

infrastructure IS the nucleus of production** (recorded in `context.md`,

`docs/production-migration-safety.md`, and `docs/decision-log.md`). Public

launch still subject to launch-readiness gates in section 3 of that doc.

- [x] 0.5.2 If production-nucleus: set a migration-safety constraint (no

schema shortcuts that can't survive scale-up). **Set 2026-12-31: MS-1..MS-10**

in `docs/production-migration-safety.md` (SSoT-minted stable IRIs with

external IDs as temporal properties, RFC versioning + `owl:deprecated`,

transaction-time versioning + atomic named-graph publish, expand–

migrate–contract DDL, explicit CRS + dynamic spatial LGA membership,

diff refresh with run manifests + tested rollback, DB-enforced sensitivity

and licence gates, proven restore drills, portable store adapter layer).

## Phase 0.5 — Infrastructure & deployment decisions

### 0.6 Environments & scale envelope

- [x] 0.6.1 Estimate pilot data volumes: BOTH test LGAs (Byron baseline and

Snowy Valleys contrast — record both layer counts and per-entity geometry/triple

counts): cadastre parcels, G-NAF

points, ASGS areas, hazard layers → rough triple count (graph) and

geometry count (PostGIS). Include non-spatial volumes: council service

listings, ACNC orgs active in LGA, one census datapack slice. One page;

wrong-by-2× is fine, order-of-magnitude is not. (Done 2026-12-31 —

`docs/volume-estimates.md`; live lot/hazard/zoning counts measured, G-NAF

and ACNC LGA counts estimated per order-of-magnitude allowance with

method stated; production-nucleus sizing posture per 0.5.1.)

- [x] 0.6.2 Specify the pilot scale envelope: max concurrent users/agents,

query latency target for the demo in 3.3 (e.g., <5s for the

flood/shelter query). **Set by project owner 2026-12-31:** max **10

concurrent agent clients**; **p95 < 5s** end-to-end latency target for the

3.3 hybrid query; 0.7.2 store benchmark test volume ~**2M triples** in

source/tier-separated named graphs plus real L0.5 layers in PostGIS.

- [ ] 0.6.3 Define environments: dev / staging / production, and the promotion

path between them.

### 0.7 Platform & hosting model

- [ ] 0.7.1 Decide hosting: on-prem vs cloud (considering data residency,

CC-BY redistribution terms, and existing council/organizational hosting

agreements).

- [ ] 0.7.2 Shortlist graph stores that meet the must-haves: RDF-star (or

native reification strategy), SHACL validation, GeoSPARQL support,

named graphs. Decide the graph store. (verify — licensing and

RDF-star/GeoSPARQL support claims change between versions; validate

against current docs when the shortlist is made.)

- [ ] 0.7.3 Decide PostGIS hosting (shared instance vs dedicated; same host

as graph vs separate) and the licensing/ops ownership.

- [ ] 0.7.4 Decide orchestration/ingestion stack: scheduling, diff-based

change detection jobs (G-NAF quarterly, ASGS 5-yearly),

monitoring/alerting.

- [ ] 0.7.5 Decide IaC/containerization baseline (Docker at minimum; compose

vs k8s — default to the simpler option the team can actually operate).

### 0.8 Agent/skill runtime & access layer

- [ ] 0.8.1 Decide how agents/skills reach the stores: direct SPARQL/PostGIS

endpoints, a mediation/API layer, or both. Security and rate-limiting

implications go in the same decision.

- [ ] 0.8.2 Define network exposure: who can query (public read API? internal

only? community portal?), authentication, and abuse controls.

- [ ] 0.8.3 Decide incident-mode switching mechanism (ties to 0.2.1 — flag in

a config store, query parameter, or named graph switch?).

- [ ] 0.8.4 Cross-link to 2.3: attribution metadata (CC-BY) must be servable

through the access layer, not only stored.

### 0.9 Backup, retention & disaster recovery

- [ ] 0.9.1 Define backup cadence for graph + PostGIS, and a tested-restore

requirement (untested backup = no backup).

- [ ] 0.9.2 Define retention policy for L3 incident-time reports (flagged as

an open item in 4.2 — this is where it gets a decision or owner).

- [ ] 0.9.3 Define rollback strategy for ingestion runs (diff-based means you

need a way to undo a bad refresh).

### 0.10 Cost envelope & sign-off

- [ ] 0.10.1 Rough cost the 0.5–0.9 decisions (hosting, licenses if any, ops

hours) — feeds into 4.3 later. (provisional estimate; 4.3 replaces it

with real numbers.)

- [ ] 0.10.2 Get IT/governance sign-off on the full infrastructure decision

set as a package, with an owner for each store.

## Phase 1 — Evidence gathering (verify, don't assume)

- [ ] 1.1 (verify) Source inventory: for each candidate layer (ABS ASGS,

G-NAF, cadastre, ELVIS/DEA, SEED, ACNC) AND each non-spatial source

(full ACNC register extract, council service listings, NSW/federal

service directories e.g. Service NSW / healthdirect, ABS census

datapacks), record: URL, license, update cadence, format, CRS (if

spatial), ID scheme, and a sample extract. Fill the section 7 table

with facts, not recollection.

- [ ] 1.2 (verify) Confirm which hazard layers EACH test LGA (Byron and

Snowy Valleys) actually publishes (flood extents, bushfire-prone land) and their

license/access path. Expect variance council to council. Record Snowy Valleys

partial town-level coverage, `3rd party licence` Adelong GIS, and unresolved open

BPL download path explicitly as coverage status, plus check de-amalgamation impact

on source portal ownership/LGA metadata. (Preliminary live findings in

`docs/pilot-lga-shortlist.md` and `docs/thin-data-strategy.md` — formal task open

until confirmed and dated in source inventory table.)

- [ ] 1.3 Identify the identity-spine candidates: G-NAF IDs for addresses,

ASGS codes for statistical areas, GNB locality names. Check ID stability

across releases (do source IDs persist, or must you reconcile each

refresh?). Non-spatial additions: ABN→ACNC ID for orgs; a canonical

service-ID scheme (none exists externally — we own it); dedup key =

org name + suburb + phone, not geometry.

- [ ] 1.4 Stakeholder map: who owns each module (ABS data ≠ your steward)?

Name a steward per module; write down their data-ownership concerns.

Include a steward for the service/org module.

- [ ] 1.5 Community partner scan in EACH test LGA (Byron AND Snowy Valleys —

both needed to avoid designing feedback loop only for data-rich councils): at least

one org per test LGA willing

to do corrections/validation — spatial AND service data (peak bodies,

neighbourhood centres can validate service listings). Without this,

Phase 3 has no channel. Progress note (2026-12-31): Snowy Valleys half confirmed —

The Resilience Hub Incorporated has agreed (confirmed by project owner); collect ABN

for org record. Still open: one willing partner in Byron Shire before ticking [x].

## Phase 2 — Firm up the design artifacts

- [ ] 2.1 Draft the core ontology modules as actual .ttl with SHACL shapes,

reusing schema.org/GeoSPARQL where possible: cr-core, cr-place,

cr-infrastructure, plus NEW cr-organisation (schema.org:Organization;

ABN-keyed), cr-service (hours, eligibility, cost, accessibility,

languages, contact channels; staleness fields lastConfirmed/validTo),

cr-event (planned + incident events; recurrence and cancellation —

valid-time alone doesn't capture these). cr-population and cr-hazard

gain non-spatial payload (census attributes, severity classes) — no

longer stubs.

- [ ] 2.2 Design the provenance/confidence metadata model (RDF-star pattern

for assertedBy/confidence/promotionState/validFrom/validTo) and

validate it against one real conflict scenario from the pilot LGA —

include ONE non-spatial conflict (e.g., a stale council service

listing contested by a community correction).

- [ ] 2.3 Specify the named graph layout and the ingestion contract (what

provenance metadata every source must supply; CC-BY attribution

fields). Include the staleness contract: every service assertion

carries lastConfirmed; decay scoring is part of the confidence model.

See 0.8.4 for serving requirements.

- [ ] 2.4 Write the exception record pattern: exact structure of a community

assertion contesting an L0 assertion, including corroboration metadata.

Same pattern for spatial and non-spatial assertions.

- [ ] 2.5 Define the agent query contract: default tier, incident-mode

behavior, conflict presentation format. Non-spatial additions: always

surface lastConfirmed for service availability; never mix census

aggregates with individual-level claims; during incidents,

open/operating questions answer from L3.

- [ ] 2.6 Draft the governance charter skeleton: roles, RFC process,

deprecation policy, equity audit cadence, PLUS the personal-data

handling policy and the sensitivity axis (0.1.4). One page each.

## Phase 3 — Prove the risky parts small

- [ ] 3.1 Build a throwaway reconciliation spike: ingest two overlapping

authoritative layers (e.g., cadastre + G-NAF points in the pilot LGA)

into the graph; measure dedup/ID-stability pain. Run on the Phase 0.5

platform decisions (0.7) where possible.

- [ ] 3.1a Build a NON-SPATIAL reconciliation sibling: ingest ACNC register +

one council service directory; measure org dedup pain and service-ID

stability (services die and reappear under new program names — measure

how badly). Same decision-forcing status as 3.1.

- [ ] 3.2 Build a mini promotion pipeline on synthetic + a handful of real

community corrections (from the 1.5 partner): open layer → SHACL triage

→ corroboration → staging. Must include one spatial correction, one

stale-service correction, and one gap report. Time the feedback loop

end to end.

- [ ] 3.3 Run agent query demo answering "which communities in the test

LGA are exposed to flood, and what do we know about shelter capacity?" in BOTH

test LGAs (Byron + Snowy Valleys),

requiring both PostGIS and graph, with tier/provenance AND coverage status surfaced.

SNOWY VALLEYS PASS CRITERION: where flood coverage is partial/licence-limited, the

answer MUST state what is and is not covered and must NOT imply an unqualified

"no communities are exposed to flood"; a wrong "all clear" counts as failure.

ADD a

non-spatial twin: "which services supporting elderly residents operate

in the flood-exposed areas, and how current is that information?" —

proves the graph+PostGIS join on a mixed question (run in both test LGAs, surfacing

service staleness and thin-data coverage). This is your

stakeholder pitch artifact.

- [ ] 3.4 Dry-run an ontology change: deprecate one term, migrate affected

data, measure the pain. Small rehearsal now prevents crisis later.

## Phase 4 — Lock and document

- [ ] 4.1 Fold all verified facts back into the document; demote anything

unverified from "decision" to "assumption with owner + verification

date."

- [ ] 4.2 Resolve every item the design left open: retention policy for L3

(see 0.9.2), reputation weighting formula, funding model for stewards,

personal-data handling policy, sensitivity-axis rules, staleness decay

formula — each needs either a decision or a named owner and deadline.

- [ ] 4.3 Cost the run-state: hosting, ingestion pipeline maintenance,

steward hours (now including a service-data steward). Replaces the

0.10.1 rough estimate. If the number is a surprise, now is the time.

- [ ] 4.4 Write the pilot success criteria and go/no-go review date. Commit to

it. Include non-spatial success criteria: service data freshness

threshold, feedback-loop latency.

## CAUTIONS & FAILURE MODES

Recorded here so they don't get lost. Each caution has an ID; reference the

ID wherever the caution applies.

- C1 — Don't lock the ontology before checking the data. Irreversible

decisions (promotion rules, store split, platform) come after evidence

gathering. If 3.1/3.1a show ID instability, the canonical-ID strategy

changes — no matter how finished the ontology feels.

- C2 — Never merge trust tiers silently, and never last-write-wins on

conflict. Both assertions stay, tagged cr:contested, with tier +

provenance + timestamps. This is the constitution; convenience edits to it

are how SSoT projects die.

- C3 — Verify licenses and coverage claims at data.nsw.gov.au / data.gov.au

BEFORE writing ingestion contracts. Terms change; treat every (verify)

item as stale the moment it's written down, and attach a re-verification

date.

- C4 — Representation bias (operational strategy: `docs/thin-data-strategy.md`,

Snowy Valleys thin-data test LGA). Crowdsourced data underrepresents

non-contributing groups — and non-spatial community data (service

corrections, gap reports) is MORE bias-prone than spatial corrections.

Run coverage audits, flag thin-data regions, steward-source seed the

gaps. A service graph sourced only from the digitally connected describes

the connected, not the community.

- C5 — No personal data in the graph, ever. Community submissions are

assertions about the world, never about identifiable individuals.

Capability/skills inventories and vulnerability-adjacent information are

consent-gated and enter only aggregated/pseudonymised, on the sensitivity

axis (0.1.4). This sentence is worth months: one leak here ends the

project.

- C6 — Staleness is silent rot. A service listing confirmed 18 months ago is

decaying; a parcel boundary stays true. Without lastConfirmed timestamps,

decay scoring, and agents that surface freshness, the service graph is

confidently wrong within six months.

- C7 — Don't import every service directory at once. The failure mode is a

service graph that's 40% stale before the staleness machinery exists.

Pilot one org type (e.g., community centres / cooling centres), get the

freshness loop working, then scale breadth.

- C8 — Feedback loop or nothing. Every community submission gets visible

status, end to end, within ~48h. A rejected correction about a SERVICE

feels personal in a way a geometry correction doesn't — slow or silent

rejection burns the exact partners Phase 3 depends on. If the loop in 3.2

exceeds ~48h, the community channel is dead on arrival.

- C9 — Spikes must exercise the production path. Run 3.1/3.1a/3.2 on the

Phase 0.5 platform decisions (0.7), not on a convenient default. A spike

on throwaway infrastructure proves nothing about the production path.

- C10 — Untested backup = no backup. Restore drills are part of the

infrastructure definition (0.9.1), not an afterthought.

- C11 — Scope creep by data breadth. Each new source/category adds license

verification, stewardship, staleness, and equity-audit load. Add sources

against steward capacity, not against what's downloadable.

- C12 — Keep the simplest operable infrastructure. Default to the

containerization/orchestration option the team can actually run (0.7.5).

A platform nobody can operate is a single point of failure wearing an

HA badge.

## Sequencing logic and flags

- 0.x → 0.5x → 0.6–0.10 → 1.x is the critical chain. Infrastructure sits

between governance and evidence gathering because 0.5 (pilot-vs-production)

and 1.1's source inventory (formats, CRS, volumes) are its key inputs, but

it must be done before Phase 2 — ontology work that assumes an unapproved

store or platform is wasted.

- 0.7.2 (graph store choice) is a two-way dependency with 1.1: the source

inventory tells you what you must ingest; the store shortlist tells you

what you can ingest. Run them in parallel with a check-in point.

- 0.x before 2.x remains critical: ontology and pipeline work is wasted if

promotion rules or the store split are later overturned.

- 1.1–1.3 are the schedule risk. Government portal navigation and license

answers routinely take weeks; start them immediately and parallelize with

0.x and 0.5.

- 3.1–3.3 are decision-forcing experiments, not optional proofs. If the

reconciliation spike shows ID instability, the canonical-ID strategy (2.1)

changes; if the feedback loop exceeds ~48h, the community channel

(Phase 3) is dead on arrival.

- Items marked (verify) depend on external facts that change — treat 1.1–1.2

(and the 0.7.2 store claims) as stale the moment they're written down; add

a re-verification date to each.
