"""Production-path graph-store benchmark for 0.7.2 (Fuseki 6.4.0 vs RDF4J 6.1.0).

Runs isolated temporary containers with fresh named volumes — never touches the dev /crkg store.
Defaults to cleaning up benchmark containers, volumes, and temp files afterwards (--keep to leave running).
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import random
import re
import shutil
import statistics
import subprocess
import time
from pathlib import Path
from urllib.parse import quote

import httpx
import psycopg

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "data" / "bench"
CR = "https://crkg.example.org/ontology/core#"
ENT = "https://crkg.example.org/bench/entity/"

G_L0 = "https://crkg.example.org/graphs/bench/l0-address"
G_L1 = "https://crkg.example.org/graphs/bench/l1-parcel"
G_L05 = "https://crkg.example.org/graphs/bench/l05-hazard"
G_L2 = "https://crkg.example.org/graphs/bench/l2-community"
G_PUB = "https://crkg.example.org/graphs/bench/publish-target"
G_STAGE = "https://crkg.example.org/graphs/bench/publish-stage"
MAIN_GRAPHS = [G_L0, G_L1, G_L05, G_L2]

EXPECTED_TRIPLES = 2_000_000
CONCURRENCY = 10
P95_TARGET_S = 5.0


def run_cmd(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(args, check=check, capture_output=True, text=True)


def pct(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * p
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def stats(vals_ms: list[float]) -> dict:
    s = sorted(vals_ms)
    return {
        "count": len(s),
        "mean_ms": round(statistics.mean(s), 2) if s else 0,
        "p50_ms": round(pct(s, 0.50), 2),
        "p95_ms": round(pct(s, 0.95), 2),
        "p99_ms": round(pct(s, 0.99), 2),
        "max_ms": round(max(s), 2) if s else 0,
    }


class FusekiStore:
    kind = "fuseki"

    def __init__(self, root: str, repo: str = "bench"):
        self.root = root.rstrip("/")
        self.repo = repo
        self.sparql_url = f"{self.root}/{repo}/sparql"
        self.update_url = f"{self.root}/{repo}/update"
        self.gsp_url = f"{self.root}/{repo}/data"
        self.shacl_url = f"{self.root}/{repo}/shacl"

    def sparql(self, client: httpx.Client, q: str) -> list[dict]:
        r = client.post(self.sparql_url, data={"query": q}, headers={"Accept": "application/sparql-results+json"}, timeout=180)
        r.raise_for_status()
        return r.json()["results"]["bindings"]

    def ask(self, client: httpx.Client, q: str) -> bool:
        r = client.post(self.sparql_url, data={"query": q}, headers={"Accept": "application/sparql-results+json"}, timeout=180)
        r.raise_for_status()
        return bool(r.json()["boolean"])

    def update(self, client: httpx.Client, q: str) -> None:
        r = client.post(self.update_url, content=q.encode("utf-8"), headers={"Content-Type": "application/sparql-update"}, timeout=300)
        r.raise_for_status()

    def upload_quads(self, client: httpx.Client, path: Path) -> None:
        with path.open("rb") as f:
            r = client.post(self.gsp_url, content=f, headers={"Content-Type": "application/n-quads"}, timeout=600)
            if r.status_code >= 400:
                raise RuntimeError(f"Fuseki upload failed {r.status_code}: {r.text[:500]}")

    def put_graph_turtle(self, client: httpx.Client, graph: str, data: bytes) -> None:
        r = client.put(self.gsp_url, params={"graph": graph}, content=data, headers={"Content-Type": "text/turtle"}, timeout=300)
        r.raise_for_status()

    def export_graph_to_file(self, client: httpx.Client, graph: str, out_path: Path) -> int:
        with client.stream("GET", self.gsp_url, params={"graph": graph}, headers={"Accept": "text/turtle"}, timeout=300) as r:
            r.raise_for_status()
            n = 0
            with out_path.open("wb") as f:
                for chunk in r.iter_bytes(1024 * 256):
                    f.write(chunk)
                    n += len(chunk)
            return n

    def shacl_validate(self, client: httpx.Client, shapes: str, graph: str) -> tuple[int, str, str]:
        r = client.post(self.shacl_url, params={"graph": graph}, content=shapes.encode("utf-8"), headers={"Content-Type": "text/turtle", "Accept": "text/turtle"}, timeout=180)
        body = r.text
        conforms = "sh:conforms true" in body or "sh:conforms  true" in body or '"true"' in body and "conforms" in body
        if "sh:conforms" in body:
            conforms = "sh:conforms" in body and not ("sh:conforms false" in body or "sh:conforms  false" in body)
        return r.status_code, body, str(conforms)


class Rdf4jStore:
    kind = "rdf4j"

    def __init__(self, root: str, repo: str = "bench"):
        self.root = root.rstrip("/")
        self.repo = repo
        self.srv = self.root

    def init_endpoints(self, client: httpx.Client) -> None:
        for prefix in ["", "/rdf4j-server"]:
            r = client.get(f"{self.root}{prefix}/repositories", headers={"Accept": "application/rdf+xml, */*;q=0.5"}, timeout=20)
            if r.status_code == 200:
                self.srv = f"{self.root}{prefix}"
                return
        raise RuntimeError(f"Could not find RDF4J repositories endpoint under {self.root}")

    @property
    def repo_url(self) -> str:
        return f"{self.srv}/repositories/{self.repo}"

    def create_repo(self, client: httpx.Client, repo_id: str, config_ttl: str) -> None:
        r = client.put(f"{self.srv}/repositories/{repo_id}", content=config_ttl.encode("utf-8"), headers={"Content-Type": "text/turtle"}, timeout=120)
        if r.status_code in (404, 405):
            r = client.post(f"{self.srv}/repositories", content=config_ttl.encode("utf-8"), headers={"Content-Type": "text/turtle"}, timeout=120)
        r.raise_for_status()
        last_body = ""
        for _ in range(30):
            chk = client.post(f"{self.srv}/repositories/{repo_id}", data={"query": "SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }"}, headers={"Accept": "application/sparql-results+json"}, timeout=30)
            if chk.status_code == 200:
                return
            last_body = chk.text[:400]
            time.sleep(1)
        raise RuntimeError(f"Repository {repo_id} not ready after creation: {last_body}")

    def sparql(self, client: httpx.Client, q: str) -> list[dict]:
        r = client.post(self.repo_url, data={"query": q}, headers={"Accept": "application/sparql-results+json"}, timeout=180)
        r.raise_for_status()
        return r.json()["results"]["bindings"]

    def ask(self, client: httpx.Client, q: str) -> bool:
        r = client.post(self.repo_url, data={"query": q}, headers={"Accept": "application/sparql-results+json"}, timeout=180)
        r.raise_for_status()
        return bool(r.json()["boolean"])

    def update(self, client: httpx.Client, q: str) -> None:
        r = client.post(f"{self.repo_url}/statements", data={"update": q}, timeout=300)
        r.raise_for_status()

    def upload_quads(self, client: httpx.Client, path: Path) -> None:
        with path.open("rb") as f:
            r = client.post(f"{self.repo_url}/statements", content=f, headers={"Content-Type": "application/n-quads"}, timeout=600)
            if r.status_code >= 400:
                raise RuntimeError(f"RDF4J upload failed {r.status_code}: {r.text[:500]}")

    def put_graph_turtle(self, client: httpx.Client, graph: str, data: bytes) -> None:
        r = client.put(f"{self.repo_url}/statements", params={"context": f"<{graph}>"}, content=data, headers={"Content-Type": "text/turtle"}, timeout=300)
        r.raise_for_status()

    def export_graph_to_file(self, client: httpx.Client, graph: str, out_path: Path) -> int:
        with client.stream("GET", f"{self.repo_url}/statements", params={"context": f"<{graph}>"}, headers={"Accept": "text/turtle"}, timeout=300) as r:
            r.raise_for_status()
            n = 0
            with out_path.open("wb") as f:
                for chunk in r.iter_bytes(1024 * 256):
                    f.write(chunk)
                    n += len(chunk)
            return n


def make_client() -> httpx.Client:
    limits = httpx.Limits(max_connections=40, max_keepalive_connections=20)
    return httpx.Client(limits=limits, timeout=httpx.Timeout(180.0, connect=30.0))


def lmdb_repo_ttl(repo_id: str, label: str) -> str:
    return f'''@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#>.
@prefix config: <tag:rdf4j.org,2023:config/>.
@prefix lmdb: <http://rdf4j.org/config/sail/lmdb#>.

[] a config:Repository ;
   config:rep.id "{repo_id}" ;
   rdfs:label "{label}" ;
   config:rep.impl [
      config:rep.type "openrdf:SailRepository" ;
      config:sail.impl [
         config:sail.type "rdf4j:LmdbStore" ;
         lmdb:tripleIndexes "spoc,posc,ospc" ;
         lmdb:autoGrow true
      ]
   ] .
'''


def shacl_lmdb_repo_ttl(repo_id: str, label: str) -> str:
    return f'''@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#>.
@prefix config: <tag:rdf4j.org,2023:config/>.
@prefix lmdb: <http://rdf4j.org/config/sail/lmdb#>.

[] a config:Repository ;
   config:rep.id "{repo_id}" ;
   rdfs:label "{label}" ;
   config:rep.impl [
      config:rep.type "openrdf:SailRepository" ;
      config:sail.impl [
         config:sail.type "rdf4j:ShaclSail" ;
         config:delegate [
            config:sail.type "rdf4j:LmdbStore" ;
            lmdb:tripleIndexes "spoc,posc,ospc"
         ]
      ]
   ] .
'''


def fuseki_bench_config_xml() -> str:
    return f'''@prefix fuseki:  <http://jena.apache.org/fuseki#> .
@prefix rdf:     <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs:    <http://www.w3.org/2000/01/rdf-schema#> .
@prefix tdb2:    <http://jena.apache.org/2016/tdb#> .

<#server> rdf:type fuseki:Server ;
    fuseki:serverPort 3030 ;
    fuseki:services ( <#svc> ) .

<#ds> rdf:type tdb2:DatasetTDB2 ;
    tdb2:location "/fuseki/databases" .

<#svc> rdf:type fuseki:Service ;
    fuseki:name "bench" ;
    fuseki:dataset <#ds> ;
    fuseki:endpoint [ fuseki:operation fuseki:query ; fuseki:name "sparql" ] ;
    fuseki:endpoint [ fuseki:operation fuseki:update ; fuseki:name "update" ] ;
    fuseki:endpoint [ fuseki:operation fuseki:gsp_rw ; fuseki:name "data" ] ;
    fuseki:endpoint [ fuseki:operation fuseki:shacl ; fuseki:name "shacl" ] .
'''


def start_container(name: str, image: str, host_port: int, container_port: int, volume: str, extra_args: list[str], vol_mount: str, command: list[str]) -> None:
    run_cmd(["docker", "rm", "-f", name], check=False)
    run_cmd(["docker", "volume", "rm", volume], check=False)
    run_cmd(["docker", "volume", "create", volume])
    cmd = ["docker", "run", "-d", "--name", name, "-p", f"{host_port}:{container_port}", "-v", f"{volume}:{vol_mount}"]
    cmd += extra_args
    cmd += [image] + command
    run_cmd(cmd)


def wait_http(url: str, method: str = "GET", timeout_s: int = 120) -> None:
    t0 = time.perf_counter()
    with make_client() as c:
        while time.perf_counter() - t0 < timeout_s:
            try:
                r = c.request(method, url)
                if r.status_code < 500:
                    return
            except Exception:
                pass
            time.sleep(1)
    raise RuntimeError(f"Timed out waiting for {url}")


def generate_chunks() -> list[Path]:
    chunk_dir = WORK / "chunks"
    if chunk_dir.exists():
        shutil.rmtree(chunk_dir)
    chunk_dir.mkdir(parents=True)

    buckets: dict[str, list[str]] = {G_L0: [], G_L1: [], G_L05: [], G_L2: []}
    counts = {g: 0 for g in MAIN_GRAPHS}
    chunk_paths: list[Path] = []
    chunk_no = 0

    def flush(g: str):
        nonlocal chunk_no
        if not buckets[g]:
            return
        chunk_no += 1
        p = chunk_dir / f"chunk_{chunk_no:04d}.nq"
        p.write_text("".join(buckets[g]))
        chunk_paths.append(p)
        buckets[g] = []

    def add(g: str, triple: str):
        if re.search(r'(<[^>]+>|"(?:[^"\\]|\\.)*"(?:\^\^<[^>]+>|@[A-Za-z-]+)?)\s*\.\s*$', triple):
            quad_line = f"{triple[:-1].rstrip()} <{g}> .\n"
        else:
            fixed = re.sub(r'\b(true|false|\d+)\s*\.\s*$', r'"\1" .', triple)
            quad_line = f"{fixed[:-1].rstrip()} <{g}> .\n"
        buckets[g].append(quad_line)
        counts[g] += 1
        if len(buckets[g]) >= 50_000:
            flush(g)

    def a(i: int) -> str:
        return f"<{ENT}address/{i}>"

    def parcel(i: int) -> str:
        return f"<{ENT}parcel/{i}>"

    def zone(i: int) -> str:
        return f"<{ENT}zone/{i}>"

    # G_L0: 35,000 addresses x 20 triples = 700,000
    for i in range(35_000):
        s = a(i)
        z = zone(i % 5_000)
        p = parcel(i % 35_000)
        triples = [
            f"{s} <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <{CR}BenchAddress> .",
            f'{s} <{CR}streetNum> "{(i % 200) + 1}" .',
            f'{s} <{CR}streetName> "Street {(i % 120)}" .',
            f'{s} <{CR}locality> "Locality {(i % 40)}" .',
            f'{s} <{CR}postcode> "2{(i % 999):03d}" .',
            f'{s} <http://www.w3.org/2000/01/rdf-schema#label> "Address {i} Demo" .',
            f'{s} <{CR}externalPid> "GABENCH{i:010d}" .',
            f'{s} <{CR}geocodeReliability> "{(i % 4) + 1}"^^<http://www.w3.org/2001/XMLSchema#integer> .',
            f'{s} <{CR}confidence> "{0.5 + (i % 50) / 100:.2f}" .',
            f'{s} <{CR}lastUpdated> "2026-06-{(i % 28) + 1:02d}"^^<http://www.w3.org/2001/XMLSchema#date> .',
            f"{s} <{CR}inZone> {z} .",
            f"{s} <{CR}relatedParcel> {p} .",
            f'{s} <{CR}serviceStatus> "operating" .',
            f'{s} <{CR}attrB> "codeB{(i % 25)}" .',
            f'{s} <{CR}attrC> "{(i % 1000)}" .',
            f'{s} <{CR}attrD> "{(i * 0.1):.2f}" .',
            f'{s} <{CR}attrE> "valueE{(i % 500)}" .',
            f'{s} <{CR}attrF> "valueF{(i % 200)}" .',
            f'{s} <{CR}attrG> "valueG{(i % 90)}" .',
            f"{s} <{CR}activeFlag> \"{str(i % 3 != 0).lower()}\" .",
        ]
        assert len(triples) == 20
        for t in triples:
            add(G_L0, t)

    # G_L1: 35,000 parcels x (12 fields + 5 links) = 17 triples = 595,000
    for i in range(35_000):
        s = parcel(i)
        triples = [
            f"{s} <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <{CR}BenchParcel> .",
            f'{s} <{CR}cadid> "{100000000 + i}" .',
            f'{s} <http://www.w3.org/2000/01/rdf-schema#label> "Lot {i % 900} DP{10000 + (i % 2000)}" .',
            f'{s} <{CR}lotNumber> "{(i % 900) + 1}" .',
            f'{s} <{CR}planLabel> "DP{10000 + (i % 2000)}" .',
            f'{s} <{CR}parcelClass> "{["residential", "rural", "commercial", "crown"][i % 4]}" .',
            f'{s} <{CR}sourceRelease> "2026Q4" .',
            f"{s} <{CR}inZone> {zone(i % 5_000)} .",
            f'{s} <{CR}confidence> "{0.9:.2f}" .',
            f'{s} <{CR}lastUpdated> "2026-11-15"^^<http://www.w3.org/2001/XMLSchema#date> .',
            f'{s} <{CR}activeFlag> "true" .',
            f'{s} <{CR}stratum> "{i % 5}" .',
        ]
        for j in range(5):
            triples.append(f"{s} <{CR}linkedAddress> {a((i * 7 + j * 1009) % 35_000)} .")
        assert len(triples) == 17
        for t in triples:
            add(G_L1, t)

    # G_L05: 5,000 zone/coverage records x 16 = 80,000
    for i in range(5_000):
        s = zone(i)
        triples = [
            f"{s} <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <{CR}LayerCoverage> .",
            f'{s} <{CR}scopeKey> "zone-{i}" .',
            f'{s} <{CR}coverageStatus> "{"completeOpen" if i % 2 == 0 else "partialOpen"}" .',
            f'{s} <{CR}licence> "CC BY 4.0" .',
            f'{s} <{CR}licenceUrl> "https://creativecommons.org/licenses/by/4.0/" .',
            f'{s} <{CR}attribution> "Bench synthetic coverage metadata" .',
            f'{s} <{CR}checkedAt> "2026-12-31"^^<http://www.w3.org/2001/XMLSchema#date> .',
            f'{s} <{CR}validFrom> "2026-01-01"^^<http://www.w3.org/2001/XMLSchema#date> .',
            f"{s} <{CR}validTo> <http://www.w3.org/1999/02/22-rdf-syntax-ns#nil> ." if False else f'{s} <{CR}openEnded> "true" .',
            f'{s} <{CR}priority> "{(i % 5) + 1}" .',
            f'{s} <{CR}weight> "{(i % 100) / 100:.2f}" .',
            f'{s} <{CR}tier> "L0.5" .',
            f'{s} <{CR}region> "R{(i % 20)}" .',
            f'{s} <{CR}method> "synthetic-bench" .',
            f'{s} <{CR}runId> "bench-run-1" .',
            f'{s} <{CR}synthetic> "true" .',
        ]
        assert len(triples) == 16
        for t in triples:
            add(G_L05, t)

    # G_L2: 25,000 service claims x 25 triples = 625,000
    for i in range(25_000):
        s = f"<{ENT}service/{i}>"
        addr = a((i * 13) % 35_000)
        # Deliberately conflicting status on every 25th claim for 1,000 guaranteed conflicts: use 1,000 fixed conflicts
        is_conflict = i < 1_000
        status = "closed-L2-contested" if is_conflict else "operating"
        if is_conflict:
            addr = a(i)  # address i has serviceStatus "operating" (i % 100 < 97 true for i < 1000)
        triples = [
            f"{s} <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <{CR}ServiceClaim> .",
            f"{s} <{CR}aboutAddress> {addr} .",
            f'{s} <{CR}serviceStatus> "{status}" .',
            f'{s} <{CR}confidence> "{0.4 + (i % 55) / 100:.2f}" .',
            f'{s} <{CR}trustTier> "L2" .',
            f'{s} <{CR}promotionState> "{["open", "staging", "canonical"][i % 3]}" .',
            f'{s} <{CR}lastConfirmed> "2026-12-{(i % 28) + 1:02d}"^^<http://www.w3.org/2001/XMLSchema#date> .',
            f'{s} <{CR}validFrom> "2026-12-{(i % 28) + 1:02d}"^^<http://www.w3.org/2001/XMLSchema#date> .',
            f'{s} <{CR}validTo> "2027-06-30"^^<http://www.w3.org/2001/XMLSchema#date> .',
            f'{s} <{CR}assertedBy> "bench-community-org-{i % 80}" .',
            f'{s} <{CR}licence> "CC BY 4.0 (synthetic)" .',
            f'{s} <{CR}openingHours> "0{(8 + i % 2)}:00-17:00" .',
            f'{s} <{CR}eligibility> "community" .',
            f'{s} <{CR}accessibility> "{["step-free", "ramp", "unknown"][i % 3]}" .',
            f'{s} <{CR}languages> "English{(", Auslan" if i % 10 == 0 else "")}" .',
            f'{s} <{CR}elderSupport> {"true" if i % 2 == 0 else "false"} .',
            f'{s} <{CR}contactChannel> "public-phone" .',
            f'{s} <{CR}cost> "free" .',
            f'{s} <{CR}contestedFlag> {"true" if is_conflict else "false"} .',
            f"{s} <{CR}nearbyZone> {zone(i % 5_000)} .",
            f'{s} <{CR}transactionTime> "2026-12-31T00:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .',
            f'{s} <{CR}feedbackSlaHours> "48" .',
            f'{s} <{CR}sensitivity> "open" .',
            f'{s} <{CR}synthetic> "true" .',
            f'{s} <{CR}batchId> "bench-l2-1" .',
        ]
        assert len(triples) == 25
        for t in triples:
            add(G_L2, t)

    for g in list(buckets):
        flush(g)

    total_generated = sum(counts.values())
    assert total_generated == EXPECTED_TRIPLES, (total_generated, counts)
    print(f"Generated {total_generated:,} quads across {len(chunk_paths)} files; per-graph expected: {counts}")
    return chunk_paths


def setup_postgis_points() -> None:
    with psycopg.connect("host=localhost port=55434 user=crkg password=devonly dbname=crkg") as conn:
        conn.execute("DROP TABLE IF EXISTS bench_3_3_points")
        conn.execute("CREATE TABLE bench_3_3_points (entity_iri TEXT PRIMARY KEY, geom geometry(Point, 7844) NOT NULL)")
        rows = []
        # Map 20,000 synthetic points to bench addresses (use IDs modulo 35,000) across Byron extent
        for i in range(20_000):
            lon = 153.33 + (i % 200) * 0.0014
            lat = -28.76 + ((i // 200) % 100) * 0.0028
            iri = f"{ENT}address/{(i * 3) % 35_000}"
            rows.append((iri, lon, lat))
        # dedup entity_iri for PK
        seen = {}
        for iri, lon, lat in rows:
            seen[iri] = (iri, lon, lat)
        vals = list(seen.values())
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO bench_3_3_points (entity_iri, geom) VALUES (%s, ST_SetSRID(ST_MakePoint(%s, %s), 7844))",
                vals,
            )
        conn.execute("CREATE INDEX bench_3_3_points_geom_idx ON bench_3_3_points USING GIST (geom)")
        conn.execute("ANALYZE bench_3_3_points")
        conn.commit()
        cnt = conn.execute("SELECT count(*) FROM bench_3_3_points p JOIN l05_byron_bushfire_vegetation h ON ST_Intersects(p.geom, h.geom)").fetchone()[0]
        print(f"PostGIS bench_3_3_points ready: {len(vals)} points, {cnt} intersecting Byron L0.5 bushfire polygons")


def cleanup_postgis_points() -> None:
    with psycopg.connect("host=localhost port=55434 user=crkg password=devonly dbname=crkg") as conn:
        conn.execute("DROP TABLE IF EXISTS bench_3_3_points")
        conn.commit()


def per_graph_counts(store, client) -> dict[str, int]:
    q = f"""
    PREFIX cr: <{CR}>
    SELECT ?g (COUNT(*) AS ?n) WHERE {{ GRAPH ?g {{ ?s ?p ?o }} }} GROUP BY ?g
    """
    rows = store.sparql(client, q)
    return {r["g"]["value"]: int(r["n"]["value"]) for r in rows}


def total_dataset_count(store, client) -> int:
    q = "SELECT (COUNT(*) AS ?n) WHERE { { ?s ?p ?o } UNION { GRAPH ?g { ?s ?p ?o } } }"
    rows = store.sparql(client, q)
    return int(rows[0]["n"]["value"])


def run_hybrid_batch(postgres_conn, store, client, rng: random.Random) -> int:
    t0 = time.perf_counter()
    cx = 153.33 + rng.random() * 0.24
    cy = -28.76 + rng.random() * 0.28
    sql = """
        SELECT p.entity_iri FROM bench_3_3_points p
        WHERE p.geom && ST_MakeEnvelope(%s, %s, %s, %s, 7844)
          AND EXISTS (SELECT 1 FROM l05_byron_bushfire_vegetation h WHERE ST_Intersects(p.geom, h.geom))
        LIMIT 80
    """
    iris = [r[0] for r in postgres_conn.execute(sql, (cx - 0.02, cy - 0.02, cx + 0.02, cy + 0.02)).fetchall()]
    t_pg = time.perf_counter()
    if not iris:
        return int((time.perf_counter() - t0) * 1_000), 0.0, 0.0
    values = " ".join(f"<{iri}>" for iri in iris)
    q = f"""
    PREFIX cr: <{CR}>
    SELECT ?s ?status ?l2Status ?conf WHERE {{
      GRAPH <{G_L0}> {{
        VALUES ?s {{ {values} }}
        ?s a cr:BenchAddress ; cr:serviceStatus ?status .
      }}
      OPTIONAL {{
        GRAPH <{G_L2}> {{
          ?c cr:aboutAddress ?s ; cr:serviceStatus ?l2Status ; cr:confidence ?conf .
        }}
      }}
    }}
    """
    rows = store.sparql(client, q)
    t_end = time.perf_counter()
    if len(rows) < len(iris):
        raise AssertionError(f"Hybrid query returned fewer rows ({len(rows)}) than candidate IRIs ({len(iris)})")
    return int((t_end - t0) * 1_000), round((t_pg - t0) * 1000, 3), round((t_end - t_pg) * 1000, 3)


def contested_check(store, client) -> tuple[int, float]:
    q = f"""
    PREFIX cr: <{CR}>
    SELECT ?addr ?l0Status ?l2Status ?conf WHERE {{
      GRAPH <{G_L0}> {{ ?addr cr:serviceStatus ?l0Status }}
      GRAPH <{G_L2}> {{
        ?c cr:aboutAddress ?addr ; cr:serviceStatus ?l2Status ; cr:confidence ?conf .
      }}
      FILTER(?l0Status != ?l2Status)
    }} LIMIT 1500
    """
    t0 = time.perf_counter()
    rows = store.sparql(client, q)
    dt_ms = (time.perf_counter() - t0) * 1000
    statuses = {(r["l0Status"]["value"], r["l2Status"]["value"]) for r in rows}
    if len(rows) != 1_000 or ("operating", "closed-L2-contested") not in statuses:
        raise AssertionError(f"Contested query failed expectation: rows={len(rows)} statuses={statuses}")
    return len(rows), round(dt_ms, 2)


def rdf_star_probe(store, client) -> dict:
    s0 = f"<{ENT}service/0>"
    p0 = f"<{CR}serviceStatus>"
    o0 = '"operating"'
    variants = [
        ("rdf-star << >>", f"<< {s0} {p0} {o0} >> <{CR}confidence> 0.88 ."),
        ("rdf-1.2 <<( )>>", f"<< ( {s0} {p0} {o0} ) >> <{CR}confidence> 0.88 ."),
    ]
    accepted = None
    last_err = ""
    for label, _ in variants:
        if label.startswith("rdf-star"):
            turtle = f'@prefix cr: <{CR}> .\n<< <{ENT}service/0> cr:serviceStatus "operating" >> cr:confidence 0.88 .\n'
        else:
            turtle = f'@prefix cr: <{CR}> .\n<<( <{ENT}service/0> cr:serviceStatus "operating" ) >> cr:confidence 0.88 .\n'
        probe_g = "https://crkg.example.org/graphs/bench/rdf-star-probe"
        try:
            store.put_graph_turtle(client, probe_g, turtle.encode("utf-8"))
            accepted = label
            break
        except Exception as e:
            last_err = str(e)[:200]
    if not accepted:
        store.update(client, f"DROP SILENT GRAPH <https://crkg.example.org/graphs/bench/rdf-star-probe>")
        return {"syntaxAccepted": None, "error": last_err}

    q_star = f'PREFIX cr: <{CR}> SELECT ?c WHERE {{ GRAPH <https://crkg.example.org/graphs/bench/rdf-star-probe> {{ << <{ENT}service/0> cr:serviceStatus "operating" >> cr:confidence ?c }} }}'
    try:
        t0 = time.perf_counter()
        rows = store.sparql(client, q_star)
        ms = (time.perf_counter() - t0) * 1000
        found = [r["c"]["value"] for r in rows]
    except Exception as e:
        found = [f"query-error: {str(e)[:120]}"]
        ms = 0.0
    store.update(client, "DROP SILENT GRAPH <https://crkg.example.org/graphs/bench/rdf-star-probe>")
    return {"syntaxAccepted": accepted, "queriedBackValues": found, "queryMs": round(ms, 2)}


def shacl_probe_fuseki(client) -> dict:
    pass_shapes = f'''@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix cr: <{CR}> .
<https://crkg.example.org/shapes/S1> a sh:NodeShape ;
  sh:targetClass cr:ServiceClaim ; sh:property [ sh:path cr:confidence ; sh:minCount 1 ] .
'''
    fail_shapes = f'''@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix cr: <{CR}> .
<https://crkg.example.org/shapes/S2> a sh:NodeShape ;
  sh:targetClass cr:ServiceClaim ; sh:property [ sh:path cr:nonexistentProp ; sh:minCount 1 ] .
'''
    out = {}
    for label, shp, expect in [("pass", pass_shapes, True), ("fail", fail_shapes, False)]:
        r = client.post(f"http://localhost:13031/bench/shacl", params={"graph": G_L2}, content=shp.encode(), headers={"Content-Type": "text/turtle"}, timeout=300)
        from rdflib import Graph, URIRef
        g = Graph().parse(data=r.text, format="turtle")
        conforms_vals = list(g.objects(None, URIRef("http://www.w3.org/ns/shacl#conforms")))
        ok_flag = bool(conforms_vals) and str(conforms_vals[0]) == "true"
        out[label] = {"http": r.status_code, "reportedConforms": ok_flag, "expected": expect, "correct": r.status_code == 200 and ok_flag == expect}
    # measure validation latency on pass shape 5 times
    times = []
    for _ in range(5):
        t0 = time.perf_counter()
        client.post("http://localhost:13031/bench/shacl", params={"graph": G_L2}, content=pass_shapes.encode(), headers={"Content-Type": "text/turtle"}, timeout=300).raise_for_status()
        times.append((time.perf_counter() - t0) * 1000)
    out["latencyMs_25k_nodes"] = stats(times)
    return out


def shacl_probe_rdf4j(client, root_srv: str) -> dict:
    # Create shacl test repo (ShaclSail over LmdbStore) and load shapes into SHACLShapeGraph context
    repo_id = "bench-shacl"
    cfg = shacl_lmdb_repo_ttl(repo_id, "ShaclSail over Lmdb benchmark")
    client.delete(f"{root_srv}/repositories/{repo_id}", timeout=60)
    r = client.put(f"{root_srv}/repositories/{repo_id}", content=cfg.encode(), headers={"Content-Type": "text/turtle"}, timeout=120)
    if r.status_code in (404, 405):
        r = client.post(f"{root_srv}/repositories", content=cfg.encode(), headers={"Content-Type": "text/turtle"}, timeout=120)
    r.raise_for_status()
    repo_url = f"{root_srv}/repositories/{repo_id}"
    shapes_turtle = f'''@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix cr: <{CR}> .
@prefix ex: <{ENT}> .
ex:ServiceShape a sh:NodeShape ;
  sh:targetClass cr:ShaclItem ;
  sh:property [ sh:path cr:requiredVal ; sh:minCount 1 ; sh:datatype <http://www.w3.org/2001/XMLSchema#integer> ] .
'''
    # Load shapes into dedicated context via POST ?context= or context param
    shape_g = "http://rdf4j.org/schema/rdf4j#SHACLShapeGraph"
    rs = client.put(f"{repo_url}/statements", params={"context": f"<{shape_g}>"}, content=shapes_turtle.encode(), headers={"Content-Type": "text/turtle"}, timeout=60)
    rs.raise_for_status()
    time.sleep(2)

    good_ttl = "\n".join(f"<{ENT}shacl/{i}> a <{CR}ShaclItem> ; <{CR}requiredVal> {i} ." for i in range(1_000)) + "\n"
    bad_ttl = "\n".join(f"<{ENT}shacl/{i}> a <{CR}ShaclItem> ; <{CR}requiredVal> {i} ." for i in range(1_000, 1_200)) + f"\n<{ENT}bad/1> a <{CR}ShaclItem> .\n"

    rg = client.post(f"{repo_url}/statements", content=good_ttl.encode(), headers={"Content-Type": "text/turtle"}, timeout=60)
    rb = client.post(f"{repo_url}/statements", content=bad_ttl.encode(), headers={"Content-Type": "text/turtle"}, timeout=60)
    q_cnt = f'PREFIX cr: <{CR}> SELECT (COUNT(*) AS ?n) WHERE {{ ?s a cr:ShaclItem }}'
    rqc = client.post(repo_url, data={"query": q_cnt}, headers={"Accept": "application/sparql-results+json"}, timeout=60).json()
    committed = int(rqc["results"]["bindings"][0]["n"]["value"])

    # Time good batch validation 5 rounds
    good_times = []
    for k in range(5):
        batch = "\n".join(f"<{ENT}shacl/{10_000 + k*500 + i}> a <{CR}ShaclItem> ; <{CR}requiredVal> {i} ." for i in range(500)) + "\n"
        t0 = time.perf_counter()
        rr = client.post(f"{repo_url}/statements", content=batch.encode(), headers={"Content-Type": "text/turtle"}, timeout=120)
        good_times.append((time.perf_counter() - t0) * 1000)
        if rr.status_code >= 400:
            break
    return {
        "goodInsertHttp": rg.status_code,
        "badInsertHttp": rb.status_code,
        "committedItemsAfterGoodAndBad": committed,
        "badRejectedAndNotCommitted": (rb.status_code >= 400 and committed == 1_000),
        "goodBatch500InsertStats": stats(good_times) if len(good_times) == 5 else {"completedBatches": len(good_times)},
        "note": "ShaclSail validates on write transaction (store-level), unlike Fuseki explicit /shacl endpoint (triage-service model).",
    }


def _count_graph(store, client, graph: str) -> int:
    rows = store.sparql(client, f"SELECT (COUNT(*) AS ?n) WHERE {{ GRAPH <{graph}> {{ ?s ?p ?o }} }}")
    return int(rows[0]["n"]["value"])


def atomic_swap_probe(store, client) -> dict:
    import threading

    pub_g = G_PUB
    stage_g = G_STAGE
    meta_g = "https://crkg.example.org/graphs/bench/manifest-pointer"
    ptr_s = "<http://ex.org/ptr>"
    ptr_p = "<http://ex.org/current>"

    def make_turtle(n: int, tag: str) -> bytes:
        return ("\n".join(f'<{ENT}swap/{i}> <{CR}val{k}> "{tag}{i}-{k}" .' for i in range(n) for k in range(10)) + "\n").encode()

    # Each node x 10 fields: n1 = 5,000 nodes -> 50,000 triples; n2 = 5,250 -> 52,500 triples
    b1 = make_turtle(5_000, "a")
    b2 = make_turtle(5_250, "b")
    expected_sizes = {50_000, 52_500}

    def measure_in_place() -> dict:
        store.put_graph_turtle(client, pub_g, b1)
        errors: list[str] = []
        counts_seen: set[int] = set()
        stop_flag = {"stop": False}

        def reader():
            with make_client() as rc:
                while not stop_flag["stop"]:
                    try:
                        counts_seen.add(_count_graph(store, rc, pub_g))
                    except Exception as e:
                        errors.append(str(e)[:120])

        workers = [threading.Thread(target=reader) for _ in range(CONCURRENCY)]
        for w in workers:
            w.start()
        put_times = []
        try:
            for i in range(5):
                t0 = time.perf_counter()
                store.put_graph_turtle(client, pub_g, b1 if i % 2 == 0 else b2)
                put_times.append((time.perf_counter() - t0) * 1000)
            time.sleep(0.3)
        finally:
            stop_flag["stop"] = True
            for w in workers:
                w.join(timeout=10)
        partial_counts = sorted(c for c in counts_seen if c not in expected_sizes)
        return {
            "replaceCallMs": stats(put_times),
            "readerErrors": len(errors),
            "partialCountValuesObserved": partial_counts,
            "wholeSnapshotIsolation": len(partial_counts) == 0 and len(errors) == 0,
        }

    def measure_immutable_pointer() -> dict:
        v1 = "https://crkg.example.org/graphs/bench/snapshot-run-A"
        v2 = "https://crkg.example.org/graphs/bench/snapshot-run-B"
        store.put_graph_turtle(client, v1, b1)
        store.put_graph_turtle(client, v2, b2)
        store.put_graph_turtle(client, meta_g, f"{ptr_s} {ptr_p} <{v1}> .\n".encode())

        errors: list[str] = []
        counts_seen: set[int] = set()
        stop_flag = {"stop": False}

        def reader():
            with make_client() as rc:
                while not stop_flag["stop"]:
                    try:
                        r1 = store.sparql(rc, f"SELECT ?v WHERE {{ GRAPH <{meta_g}> {{ {ptr_s} {ptr_p} ?v }} }}")
                        target_g = r1[0]["v"]["value"]
                        counts_seen.add(_count_graph(store, rc, target_g))
                    except Exception as e:
                        errors.append(str(e)[:120])

        workers = [threading.Thread(target=reader) for _ in range(CONCURRENCY)]
        for w in workers:
            w.start()
        upd_times = []
        try:
            for i in range(20):
                target = v2 if i % 2 == 0 else v1
                q = (
                    f"DELETE {{ GRAPH <{meta_g}> {{ {ptr_s} {ptr_p} ?old }} }} "
                    f"WHERE {{ GRAPH <{meta_g}> {{ {ptr_s} {ptr_p} ?old }} }} ; "
                    f"INSERT DATA {{ GRAPH <{meta_g}> {{ {ptr_s} {ptr_p} <{target}> }} }}"
                )
                t0 = time.perf_counter()
                store.update(client, q)
                upd_times.append((time.perf_counter() - t0) * 1000)
            time.sleep(0.3)
        finally:
            stop_flag["stop"] = True
            for w in workers:
                w.join(timeout=10)

        partial_counts = sorted(c for c in counts_seen if c not in expected_sizes)
        store.update(client, f"DROP SILENT GRAPH <{v1}> ; DROP SILENT GRAPH <{v2}> ; DROP SILENT GRAPH <{meta_g}>")
        return {
            "pointerSwitchUpdateMs": stats(upd_times),
            "readerErrors": len(errors),
            "distinctCountsObserved": sorted(counts_seen),
            "wholeSnapshotIsolation": len(partial_counts) == 0 and len(errors) == 0,
        }

    in_place = measure_in_place()
    ptr_mode = measure_immutable_pointer()
    store.update(client, f"DROP SILENT GRAPH <{pub_g}> ; DROP SILENT GRAPH <{stage_g}>")
    return {
        "inPlaceNamedGraphPutControl": in_place,
        "immutableVersionGraphPlusPointerSwitchMS3": ptr_mode,
    }


def backup_restore_drill(make_store_fn, host_root_source: str, container_image_args: tuple, kind: str) -> dict:
    src_store = make_store_fn(host_root_source, "bench")
    client = make_client()
    try:
        if kind == "fuseki":
            backup_dir = WORK / f"backup-fuseki"
            backup_dir.mkdir(parents=True, exist_ok=True)
            t0 = time.perf_counter()
            total_bytes = 0
            for g in MAIN_GRAPHS:
                total_bytes += src_store.export_graph_to_file(client, g, backup_dir / f"g{MAIN_GRAPHS.index(g)}.ttl")
            export_s = time.perf_counter() - t0

            target_root = "http://localhost:13032"
            restore_container = "crkg-bench-fuseki-restore"
            restore_vol = "crkg-bench-fuseki-restore-vol"
        else:
            backup_dir = WORK / f"backup-rdf4j"
            backup_dir.mkdir(parents=True, exist_ok=True)
            t0 = time.perf_counter()
            total_bytes = 0
            for g in MAIN_GRAPHS:
                total_bytes += src_store.export_graph_to_file(client, g, backup_dir / f"g{MAIN_GRAPHS.index(g)}.ttl")
            export_s = time.perf_counter() - t0

            target_root = "http://localhost:18081"
            restore_container = "crkg-bench-rdf4j-restore"
            restore_vol = "crkg-bench-rdf4j-restore-vol"

        # Start brand-new empty container with brand-new named volume
        cfg = fuseki_bench_config_xml()
        cfg_file = WORK / "fuseki-bench-config.ttl"
        cfg_file.write_text(cfg)
        run_cmd(["docker", "rm", "-f", restore_container], check=False)
        run_cmd(["docker", "volume", "rm", restore_vol], check=False)
        run_cmd(["docker", "volume", "create", restore_vol])
        if kind == "fuseki":
            cmd = [
                "docker", "run", "-d", "--name", restore_container,
                "-p", "13032:3030",
                "-e", "JAVA_TOOL_OPTIONS=-Xms512m -Xmx2g",
                "-v", f"{restore_vol}:/fuseki/databases",
                "-v", f"{cfg_file.resolve()}:/opt/fuseki/config.ttl:ro",
                "community-resilience-knowledge-graph-graph:latest",
                "--conf", "/opt/fuseki/config.ttl",
            ]
            run_cmd(cmd)
            wait_http(f"{target_root}/bench/sparql", method="POST", timeout_s=120)
        else:
            run_cmd([
                "docker", "run", "-d", "--name", restore_container,
                "-p", "18081:8080",
                "-e", "JAVA_TOOL_OPTIONS=-Dorg.eclipse.rdf4j.appdata.basedir=/var/rdf4j -Xms512m -Xmx2g",
                "-v", f"{restore_vol}:/var/rdf4j",
                "crkg-rdf4j-bench:6.1.0",
            ])
            wait_http(f"{target_root}/", method="GET", timeout_s=120)
            time.sleep(8)

        dst_store = make_store_fn(target_root, "bench")
        if kind == "rdf4j":
            dst_store.init_endpoints(client)
            dst_store.create_repo(client, "bench", lmdb_repo_ttl("bench", "Restored bench"))
        else:
            # Fuseki needs extra check until dataset usable (POST ready above may have 500? check GET /crkg/data)
            t_wait = time.perf_counter()
            while time.perf_counter() - t_wait < 60:
                r = client.get(f"{target_root}/bench/data")
                if r.status_code == 200:
                    break
                time.sleep(1)

        t1 = time.perf_counter()
        for i, g in enumerate(MAIN_GRAPHS):
            data = (backup_dir / f"g{i}.ttl").read_bytes()
            dst_store.put_graph_turtle(client, g, data)
        restore_s = time.perf_counter() - t1

        per_graph = per_graph_counts(dst_store, client)
        src_per_graph = per_graph_counts(src_store, client)
        counts_match = all(per_graph.get(g) == src_per_graph.get(g) for g in MAIN_GRAPHS)
        total_restored = sum(per_graph.get(g, 0) for g in MAIN_GRAPHS)
        conflicts, _ = contested_check(dst_store, client)

        # shut down restore container + delete restore volume immediately (drill complete)
        run_cmd(["docker", "rm", "-f", restore_container], check=False)
        run_cmd(["docker", "volume", "rm", restore_vol], check=False)
        shutil.rmtree(backup_dir, ignore_errors=True)

        return {
            "backupExportSeconds": round(export_s, 2),
            "backupFileBytes": total_bytes,
            "cleanVolumeRestoreSeconds": round(restore_s, 2),
            "perGraphCountsMatch": counts_match,
            "restoredMainTriples": total_restored,
            "contestedRowsAfterRestore": conflicts,
            "drillPassed": counts_match and total_restored == EXPECTED_TRIPLES and conflicts == 1_000,
        }
    finally:
        client.close()


def bench_store(store, name: str, label: str, root: str, container_name: str) -> dict:
    print(f"\n================ BENCHMARK: {label} ================")
    client = make_client()
    res: dict = {"label": label, "container": container_name}

    if store.kind == "rdf4j":
        store.init_endpoints(client)
        print("  RDF4J server endpoint:", store.srv)
        store.create_repo(client, "bench", lmdb_repo_ttl("bench", "0.7.2 benchmark"))

    # Upload 2M quads
    chunk_files = sorted((WORK / "chunks").glob("chunk_*.nq"))
    t0 = time.perf_counter()
    for i, p in enumerate(chunk_files, 1):
        store.upload_quads(client, p)
        if i % 10 == 0 or i == len(chunk_files):
            print(f"  uploaded {i}/{len(chunk_files)} chunks ({time.perf_counter() - t0:.1f}s)")
    res["bulkLoadSeconds"] = round(time.perf_counter() - t0, 2)
    res["bulkLoadTriplesPerSec"] = round(EXPECTED_TRIPLES / res["bulkLoadSeconds"], 1)

    counts = per_graph_counts(store, client)
    res["perGraphCounts"] = {g: counts.get(g, 0) for g in MAIN_GRAPHS}
    total_main = sum(res["perGraphCounts"].values())
    res["totalMainGraphTriples"] = total_main
    if total_main != EXPECTED_TRIPLES:
        raise AssertionError(f"{label} expected {EXPECTED_TRIPLES} triples in main named graphs, found {total_main}: {counts}")

    res["contested"] = contested_check(store, client)
    res["rdfStarProbe"] = rdf_star_probe(store, client)
    print("  contested check:", res["contested"], "RDF-star probe:", res["rdfStarProbe"])

    # 3.3 hybrid latency: warm-up then sequential 80 then 10 concurrent x 10 = 100
    with psycopg.connect("host=localhost port=55434 user=crkg password=devonly dbname=crkg") as pg_conn:
        rng = random.Random(42)
        pg_ms_list = []
        for _ in range(15):
            _, _, pg_ms = run_hybrid_batch(pg_conn, store, client, rng)
            pg_ms_list.append(pg_ms)
        seq_total_ms = []
        seq_pg_ms = []
        for _ in range(80):
            tot, pg_ms, _ = run_hybrid_batch(pg_conn, store, client, rng)
            seq_total_ms.append(tot)
            seq_pg_ms.append(pg_ms)
        res["hybridSequentialTotalMs"] = stats(seq_total_ms)
        res["hybridPostgisPartMs"] = stats(seq_pg_ms)

        def worker_rounds(seed: int):
            w_client = make_client()
            w_rng = random.Random(seed)
            out = []
            try:
                with psycopg.connect("host=localhost port=55434 user=crkg password=devonly dbname=crkg") as w_pg:
                    for _ in range(10):
                        t0 = time.perf_counter()
                        tot_ms, _, _ = run_hybrid_batch(w_pg, store, w_client, w_rng)
                        out.append(tot_ms)
            finally:
                w_client.close()
            return out

        t_conc = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=CONCURRENCY) as ex:
            futures = [ex.submit(worker_rounds, 100 + i) for i in range(CONCURRENCY)]
            all_conc = []
            for f in futures:
                all_conc.extend(f.result())
        wall_s = time.perf_counter() - t_conc
        res["hybridConcurrent10Clients"] = {
            **stats(all_conc),
            "targetP95Under5000ms": pct(sorted(all_conc), 0.95) < 5000,
            "wallSeconds": round(wall_s, 2),
            "throughputQueriesPerSec": round(len(all_conc) / wall_s, 2),
        }
    print("  hybrid sequential:", res["hybridSequentialTotalMs"], "concurrent p95:", res["hybridConcurrent10Clients"]["p95_ms"])

    # MS-3 atomic swap
    res["atomicSnapshotSwap"] = atomic_swap_probe(store, client)
    print("  atomic swap probe:", res["atomicSnapshotSwap"])

    # SHACL
    if store.kind == "fuseki":
        res["shacl"] = shacl_probe_fuseki(client)
    else:
        res["shacl"] = shacl_probe_rdf4j(client, store.srv)
    print("  SHACL probe:", json.dumps(res["shacl"])[:600])

    # MS-8 backup & restore drill on clean volume
    if store.kind == "fuseki":
        Path(f"/tmp/crkg_bench_{store.kind}_before_restore.json").write_text(json.dumps(res, indent=2))
        res["backupRestore"] = backup_restore_drill(FusekiStore, root, (), "fuseki")
    else:
        Path(f"/tmp/crkg_bench_{store.kind}_before_restore.json").write_text(json.dumps(res, indent=2))
        res["backupRestore"] = backup_restore_drill(Rdf4jStore, root, (), "rdf4j")
    print("  backup/restore drill:", res["backupRestore"])

    client.close()
    return res


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", action="store_true", help="Keep benchmark containers and volumes running afterwards")
    parser.add_argument("--skip-restore-drill", action="store_true", help="Skip clean-volume restore drill")
    args = parser.parse_args()

    WORK.mkdir(parents=True, exist_ok=True)
    cfg_file = WORK / "fuseki-bench-config.ttl"
    cfg_file.write_text(fuseki_bench_config_xml())

    if not args.keep:
        cleanup_postgis_points()

    # Clean any stale bench containers/volumes from earlier interrupted runs
    for c in ["crkg-bench-fuseki", "crkg-bench-rdf4j", "crkg-bench-fuseki-restore", "crkg-bench-rdf4j-restore"]:
        run_cmd(["docker", "rm", "-f", c], check=False)
    for v in ["crkg-bench-fuseki-vol", "crkg-bench-rdf4j-vol", "crkg-bench-fuseki-restore-vol", "crkg-bench-rdf4j-restore-vol"]:
        run_cmd(["docker", "volume", "rm", v], check=False)

    fuseki_image = "community-resilience-knowledge-graph-graph:latest"
    run_cmd(["docker", "image", "inspect", fuseki_image])

    generate_chunks()
    setup_postgis_points()

    print("Starting isolated Fuseki 6.4.0 benchmark container on port 13031...")
    start_container(
        "crkg-bench-fuseki", fuseki_image, 13031, 3030, "crkg-bench-fuseki-vol",
        ["-e", "JAVA_TOOL_OPTIONS=-Xms512m -Xmx2g",
         "-v", f"{cfg_file.resolve()}:/opt/fuseki/config.ttl:ro"],
        "/fuseki/databases",
        ["--conf", "/opt/fuseki/config.ttl"],
    )
    wait_http("http://localhost:13031/$/server", method="GET", timeout_s=90)

    results = {"generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(), "envelope": {"concurrency": CONCURRENCY, "p95TargetMs": P95_TARGET_S * 1000, "triples": EXPECTED_TRIPLES}, "stores": []}
    fuseki_res = bench_store(FusekiStore("http://localhost:13031", "bench"), "fuseki", "Apache Jena Fuseki 6.4.0 (TDB2)", "http://localhost:13031", "crkg-bench-fuseki")
    results["stores"].append(fuseki_res)
    Path("/tmp/crkg_bench_fuseki_full.json").write_text(json.dumps(fuseki_res, indent=2))
    Path("/tmp/crkg_bench_partial.json").write_text(json.dumps(results, indent=2))

    # Free fuseki bench container memory before starting RDF4J (keep data on its volume or stop? Stop container to free RAM without deleting volume)
    if not args.keep:
        run_cmd(["docker", "rm", "-f", "crkg-bench-fuseki"], check=False)
        run_cmd(["docker", "volume", "rm", "crkg-bench-fuseki-vol"], check=False)

    print("Starting isolated RDF4J 6.1.0 (LmdbStore) benchmark container on port 18080...")
    run_cmd(["docker", "volume", "create", "crkg-bench-rdf4j-vol"])
    run_cmd([
        "docker", "run", "-d", "--name", "crkg-bench-rdf4j",
        "-p", "18080:8080",
        "-e", "JAVA_TOOL_OPTIONS=-Dorg.eclipse.rdf4j.appdata.basedir=/var/rdf4j -Xms1g -Xmx2g",
        "-v", "crkg-bench-rdf4j-vol:/var/rdf4j",
        "crkg-rdf4j-bench:6.1.0",
    ])
    time.sleep(15)
    wait_http("http://localhost:18080/", method="GET", timeout_s=90)
    rdf4j_res = bench_store(Rdf4jStore("http://localhost:18080", "bench"), "rdf4j", "Eclipse RDF4J 6.1.0 (LmdbStore, Java 25)", "http://localhost:18080", "crkg-bench-rdf4j")
    results["stores"].append(rdf4j_res)
    Path("/tmp/crkg_bench_rdf4j_full.json").write_text(json.dumps(rdf4j_res, indent=2))

    Path("/tmp/crkg_bench_results.json").write_text(json.dumps(results, indent=2))

    if not args.keep:
        for c in ["crkg-bench-fuseki", "crkg-bench-rdf4j"]:
            run_cmd(["docker", "rm", "-f", c], check=False)
        for v in ["crkg-bench-fuseki-vol", "crkg-bench-rdf4j-vol"]:
            run_cmd(["docker", "volume", "rm", v], check=False)
        cleanup_postgis_points()
        shutil.rmtree(WORK / "chunks", ignore_errors=True)
        if cfg_file.exists():
            cfg_file.unlink()

    print("Benchmark complete. JSON written to /tmp/crkg_bench_results.json")


if __name__ == "__main__":
    main()
