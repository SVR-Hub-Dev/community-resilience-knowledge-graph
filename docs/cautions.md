# Cautions

- **Licences & raw extracts (C3):** ACNC/G-NAF and other extracts carry CC-BY
  attribution obligations (per-assertion attribution metadata is mandatory).
  Raw extracts stay in `data/` (gitignored) — never commit them. Commit fetch
  scripts and attribution metadata instead. Verify current licence terms at
  data.nsw.gov.au / data.gov.au before writing ingestion contracts.
- **Tier separation:** never merge trust tiers silently; spatial quantitative
  compute belongs in PostGIS, identity/semantics/provenance in the graph store.
- **Credentials:** `devonly` in `docker-compose.yml` is local-dev only; use `.env`
  (gitignored) or a secrets manager for anything shared.
- **Line endings:** `.gitattributes` enforces LF; `core.autocrlf input` is set
  locally for this repo so `.ttl` files avoid CRLF contamination.
