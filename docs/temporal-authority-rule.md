# Temporal authority rule — operational draft (Task 0.2.1)

- Status: **DRAFT for stakeholder validation (`0.2.2`) and decision-log ratification (`0.2.3`)**. Not yet binding as a ratified rule beyond the binding baseline in `context.md` #4.
- Binding baseline from `context.md` #4: *during declared incidents, L3 wins for "current state" queries; L0 wins for planning baselines. State this rule in answers.*
- Verified live sources checked: **2026-12-30** (NSW RFS feeds).

## 1. Operational statement

> **Rule TA-1 (temporal authority):** When `incidentMode` is **active** for a geographic scope (pilot LGA or named incident polygon) and a `validTime` window intersecting "now", any **"current state"** question (What is open right now? Is this service operating now? Where are active hazards/road closures now? Is a facility currently flooded?) resolves current-state facts from **tier L3 assertions with non-expired validity and acceptable freshness**, and answers planning-baseline questions ("What is the statutory/planned flood zone? What is the normal registered service listing?") from **tier L0 (and L0.5 statutory hazard maps)**. The two are never blended into a single unlabelled value: an answer that uses L3 must state that incident mode is active, cite the L3 report time and source, state the temporal rule explicitly, and show the L0/L0.5 baseline alongside where the user is comparing against normal conditions.

## 2. Non-spatial reading (explicitly included per 0.2.1)

- Service **availability / operating status** questions during an active incident are "current state" questions → **L3 wins** over L0 council/ACNC service hours and listings *provided* the L3 assertion is fresh (see freshness rule below) and refers to the same service/site (matched via canonical service ID, not loose name match).
- **L0/L1 fallback with explicit label**: if there is **no fresh L3 report** for a service (absence of evidence ≠ evidence of closure), answer from the latest L0/L1 listing marked with its `lastConfirmed` date and a banner: *"No incident-time report for this service; showing last confirmed normal-hours listing (confirmed {date}). This is not confirmation it is open during the incident."* Never silently fall back (C6 staleness rule).
- Service listing **attributes** like price/eligibility vs **status** like "closed due to flooding": split into separate predicates so an L3 availability override never overwrites L0 eligibility/fee facts in the store (NO OVERWRITE).

## 3. How a "declared incident" is detected and declared

Two independent triggers, **with human authoritative override** (automated feed failure must never trap the graph in the wrong mode):

| Mechanism | Verified source (checked 2026-12-30) | Details & limitations |
| --- | --- | --- |
| **Official automated trigger (proposed L3 event detection)** | NSW RFS **GeoJSON Major Incidents feed** `https://www.rfs.nsw.gov.au/feeds/majorIncidents.json` — **verified HTTP 200** (GeoJSON `FeatureCollection`); also XML `https://www.rfs.nsw.gov.au/feeds/majorIncidents.xml`, CAP `https://www.rfs.nsw.gov.au/feeds/majorIncidentsCAP.xml`, FDR/Total Fire Ban `https://www.rfs.nsw.gov.au/feeds/fdrToban.xml` | Published cadence: **updated every 30 minutes** (per RFS feeds doc page); CRS **WGS84**; licence **CC BY 4.0** with mandatory attribution `'© State of New South Wales (NSW Rural Fire Service). For current information go to www.rfs.nsw.gov.au.'`. **Spatial gotcha documented by RFS**: unmapped incidents are placed at the **LGA centre** and titled `Incident Name (Unmapped Incident)` — **never** use those geometries for spatial proximity/intersection targeting. Also RFS notes location update times can differ from incident detail update times, and RFS "reserve the right to prevent distribution" — review RFS *Guideline for Warnings Republishers* before republishing L3 publicly. |
| **SES flood / severe weather warnings** | NSW SES (`https://www.ses.nsw.gov.au/`) directs public to **Hazards Near Me** app and website; `https://www.rfs.nsw.gov.au/feeds/currentIncidents.json` returned **404** | **Open SES incident JSON/CAP feed NOT confirmed in this check.** Do not design around an unverified SES feed. Action for 0.2.2 interview / 0.7.4: confirm official SES/NSW Emergency feed access terms (or NSW API NSW hazard API subscription terms) with NSW SES. |
| **Authoritative manual declaration (mandatory fallback)** | Human steward declaration via admin tool (not public endpoint) | Incident mode can be **declared, extended, and cleared by the Hazard & Incident Data Steward (job title)** with reference to an official declaration (e.g., NSW SES emergency declaration / RFS emergency warning / council emergency activation). Recorded as a first-class `cr:IncidentDeclaration` entity (`incidentId`, `declaredBy` role, `scopeGeometryRef` in PostGIS, `startTime`, `expectedEndTime` / TTL, `authoritySource`, `provenance`). |

**Proposal for declaration semantics**: automated feeds create **candidate incident signals** (L3 assertions), but `incidentMode` becomes active either (a) by explicit steward declaration referencing an official warning/emergency declaration, or (b) automatically only for emergency-severity alerts from the official feed matching configured severity thresholds (`Alert level = Emergency Warning` in CAP), which is logged for immediate steward review. Threshold rule is configurable and itself ratified at 0.1.5 / 0.2.3.

## 4. Incident-mode switching mechanism (proposed for 0.8.3 — linked decision)

Options evaluated (ties to task `0.8.3`):

| Mechanism | Pros | Cons | Verdict |
| --- | --- | --- | --- |
| **Server-side config/state flag** (`incidentMode` record in governance state / config store, read by all query paths) | Single authoritative switch; all agents see same mode; auditable on/off history; cannot be bypassed by a client omitting a URL param | Requires query service/skill layer to read flag on every request (cache with short TTL ≤30s) | **Recommended primary switch.** |
| Named graph switch (`GRAPH <…/tier/l3>` vs `<…/tier/l0>`) | Physical separation of tiers in store; matches "never merge tiers" | Store alone doesn't know incident state unless query layer injects graph set; SPARQL endpoint users bypassing API get raw graph | Use **as storage/query implementation**, keyed off the server-side flag. |
| Query parameter (`?incidentMode=true`) | Easy to test, explicit per query | Unsafe as sole mechanism: an agent or cached URL forgetting the param during an emergency silently gets planning-baseline data | Only allow an **explicit override for forensics/audit** (`?incidentModeOverride=off` restricted to steward role and logged) — never default-off reliance. |

**Safety properties of the switch (recommended):**

- **Staleness / heartbeat guard**: RFS feed polled every 5 minutes (respecting RFS terms, rate limits, and conditional GET/ETag); alert if feed last-modified age exceeds **60 minutes** (2× documented 30-min update cadence). If incident mode was auto-entered from a feed and feed heartbeat fails, escalate to Hazard & Incident Data Steward immediately rather than silently trusting stale L3 — freshness of L3 is part of the answer metadata.
- **Bounded retention & TTL on incident flags**: every incident-mode activation carries `expiresAt` (default 24h rolling renewal by steward or continuing active official incident feed); expired flags revert cleanly to normal mode with an audit log entry.
- **Explicit answer stamp**: every response carries `{ incidentModeActive, incidentScope, ruleApplied: "TA-1", queriedTiers, asOfTimestamp }`, and human/agent text answers must state the rule in plain language (e.g., *"Incident mode is active: showing current incident reports (L3); normal/planning listings (L0) shown alongside for baseline."*).
- L3 retention window governed by `0.9.2` (short retention — exact days to be set at `0.9.2`; proposal: hot-queryable L3 for 7 days post-incident, archival snapshots only as steward-approved L1 audit records stripped of personal data).

## 5. Test scenario for stakeholder interview (`0.2.2`)

Bring this concrete conflict to the emergency-management stakeholder (recommend pilot LGA context once 0.3.3 is chosen):

- **Scenario A (spatial + non-spatial)**: Council flood map (L0.5) says parcel P is outside 1% AEP flood extent; statutory council service directory (L0) says Community Hall H opens 09:00–17:00 today. During declared flood incident, two community/SES-sourced L3 reports say Hall H is flooded and closed from 06:30, while another L3 report says a nearby hall is open as evacuation centre. Expected answer under TA-1: incident status from fresh L3 ("Hall H reported flooded/closed at {time}"), L0.5 flood zone shown separately as planning baseline ("planning flood map does not show this parcel in 1% AEP zone — L3 incident report overrides for current status only, L0.5 remains planning baseline"), both retained in graph tagged `cr:contested` until steward review (`0.1.2`).
- Questions for stakeholder (`0.2.2` checklist):
  1. Who is authorised in your organisation to declare/end an incident mode for our graph? (Role, 24/7 coverage.)
  2. What feed/dispatch channel is authoritative when RFS and SES warnings disagree or lag field reports?
  3. How stale can an L3 service-availability report be during an incident before you would distrust it? (Propose 2h for community-relayed status, 60 min for feed heartbeat — validate with them.)
  4. Should agents refuse to answer current-status questions when both L0 and L3 are stale during incident mode, or answer with prominent staleness warning? Record answer in 0.2.3.

## 6. Sign-off (complete at 0.2.3 — currently open)

- Stakeholder interviewed (role / agency): ______________________  Date: __________
- Agreement / modifications to TA-1: ______________________
- Recorded in decision log: [ ] not yet recorded (leave unchecked until 0.2.3)
