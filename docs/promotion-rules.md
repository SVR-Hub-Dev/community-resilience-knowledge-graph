# Promotion rules

Not yet ratified. Per `context.md`, promotion rules must be written down and are
immutable without committee decision.

Baseline invariants already binding from `context.md` and `todo-sequence.md`:

- Trust tiers (L0, L0.5 council-level quasi-authoritative, L1, L2, L3) are tagged
  on every assertion and never silently merged.
- NO OVERWRITE: L2/L3 assertions create exception records that contest L0
  assertions; both remain queryable with provenance (never last-write-wins).
- Temporal authority rule: during declared incidents, L3 wins for "current state"
  queries and L0 wins for planning baselines (0.2.1 still open for formal rule).
- Every assertion carries confidence, assertedBy, promotionState, valid time,
  and transaction time.

Target pipeline (context.md): open layer → automated triage (SHACL + spatial
sanity + dedup, spike in 3.2) → corroboration (independent sources weighted over
reputation) → staging (community-verified) → canonical (steward/rule promoted).
Every community submission must receive visible status feedback.
