"""Ingest changelog của M3 mới (VersionQA-Software): mỗi file release notes của một phiên bản được LLM đọc trực tiếp, không so với phiên bản khác.
  - File ≤ --cap token: một lần gọi. File lớn hơn: cắt thành các đoạn ở ranh giới tiêu đề (rồi dòng trống trước bullet), không cắt trong khối code; số dòng [L..] đánh toàn cục nên khoảng dòng LLM trả ghép được
    bằng cách nối danh sách mục (không chồng lấn); đoạn sau kèm dòng `CURRENT SECTION` để LLM biết đang ở mục nào.
  - LLM (prompt `changelog_extra_m3`) trả các mục {first_line, last_line, op add|modify|remove, note}; mã kiểm khoảng dòng nằm trong đoạn, thử lại một lần kèm danh sách lỗi,
    còn sai thì kẹp vào đoạn; text của node là nguyên văn các dòng trong khoảng (không có LLM viết lại), `section` là đường dẫn tiêu đề đứng trước mục (mã tính).
  - Node `Change`: category, document, version, from_version (phiên bản liền trước theo sổ phiên bản, không phụ thuộc graph), seq, op, note, section, lines, text, n_tok. Không có cạnh giữa các Change.
    Treo dưới (Category) → (Document, doc_type=changelog) bằng `HAS_CHANGE`. Chunk chỉ để nhúng và mang `node_id`.
    python scripts/versionqa_extra_m3/ingest_changelog.py --dry-run
    python scripts/versionqa_extra_m3/ingest_changelog.py --stage llm [--only mysql numpy] [--sample 20]
    python scripts/versionqa_extra_m3/ingest_changelog.py --stage neo4j qdrant
Profile `surplus_gpt_5_4_mini` (reasoning_effort none = thinking TẮT), 10 luồng (mỗi luồng một đoạn). Cache `surplus_gpt54mini_changelog_m3` dùng chung với trial_ingest (file không cắt có cùng đầu vào)."""
import argparse, json, re, sys, time, uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
import sections as S
import trial_ingest as T
import ingest_docs as D
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured

OUT = ROOT / "local/versionqa/changelog_ingest"
COLLECTION = "versionqa_changelog_extra_m3"
_BUL = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+\S")
CAP = 8000
MAX_ITEMS = 120   # số bullet tối đa mỗi đoạn: đầu ra của LLM ~40 token mỗi mục, đoạn nhiều bullet ngắn (danh sách PR) có thể đẩy đầu ra quá dài nên cắt trước khi vào


def cut_points(lines: list[str]) -> list[int]:
    """Chỉ số dòng (0-based) có thể bắt đầu một đoạn: tiêu đề, hoặc dòng đầu sau dòng trống; ngoài khối code. Điểm tiêu đề trả về trước (ưu tiên)."""
    heads, blanks, fence = [], [], False
    for i, l in enumerate(lines):
        if l.lstrip().startswith("```"): fence = not fence
        if fence or i == 0 or not l.strip(): continue
        if S.H.match(l): heads.append(i)
        elif not lines[i - 1].strip(): blanks.append(i)
    return heads, blanks


def split_pieces(lines: list[str], cap: int) -> list[tuple[int, int]]:
    """[(lo, hi)] 1-based đóng hai đầu, phủ toàn bộ file, mỗi đoạn ≤ cap token nếu có điểm cắt; đoạn một khối quá lớn thì cắt thẳng tại dòng vượt trần."""
    cost = [S.tok(l) if l.strip() else 0 for l in lines]; item = [1 if _BUL.match(l) else 0 for l in lines]
    if sum(cost) <= cap and sum(item) <= MAX_ITEMS: return [(1, len(lines))]
    heads, blanks = cut_points(lines); hs, bs = set(heads), set(blanks); out, start, acc, nit = [], 0, 0, 0
    i = 0
    while i < len(lines):
        if (acc + cost[i] > cap or nit + item[i] > MAX_ITEMS) and i > start:
            cands = [j for j in range(start + 1, i + 1) if j in hs] or [j for j in range(start + 1, i + 1) if j in bs]
            cut = (cands[-1] if cands else i)
            out.append((start + 1, cut)); start, acc, nit, i = cut, 0, 0, cut
            continue
        acc += cost[i]; nit += item[i]; i += 1
    out.append((start + 1, len(lines))); return out


def make_task(c: str, d: str, v: dict, lines: list[str], heads: list[str], lo: int, hi: int, n: int, total: int) -> dict:
    numbered = "\n".join(f"[L{i + 1}] {lines[i]}" for i in range(lo - 1, hi) if lines[i].strip())
    ctx = f"CURRENT SECTION: {heads[lo - 1]}\n" if lo > 1 and heads[lo - 1] else ""
    human = f"DOCUMENT: {d}\nRELEASE VERSION: {v['version']}\n{ctx}\n{numbered}"
    return dict(category=c, doc=d, version=v["version"], seq=v["seq"], file=v["file"], lines=lines, heads=heads, lo=lo, hi=hi, piece=f"{n}/{total}", human=human, n_tok=S.tok(human))


def build_tasks(reg: dict, only: list[str] | None, cap: int, sample: int = 0) -> tuple[list[dict], dict]:
    """sample > 0: chỉ lấy đúng các file mẫu của trial_ingest (sample file, 2 mỗi bộ, seed 0, ≤ 15.000 token); document và sổ phiên bản vẫn đầy đủ để from_version đúng."""
    keep = None
    if sample:   # 20 file mẫu cũ của trial (2 mỗi bộ, ≤ 15.000 token) + thêm (sample-20)/10 file mỗi bộ chọn ngẫu nhiên (seed 1) trong các file còn lại, không giới hạn kích thước (có file phải cắt đoạn)
        keep = {(t["doc"], t["version"]) for t in T.pick_changelog(reg, 20, 0, 15000)}
        if sample > 20:
            import random; rnd = random.Random(1)
            for c, ds in sorted(reg.items()):
                for d, v in sorted(ds.items()):
                    if v["doc_type"] != "changelog": continue
                    rest = [x["version"] for x in v["versions"] if (d, x["version"]) not in keep]; keep |= {(d, x) for x in rnd.sample(rest, min((sample - 20) // 10, len(rest)))}
    tasks, vers = [], {}
    for c, ds in sorted(reg.items()):
        for d, v in sorted(ds.items()):
            if v["doc_type"] != "changelog" or (only and d not in only): continue
            vers[(c, d)] = [x["version"] for x in v["versions"]]
            for x in v["versions"]:
                if keep is not None and (d, x["version"]) not in keep: continue
                lines = S.strip_header((T.CORPUS / x["file"]).read_text(errors="ignore")).splitlines(); heads = T.heading_paths(lines); ps = split_pieces(lines, cap)
                tasks += [make_task(c, d, x, lines, heads, lo, hi, k + 1, len(ps)) for k, (lo, hi) in enumerate(ps)]
    return tasks, vers


def check_piece(t: dict, out: T.ChangeOut) -> list[str]:
    lo, hi = t["lo"], t["hi"]
    return [f"entry {c.first_line}-{c.last_line}: " + (f"outside the excerpt (valid lines {lo}-{hi})" if not (lo <= c.first_line <= c.last_line <= hi) else f"covers {c.last_line - c.first_line + 1} lines, the limit is 30; split it into one entry per bullet")
            for c in out.changes if not (lo <= c.first_line <= c.last_line <= hi) or c.last_line - c.first_line + 1 > 30]


def entries(t: dict, out: T.ChangeOut) -> tuple[list[dict], list[str]]:
    rows, fix = [], []
    for ch in out.changes:
        a, b = sorted((ch.first_line, ch.last_line)); a2, b2 = max(a, t["lo"]), min(b, t["hi"])
        if a2 > b2: fix.append(f"bỏ {a}-{b} (ngoài đoạn)"); continue
        if (a2, b2) != (ch.first_line, ch.last_line): fix.append(f"kẹp {ch.first_line}-{ch.last_line} -> {a2}-{b2}")
        text = "\n".join(l for l in t["lines"][a2 - 1: b2] if l.strip())
        if not text.strip(): fix.append(f"bỏ {a2}-{b2} (rỗng)"); continue
        rows.append(dict(category=t["category"], document=t["doc"], version=t["version"], seq=t["seq"], op=ch.op, note=T.note_with_ids(ch.note, ch.identifiers), section=t["heads"][a2 - 1], lines=[a2, b2], text=text, n_tok=S.tok(text), long=b2 - a2 + 1 > 30))
    return rows, fix


BACKFILL_MIN = 0.5   # chỉ bù khi LLM đã phủ ≥ 50% bullet của chính mục đó (LLM coi mục là nội dung, chỉ sót vài dòng); mục LLM bỏ có chủ đích (Prior Versions, tác giả, mục lục) phủ ít nên không bị bù


def backfill(t: dict, rows: list[dict]) -> list[dict]:
    """Bù bằng mã các bullet LLM bỏ sót trong mục mà LLM đã trích phần lớn bullet. Mỗi bullet (cùng các dòng nối tiếp) thành một node op=modify, note '(auto)'."""
    lo, hi, L, H = t["lo"], t["hi"], t["lines"], t["heads"]
    cov = set(); [cov.update(range(r["lines"][0], r["lines"][1] + 1)) for r in rows]
    bul = [i for i in range(lo, hi + 1) if _BUL.match(L[i - 1])]; sec: dict[str, list[int]] = {}
    for i in bul: sec.setdefault(H[i - 1], []).append(i)
    extra = []
    for h, idx in sec.items():
        miss = [i for i in idx if i not in cov]
        if not miss or (len(idx) - len(miss)) / len(idx) < BACKFILL_MIN: continue
        for i in miss:
            j = i
            while j + 1 <= hi and L[j].strip() and not _BUL.match(L[j]) and not S.H.match(L[j]) and (j + 1) not in cov: j += 1
            text = "\n".join(l for l in L[i - 1: j] if l.strip())
            if len(S.words(text)) < 4: continue
            extra.append(dict(category=t["category"], document=t["doc"], version=t["version"], seq=t["seq"], op="modify", note="(auto) list item the model did not extract", section=h, lines=[i, j], text=text, n_tok=S.tok(text), long=False, auto=True))
    # đoạn văn (không phải bullet) chưa phủ trong mục mà LLM đã trích phần lớn dòng nội dung: dính vào mục liền trước nếu chỉ cách dòng trống (vd "References: See also: Bug #123" ngay sau mục lỗi), không thì thành node riêng
    cov2 = set(cov); [cov2.update(range(e["lines"][0], e["lines"][1] + 1)) for e in extra]
    body: dict[str, list[int]] = {}
    for i in range(lo, hi + 1):
        if L[i - 1].strip() and not S.H.match(L[i - 1]): body.setdefault(H[i - 1], []).append(i)
    allrows = rows + extra
    for h, idx in body.items():
        if sum(i in cov2 for i in idx) / len(idx) < BACKFILL_MIN: continue
        i = idx[0]; k = 0
        while k < len(idx):
            i = idx[k]
            if i in cov2 or _BUL.match(L[i - 1]): k += 1; continue
            j = i
            while j + 1 <= hi and L[j].strip() and not _BUL.match(L[j]) and not S.H.match(L[j]) and (j + 1) not in cov2: j += 1
            k += sum(1 for x in idx if i <= x <= j); text = "\n".join(l for l in L[i - 1: j] if l.strip())
            if len(S.words(text)) < 6 or re.match(r"^\s*\[[^\]]+\]\([^)]*\)\s*$", text): continue
            prev = [r for r in allrows if r["section"] == h and r["lines"][1] < i and all(not L[x - 1].strip() for x in range(r["lines"][1] + 1, i))]
            if prev and (j - max(prev, key=lambda r: r["lines"][1])["lines"][0] + 1) <= 30:
                r = max(prev, key=lambda r: r["lines"][1]); r["lines"][1] = j; r["text"] = "\n".join(l for l in L[r["lines"][0] - 1: j] if l.strip()); r["n_tok"] = S.tok(r["text"]); r["long"] = j - r["lines"][0] + 1 > 30
            else:
                e = dict(category=t["category"], document=t["doc"], version=t["version"], seq=t["seq"], op="modify", note="(auto) paragraph the model did not extract", section=h, lines=[i, j], text=text, n_tok=S.tok(text), long=False, auto=True)
                extra.append(e); allrows.append(e)
            cov2.update(range(i, j + 1))
    return extra


def stage_llm(a, reg: dict) -> None:
    tasks, vers = build_tasks(reg, a.only, a.cap, a.sample); system = prompt_path(a.prompt).read_text(encoding="utf-8")
    cfg = load_config(); run_dir = setup_logging(cfg); llm = get_llm(cfg, a.profile); chain = llm.with_structured_output(T.ChangeOut)
    cache = SqliteCache(ROOT / "data/llm_cache" / a.cache / "cache.sqlite", threadsafe=True); calls = Counter(); failed = []

    def call(t: dict):
        err = ""; tag = f"{t['doc']}-{t['version']}-{t['piece']}"
        for n in range(a.retries + 1):
            with query_context(f"changelog-{tag}"):
                try:
                    r = invoke_structured(llm, chain, T.ChangeOut, [("system", system), ("human", t["human"])], cache=cache); calls["pieces"] += 1; retried = False
                    if r is not None and (errs := check_piece(t, r)):
                        retried = True; calls["retried"] += 1
                        r2 = invoke_structured(llm, chain, T.ChangeOut, [("system", system), ("human", t["human"] + "\n\nYOUR PREVIOUS ANSWER WAS INVALID: " + "; ".join(errs[:6]) + ". Return the full corrected answer.")], cache=cache)
                        r = r2 if r2 is not None else r
                    if r is not None:
                        rows, fix = entries(t, r); calls["fixed"] += bool(fix); extra = backfill(t, rows); calls["backfill"] += len(extra); return rows + extra, dict(retried=retried, fix=fix, backfill=len(extra))
                    err = "định dạng"
                except Exception as e: err = repr(e)[:120]
            calls["api_retry"] += 1; time.sleep(10 * (n + 1))
        failed.append((tag, err)); return None, None

    t0 = time.time()
    with ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(call, tasks))
    rows, meta = [], []
    for t, (r, m) in zip(tasks, res):
        if r is None: continue
        rows += r; meta.append(dict(document=t["doc"], version=t["version"], piece=t["piece"], lo=t["lo"], hi=t["hi"], n_tok=t["n_tok"], entries=len(r), **m))
    prev = {}; [prev.setdefault((c, d), dict(zip(v[1:], v[:-1]))) for (c, d), v in vers.items()]
    rows.sort(key=lambda x: (x["category"], x["document"], x["seq"], x["lines"][0])); cnt = Counter()
    for r in rows:
        k = (r["category"], r["document"]); r["node_id"] = f"{r['document']}#{cnt[k]}"; cnt[k] += 1; r["from_version"] = prev[k].get(r["version"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "nodes.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    (OUT / "documents.json").write_text(json.dumps([dict(category=c, document=d, versions=v) for (c, d), v in vers.items()], ensure_ascii=False, indent=1))
    (OUT / "llm_pieces.jsonl").write_text("\n".join(json.dumps(m, ensure_ascii=False) for m in meta) + "\n")
    ops = Counter(r["op"] for r in rows)
    print(f"xong {len(meta)}/{len(tasks)} đoạn ({sum(len(v) for v in vers.values())} file, {len(vers)} document), {time.time() - t0:.0f}s | log {run_dir}")
    print(f"node Change {len(rows)}: {dict(ops)} | mục dài > 30 dòng (một node) {sum(1 for r in rows if r['long'])} | file trống không có mục nào {sum(1 for (c, d), v in vers.items() for x in v if not any(r['document'] == d and r['version'] == x for r in rows))}")
    print(f"gọi: bù bằng mã {calls['backfill']} mục; đoạn {calls['pieces']}, thử lại {calls['retried']}, đoạn phải kẹp/bỏ bằng mã {calls['fixed']}, thử lại do lỗi API {calls['api_retry']}")
    if failed: print("LỖI:", failed[:10], "(chạy lại cùng lệnh: phần đã gọi nằm trong cache)")
    print(f"số liệu LLM: python3 scripts/common/llm_stats.py {run_dir}/llm_calls.jsonl")


def load_nodes() -> tuple[list[dict], list[dict]]:
    return [json.loads(l) for l in (OUT / "nodes.jsonl").read_text().splitlines() if l.strip()], json.loads((OUT / "documents.json").read_text())


def stage_neo4j(a) -> None:
    from neo4j import GraphDatabase
    nodes, docs = load_nodes(); cfg = load_config(); g = cfg.graph_store; drv = GraphDatabase.driver(a.neo4j_url, auth=(g.user, g.password))
    rows = [dict(n, key=f"{n['category']}/{n['document']}") for n in nodes]
    with drv.session() as s:
        for q in ("CREATE CONSTRAINT cat_name IF NOT EXISTS FOR (c:Category) REQUIRE c.name IS UNIQUE", "CREATE CONSTRAINT doc_key IF NOT EXISTS FOR (d:Document) REQUIRE d.key IS UNIQUE",
                  "CREATE CONSTRAINT change_id IF NOT EXISTS FOR (n:Change) REQUIRE n.node_id IS UNIQUE", "CREATE INDEX change_doc_seq IF NOT EXISTS FOR (n:Change) ON (n.document, n.seq)"):
            s.run(q)
        s.run("MATCH (n:Change) DETACH DELETE n"); s.run("MATCH (d:Document {doc_type: 'changelog'}) DETACH DELETE d")   # chỉ xóa phần changelog để nạp lại, giữ docs
        s.run("UNWIND $d AS x MERGE (c:Category {name: x.category}) CREATE (d:Document {key: x.category + '/' + x.document, name: x.document, category: x.category, doc_type: 'changelog', versions: x.versions, n_versions: size(x.versions)}) CREATE (c)-[:HAS_DOC]->(d)", d=docs)
        for k in range(0, len(rows), 1000): s.run("UNWIND $r AS x MATCH (d:Document {key: x.key}) CREATE (n:Change) SET n = x REMOVE n.key CREATE (d)-[:HAS_CHANGE]->(n)", r=rows[k:k + 1000])
        c = [s.run(q).single()[0] for q in ("MATCH (d:Document {doc_type: 'changelog'}) RETURN count(d)", "MATCH (n:Change) RETURN count(n)", "MATCH (c:Category) RETURN count(c)", "MATCH (n:Section) RETURN count(n)")]
    print(f"Neo4j: Document changelog {c[0]}, Change {c[1]}, Category (cả hai loại) {c[2]}, Section docs còn nguyên {c[3]}"); drv.close()


def stage_qdrant(a) -> None:
    from qdrant_client import QdrantClient, models as qm
    from tam.embedding.factory import _build
    from tam.embedding.registry import DENSE_PROVIDERS
    nodes, _ = load_nodes(); cfg = load_config(); setup_logging(cfg)
    items = [(n, i, ch) for n in nodes for i, ch in enumerate(S.embed_chunks(n["text"]))]
    prof = cfg.embedding.profiles["dense"][a.embed_profile].to_dict(masked=False); prof.update(max_seq_length=a.max_seq_length, batch_size=a.embed_batch)
    emb = _build("dense", DENSE_PROVIDERS, prof)
    items, texts, nsplit = D.refit_items(emb, items, lambda n: f"{n['document']} {n['version']} > {n['section']}\n" if n["section"] else f"{n['document']} {n['version']}\n", a.max_seq_length - 16); print(f"cắt thêm {nsplit} chunk vượt {a.max_seq_length - 16} token của mô hình nhúng")
    D.report_overlong(emb, texts, a.max_seq_length); t0 = time.time(); vecs = emb.embed(texts)
    print(f"nhúng {len(vecs)} chunk ({len(nodes)} node), {emb.dim} chiều, profile {a.embed_profile}, max_seq {a.max_seq_length}, {time.time() - t0:.0f}s")
    v = cfg.vector_store; cl = QdrantClient(url=v.url, api_key=v.api_key or None, timeout=120)
    if cl.collection_exists(a.collection): cl.delete_collection(a.collection)
    cl.create_collection(a.collection, vectors_config=qm.VectorParams(size=emb.dim, distance=qm.Distance.COSINE))
    for f, t in (("document", "keyword"), ("category", "keyword"), ("op", "keyword"), ("version", "keyword"), ("seq", "integer")):
        cl.create_payload_index(a.collection, f, {"keyword": qm.PayloadSchemaType.KEYWORD, "integer": qm.PayloadSchemaType.INTEGER}[t])
    pts = [qm.PointStruct(id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{n['node_id']}#{i}")), vector=vec, payload=dict(node_id=n["node_id"], category=n["category"], document=n["document"], version=n["version"], seq=n["seq"],
           from_version=n["from_version"], op=n["op"], section=n["section"], chunk_index=i, chunk=ch)) for (n, i, ch), vec in zip(items, vecs)]
    for s in range(0, len(pts), 500): cl.upsert(a.collection, points=pts[s:s + 500], wait=True)
    print("Qdrant", a.collection, cl.count(a.collection).count, "điểm")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", nargs="+", default=[], choices=["llm", "neo4j", "qdrant"]); ap.add_argument("--only", nargs="+"); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--registry", default="local/versionqa/registry.json"); ap.add_argument("--prompt", default="changelog_extra_m3"); ap.add_argument("--profile", default="surplus_gpt_5_4_mini")
    ap.add_argument("--cache", default="surplus_gpt54mini_changelog_m3"); ap.add_argument("--workers", type=int, default=10); ap.add_argument("--retries", type=int, default=3); ap.add_argument("--cap", type=int, default=CAP); ap.add_argument("--sample", type=int, default=0, help="chỉ chạy N file mẫu của trial_ingest (vd 20)")
    ap.add_argument("--neo4j-url", default=D.NEO4J_URL); ap.add_argument("--collection", default=COLLECTION); ap.add_argument("--embed-profile", default="bge_m3")
    ap.add_argument("--max-seq-length", type=int, default=1536); ap.add_argument("--embed-batch", type=int, default=8); a = ap.parse_args()
    reg = json.loads((ROOT / a.registry).read_text())
    if a.sample: OUT = OUT / f"sample{a.sample}"   # mẫu thử ghi ra thư mục riêng, không đè bản đủ
    if a.dry_run or not a.stage:
        tasks, vers = build_tasks(reg, a.only, a.cap, a.sample); n = [t["n_tok"] for t in tasks]; sysp = len(prompt_path(a.prompt).read_text(encoding="utf-8")) // 4
        files = sum(len(v) for v in vers.values())
        print(f"{files} file, {len(vers)} document -> {len(tasks)} đoạn (cap {a.cap} token) = {len(tasks)} lần gọi; token vào {sum(n):,} + prompt hệ thống {sysp} × {len(tasks)} = {sysp * len(tasks):,}; đoạn lớn nhất {max(n):,}, p50 {sorted(n)[len(n) // 2]:,}; "
              f"file bị cắt {sum(1 for t in tasks if t['piece'].split('/')[1] != '1') and len({(t['doc'], t['version']) for t in tasks if t['piece'].split('/')[1] != '1'})}; profile {a.profile} (thinking tắt); cache {a.cache}")
        sys.exit(0)
    if "llm" in a.stage: stage_llm(a, reg)
    if "neo4j" in a.stage: stage_neo4j(a)
    if "qdrant" in a.stage: stage_qdrant(a)
