# Pilot LGA shortlist (Tasks 0.3.1 and 0.3.2 — evidence + recommendation)

- Verified on: **2026-12-30**; re-verify portal endpoints and licences before final selection (0.3.3) and ingestion contracts (C3).
- Status: **recommendation only**. Formal LGA selection (`0.3.3`) is a human decision and is deliberately left unchecked in `todo-sequence.md`.
- Community partnership willingness (`≥1 engaged community org` criterion) is scored on **verified presence/activity evidence** below; actual willingness must be confirmed in task **1.5** via stakeholder contact. Presence of an org on a directory does not equal consent to participate.

## 1. Scoring rubric (0.3.1)

Five criteria from task 0.3.1, each scored 1 (poor/unverified) to 5 (strong/verified). Unweighted sum out of 25 for ranking transparency.

1. **Hazard layers (flood + bushfire)** — published AND downloadable as clean layers, with licence clarity (L0.5 council-level data).
2. **Engaged community orgs** — presence and evidence of active community/data contribution (`≥1` org; non-spatial orgs count).
3. **Manageable size** — area and population balance for 48h feedback and stewardship.
4. **Data publication quality** — machine-readable endpoints, attributes, provenance, licence metadata completeness.
5. **Council service listings (non-spatial)** — quality/availability of community service listings (not just municipal bins/toilets).

## 2. Scores and verified evidence

| Rank | LGA | ASGS LGA code | 2021 Census pop (QuickStats) | Approx area (km², GDA2020 boundary) | Hazard layers | Engaged orgs | Size | Data quality | Service listings | Total |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **1** | **Byron Shire (A)** | `11350` | 36,113 | ~568 (council site states 556) | **4** | **4** | **5** | **4** | **3** | **20 / 25** |
| **2** | **Bellingen Shire (A)** | `10600` | 13,250 | ~1,603 | **3** | **5** | **4** | **4** | **3** | **19 / 25** |
| 3 | Maitland City (C) | `15050` | 90,227 | ~393 | **4** | **3** | **4** | **4** | **2** | **17 / 25** |
| 4 | Bega Valley Shire (A) | `10550` | 35,935 | ~6,285 | **3** | **3** | **2** | **3** | **2** | **13 / 25** |
| 5 | Lismore City (C) | `14850` | 44,331 | ~1,290 | **2** | **3** | **3** | **2** | **2** | **12 / 25** |

Sources for population: ABS QuickStats 2021 for LGA11350, LGA10600, LGA10550, LGA14850, LGA15050 (`https://www.abs.gov.au/census/find-census-data/quickstats/2021/LGA<code>`; male + female sums, subject to ABS random adjustment). Approx areas computed from outer rings of `NSW_Administrative_Boundaries_Theme` layer 8 GDA2020 geometry on 2026-12-30 (order-of-magnitude check; do not use Web Mercator `Shape__Area`).

### Evidence notes per candidate

- **Byron (`11350`)** — owner `ras_byron` on `services7.arcgis.com/SqbRuGmmUbhRpdi1`:
  - **Flood**: `Flood_Information_` (`Flood Information General`) FeatureServer has 10 flood layers. Verified live counts and `capabilities: Query`: layer 51 `Flood Planning Area` = **12 features**; layer 7715 `Flood Prone / Prone Land` = **4 features**; also `Flood Model Catchment` layers, `Future Flood Planning Level` (1:100 ARI + 0.5m + CC to 2100). Sample GeoJSON download (`outSR=7844&f=geojson`) returned **HTTP 200** (2 MultiPolygons = 3.36 MB — complex detailed coastline geometry; plan PostGIS storage/simplification accordingly). **Licence gap**: item `bb8765da68d84f4bbf4975da86917a67` `licenseInfo` is blank (data.nsw has CC BY on North Byron FRMS *reports*, not verified on these polygon layers).
  - **Bushfire**: standalone `Bushfire_Vegetation_Categories` FeatureServer (`.../Bushfire_Vegetation_Categories/FeatureServer/1403`, item `7966ece0b64a41d09e861e757395127f`) has **5,440 features**, `Category` + `Guideline` + `LastUpdate` fields. Item licence verified: **CC BY 3.0 AU** (`https://creativecommons.org/licenses/by/3.0/au/deed.en`), attribution note referencing collated NSW BFPL council maps (RFS certification caveat).
  - **Community orgs**: multiple neighbourhood centres serve the Shire (e.g. Mullumbimby Neighbourhood Centre active in Dec 2026 community reporting on local health/service gaps). Partnership willingness not yet contacted (task 1.5).
  - **Service listings**: `Community_Layers` FeatureServer (15 layers) is machine-readable but covers municipal infrastructure (public toilets, mobility parking, bus shelters, beach access), not a full community service directory. Community service listings on council web pages / third-party `mycommunitydirectory.com.au` (proprietary licence; search snippet showed sparse category count `Community & Neighbourhood Centres (0)`). Byron council home page verified 556 km² area.

- **Bellingen (`10600`)** — owner `bellingengisadmin` on `services7.arcgis.com/kkiBaYsUIhK1wEpz`, Open Data Hub `https://data-bellingen.opendata.arcgis.com/`:
  - **Flood**: `Lower_Bellinger_and_Kalang_Rivers_Floodplain_Risk_Management_Study` FeatureServer (item `b44a6c9fd390412491eef33ae10f36ea`) is directly downloadable and rich in provenance attributes. Layer 6 `Flood Planning Area - Levels` = **306 polygons** (`Reference`: Nov 2021 FRMS, `Level_FPA`, `Commencement_Date`), GeoJSON sample verified HTTP 200; layers 2–7 cover 5y/5%/1% AEP, hydraulic categorisation, PMF.
  - **Bushfire**: **not confirmed** on council's open portal — zero bushfire-titled items among `bellingengisadmin`'s 69 public ArcGIS Online items. Flood GIS models on flood portal/data.nsw are largely `lsba` (Licence Specified by Agency) or `3rd party licence` (e.g. Dorrigo FRMS models); `licenseInfo` is blank on the FRMS AGOL item. This keeps hazard score at 3.
  - **Community orgs — strongest verified evidence**:
    - **Neighbourhood Centres of Bellingen Shire Inc** (`https://www.connecting.org.au/`, ABN `46 636 213 835` verified on ACNC register).
    - **OzGREEN Riverwatch** — community water-quality data `2017 to current` published by OzGREEN as **CC BY 4.0 CSV** on data.nsw (metadata updated 2026-02-11). A local community organisation already publishing open, versioned data is an unusually strong candidate for a feedback/reconciliation partner.
    - Council Community Directory documented at ~95–100 community organisations (IP&R operational plan reports and 2021 council news launch).
  - **Service listings / access**: community directory is online/printable HTML rather than verified open CSV; `www.bellingen.nsw.gov.au` returned **HTTP 403** to automated fetch — ingestion from council HTML would need publisher-sanctioned access.

- **Maitland (`15050`)**:
  - **Bushfire**: `Bush_Fire_Prone_Land_2025` FeatureServer on `services5.arcgis.com/pnuI4NiWs24DbU3q` (owner `gis.maitland_MaitlandCC`) is open and queryable: **1,361 features**, fields `Category`, `Guideline`, `StartDate`, `LastUpdate`. Explicit `licenseInfo`: **CC BY-SA 4.0 International** (`© Maitland City Council 2025` and `© NSW Spatial Services 2025`) — **ShareAlike**, so flag licence compatibility before adapting/merging.
  - **Flood**: `Maitland - Floodplain Risk Management Plan` on data.nsw is CC BY (report), but flood GIS/model studies on the flood portal (`Lochinvar`, `Maitland and Lorn Levee`, etc.) are predominantly `lsba` or `3rd party licence`.
  - **Data quality**: official hub `https://maps-maitlandcc.hub.arcgis.com/`; Maitland AGOL items have explicit licence/copyright strings (better licence metadata hygiene than Byron/Bellingen items). Large population (90,227) in compact area (~393 km²).

- **Bega Valley (`10550`)**:
  - Strong bushfire relevance (2019–20 Black Summer) and active local recovery context, but council BPL open FeatureServer was not verified in this pass. Bega and Brogo Rivers FRMP GIS/model/DEM resources on the flood portal are all tagged `3rd party licence` in our sample. Large dispersed coastal LGA (~6,285 km²) makes rapid community field validation and 48h feedback harder.

- **Lismore (`14850`)**:
  - Highest-profile flood case (Feb 2022 disaster: 33 matches on flood portal including Lismore FRMS/TUFLOW and Feb 2022 post-event results), **but bulk open hazard layers are weak**:
    - Council hazard mapping is delivered via **IntraMaps interactive viewer** and **per-property Flood Reports** (verified council pages), not a clean open bulk polygon layer.
    - Flood portal Lismore GIS outputs are tagged `NSW Govt Licence` (`oeh`, no licence URL) or `3rd party licence`; `Lismore February 2022 Flood Results` ZIP is **5.73 GB** of model results (5,732,210,382 bytes listed in CKAN).
    - Aggregator `publicdata.au` counts only 16 Lismore datasets on data.nsw/SEED with 2 open-licensed (secondary source — spot-check before quoting externally).

## 3. Task 0.3.2 — Live download check on top candidate (Byron)

Result: **Byron's hazard layers are genuinely downloadable now — NOT "available on request"**, via unauthenticated ArcGIS FeatureServer queries. However, one licence check remains open for the flood layer before an ingestion contract.

### Bushfire layer (licence CC BY 3.0 AU + download verified)

```bash
# Count: verified {"count": 5440}
curl -s "https://services7.arcgis.com/SqbRuGmmUbhRpdi1/arcgis/rest/services/Bushfire_Vegetation_Categories/FeatureServer/1403/query?where=1%3D1&returnCountOnly=true&f=json"

# GeoJSON download in GDA2020 (use resultOffset pagination, maxRecordCount=2000)
curl -s "https://services7.arcgis.com/SqbRuGmmUbhRpdi1/arcgis/rest/services/Bushfire_Vegetation_Categories/FeatureServer/1403/query?where=1%3D1&outFields=*&returnGeometry=true&outSR=7844&resultRecordCount=2000&f=geojson"
```

### Flood layer (download verified; licence confirmation action required)

```bash
# Flood Planning Area count: verified {"count": 12}
curl -s "https://services7.arcgis.com/SqbRuGmmUbhRpdi1/arcgis/rest/services/Flood_Information_/FeatureServer/51/query?where=1%3D1&returnCountOnly=true&f=json"

# Full GeoJSON download in GDA2020 (verified HTTP 200, Polygon + MultiPolygon)
curl -s "https://services7.arcgis.com/SqbRuGmmUbhRpdi1/arcgis/rest/services/Flood_Information_/FeatureServer/51/query?where=1%3D1&outFields=*&returnGeometry=true&outSR=7844&f=geojson" -o data/byron-flood-planning-area.geojson
```

(The `data/` directory is gitignored — extracts stay out of git.)

## 4. Rejected / non-selected candidates rationale (preparation for 0.3.3)

To record under 0.3.3 once the decision group selects (do not delete this table if choice changes):

- **Bellingen (runner-up, #2)** — would be the preferred pivot if community-partner depth outweighs bushfire layer availability, or as a non-spatial sibling test area for `3.1a`. Rejected as first pilot only because council bushfire layer on open portal is unconfirmed and council HTML endpoints block simple scripted fetches (403). **Valuable hedge**: NCOBS + OzGREEN are immediately credible community-partner contacts.
- **Maitland (#3)** — rejected on large population (90k), weaker non-spatial community-service dataset availability, and CC BY-SA 4.0 ShareAlike obligation on BPL layer plus `lsba`/`3rd party` flood GIS licences. Good candidate for a licence-metadata comparison test.
- **Bega Valley (#4)** — rejected on geographic dispersal (~6,285 km² coastline) relative to 48h community feedback loop and predominantly third-party flood model licensing.
- **Lismore (#5)** — rejected despite highest flood-salience because clean bulk flood layers are behind IntraMaps/property reports and flood portal bulk GIS bundles carry `oeh`/`3rd party` licences and multi-GB model payloads (5.73 GB). Revisit Lismore later once stakeholder/data-sharing arrangements with council exist — Lismore is high value precisely where formal council partnership unlocks non-public-friendly bulk exports.

## 5. Actions that still need humans

1. **Decision group**: confirm pilot LGA (`0.3.3`) — recommendation: **Byron Shire (`11350`)**, with **Bellingen (`10600`)** retained as the partner-rich fallback.
2. **Licence check (C3)** before ingestion contract: email Byron Council (`council@byron.nsw.gov.au` / GIS team) asking for explicit CC BY 4.0 licence confirmation for `Flood Information General` layers (`Flood Planning Area`, `Flood Prone / Prone Land`), and confirming whether Bushfire Vegetation Categories on their Hub is covered by the CC BY 3.0 AU statement on item `7966ece0b64a41d09e861e757395127f` (plus required RFS BFPL attribution notice from `accessInformation`).
3. **Community partner outreach (1.5)**: approach ≥1 neighbourhood/community organisation (Byron: Mullumbimby-area neighbourhood/community hub; hedge: Neighbourhood Centres of Bellingen Shire and OzGREEN) to test willingness to validate both spatial and service data.
