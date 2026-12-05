"""Truy xuất sự kiện ECT-QA cho Cơ chế 2: Qdrant (lọc cứng công ty + cửa sổ, cosine, thưởng track mềm) -> Neo4j (đi theo [TIẾP_THEO] để phủ các quý) -> danh sách sự kiện theo ngân sách token.
Không từ chối sớm: luôn trả danh sách (có thể rỗng) cùng các cờ, để LLM trả lời quyết định từ chối.

    from retrieve import Retriever;  r = Retriever(cfg);  out = r.retrieve(question, period_start="2021-Q1", period_end="2021-Q4", tracks=["cash_flow"], companies=["EOG Resources, Inc."])
"""
from __future__ import annotations
import sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from qdrant_client import QdrantClient, models as qm
from neo4j import GraphDatabase
from tam.embedding.factory import _build
from tam.embedding.registry import DENSE_PROVIDERS

from ect_cfg import CORPUS, COLLECTION, Neo   # kho và nhãn Neo4j theo ECT_PROFILE (t3: 2020-Q1..2023-Q4; t4: ..2024-Q4)


def qidx(p: str | None) -> int | None:
    return None if not p else int(p[:4]) * 4 + int(p[-1]) - 1


def qname(i: int) -> str:
    return f"{i // 4}-Q{i % 4 + 1}"


def fmt(e: dict) -> str:
    when = e["period_start"] if e["period_start"] == e["period_end"] else f"{e['period_start']} → {e['period_end']}"
    return f"[{e['company']} | {when} | {e['track']}/{e['metric']} | {e['basis']}] {e['claim']} Evidence: \"{e['evidence']}\" (value: {e['value']})"


class Retriever:
    def __init__(self, cfg, collection=COLLECTION, profile="openai_small_surplus", k=100, bonus=0.03, union=True, expand=True, seeds=20, quota=2, budget_tokens=12000, min_pool=10, expand_by="metric"):
        self.expand_by = expand_by; self.k, self.bonus, self.union, self.expand, self.seeds, self.quota, self.budget, self.min_pool, self.col = k, bonus, union, expand, seeds, quota, budget_tokens, min_pool, collection
        v = cfg.vector_store; self.qd = QdrantClient(url=v.url, api_key=v.api_key or None, timeout=120)
        g = cfg.graph_store; self.neo = Neo(GraphDatabase.driver(g.url, auth=(g.user, g.password)))
        self.emb = _build("dense", DENSE_PROVIDERS, cfg.embedding.profiles["dense"][profile].to_dict(masked=False))

    def _filter(self, companies, a, b, ids=None, exclude=None):
        must = []
        if companies: must.append(qm.FieldCondition(key="company", match=qm.MatchAny(any=list(companies))))
        if b is not None: must.append(qm.FieldCondition(key="start_idx", range=qm.Range(lte=b)))
        if a is not None: must.append(qm.FieldCondition(key="end_idx", range=qm.Range(gte=a)))
        if ids is not None: must.append(qm.FieldCondition(key="event_id", match=qm.MatchAny(any=list(ids))))
        must_not = [qm.FieldCondition(key="company", match=qm.MatchAny(any=list(exclude)))] if exclude else None   # nhóm bù: loại các công ty đã khớp
        return qm.Filter(must=must, must_not=must_not) if (must or must_not) else None

    def _search(self, vec, flt, limit, T):
        t0 = time.perf_counter(); r = [(p.payload, p.score) for p in self.qd.query_points(self.col, query=vec, query_filter=flt, limit=limit, with_payload=True).points]; T["qdrant_s"] += time.perf_counter() - t0; T["n_qdrant"] += 1; return r

    def retrieve(self, question: str, period_start=None, period_end=None, tracks=(), companies=(), n_other=0):
        T = dict(embed_s=0.0, qdrant_s=0.0, neo4j_expand_s=0.0, neo4j_fetch_s=0.0, n_qdrant=0); t_all = time.perf_counter()
        t0 = time.perf_counter(); vec = self.emb.embed([question])[0]; T["embed_s"] = time.perf_counter() - t0; tracks = set(tracks); flags = []
        a, b = qidx(period_start), qidx(period_end)
        if not companies and not n_other: flags.append("no_company_filter")
        if n_other: flags.append(f"other_companies_x{n_other}")      # n_other tên công ty không khớp metadata: lấy K x n_other sự kiện từ các công ty còn lại
        ladder = [(a, b)]
        if a is not None or b is not None:           # nới ±1 quý, rồi bỏ lọc thời gian
            ladder += [(None if a is None else a - 1, None if b is None else b + 1), (None, None)]
        groups = [[c] for c in companies] or ([None] if not n_other else [])      # mỗi công ty khớp được một truy vấn riêng (top K cho từng công ty), tránh một công ty chiếm hết
        mult = [1] * len(groups)
        if n_other:                                       # nhóm bù: một truy vấn loại trừ công ty đã khớp, top K x n_other vào pool (tìm 3 K n_other ứng viên, phần còn lại vào `rest`)
            groups.append(None); mult.append(n_other)
        ex_for = lambda gi: list(companies) if (n_other and gi == len(groups) - 1 and companies) else None
        for step, (lo, hi) in enumerate(ladder):
            by = [self._search(vec, self._filter(g, lo, hi, exclude=ex_for(gi)), 3 * self.k * mult[gi], T) for gi, g in enumerate(groups)]
            if sum(len(h) for h in by) >= self.min_pool: break
        win = ladder[step]
        if step: flags.append("window_widened" if step == 1 else "window_dropped")
        bonus = lambda p: self.bonus if p["track"] in tracks else 0
        pool, rest = {}, {}                              # pool: top K mỗi công ty; rest: các ứng viên còn lại (để điền cho đủ token)
        for gi, hits in enumerate(by):
            kk = self.k * mult[gi]
            boosted = sorted(((s + bonus(p), p) for p, s in hits), key=lambda x: -x[0])
            for bs, p in boosted[:kk]: pool[p["event_id"]] = bs
            if self.union:                               # hợp thêm top K thuần cosine (che lỗi track)
                for p, s in hits[:kk]: pool.setdefault(p["event_id"], s + bonus(p))
            for bs, p in boosted[kk:]: rest[p["event_id"]] = bs
        n_pool = len(pool); scores = dict(pool)
        lo = CORPUS[0] if a is None else max(a, CORPUS[0]); hi = CORPUS[1] if b is None else min(b, CORPUS[1])   # mở rộng graph chỉ trong cửa sổ GỐC của câu hỏi (không theo cửa sổ đã nới/bỏ)
        if self.expand and pool and lo <= hi:
            seeds = [i for i, _ in sorted(scores.items(), key=lambda x: -x[1])[:self.seeds * len(groups)]]
            t0 = time.perf_counter()
            with self.neo.session() as s:
                rows = s.run("UNWIND $ids AS id MATCH (s:Event {event_id: id})-[:TIẾP_THEO*1..80]-(e:Event) WHERE (e.metric = s.metric OR $by = 'track') AND e.start_idx <= $hi AND e.end_idx >= $lo RETURN DISTINCT e.event_id AS id", ids=seeds, lo=lo, hi=hi, by=self.expand_by).data()
            T["neo4j_expand_s"] = time.perf_counter() - t0
            new = [r["id"] for r in rows if r["id"] not in scores]
            if new:
                for p, sc in self._search(vec, self._filter(None, None, None, ids=new), len(new), T): scores[p["event_id"]] = sc + bonus(p)
        after_graph = list(scores)
        for i, v in rest.items(): scores.setdefault(i, v)          # điền tiếp cho đủ token bằng ứng viên vector xếp kế (đã nằm trong cửa sổ/lọc)
        t0 = time.perf_counter()
        with self.neo.session() as s:
            ev = {r["e"]["event_id"]: dict(r["e"]) for r in s.run("MATCH (e:Event) WHERE e.event_id IN $ids RETURN e", ids=list(scores)).data()}
        T["neo4j_fetch_s"] = time.perf_counter() - t0
        order = sorted(ev, key=lambda i: -scores[i]); chosen, used, per = [], 0, {}
        cost = lambda i: len(fmt(ev[i])) // 4 + 1
        for i in order:                              # hạn mức: mỗi (công ty, quý) giữ ít nhất `quota` sự kiện điểm cao nhất
            key = (ev[i]["stock"], ev[i]["start_idx"])
            if per.get(key, 0) < self.quota and used + cost(i) <= self.budget: chosen.append(i); used += cost(i); per[key] = per.get(key, 0) + 1
        for i in order:
            if i not in chosen and used + cost(i) <= self.budget: chosen.append(i); used += cost(i)
        events = sorted((dict(ev[i], score=scores[i], from_pool=i in pool) for i in chosen), key=lambda e: (e["company"], e["start_idx"], e["end_idx"], -e["score"]))
        T["total_s"] = time.perf_counter() - t_all
        return dict(timing=T, tokens_all=sum(cost(i) for i in ev), n_graph=len(after_graph), events=events, n_pool=n_pool, n_expanded=len(scores) - n_pool, tokens=used, flags=flags, window=(qname(lo), qname(hi)) if lo <= hi else None, event_ids_pool=list(pool), event_ids_graph=after_graph, event_ids_all=list(scores))
