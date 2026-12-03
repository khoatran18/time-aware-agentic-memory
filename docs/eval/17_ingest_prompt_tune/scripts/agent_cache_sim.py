"""Mô phỏng cache kiểu DeepSeek cho agent extra (ước lượng, KHÔNG phải số nhà cung cấp tính tiền).
Quy tắc: khối 64 token, khớp tiền tố, không ngưỡng tối thiểu, cache dùng chung mọi luồng; một lệnh gọi chỉ hit được các lệnh gọi trước ĐÃ XONG
(ts_kết_thúc <= ts_bắt_đầu = ts - e2e_s). Đọc llm_raw.jsonl (messages) và llm_calls.jsonl (token thật) cùng thứ tự dòng.
Tool schema không nằm trong messages: ước T = tin - token(messages), lấy trung vị cả lần chạy, thêm làm tiền tố cố định.
    python agent_cache_sim.py A2 output/20261202_183158
    python agent_cache_sim.py A4 output/20261202_184206 output/20261202_185604 output/20261202_190854
"""
import heapq, json, statistics, sys
from pathlib import Path
import tiktoken

ROOT = Path(__file__).resolve().parents[4]
BLOCK = 64
enc = tiktoken.get_encoding("o200k_base")
agent, dirs = sys.argv[1], sys.argv[2:]

calls = []   # mỗi phần tử: dict(start, end, tin, cached_real, ids(list token của messages), run)
for d in dirs:
    p = ROOT / d
    raw = [json.loads(l) for l in open(p / "llm_raw.jsonl", encoding="utf-8")]
    cl = [json.loads(l) for l in open(p / "llm_calls.jsonl", encoding="utf-8")]
    cl = [c for c in cl if c.get("kind") == "llm_call"]
    assert len(raw) == len(cl), (d, len(raw), len(cl))
    rows = []
    for r, c in zip(raw, cl):
        assert r["query_id"] == c["query_id"]
        if not c.get("ok"): continue
        ids = []
        for m in r["messages"]:
            ids += enc.encode(f"<{m['role']}>" + (m.get("content") or "") + "\n", disallowed_special=())
        rows.append(dict(start=c["ts"] - (c.get("e2e_s") or 0), end=c["ts"], tin=c.get("input_tokens") or 0, real=c.get("cached_input_tokens") or 0, ids=ids, run=d, q=c["query_id"]))
    T = int(statistics.median(x["tin"] - len(x["ids"]) for x in rows))   # tool schema + khung message
    for x in rows: x["T"] = max(T, 0)
    print(f"{d}: {len(rows)} lệnh gọi, T(tool+khung) ≈ {T} token")
    calls += rows

calls.sort(key=lambda x: x["start"])
seen, pending, tot_in, tot_hit, tot_real, per_step = set(), [], 0, 0, 0, {}
nth = {}
for x in calls:
    while pending and pending[0][0] <= x["start"]:
        for h in heapq.heappop(pending)[2]: seen.add(h)
    ids = [-1] * x["T"] + x["ids"]                      # tiền tố cố định giả cho tool schema
    hs, h, hit_blocks, alive = [], 0, 0, True
    for b in range(len(ids) // BLOCK):
        h = hash((h, tuple(ids[b * BLOCK:(b + 1) * BLOCK])))
        hs.append(h)
        if alive and h in seen: hit_blocks += 1
        else: alive = False
    hit = min(hit_blocks * BLOCK, x["tin"])
    heapq.heappush(pending, (x["end"], id(x), hs))
    k = nth.get((x["run"], x["q"]), 0) + 1; nth[(x["run"], x["q"])] = k
    s = per_step.setdefault(min(k, 6), [0, 0]); s[0] += x["tin"]; s[1] += hit
    tot_in += x["tin"]; tot_hit += hit; tot_real += x["real"]

P_IN, P_C = 0.15, 0.075
usd = lambda hit: ((tot_in - hit) * P_IN + hit * P_C) / 1e6
out = dict(agent=agent, dirs=dirs, calls=len(calls), tokens_in=tot_in, real_cached=tot_real, real_pct=round(100 * tot_real / tot_in, 2),
           sim_deepseek_cached=tot_hit, sim_deepseek_pct=round(100 * tot_hit / tot_in, 2),
           usd_input_real=round(usd(tot_real), 3), usd_input_sim=round(usd(tot_hit), 3), usd_input_nocache=round(tot_in * P_IN / 1e6, 3),
           by_call_index={str(k): round(100 * v[1] / v[0], 1) for k, v in sorted(per_step.items())},
           note="ước lượng: khối 64 token, mọi lệnh gọi trước đã xong, tool schema ước theo T; số thật của OpenAI ở real_*")
print(json.dumps(out, indent=1, ensure_ascii=False))
json.dump(out, open(ROOT / f"local/tune_ingest/out/agent_{agent}_full_cache_sim.json", "w"), indent=1, ensure_ascii=False)
