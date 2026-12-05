"""Trích tên công ty từ câu hỏi bằng LLM (không danh mục, không bí danh, không mã quy tắc), rồi so khớp với tên công ty trong metadata của kho Qdrant.
Khớp = bằng nhau sau chuẩn hóa chuỗi (chữ thường, bỏ dấu câu, bỏ 's). Không khớp -> `unresolved` (pipeline sẽ lấy sự kiện từ các công ty còn lại).
    ECT_PROFILE=t3 python scripts/ect_extra_m2/company_extract.py --tag t3_old                       # 656 câu cũ, kho t3
    ECT_PROFILE=t4 python scripts/ect_extra_m2/company_extract.py --tag t4_new --idx local/profiler/t4_new_idx.json   # 349 câu mới, kho t4
GPT-4o-mini qua Surplus (thinking không áp dụng); cache data/llm_cache/company_extract (khóa gồm prompt, model, câu hỏi). Ghi local/ect_run/<tag>/companies.json."""
import argparse, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from pydantic import BaseModel
from qdrant_client import QdrantClient
from ect_cfg import COLLECTION, questions
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured


class Companies(BaseModel):
    companies: list[str] = []


def norm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("'s", "")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


def metadata_companies(cfg) -> dict[str, str]:
    """Tên công ty trong payload `company` của collection (khóa chuẩn hóa -> tên gốc)."""
    v = cfg.vector_store; qd = QdrantClient(url=v.url, api_key=v.api_key or None, timeout=120); names, off = {}, None
    while True:
        pts, off = qd.scroll(COLLECTION, limit=2000, offset=off, with_payload=["company"], with_vectors=False)
        for p in pts: names[norm(p.payload["company"])] = p.payload["company"]
        if off is None: return names


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--prompt", default="company_extract_m2"); ap.add_argument("--idx"); ap.add_argument("--tag", required=True)
    ap.add_argument("--workers", type=int, default=10); ap.add_argument("--retries", type=int, default=4); a = ap.parse_args()
    cfg = load_config(); run_dir = setup_logging(cfg); system = prompt_path(a.prompt).read_text(encoding="utf-8")
    llm = get_llm(cfg, "surplus_gpt_4o_mini"); chain = llm.with_structured_output(Companies)
    cache = SqliteCache(ROOT / "data/llm_cache/company_extract/cache.sqlite", threadsafe=True)
    qs = questions(); ids = json.loads((ROOT / a.idx).read_text()) if a.idx else list(range(len(qs))); meta = metadata_companies(cfg)
    def run(i):                                       # Surplus lúc có lúc không (404 minimum_discount_not_met): thử lại có chờ; lỗi không vào cache
        for n in range(a.retries + 1):
            with query_context(f"company-{i}"):
                try: return i, invoke_structured(llm, chain, Companies, [("system", system), ("human", qs[i]["question"])], cache=cache).companies
                except Exception as e: err = repr(e)[:120]
            time.sleep(15 * (n + 1))
        return i, err
    with ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(run, ids))
    out = {}; err = 0
    for i, names in res:
        if isinstance(names, str): err += 1; out[str(i)] = dict(error=names); continue
        matched, unresolved = [], []
        for n in names:
            m = meta.get(norm(n))
            if m: (matched.append(m) if m not in matched else None)
            else: unresolved.append(n)
        out[str(i)] = dict(names=names, matched=matched, unresolved=unresolved)
    d = ROOT / "local/ect_run" / a.tag; d.mkdir(parents=True, exist_ok=True); (d / "companies.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(f"{a.tag}: câu {len(ids)} | công ty trong metadata {len(meta)} | lỗi {err} | có tên chưa khớp {sum(1 for v in out.values() if v.get('unresolved'))} | log {run_dir}")
