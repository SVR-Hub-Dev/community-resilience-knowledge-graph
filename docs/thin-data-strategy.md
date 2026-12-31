# Thin-data coping strategy — Snowy Valleys test LGA (and sparse LGAs generally)

- Status: project-owner scope decision 2026-12-30 (`context.md` → TEST LGAs). Snowy Valleys is the designated **data-thin test LGA** alongside **Byron Shire** (data-rich baseline). Source facts verified 2026-12-30; re-verify before ingestion contracts (C3).
- Why this test matters: if the SSoT only works where councils publish clean FeatureServers, it systematically serves well-resourced LGAs and either fails or hallucinates "no hazard / no service" in under-documented communities (`context.md` equity rule and key risk; `todo-sequence.md` C4). Snowy Valleys tests whether the architecture and agents stay honest and useful when layers are few.

## 1. Verified baseline coverage contrast (as at 2026-12-30)

| Dimension | Byron Shire (`11350`) — baseline | Snowy Valleys (`17080` at selection) — thin-data test |
| --- | --- | --- |
| Official council open ArcGIS Online Feature Services found | Rich (`Flood Information General` 10 layers, `Bushfire_Vegetation_Categories`, `Community_Layers` 15 layers, `Planning_Layers`, etc.) | **0 found** (`snowyvalleys` searches on AGOL returned only non-council/third-party road or test services) |
| Flood geometry availability | Clean polygon layers: Flood Planning Area (12 features) & Flood Prone Land (4 features) — small, GDA2020 GeoJSON verified; AGOL `licenseInfo` blank (licence check pending) | Township-only study bundles (Tumut, Tumbarumba, Adelong), not LGA-wide. **Tumut & Tumbarumba Figure Layers CC BY 4.0** but 4.35 GB / 802.5 MB ZIPs; **Adelong Flood Planning Area & GIS `3rd party licence`** (non-open for bulk ingest) |
| Bushfire-prone land (BPL) vector | Council BPL/vegetation categories layer open (CC BY 3.0 AU verified, 5,440 features) | **Open polygon download unresolved**: no council open BPL FeatureServer found; statewide Hosted FeatureServer token-protected (`499`) |
| Municipal / non-spatial service data | Open municipal amenity layers (toilets, mobility parking); community service listings mostly HTML/proprietary directory | **No open service dataset found**; community service listings in council web pages / PDFs; proprietary third-party directories not open to bulk scrape |
| Uniform state/national floor (present in both) | G-NAF, Lot cadastre, ASGS, GNB, **EPI Land Zoning (CC BY, verified)** | Same uniform floor — **EPI Land Zoning verified 66 polygons in Tumut bbox** (SRID 4283 GDA94 → transform to 7844), ACNC weekly charity CSV, ELVIS/DEA elevation |
| Governance / boundary stability | Stable Shire LGA identity | **Active de-amalgamation** into former Tumut & Tumbarumba LGAs (referendum passed Nov 2025; transition officer appointed Mar 2026) |

## 2. Core principle: MISSING is NOT ABSENT (open-world honesty)

Under RDF's open-world assumption, a missing polygon means *"we have no assertion"* — never *"this is not hazard-prone"* and never *"no service exists"*. The thin-data strategy makes missingness **first-class queryable data** so every layer of the stack (pipeline, store, agent skill) knows what it cannot see.

### Coverage model in the graph (+ footprint in PostGIS)

For each `(testLGA, expectedLayerType)` — e.g. flood-extent polygons, BPL polygons, community-centre service directory — store a **coverage assertion** (named graph for audit metadata or data layer registry, provenance + `checkedAt` + `validFrom`/`validTo`):

- `cr:coverageStatus` (one of):
  - `completeOpen` — bulk machine-readable layer ingested with verified open licence; coverage footprint ≈ full LGA extent.
  - `partialOpen` — open layer(s) ingested, but spatial footprint covers only part of LGA (e.g., **Tumut & Tumbarumba town flood studies**, not rural/forest hinterland). Record `coveredScopeLabel` (human text like `"Tumut township flood study area only"`) and PostGIS union geometry of study extents in a `layer_coverage_footprint` table (so we can compute *which queried points fall inside vs outside known mapping coverage*).
  - `licenceBlocked` — layer exists/published but licence is non-open (`3rd party licence`, `lsba` where terms restrict reuse, or blank `licenseInfo` before confirmation). Store **metadata & citation only**; do **not** ingest restricted polygons into L0.5. (Report text that is CC BY is a separate source — see §3.)
  - `viewerOrReportOnly` — council maps hazard in interactive viewer or PDF report but no bulk download found. Record viewer/report URL as provenance pointer; no geometry in PostGIS unless explicitly licensed extract.
  - `notFoundPublished` — checked portal(s) and found no published layer (as of `checkedAt` — a dated audit finding, not an eternal claim that none exists). Requires re-check date.
  - `stale` — layer ingested, but source currency exceeds threshold (e.g. study/LEP `CURRENCY_DATE` far older than hazard revision cycle, or service listing `lastConfirmed` beyond C6 window).

**Rule for spatial coverage queries**: when a query asks about hazard exposure for a point/set of points in Snowy Valleys, PostGIS must test **both**:

1. Intersection with available hazard polygons (`ST_Intersects` with ingested L0.5/L1 hazard geometry), AND
2. Containment within the **mapped-coverage footprint** for that layer (`coverage_footprint` polygons for that source's study area, or full LGA polygon only when `coverageStatus = completeOpen`).

Points outside known coverage footprint are classified as **`coverageUnknown`**, **never** `outsideHazard`.

## 3. Fallback and seeding ladder (never hide provenance or tier of fallback)

When a council layer is missing or licence-blocked, walk down this ladder. **Every fallback assertion carries the tier and provenance of the source it actually came from** — a fallback is labelled, not dressed up as equivalent authority (`context.md` rules 1, 2, 5).

### Step A — Use the uniform state/national floor (present in both LGAs)

- **Statutory land-use & environment context (verified open)**: NSW **EPI Land Zoning** (`mapprod3.environment.nsw.gov.au/.../EPI_Primary_Planning_Layers/MapServer/2`, CC BY on data.nsw; transform from GDA94 `4283` to GDA2020 `7844` on load), plus other public EPI protection layers where `Query`/WFS works (check capabilities). Zoning is **not** a flood or bushfire extent — use it for community-land context, never as a proxy labelled hazard.
- **Addresses, parcels, boundaries, localities**: G-NAF (respect EULA mailout/APP rules; honour `geocodeReliability` — gap geocodes aren't parcel points), NSW Lot cadastre (`cadid` — confirm base licence given `notspecified` metadata flags), ASGS Ed4 boundaries, GNB localities / NSW Place Names Theme.
- **Authoritative non-charity / charity organisations**: ACNC weekly register (CC BY 3.0 AU) filtered to the test LGA — remember ACNC is charity-only and withhold rules apply. Use ABN + organisation address to seed organisation identities, not LGA strings.
- **Elevation & watercourse baselines**: ELVIS DEM (`elevation.fsdf.org.au`, verify product licence/CRS) and public hydrography/watercourse layers (SEED/state services where open) — useful for **routing/accessibility context** and **explicitly labelled L1 derived screening heuristics** (see Step C).

### Step B — Extract value from partial local sources precisely and cheaply

1. **Township flood figure ZIPs (Tumut 4.35 GB, Tumbarumba 802 MB — CC BY 4.0)**:
   - Both download URLs (`/related-dataset/.../download/7_figure_layers.zip`) support **HTTP range requests** (verified `206 Partial Content`).
   - Test `remotezip` / `fsspec` range-based ZIP central-directory reading in the pipeline so we fetch **only `.shp`/`.dbf`/`.shx`/`.prj` members needed** (flood extent / planning area polygons) rather than pulling 4.35 GB blindly. If server/range behaviour is flaky, download to gitignored `data/` with resumable range requests and record SHA-256 — **never commit extracts**.
   - Verified prototype results (2026-12-31, `pipelines/range_zip.py` + `pipelines/load_postgis.py`): range reads retrieved `FPA_extent.shp` using **1.6 MB (0.037%)** HTTP bytes for Tumut's 4.35 GB ZIP and **0.87 MB (0.108%)** for Tumbarumba's 802 MB ZIP. Caveats found: Tumut uses **Deflate64 (ZIP compression method 9)** which Python stdlib `zipfile` cannot decompress (prototype extracts a tiny synthetic single-archive containing only selected members via system `7z` — needs `7z` installed); `.prj` CRS is **GDA94 MGA Zone 55 (EPSG:28355)** (transform to `7844` via GDAL/PostGIS); each `FPA_extent.shp` has **1 polygon** (~50.8 km² Tumut, ~3.1 km² Tumbarumba); and most other `.shp` files in bundle are model meshes (`2d_code_*`) or 5 m contours (`*_5000mm_contours.shp`), not flood extents — exact target layer names matter. Confirm `FPA_extent` statutory meaning with Council before treating it as adopted FPA.
   - On ingest, read `.prj` (never assume CRS) and transform explicitly to EPSG:7844 in PostGIS (`ST_Transform` or GDAL), loading tagged `L0.5` (council flood study map, open licence), `validFrom`/`sourceStudyDate`, licence URL, and build a `coverage_footprint` polygon from the study boundary or convex hull of mapped figure study area. **Only the study footprint counts as covered** — do not extrapolate Tumut polygons to Adelong, Tumbarumba, or unmapped villages.
2. **Adelong and licence-blocked GIS (`3rd party licence`)**:
   - **Exclude polygons** from open ingestion until licence terms are obtained in writing.
   - **Use the open CC BY 4.0 study report for qualitative graph assertions**: e.g., an assertion that *"Adelong has a mapped flood planning area defined in the 2025 Adelong FRMS (CC BY report citation)"* stored in the **graph** with provenance, confidence, and `cr:coverageStatus = licenceBlocked` for the polygon geometry. This is a qualitative hazard-context fact, **not** a polygon in PostGIS — tag its spatial joinability as `reportOnly` so the query engine never runs spatial intersections pretending polygons exist (respects store division `context.md` #3: PostGIS owns quantitative geometry).
3. **Resolve statewide BPL gap for Snowy Valleys (open task 1.2)**:
   - Because statutory BPL maps are council-certified and statewide ingestion link on `portal.spatial.nsw.gov.au` requires a token, pursue: (a) direct open download link from council or SEED WFS/export in a browser session (SEED returned 503 to automated CKAN, browser may work), or (b) written council permission/link to council's current BPL dataset. Until resolved, mark BPL `coverageStatus` honestly (`notFoundPublished` / `licenceBlocked` as appropriate after 1.2 check) rather than ingesting unverified third-party ArcGIS Online reuploads of dubious currency and provenance.

### Step C — Derived L1 screening heuristics (explicitly labelled, never promoted to hazard fact)

- Where statutory flood polygons are unavailable in large parts of a thin-data LGA, you *can* compute transparent **L1 derived indicators** in PostGIS — e.g., proximity to mapped watercourses + low local relief from ELVIS DEM (using existing DEM-derived flow accumulation / depression metrics or simple elevation-above-nearest-watercourse bands) — **only if**:
  - every such feature/predicate is tagged `tier = L1`, `method = cr:ElevationProximityHeuristic`, `confidence` set modestly (and formula parameters recorded in provenance),
  - it is presented as **"terrain-based flood-consideration hint (not a mapped or modelled flood extent)"**, never as L0/L0.5 flood mapping,
  - it never overwrites or contradicts L0.5/L0 flood layers (`NO OVERWRITE` — it lives in its own named graph / PostGIS derived layer table with its own version),
  - agents must never state that areas outside the heuristic are "not flood-prone" (false negatives on local flash flooding in steep catchments are real).
- Evaluate during Phase 0.5/3 whether derived heuristics help or confuse stakeholders — if they risk misleading emergency/community users, keep them **internal-only** for steward triage priority rather than user-facing hazard answers.

### Step D — Non-spatial seeding & community corroboration without bias

- **C7 narrow scope first**: pilot **one service type** in BOTH test LGAs — **community / neighbourhood centres** (and their emergency/cooling-centre roles where officially published). This keeps Snowy Valleys and Byron comparable instead of comparing rich Byron breadth against unseeded Snowy Valleys.
- **Seed from ABN + address + direct confirmation**: combine ACNC charity records (ABN-keyed where present — note designated partner The Resilience Hub Incorporated's ABN must be confirmed, and non-charity orgs get local URIs) with local org websites and community partner verification (Snowy Valleys partner: **The Resilience Hub Incorporated**, Batlow). Carry `lastConfirmed` and `validTo` (`cr-service` design 2.1; C6 staleness).
- **Outreach-led corroboration (0.1 rules preserved)**: low submission volume in Snowy Valleys is expected. Trigger steward/partner outreach when items sit in `corroboration` (see `docs/promotion-rules.md` thin-data corroboration rule) — never quietly drop corroboration `N` or treat two copies of the same source as independent corroboration.
- **Equity guard (C4)**: do not let Byron's higher submission volume and reputation scores dominate cross-LGA agent answers or resource allocation. Reputation is not authority; independent provenance outweighs reputation scores (`context.md` promotion pipeline). Run **coverage audits by LGA** comparing what % of populated localities / community-centre candidates are covered vs benchmark.

## 4. Handling Snowy Valleys de-amalgamation cleanly (live boundary churn test)

Snowy Valleys gives the project a live case of `context.md` temporality (`valid time` vs `transaction time`) and identity stability:

1. **Time-version LGA boundaries in PostGIS**: store LGA boundary rows with `lga_code` (`17080`), `lga_name`, `asgs_edition`, `valid_from`, `valid_to` (default open-ended). Do not hardcode `'Snowy Valleys'` or `17080` on `service` or `organisation` rows.
2. **Compute `withinLga` dynamically**: membership of a service/point in an LGA at query time is `ST_Intersects(service_point_geom, lga_boundary_geom valid at :validTime)`. Graph stores the derived relation with `validFrom`/`validTo` + PostGIS run ID (or computes it in the query join), never as an eternal string attribute.
3. **Keep stable identities through split**: a neighbourhood centre's canonical service IRI, ABN, G-NAF address PID, and GNB locality do **not** change when LGA `17080` splits into Tumut and Tumbarumba. Only its LGA membership, source council name (`Snowy Valleys Council` vs successor council), and council dataset endpoint metadata may change — track those as versioned provenance / source custody records (`effectiveFrom`/`effectiveTo`).
4. **Successor mapping on proclamation**: once NSW OLG proclaims the split date and new LGA codes appear in ASGS/NSW Admin Boundaries, add boundary rows for successor Tumut/Tumbarumba LGAs with `validFrom = proclamationDate`, close `valid_to` on `17080` (do not delete historic `17080` geometry — historical queries must still work!), and record successor relationship + area overlap crosswalk in graph.
5. **Source portal metadata drift**: watch for flood/LEP datasets relabelled from `Snowy Valleys Council` to successor councils (`LGA_NAME` field on EPI layers — EPI Land Zoning has `LGA_NAME` attribute which may lag proclamation!). Never use `LGA_NAME` attribute strings as spatial boundary filters — filter spatially by geometry via PostGIS.

## 5. Agent and query contract in thin-data areas (binding via `context.md` operating rules)

For every spatial or mixed graph+PostGIS answer (especially task **3.3**), the API/query layer returns structured metadata alongside results:

```json
{
  "testLga": {"codeAtQueryTime": "17080", "name": "Snowy Valleys"},
  "incidentModeActive": false,
  "temporalAuthorityRuleApplied": "planning baseline: L0/L0.5",
  "layerCoverage": [
    {
      "layerType": "floodPlanningArea",
      "coverageStatus": "partialOpen",
      "coveredScopeLabel": "Tumut and Tumbarumba study areas only; other towns/unmapped areas not covered by ingested open polygons",
      "checkedAt": "2026-12-30",
      "licenceBlockedSubRegions": ["Adelong (3rd party licence GIS — not ingested)"]
    }
  ],
  "unmappedInQueryArea": true
}
```

Required phrasing for agents (enforce in agent skill template and check in 3.3 evaluation):

- **Allowed**: *"Within mapped open flood-planning coverage around Tumut and Tumbarumba, N localities intersect mapped flood layers. Flood-planning polygon coverage is partial in Snowy Valleys (Adelong open vector licence unresolved and other areas not covered), so absence from this list does NOT mean a community is flood-free."*
- **Forbidden**: *"Only Tumut and Tumbarumba have communities exposed to flood in Snowy Valleys"* or any bare list without the coverage caveat when `unmappedInQueryArea` is true.

## 6. Metrics and pass/fail criteria for the Byron vs Snowy Valleys contrast

Run identical queries and pipeline versions against both LGAs (C9: same platform path for both — not a special toy path for Byron):

| Metric | Target / interpretation |
| --- | --- |
| **False "all-clear" rate** in partial/unmapped areas of Snowy Valleys (audit sample of known hazard/uncovered localities) | **0** unqualified "no flood exposure" answers — **hard pass/fail for 3.3**. |
| **Coverage transparency rate** | 100% of answers about partially covered layers include `coverageStatus`, `coveredScopeLabel`, and licence-blocked sub-regions. |
| **Fallback tier accuracy** | 0 assertions where L1 derived heuristics or report-derived qualitative facts are labelled or returned as L0.5 quantitative polygons. |
| **Non-spatial seed & freshness loop** (community centres — C7) | Seed % of identified neighbourhood/community centres with `lastConfirmed` set, and **feedback loop ≤48h** (C8) maintained in BOTH LGAs with unchanged corroboration thresholds. Compare % staleness, not just raw listing count. |
| **Boundary churn resilience (de-amalgamation drill)** | Simulate proclamation date `D` by inserting synthetic/approved successor Tumut & Tumbarumba LGA boundaries valid from `D` in PostGIS: **100%** of existing canonical service/org IRIs survive with no duplicates; pre-`D` historical queries return `17080`, post-`D` queries return successor LGA(s), computed via geometry overlap. |
| **Ingest cost of partial open bundles** | Successfully extract target shapefile members from CC BY flood ZIPs without committing raw data to git; log fetch size vs archive size to prove range-chunk / selective extraction works (target: avoid full 4.35 GB transfer if range ZIP reader works reliably). |

## 7. Immediate next steps (concrete tasks to run)

1. Run task **1.2 (verify)** formally on Snowy Valleys (and Byron) and update `docs/source-inventory.md` with final dated confirmations, including any browser-verified SEED BPL export or council BPL download for Snowy Valleys.
2. Snowy Valleys partner agreement with **The Resilience Hub Incorporated** is **confirmed** (collect ABN/preferred org contact via scope kickoff in Message 4). Run Byron partner outreach (Email 3 in `docs/outreach-drafts.md`) to confirm the second willing partner needed to close **1.5**.
3. ~~Prototype HTTP range ZIP extraction~~ **DONE (2026-12-31)**: `pipelines/range_zip.py` (stdlib + `httpx` + system `7z` for Deflate64) implemented and run against both CC BY archives, extracting `FPA_extent.shp` into gitignored `data/snowy-valleys/` with SHA-256 manifest, and `pipelines/load_postgis.py` loaded them plus Byron bushfire polygons into PostGIS on `localhost:55434` (see README for table names and the non-publishable Byron flood scratch table).
4. Include both test LGAs in **0.6.1** volume estimates and **3.3** demo criteria (already written into `todo-sequence.md`).
