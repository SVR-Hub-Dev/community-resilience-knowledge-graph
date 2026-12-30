# Decision log

Only governance-approved decisions belong here. Provisional development defaults
are marked as such and do not satisfy the formal tasks in `todo-sequence.md`.

| Date | Ref | Status | Decision / default |
| --- | --- | --- | --- |
| 2026-12-30 | 0.4 / 3.x | Provisional dev scaffold | Local dev runs PostGIS 16-3.4 + Apache Jena Fuseki 6.4.0 (built from Maven Central via `Dockerfile.fuseki`; `apachejena/fuseki` on Docker Hub does not exist) via `docker-compose.yml`. Formal store-split approval (0.4) and graph store selection (0.7.2) remain open. |
| 2026-12-30 | 2.1 prep | Provisional | Ontology IRIs use placeholder namespace `https://crkg.example.org/ontology/...` until a canonical namespace is agreed. |
