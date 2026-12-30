# Cautions

- **Licences & raw extracts (C3):** ACNC/G-NAF and other extracts carry CC-BY
  attribution obligations (per-assertion attribution metadata is mandatory).
  Raw extracts stay in `data/` (gitignored) — never commit them. Commit fetch
  scripts and attribution metadata instead. Verify current licence terms at
  data.nsw.gov.au / data.gov.au before writing ingestion contracts.
- **Tier separation:** never merge trust tiers silently; spatial quantitative
  compute belongs in PostGIS, identity/semantics/provenance in the graph store.
- **Downloadable ≠ open-licensed:** blank `licenseInfo` on council ArcGIS Online items,
  `notspecified` or `lsba` on data.nsw, and `3rd party licence` on the NSW Flood Data
  Portal are not open licences. Maitland's 2025 BPL layer is **CC BY-SA 4.0**
  (ShareAlike obligations, not plain CC BY). ACNC register is **CC BY 3.0 AU**
  (not 4.0). Verify licence + attribution per resource before writing ingestion
  contracts; keep the licence version/URL on every assertion.
- **G-NAF EULA extras:** open G-NAF EULA adds a no-mailout rule (verify mail
  deliverability from a secondary source) and an Australian Privacy Principles
  condition beyond plain CC BY 4.0.
- **ACNC withholding:** ACNC's weekly CSV can retain recently withheld data until
  the next update and some charities can have data withheld. Never treat an L0
  mirror as immune to source deletion/withholding — apply removals on weekly diffs.
- **Non-open service directories:** Healthdirect NHSD bulk/API content is under
  custom non-open terms (`Permitted Purpose` limits); GA's open CC BY 4.0 NHSD
  facilities snapshot is from March 2024 (stale). Third-party community directories
  (`mycommunitydirectory.com.au` etc.) are proprietary — don't scrape as open data.
- **Incident feeds (L3):** RFS GeoJSON/CAP feeds are CC BY 4.0 with a required
  attribution string and 30-min update cadence, but unmapped incidents are placed at
  LGA centroids (never use for spatial distance/intersection), and RFS reserves
  redistribution rights subject to its Warnings Republishers guideline.
- **Line endings:** `.gitattributes` enforces LF; `core.autocrlf input` is set
  locally for this repo so `.ttl` files avoid CRLF contamination.
- **Credentials:** `devonly` in `docker-compose.yml` is local-dev only; use `.env`
  (gitignored) or a secrets manager for anything shared.
