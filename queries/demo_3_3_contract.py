"""Run the task 3.3 agent query-contract demo across PostGIS (geometry) and Fuseki (provenance/coverage)."""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from urllib.parse import quote

import httpx
import psycopg

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "queries"

FUSEKI_BASE = "http://localhost:3030/crkg"
DEMO_GRAPH = "https://crkg.example.org/graphs/demo-3-3"
CR_NS = "https://crkg.example.org/ontology/core#"
STALE_THRESHOLD_DAYS = 180


def pg_connect():
    return psycopg.connect(host="localhost", port=55434, user="crkg", password="devonly", dbname="crkg", connect_timeout=10)


def point_on_surface_sql(conn, sql: str):
    row = conn.execute(sql).fetchone()
    if not row:
        raise RuntimeError("Point selection query returned no row")
    return float(row[0]), float(row[1])


def find_distant_point(conn, target_lon: float, target_lat: float, tables_and_filters: list[tuple[str, str]], min_dist_m: float):
    for step in range(0, 40):
        for dlon, dlat in [(0, step * 0.005), (step * 0.005, 0), (-step * 0.005, 0), (0, -step * 0.005)]:
            lon, lat = target_lon + dlon, target_lat + dlat
            ok = True
            for table, where in tables_and_filters:
                row = conn.execute(
                    f"SELECT bool_or(ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 7844)::geography, %s)) FROM {table} WHERE {where}",
                    (lon, lat, min_dist_m),
                ).fetchone()
                if row and row[0]:
                    ok = False
                    break
            if ok:
                return lon, lat
    raise RuntimeError("Could not find deterministic outside-coverage point")


def run_sparql(client: httpx.Client, query: str) -> list[dict]:
    resp = client.post(
        f"{FUSEKI_BASE}/sparql",
        data={"query": query},
        headers={"Accept": "application/sparql-results+json"},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["results"]["bindings"]


def seed_demo() -> list[str]:
    today = dt.date.today()
    with pg_connect() as conn, conn.cursor() as cur:
        sv_in_lon, sv_in_lat = point_on_surface_sql(conn, "SELECT ST_X(p), ST_Y(p) FROM (SELECT ST_PointOnSurface(geom) AS p FROM l05_snowy_valleys_tumut_fpa LIMIT 1) t")
        by_in_lon, by_in_lat = point_on_surface_sql(conn, "SELECT ST_X(p), ST_Y(p) FROM (SELECT ST_PointOnSurface(geom) AS p FROM l05_byron_bushfire_vegetation WHERE category IN (1,2,3) LIMIT 1) t")
        sv_out_lon, sv_out_lat = find_distant_point(
            conn, 148.03, -35.58,
            [("l05_snowy_valleys_tumut_fpa", "1=1"), ("l05_snowy_valleys_tumbarumba_fpa", "1=1")], 2000.0,
        )
        by_out_lon, by_out_lat = find_distant_point(
            conn, 153.55, -28.65,
            [("l05_byron_bushfire_vegetation", "category IN (1,2,3)")], 1500.0,
        )

        cur.execute("""
            CREATE TABLE IF NOT EXISTS demo_3_3_service_points (
                entity_iri TEXT PRIMARY KEY,
                test_lga_code TEXT NOT NULL,
                geom geometry(Point, 7844) NOT NULL
            )
        """)
        cur.execute("TRUNCATE TABLE demo_3_3_service_points")

        services = [
            (f"{CR_NS}service/demo-sv-tumut-inside", "17080", "Demo — Tumut community venue A (SYNTHETIC)", sv_in_lon, sv_in_lat,
             today - dt.timedelta(days=10), "0.85", "open", True, True),
            (f"{CR_NS}service/demo-sv-outside-coverage", "17080", "Demo — Out-of-coverage elderly support service (SYNTHETIC)", sv_out_lon, sv_out_lat,
             today - dt.timedelta(days=300), "0.5", "open", True, True),
            (f"{CR_NS}service/demo-byron-inside-bushfire", "11350", "Demo — Byron general hall inside BPL, not elderly program (SYNTHETIC)", by_in_lon, by_in_lat,
             today - dt.timedelta(days=20), "0.8", "open", True, False),
            (f"{CR_NS}service/demo-byron-outside-bushfire", "11350", "Demo — Byron elderly support service outside BPL (SYNTHETIC)", by_out_lon, by_out_lat,
             today - dt.timedelta(days=14), "0.75", "staging", True, True),
        ]
        for iri, lga, name, lon, lat, last_conf, conf, promo, synth, elder in services:
            cur.execute(
                "INSERT INTO demo_3_3_service_points (entity_iri, test_lga_code, geom) VALUES (%s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 7844))",
                (iri, lga, lon, lat),
            )
        conn.commit()

    def t(s: str) -> str:
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

    triples = [
        f"<{DEMO_GRAPH}> a <http://www.w3.org/2004/02/skos/core#Collection> .",
        f'<{DEMO_GRAPH}> <http://purl.org/dc/terms/description> "SYNTHETIC DEMO GRAPH for task 3.3 contract verification — not ground truth" .',
    ]
    for iri, lga, name, lon, lat, last_conf, conf, promo, synth, elder in services:
        s = f"<{iri}>"
        triples += [
            f"{s} a <{CR_NS}Service> ;",
            f"  <{CR_NS}name> {t(name)} ;",
            f'  <{CR_NS}testLgaCode> "{lga}" ;',
            f'  <{CR_NS}trustTier> "L2" ;',
            f'  <{CR_NS}promotionState> "{promo}" ;',
            f'  <{CR_NS}lastConfirmed> "{last_conf.isoformat()}"^^<http://www.w3.org/2001/XMLSchema#date> ;',
            f'  <{CR_NS}confidence> "{conf}" ;',
            f'  <{CR_NS}assertedBy> "synthetic-demo-fixture" ;',
            f'  <{CR_NS}licence> "Demo synthetic data (no external licence restriction)" ;',
            f"  <{CR_NS}syntheticData> true ;",
            f"  <{CR_NS}supportsElderlyResidents> {str(elder).lower()} .",
        ]

    coverages = [
        ("BYRON:bushfireProneVegetation", "bushfireProneVegetation", "completeOpen",
         "Byron Shire bushfire categories 1-3 layer coverage (category 0 excluded by query filter; CC BY 3.0 AU verified)", today.isoformat()),
        ("SV:floodPlanningArea", "floodPlanningArea", "partialOpen",
         "Only Tumut and Tumbarumba FPA_extent polygons ingested; Adelong (3rd party licence) and remaining villages/rural areas outside ingested polygon coverage", today.isoformat()),
        ("BYRON:floodPlanningArea-scratch", "floodPlanningArea", "licencePending",
         "Byron flood polygons only in local-dev scratch table — licence confirmation pending from Byron Council (C3); not a publishable L0.5 layer", today.isoformat()),
    ]
    for idx, (scope_key, ltype, status, label, checked) in enumerate(coverages, 1):
        rec = f"<{DEMO_GRAPH}#coverage-{idx}>"
        triples += [
            f"{rec} a <{CR_NS}LayerCoverage> ;",
            f'  <{CR_NS}scopeKey> "{scope_key}" ;',
            f'  <{CR_NS}layerType> "{ltype}" ;',
            f'  <{CR_NS}coverageStatus> "{status}" ;',
            f"  <{CR_NS}coveredScopeLabel> {t(label)} ;",
            f'  <{CR_NS}checkedAt> "{checked}"^^<http://www.w3.org/2001/XMLSchema#date> .',
        ]

    turtle = "\n".join(triples) + "\n"
    client = httpx.Client(timeout=60.0)
    try:
        put = client.put(f"{FUSEKI_BASE}/data?graph={quote(DEMO_GRAPH, safe='')}", content=turtle.encode("utf-8"), headers={"Content-Type": "text/turtle"})
        put.raise_for_status()
    finally:
        client.close()
    return [s[0] for s in services]


def sparql_result_val(row: dict, key: str):
    b = row.get(key)
    if b is None:
        return None
    return b["value"]


def run_demo(include_licence_pending_scratch: bool = False) -> dict:
    seed_demo()
    client = httpx.Client(timeout=60.0)
    try:
        prov_q = (HERE / "service_provenance.sparql").read_text()
        cov_q = (HERE / "layer_coverage.sparql").read_text()
        spatial_sql = (HERE / "spatial_exposure.sql").read_text()

        with pg_connect() as conn:
            rows = conn.execute("SELECT entity_iri, test_lga_code, ST_X(geom), ST_Y(geom) FROM demo_3_3_service_points ORDER BY entity_iri").fetchall()
            entity_iris = [r[0] for r in rows]
            coords = {r[0]: {"lgaAtTest": r[1], "lon": round(r[2], 6), "lat": round(r[3], 6)} for r in rows}

            coverage_rows = run_sparql(client, cov_q)
            coverage = {
                sparql_result_val(r, "scopeKey"): {
                    "coverageStatus": sparql_result_val(r, "coverageStatus"),
                    "coveredScopeLabel": sparql_result_val(r, "coveredScopeLabel"),
                    "checkedAt": sparql_result_val(r, "checkedAt"),
                }
                for r in coverage_rows
            }

            values = " ".join(f"<{iri}>" for iri in entity_iris)
            prov_bindings = run_sparql(client, prov_q.replace("__SERVICE_VALUES__", values))
            prov = {}
            for r in prov_bindings:
                iri = sparql_result_val(r, "service")
                prov[iri] = {
                    "name": sparql_result_val(r, "name"),
                    "trustTier": sparql_result_val(r, "tier"),
                    "promotionState": sparql_result_val(r, "promotionState"),
                    "lastConfirmed": sparql_result_val(r, "lastConfirmed"),
                    "confidence": float(sparql_result_val(r, "confidence")) if sparql_result_val(r, "confidence") else None,
                    "assertedBy": sparql_result_val(r, "assertedBy"),
                    "syntheticData": sparql_result_val(r, "synthetic") == "true",
                    "licence": sparql_result_val(r, "licence"),
                    "supportsElderlyResidents": sparql_result_val(r, "elderSupport") == "true",
                }

            queries_plan = [
                {
                    "question": "Snowy Valleys — flood planning exposure for community support venues",
                    "coverageScopeKey": "SV:floodPlanningArea",
                    "hazardLayerType": "floodPlanningArea",
                    "table": "l05_snowy_valleys_tumut_fpa",
                    "whereClause": "1=1",
                    "extraTables": [("l05_snowy_valleys_tumbarumba_fpa", "1=1")],
                    "licenceStatus": "verified_cc_by_4_0",
                    "licenceWarning": None,
                    "serviceFilterLga": "17080",
                },
                {
                    "question": "Byron — bushfire-prone land categories 1–3 exposure for community venues",
                    "coverageScopeKey": "BYRON:bushfireProneVegetation",
                    "hazardLayerType": "bushfireProneVegetation",
                    "table": "l05_byron_bushfire_vegetation",
                    "whereClause": "category IN (1,2,3)",
                    "extraTables": [],
                    "licenceStatus": "verified_cc_by_3_0_au",
                    "licenceWarning": None,
                    "serviceFilterLga": "11350",
                },
            ]
            if include_licence_pending_scratch:
                queries_plan.append({
                    "question": "Byron — INTERNAL ONLY scratch flood check (licence unconfirmed)",
                    "coverageScopeKey": "BYRON:floodPlanningArea-scratch",
                    "hazardLayerType": "floodPlanningArea",
                    "table": "scratch_byron_flood_planning_licence_pending",
                    "whereClause": "1=1",
                    "extraTables": [],
                    "licenceStatus": "PENDING_CONFIRMATION_DO_NOT_PUBLISH",
                    "licenceWarning": "SCRATCH GEOMETRY ONLY — licence unconfirmed. Never expose or redistribute.",
                    "serviceFilterLga": "11350",
                })

            reports = []
            for plan in queries_plan:
                sql = spatial_sql.replace("{table}", plan["table"]).replace("{where_clause}", plan["whereClause"])
                with conn.cursor() as cur:
                    cur.execute(sql, {"max_distance_m": 5000, "entity_iris": entity_iris})
                    spat_rows = {r[0]: (bool(r[1]), float(r[2]) if r[2] is not None else None) for r in cur.fetchall()}

                cov = coverage[plan["coverageScopeKey"]]
                items = []
                for iri in entity_iris:
                    meta_lga = coords[iri]["lgaAtTest"]
                    # Restrict flood partialOpen query to services in Snowy Valleys, and Byron BPL to Byron services
                    if plan["serviceFilterLga"] and meta_lga != plan["serviceFilterLga"]:
                        continue
                    intersects, nearest_m = spat_rows.get(iri, (False, None))
                    if plan["extraTables"] and not intersects:
                        for extra_table, extra_where in plan["extraTables"]:
                            extra_sql = spatial_sql.replace("{table}", extra_table).replace("{where_clause}", extra_where)
                            with conn.cursor() as c2:
                                c2.execute(extra_sql, {"max_distance_m": 5000, "entity_iris": [iri]})
                                ex_rows = {r[0]: (bool(r[1]), float(r[2]) if r[2] is not None else None) for r in c2.fetchall()}
                            ex_hit, ex_near = ex_rows.get(iri, (False, None))
                            if ex_near is not None and (nearest_m is None or ex_near < nearest_m):
                                nearest_m = ex_near
                            if ex_hit:
                                intersects = True
                                break

                    if intersects:
                        spatial_assessment = "withinMappedLayer"
                        explanation = "Point lies inside an ingested mapped hazard polygon (PostGIS ST_Intersects)."
                    elif cov["coverageStatus"] == "completeOpen":
                        spatial_assessment = "outsideMappedLayer"
                        explanation = "No overlap with this layer type's mapped features within its completeOpen coverage (applies only to this layer type, not other hazards)."
                    else:
                        spatial_assessment = "coverageUnknown"
                        explanation = f"No overlap with ingested polygons, but layer coverage is {cov['coverageStatus']}: {cov['coveredScopeLabel']}. Absence of overlap is NOT absence of hazard."

                    p = prov[iri]
                    last_conf = dt.date.fromisoformat(p["lastConfirmed"])
                    age_days = (dt.date.today() - last_conf).days
                    items.append({
                        "entityIri": iri,
                        "pointGda2020": {"lon": coords[iri]["lon"], "lat": coords[iri]["lat"]},
                        "name": p["name"],
                        "supportsElderlyResidents": p["supportsElderlyResidents"],
                        "spatialAssessment": spatial_assessment,
                        "spatialExplanation": explanation,
                        "nearestMappedPolygonWithin5000m": round(nearest_m, 1) if nearest_m is not None else None,
                        "freshness": {
                            "lastConfirmed": p["lastConfirmed"],
                            "ageDays": age_days,
                            "staleWarning": age_days > STALE_THRESHOLD_DAYS,
                            "staleThresholdDays": STALE_THRESHOLD_DAYS,
                        },
                        "provenance": {
                            "trustTier": p["trustTier"],
                            "promotionState": p["promotionState"],
                            "confidence": p["confidence"],
                            "assertedBy": p["assertedBy"],
                            "syntheticData": p["syntheticData"],
                            "licence": p["licence"],
                            "hazardLayerLicenceStatus": plan["licenceStatus"],
                        },
                    })
                reports.append({
                    "question": plan["question"],
                    "layerType": plan["hazardLayerType"],
                    "coverage": cov,
                    "licenceWarning": plan["licenceWarning"],
                    "results": items,
                })
        return {
            "generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
            "demoNotice": "All service points and graph service records in this run are SYNTHETIC test fixtures (cr:syntheticData true) placed using real PostGIS geometry. Coverage and hazard polygons come from local L0.5 tables.",
            "namedGraph": DEMO_GRAPH,
            "queries": reports,
        }
    finally:
        client.close()


def format_text(out: dict) -> str:
    lines = [out["demoNotice"], ""]
    for q in out["queries"]:
        lines.append(f"## {q['question']}")
        cov = q["coverage"]
        lines.append(f"Layer coverage: {cov['coverageStatus']} ({cov['coveredScopeLabel']})")
        if q["licenceWarning"]:
            lines.append(f"WARNING: {q['licenceWarning']}")
        for r in q["results"]:
            f = r["freshness"]
            fresh_note = f"last confirmed {f['lastConfirmed']} ({f['ageDays']}d ago)" + (" — STALE WARNING (C6)" if f["staleWarning"] else "")
            prov = r["provenance"]
            lines.append(
                f"- {r['name']}{' [elderly-support]' if r['supportsElderlyResidents'] else ''}: {r['spatialAssessment']} | {fresh_note} | tier={prov['trustTier']} state={prov['promotionState']} conf={prov['confidence']} "
                f"| nearest within 5km={r['nearestMappedPolygonWithin5000m']}"
            )
            if r["spatialAssessment"] == "coverageUnknown":
                lines.append(f"  -> Answer wording rule: cannot confirm whether this location is hazard-exposed (coverageStatus={q['coverage']['coverageStatus']}). Do NOT report as 'not exposed'.")
        lines.append("")
    return "\n".join(lines)


def cleanup() -> None:
    client = httpx.Client(timeout=60.0)
    try:
        client.post(f"{FUSEKI_BASE}/update", data={"update": f"CLEAR GRAPH <{DEMO_GRAPH}>"}, timeout=60).raise_for_status()
    finally:
        client.close()
    with pg_connect() as conn:
        conn.execute("DROP TABLE IF EXISTS demo_3_3_service_points")
        conn.commit()
    print("Cleaned up demo named graph and demo_3_3_service_points table")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-licence-pending-scratch", action="store_true", help="Also run internal-only Byron flood scratch table with explicit non-publish warnings")
    parser.add_argument("--cleanup", action="store_true", help="Remove demo named graph and PostGIS demo table and exit")
    parser.add_argument("--json-out", type=Path, help="Optional path to write full JSON output")
    args = parser.parse_args()
    if args.cleanup:
        cleanup()
        return
    out = run_demo(args.include_licence_pending_scratch)
    print(format_text(out))
    if args.json_out:
        args.json_out.write_text(json.dumps(out, indent=2) + "\n")
        print(f"Full JSON written to {args.json_out}")


if __name__ == "__main__":
    main()
