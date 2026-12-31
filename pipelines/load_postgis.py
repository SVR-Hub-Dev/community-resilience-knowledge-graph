"""Load verified open-licensed Byron and Snowy Valleys layers into local-dev PostGIS."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

import httpx
import psycopg
from psycopg.types.json import Jsonb

POSTGRES_HOST = os.environ.get("CRKG_PG_HOST", "localhost")
POSTGRES_PORT = int(os.environ.get("CRKG_PG_PORT", os.environ.get("POSTGRES_PORT", "55434")))
POSTGRES_DB = os.environ.get("CRKG_PG_DB", "crkg")
POSTGRES_USER = os.environ.get("CRKG_PG_USER", "crkg")
POSTGRES_PASSWORD = os.environ.get("CRKG_PG_PASSWORD", "devonly")

DDL = """
CREATE TABLE IF NOT EXISTS {table} (
    feature_key TEXT PRIMARY KEY,
    source_object_id BIGINT,
    category INTEGER,
    guideline INTEGER,
    lastupdate TIMESTAMPTZ,
    study_name TEXT,
    attributes JSONB,
    tier TEXT NOT NULL DEFAULT 'L0.5',
    coverage_status TEXT NOT NULL,
    licence TEXT NOT NULL,
    licence_url TEXT NOT NULL,
    licence_status TEXT NOT NULL,
    attribution TEXT NOT NULL,
    source_url TEXT NOT NULL,
    run_id UUID NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    geom geometry(Geometry, 7844) NOT NULL
);
CREATE INDEX IF NOT EXISTS {table}_geom_idx ON {table} USING GIST (geom);
"""

INSERT_SQL = """
INSERT INTO {table} (
    feature_key, source_object_id, category, guideline, lastupdate, study_name,
    attributes, tier, coverage_status, licence, licence_url, licence_status,
    attribution, source_url, run_id, geom
) VALUES (
    %(feature_key)s, %(source_object_id)s, %(category)s, %(guideline)s, %(lastupdate)s, %(study_name)s,
    %(attributes)s, %(tier)s, %(coverage_status)s, %(licence)s, %(licence_url)s, %(licence_status)s,
    %(attribution)s, %(source_url)s, %(run_id)s,
    ST_MakeValid(ST_SetSRID(ST_GeomFromGeoJSON(%(geom_json)s), 7844))
)
"""


def connect():
    return psycopg.connect(
        host=POSTGRES_HOST, port=POSTGRES_PORT, dbname=POSTGRES_DB,
        user=POSTGRES_USER, password=POSTGRES_PASSWORD, connect_timeout=10,
    )


def fetch_arcgis_geojson(base_url: str, layer_id: int, page_size: int = 500) -> list[dict]:
    client = httpx.Client(timeout=120.0, headers={"User-Agent": "cr-kg-postgis-loader/0.1"})
    features: list[dict] = []
    offset = 0
    url = f"{base_url.rstrip('/')}/{layer_id}/query"
    try:
        while True:
            params = {
                "where": "1=1",
                "outFields": "*",
                "returnGeometry": "true",
                "outSR": "7844",
                "resultOffset": str(offset),
                "resultRecordCount": str(page_size),
                "orderByFields": "OBJECTID",
                "f": "geojson",
            }
            for attempt in range(3):
                resp = client.get(url, params=params)
                if resp.status_code == 200:
                    break
                time.sleep(2 * (attempt + 1))
            resp.raise_for_status()
            payload = resp.json()
            batch = payload.get("features")
            if batch is None:
                raise RuntimeError(f"Non-GeoJSON response from {url}: {str(payload)[:300]}")
            features.extend(batch)
            print(f"  fetched {len(batch)} features (total {len(features)}) from {base_url} layer {layer_id} offset {offset}")
            exceeded = bool((payload.get("properties") or {}).get("exceededTransferLimit", len(batch) >= page_size))
            if len(batch) < page_size or not exceeded:
                break
            offset += len(batch)
    finally:
        client.close()
    return features


def load_geojson_features(table: str, features: list[dict], *, key_prefix: str, source_url: str, licence: str, licence_url: str,
                          licence_status: str, attribution: str, coverage_status: str, study_name: str | None = None) -> int:
    run_id = uuid.uuid4()
    rows = []
    for ft in features:
        props = ft.get("properties") or {}
        obj_id = props.get("OBJECTID") or props.get("OBJECTID_1") or props.get("objectid") or props.get("_row_index")
        if obj_id is None:
            raise RuntimeError(f"Feature without OBJECTID: {str(props)[:120]}")
        geom = ft.get("geometry")
        if not geom:
            continue
        lastupdate = props.get("LastUpdate")
        lastupdate_dt = dt.datetime.fromtimestamp(lastupdate / 1000.0, tz=dt.timezone.utc) if isinstance(lastupdate, (int, float)) and lastupdate > 0 else None
        rows.append({
            "feature_key": f"{key_prefix}:{obj_id}",
            "source_object_id": int(obj_id),
            "category": props.get("Category") if isinstance(props.get("Category"), int) else None,
            "guideline": props.get("Guideline") if isinstance(props.get("Guideline"), int) else None,
            "lastupdate": lastupdate_dt,
            "study_name": study_name,
            "attributes": Jsonb({k: v for k, v in props.items() if k not in ("Shape__Area", "Shape__Length", "_row_index")}),
            "tier": "L0.5",
            "coverage_status": coverage_status,
            "licence": licence,
            "licence_url": licence_url,
            "licence_status": licence_status,
            "attribution": attribution,
            "source_url": source_url,
            "run_id": str(run_id),
            "geom_json": json.dumps(geom),
        })
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(DDL.format(table=table))
            cur.execute(f"TRUNCATE TABLE {table}")
            cur.executemany(INSERT_SQL.format(table=table), rows)
        conn.commit()
    print(f"Committed {len(rows)} features into {table} (run_id {run_id}, licence_status={licence_status})")
    return len(rows)


def load_shapefile_via_ogr(shp_path: Path, *, key_prefix: str, table: str, source_url: str, licence: str, licence_url: str,
                           attribution: str, coverage_status: str, study_name: str) -> int:
    prj_path = shp_path.with_suffix(".prj")
    if not prj_path.exists():
        prj_path.write_text('PROJCS["GDA_1994_MGA_Zone_55",GEOGCS["GCS_GDA_1994",DATUM["D_GDA_1994",SPHEROID["GRS_1980",6378137.0,298.257222101]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",10000000.0],PARAMETER["Central_Meridian",147.0],PARAMETER["Scale_Factor",0.9996],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0],AUTHORITY["EPSG",28355]]')
    with tempfile.TemporaryDirectory() as td:
        geojson_path = Path(td) / "layer.geojson"
        proc = subprocess.run(
            ["ogr2ogr", "-f", "GeoJSON", "-t_srs", "EPSG:7844", str(geojson_path), str(shp_path)],
            check=True, capture_output=True, text=True,
        )
        if proc.stderr.strip():
            print("  ogr2ogr stderr:", proc.stderr.strip()[:500])
        fc = json.loads(geojson_path.read_text())
        features = []
        for i, ft in enumerate(fc.get("features", [])):
            ft.setdefault("properties", {})
            ft["properties"]["_row_index"] = i + 1
            features.append(ft)
        return load_geojson_features(
            table, features, key_prefix=key_prefix, source_url=source_url,
            licence=licence, licence_url=licence_url,
            licence_status="verified_cc_by_4_0", attribution=attribution,
            coverage_status=coverage_status, study_name=study_name,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-snowy-valleys", action="store_true", help="Only load Byron layers")
    args = parser.parse_args()

    byron_fs = "https://services7.arcgis.com/SqbRuGmmUbhRpdi1/arcgis/rest/services"
    print("Loading Byron Bushfire Vegetation Categories (CC BY 3.0 AU, verified licence)...")
    bushfire_url = f"{byron_fs}/Bushfire_Vegetation_Categories/FeatureServer/1403"
    bushfire_feats = fetch_arcgis_geojson(f"{byron_fs}/Bushfire_Vegetation_Categories/FeatureServer", 1403)
    load_geojson_features(
        "l05_byron_bushfire_vegetation", bushfire_feats,
        key_prefix="byron-bushfire-veg", source_url=bushfire_url,
        licence="CC BY 3.0 AU", licence_url="https://creativecommons.org/licenses/by/3.0/au/deed.en",
        licence_status="verified_cc_by_3_0_au",
        attribution="Byron Shire Council Bushfire Vegetation Categories (NSW BFPL, certified by NSW RFS) — CC BY 3.0 AU",
        coverage_status="completeOpen",
    )

    print("Loading Byron Flood Planning Area into clearly marked LOCAL-DEV-ONLY scratch table (licence NOT yet confirmed)...")
    flood_url = f"{byron_fs}/Flood_Information_/FeatureServer/51"
    flood_feats = fetch_arcgis_geojson(f"{byron_fs}/Flood_Information_/FeatureServer", 51)
    load_geojson_features(
        "scratch_byron_flood_planning_licence_pending", flood_feats,
        key_prefix="byron-flood-planning-scratch", source_url=flood_url,
        licence="PENDING_CONFIRMATION_DO_NOT_PUBLISH", licence_url="",
        licence_status="PENDING_CONFIRMATION_DO_NOT_PUBLISH",
        attribution="Byron Shire Council Flood Information General (internal dev test ONLY — do not publish or redistribute)",
        coverage_status="scratchLicencePending",
    )

    if not args.skip_snowy_valleys:
        for slug, study, shp_rel, layer_id in [
            ("tumut-fpa", "Tumut Flood Study (Tumut township area only)", "data/snowy-valleys/tumut-fpa/7_Figure_Layers/Figure72_FPA/commondata/FPA_extent.shp", "7_figure_layers.zip"),
            ("tumbarumba-fpa", "Tumbarumba Flood Study (Tumbarumba township area only)", "data/snowy-valleys/tumbarumba-fpa/7_Figure_Layers/Figure70_FPA/commondata/FPA_extent.shp", "7_figure_layers.zip"),
        ]:
            shp = Path(shp_rel)
            if not shp.exists():
                print(f"Skipping {study}: {shp} not extracted yet")
                continue
            load_shapefile_via_ogr(
                shp, key_prefix=f"snowy-valleys-{slug}", table=f"l05_snowy_valleys_{slug.replace('-', '_')}",
                source_url=f"https://flooddata.ses.nsw.gov.au/dataset/{'tumut-flood-study-figure-layers' if 'tumut-fpa' == slug else 'tumbarumba-flood-study-figure-layers'}",
                licence="CC BY 4.0", licence_url="https://creativecommons.org/licenses/by/4.0/",
                attribution=f"Snowy Valleys Council — {study} Figure Layers via NSW Flood Data Portal, CC BY 4.0 (selectively range-extracted from {layer_id})",
                coverage_status="partialOpen", study_name=study,
            )


if __name__ == "__main__":
    main()
