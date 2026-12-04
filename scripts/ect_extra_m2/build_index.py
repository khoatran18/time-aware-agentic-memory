"""Dựng chỉ mục sự kiện ECT-QA (Cơ chế 2): đọc events_pf.json của Bảng III (`t3_old`) và IV (`t4_new`), nhúng, nạp Qdrant và Neo4j.

- Chuỗi nhúng: `Công ty (mã) | start → end | track | claim` (một mốc nếu start = end). Embedding `embedding.profiles.dense.openai_small_surplus`
  (text-embedding-3-small, 1536 chiều, qua Surplus; cache `data/llm_cache/embed_openai_api/`, chạy lại không tốn lần gọi).
- Qdrant (collection `--collection`, cosine): payload vừa đủ để lọc: company, sector, track, basis, period_start/end, start_idx/end_idx (= năm*4 + quý-1; kỳ chồng lấn:
  start_idx <= b và end_idx >= a), year (năm của transcript nguồn, để tách Bảng III/IV khi nạp cả hai) và event_id (tra claim, evidence... ở Neo4j).
- Neo4j: mỗi sự kiện một node `:Event` (mọi thuộc tính, gồm claim, evidence, value); các node cùng (công ty, track) nối `[:TIẾP_THEO]` theo (start_idx, end_idx, event_id).
  Không có node quý hay node (công ty, track).

    python scripts/ect_extra_m2/build_index.py --dry-run                 # mặc định chỉ Bảng III (t3_old); thêm --tags t3_old t4_new cho cả hai
    python scripts/ect_extra_m2/build_index.py --stage embed qdrant      # nhúng (gọi API Surplus) rồi nạp Qdrant
    python scripts/ect_extra_m2/build_index.py --stage neo4j             # nạp Neo4j (cần container Neo4j chạy)
"""
from __future__ import annotations

import argparse, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from ect_cfg import COLLECTION, TAGS, LABEL, Neo
from tam.config.loader import load_config
from tam.config.logging import get_logger, setup_logging
from tam.embedding.factory import _build
from tam.embedding.registry import DENSE_PROVIDERS

PAYLOAD = ("event_id", "company", "sector", "track", "basis", "period_start", "period_end", "start_idx", "end_idx", "year")   # Qdrant: chỉ trường để lọc; đủ thuộc tính nằm ở Neo4j


def qidx(p: str) -> int:
    """'2021-Q3' -> 2021*4 + 2."""
    return int(p[:4]) * 4 + int(p[-1]) - 1


def load_rows(tags: list[str]) -> list[dict]:
    rows = []
    for tag in tags:
        pf = json.loads((ROOT / "local/ect_ingest" / tag / "events_pf.json").read_text())
        for name in sorted(pf):
            d = pf[name]; sq = f"{d['year']}-{d['quarter'].upper()}"
            for i, e in enumerate(d["events"]):
                if not e.get("period_start") or not e.get("period_end"): continue
                s, t = e["period_start"], e["period_end"]
                rows.append(dict(event_id=f"{name}#{i}", source=name, company=d["company"], stock=d["stock"], sector=d["sector"],
                                 year=int(d["year"]), quarter=d["quarter"].upper(), source_quarter=sq, track=e["track"], metric=e["metric"], kind=e.get("kind", "level"),
                                 scope=e.get("scope", "company"), basis=e["basis"], is_current=bool(e.get("is_current")), value=e.get("value", ""), claim=e["claim"],
                                 evidence=e.get("evidence", ""), period_start=s, period_end=t, start_idx=qidx(s), end_idx=qidx(t)))
    return rows


def embed_text(r: dict) -> str:
    when = r["period_start"] if r["period_start"] == r["period_end"] else f"{r['period_start']} → {r['period_end']}"
    return f"{r['company']} ({r['stock']}) | {when} | {r['track']} | {r['claim']}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tags", nargs="+", default=None, help="mặc định theo ECT_PROFILE (t3: t3_old; t4: t3_old t4_new)"); ap.add_argument("--stage", nargs="+", default=[], choices=["embed", "qdrant", "neo4j"])
    ap.add_argument("--collection", default=COLLECTION); ap.add_argument("--profile", default="openai_small_surplus"); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, help="chỉ lấy N sự kiện đầu (thử nhỏ)")
    a = ap.parse_args()
    cfg = load_config(); setup_logging(cfg); log = get_logger("build_index")
    rows = load_rows(a.tags or TAGS)
    if a.limit: rows = rows[:a.limit]
    texts = [embed_text(r) for r in rows]
    print(f"sự kiện {len(rows)} | công ty {len({r['stock'] for r in rows})} | độ dài chuỗi nhúng trung bình {sum(map(len, texts)) / max(1, len(texts)):.0f} ký tự (~{sum(map(len, texts)) / max(1, len(texts)) / 4:.0f} token)")
    for t in texts[:3]: print("  ", t[:220])
    if a.dry_run or not a.stage: return
    emb = _build("dense", DENSE_PROVIDERS, cfg.embedding.profiles["dense"][a.profile].to_dict(masked=False))
    vecs = None
    if "embed" in a.stage or "qdrant" in a.stage:
        t0 = time.time(); vecs = emb.embed(texts); print(f"nhúng xong {len(vecs)} vector, {emb.dim} chiều, {time.time() - t0:.0f}s, cache hit/miss {emb._cache.hits}/{emb._cache.misses}")
    if "qdrant" in a.stage:
        from qdrant_client import QdrantClient, models as qm
        v = cfg.vector_store; cl = QdrantClient(url=v.url, api_key=v.api_key or None, timeout=120)
        if cl.collection_exists(a.collection): cl.delete_collection(a.collection)
        cl.create_collection(a.collection, vectors_config=qm.VectorParams(size=emb.dim, distance=qm.Distance.COSINE))
        for f, t in (("company", "keyword"), ("sector", "keyword"), ("track", "keyword"), ("basis", "keyword"), ("start_idx", "integer"), ("end_idx", "integer"), ("year", "integer")):
            cl.create_payload_index(a.collection, f, {"keyword": qm.PayloadSchemaType.KEYWORD, "integer": qm.PayloadSchemaType.INTEGER}[t])
        for s in range(0, len(rows), 500):
            cl.upsert(a.collection, points=[qm.PointStruct(id=s + i, vector=vecs[s + i], payload={k: rows[s + i][k] for k in PAYLOAD}) for i in range(len(rows[s:s + 500]))], wait=True)
        print("Qdrant", a.collection, cl.count(a.collection).count, "điểm")
    if "neo4j" in a.stage:
        from neo4j import GraphDatabase
        g = cfg.graph_store; drv = Neo(GraphDatabase.driver(g.url, auth=(g.user, g.password))); sfx = "" if LABEL == "Event" else "_t4"
        with drv.session() as s:
            s.run(f"CREATE CONSTRAINT ect_event_id{sfx} IF NOT EXISTS FOR (e:Event) REQUIRE e.event_id IS UNIQUE")
            s.run(f"CREATE INDEX ect_event_ct{sfx} IF NOT EXISTS FOR (e:Event) ON (e.stock, e.track)")
            s.run(f"CREATE INDEX ect_event_period{sfx} IF NOT EXISTS FOR (e:Event) ON (e.start_idx)")
            s.run("MATCH (e:Event) DETACH DELETE e")
            for k in range(0, len(rows), 1000): s.run("UNWIND $rows AS r CREATE (e:Event) SET e = r", rows=rows[k:k + 1000])
            groups: dict[tuple, list] = {}
            for r in rows: groups.setdefault((r["stock"], r["track"]), []).append(r)
            pairs = [{"a": x["event_id"], "b": y["event_id"]} for lst in groups.values() for x, y in zip(*(lambda L: (L, L[1:]))(sorted(lst, key=lambda r: (r["start_idx"], r["end_idx"], r["event_id"]))))]
            for k in range(0, len(pairs), 2000):
                s.run("UNWIND $p AS x MATCH (a:Event {event_id: x.a}), (b:Event {event_id: x.b}) CREATE (a)-[:TIẾP_THEO]->(b)", p=pairs[k:k + 2000])
            n = s.run("MATCH (e:Event) RETURN count(e) AS c").single()["c"]; m = s.run("MATCH (:Event)-[r:TIẾP_THEO]->(:Event) RETURN count(r) AS c").single()["c"]
        print(f"Neo4j: {n} node Event, {m} cạnh TIẾP_THEO, {len(groups)} nhóm (công ty, track)")
        drv.close()


if __name__ == "__main__":
    main()
