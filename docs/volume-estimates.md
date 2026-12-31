# Pilot data volume and scale envelope estimate (Task 0.6.1)

- Estimated on: **2026-12-31** (re-check after G-NAF LGA subset and Snowy Valleys BPL layer are acquired).
- Covers tasks 0.6.1 and inputs to 0.6.2 / 0.7 sizing for **both test LGAs**: Byron Shire (`11350`) and Snowy Valleys (`17080` at selection).
- Scope assumption per task 0.6.1 guidance: **order-of-magnitude accuracy is sufficient** ("wrong-by-2× is fine"); values are labelled **[measured live]** vs **[estimated]** with method. `0.5.1` **decided 2026-12-31: pilot infrastructure is the production nucleus** — with migration safety MS-1..MS-10 applying (`docs/production-migration-safety.md`).
- **`0.6.2` scale envelope (confirmed by project owner 2026-12-31):** max **10 concurrent agent clients**; **p95 < 5s** end-to-end latency for the 3.3 hybrid flood/hazard + service query; 0.7.2 store benchmark test load ~**2M triples** across source/tier-separated named graphs plus real L0.5 layers in PostGIS.

## 1. Entity & geometry counts (raw source rows, PostGIS vs graph)

| Metric | Byron Shire (`11350`) | Snowy Valleys (`17080`) | Source / method |
| --- | ---: | ---: | --- |
| Cadastral lots intersecting LGA boundary | **15,965** | **18,219** | **[measured]** NSW Lot layer 8 spatial query (`esriSpatialRelIntersects`, POST, 2026-12-31). Includes lots crossing LGA boundary so may slightly overcount per-LGA share. |
| Addresses (G-NAF points) | **~15,000–19,000** (central ~17,000) | **~7,000–9,000** (central ~8,000) | **[estimated]** 2021 private dwellings (Byron 15,223 = 12,875 occupied + 2,348 unoccupied; Snowy Valleys 6,478 = 5,671 + 807, verified on QuickStats) + allowance for non-private dwellings, rural/unaddressed vs lot mismatches, and 2021–2026 growth. Exact LGA G-NAF count pending G-NAF extract (national PSV multi-GB; not downloaded yet). |
| Stat Areas (SA1 / SA2) | **~105 SA1 / ~9 SA2** | **~60 SA1 / ~10 SA2** | **[measured]** counts via spatial intersect on `NSW_Administrative_Boundaries_Theme` layers 15 & 14 — **CAVEAT: those layers carry `SA1_MAIN11` (2011 ASGS) codes**, so treat only as order-of-magnitude (~10² SA1s, ~10¹ SA2s per LGA). Current ASGS Ed4 SA1 counts pending ABS Ed4 boundary download. |
| Municipal LGA area | ~568 km² (556 on council site) | ~8,960 km² | **[measured]** outer-ring GDA2020 geometry of LGA layer 8 (approx). |
| Hazard L0.5 polygons — verified open-licence ingested now | **5,440** bushfire features (5,439 non-null polygons loaded) | **2 FPA polygons** (Tumut 1, Tumbarumba 1) | **[measured]** PostGIS tables `l05_byron_bushfire_vegetation`, `l05_snowy_valleys_tumut_fpa`, `l05_snowy_valleys_tumbarumba_fpa`. |
| Other hazard layers identified but not licence-cleared for formal L0.5 | Flood Planning Area **12** (+ Flood Prone Land 4, Future FPL 12 — scratch licence-pending only) | Adelong flood vector GIS (`3rd party licence` — excluded); BPL open polygons **unresolved** | **[measured]** Byron FeatureServer counts; flood portal licence checks. Snowy Valleys BPL feature count **unknown until 1.2 download path resolved** — budget headroom below. |
| Statewide statutory EPI Land Zoning polygons intersecting LGA | **2,386** | **281** | **[measured]** `EPI_Primary_Planning_Layers` MapServer layer 2 spatial count on LGA boundary (CC BY on data.nsw; SRID 4283 → transform on load). |
| Non-spatial — ACNC registered charities | **~80–130** | **~40–60** | **[estimated]** national ~65.3k active ACNC charities (~2.4 per 1,000 residents; ACNC 2025-26 total 66,071 reported by ACNC) scaled by LGA population (36,113 / 14,895) with rural/regional uplift allowance. Exact LGA counts pending ACNC weekly CSV extract (data.gov.au 503 to scripted fetch). |
| Non-spatial — C7 first-wave org type (community/neighbourhood centres) | **~10–20** orgs/services | **~10–20** orgs/services | **[estimated]** order-of-magnitude target for C7 narrow slice (both test LGAs comparable). |
| Non-spatial — broader local community directory | ~50–200 listings (no open bulk dataset; HTML/proprietary dirs) | ~50–150 organisations (sparse HTML/PDF/directory sources) | **[estimated]** order-of-magnitude for full local community-org directory before C7 scaling. |
| Non-spatial — one census datapack slice | **~26,000 attribute values** (~105 SA1 × ~250 selected cells) | **~15,000 attribute values** (~60 SA1 × ~250 selected cells) | **[estimated]** explicit slice: one 2021 Census General Community Profile slice (selected G01–G06 demographics/household cells, ~250 populated cells per SA1) at SA1 grain, CC BY 4.0 (subject to ABS confidentiality random adjustment). SA1 counts are order-of-magnitude from 2011 SA1 layer counts measured above — exact ASGS Ed3 SA1 counts require 2021 census datapack / Ed3 SA1 boundary check (2021 census uses ASGS Ed3, not Ed4 — see `identity-spine.md`). Approx **~2.5 domain triples per cell value** (value + concept/geography link) → **~65k Byron / ~38k SV domain triples** for this slice. |

## 2. Triple-count model (graph store)

**Key modelling assumption (boundary contract `docs/store-split-onepager.md`):** **full polygon geometry stays in PostGIS** and does NOT enter the graph. The graph stores entity IRIs, attributes, relations, licence/provenance, and at most a label-point/centroid WKT for reference (~4 triples). Do NOT mirror full parcel/hazard polygons into RDF.

**Domain triples per entity (before provenance metadata):**
- G-NAF address (components, label, locality/postcode/state links, point ref, LGA relation): **~20 triples**.
- Cadastral parcel (`cadid`, Lot/DP labels, plan, status, point ref): **~15 triples**.
- Hazard / zoning feature (type, category/zone label, source links, point ref): **~12 triples**.
- Organisation: **~20 triples**; service listing (hours, access, contact, eligibility, staleness fields, links): **~25 triples**.

| Scenario | Byron domain triples | Snowy Valleys domain triples | Combined two-LGA domain triples |
| --- | ---: | ---: | ---: |
| **Base scope** (addresses + lots + verified hazard + zoning + C7 orgs/services ~20 services/LGA + one SA1 census datapack slice) | addresses 340k + lots 240k + hazard/zoning ~94k + orgs/services ~1.2k + census slice ~65k ≈ **~0.74M** | addresses 160k + lots 273k + FPA/zoning ~3.4k + orgs/services ~1.2k + census slice ~38k ≈ **~0.48M** | **~1.2M domain triples** |
| **Headroom envelope** (full local org directories ~200/LGA, full ACNC charities, Byron non-open flood layers cleared, Snowy Valleys BPL polygons budgeted at ~10,000 features) | ~0.74M + ~0.06M (wider org directories / cleared flood layers) ≈ **~0.80M** | ~0.48M + ~0.12M (10k BPL headroom × 12) ≈ **~0.60M** | **~1.4M domain triples** |

**Provenance / confidence overhead (directly relevant to 2.2 and 0.7.2):**

If task 2.2 attaches `assertedBy`, `confidence`, `promotionState`, `validFrom`, `validTo` via RDF-star on **every** domain triple, each triple adds **5 metadata triples** → **6× multiplier**:
- Combined pilot triple count under 100% RDF-star on every triple: **~7.2M (base) to ~8.4M (headroom)** triples.

**Recommended alternative (matches `graph-store-shortlist.md` §3):** named graphs per source/run/tier carrying graph-level provenance (~10–20 triples per graph, negligible) plus **RDF-star only on assertions that can be contested or change state** (identity links, tier/contested flags, service status/attributes — roughly ~20–25% of triples) → **~1.4–2× multiplier**, giving **~1.7M (base) to ~2.8M (headroom)** triples total across both test LGAs.

## 3. PostGIS row/geometry count (PostGIS owns geometry)

| Geometry class | Byron rows | Snowy Valleys rows | Notes |
| --- | ---: | ---: | --- |
| Cadastral lot polygons | ~15,965 | ~18,219 | Single statewide parcel table filtered spatially by LGA avoids duplicates at LGA border |
| Address point geometries (for spatial joins) | ~17,000 (est.) | ~8,000 (est.) | `geometry(Point, 7844)` — separate from graph so spatial NN/buffer never runs in SPARQL |
| Hazard + zoning polygons | ~5,440 bushfire + ~2,386 zoning (+12 flood scratch) ≈ **~7,800–7,850** | ~2 FPA + ~281 zoning (+BPL unknown, headroom 10k) ≈ **~300 current / ~10,300 with BPL headroom** | PostGIS only |
| LGA / coverage footprints | ~1–5 | ~1–10 (study areas: Tumut, Tumbarumba, etc.) | Used to compute `coverageUnknown` vs `outsideHazard` |
| **Total PostGIS rows (base current / with headroom)** | **~41,000** | **~26,500 / ~36,500** | Combined **~68,000–78,000 geometry rows** |

## 4. Scale envelope implications for 0.6.2 and 0.7

- **Pilot pair is small for modern triplestores and PostGIS**: even naive 100% RDF-star (~7.2–8.4M triples) is comfortably inside single-node TDB2 or RDF4J LMDB capacity on a modest 4–8 vCPU / 16 GB RAM server (GraphDB Free's 2-concurrency cap is still a licensing/concurrency constraint regardless of triple volume, not a storage limit). Recommended selective-provenance design (~1.7–2.8M triples, ~70–78k PostGIS geometries) is very modest.
- **Spatial hand-off is cheap if indexed**: keep `entity_iri` (unique/btree) and `GIST(geom)` indexes in PostGIS. For 3.3 queries ("which communities exposed to flood lack shelter"), bounding spatial candidates to the LGA or flood envelope via PostGIS first (returning tens–hundreds of IRIs) and then running graph provenance/tier queries on those IRIs should comfortably beat a `<5s` demo latency target — **must be benchmarked in 3.3 on the chosen 0.7 platform (C9)** rather than assumed.
- **Thin-data contrast is structural, not volume-scarcity**: Snowy Valleys has *more* cadastral lots (18.2k vs 16k) and ~half the addresses (~8k vs ~17k), yet only **2 open hazard L0.5 polygons ingested** versus **5,439** in Byron. Graph size therefore scales mostly with uniform baselayers; *uncertainty and coverage gaps*, not missing parcel triples, dominate Snowy Valleys query risk. Size SLAs and evaluation around **coverage transparency and correct gap signalling**, not triple throughput alone.
