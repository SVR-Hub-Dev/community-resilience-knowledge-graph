# Promotion rules and trust-tier constitution — DRAFT for ratification

- Covers tasks **0.1.1, 0.1.2, 0.1.3, 0.1.4**. Ratification is task **0.1.5** (human decision group — not yet done).
- Status: **PROPOSED DRAFT**. Numbers in brackets marked *(proposed)* are defaults to test in spike **3.2** before or alongside ratification; per `context.md`, once ratified these rules are immutable without committee decision.
- Proposed review/expiry date on ratification: **[6 months after ratification]** (ratify with a concrete date, e.g. 2027-06-30 — do not ratify without an expiry date per 0.1.5).
- Prefix note: `cr:` below denotes the project namespace IRI (currently placeholder `https://crkg.example.org/ontology/core#` until canonical namespace is agreed).

## One-page constitution

### 1. Trust tiers and authority (inviolable invariants from `context.md`)

- Every assertion is tagged with exactly one authority tier: **L0** (mirrored authoritative state/federal, read-only), **L0.5** (council-level quasi-authoritative hazard mapping, e.g. flood extents / bush fire prone land), **L1** (integrated/derived: canonical spine, cached spatial relations), **L2** (community corrections, exceptions, gaps), or **L3** (incident-time live reports — lowest authority, short retention).
- **Never silently merge tiers.** Every assertion also carries `confidence`, `assertedBy`, `promotionState`, `validFrom`/`validTo` (valid time), transaction time (recorded time), and CC-BY/licence attribution (`0.8.4`).

### 2. Promotion thresholds (0.1.1)

| Transition | Proposed rule (subject to 3.2 spike & ratification) |
| --- | --- |
| **Open (L2) → Staging** (`cr:Staging`) | Automated triage PASS (SHACL + spatial sanity in PostGIS + dedup) **AND ≥2 independent corroborations** *(proposed N=2; "independent" = different organisational provenance, not re-publication of the same upstream record)*. Exception: a verified steward-of-domain direct submission with corroboration count 1 can enter staging flagged `fastTrack`, logged publicly. High-`sensitivity` submissions (§5) **never auto-promote** on corroboration count alone. |
| **Staging → Canonical** (`cr:Canonical`, within its tier's named graph — promotion does **not** turn an L2 claim into L0; see note below) | **Named domain steward sign-off** by job title (role-holder assigned by committee, not hardcoded to a person): the relevant Domain Data Steward (§3). Where the candidate assertion contests an L0/L0.5 assertion, promotion requires **steward sign-off PLUS a second independent reviewer (or governance delegate)** — the L0 assertion is still retained, never overwritten. |
| **L3 (incident-time)** | L3 reports are **never auto-promoted to canonical** on count or votes. During declared incidents they win "current state" queries by the temporal authority rule (`docs/temporal-authority-rule.md`); post-incident they are retained for retention-period audit and only become L2 historical evidence via explicit steward review. |

*Tier note for committee ratification*: "Canonical" is a **promotion state** (`cr:promotionState = canonical`), not a licence to erase which trust tier an assertion came from. An L2 community assertion promoted to canonical remains tagged L2 + `cr:Canonical`, while L0 planning baselines stay L0. Confirm wording in 0.1.5 so it matches `context.md` rule 1 ("Never merge tiers silently") and rule 4 (temporal authority).

**Steward roles by job title (0.1.1 — assign role-holders before ratification):**

- **Spatial & Address Data Steward** — parcels, G-NAF addresses, boundaries, spatial exception triage (job title: *Spatial Data Custodian / GIS Coordinator*).
- **Community Services & Organisations Data Steward** — `cr-service`, `cr-organisation`, staleness/freshness (`lastConfirmed`), non-charity coverage gaps (job title: *Community Services Coordinator / Sector Liaison*).
- **Hazard & Incident Data Steward** — L0.5 hazard layers, L3 feeds, incident-mode declarations (`docs/temporal-authority-rule.md`) (job title: *Emergency Management / Resilience Data Liaison*).
- **Ontology & Rules Custodian** — owns RFC process and schema/promotion-rule change control; **cannot** override promotion evidence alone.

### 3. Conflict rule (0.1.2)

- **Both assertions are always retained**, tagged **`cr:contested`** (via an explicit `cr:Contestation` record linking the conflicting assertion IRIs — also queryable by `cr:contested` property/flag per schema choice in 2.1/2.2). **Never last-write-wins**, never delete or silently overwrite L0 when L2/L3 disagrees (`context.md` NO OVERWRITE).
- **Resolution path owner**: the relevant Domain Data Steward by job title (§2). Escalation: unresolved after **[20 business days — proposed]** or cross-domain conflict → **Governance Committee** (with minutes recorded). Until resolved, both remain queryable and tagged contested.
- **Query/agent contract**: when contested assertions match, the graph/API/skill must return **both**, each with tier, provenance (`assertedBy`, source URL), timestamps (`validFrom`/`validTo`, transaction time), `confidence`, and `cr:contested` status. Incident mode applies temporal authority (`0.2`) on top, explicitly labelled.

### 4. Exception record lifecycle & mandatory feedback (0.1.3, C8)

Lifecycle states (every state transition is an event with timestamp, actor/role, reason code, and feedback to submitter):

`submitted` → `triage` → `corroboration` → `staging` → `promoted` (terminal) **or** `rejected` (terminal) — plus `needs_info` (branch back from triage/corroboration), `withdrawn` (submitter cancels at any non-terminal state), and `superseded` (replaced by newer linked assertion).

| State | Entry condition | Exit condition | Mandatory visible status & feedback to submitter |
| --- | --- | --- | --- |
| `submitted` | Submission received; assigned persistent submission ID | Acknowledged and queued for automated triage | Immediate receipt: ID, timestamp, public status URL (`/submissions/{id}`). Personal data scan runs first (§5). |
| `triage` | Automated triage running | SHACL + PostGIS spatial sanity + dedup pass, or fail/`needs_info` | **Within 48 hours of submission (C8 hard target)** submitter sees `triage_passed` or specific failure reasons (`sh:resultMessage` + plain-English explanation + what to fix). C8 rule: if 3.2 loop exceeds ~48h end-to-end feedback, community channel is treated as failed — pipeline must emit an alert on any item exceeding 48h without a visible status update. |
| `corroboration` | Triage passed | ≥N independent corroborations (§2) or rejection | Live corroboration count, who/what sources corroborated (organisational provenance, respecting sensitivity), and remaining gap. If stalled **>10 business days** *(proposed)*, status explicitly displays `awaiting_corroboration` with option for steward-assisted sourcing (prevents silent rot per C6). |
| `staging` | Corroboration threshold met | Community-verified (`cr:Staging`), queued for steward review | Status `community_verified`; steward SLA timer starts. Display **≥10 business days** *(proposed)* steward review target with visible overdue badge (not silent rejection). |
| `promoted` / `rejected` | Steward decision (+ second reviewer if contesting L0) | Terminal; appeal/re-open creates a **new linked submission** referencing prior ID | Decision outcome + named **job title** of deciding steward + timestamp + structured reason code + human-readable rationale. Rejections state the specific evidence gap (never a bare "rejected"). `rejected` feedback is mandatory and prioritised within 48h of decision (C8 notes service rejections burn partners). |

**Thin-data corroboration rule (Snowy Valleys test LGA — 0.1.1/0.1.4 safeguard)**: in a thin-data LGA where community submission volume is low, reaching `corroboration` must trigger **steward-led corroboration outreach and seeding** (approaching known independent sources, field checks recorded with provenance, or other authoritative open records), **not** a silent reduction of `N` or auto-promotion. Independent means independent provenance: two community submissions repeating the same rumour count as one source. Thin-data regions therefore move through the same promotion gates, with visible corroboration stalls rather than lowered standards.

**Feedback channel rule**: status is visible (a) to the submitter via direct notification/portal and (b) publicly via the submission ID status page (showing only non-sensitive metadata — never exposing restricted data per §5). Thin-data / non-contributing regions get flagged in coverage audits (C4); absence of community submissions in a locality is treated as **unknown, not confirmation of L0** (equity rule in `context.md`).

### 5. Sensitivity axis & personal data prohibition (0.1.4a/b, C5)

**Orthogonal `sensitivityLevel` axis** — independent of authority tier L0–L3 (an L0 government dataset can be non-public/sensitive; an L2 community submission can be fully open):

| `sensitivityLevel` | Meaning & graph handling |
| --- | --- |
| `open` | Publicly servable in the open graph with attribution. Default for public government baselayers and public organisational facts. |
| `restricted` | Held in an **access-controlled named graph** (not exposed via public SPARQL/query endpoints per 0.8.2). Never returned by public agent queries — agents may only report aggregate existence if authorised. |
| `aggregated-only` | Raw/disaggregated values **never enter the graph**. Only aggregate counts/distributions with small-cell suppression (**minimum cell size k ≥ 5** *(proposed)*, steward sign-off required) may enter the graph, tagged with aggregation method and suppression rule. |

**Binding no-personal-data rule (proposed one-line decision for ratification, C5):**

> **"No personal data in the graph, ever: the graph stores assertions about places, organisations, and services — never assertions about identifiable individuals; capability/skills inventories and vulnerability-adjacent information are consent-gated and enter only in aggregated or non-identifying pseudonymised form (and never in publicly queryable form without steward review)."**

Operational enforcement (mandatory before 3.2 runs with real submissions):

1. Automated PII screen at `submitted`/`triage` (regex + field denylist for personal names in person-role fields, personal mobile/email patterns, exact home-address-linked capability claims) routes suspect submissions to `restricted` quarantine — **not** the open graph — for steward purge.
2. Purge path must delete restricted personal submissions from store AND backups on the next scheduled rotation (ties to `0.9.1`/`0.9.2`).
3. Upstream compliance hooks: G-NAF APP requirement + no-mailout restriction; ACNC weekly withholding — honour ACNC removal/withholding signals on each weekly diff (never retain withheld records because "we already mirrored L0 once").

## Sign-off block (to complete at 0.1.5 — leave blank until ratified)

- Decision group chair (job title): ______________________  Date: __________
- Steward role-holders (by job title + current incumbent recorded in governance register, not embedded in code): ______________________
- Ratified review/expiry date: __________  Next review trigger: quarterly release or any change to sensitivity/personal-data handling, whichever comes first.
