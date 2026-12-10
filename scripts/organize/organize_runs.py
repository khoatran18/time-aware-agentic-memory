"""Gom dấu vết các lượt chạy chuẩn của Cơ chế 1 (prompt cuối m1_v4) vào runs/mech1/ (nén gzip, ngoài git).
Không gọi LLM. Chạy từ gốc repo: python scripts/organize/organize_runs.py [valid|test_clean|tune]. Ghi đè.

Mỗi runs/mech1/<tập>/<hệ>/ chứa (nối các phần của tập; id câu không trùng giữa các phần):
  answers / results (đáp án pipeline / agent), predictions (truy xuất), agent_trace, agent_calls, tool_texts,
  llm_calls_answer, judgments, llm_calls_judge (.jsonl.gz) và runs.json (thư mục output/ gốc, số dòng, prompt).
Đường dẫn tuyệt đối của máy tác giả được thay bằng <repo> trong mọi file chép."""
import gzip, json, os, shutil, sys
from pathlib import Path

sys.path[:0] = [f"scripts/{g}" for g in ("m1_temporal","m2_timeline","m3_update","data_prep","organize","common")]
from organize_results import head, SYS, FINAL_PROMPT, prompt_of  # noqa: E402

OUT = Path("runs/mech1")
ROOT = os.getcwd().encode()
ART = ["answers", "results", "agent_trace", "agent_calls", "tool_texts"]


def copy_gz(srcs, dst, dedup_id=False):
    """Nối nhiều file jsonl (bỏ dòng trống), thay đường dẫn tuyệt đối, ghi gzip. Trả số dòng.
    dedup_id: giữ dòng cuối cùng của mỗi `id` (như cách final595.py ghi đè: bản chấm sau thắng)."""
    rows = {}
    order = []
    for s in srcs:
        if not os.path.exists(s):
            continue
        with open(s, "rb") as f:
            for line in f:
                if not line.strip():
                    continue
                line = line.replace(ROOT, b"<repo>").rstrip(b"\n") + b"\n"
                key = json.loads(line)["id"] if dedup_id else len(order)
                if key not in rows:
                    order.append(key)
                rows[key] = line
    if not order:
        return 0
    with gzip.open(dst, "wb", compresslevel=6) as g:
        for k in order:
            g.write(rows[k])
    return len(order)


def export(split, sets, jfiles, retr_of):
    for sy in SYS:
        d = OUT / split / sy
        d.mkdir(parents=True, exist_ok=True)
        parts = [(k, rd, jd) for (s2, k), (rd, jd) in sets.items() if s2 == sy]
        info = {"prompt": FINAL_PROMPT, "parts": []}
        counts = {}
        for name in ART:
            counts[name] = copy_gz([f"{rd}/{name}.jsonl" for _, rd, _ in parts], d / f"{name}.jsonl.gz")
        counts["llm_calls_answer"] = copy_gz([f"{rd}/llm_calls.jsonl" for _, rd, _ in parts], d / "llm_calls_answer.jsonl.gz")
        if sy.startswith("P"):
            retr = [retr_of(rd) for _, rd, _ in parts]
            counts["predictions"] = copy_gz([f"{r}/predictions.jsonl" for r in retr], d / "predictions.jsonl.gz")
        jf = [f for k, _, jd in parts for f in jfiles(sy, k, jd)]
        counts["judgments"] = copy_gz(jf, d / "judgments.jsonl.gz", dedup_id=True)
        counts["llm_calls_judge"] = copy_gz([os.path.dirname(f) + "/llm_calls.jsonl" for f in jf], d / "llm_calls_judge.jsonl.gz")
        for k, rd, jd in parts:
            info["parts"].append(dict(part=k, run=os.path.relpath(rd), judge=os.path.relpath(jd), prompt=prompt_of(rd),
                                      retrieval=os.path.relpath(retr_of(rd)) if sy.startswith("P") else None,
                                      judge_files=[os.path.relpath(f) for f in jfiles(sy, k, jd)]))
        info["rows"] = {k: v for k, v in counts.items() if v}
        json.dump(info, open(d / "runs.json", "w"), indent=1, ensure_ascii=False)
        print(split, sy, info["rows"])


def retr_of(rd):
    return os.path.relpath(json.load(open(f"{rd}/metrics.json"))["run"])


def extras():
    """Kết quả LLM profile câu hỏi, LLM gán mốc cho chunk (ingest), cấu hình và bản chụp prompt/script."""
    meta = {}
    for sp in ["tune", "valid", "test_clean"]:
        d = OUT / sp
        d.mkdir(parents=True, exist_ok=True)
        pr = open(f"local/results/profiler_{sp}.path").read().strip()
        ex = open(f"local/results/extractions_{sp}.path").read().strip()
        meta[sp] = dict(profiler=dict(src=pr, rows=copy_gz([pr], d / "profiler.jsonl.gz"), model="gemini-3.1-flash-lite", prompt="time_extractor v2 (profiler_m1.md)"),
                        ingest=dict(src=ex, rows=copy_gz([ex], d / "ingest_extractions.jsonl.gz"), model="gemini-3.5-flash-lite", prompt="ingestion_time v3"))
    json.dump(meta, open(OUT / "profile_ingest.json", "w"), indent=1, ensure_ascii=False)
    c = OUT / "configs"
    (c / "prompts").mkdir(parents=True, exist_ok=True)
    (c / "scripts").mkdir(exist_ok=True)
    P = Path("src/tam/llm/prompts")
    for f in ["answer_m1.md", "agent_m1.md", "judge_m1.md", "profiler_m1.md", "ingest_m1.md"]:
        shutil.copy(P / f, c / "prompts" / f)
    for f in ["run_rest2.py", "run_valid.py", "run_test.py", "pm_retrieval.py", "final595.py", "final_valid.py", "final_test.py", "final_table.py", "run_replay.py"]:
        if os.path.exists(f"local/scripts/{f}"):
            shutil.copy(f"local/scripts/{f}", c / "scripts" / f)
    for f in ["test_configs.json", "probe_tune_configs_rest.json"]:
        shutil.copy(f"local/results/{f}", c / f)
    shutil.copy("configs/config.dev.yaml", c / "config.dev.yaml")
    print("extras:", {k: (v["profiler"]["rows"], v["ingest"]["rows"]) for k, v in meta.items()})


if __name__ == "__main__":
    which = sys.argv[1:] or ["valid", "test_clean", "tune"]
    if "extras" in which:
        extras()
    if "valid" in which:
        ns = head("local/scripts/final_valid.py", "def load(")
        export("valid", {(sy, k): ns["sets"][(sy, k)] for sy in SYS for k in ns["KS"]}, lambda sy, k, jd: [jd + "/judgments.jsonl"], retr_of)
    if "test_clean" in which:
        ns = head("local/scripts/final_test.py", "def load(")
        export("test_clean", {(sy, k): ns["sets"][(sy, k)] for sy in SYS for k in ns["KS"]}, lambda sy, k, jd: [jd + "/judgments.jsonl"], retr_of)
    if "tune" in which:
        ns = head("local/scripts/final595.py", "def agg(")
        export("tune", ns["sets"], ns["jfiles"], retr_of)
