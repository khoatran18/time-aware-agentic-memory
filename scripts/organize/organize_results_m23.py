"""Xuất kết quả chấm từng câu của Cơ chế 2 (timeline v9) và Cơ chế 3 (cập nhật) vào dataset/organized/results/mech{2,3}/.
Không gọi LLM; chạy từ gốc repo: python scripts/organize/organize_results_m23.py [mech2|mech3]. Ghi đè.
Lượt chạy chuẩn lấy từ scripts/organize/organize_runs_m23.py (M2) và local/m3/<tập>/manifest.tsv (M3, `rerun_X` thay `X`).
  mech2/<tập>/<hệ>.jsonl : một câu một dòng (qid, type, đáp án, exact/f1/precision/recall/order, token, thời gian)
  mech3/<tập>/<bước>.jsonl: một câu một dòng (idx, type, kind, đáp án, ok = luật m3_mech3_score.match)
  <cơ chế>/<tập>/summary_check.json: số tổng hợp tính lại từ file vừa xuất (so với docs/eval/12, docs/decisions/16)."""
import json, os, sys
from collections import defaultdict
from pathlib import Path

sys.path[:0] = [f"scripts/{g}" for g in ("m1_temporal","m2_timeline","m3_update","data_prep","organize","common")]; sys.path.insert(0, "scripts/m2_timeline/v9_eval"); sys.path.insert(0, "src")
from organize_runs_m23 import M2  # noqa: E402

OUT = Path("dataset/organized/results")
FIXED = {"dense": "a", "hybrid": "b", "vec": "d", "graph": "f", "graph_tb": "f'", "graph_tt": "f''"}
AGENT = {"g_agentA": "g", "h_agentB": "h", "i_agentB_graph": "i", "C_agentC": "C"}


_V = {}


def m2_rows(od):
    """Dòng kết quả chấm của một thư mục output/ chấm bằng bộ chấm timeline v9: {hệ/biến thể: [dòng]}.
    Thư mục cấu hình cố định (có `v`) đã tự chấm lúc chạy; thư mục agent chấm lại bằng v9_score (không gọi LLM)."""
    import v9_score as V
    from v9_agent_score import parse_answer
    if not _V:
        _V["qs"] = {q["qid"]: q for q in V.load_questions(".")}; _V["gold"] = {}
    qs, gold = _V["qs"], _V["gold"]
    R = [json.loads(l) for l in open(f"output/{od}/results.jsonl")]
    out = defaultdict(list)
    for r in R:
        if r.get("local_cache_hit") or r.get("cache_hits"):
            r = dict(r, input_tokens=None, output_tokens=None, cached_input_tokens=None, wall_s=None)  # trúng cache cục bộ: không có token thật
        if "v" in r:
            sy = FIXED.get(r["v"], r["v"])
            out[sy].append(dict(system=sy, qid=r["qid"], type=r["type"], answer=r.get("answer", r.get("selected")), fail=r.get("fail"), page_ok=r.get("page_ok"),
                                gold_covered=r.get("gold_covered"), precision=r.get("precision"), recall=r.get("recall"), f1=r.get("f1"), order=r.get("order"),
                                exact=r.get("exact"), exact_m2o=r.get("exact_m2o"), input_tokens=r.get("input_tokens"), output_tokens=r.get("output_tokens"), cached_input_tokens=r.get("cached_input_tokens"), wall_s=r.get("wall_s")))
        else:
            q = qs[r["idx"]]
            E = gold.setdefault(q["page"], V.load_gold(".", q["page"]))
            exp = V.expected(q, E)
            ans = parse_answer(r["answer"])
            pred = None if ans is None else (ans.get("number") if exp["kind"] == "number" else ans.get("events"))
            sc = V.score(exp, pred)
            out["agent"].append(dict(system="agent", qid=r["idx"], type=q["type"], question=r.get("question"), answer=r["answer"], **sc,
                                     no_answer=r["answer"] is None, steps=r["steps"], tool_calls=r["tool_calls"], stop_reason=r.get("stop_reason"),
                                     input_tokens=r["input_tokens"], output_tokens=r["output_tokens"], cached_input_tokens=r.get("cached_input_tokens"), wall_s=r["wall_s"]))
    return out


def mech2():
    for sp, cfg in M2.items():
        d = OUT / "mech2" / sp
        d.mkdir(parents=True, exist_ok=True)
        rows_by, man = {}, {}
        for name, od in cfg.items():
            got = m2_rows(od)
            man[name] = dict(output=f"output/{od}", n=sum(len(v) for v in got.values()))
            for sy, rows in got.items():
                sy = AGENT.get(name, sy)
                for r in rows:
                    r["system"] = sy
                rows_by[sy] = rows
        summ = {}
        for sy, rows in rows_by.items():
            with open(d / f"{sy}.jsonl", "w") as f:
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            summ[sy] = dict(n=len(rows), exact=sum(r["exact"] or 0 for r in rows) / len(rows), exact_m2o=sum(r.get("exact_m2o") or 0 for r in rows) / len(rows))
            print("mech2", sp, sy, summ[sy])
        json.dump(dict(thinking="off", prompt="v5", runs=man), open(d / "manifest.json", "w"), indent=1, ensure_ascii=False)
        json.dump(summ, open(d / "summary_check.json", "w"), indent=1)


def mech3():
    for src, sp in {"full": "tune", "valid": "valid", "test_clean": "test_clean"}.items():
        os.environ["M3_SET"] = src if src != "full" else "tune"
        os.environ["M3_STATE_NAME"] = "m3_state_full"
        for m in [m for m in list(sys.modules) if m == "m3_mech3_score"]:
            del sys.modules[m]
        import m3_mech3_score as X
        M = {}
        for l in open(f"local/m3/{src}/manifest.tsv"):
            p = l.rstrip("\n").split("\t")
            if len(p) >= 2 and p[1].startswith("output/"):
                M[p[0]] = p[1]
        used = {k: v for k, v in M.items() if not k.startswith("rerun_")}
        for k in [k for k in M if k.startswith("rerun_")]:
            used[k[6:]] = M[k]  # rerun thay bản lỗi API
        if sp == "tune":
            used["agent_go_mech3_m3_nostate"] = "output/20261121_220211"
        d = OUT / "mech3" / sp
        d.mkdir(parents=True, exist_ok=True)
        summ, man = {}, {}
        for step, od in used.items():
            if not os.path.exists(f"{od}/results.jsonl"):
                continue
            if "_tl_" in step:  # câu timeline (Cơ chế 2) trên trạng thái đã cập nhật: chấm bằng bộ chấm v9
                got = m2_rows(od.replace("output/", ""))
                rows = [dict(r, step=step, variant="" if k == "agent" else k) for k, v in got.items() for r in v]
                with open(d / f"{step}.jsonl", "w") as f:
                    for r in rows:
                        f.write(json.dumps(r, ensure_ascii=False) + "\n")
                summ[step] = {k: dict(n=len(v), exact=round(sum(x["exact"] or 0 for x in v) / len(v), 4)) for k, v in got.items()}
                man[step] = dict(output=od, n=len(rows), scorer="v9_score (Cơ chế 2)")
                print("mech3", sp, step, summ[step])
                continue
            R = [json.loads(l) for l in open(f"{od}/results.jsonl")]
            vs = list(dict.fromkeys(r["v"] for r in R if "v" in r))
            cases, nv = None, 1
            if R and all("v" in r for r in R):
                cs = X._cases()
                if len(R) == len(vs) * len(cs) and all(R[i]["idx"] == cs[i // len(vs)]["idx"] and R[i]["v"] == vs[i % len(vs)] for i in range(len(R))):
                    cases, nv = cs, len(vs)
            rows = []
            for pos, r in enumerate(R):
                q = X.getq(r, pos, cases, nv)
                ok = X.match(q, r["answer"] or "")
                rows.append(dict(step=step, variant=r.get("v", ""), idx=r["idx"], type=q["type"], kind=q["kind"], question=q["question"], gold=q.get("answer"),
                                 answer=r["answer"], ok=bool(ok), **{k: r[k] for k in ("steps", "tool_calls", "input_tokens", "output_tokens", "cached_input_tokens", "wall_s") if k in r}))
            with open(d / f"{step}.jsonl", "w") as f:
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            by = defaultdict(list)
            for r in rows:
                by[r["variant"]].append(r["ok"])
            summ[step] = {(v or "agent"): dict(n=len(x), ok=sum(x)) for v, x in by.items()}
            man[step] = dict(output=od, n=len(rows), rerun=step in {k[6:] for k in M if k.startswith("rerun_")})
            print("mech3", sp, step, summ[step])
        json.dump(dict(thinking="off", steps=man), open(d / "manifest.json", "w"), indent=1, ensure_ascii=False)
        json.dump(summ, open(d / "summary_check.json", "w"), indent=1)


if __name__ == "__main__":
    w = sys.argv[1:] or ["mech2", "mech3"]
    if "mech2" in w:
        mech2()
    if "mech3" in w:
        mech3()
