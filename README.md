# Community Resilience Knowledge Graph (NSW)

Single source of truth for community resilience in NSW, per `context.md`.
Work items are sequenced in `todo-sequence.md`.

**Test LGAs (decided 2026-12-30):** **Byron Shire (`11350`)** (data-rich baseline) and
**Snowy Valleys (`17080` at selection)** (deliberately data-thin LGA to develop and test
sparse-layer strategies; also de-amalgamating into Tumut and Tumbarumba). Thin-data
strategy: `docs/thin-data-strategy.md`. Pilot infrastructure is the **nucleus of
production** (0.5.1 decision 2026-12-31); migration safety rules MS-1..MS-10:
`docs/production-migration-safety.md`.

## Layout

- `docker-compose.yml` — PostGIS 16-3.4 + Apache Jena Fuseki (placeholder pending 0.7.2)
- `ontology/` — `cr-core`, `cr-place`, `cr-infrastructure`, `cr-organisation`,
  `cr-service`, `cr-event` `.ttl` stubs (2.1) + `ontology/shacl/`
- `data/` — local source extracts (gitignored; see `docs/cautions.md`)
- `pipelines/` — ingestion / diff / reconciliation (3.1, 3.1a)
- `queries/` — agent query contract demos (3.3 prototype: `demo_3_3_contract.py` joins
  PostGIS spatial checks with SPARQL provenance and graph-stored `coverageStatus`;
  see `queries/README.md`)
- `docs/` — decision log, promotion rules (draft for 0.1.5), cautions, and verified
  research drafts:
  - `thin-data-strategy.md` (Snowy Valleys sparse-layer strategies, coverage model, de-amalgamation handling, 3.3 pass criteria)
  - `volume-estimates.md` (0.6.1 estimate inputs for both test LGAs — measured counts, triple/PostGIS row projections, RDF-star provenance overhead trade-off)
  - `production-migration-safety.md` (0.5.1 production-nucleus record, 0.5.2 MS-1..MS-10 constraints, launch-readiness gates)
  - `graph-store-spike-results.md` (0.7.2 measured benchmark: Fuseki 6.4 vs RDF4J 6.1 at 2M triples / 10 concurrent clients; reproducible script in `pipelines/bench/`)
  - `outreach-drafts.md` (ready-to-send council licence and community partner drafts)
  - `source-inventory.md` (1.1) and `identity-spine.md` (1.3)
  - `pilot-lga-shortlist.md` (selected test LGAs Byron + Snowy Valleys, verified scores/downloads, non-selected rationale)
  - `graph-store-shortlist.md` (0.7.2 live capability/licence checks)
  - `temporal-authority-rule.md` (0.2.1 draft) and `store-split-onepager.md` (0.4.1 draft)

## Setup (WSL2 / Linux)

Open from the Linux filesystem (not `/mnt/c/...`) via `code .` in WSL. Docker
Desktop must have WSL integration enabled for this distro. Keep raw extracts out
of git (`data/` is ignored) and preserve LF line endings.

### Python environment

Ubuntu system Python is externally managed — always use the project venv:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Select `.venv/bin/python` as the VS Code Python interpreter.

### Stores

```bash
docker compose up -d
```

- PostGIS: `localhost:55434` (user/db `crkg`, password `devonly`, PostGIS extension preloaded;
  host port override via `POSTGRES_PORT` in `.env` — 55434 avoids clashing with 5432)
- Fuseki: `http://localhost:3030` (placeholder store until decision 0.7.2), configured by
  `fuseki-config.ttl` (mounted read-only and run with `--conf /opt/fuseki/config.ttl`):
  persistent TDB2 dataset `/crkg` at `/fuseki/databases` with endpoints
  `/crkg/sparql` (query), `/crkg/update` (update), `/crkg/data` (Graph Store Protocol),
  and `/crkg/shacl` (server-side SHACL validation).

Apache does not publish a prebuilt official Fuseki image on Docker Hub, so
`Dockerfile.fuseki` builds `jena-fuseki-server` 6.4.0 from Maven Central
(checksum-verified against Maven Central) on Java 21. Compose starts a persistent TDB2 dataset at
`/crkg` (stored in the `fuseki-data` volume). Load `cr-core.ttl` with:

```bash
curl -X POST -H 'Content-Type: text/turtle' --data-binary @ontology/cr-core.ttl \
  http://localhost:3030/crkg/data
```

Validate data in `/crkg` against SHACL shapes (shapes are not stored in data):

```bash
curl -s -X POST -H 'Content-Type: text/turtle' --data-binary @- \
  'http://localhost:3030/crkg/shacl?graph=default' <<'TTL'
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
<#TestOntologyTitle> a sh:NodeShape ;
    sh:targetClass owl:Ontology ;
    sh:property [ sh:path dcterms:title ; sh:minCount 1 ] .
TTL
```

(`?graph=` accepts a named-graph URI, `default` for the default graph, or `union` for union of named graphs.) Shapes posted here are not stored in `/crkg`. Core ontology schema/shape changes go through RFC per `context.md`.

Verify PostGIS + PostGIS extension from Python:

```bash
python - <<'EOF'
import psycopg
with psycopg.connect("host=localhost port=55434 user=crkg password=devonly dbname=crkg") as conn:
    print(conn.execute("SELECT PostGIS_Version()").fetchone()[0])
EOF
```

## Git identity & line endings

This clone is configured locally with:

- `user.name = SVR-Hub-Dev`, `user.email = SVR-Hub-Dev@outlook.com`
- `core.autocrlf = input` plus `.gitattributes` (`* text=auto eol=lf`)
- SSH remote `git@github-svr-hub-dev:SVR-Hub-Dev/community-resilience-knowledge-graph.git`

## Data pipelines (local dev)

Prerequisites on host (both already installed here): `7z` (7-Zip, needed to decompress
Tumut's Deflate64 ZIP method 9 members) and `ogr2ogr` (GDAL, converts shapefiles with
datum transform GDA94 MGA55 `EPSG:28355` → GDA2020 `EPSG:7844`). All raw extracts go
into gitignored `data/` and stay out of git.

Selectively extract shapefile members from multi-GB remote ZIPs over HTTP range
requests without downloading the full archive:

```bash
.venv/bin/python pipelines/range_zip.py "<direct-zip-url>" \
  --extract-name "7_Figure_Layers/Figure72_FPA/commondata/FPA_extent.shp" \
  --dest "data/snowy-valleys/tumut-fpa" \
  --licence "Creative Commons Attribution 4.0 International" \
  --licence-url "https://creativecommons.org/licenses/by/4.0/"
```

Measured on the CC BY 4.0 Snowy Valleys flood bundles: Tumut FPA extracted using
**0.037%** of HTTP bytes (~1.6 MB of 4.35 GB); Tumbarumba FPA used **0.108%** (~0.87 MB
of 802 MB). Use `--prj` to inspect projections before loading.

Load Byron and Snowy Valleys layers into local PostGIS (`localhost:55434`):

```bash
.venv/bin/python pipelines/load_postgis.py   # --skip-snowy-valleys to load Byron only
```

Tables created (all geometry SRID `7844`, GiST spatial index, `run_id`, licence and
attribution columns):

- `l05_byron_bushfire_vegetation` — Byron bushfire categories, CC BY 3.0 AU (5,439 of
  5,440 source records have geometry; upstream `OBJECTID=3` has null geometry).
- `l05_snowy_valleys_tumut_fpa` / `l05_snowy_valleys_tumbarumba_fpa` — Snowy Valleys FPA
  polygons, CC BY 4.0, `coverage_status = partialOpen` (township-only coverage).
- `scratch_byron_flood_planning_licence_pending` — Byron flood polygons for **internal
  dev testing only**, licence not yet confirmed: marked
  `PENDING_CONFIRMATION_DO_NOT_PUBLISH`. Never expose this table through public
  endpoints or derived outputs.

## Outreach drafts (licences and community partners)

Ready-to-send review drafts for council licence requests and community partner
outreach (1.5 / C3) are in `docs/outreach-drafts.md`, with verified recipient
addresses and timing notes. Review and send from a monitored project mailbox.

## Toolchain notes

- Host Java is OpenJDK 17, and Fuseki runs in a container so no host JDK is needed
  for the current scaffold. If 0.7.2 selects a host-run JVM graph store (GraphDB,
  RDF4J, etc.), install `openjdk-21-jre` first.
