# Test LGA selection and evidence (Tasks 0.3.1–0.3.3 — decided 2026-12-30)

- Verified on: **2026-12-30**; re-verify portal endpoints and licences before ingestion contracts (C3) and by **2027-03-30**.
- Decision status: **SELECTED by project owner on 2026-12-30** (amending the original single-LGA scope of 0.3.3):
  - **Byron Shire (`11350`)** — **data-rich baseline test LGA** (top-ranked on the standard rubric).
  - **Snowy Valleys (`17080` at selection)** — **data-thin test LGA**, deliberately included *because it has fewer open council data layers*, to develop and test thin-data coping strategies (`docs/thin-data-strategy.md`).
  - Non-selected candidate rationale (Bellingen, Maitland, Bega Valley, Lismore) is retained below so revisiting the choice is easy.
- Caveat on community partnership: scores below reflect **verified presence/activity of community organisations**, not confirmed partnership consent — org willingness per test LGA is still open task **1.5**.

## 1. Standard rubric scores (0.3.1) — five ranked candidates

Five criteria from task 0.3.1 scored 1–5 (unweighted sum /25). Snowy Valleys is added below as the sixth candidate; on the standard "more open layers = higher score" rubric it scores low **by design**, which is why it was selected for the thin-data role.

| LGA | ASGS LGA code | 2021 Census pop (QuickStats) | Approx area (km², GDA2020 boundary) | Hazard layers | Engaged orgs (presence) | Size | Data quality | Service listings | Total |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Byron Shire (A)** — **selected (baseline)** | `11350` | 36,113 | ~568 (council site states 556) | **4** | **4** | **5** | **4** | **3** | **20 / 25** |
| Bellingen Shire (A) — non-selected | `10600` | 13,250 | ~1,603 | **3** | **5** | **4** | **4** | **3** | **19 / 25** |
| Maitland City (C) — non-selected | `15050` | 90,227 | ~393 | **4** | **3** | **4** | **4** | **2** | **17 / 25** |
| Bega Valley Shire (A) — non-selected | `10550` | 35,935 | ~6,285 | **3** | **3** | **2** | **3** | **2** | **13 / 25** |
| Lismore City (C) — non-selected | `14850` | 44,331 | ~1,290 | **2** | **3** | **3** | **2** | **2** | **12 / 25** |
| **Snowy Valleys (A)** — **selected (thin-data)** | **`17080`** | **14,895** | **~8,960** | **2** | **3** | **2** | **2** | **2** | **11 / 25** |

Sources: ABS QuickStats 2021 (`https://www.abs.gov.au/census/find-census-data/quickstats/2021/LGA<code>`; male + female sums, ABS random adjustment applies; Snowy Valleys verified via `LGA17080` = `7,504 + 7,391 = 14,895`, distinct from Snowy Monaro Regional `LGA17040`). Approx areas computed from outer rings of `NSW_Administrative_Boundaries_Theme` layer 8 GDA2020 geometry on 2026-12-30 (Snowy Valleys layer 8 `lganame = SNOWY VALLEYS`, `abscode = 7080` short int vs 5-digit ASGS code `17080`; layer 8 `modifieddate` Sept 2026).

## 2. Selected test LGA #1 — Byron Shire (`11350`) verified evidence

Owner `ras_byron` on `services7.arcgis.com/SqbRuGmmUbhRpdi1`; official Hub (`byron-council.hub.arcgis.com`).

- **Bushfire (download + open licence verified)**: standalone `Bushfire_Vegetation_Categories` FeatureServer (`.../Bushfire_Vegetation_Categories/FeatureServer/1403`, AGOL item `7966ece0b64a41d09e861e757395127f`), **5,440 features**, `Category`, `Guideline`, `LastUpdate` fields. Licence verified on item: **CC BY 3.0 AU** (`https://creativecommons.org/licenses/by/3.0/au/deed.en`), with `accessInformation` noting NSW BFPL collation from council maps certified by RFS (refer to individual LGA BFPL metadata / RFS guide).
- **Flood (download verified; licence confirmation required)**:
  - `Flood_Information_` (`Flood Information General`) FeatureServer has 10 flood layers. Live `Query` counts: layer 51 `Flood Planning Area` = **12 features**; layer 7715 `Flood Prone / Prone Land` = **4 features**; plus `Future Flood Planning Level` (1:100 ARI + 0.5 m + CC to 2100) and model catchments.
  - GeoJSON sample in GDA2020 (`outSR=7844&f=geojson`) returned **HTTP 200** (2 features = 3.36 MB — detailed coastal MultiPolygons; plan PostGIS storage accordingly).
  - **Licence gap (C3)**: item `bb8765da68d84f4bbf4975da86917a67` `licenseInfo` is **blank** (data.nsw CC BY entries exist for North Byron FRMS *reports*, not confirmed for these polygons). Obtain written licence confirmation before ingestion contract.
- **Community orgs**: neighbourhood centres active in Shire (e.g. Mullumbimby Neighbourhood Centre referenced in Dec 2026 community reporting on local service gaps); willingness to partner uncontacted (1.5).
- **Service listings (non-spatial)**: `Community_Layers` FeatureServer (`.../Community_Layers/FeatureServer`) has 15 machine-readable layers of **municipal amenities** (public toilets, mobility parking, bus shelters, beach access — `licenseInfo` blank on item). Community service/org listings rely on HTML web pages / proprietary third-party `mycommunitydirectory.com.au` — no open bulk service CSV found.

### Byron download commands (verified)

```bash
# Bushfire count (5,440) & GDA2020 GeoJSON pages (maxRecordCount=2000, paginate via resultOffset)
curl -s "https://services7.arcgis.com/SqbRuGmmUbhRpdi1/arcgis/rest/services/Bushfire_Vegetation_Categories/FeatureServer/1403/query?where=1%3D1&returnCountOnly=true&f=json"
curl -s "https://services7.arcgis.com/SqbRuGmmUbhRpdi1/arcgis/rest/services/Bushfire_Vegetation_Categories/FeatureServer/1403/query?where=1%3D1&outFields=*&returnGeometry=true&outSR=7844&resultRecordCount=2000&f=geojson"

# Flood Planning Area (12) & Flood Prone Land (4) GeoJSON in GDA2020
curl -s "https://services7.arcgis.com/SqbRuGmmUbhRpdi1/arcgis/rest/services/Flood_Information_/FeatureServer/51/query?where=1%3D1&outFields=*&returnGeometry=true&outSR=7844&f=geojson" -o data/byron-flood-planning-area.geojson
```

## 3. Selected test LGA #2 — Snowy Valleys (`17080`) verified evidence

Why it fits the brief: **very few council-published open spatial layers and sparse non-spatial datasets**, while still having real hazard exposure and identifiable local community organisations. Verified findings:

- **No council open Feature Services on ArcGIS Online found**:
  - ArcGIS Online search `type:"Feature Service"` returned **2** items mentioning `"Snowy Valleys"` (both non-council road-trip datasets from private owner `evenergi`), **4** mentioning `"Tumut"` (dev/test/student services), and **5** mentioning `"Tumbarumba"` (road-project contractor datasets). **Zero Snowy Valleys Council-published open Feature Services found.** Contrast Byron's rich `ras_byron` FeatureServers.
- **data.nsw council datasets are few and mostly agency-licensed**:
  - Organization `snowy-valleys-council` has **20 datasets**: 5 `Creative Commons Attribution`, 15 `Licence Specified by Agency (lsba)`. Almost all are flood study reports/model files (Adelong FRMS inputs/outputs, Tumut/Tumbarumba flood study reports/figure layers). (For context, data.nsw org `byron-shire-council` has 22 datasets — 4 CC BY, 18 `lsba` — because Byron publishes its open GIS on its own ArcGIS Hub rather than data.nsw. So AGOL Feature Services are the sharper contrast metric.)
- **Flood studies on NSW Flood Data Portal — township-only, fragmented licences, heavy bundles**:
  - Org `snowy-valleys-council` has **25 packages** on `flooddata.ses.nsw.gov.au` covering Tumut, Tumbarumba, and Adelong studies (study footprints around towns — **not LGA-wide coverage**, ~8,960 km² LGA is mostly forest/rural/alpine catchments).
  - **Reports are CC BY 4.0** for Tumut (metadata updated 15 Nov 2026), Tumbarumba (25 June 2026), and Adelong FRMS (31 Mar 2025) — open qualitative hazard knowledge exists in reports even where vector licences are closed.
  - **Tumut and Tumbarumba "Figure Layers" are CC BY 4.0** — verified **real ZIP downloads** (via HTTP `Range: bytes=0-63` → status **206 Partial Content**, `Content-Type: application/zip`, magic bytes `PK\x03\x04`) at the `/related-dataset/.../download/7_figure_layers.zip` URLs:
    - Tumut `7_figure_layers.zip`: **4,351,635,799 bytes (~4.35 GB)**
    - Tumbarumba `7_figure_layers.zip`: **802,506,051 bytes (~802.5 MB)**
  - **Portal URL trap**: the CKAN `url` field on those resources is a `/dataset/.../resource/...` **HTML landing page**, NOT the ZIP bytes (returns `text/html`, ~41 KB). The direct ZIP link inside the page uses `/related-dataset/{datasetId}/resource/{resourceId}/download/<filename>.zip`. Pipelines must extract the real download link (or append `/download/<filename>`) and support HTTP range streaming. Contents were subsequently range-inspected on 2026-12-31 via `pipelines/range_zip.py` (see `docs/thin-data-strategy.md`): archives contain shapefiles + TIF rasters across ~100 figure folders (NOT a single flat layer; many `.shp` files are `2d_code_*` TUFLOW meshes or `*_5000mm_contours.shp` 5 m depth contours). Flood Planning Area polygons are at `7_Figure_Layers/Figure72_FPA/commondata/FPA_extent.shp` (Tumut, Deflate64 method 9) and `7_Figure_Layers/Figure70_FPA/commondata/FPA_extent.shp` (Tumbarumba, method 8). CRS verified as **GDA94 MGA Zone 55 (EPSG:28355)** from `.prj` — not GDA2020 — and transformed to EPSG:7844 on PostGIS load. Council confirmation requested in outreach drafts on exact `FPA_extent` meaning.
  - **Adelong flood vector layers are `3rd party licence`**: Adelong `Flood Planning Area` (ZIP ~3.5 MB), `Flood Envelopes`, and `GIS Layers` are all `3rd party licence` — **not open for bulk ingest** without licence agreement (do not pull just because 3.5 MB is small).
- **Bushfire-prone land (BPL) open download unresolved**:
  - Statutory BFPL maps exist for Snowy Valleys (BPL mapping is statutory in NSW; third-party aggregators show extensive BPL cover — treat aggregator figures as non-authoritative). However, no council-published open BPL FeatureServer was found, and the statewide Hosted FeatureServer on `portal.spatial.nsw.gov.au` requires a token (`499`). **Confirming an open licensed BPL polygon source for Snowy Valleys is an explicit gap for task 1.2 / licence outreach** (see fallback options in `docs/thin-data-strategy.md`).
- **Uniform statewide statutory layers DO cover Snowy Valleys (verified fallback floor)**:
  - **NSW EPI Land Zoning** (`https://mapprod3.environment.nsw.gov.au/arcgis/rest/services/Planning/EPI_Primary_Planning_Layers/MapServer/2`): `capabilities: Map,Query,Data`, fields `EPI_NAME`, `LGA_NAME`, `COMMENCED_DATE`, `CURRENCY_DATE`, `LAY_CLASS` (zoning code), data.nsw licence `Creative Commons Attribution` (`environment-planning-instrument-local-environmental-plan-land-zoning`, metadata updated Oct 2026). **Verified query on Tumut bbox returned 66 polygons.** Note service spatial reference is **EPSG:4283 (GDA94)** — transform to GDA2020 (`7844`) on load (~1.8 m datum shift in NSW, do not treat as identical).
  - Also on `Protection/MapServer` (same host): Acid Sulfate Soils, Riparian Lands & Watercourses, etc. (WMS/WFS/ArcGIS REST advertised on data.nsw — verify `Query` capability per layer before relying on REST `query`; use WFS where REST query is disabled).
  - Plus G-NAF, NSW Lot cadastre, ASGS boundaries, GNB localities, and ELVIS/DEA — uniform state/national layers present in both test LGAs.
- **Community organisations and designated partner (1.5)**:
  - **DESIGNATED COMMUNITY PARTNER (project owner decision 2026-12-31): The Resilience Hub Incorporated** — independent, community-led organisation based in **Batlow** (Snowy Valleys Resilience Hub, <https://resiliencehub.org.au/> ), established from Dunns Road Bushfire recovery / Batlow Recovery Centre, using Asset Based Community Development and publishing community Preparedness Guides. Public contact channel: official Contact Us form <https://resiliencehub.org.au/contact-us/> (no public org email/phone in static site HTML). **ABN not yet verified from public records — collect from partner before `cr-organisation` ingestion.** **Partner agreement CONFIRMED by project owner on 2026-12-31** (agreed to act as Snowy Valleys partner for spatial + service validation — Snowy Valleys half of task **1.5** satisfied; collect ABN/preferred org contact for `cr-organisation` record). Full **1.5** remains open only for a confirmed partner in Byron Shire.
  - Other active local organisations (reserve only, not needed for first wave): **Tumut & District Neighbourhood Centre** (`https://tumutdnc.com.au/`, verified ACNC public email `tumutdnc@bigpond.net.au`, ABN `82 232 776 832`).
  - **Community Foundation for Snowy Valleys Region** — `https://cfsnowyvalleys.org.au/` (community foundation serving Snowy Valleys region).
  - Other community activity evidence: local youth/resilience events and post-Black-Summer community recovery networks (Snowy Valleys lost homes and businesses in 2019–20 fires — CSU report cites 186 homes lost across Tumut, Tumbarumba, Adelong, Batlow).
- **Non-spatial service listings**: no open machine-readable community service directory dataset found on Snowy Valleys open data channels; listings live in council web pages / PDFs and proprietary directories — ideal testbed for C7 (pilot ONE org type first, e.g. community/neighbourhood centres, with explicit `lastConfirmed` and steward seeding).
- **Administrative / identity instability — active de-amalgamation (verified on official council page)**:
  - Source: <https://www.snowyvalleys.nsw.gov.au/Council/About-SVC/De-Amalgamation>
  - Constitutional referendum held **29 November 2025**, official Yes result confirmed **16 December 2025** to de-amalgamate back into two councils on the former **Tumut** and **Tumbarumba** boundaries. **Chief Transition Officer appointed March 2026**; Local Government Boundaries Commission report March 2026 exists on OLG site.
  - Proclamation date and successor LGA codes are **not stated on that page** — monitor NSW OLG and council transition site. Consequence for project: Snowy Valleys tests **both** data sparsity **and** LGA boundary/code churn (keyed to `context.md` temporality and 1.3 identity spine).

## 4. Why other candidates were not selected (retained for revisiting)

- **Bellingen (`10600`)** — highest standard-rubric runner-up (19/25) and strongest community-data partner profile (NCOBS, OzGREEN Riverwatch CC BY data). Not chosen in the two-LGA pair because Bellingen's key distinction is *strong* community data production rather than council data-layer sparsity; keep as first reserve if a community-partner conflict arises, or for an optional third non-spatial spike (`3.1a`). Bushfire layer on council open portal unconfirmed.
- **Maitland (`15050`)** — good open BPL 2025 layer but **CC BY-SA 4.0** (ShareAlike), 90k population, weaker open non-spatial service listings, `lsba`/third-party flood GIS models.
- **Bega Valley (`10550`)** — elongated ~6,285 km² coastal area makes 48h community validation slower; sampled FRMP GIS/model files on flood portal are `3rd party licence`.
- **Lismore (`14850`)** — highest flood salience but bulk council layers sit behind IntraMaps / per-property reports, flood portal bulk ZIPs carry `NSW Govt Licence (oeh)` or `3rd party` terms, and Feb 2022 result bundle is 5.73 GB. Revisit if formal council data-sharing arrangement opens bulk layers.

## 5. Follow-up actions (not blockers to recording test-LGA selection)

1. **Licence outreach before ingestion contracts (C3)**:
   - Byron: confirm CC BY terms for `Flood Information General` layers 51 & 7715 (`licenseInfo` blank) and confirm RFS BFPL attribution requirements for item `7966ece0b64a41d09e861e757395127f`.
   - Snowy Valleys: ask council GIS/planning for an open-licensed downloadable **Bush Fire Prone Land** layer and current flood-planning layer terms (and whether Adelong `3rd party licence` GIS can be licensed for open reuse — otherwise keep excluded). Also note who becomes data custodian for shared datasets during **de-amalgamation** (Tumut/Tumbarumba successor councils vs Snowy Valleys Council until proclamation).
2. **Community partner confirmation (1.5)**: Snowy Valleys partner **The Resilience Hub Incorporated — agreement confirmed (2026-12-31)**; collect their ABN and preferred organisational contact (Message 4 in `outreach-drafts.md` is now an optional kickoff/scope-confirmation summary rather than a permission request). Remaining for 1.5 closure: confirm a willing partner in **Byron Shire** (draft candidate: Mullumbimby & District Neighbourhood Centre, `outreach-drafts.md` Email 3). C7 one org type first.
3. **Boundary monitoring**: add a monthly check of NSW OLG proclamations and `snowyvalleys.nsw.gov.au/Council/About-SVC/De-Amalgamation` for split date and successor LGA codes (Tumut / Tumbarumba); update PostGIS boundary valid times and ASGS correspondence on proclamation (do not rename/delete historic `17080` history).
