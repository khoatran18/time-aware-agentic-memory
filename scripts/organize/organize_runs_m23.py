"""Gom dấu vết các lượt chạy chuẩn của Cơ chế 2 (timeline v9) và Cơ chế 3 (cập nhật) vào runs/mech2, runs/mech3 (gzip, ngoài git).
Không gọi LLM; chạy từ gốc repo: python scripts/organize/organize_runs_m23.py [mech2|mech3]. Ghi đè.
Lượt chuẩn lấy từ docs/eval/11_REPRODUCE_V9_RUNS.md và docs/eval/12 (Cơ chế 2, thinking tắt, prompt v5), và từ
local/m3/<tập>/manifest.tsv + RUN_INFO.md (Cơ chế 3, thinking tắt, DeepSeek flash). Chỉ ghi lại dữ liệu đã sinh; không đồng bộ model."""
import glob, gzip, json, os, shutil, sys
from pathlib import Path

ROOT = os.getcwd().encode()
SKIP = {"run.log"}  # log DEBUG rất lớn; thông tin đã nằm trong llm_calls/run_meta


def copy_dir(src, dst):
    """Chép mọi file (trừ run.log) của một thư mục output/: .jsonl nén gzip, còn lại chép nguyên; thay đường dẫn máy bằng <repo>."""
    Path(dst).mkdir(parents=True, exist_ok=True)
    rows = {}
    for f in sorted(os.listdir(src)):
        p = os.path.join(src, f)
        if not os.path.isfile(p) or f in SKIP:
            continue
        data = open(p, "rb").read().replace(ROOT, b"<repo>")
        if f.endswith(".jsonl"):
            with gzip.open(os.path.join(dst, f + ".gz"), "wb", compresslevel=6) as g:
                g.write(data)
            rows[f] = data.count(b"\n")
        else:
            open(os.path.join(dst, f), "wb").write(data)
    return rows


# --- Cơ chế 2: thinking tắt, prompt v5, DeepSeek flash (OpenCode). Nguồn: docs/eval/11 mục 4-6, docs/eval/12 mục 2-7 ---
M2 = {
    "tune": {  # a, b, g, h trên 600 câu (kho chưa có chunk bù); d, f, f', f'', i, C trên 619 câu (ingest lại)
        "a_dense": "20261115_220403", "b_hybrid": "20261115_221607", "g_agentA": "20261115_221538", "h_agentB": "20261115_220350",
        "d_f_fp_fpp_fixed": "20261117_115607", "i_agentB_graph": "20261117_115405", "C_agentC": "20261120_172436"},
    "valid": {"a_b": "20261117_173120", "d_f_fp_fpp_fixed": "20261117_173237", "g_agentA": "20261117_171410", "h_agentB": "20261117_171410_3", "i_agentB_graph": "20261117_171410_2"},
    "test_clean": {"a_b": "20261117_175918", "d_f_fp_fpp_fixed": "20261117_180117", "g_agentA": "20261117_175808_3", "h_agentB": "20261117_175808_2", "i_agentB_graph": "20261117_175808"},
}


def mech2():
    out = Path("runs/mech2")
    for sp, cfg in M2.items():
        idx = {}
        for name, d in cfg.items():
            idx[name] = dict(output=f"output/{d}", files=copy_dir(f"output/{d}", out / sp / name))
        json.dump(dict(thinking="off", prompt="v5 (agent_v5 / answer v5)", llm="opencode_deepseek_flash (deepseek-v4.1-flash)", runs=idx), open(out / sp / "runs.json", "w"), indent=1, ensure_ascii=False)
        print("mech2", sp, {k: sum(v["files"].values()) for k, v in idx.items()})


# --- Cơ chế 3: nguồn local/m3/<full|valid|test_clean>/manifest.tsv ---
def mech3():
    out = Path("runs/mech3")
    names = {"full": "tune", "valid": "valid", "test_clean": "test_clean"}
    for src, sp in names.items():
        steps = {}
        for l in open(f"local/m3/{src}/manifest.tsv"):
            c = l.rstrip("\n").split("\t")
            if len(c) >= 2 and c[1].startswith("output/"):
                steps[c[0]] = c[1]  # dòng sau thắng (cùng tên bước)
        idx = {}
        for name, d in steps.items():
            if not os.path.isdir(d) or not os.path.exists(f"{d}/results.jsonl"):
                idx[name] = dict(output=d, bo_qua="thiếu thư mục hoặc results.jsonl")
                continue
            idx[name] = dict(output=d, files=copy_dir(d, out / sp / "steps" / name))
        # lượt gọi LLM của cập nhật trạng thái (trích bản cũ, gộp cặp, diff-replace)
        (out / sp / "update_calls").mkdir(parents=True, exist_ok=True)
        calls = {}
        for f in sorted(glob.glob(f"local/m3/llm_calls_*_{sp}_m3_state_full.jsonl")):
            data = open(f, "rb").read().replace(ROOT, b"<repo>")
            with gzip.open(out / sp / "update_calls" / (os.path.basename(f) + ".gz"), "wb") as g:
                g.write(data)
            calls[os.path.basename(f)] = data.count(b"\n")
        for f in [f"local/m3/{src}/manifest.tsv", f"local/m3/{src}/RUN_INFO.md"]:
            if os.path.exists(f):
                shutil.copy(f, out / sp / os.path.basename(f))
        json.dump(dict(thinking="off", llm="opencode_deepseek_flash (deepseek-v4.1-flash)", steps=idx, update_calls=calls), open(out / sp / "runs.json", "w"), indent=1, ensure_ascii=False)
        print("mech3", sp, len(idx), "bước;", len(calls), "file update_calls;", [k for k, v in idx.items() if "bo_qua" in v])
    c = out / "configs"
    c.mkdir(exist_ok=True)
    for f in ["final_mech3.py", "final_mech3_strict.py", "cost_test.py"]:
        if os.path.exists(f"local/m3/{f}"):
            shutil.copy(f"local/m3/{f}", c / f)
    for f in glob.glob("src/tam/llm/prompts/*_m3.md") + glob.glob("src/tam/llm/prompts/*_m2.md"):
        (out.parent / "mech23_prompts").mkdir(exist_ok=True)
        shutil.copy(f, out.parent / "mech23_prompts" / os.path.basename(f))


if __name__ == "__main__":
    w = sys.argv[1:] or ["mech2", "mech3"]
    if "mech2" in w:
        mech2()
    if "mech3" in w:
        mech3()
