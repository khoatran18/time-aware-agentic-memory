"""Viết lại `note` chi tiết cho node docs `modify` (VersionQA M3): mã tạo diff dòng giữa text node trước và node này, LLM liệt kê từng thay đổi một câu.
Không đổi prompt ingest (`update_extra_m3` v4) và cache cũ; cache riêng `data/llm_cache/surplus_gpt54mini_note_detail_m3/`, thinking tắt (`surplus_gpt_5_4_mini`).
Chạy: python scripts/versionqa_extra_m3/note_detail.py --pages 20 [--dry-run]   # 20 trang (tài liệu, phiên bản) có node modify, chọn cách đều
Ghi `local/versionqa/note_detail/<out>/nodes_detail.jsonl` (node_id, note_old, changes, diff_chars). Chưa ghi vào Neo4j."""
import argparse, difflib, json, sys, time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src"))
from pydantic import BaseModel, Field
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured

MAX_DIFF = 12000


class Detail(BaseModel):
    changes: list[str] = Field(default_factory=list, description="one sentence per distinct change")


def make_diff(old: str, new: str) -> str:
    d = list(difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=1))
    return "\n".join(x for x in d if not x.startswith(("---", "+++", "@@")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nodes", default="local/versionqa/docs_ingest/nodes.jsonl"); ap.add_argument("--out", default="local/versionqa/note_detail/pages20")
    ap.add_argument("--pages", type=int, default=20); ap.add_argument("--workers", type=int, default=10); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    N = {n["node_id"]: n for n in map(json.loads, open(ROOT / a.nodes))}
    mod = [n for n in N.values() if n["op"] == "modify" and n.get("prev") in N]
    pages = defaultdict(list); [pages[(n["document"], n["version"])].append(n) for n in mod]
    keys = sorted(pages); keys = keys[:: max(1, len(keys) // a.pages)][: a.pages]
    todo = [n for k in keys for n in pages[k]]
    items = [(n, make_diff(N[n["prev"]]["text"], n["text"])) for n in todo]
    print(f"{len(keys)} trang, {len(items)} node modify | diff dài trung vị {sorted(len(d) for _, d in items)[len(items) // 2]} ký tự, > {MAX_DIFF}: {sum(len(d) > MAX_DIFF for _, d in items)}, rỗng: {sum(not d.strip() for _, d in items)}")
    if a.dry_run: return
    cfg = load_config(); setup_logging(cfg); llm = get_llm(cfg, "surplus_gpt_5_4_mini"); chain = llm.with_structured_output(Detail)
    cache = SqliteCache(ROOT / "data/llm_cache/surplus_gpt54mini_note_detail_m3/cache.sqlite", threadsafe=True); system = prompt_path("note_detail_extra_m3").read_text(encoding="utf-8"); errs = Counter()

    def one(it):
        n, d = it; out = dict(node_id=n["node_id"], document=n["document"], heading=n["heading"], version=n["version"], prev_version=N[n["prev"]]["version"], note_old=n["note"], diff_chars=len(d))
        if not d.strip(): out["changes"] = []; return out
        human = f"Document: {n['document']}\nSection: {n['heading']}\nOld version: {out['prev_version']}\nNew version: {n['version']}\n\nDiff:\n{d[:MAX_DIFF]}" + ("\n[diff truncated]" if len(d) > MAX_DIFF else "")
        for k in range(4):
            with query_context(f"note-{n['node_id']}"):
                try:
                    r = invoke_structured(llm, chain, Detail, [("system", system), ("human", human)], cache=cache)
                    if r is not None: out["changes"] = r.changes; return out
                except Exception as e: errs[repr(e)[:80]] += 1
            time.sleep(10 * (k + 1))
        out["error"] = True; return out

    t0 = time.time()
    with ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(one, items))
    od = ROOT / a.out; od.mkdir(parents=True, exist_ok=True); (od / "nodes_detail.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in res) + "\n")
    c = [len(x.get("changes", [])) for x in res]
    print(f"xong {len(res)} node, {time.time() - t0:.0f}s | lỗi {sum(bool(x.get('error')) for x in res)} {dict(errs)} | số thay đổi mỗi node: trung bình {sum(c) / len(c):.2f}, tối đa {max(c)}, rỗng {c.count(0)}")


if __name__ == "__main__":
    main()
