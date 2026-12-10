"""Ingest docs của M3 mới (VersionQA-Software): theo thứ tự phiên bản của từng document, từ rỗng đến phiên bản cuối.
  - Phiên bản đầu: mỗi section là một node `op=add`, không gọi LLM.
  - Phiên bản sau: so section mới với các node ĐANG HIỆU LỰC (không phải file phiên bản liền trước): giống hash (sau bỏ đích link, khoảng trắng, chrome) thì bỏ qua;
    phần còn lại chia lô (≤ 8 section, tổng ≤ 1.000 token section mới, section dài đi một mình, cặp dài chỉ gửi diff) cho LLM `update_extra_m3`,
    LLM trả keep/modify/remove/add; mã kiểm, thử lại một lần, sửa phần còn vi phạm (trial_ingest.py). `keep` không tạo node; `modify`/`add`/`remove` tạo node mới,
    node cũ nối `SUPERSEDED_BY` sang node mới (cũ → mới); `seq_end` của node cũ = seq(phiên bản của node mới) - 1; node đang hiệu lực không có cạnh ra.
  - Heading đổi tên mà LLM chọn `keep`: ghi bí danh để các phiên bản sau khớp thẳng theo id (không gọi LLM lại).
Các giai đoạn (chạy riêng được):
    python scripts/versionqa_extra_m3/ingest_docs.py --dry-run                       # đếm lô/token ước tính, không gọi LLM
    python scripts/versionqa_extra_m3/ingest_docs.py --stage llm --only nodejs_stream golang_hash   # thử nhỏ
    python scripts/versionqa_extra_m3/ingest_docs.py --stage llm                     # toàn bộ docs (40 document, 313 file); ghi local/versionqa/docs_ingest/
    python scripts/versionqa_extra_m3/ingest_docs.py --stage neo4j qdrant            # nạp Neo4j (container tam-neo4j-versionqa, bolt://127.0.0.1:7688) và Qdrant (bge_m3)
Profile `surplus_gpt_5_4_mini` (reasoning_effort none = thinking TẮT), 10 luồng (mỗi luồng một document, các phiên bản của document chạy tuần tự vì phụ thuộc trạng thái).
Cache dùng chung với trial_ingest (`surplus_gpt54mini_update_docs_m3`: cùng prompt, model, thinking tắt). Số liệu LLM: output/<ts>/llm_calls.jsonl (scripts/common/llm_stats.py)."""
import argparse, difflib, json, re, sys, time, uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
import sections as S
import trial_ingest as T
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured

OUT = ROOT / "local/versionqa/docs_ingest"   # --out-dir đổi sang thư mục khác (mẫu thử không đè bản đủ)
NEO4J_URL = "bolt://127.0.0.1:7688"
COLLECTION = "versionqa_docs_extra_m3"
INF = 10 ** 6


def unit_of(n: dict) -> dict: return dict(id=n["section_id"], key=n["section_id"], text=n["text"], hash=n["hash"], n_tok=n["n_tok"], note=n.get("note", ""))


KEEP_DIFF_WORDS = 3   # keep -> modify khi số từ khác (thêm + bớt) ≥ ngưỡng này


DIFF_NOTE_CAP, DIFF_LINE_CAP = 2000, 300   # ký tự tối đa của note do mã viết từ diff; ký tự tối đa mỗi dòng diff


def diff_note(old: str, new: str, label: str) -> str:
    """note cho node keep → modify do mã chuyển: chính các dòng khác nhau (cũ "-", mới "+") thay cho vài từ đơn lẻ, để section dài vẫn có chi tiết (VersionRAG gửi cả diff cho LLM; ở đây mã ghi thẳng diff).
    Bỏ cặp dòng chỉ khác chữ số/khoảng trắng (số phiên bản, số dòng trong link); dòng dài bị cắt; tổng cắt ở DIFF_NOTE_CAP."""
    norm = lambda l: re.sub(r"[\d.\s]+", "", S.norm_for_hash(l))
    d = [l for l in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("---", "+++") and l[1:].strip()]
    minus, plus = {norm(l[1:]) for l in d if l[0] == "-"}, {norm(l[1:]) for l in d if l[0] == "+"}
    d = [l for l in d if norm(l[1:]) not in (plus if l[0] == "-" else minus)]
    out, size, left = [], 0, len(d)
    for l in d:
        l = l[:DIFF_LINE_CAP] + (" …" if len(l) > DIFF_LINE_CAP else "")
        if size + len(l) > DIFF_NOTE_CAP: break
        out.append(l); size += len(l) + 1; left -= 1
    return f"(auto) {label}; changed lines (- old, + new):\n" + "\n".join(out) + (f"\n… {left} more changed lines" if left else "")


def ingest_document(c: str, d: str, vs: list[dict], run_batch) -> dict:
    nodes: list[dict] = []; active: dict[str, dict] = {}; alias: dict[str, str] = {}; vinfo, llm_rows, st = [], [], Counter()

    def mk(op: str, v: dict, sid: str, text: str, h: str, ntok: int, prev: dict | None, note: str = "") -> dict:
        n = dict(node_id=f"{d}#{len(nodes)}", category=c, document=d, section_id=sid, heading=sid.split(" > ")[-1], version=v["version"], seq=v["seq"], op=op, note=note,
                 text=text, hash=h, n_tok=ntok, prev=prev["node_id"] if prev else None, seq_end=None)
        if prev: prev["seq_end"] = v["seq"] - 1; prev["next"] = n["node_id"]
        nodes.append(n); return n

    def free_id(sid: str) -> str:   # id trùng với một node còn hiệu lực khác: hiếm, đếm lại
        while sid in active: sid += "#m"; st["id_collision"] += 1
        return sid

    for k, v in enumerate(vs):
        new = S.units((T.CORPUS / v["file"]).read_text(errors="ignore")); info = dict(version=v["version"], seq=v["seq"], units=len(new))
        if k == 0:
            for u in new: n = mk("add", v, free_id(u["id"]), u["text"], u["hash"], u["n_tok"], None); active[n["section_id"]] = n
            info.update(add=len(new)); vinfo.append(info); continue
        old = [unit_of(n) for n in active.values()]; ids = {u["id"] for u in new}
        newm = []
        for u in new:   # heading đã đổi tên và LLM từng chọn keep: khớp với node đang hiệu lực bằng bí danh
            sid = alias.get(u["id"])
            newm.append(dict(u, id=sid, orig_id=u["id"]) if sid and sid in active and u["id"] not in active and sid not in ids else u)
        al = S.align(old, newm); info.update(same=len(al["same"]), changed=len(al["changed"]), new_only=len(al["new_only"]), old_only=len(al["old_only"]))
        for o, n in al["same_pairs"]:   # ghép được nhưng id khác (đổi tên cha) và text giống hệt: không cần LLM, chỉ ghi bí danh để các phiên bản sau khớp thẳng
            nid = n.get("orig_id") or n["id"]
            if nid != o["id"]: alias[nid] = o["id"]; active[o["id"]].setdefault("aliases", []).append(nid); info["moved_same"] = info.get("moved_same", 0) + 1
        tasks = T.tasks_from_units(d, vs[k - 1], v, old, newm); info["batches"] = len(tasks); cnt = Counter()
        for t in tasks:
            out, meta = run_batch(t, f"{d}-{v['version']}-{t['batch']}")
            llm_rows.append(dict(document=d, old=vs[k - 1]["version"], new=v["version"], batch=t["batch"], n_tok=t["n_tok"], **meta, **T.run_docs(t, out)))
            for dec in out.decisions:
                O = t["O"].get(dec.old_id or ""); N = t["N"].get(dec.new_id or ""); cnt[dec.action] += 1
                nid = (N.get("orig_id") or N["id"]) if N else None
                if dec.action == "keep" and O and N:   # liên kết thêm/bớt/đổi địa chỉ (không kể chữ số, dấu chấm, #...): câu hỏi hay hỏi đúng thay đổi này; VersionRAG cũng dặn LLM trích "URLs, code links, commit hashes"
                    uo, un = S.link_targets(O["text"]), S.link_targets(N["text"])
                    if uo != un:
                        dec.action = "modify"; dec.note = diff_note(O["text"], N["text"], "link " + ("added/changed: " + ", ".join(sorted(un - uo)[:2]) if un - uo else "removed: " + ", ".join(sorted(uo - un)[:2]))); st["keep_to_modify_link"] += 1; cnt["keep"] -= 1; cnt["modify"] += 1
                if dec.action == "keep" and O and N:   # chốt chặn bằng mã: LLM chọn keep nhưng từ vựng hai bản khác nhau rõ (≥ 3 từ khác, không kể hoa thường, ký hiệu, link) thì là sửa thật, không giữ text cũ
                    wo, wn = S.words(O["text"]), S.words(N["text"]); add, drop = sorted(wn - wo), sorted(wo - wn)
                    if len(add) + len(drop) >= KEEP_DIFF_WORDS:
                        dec.action = "modify"; dec.note = diff_note(O["text"], N["text"], "text differs from the kept version; " + (f"added: {', '.join(add[:6])}; " if add else "") + (f"dropped: {', '.join(drop[:6])}" if drop else "")); st["keep_to_modify"] += 1; cnt["keep"] -= 1; cnt["modify"] += 1
                if dec.action == "remove" and O and "boilerplate" in dec.note.lower() and len(S.words(O["text"])) >= 30:   # nhãn "boilerplate" cho section có nội dung thật: sửa nhãn cho khỏi đánh lạc hướng lúc truy xuất
                    dec.note = "(auto) section removed"; st["boilerplate_relabel"] += 1
                if dec.action == "keep":
                    if nid != O["id"]: alias[nid] = O["id"]; active[O["id"]].setdefault("aliases", []).append(nid)
                elif dec.action == "modify":
                    prev = active.pop(O["id"]); n = mk("modify", v, free_id(nid), N["text"], N["hash"], N["n_tok"], prev, dec.note); active[n["section_id"]] = n
                elif dec.action == "remove":
                    prev = active.pop(O["id"]); mk("remove", v, prev["section_id"], "", "", 0, prev, dec.note)
                else:
                    n = mk("add", v, free_id(nid), N["text"], N["hash"], N["n_tok"], None, dec.note); active[n["section_id"]] = n
        info.update({a: cnt[a] for a in ("keep", "modify", "remove", "add")}); vinfo.append(info)
    st.update(nodes=len(nodes), active=len(active)); return dict(category=c, document=d, versions=[x["version"] for x in vs], nodes=nodes, vinfo=vinfo, llm_rows=llm_rows, stats=dict(st))


def stage_llm(a, reg: dict) -> None:
    docs = [(c, d, v["versions"]) for c, ds in sorted(reg.items()) for d, v in sorted(ds.items()) if v["doc_type"] == "documentation" and (not a.only or d in a.only)]
    system = prompt_path(a.prompt).read_text(encoding="utf-8"); cfg = load_config(); run_dir = setup_logging(cfg); llm = get_llm(cfg, a.profile); chain = llm.with_structured_output(T.DocsOut)
    cache = SqliteCache(ROOT / "data/llm_cache" / a.cache / "cache.sqlite", threadsafe=True); calls = Counter()

    def run_batch(t: dict, tag: str):
        err = ""
        for n in range(a.retries + 1):
            with query_context(f"ingest-{tag}"):
                try:
                    r = invoke_structured(llm, chain, T.DocsOut, [("system", system), ("human", t["human"])], cache=cache); retried = False; calls["batches"] += 1
                    if r is not None and (errs := T.check_docs(t, r)):   # vi phạm ràng buộc: thử lại MỘT lần kèm danh sách lỗi
                        retried = True; calls["retried"] += 1
                        r2 = invoke_structured(llm, chain, T.DocsOut, [("system", system), ("human", t["human"] + "\n\nYOUR PREVIOUS ANSWER WAS INVALID: " + "; ".join(errs[:6]) + ". Return the full corrected answer.")], cache=cache)
                        r = r2 if r2 is not None else r
                    if r is not None:
                        viol = T.check_docs(t, r); rep = bool(viol)
                        if rep: r = T.repair_docs(t, r); calls["repaired"] += 1
                        return r, dict(retried=retried, repaired=rep, violations_before_repair=viol)
                    err = "định dạng"
                except Exception as e: err = repr(e)[:120]
            calls["api_retry"] += 1; time.sleep(10 * (n + 1))
        raise RuntimeError(f"{tag}: {err}")

    t0 = time.time(); done, failed = [], []
    def one(x):
        c, d, vs = x
        try: return ingest_document(c, d, vs, run_batch)
        except Exception as e: failed.append((d, repr(e)[:160])); return None
    with ThreadPoolExecutor(a.workers) as ex: res = [r for r in ex.map(one, docs) if r]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "nodes.jsonl").write_text("\n".join(json.dumps(n, ensure_ascii=False) for r in res for n in r["nodes"]) + "\n")
    (OUT / "documents.json").write_text(json.dumps([dict(category=r["category"], document=r["document"], versions=r["versions"], vinfo=r["vinfo"], stats=r["stats"]) for r in res], ensure_ascii=False, indent=1))
    (OUT / "llm_batches.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for r in res for x in r["llm_rows"]) + "\n")
    ops = Counter(n["op"] for r in res for n in r["nodes"]); dec = Counter(x["action"] for r in res for row in r["llm_rows"] for x in row["decisions"])
    vi = [x for r in res for x in r["vinfo"][1:]]
    print(f"xong {len(res)}/{len(docs)} document, {sum(len(r['versions']) for r in res)} phiên bản, {time.time() - t0:.0f}s | log {run_dir}")
    print(f"node {sum(ops.values())}: {dict(ops)} | node đang hiệu lực cuối {sum(r['stats']['active'] for r in res)} | id trùng phải đổi {sum(r['stats'].get('id_collision', 0) for r in res)}")
    print(f"ghép (các cặp phiên bản liền sau, theo node hiệu lực): giống {sum(x['same'] for x in vi)}, đổi {sum(x['changed'] for x in vi)}, chỉ-mới {sum(x['new_only'] for x in vi)}, chỉ-cũ {sum(x['old_only'] for x in vi)} | lô LLM {sum(x['batches'] for x in vi)}")
    print(f"quyết định LLM: {dict(dec)} | lô gọi {calls['batches']}, thử lại {calls['retried']}, sửa bằng mã {calls['repaired']}, thử lại do lỗi API {calls['api_retry']}")
    if failed: print("LỖI document:", failed, "(chạy lại cùng lệnh: phần đã gọi nằm trong cache)")
    print(f"số liệu LLM: python3 scripts/common/llm_stats.py {run_dir}/llm_calls.jsonl")


def refit_items(emb, items: list, prefix, limit: int) -> tuple[list, list[str], int]:
    """Chunk dài hơn `limit` token THEO TOKENIZER CỦA MÔ HÌNH NHÚNG (khác bộ đếm tiktoken: URL, mã, ký hiệu đếm nhiều hơn) bị cắt đuôi khi nhúng, phần cuối không tìm được.
    Cắt đôi chunk đó (theo dòng, dòng quá dài thì theo ký tự) cho đến khi vừa, đánh lại chunk_index theo node. Trả (items mới, texts, số chunk phải cắt)."""
    tk = getattr(getattr(emb, "_model", None), "tokenizer", None)
    if tk is None: return items, [prefix(n) + ch for n, _, ch in items], 0
    ln = lambda t: len(tk(t, add_special_tokens=True, truncation=False)["input_ids"])
    def fit(n, ch):
        if ln(prefix(n) + ch) <= limit: return [ch]
        L = ch.splitlines()
        if len(L) > 1: h = len(L) // 2; return fit(n, "\n".join(L[:h])) + fit(n, "\n".join(L[h:]))
        h = len(ch) // 2; return fit(n, ch[:h]) + fit(n, ch[h:]) if h else [ch]
    out, cnt, k = [], 0, {}
    for n, _, ch in items:
        parts = fit(n, ch); cnt += len(parts) > 1
        for q in parts: i = k.get(n["node_id"], 0); k[n["node_id"]] = i + 1; out.append((n, i, q))
    return out, [prefix(n) + ch for n, _, ch in out], cnt


def report_overlong(emb, texts: list[str], max_seq: int) -> None:
    """Đếm chunk dài hơn max_seq theo tokenizer của mô hình nhúng (mô hình sẽ cắt phần cuối khi nhúng)."""
    tk = getattr(getattr(emb, "_model", None), "tokenizer", None)
    if tk is None: print("không đọc được tokenizer của mô hình nhúng, bỏ qua kiểm độ dài"); return
    n = [len(x) for x in tk(texts, add_special_tokens=True, truncation=False)["input_ids"]]
    print(f"độ dài theo tokenizer mô hình: max {max(n)}, p99 {sorted(n)[int(len(n) * .99)]}, chunk vượt {max_seq} token: {sum(1 for x in n if x > max_seq)}/{len(n)}")


def load_nodes() -> tuple[list[dict], list[dict]]:
    return [json.loads(l) for l in (OUT / "nodes.jsonl").read_text().splitlines() if l.strip()], json.loads((OUT / "documents.json").read_text())


def stage_neo4j(a) -> None:
    from neo4j import GraphDatabase
    nodes, docs = load_nodes(); cfg = load_config(); g = cfg.graph_store; drv = GraphDatabase.driver(a.neo4j_url, auth=(g.user, g.password))
    rows = [dict(n, key=f"{n['category']}/{n['document']}", seq_end=n["seq_end"] if n["seq_end"] is not None else INF, aliases=n.get("aliases", [])) for n in nodes]
    for r in rows: r.pop("next", None)
    with drv.session() as s:
        for q in ("CREATE CONSTRAINT cat_name IF NOT EXISTS FOR (c:Category) REQUIRE c.name IS UNIQUE", "CREATE CONSTRAINT doc_key IF NOT EXISTS FOR (d:Document) REQUIRE d.key IS UNIQUE",
                  "CREATE CONSTRAINT sec_id IF NOT EXISTS FOR (s:Section) REQUIRE s.node_id IS UNIQUE", "CREATE INDEX sec_doc_seq IF NOT EXISTS FOR (s:Section) ON (s.document, s.seq)"):
            s.run(q)
        s.run("MATCH (n:Section) DETACH DELETE n"); s.run("MATCH (d:Document {doc_type: 'documentation'}) DETACH DELETE d")   # container riêng cho VersionQA; chỉ xóa phần docs để nạp lại, giữ changelog
        s.run("UNWIND $d AS x MERGE (c:Category {name: x.category}) CREATE (d:Document {key: x.category + '/' + x.document, name: x.document, category: x.category, doc_type: 'documentation', versions: x.versions, n_versions: size(x.versions)}) CREATE (c)-[:HAS_DOC]->(d)", d=docs)
        for k in range(0, len(rows), 1000): s.run("UNWIND $r AS x MATCH (d:Document {key: x.key}) CREATE (n:Section) SET n = x REMOVE n.key CREATE (d)-[:HAS_SECTION]->(n)", r=rows[k:k + 1000])
        s.run("MATCH (a:Section) WHERE a.prev IS NOT NULL MATCH (p:Section {node_id: a.prev}) CREATE (p)-[:SUPERSEDED_BY]->(a)")
        c = {q: s.run(q).single()[0] for q in ("MATCH (c:Category) RETURN count(c)", "MATCH (d:Document) RETURN count(d)", "MATCH (n:Section) RETURN count(n)", "MATCH ()-[r:SUPERSEDED_BY]->() RETURN count(r)",
                                                "MATCH (n:Section) WHERE n.op <> 'remove' AND n.seq_end = 1000000 RETURN count(n)")}
    print("Neo4j:", dict(zip(("Category", "Document", "Section", "SUPERSEDED_BY", "Section đang hiệu lực"), c.values()))); drv.close()


def stage_qdrant(a) -> None:
    from qdrant_client import QdrantClient, models as qm
    from tam.embedding.factory import _build
    from tam.embedding.registry import DENSE_PROVIDERS
    nodes, _ = load_nodes(); cfg = load_config(); setup_logging(cfg)
    items = [(n, i, ch) for n in nodes if n["op"] != "remove" for i, ch in enumerate(S.embed_chunks(n["text"]))]
    prof = cfg.embedding.profiles["dense"][a.embed_profile].to_dict(masked=False); prof.update(max_seq_length=a.max_seq_length, batch_size=a.embed_batch)
    emb = _build("dense", DENSE_PROVIDERS, prof)
    items, texts, nsplit = refit_items(emb, items, lambda n: f"{n['document']} > {n['section_id']}\n", a.max_seq_length - 16); print(f"cắt thêm {nsplit} chunk vượt {a.max_seq_length - 16} token của mô hình nhúng")
    report_overlong(emb, texts, a.max_seq_length); t0 = time.time(); vecs = emb.embed(texts)
    print(f"nhúng {len(vecs)} chunk ({len(nodes)} node, trong đó {sum(1 for n in nodes if n['op'] != 'remove')} có text), {emb.dim} chiều, profile {a.embed_profile}, max_seq {a.max_seq_length}, {time.time() - t0:.0f}s")
    v = cfg.vector_store; cl = QdrantClient(url=v.url, api_key=v.api_key or None, timeout=120)
    if cl.collection_exists(a.collection): cl.delete_collection(a.collection)
    cl.create_collection(a.collection, vectors_config=qm.VectorParams(size=emb.dim, distance=qm.Distance.COSINE))
    for f, t in (("document", "keyword"), ("category", "keyword"), ("op", "keyword"), ("seq", "integer"), ("seq_end", "integer")):
        cl.create_payload_index(a.collection, f, {"keyword": qm.PayloadSchemaType.KEYWORD, "integer": qm.PayloadSchemaType.INTEGER}[t])
    pts = [qm.PointStruct(id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{n['node_id']}#{i}")), vector=vec, payload=dict(node_id=n["node_id"], category=n["category"], document=n["document"], section_id=n["section_id"], version=n["version"],
           seq=n["seq"], seq_end=n["seq_end"] if n["seq_end"] is not None else INF, op=n["op"], chunk_index=i, chunk=ch)) for (n, i, ch), vec in zip(items, vecs)]
    for s in range(0, len(pts), 500): cl.upsert(a.collection, points=pts[s:s + 500], wait=True)
    print("Qdrant", a.collection, cl.count(a.collection).count, "điểm")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", nargs="+", default=[], choices=["llm", "neo4j", "qdrant"]); ap.add_argument("--only", nargs="+"); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--registry", default="local/versionqa/registry.json"); ap.add_argument("--prompt", default="update_extra_m3"); ap.add_argument("--profile", default="surplus_gpt_5_4_mini")
    ap.add_argument("--cache", default="surplus_gpt54mini_update_docs_m3"); ap.add_argument("--workers", type=int, default=10); ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--neo4j-url", default=NEO4J_URL); ap.add_argument("--collection", default=COLLECTION); ap.add_argument("--embed-profile", default="bge_m3")
    ap.add_argument("--out-dir"); ap.add_argument("--max-seq-length", type=int, default=1536); ap.add_argument("--embed-batch", type=int, default=8); a = ap.parse_args()
    reg = json.loads((ROOT / a.registry).read_text())
    if a.out_dir: OUT = ROOT / a.out_dir
    if a.dry_run or not a.stage:
        calls = tok = pairs = 0
        for c, ds in reg.items():
            for d, v in ds.items():
                if v["doc_type"] != "documentation" or (a.only and d not in a.only): continue
                vs = v["versions"]
                for x, y in zip(vs, vs[1:]):
                    ts = T.docs_task(d, x, y)
                    if ts: pairs += 1; calls += len(ts); tok += sum(t["n_tok"] for t in ts)
        sysp = len(prompt_path(a.prompt).read_text(encoding="utf-8")) // 4
        print(f"ước tính (so file liền trước; chạy thật so node đang hiệu lực nên lệch chút): {pairs} cặp có thay đổi, {calls} lô = {calls} lần gọi, {tok:,} token vào + prompt hệ thống {sysp} × {calls} = {sysp * calls:,}; profile {a.profile} (thinking tắt); cache {a.cache}")
        sys.exit(0)
    if "llm" in a.stage: stage_llm(a, reg)
    if "neo4j" in a.stage: stage_neo4j(a)
    if "qdrant" in a.stage: stage_qdrant(a)
