"""Truy vấn, trả lời và chấm bộ câu hỏi VersionQA-Software (M3 mới), cùng khung với VersionRAG; chỉ phần dữ liệu đưa vào ngữ cảnh là của mình.
Chép từ VersionRAG (jofulab/versionrag, MIT): prompt phân loại câu hỏi (`query_parse_extra_m3.md`, có {document_catalog}), ba prompt trả lời (`answer_content/listing/change_extra_m3.md`),
định dạng ngữ cảnh `Context:\\n...\\n\\nQuestion: ...`, danh mục tài liệu đưa vào prompt phân loại, top-k 15 chunk cho câu nội dung, hàm `normalize_version`.
Của mình: nguồn dữ liệu (Qdrant docs/changelog bge_m3 dense, Neo4j Section/Change), cách định tuyến theo `doc_type` của tài liệu, ngữ cảnh gồm text nguyên văn của chunk + `op` + `note`,
chuỗi `SUPERSEDED_BY` cho câu hỏi thay đổi của docs, và prompt judge (`judge_extra_m3.md`, viết theo CODEBOOK của họ: khớp "target fact"; evaluator.py của họ chỉ là TODO nên không có prompt gốc).
Khác họ (ghi trong tài liệu): họ dùng hybrid dense+sparse (text-embedding-3-small), mình chỉ dense (bge_m3); họ lấy Change bằng Cypher theo khoảng phiên bản, mình lấy bằng tìm vector có lọc; judge gpt-5.4 của họ, mình dùng gpt-5.4-mini.
Chạy (cần Qdrant, Neo4j `tam-neo4j-versionqa`, SURPLUS_GPT54_API_KEY; profile `surplus_gpt_5_4_mini` = reasoning_effort none, thinking TẮT; mỗi bước LLM có cache riêng):
    python scripts/versionqa_extra_m3/query_run.py --dry-run                 # dựng danh mục, in prompt, nhúng 3 câu, thử truy xuất; không gọi LLM
    python scripts/versionqa_extra_m3/query_run.py --limit 3                 # 3 câu mỗi loại (18 câu)
    python scripts/versionqa_extra_m3/query_run.py                           # đủ 869 câu, một lần
Cache `data/llm_cache/surplus_gpt54mini_{query_parse,answer,judge}_m3/`. Ghi `local/versionqa/query_run/results.jsonl` và in bảng accuracy theo loại."""
import argparse, csv, json, re, sys, time, uuid
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal, Optional
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from pydantic import BaseModel, Field
from versionrag_utils import normalize_version
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm, get_llm_for_role
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured

PROFILE = "surplus_gpt_5_4_mini"; NEO4J_URL = "bolt://127.0.0.1:7688"; DOCS, CHG = "versionqa_docs_extra_m3", "versionqa_changelog_extra_m3"
NO_CHANGE = False
K_CONTENT, K_CHANGE, K_SECTIONS = 5, 20, 6   # top-k chunk câu nội dung (như họ), chunk câu thay đổi, số section lấy chuỗi
INF = 1_000_000
EVAL_TYPE = {"Content Retrieval": "content_retrieval", "Content Retrieval Complex": "content_retrieval", "Version-Specific Content Retrieval": "content_version_specific",
             "Version Listing & Inquiry": "version_listing", "Change Retrieval (e)": "change_retrieval_explicit", "Change Retrieval (i)": "change_retrieval_implicit"}
# bảng accuracy của bài VersionRAG (gpt-5.4-mini; Bảng 1 trong note 06 §9.3) để đặt cạnh khi báo cáo: điền tay sau khi đọc lại, không dùng trong chấm.


class Parsed(BaseModel):
    query_type: Literal["content_retrieval", "content_version_specific", "version_listing", "change_retrieval_explicit", "change_retrieval_implicit"] = Field(description=(
        "Classify the query:\n- content_retrieval: General questions about document content without specific version\n- content_version_specific: Questions about content IN a specific version (e.g. 'What is X in version Y?')\n"
        "- version_listing: Questions about available versions, version counts, version existence\n- change_retrieval_explicit: Questions about documented changes from changelogs\n"
        "- change_retrieval_implicit: Questions about undocumented changes detected between versions (e.g. 'When was X added/removed?')"))
    document: Optional[str] = Field(default=None, description="Document name mentioned in query, e.g. 'assert', 'errors', 'bootstrap', 'spark'. Lowercase.")
    version: Optional[str] = Field(default=None, description="Specific version if mentioned, e.g. '15.14.0', '5.3.3'. None if no version specified.")
    version_from: Optional[str] = Field(default=None, description="Start version for range queries, e.g. 'What changed between X and Y'")
    version_to: Optional[str] = Field(default=None, description="End version for range queries")
    category: Optional[str] = Field(default=None, description="Category if identifiable, exactly as named in the catalog above, e.g. 'nodejs', 'golang', 'pandas', 'nvidia_tensorrt-llm'. Lowercase.")   # mô tả của họ ghi ví dụ 'node.js', 'apache spark' (corpus khác); đổi cho khớp danh mục của mình


class Ans(BaseModel): answer: str


class Verdict(BaseModel):
    correct: bool
    reason: str = ""


class World:
    """Sổ danh mục (registry) và các kết nối: Qdrant, Neo4j, mô hình nhúng."""
    def __init__(self, cfg, embed_profile="bge_m3"):
        from neo4j import GraphDatabase
        from qdrant_client import QdrantClient
        from tam.embedding.factory import _build
        from tam.embedding.registry import DENSE_PROVIDERS
        reg = json.loads((ROOT / "local/versionqa/registry.json").read_text())
        self.docs = {}; self.cats = defaultdict(list)
        for c, ds in reg.items():
            for d, v in ds.items():
                self.docs[d] = dict(category=c, doc_type=v["doc_type"], versions=[x["version"] for x in v["versions"]], seq={x["version"]: x["seq"] for x in v["versions"]})
                self.cats[c].append(d)
        prof = cfg.embedding.profiles["dense"][embed_profile].to_dict(masked=False); prof.update(max_seq_length=1536, batch_size=8)
        self.emb = _build("dense", DENSE_PROVIDERS, prof)
        v = cfg.vector_store; self.qd = QdrantClient(url=v.url, api_key=v.api_key or None, timeout=120)
        g = cfg.graph_store; self.neo = GraphDatabase.driver(NEO4J_URL, auth=(g.user, g.password))
        self.describe_docs()

    def describe_docs(self, max_chars=300, max_l2=10):
        """Mô tả ngắn mỗi tài liệu docs cho danh mục (người dùng chốt 2026-12-06; họ chỉ ghi tên, loại, số phiên bản): tiêu đề cấp 1 và vài tiêu đề cấp 2 lấy từ các section đang hiệu lực, theo thứ tự trong file. Không LLM, không luật theo từ khóa."""
        with self.neo.session() as ses:
            rows = ses.run("MATCH (n:Section) WHERE n.seq_end = 1000000 RETURN n.document AS d, n.section_id AS s, n.seq AS q ORDER BY n.document, n.seq").data()
        by = defaultdict(list)
        for r in rows: by[r["d"]].append(r["s"])
        for d, ids in by.items():
            if d not in self.docs: continue
            l1, l2 = [], []
            for sid in ids:
                parts = [re.sub(r"^[\d.]+\s*", "", x).strip(" \uf0c1#¶") for x in sid.split(" > ")]
                if parts and parts[0] and parts[0] not in l1: l1.append(parts[0])
                if len(parts) > 1 and parts[1] and parts[1] not in l2: l2.append(parts[1])
            desc = "; ".join(l1[:1]) + (" — sections: " + "; ".join(l2[:max_l2]) if l2 else "")
            self.docs[d]["desc"] = desc[:max_chars]
        with self.neo.session() as ses:   # changelog: tên sản phẩm lấy từ tiêu đề cấp 1 phổ biến nhất của mục thay đổi, bỏ số phiên bản và ngày
            crow = ses.run("MATCH (n:Change) RETURN n.document AS d, n.section AS s, count(*) AS c").data()
        cnt = defaultdict(Counter)
        for r in crow:
            seg = re.sub(r"\s+", " ", re.sub(r"\([^)]*\)|[\d.]+|[#]", " ", (r["s"] or "").split(" > ")[0])).strip()
            if seg: cnt[r["d"]][seg] += r["c"]
        for d, c in cnt.items():
            if d in self.docs and c: self.docs[d]["desc"] = f"{c.most_common(1)[0][0]} (release notes: the changes of each version)"[:max_chars]

    def catalog(self) -> str:   # như `build_document_catalog` của họ
        lines = [f"The system contains {len(self.docs)} documents across {len(self.cats)} categories:", ""]
        for c, ds in sorted(self.cats.items()):
            lines.append(f'Category "{c}":')
            lines += [f'  - "{d}" ({self.docs[d]["doc_type"]}, {len(self.docs[d]["versions"])} versions)' + (f': {self.docs[d]["desc"]}' if self.docs[d].get("desc") else "") for d in sorted(ds)]
            lines.append("")
        return "\n".join(lines)

    def search(self, col: str, vec, must: list, k: int):
        from qdrant_client import models as qm
        return self.qd.query_points(col, query=vec, query_filter=qm.Filter(must=must) if must else None, limit=k, with_payload=True).points


def cond(key: str, value=None, gte=None, lte=None, gt=None):
    from qdrant_client import models as qm
    if value is not None: return qm.FieldCondition(key=key, match=qm.MatchValue(value=value))
    return qm.FieldCondition(key=key, range=qm.Range(gte=gte, lte=lte, gt=gt))


def resolve(w: World, p: Parsed) -> dict:
    """Hậu xử lý như họ: chỉ `normalize_version` cho ba trường phiên bản; document và category giữ đúng giá trị LLM trả (sai thì bộ lọc khớp rỗng, như họ).
    Thêm `doc_ok`/`ver_ok` chỉ để chẩn đoán và để đổi phiên bản sang `seq` khi tài liệu có trong sổ."""
    vers = {k: (normalize_version(getattr(p, k)) if getattr(p, k) else None) for k in ("version", "version_from", "version_to")}
    doc, cat = p.document, p.category; known = doc in w.docs
    return dict(doc=doc, cat=cat, doc_ok=known if doc else None, cat_ok=(cat in w.cats) if cat else None, ver_ok={k: (v in w.docs[doc]["seq"]) if (v and known) else None for k, v in vers.items()}, **vers)


def seq_of(w: World, doc, v):
    """seq của phiên bản v trong tài liệu doc; None nếu tài liệu hoặc phiên bản không có trong sổ (lọc đúng chuỗi của họ sẽ cho kết quả rỗng)."""
    return w.docs[doc]["seq"].get(v) if doc in w.docs and v else None


def retrieve(w: World, p: Parsed, r: dict, qvec) -> tuple[str, dict]:
    """Trả (ngữ cảnh dạng chữ, thông tin chẩn đoán). Bộ lọc dùng đúng giá trị LLM trả (document, category so đúng chuỗi), không tự cứu; sai thì rỗng như họ.
    version_listing → sổ phiên bản; content → docs hoặc changelog tùy `doc_type` (họ có một collection chứa cả hai: chưa biết tài liệu thì tìm cả hai và gộp theo điểm), phiên bản hỏi thì lọc khoảng hiệu lực;
    change → theo doc_type: changelog → các mục Change; documentation → chuỗi node của section; chưa biết tài liệu → cả hai."""
    qt, doc = p.query_type, r["doc"]
    if NO_CHANGE and qt.startswith("change"): qt = "content_version_specific" if (r["version"] or r["version_to"]) else "content_retrieval"; r = {**r, "version": r["version"] or r["version_to"]}   # ablation bỏ Change
    info = dict(n_ctx=0); known = doc in w.docs; dt = w.docs[doc]["doc_type"] if known else None
    if qt == "version_listing":
        ds = [doc] if known else ([] if doc else [d for d in w.cats.get((r["cat"] or "").lower(), [])] if r["cat"] else list(w.docs))
        lines = [f"- {d}: v{v} ({w.docs[d]['doc_type']})" for d in ds for v in w.docs[d]["versions"]]; info["n_ctx"] = len(lines); return "\n\n".join(lines), info
    base = [cond("document", doc)] if doc else []
    if r["cat"]: base.append(cond("category", r["cat"]))
    if qt in ("content_retrieval", "content_version_specific"):
        pts = []; vsp = qt == "content_version_specific" and r["version"]
        if dt in ("documentation", None):
            must = list(base)
            if vsp:
                s = seq_of(w, doc, r["version"])
                if known and s is None: must = None   # phiên bản không có trong sổ: họ lọc đúng chuỗi nên rỗng
                elif s is not None: must += [cond("seq", lte=s), cond("seq_end", gte=s)]
                else: must.append(cond("version", r["version"]))   # tài liệu chưa rõ: lọc đúng chuỗi phiên bản như họ
            if must is not None: pts += [("docs", x) for x in w.search(DOCS, qvec, must, K_CONTENT)]
        if dt in ("changelog", None):
            must = list(base) + ([cond("version", r["version"])] if vsp else []); pts += [("changelog", x) for x in w.search(CHG, qvec, must, K_CONTENT)]
        pts = sorted(pts, key=lambda t: -t[1].score)[:K_CONTENT]; info.update(n_ctx=len(pts), source=dict(Counter(c for c, _ in pts)))
        return "\n\n".join(f"--- Document: {x.payload['document']}, Version: {x.payload['version']} ---\n{x.payload['chunk']}" for _, x in pts), info
    parts = []; info["source"] = dt or "both"; v, vf, vt = r["version"] or r["version_to"], r["version_from"], r["version_to"]
    if dt in ("changelog", None):
        must = list(base)
        if known and vf and vt and seq_of(w, doc, vf) is not None and seq_of(w, doc, vt) is not None: must += [cond("seq", gt=seq_of(w, doc, vf), lte=seq_of(w, doc, vt))]
        elif v: must.append(cond("version", v))
        pts = w.search(CHG, qvec, must, K_CHANGE if dt else K_CHANGE // 2); info["n_changelog"] = len(pts)
        seen = {}
        for x in pts: seen.setdefault(x.payload["node_id"], x)   # nhiều chunk của một node chỉ lấy một lần
        with w.neo.session() as ses:   # chỉ note, như `description` của họ và như nguyên tắc M3 cũ (node là thông tin đã tóm, không kèm text gốc)
            notes = {r_["id"]: r_["note"] for r_ in ses.run("MATCH (n:Change) WHERE n.node_id IN $ids RETURN n.node_id AS id, n.note AS note", ids=list(seen)).data()}
        parts += [f"- [{x.payload['op']}] {x.payload.get('from_version') or ''} → {x.payload['version']}: {x.payload.get('section', '').split(' > ')[-1]} — {(notes.get(i) or x.payload['chunk'][:300]).strip().replace(chr(10), chr(10) + '    ')}" for i, x in seen.items()]   # chỉ note (node nào không có note mới dùng đầu chunk)
    if dt in ("documentation", None):
        must = list(base); s = seq_of(w, doc, v) if known else None; sf, st = (seq_of(w, doc, vf), seq_of(w, doc, vt)) if known and vf and vt else (None, None)
        if sf is not None and st is not None: must += [cond("seq", gt=sf, lte=st)]   # khoảng (from, to]: node tạo ở các phiên bản sau from đến to (sửa 2026-12-08; trước đó khoảng bị thu về đúng version_to)
        elif s is not None: must.append(cond("seq", s))
        elif v and not known: must.append(cond("version", v))
        pts = [] if (v and known and s is None and sf is None) else w.search(DOCS, qvec, must, 30)   # phiên bản không có trong sổ: lọc đúng chuỗi như họ nên rỗng
        best = {}
        for x in pts: best.setdefault((x.payload["document"], x.payload["section_id"]), x)
        keys = list(best)[: K_SECTIONS if dt else K_SECTIONS // 2]; info["n_sections"] = len(keys); hit = {x.payload["node_id"]: x.payload["chunk"] for x in pts}
        with w.neo.session() as ses:
            for d, sid in keys:
                rows = ses.run("MATCH (n:Section {document: $d, section_id: $s}) RETURN n.node_id AS id, n.version AS v, n.seq AS seq, n.op AS op, n.note AS note, n.text AS text ORDER BY n.seq", d=d, s=sid).data()
                vs = w.docs[d]["versions"]; out = [f'- Section "{sid}" of {d}:']
                for n in rows:
                    prev = vs[vs.index(n["v"]) - 1] if n["v"] in vs and vs.index(n["v"]) > 0 else ""
                    out.append(f"  - [{n['op']}] {prev} → {n['v']}" + (": " + n["note"].strip().replace("\n", "\n    ") if n["note"] else ""))
                parts.append("\n".join(out))
    info["n_ctx"] = len(parts)
    return "\n\n".join(parts), info


def main():
    global K_CONTENT, NO_CHANGE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--eval", default="dataset/external/versionqa/software/evaluation/evaluation_set.csv"); ap.add_argument("--out-dir", default="local/versionqa/query_run")
    ap.add_argument("--profile", default=None, help="ghi đè profile trả lời; mặc định theo llm.roles.answer_extra_m3"); ap.add_argument("--workers", type=int, default=10); ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--limit", type=int, help="N câu mỗi loại, cách đều"); ap.add_argument("--sample", type=int, help="tổng N câu, chia đều theo loại, cách đều"); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--ids", type=int, nargs="+", help="chỉ chạy các câu có chỉ số dòng này (0-based, trong evaluation_set.csv)"); ap.add_argument("--no-change", action="store_true", help="ablation: câu Change đi đường Content (top-K chunk gốc, lọc document và phiên bản), không note, không chuỗi graph"); ap.add_argument("--cache-tag", default="", help="hậu tố thư mục cache trả lời (ablation dùng cache riêng)"); ap.add_argument("--no-judge", action="store_true", help="không gọi judge, chỉ lưu câu trả lời"); ap.add_argument("--k-content", type=int, default=K_CONTENT, help="số chunk cho câu Content/Version-Specific (mặc định 5)"); a = ap.parse_args(); K_CONTENT = a.k_content; NO_CHANGE = a.no_change
    rows = list(csv.DictReader(open(ROOT / a.eval)))
    if a.limit:
        by = defaultdict(list); [by[r["Type"]].append(r) for r in rows]
        rows = [r for t in sorted(by) for r in by[t][:: max(1, len(by[t]) // a.limit)][: a.limit]]
    if a.sample:
        by = defaultdict(list); [by[r["Type"]].append(r) for r in rows]; ts = sorted(by); q = [a.sample // len(ts) + (k < a.sample % len(ts)) for k in range(len(ts))]
        rows = [r for t, n in zip(ts, q) for r in by[t][:: max(1, len(by[t]) // n)][:n]]
    orig = list(range(len(rows)))
    if a.ids: rows = [rows[i] for i in a.ids]; orig = list(a.ids)
    cfg = load_config(); run_dir = setup_logging(cfg); w = World(cfg); sys_parse = prompt_path("query_parse_extra_m3").read_text(encoding="utf-8").replace("{document_catalog}", w.catalog())
    sys_ans = {k: prompt_path(f"answer_{n}_extra_m3").read_text(encoding="utf-8") for k, n in (("content", "content"), ("listing", "listing"), ("change", "change"))}; sys_judge = prompt_path("judge_extra_m3").read_text(encoding="utf-8")
    group = lambda qt: "listing" if qt == "version_listing" else "change" if qt.startswith("change") else "content"
    qvecs = w.emb.embed([r["Question"] for r in rows]) if not a.dry_run else w.emb.embed([r["Question"] for r in rows[:3]])
    print(f"{len(rows)} câu | catalog {len(w.catalog())} ký tự, prompt phân loại ≈ {len(sys_parse) // 4} token | profile {a.profile} (thinking tắt) | top-k nội dung {K_CONTENT}, thay đổi {K_CHANGE}")
    if a.dry_run:   # thử truy xuất với phân loại tay, không gọi LLM
        for r, qv in zip(rows[:3], qvecs):
            for qt, doc in (("content_retrieval", None), ("change_retrieval_implicit", "golang_sync"), ("version_listing", "pandas_whatsnew")):
                p = Parsed(query_type=qt, document=doc); res = resolve(w, p); ctx, info = retrieve(w, p, res, qv); print(f"[{qt} | {doc}] {info} | {r['Question'][:70]}\n{ctx[:300]}\n")
        return
    llm = get_llm(cfg, a.profile) if a.profile else get_llm_for_role(cfg, "answer_extra_m3"); jllm = get_llm_for_role(cfg, "judge_extra_m3")   # judge theo llm.roles.judge_extra_m3 (gpt-5.4), trả lời theo llm.roles.answer_extra_m3 (gpt-5.4-mini)
    caches = {k: SqliteCache(ROOT / "data/llm_cache" / (f"surplus_gpt54_{k}_m3" if k == "judge" else f"surplus_gpt54mini_{k}_m3" + (a.cache_tag if k == "answer" else "")) / "cache.sqlite", threadsafe=True) for k in ("query_parse", "answer", "judge")}
    chains = {m: (jllm if m is Verdict else llm).with_structured_output(m) for m in (Parsed, Ans, Verdict)}; errs = Counter()

    def call(model, cache, system, human, tag):
        for n in range(a.retries + 1):
            with query_context(tag):
                try:
                    out = invoke_structured(jllm if model is Verdict else llm, chains[model], model, [("system", system), ("human", human)], cache=caches[cache])
                    if out is not None: return out
                except Exception as e: errs[repr(e)[:80]] += 1
            time.sleep(10 * (n + 1))
        return None

    def one(i):
        r = rows[i]; q = r["Question"]; out = dict(i=orig[i], type=r["Type"], question=q, gold=r["Answer"])
        p = call(Parsed, "query_parse", sys_parse, q, f"parse-{i}")
        if p is None: out["error"] = "parse"; return out
        res = resolve(w, p); out.update(parsed=p.model_dump(), resolved=res, expected_type=EVAL_TYPE[r["Type"]], type_ok=p.query_type == EVAL_TYPE[r["Type"]])
        ctx, info = retrieve(w, p, res, qvecs[i]); out["retrieval"] = info; out["context"] = ctx
        human = f"Context:\n{ctx or 'No relevant context was found.'}\n\nQuestion: {q}"
        ans = call(Ans, "answer", sys_ans[group(p.query_type)], human, f"answer-{i}")
        if ans is None: out["error"] = "answer"; return out
        out["answer"] = ans.answer
        if a.no_judge: return out
        v = call(Verdict, "judge", sys_judge, f"Question: {q}\n\nReference answer: {r['Answer']}\n\nGenerated answer: {ans.answer}", f"judge-{i}")
        if v is None: out["error"] = "judge"; return out
        out["correct"] = v.correct; out["reason"] = v.reason; return out

    t0 = time.time()
    with ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(one, range(len(rows))))
    od = ROOT / a.out_dir; od.mkdir(parents=True, exist_ok=True)
    (od / "results.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in res) + "\n")
    print(f"xong {len(res)} câu, {time.time() - t0:.0f}s | log {run_dir} | lỗi: {dict(Counter(x.get('error') for x in res if x.get('error')))} {dict(errs)}")
    print(f"{'Loại':36} {'số câu':>7} {'đúng':>6} {'accuracy':>9} {'phân loại đúng':>15}")
    tot = Counter()
    for t in sorted({x['type'] for x in res}):
        g = [x for x in res if x["type"] == t]; ok = sum(bool(x.get("correct")) for x in g); tk = sum(bool(x.get("type_ok")) for x in g); tot.update(n=len(g), ok=ok, tk=tk)
        print(f"{t:36} {len(g):7} {ok:6} {ok / len(g):9.3f} {tk / len(g):15.3f}")
    import statistics as st, tiktoken
    enc = tiktoken.get_encoding("cl100k_base"); ctxt = lambda g: [len(enc.encode(x.get("context", ""))) for x in g]
    calls = [json.loads(l) for l in (run_dir / "llm_calls.jsonl").read_text().splitlines() if l.strip()] if (run_dir / "llm_calls.jsonl").exists() else []
    stage = lambda c: c["query_id"].split("-")[0]; dist = lambda v: dict(mean=round(st.mean(v), 2), p50=round(st.median(v), 2), p90=round(sorted(v)[int(len(v) * 0.9)], 2), max=round(max(v), 2)) if v else {}
    inv = [c for c in calls if c.get("kind") == "invoke"]; calls = [c for c in calls if c.get("kind") == "llm_call"]
    by_stage = {k: dict(calls=len(g), cache_hits=sum(1 for c in inv if stage(c) == k and c.get("cache_hit")), invokes=sum(1 for c in inv if stage(c) == k), input=sum(c.get("input_tokens", 0) for c in g), output=sum(c.get("output_tokens", 0) for c in g), cached_input=sum(c.get("cached_input_tokens", 0) for c in g), e2e_s=dist([c["e2e_s"] for c in g])) for k in sorted({stage(c) for c in calls + inv}) for g in [[c for c in calls if stage(c) == k]]}
    by_type = {t: dict(n=len(g), correct=sum(bool(x.get("correct")) for x in g), accuracy=round(sum(bool(x.get("correct")) for x in g) / len(g), 4), type_ok=round(sum(bool(x.get("type_ok")) for x in g) / len(g), 4), context_tokens=dist(ctxt(g)), n_ctx_mean=round(st.mean(x.get("retrieval", {}).get("n_ctx", 0) for x in g), 2)) for t in sorted({x["type"] for x in res}) for g in [[x for x in res if x["type"] == t]]}
    summ = dict(n=len(res), correct=sum(bool(x.get("correct")) for x in res), accuracy=round(sum(bool(x.get("correct")) for x in res) / len(res), 4), config=dict(no_change=NO_CHANGE, k_content=K_CONTENT, k_change=K_CHANGE, k_sections=K_SECTIONS, answer_cache_tag=a.cache_tag, workers=a.workers, thinking="off"), wall_s=round(time.time() - t0, 1), errors={k: v for k, v in Counter(x.get("error") for x in res if x.get("error")).items()}, context_tokens=dist(ctxt(res)), by_type=by_type, llm_by_stage=by_stage, calls_logged=len(calls), note="calls/tokens = lượt gọi API thật (kind llm_call); cache_hits = lượt trúng cache (kind invoke); lượt trúng cache không có token, nên giữ bản chạy đầu")
    (od / "summary.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False))
    print(f"{'Tổng':36} {tot['n']:7} {tot['ok']:6} {tot['ok'] / tot['n']:9.3f} {tot['tk'] / tot['n']:15.3f}")


if __name__ == "__main__":
    main()
