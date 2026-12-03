"""Ingest ECT-QA thành sự kiện (prompt `ingest_extra_m2`, một transcript = một lần gọi LLM, độc lập nhau), nhiều luồng song song.

Bảng III của TG-RAG: 384 transcript `data/old`. Bảng IV thêm 96 transcript `data/new` (`--split new`). Không dùng câu hỏi hay đáp án.
Mỗi lần gọi qua cache (`data/llm_cache/<--cache>`, khóa = schema + model + prompt + bài; mặc định dùng lại cache của lần thử v10), có
`query_id` riêng (`c-<tên bài>`), số liệu từng lệnh gọi ở `output/<ts>/llm_calls.jsonl`, phản hồi thô ở `llm_raw.jsonl`.
Kết quả từng bài ghi ngay vào `<--out>/files/<tên>.json` (chạy lại thì bỏ qua bài đã xong; `--retry-failed` thử lại bài lỗi).
Bài mà model lặp đến hết token (`finish_reason: length`, JSON bị cắt): không gọi lại (nhiệt độ 0 cho kết quả y hệt), chạy lại bằng tách khối `merge_small` ≥600 token (status `split`); phần tách nào vẫn hỏng thì cứu các sự kiện hoàn chỉnh từ phản hồi thô trong lúc chạy (`rescue`, ghi `chunks_rescued`); phần nào không cứu được gì mới là `split_partial`.
Sau cùng chạy `postfilter.run` và ghi `events_raw.json`, `events_pf.json`, `summary.json`.

    set -a; . ./.env; set +a
    python scripts/ect_extra_m2/ingest_ect.py --dry-run                       # kế hoạch, số bài đã có cache, không gọi LLM
    python scripts/ect_extra_m2/ingest_ect.py --only 'energy-EOG-2021-q[23]'  # thử nhỏ
    python scripts/ect_extra_m2/ingest_ect.py --workers 20                    # Bảng III đủ 384 bài
LLM: profile `surplus_gemini_25_flash_lite_flex` (Vercel Flex, thinking không có; khóa cache không gồm tham số gọi). Không bao giờ hạ về giá chuẩn: lỗi Flex 400 thì chờ rồi gọi lại.
"""
from __future__ import annotations

import argparse, fnmatch, hashlib, json, os, re, subprocess, sys, threading, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from tam.config.loader import load_config
from tam.config.logging import get_logger, get_run_dir, query_context, setup_logging
from tam.llm import metrics as llm_metrics
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import _model_id, invoke_structured
import postfilter as PF
from ect_schema import Event, Out, norm, post
from ect_split import chunk_messages, merge_small

DATA = ROOT / "dataset/external/ect_qa/data"


def doc_path(name: str) -> Path:
    return next(p for p in (DATA / x / f"{name}.json" for x in ("old", "new")) if p.exists())


def list_files(split: str, only: str | None, limit: int | None) -> list[str]:
    parts = ("old", "new") if split == "all" else (split,)
    names = sorted(f.stem for p in parts for f in (DATA / p).glob("*.json"))
    if only: names = [n for n in names if fnmatch.fnmatch(n, only)]
    return names[:limit] if limit else names


def build_messages(system: str, d: dict) -> list[tuple[str, str]]:
    msg = f"Company: {d['company_name']} ({d['stock_code']}), sector: {d['sector']}\nCall: {d['quarter'].upper()} {d['year']}\n\n{d['cleaned_content']}"
    return [("system", system), ("human", msg)]


def salvage_text(txt: str) -> list[dict]:
    """Các đối tượng sự kiện JSON hoàn chỉnh trong phản hồi bị cắt."""
    dec = json.JSONDecoder(strict=False); evs = []; i = txt.find("[") if "[" in txt else 0   # strict=False: chấp nhận ký tự điều khiển trong chuỗi (lỗi gặp ở EPAM-2023-q4)
    while True:
        try: j = txt.index("{", i); o, i = dec.raw_decode(txt, j); evs.append(o)
        except Exception: break
    return [o for o in evs if isinstance(o, dict) and "track" in o and "metric" in o]


def to_record(name: str, d: dict, events: list[Event] | None, secs: float, **kw) -> dict:
    rec = dict(name=name, company=d["company_name"], stock=d["stock_code"], sector=d["sector"], year=d["year"], quarter=d["quarter"], tokens=d["token_count"], secs=round(secs, 2), **kw)
    if events is not None:
        text = norm(d["cleaned_content"]); kept, n_esg, n_dup, bad = post(events, text)
        rec.update(events=[dict(e.model_dump(), start_unknown=not e.period_start) for e in kept], raw_events=len(events), dropped_esg=n_esg, dropped_dup=n_dup, dropped_ungrounded=len(bad),
                   ungrounded=[dict(metric=b.metric, value=b.value, claim=b.claim, evidence=b.evidence) for b in bad])
    else: rec["events"] = None
    return rec


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", default="old", choices=["old", "new", "all"], help="old = Bảng III (384 bài); new = 96 bài thêm của Bảng IV")
    ap.add_argument("--only", help="glob theo tên bài, vd 'energy-EOG-*'"); ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=20, help="tổng luồng song song (quy ước 20; không chạy hai tiến trình cùng lúc)")
    ap.add_argument("--profile", default="surplus_gemini_25_flash_lite_flex"); ap.add_argument("--prompt", default="ingest_extra_m2")
    ap.add_argument("--cache", default="ect_trial_v10", help="thư mục con của data/llm_cache; mặc định dùng lại cache lần thử v10 (cùng prompt, model, định dạng tin nhắn)")
    ap.add_argument("--tag", default="t3_old"); ap.add_argument("--out", help="mặc định local/ect_ingest/<tag>")
    ap.add_argument("--max-rounds", type=int, default=6, help="số vòng gọi lại khi lỗi hạ tầng (Flex 400/503...); chờ 30, 60, 90... giây giữa các vòng")
    ap.add_argument("--retry-failed", action="store_true"); ap.add_argument("--dry-run", action="store_true", help="không gọi LLM: chỉ báo số bài, số trúng cache, ước lượng")
    ap.add_argument("--max-tokens", type=int, default=16000)
    ap.add_argument("--no-split", action="store_true", help="tắt đường lui tách khối"); ap.add_argument("--split-min-tokens", type=int, default=600)
    ap.add_argument("--split-cache", default="ect_split_v10", help="cache của các phần tách (cùng định dạng tin nhắn 'Part i of n')")
    a = ap.parse_args()

    cfg = load_config(); run_dir = setup_logging(cfg); log = get_logger("ect_ingest")
    out_dir = Path(a.out) if a.out else ROOT / "local/ect_ingest" / a.tag; (out_dir / "files").mkdir(parents=True, exist_ok=True)
    system = prompt_path(a.prompt).read_text(encoding="utf-8")
    names = list_files(a.split, a.only, a.limit)
    llm = get_llm(cfg, a.profile); llm.max_tokens = a.max_tokens; chain = llm.with_structured_output(Out)
    cache = SqliteCache(ROOT / "data/llm_cache" / a.cache / "cache.sqlite", threadsafe=True)
    cache_split = SqliteCache(ROOT / "data/llm_cache" / a.split_cache / "cache.sqlite", threadsafe=True)
    docs = {n: json.loads(doc_path(n).read_text()) for n in names}
    msgs = {n: build_messages(system, docs[n]) for n in names}
    keys = {n: cache.key("Out", _model_id(llm), json.dumps(msgs[n], ensure_ascii=False)) for n in names}
    done = {n for n in names if (out_dir / "files" / f"{n}.json").exists() and (a.retry_failed is False or json.loads((out_dir / "files" / f"{n}.json").read_text())["status"] != "failed")}
    hit = [n for n in names if n not in done and cache.get(keys[n]) is not None]
    todo = [n for n in names if n not in done]; miss = [n for n in todo if n not in hit]
    tok_miss = sum(docs[n]["token_count"] for n in miss)
    profile = cfg.llm.profiles[a.profile].to_dict(masked=True)
    print(f"bài {len(names)} | đã xong (resume) {len(done)} | trúng cache {len(hit)} | cần gọi LLM {len(miss)} (~{tok_miss:,} token bài; ước ${len(miss) * 0.0009:.2f} theo ~$0,0009/bài Flex đo ở lần thử, tối đa ~${len(miss) * 0.0033:.2f} nếu mọi bài bị lặp đến hết token) | luồng {a.workers}")
    print(f"profile {a.profile} model {profile.get('model_id')} extra_body {profile.get('extra_body')} service_tier flex | prompt {a.prompt} sha {hashlib.sha256(system.encode()).hexdigest()[:10]} | cache data/llm_cache/{a.cache} | out {out_dir}")
    if a.dry_run: return
    try: git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    except Exception: git = ""
    (run_dir / "run_meta.json").write_text(json.dumps(dict(script=Path(__file__).name, args=vars(a), n_files=len(names), cache_dir=a.cache, prompt=a.prompt, prompt_sha=hashlib.sha256(system.encode()).hexdigest(),
        profile=a.profile, model_id=profile.get("model_id"), extra_body=profile.get("extra_body"), thinking="không có (Gemini 2.5 Flash-Lite mặc định tắt)", git_head=git, out_dir=str(out_dir), started=time.strftime("%Y-%m-%d %H:%M:%S")), indent=1, ensure_ascii=False))

    lock = threading.Lock(); counters = Counter(); t_all = time.perf_counter()

    def call(qid: str, m, c) -> tuple[Out | None, str, int]:
        """Một lệnh gọi có cache. Lỗi hạ tầng (Flex 400/503...): chờ rồi gọi lại. JSON hỏng (lặp đến length): KHÔNG gọi lại vì nhiệt độ 0 cho kết quả y hệt."""
        err = ""; rounds = 0
        with query_context(qid):      # query_id riêng cho mọi dòng log/metrics/raw
            for rounds in range(1, a.max_rounds + 1):
                try: res = invoke_structured(llm, chain, Out, m, cache=c, max_attempts=1); return res, "" if res else "invalid_json", rounds
                except Exception as e: err = repr(e)[:200]; log.warning("%s vòng %d lỗi: %s", qid, rounds, err); time.sleep(30 * rounds)
        return None, err, rounds

    def rescue(qid: str) -> Out | None:
        """Phần tách vẫn không đọc được (bị cắt/lặp/hỏng cú pháp): lấy các sự kiện hoàn chỉnh từ phản hồi thô của chính lệnh gọi đó, bỏ trùng. Không gọi LLM."""
        path = run_dir / "llm_raw.jsonl"; last = None
        if path.exists():
            with lock:   # đọc cả file; chỉ xảy ra với phần hỏng (vài %)
                for line in path.read_text(encoding="utf-8").splitlines():
                    if f'"query_id": "{qid}"' in line: last = line
        if not last: return None
        outs = json.loads(last).get("outputs") or []; evs = []
        for o in salvage_text((outs[0].get("text") or "") if outs else ""):
            try: evs.append(Event(**o))
            except Exception: pass
        return Out(events=list({e.model_dump_json(): e for e in evs}.values())) if evs else None

    def run(name: str) -> dict:
        d = docs[name]; t0 = time.perf_counter(); was_hit = cache.get(keys[name]) is not None
        res, err, rounds = call(f"c-{name}", msgs[name], cache); extra = {}
        if res is None and err == "invalid_json" and not a.no_split:    # đường lui: tách theo khối, gộp đến >= 600 token, mỗi phần một lần gọi
            chunks = merge_small(d["cleaned_content"], d["token_count"], a.split_min_tokens); cm = chunk_messages(system, d, chunks)
            parts = [list(call(f"s-{name}-{i}", m, cache_split)) for i, m in enumerate(cm)]; rescued = []
            for i, pt in enumerate(parts):
                if pt[0] is None and pt[1] == "invalid_json":
                    rr = rescue(f"s-{name}-{i}")
                    if rr: pt[0] = rr; rescued.append(i)
            evs = [e for r, _, _ in parts if r for e in r.events]; n_bad = sum(r is None for r, _, _ in parts)
            extra = dict(split_fallback=True, chunks=len(chunks), chunks_failed=n_bad, chunks_rescued=rescued, chunk_events=[len(r.events) if r else None for r, _, _ in parts], whole_error=err)
            if evs: res = Out(events=evs); err = f"{n_bad}/{len(chunks)} phần lỗi" if n_bad else ""
        status = "failed" if res is None else "split" if extra and not extra["chunks_failed"] else "split_partial" if extra else "ok"
        rec = to_record(name, d, res.events if res else None, time.perf_counter() - t0, status=status, cache_hit=was_hit, rounds=rounds, error=err, **extra)
        (out_dir / "files" / f"{name}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False))
        with lock:
            counters["done"] += 1; counters[status] += 1; counters["cache_hit"] += was_hit; counters["n_split"] += status.startswith("split")
            if counters["done"] % 10 == 0 or counters["done"] == len(todo):
                el = time.perf_counter() - t_all; rate = counters["done"] / el
                print(f"[{counters['done']}/{len(todo)}] ok {counters['ok']} tách {counters['n_split']} lỗi {counters['failed']} cache {counters['cache_hit']} | {el:.0f}s, {rate * 60:.1f} bài/phút, còn ~{(len(todo) - counters['done']) / max(rate, 1e-9):.0f}s", flush=True)
        return rec

    with ThreadPoolExecutor(a.workers) as ex:
        for f in as_completed([ex.submit(run, n) for n in todo]): f.result()
    wall = time.perf_counter() - t_all

    # cứu bài bị cắt: lấy sự kiện hoàn chỉnh từ phản hồi thô của chính lần chạy này
    failed = [n for n in names if json.loads((out_dir / "files" / f"{n}.json").read_text())["status"] == "failed"]
    raw_last = {}; tiers = Counter(); cost = 0.0; finish = Counter()
    raw_path = run_dir / "llm_raw.jsonl"
    if raw_path.exists():
        for line in raw_path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line); s = line
            for m in re.findall(r'"cost": ([0-9.e-]+)', s): cost += float(m)
            for o in r.get("outputs") or []:
                rm = o.get("response_metadata") or {}; tiers[rm.get("service_tier")] += 1; finish[rm.get("finish_reason")] += 1
            human = next((m.get("content") for m in r.get("messages", []) if m.get("role") in ("human", "user")), None)
            if human and r.get("outputs"): raw_last[hashlib.md5(human.encode()).hexdigest()] = (r["outputs"][0].get("text") or "", (r["outputs"][0].get("response_metadata") or {}).get("finish_reason"))
    salvaged = []
    for n in failed:
        h = hashlib.md5(msgs[n][1][1].encode()).hexdigest()
        if h not in raw_last: continue
        txt, fin = raw_last[h]; evs = []
        for o in salvage_text(txt):
            try: evs.append(Event(**o))
            except Exception: pass
        if not evs: continue
        rec = to_record(n, docs[n], evs, json.loads((out_dir / "files" / f"{n}.json").read_text())["secs"], status="salvaged", cache_hit=False, rounds=a.max_rounds, error=f"cứu từ phản hồi bị cắt (finish_reason={fin})", finish_reason=fin)
        (out_dir / "files" / f"{n}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False)); salvaged.append(n)

    # gộp, lọc sau, tóm tắt
    recs = {n: json.loads((out_dir / "files" / f"{n}.json").read_text()) for n in names}
    raw = {n: {k: v for k, v in r.items() if k not in ("name",)} for n, r in recs.items()}
    (out_dir / "events_raw.json").write_text(json.dumps(raw, indent=1, ensure_ascii=False))
    pf, stats, _, conflicts = PF.run({n: dict(v, events=v["events"]) for n, v in raw.items()})
    (out_dir / "events_pf.json").write_text(json.dumps(pf, indent=1, ensure_ascii=False))
    ev_pf = {n: len(v["events"]) for n, v in pf.items()}
    calls = run_dir / "llm_calls.jsonl"; m = llm_metrics.summarize(calls) if calls.exists() else {}
    summary = dict(tag=a.tag, files=len(names), status=dict(Counter(r["status"] for r in recs.values())), cache_hit_files=sum(bool(r["cache_hit"]) for r in recs.values()), new_llm_files=len(miss), wall_s=round(wall, 1),
        workers=a.workers, files_per_min=round(len(todo) / wall * 60, 1) if wall and todo else None, secs_per_file=dict(zip(("p50", "p90", "max"), (lambda v: (v[len(v) // 2], v[int(len(v) * .9)], v[-1]))(sorted(r["secs"] for r in recs.values() if not r["cache_hit"]) or [0]))),
        failed=[n for n, r in recs.items() if r["status"] == "failed"], salvaged=salvaged, zero_events=[n for n, c in ev_pf.items() if c == 0], low_events=[n for n, c in ev_pf.items() if 0 < c < 10],
        events_raw=sum(len(r["events"] or []) for r in recs.values()), events_pf=sum(ev_pf.values()), postfilter=dict(stats), service_tier=dict(tiers), finish_reason=dict(finish), cost_usd=round(cost, 4),
        events_per_company=dict(sorted((lambda c: [c.update({n.split("-")[1]: k}) for n, k in ev_pf.items()] and c or c)(Counter()).items())), llm=m, run_dir=str(run_dir))
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    (run_dir / "summary_ect_ingest.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in summary.items() if k not in ("llm", "postfilter")}, indent=1, ensure_ascii=False)); print("chi tiết:", out_dir, "| log:", run_dir)
    if set(tiers) - {"flex", None}: print("CẢNH BÁO: có phản hồi không phải service_tier=flex:", dict(tiers))


if __name__ == "__main__":
    main()
