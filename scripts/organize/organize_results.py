"""Xuất kết quả chuẩn của Cơ chế 1 (15 hệ x 3 tập, prompt cuối m1_v4) vào dataset/organized/results/.
Không gọi LLM; chỉ đọc output/ và local/logs/ đã có (cần chạy từ gốc repo). Chạy lại được, ghi đè.
Mỗi dòng `<tập>/<hệ>.jsonl` = một câu: câu hỏi, gold, đáp án, điểm luật, nhãn judge, bước/token (agent).
`<tập>/manifest.json` ghi thư mục output/ đã dùng (kèm prompt đọc từ metrics.json / run_meta.json)."""
import json, os, re, shutil, sys
from pathlib import Path
sys.path.insert(0, "src"); sys.path[:0] = [f"scripts/{g}" for g in ("m1_temporal","m2_timeline","m3_update","data_prep","organize","common")]
from tam.generation.scoring import exact_match, f1_score, contains
from score_agent_runs import answer_line, REFUSAL

OUT = Path("dataset/organized/results")
SYS = [f"P{i}" for i in range(1, 11)] + [f"A{i}" for i in range(1, 6)]
FINAL_PROMPT = "m1_v4"
xd = lambda v: v.split()[1] if isinstance(v, str) and v.startswith("xong") else None


def prompt_of(d):
    for f in ("metrics.json", "run_meta.json"):
        p = Path(d) / f
        if p.exists():
            return json.load(open(p)).get("prompt")
    return None


def run_rows(d):
    """Dòng trả lời của một thư mục chạy: {id: dict}."""
    rows = {}
    p = Path(d)
    tok = {}
    if (p / "answers.jsonl").exists() and (p / "llm_calls.jsonl").exists():
        # pipeline: mỗi câu một lần gọi LLM (batch_size 1), query_id = id câu; câu trúng cache cục bộ không có dòng llm_call -> token null
        for l in open(p / "llm_calls.jsonl"):
            o = json.loads(l)
            if o.get("kind") == "llm_call":
                t = tok.setdefault(o["query_id"], dict(input_tokens=0, output_tokens=0, cached_input_tokens=0, llm_time_s=0.0, attempts=0))
                t["input_tokens"] += o.get("input_tokens") or 0
                t["output_tokens"] += o.get("output_tokens") or 0
                t["cached_input_tokens"] += o.get("cached_input_tokens") or 0
                t["llm_time_s"] += o.get("e2e_s") or 0.0
                t["attempts"] += o.get("attempts") or 0
    if (p / "answers.jsonl").exists():
        for l in open(p / "answers.jsonl"):
            r = json.loads(l)
            a = "" if r["refused"] else (r["answer"] or "")
            rows[r["id"]] = dict(id=r["id"], domain=r.get("domain"), question=r["question"], targets=r["targets"], answer=a,
                                 refused=bool(r["refused"]), context_ids=r.get("context_ids"), cited=r.get("evidence"),
                                 **(tok.get(r["id"]) or dict(input_tokens=None, output_tokens=None, cached_input_tokens=None, llm_time_s=None, attempts=None)))
    else:
        for l in open(p / "results.jsonl"):
            r = json.loads(l)
            a = answer_line(r["answer"] or "")
            rows[r["idx"]] = dict(id=r["idx"], domain=None, question=r["question"], targets=r["targets"], answer=a,
                                  refused=bool(REFUSAL.search(a)) or not a.strip(), steps=r["steps"], tool_calls=r["tool_calls"],
                                  cache_hits=r.get("cache_hits", 0), wall_s=r["wall_s"],
                                  # dòng có bước trúng cache cục bộ: token/thời gian là của lần chạy gốc, không phải lần này -> để trống
                                  **({k: r.get(k) for k in ("input_tokens", "output_tokens", "cached_input_tokens", "llm_time_s", "attempts")} if not r.get("cache_hits")
                                     else dict(input_tokens=None, output_tokens=None, cached_input_tokens=None, llm_time_s=None, attempts=None)))
    return rows


def judge_rows(files):
    out = {}
    for f in files:
        for l in open(f):
            o = json.loads(l)
            out[o["id"]] = dict(judgment=o["judgment"], answer_in_passages=o.get("answer_in_passages"), n_passages=o.get("n_passages"), cited=o.get("cited"))
    return out


def export(split, sets, jfiles):
    """sets: {(hệ, phần): (run_dir, judge_dir)}; jfiles(hệ, phần, judge_dir) -> danh sách judgments.jsonl."""
    d = OUT / split
    d.mkdir(parents=True, exist_ok=True)
    manifest = {"prompt": FINAL_PROMPT, "systems": {}}
    summary = {}
    for sy in SYS:
        rows = []
        man = []
        for (s2, k), (rd, jd) in sets.items():
            if s2 != sy:
                continue
            pr = prompt_of(rd)
            R = run_rows(rd); J = judge_rows(jfiles(sy, k, jd))
            man.append(dict(part=k, run=os.path.relpath(rd), judge=os.path.relpath(jd) if jd else None, prompt=pr, n=len(R), n_judged=len(J)))
            for i, r in R.items():
                t, a = r["targets"], r["answer"]
                r = dict(r, part=k, system=sy, em=float(exact_match(a, t)), f1=f1_score(a, t), contains=float(contains(a, t)))
                j = J.get(i)
                r["judge"] = j["judgment"] if j else None
                rows.append(r)
        with open(d / f"{sy}.jsonl", "w") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        bad = [m for m in man if m["prompt"] != FINAL_PROMPT]
        manifest["systems"][sy] = dict(runs=man, n=len(rows), n_judged=sum(1 for r in rows if r["judge"]), khac_prompt_cuoi=bad)
        jd_ = [r["judge"] for r in rows if r["judge"]]
        summary[sy] = dict(n=len(rows), n_judged=len(jd_), em=sum(r["em"] for r in rows) / len(rows),
                           strict=sum(1 for j in jd_ if j["matches_gold"]) / len(jd_), lenient=sum(1 for j in jd_ if j["verdict"] == "correct") / len(jd_))
        print(split, sy, summary[sy], "KHÁC PROMPT" if bad else "")
    json.dump(manifest, open(d / "manifest.json", "w"), indent=1, ensure_ascii=False)
    json.dump(summary, open(d / "summary_check.json", "w"), indent=1)


def head(path, stop):
    """Chạy phần đầu của script tổng hợp (tới `stop`) để lấy đúng cách chọn thư mục, trả về namespace."""
    src = open(path).read()
    ns = {"__name__": "x"}
    exec(compile(src[: src.index(stop)], path, "exec"), ns)
    return ns


if __name__ == "__main__":
    which = sys.argv[1:] or ["valid", "test_clean", "tune"]
    if "valid" in which:
        ns = head("local/scripts/final_valid.py", "def load(")
        sets = {(sy, k): (ns["sets"][(sy, k)][0], ns["sets"][(sy, k)][1]) for sy in SYS for k in ns["KS"]}
        export("valid", sets, lambda sy, k, jd: [jd + "/judgments.jsonl"])
        shutil.copy("local/results/final_valid.md", OUT / "valid" / "summary.md")
    if "test_clean" in which:
        ns = head("local/scripts/final_test.py", "def load(")
        sets = {(sy, k): (ns["sets"][(sy, k)][0], ns["sets"][(sy, k)][1]) for sy in SYS for k in ns["KS"]}
        export("test_clean", sets, lambda sy, k, jd: [jd + "/judgments.jsonl"])
        shutil.copy("local/results/final_test.md", OUT / "test_clean" / "summary.md")
    if "tune" in which:
        ns = head("local/scripts/final595.py", "def agg(")
        export("tune", ns["sets"], ns["jfiles"])
        shutil.copy("local/results/final595.md", OUT / "tune" / "summary.md")
