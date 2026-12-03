"""Cache của nhà cung cấp trong M1 test_clean (399 câu, 4 phần), tách pipeline P1-P10 và agent A1-A5. Không gọi LLM. Chạy từ gốc repo:
    python docs/eval/17_ingest_prompt_tune/scripts/m1_cache_split.py
Pipeline: llm_calls.jsonl của thư mục `ans_<phần>_<hệ>`; agent: agent_calls.jsonl (metrics gốc, kể cả lượt phát lại). Nguồn thư mục: local/logs/test/status.json."""
import json, os, re
S = json.load(open("local/logs/test/status.json"))
SYS = [f"P{i}" for i in range(1, 11)] + [f"A{i}" for i in range(1, 6)]
xd = lambda v: v.split()[1] if isinstance(v, str) and v.startswith("xong") else None
res, tot = {}, {"P": [0, 0, 0], "A": [0, 0, 0]}
for sy in SYS:
    I = C = N = 0
    for k in "1234":
        d = xd(S[f"agent_{k}_{sy}" if sy[0] == "A" else f"ans_{k}_{sy}"])
        f = d + ("/agent_calls.jsonl" if sy[0] == "A" else "/llm_calls.jsonl")
        if not os.path.exists(f): continue
        for l in open(f):
            r = json.loads(l)
            m = (r.get("metrics") or {}) if sy[0] == "A" else (r if r.get("kind") == "llm_call" and r.get("ok") else {})
            if m.get("input_tokens") is None: continue
            I += m["input_tokens"]; C += m.get("cached_input_tokens") or 0; N += 1
    res[sy] = dict(calls=N, tokens_in=I, cached=C, pct=round(100 * C / I, 1) if I else None)
    t = tot[sy[0]]; t[0] += N; t[1] += I; t[2] += C
    print(f"{sy:<4}{N:7d} lệnh gọi {I/1e6:7.2f} M vào  cache {res[sy]['pct']}%")
for g, nm in (("P", "pipeline P1-P10"), ("A", "agent A1-A5")):
    n, i, c = tot[g]; res[nm] = dict(calls=n, tokens_in=i, cached=c, pct=round(100 * c / i, 1))
    print(f"{nm}: {n} lệnh gọi, {i/1e6:.2f} M vào, cache {100*c/i:.1f}%")
json.dump(res, open("local/tune_ingest/out/m1_test_clean_cache_split.json", "w"), indent=1, ensure_ascii=False)
