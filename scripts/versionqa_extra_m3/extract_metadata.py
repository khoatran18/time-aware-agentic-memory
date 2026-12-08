"""Trích category, document (title), version, doc_type của từng file VersionQA-Software bằng LLM, như bước attribute extraction của VersionRAG.
Prompt `metadata_extract_extra_m3` và các hàm chuẩn hóa (`versionrag_utils.py`) chép từ VersionRAG (MIT); phần còn lại là của mình:
  - đầu vào LLM: `FILEPATH: <đường dẫn trong corpus>` + 2.000 ký tự đầu của file (giống VersionRAG);
  - sau LLM: title ghi đè bằng `derive_title_from_path`, `normalize_version`, category qua bảng alias rồi kiểm danh sách đóng (giống pipeline của họ);
  - đo: so với đáp án suy từ đường dẫn / dòng `Version:` (`corpus_meta.py`), cho cả đầu ra thô của LLM lẫn sau chuẩn hóa.
Chạy (cần SURPLUS_GPT54_API_KEY trong .env; profile `surplus_gpt_5_4_mini`: `extra_body = {reasoning_effort: none}` = thinking TẮT):
    python scripts/versionqa_extra_m3/corpus_meta.py                              # tạo local/versionqa/meta.jsonl (đáp án để chấm)
    python scripts/versionqa_extra_m3/extract_metadata.py --dry-run               # đếm file, ước token, in một prompt mẫu; không gọi LLM
    python scripts/versionqa_extra_m3/extract_metadata.py --limit 20              # thử nhỏ
    python scripts/versionqa_extra_m3/extract_metadata.py                         # đủ 882 file, một lần
Cache `data/llm_cache/surplus_gpt54mini_metadata_extract_m3/` (khóa gồm prompt, model, đầu vào). Ghi local/versionqa/extract_metadata.jsonl."""
import argparse, json, re, sys, time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from pydantic import BaseModel
from versionrag_utils import ALLOWED_CATEGORIES, CATEGORY_ALIASES, derive_title_from_path, normalize_version, version_to_sort_key
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured

HEAD_CHARS = 2000
PROFILE = "surplus_gpt_5_4_mini"
# đáp án category suy từ thư mục (VersionRAG không công bố đáp án; đây là cách đọc của mình để chấm)
STACK_CATEGORY = {"docker_compose": "docker", "docker_engine": "docker", "java_jdk": "java", "pandas_whatsnew": "pandas"}


class Meta(BaseModel):
    title: str
    version: str
    doc_type: str
    category_hint: str
    confidence: float = 1.0


def expected(rel: Path) -> dict:
    """Đáp án suy từ đường dẫn (title, category, doc_type)."""
    p = rel.parts
    if p[0] == "docs":
        return dict(title=f"{p[1]}_{p[2]}", category=p[1], doc_type="documentation")
    stack = re.sub(r"_releases$", "", p[1])
    return dict(title=stack, category=STACK_CATEGORY.get(stack, stack), doc_type="changelog")


def finalize(m: Meta, rel: Path) -> dict:
    """Chuẩn hóa sau LLM đúng như pipeline VersionRAG: title (ghi đè từ đường dẫn), version, category."""
    title = re.sub(r"\s+", "_", m.title.strip().lower())
    pt = derive_title_from_path(rel)
    if pt:
        title = pt
    version = normalize_version(m.version)
    cat = m.category_hint.strip().lower().replace(" ", "_"); cat = CATEGORY_ALIASES.get(cat, cat)
    if cat not in ALLOWED_CATEGORIES:
        cat = "unknown"
    return dict(document=title, version=version, category=cat, doc_type=m.doc_type.strip().lower(), sort_key=version_to_sort_key(version))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="dataset/external/versionqa/software/corpus"); ap.add_argument("--meta", default="local/versionqa/meta.jsonl")
    ap.add_argument("--out", default="local/versionqa/extract_metadata.jsonl"); ap.add_argument("--prompt", default="metadata_extract_extra_m3")
    ap.add_argument("--profile", default=PROFILE); ap.add_argument("--cache", default="surplus_gpt54mini_metadata_extract_m3")
    ap.add_argument("--workers", type=int, default=10); ap.add_argument("--retries", type=int, default=4)
    ap.add_argument("--limit", type=int); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    # --limit N: chọn N file cách đều trên toàn corpus (không lấy N file đầu)
    corpus = ROOT / a.corpus; files = sorted(corpus.rglob("*.md")); files = files if not a.limit else files[:: max(1, len(files) // a.limit)][: a.limit]; system = prompt_path(a.prompt).read_text(encoding="utf-8")
    truth = {r["file"]: r for r in map(json.loads, (ROOT / a.meta).read_text().splitlines())}
    def build(p: Path) -> tuple[Path, str]:
        rel = p.relative_to(corpus); return rel, f"FILEPATH: {rel}\n\n{p.read_text(errors='ignore')[:HEAD_CHARS]}"
    items = [build(p) for p in files]
    chars = sum(len(system) + len(h) for _, h in items)
    print(f"{len(items)} file | prompt hệ thống {len(system)} ký tự | tổng đầu vào ≈ {chars // 4:,} token (ký tự/4) | profile {a.profile} (thinking tắt: reasoning_effort none) | cache {a.cache}")
    if a.dry_run:
        print("--- prompt mẫu ---\n" + items[0][1][:600]); sys.exit(0)
    cfg = load_config(); run_dir = setup_logging(cfg); llm = get_llm(cfg, a.profile); chain = llm.with_structured_output(Meta)
    cache = SqliteCache(ROOT / "data/llm_cache" / a.cache / "cache.sqlite", threadsafe=True)
    def run(it):
        rel, human = it; err = ""
        for n in range(a.retries + 1):
            with query_context(f"meta-{rel}"):
                try:
                    r = invoke_structured(llm, chain, Meta, [("system", system), ("human", human)], cache=cache)
                    if r is not None: return rel, r
                    err = "không đọc được định dạng"
                except Exception as e: err = repr(e)[:120]
            time.sleep(15 * (n + 1))
        return rel, err
    with ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(run, items))
    rows, errs = [], 0
    for rel, r in res:
        if isinstance(r, str): errs += 1; rows.append(dict(file=str(rel), error=r)); continue
        fin = finalize(r, rel); rows.append(dict(file=str(rel), llm=r.model_dump(), final=fin))
    Path(ROOT / a.out).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / a.out).write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    # đo
    ok = [r for r in rows if "llm" in r]; c = Counter(); bad = defaultdict(list)
    for r in ok:
        rel = Path(r["file"]); e = expected(rel); t = truth[r["file"]]; l = r["llm"]; f = r["final"]
        checks = {"title_raw": l["title"] == e["title"], "title_code": f["document"] == e["title"],
                  "version_raw": l["version"] == t["version"], "version_code": f["version"] == t["version"],
                  "category_raw": l["category_hint"] == e["category"], "category_code": f["category"] == e["category"],
                  "doc_type_raw": l["doc_type"] == e["doc_type"], "doc_type_code": f["doc_type"].lower() == e["doc_type"]}
        for k, v in checks.items():
            c[k] += v
            if not v and len(bad[k]) < 5: bad[k].append((r["file"], l["title"] if "title" in k else l["version"] if "version" in k else l["category_hint"] if "category" in k else l["doc_type"]))
    n = len(ok)
    print(f"gọi xong: {n}/{len(items)} file, lỗi {errs} | log {run_dir}")
    print("  (raw = đầu ra LLM so thẳng đáp án, chưa qua mã; code = sau ghi đè title, chuẩn hóa version, alias + danh sách category)")
    for f_ in ("title", "version", "category", "doc_type"):
        print(f"  {f_:9s} raw {c[f_ + '_raw']}/{n} | sau mã {c[f_ + '_code']}/{n}" + (f"  | sai khi raw: {bad[f_ + '_raw'][:3]}" if bad[f_ + "_raw"] else ""))
    # thứ tự phiên bản theo khóa của VersionRAG so với thứ tự của corpus_meta
    grp = defaultdict(list)
    for r in ok: grp[(r["final"]["category"], r["final"]["document"])].append(r)
    diff = coll = 0
    for g in grp.values():
        a_ = [x["file"] for x in sorted(g, key=lambda x: x["final"]["sort_key"])]; b_ = [x["file"] for x in sorted(g, key=lambda x: truth[x["file"]]["seq"])]
        diff += a_ != b_; coll += len({x["final"]["sort_key"] for x in g}) != len(g)
    print(f"  document {len(grp)} | thứ tự sort_key khác corpus_meta: {diff} | sort_key trùng trong cùng document: {coll}")
