"""Tách transcript theo KHỐI phát biểu ("Tên / -- / Chức danh / lời nói", cả khối Operator), gộp các khối liền nhau đến ~target token.
Không cắt giữa một khối trừ khi khối dài hơn target (cắt theo đoạn xuống dòng). Mỗi chunk giữ tiêu đề công ty/quý.

Thử một bài: python scripts/ect_extra_m2/ect_split.py energy-EOG-2021-q2 [--target 1500]  (gọi LLM Flex, cache data/llm_cache/ect_split_v10)"""
from __future__ import annotations
import argparse, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from ect_schema import Event, Out, norm, post


def blocks_of(text: str) -> list[str]:
    """Khối = từ dòng tên (dòng ngay trước '--') đến hết lời nói, đến trước tên kế tiếp. Khối đầu (Operator) không có '--'."""
    L = text.split("\n"); starts = [0] + [i - 1 for i in range(1, len(L)) if L[i].strip() == "--"]
    starts = sorted(set(max(s, 0) for s in starts)); starts.append(len(L))
    return ["\n".join(L[a:b]).strip() for a, b in zip(starts, starts[1:]) if "\n".join(L[a:b]).strip()]


def split_chunks(text: str, token_count: int, target_tokens: int = 1500, per_block: bool = False) -> list[str]:
    if per_block: return blocks_of(text)   # mỗi khối phát biểu một lần gọi
    cpt = len(text) / max(1, token_count); target = int(target_tokens * cpt); out, cur = [], ""
    for b in blocks_of(text):
        parts = [b] if len(b) <= target * 1.3 else [p for p in re.split(r"(?<=\n)", b)]   # khối quá dài: chia theo đoạn
        for p in parts:
            if cur and len(cur) + len(p) + 1 > target: out.append(cur.strip()); cur = ""
            cur += p if p.endswith("\n") else p + "\n"
    if cur.strip(): out.append(cur.strip())
    return out


def merge_small(text: str, token_count: int, min_tokens: int = 600) -> list[str]:
    """Mỗi khối một đơn vị; cộng dồn các khối liền nhau cho đến khi đủ `min_tokens` mới thành một lần gọi. Khối đã đủ thì đứng riêng. Phần đuôi chưa đủ nhập vào đơn vị trước. Khối quá dài (>8.000 ký tự) cắt theo đoạn."""
    cpt = len(text) / max(1, token_count); need = min_tokens * cpt; units, cur = [], ""
    for b in blocks_of(text):
        for p in ([b] if len(b) <= 8000 else re.split(r"(?<=\n)", b)):
            cur += (p if p.endswith("\n") else p + "\n")
            if len(cur) >= need: units.append(cur.strip()); cur = ""
    if cur.strip():
        if units: units[-1] += "\n" + cur.strip()
        else: units.append(cur.strip())
    return units


def chunk_messages(system: str, d: dict, chunks: list[str]) -> list[list[tuple[str, str]]]:
    hdr = f"Company: {d['company_name']} ({d['stock_code']}), sector: {d['sector']}\nCall: {d['quarter'].upper()} {d['year']}\n"
    return [[("system", system), ("human", hdr + (f"Part {i + 1} of {len(chunks)} of the prepared remarks of this call.\n" if len(chunks) > 1 else "") + "\n" + c)] for i, c in enumerate(chunks)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("--target", type=int, default=1500); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--per-block", action="store_true", help="mỗi khối một lần gọi, không gộp")
    a = ap.parse_args()
    from tam.config.loader import load_config
    from tam.config.logging import get_run_dir, query_context, setup_logging
    from tam.llm.cache import SqliteCache
    from tam.llm.factory import get_llm
    from tam.llm.prompt_files import prompt_path
    from tam.llm.structured import invoke_structured
    d = json.loads(next(p for p in (ROOT / f"dataset/external/ect_qa/data/{x}/{a.name}.json" for x in ("old", "new")) if p.exists()).read_text())
    chunks = split_chunks(d["cleaned_content"], d["token_count"], a.target, a.per_block)
    print(f"{a.name}: {d['token_count']} token, {len(blocks_of(d['cleaned_content']))} khối -> {len(chunks)} chunk, ký tự mỗi chunk {[len(c) for c in chunks]}")
    if a.dry_run: sys.exit()
    cfg = load_config(); run_dir = setup_logging(cfg); system = prompt_path("ingest_extra_m2").read_text(encoding="utf-8")
    llm = get_llm(cfg, "surplus_gemini_25_flash_lite_flex"); llm.max_tokens = 16000; chain = llm.with_structured_output(Out)
    cache = SqliteCache(ROOT / "data/llm_cache/ect_split_v10/cache.sqlite", threadsafe=True)
    msgs = chunk_messages(system, d, chunks)
    def run(i):
        t0 = time.perf_counter()
        with query_context(f"split-{a.name}-{i}"):
            for r in range(1, 5):
                try: return i, invoke_structured(llm, chain, Out, msgs[i], cache=cache), time.perf_counter() - t0
                except Exception as e: print("lỗi", i, repr(e)[:100]); time.sleep(30 * r)
        return i, None, time.perf_counter() - t0
    with ThreadPoolExecutor(min(len(chunks), 8)) as ex: res = sorted(ex.map(run, range(len(chunks))))
    text = norm(d["cleaned_content"]); allev = []; 
    for i, r, s in res: print(f"chunk {i + 1}: {len(r.events) if r else None} sự kiện, {s:.1f}s"); allev += (r.events if r else [])
    kept, n_esg, n_dup, bad = post(allev, text)
    out = {a.name: dict(tokens=d["token_count"], events=[dict(e.model_dump(), start_unknown=not e.period_start) for e in kept], raw_events=len(allev), dropped_esg=n_esg, dropped_dup=n_dup, dropped_ungrounded=len(bad), chunks=len(chunks))}
    outp = ROOT / f"local/ect_trial/out_split{'_block' if a.per_block else ''}_{a.name}.json"; outp.write_text(json.dumps(out, indent=1, ensure_ascii=False)); print("ghi", outp, "| log", run_dir)
