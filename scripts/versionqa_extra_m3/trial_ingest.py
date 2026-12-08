"""Thử hai prompt ingest của M3 mới trên mẫu nhỏ (không ghi graph, chỉ ghi kết quả để đọc tay):
  --kind docs       update_extra_m3: mỗi mẫu là một cặp phiên bản liên tiếp của một document docs; LLM nhận các section đổi/mới/mất, trả keep|modify|remove|add.
  --kind changelog  changelog_extra_m3: mỗi mẫu là một file changelog; LLM nhận các dòng đánh số, trả các mục thay đổi (khoảng dòng, op, note); mã cắt text nguyên văn từ khoảng dòng.
Mẫu: --n document (docs) hoặc file (changelog) chọn đều theo seed, bỏ mẫu quá --max-tok (bản thử chưa chia lô). Profile surplus_gpt_5_4_mini (reasoning_effort none = thinking tắt), 10 luồng,
cache `data/llm_cache/surplus_gpt54mini_<kind>_m3/`. Đầu vào: local/versionqa/registry.json (build_registry.py). Ghi local/versionqa/trial_<kind>.jsonl.
    python scripts/versionqa_extra_m3/trial_ingest.py --kind docs --dry-run
    python scripts/versionqa_extra_m3/trial_ingest.py --kind changelog --n 20"""
import argparse, difflib, json, random, re, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(Path(__file__).parent))
from typing import Literal
from pydantic import BaseModel
import sections as S
from tam.config.loader import load_config
from tam.config.logging import query_context, setup_logging
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.prompt_files import prompt_path
from tam.llm.structured import invoke_structured

CORPUS = ROOT / "dataset/external/versionqa/software/corpus"


class Decision(BaseModel):
    action: Literal["keep", "modify", "remove", "add"]
    old_id: str | None = None
    new_id: str | None = None
    note: str = ""


class DocsOut(BaseModel):
    decisions: list[Decision]


class Change(BaseModel):
    first_line: int
    last_line: int
    op: Literal["add", "modify", "remove"]
    note: str = ""
    identifiers: list[str] = []   # mã định danh LLM đọc từ mục (CVE, Bug #, PR...), chép nguyên văn; mã ghép vào note nếu note chưa có


def note_with_ids(note: str, ids: list[str]) -> str:
    """Ghép mã định danh LLM liệt kê mà note chưa nhắc (không có luật mẫu: mã do LLM đọc ra)."""
    low = note.lower(); miss = [i.strip() for i in ids if i and i.strip() and i.strip().lower() not in low]
    return note.strip() + (f" ({', '.join(dict.fromkeys(miss))})" if miss else "")


class ChangeOut(BaseModel):
    changes: list[Change]


def head(k: str) -> str: return k.split(" > ")[-1][:90]


MAX_SECTIONS = 8       # mỗi lô: tối đa 8 cặp, hoặc tối đa 8 section chỉ-mới (kèm các section chỉ-cũ gần nhất theo vị trí trong file)
MAX_BATCH_TOK = 1000   # tổng token section MỚI trong một lô; section mới dài hơn ngưỡng này thì đi một mình
DIFF_MIN_TOK = 0       # v6: MỌI cặp gửi diff (cũ -> mới) kèm note của node cũ, không gửi hai bản đầy đủ (đặt 1000 để về cách cũ: cặp ngắn gửi cả hai bản)
CONTEXT_LINES = 3


def _human(doc, v_old, v_new, pairs, olds, news):
    O, N, lines = {}, {}, [f"DOCUMENT: {doc}", f"OLD VERSION: {v_old['version']}   NEW VERSION: {v_new['version']}", ""]
    if pairs:
        lines.append("### PAIRS (same heading, text differs)")
        for i, (o, n) in enumerate(pairs, 1):
            O[f"O{i}"] = o; N[f"N{i}"] = n
            if n["n_tok"] > DIFF_MIN_TOK:
                d = "\n".join(difflib.unified_diff(o["text"].splitlines(), n["text"].splitlines(), lineterm="", n=CONTEXT_LINES))
                d = "\n".join(l for l in d.splitlines() if not l.startswith(("---", "+++")))
                lines += [f"[O{i} <-> N{i}] heading: {head(n['key'])}   (shown as DIFF; full texts not included)", "OLD NOTE: " + ((o.get("note") or "").strip() or "(none)"), "DIFF:", d, ""]
            else: lines += [f"[O{i} <-> N{i}] heading: {head(n['key'])}", "OLD:", o["text"], "NEW:", n["text"], ""]
    k = len(pairs)
    if olds:
        lines.append("### UNPAIRED OLD (heading not in NEW)")
        for j, o in enumerate(olds, k + 1): O[f"O{j}"] = o; lines += [f"[O{j}] heading: {head(o['key'])}", "OLD NOTE: " + ((o.get("note") or "").strip() or "(none)"), ""]   # node cũ không đem text vào
    if news:
        lines.append("### UNPAIRED NEW (heading not in OLD)")
        for j, n in enumerate(news, k + 1): N[f"N{j}"] = n; lines += [f"[N{j}] heading: {head(n['key'])}", n["text"], ""]
    human = "\n".join(lines)
    return dict(O=O, N=N, human=human, n_tok=S.tok(human), n_pairs=k, n_old_only=len(olds), n_new_only=len(news))


def _chunks(items, limit_n=MAX_SECTIONS, limit_tok=MAX_BATCH_TOK, size=lambda x: 0):
    """Lô ≤ limit_n phần tử và tổng size ≤ limit_tok; phần tử có size > limit_tok đi một mình."""
    out, cur, t = [], [], 0
    for x in items:
        if size(x) > limit_tok:
            if cur: out.append(cur); cur, t = [], 0
            out.append([x]); continue
        if cur and (len(cur) >= limit_n or t + size(x) > limit_tok): out.append(cur); cur, t = [], 0
        cur.append(x); t += size(x)
    return out + ([cur] if cur else [])


def docs_task(doc: str, v_old: dict, v_new: dict) -> list[dict]:
    """Một cặp phiên bản -> các lô gọi LLM. Cặp cùng tiêu đề chia lô ≤ 8; section chỉ-mới chia lô ≤ 8 theo thứ tự trong file; mỗi section chỉ-cũ vào lô chỉ-mới có vị trí gần nhất (tỉ lệ vị trí trong file)."""
    old = S.units((CORPUS / v_old["file"]).read_text(errors="ignore")); new = S.units((CORPUS / v_new["file"]).read_text(errors="ignore"))
    return tasks_from_units(doc, v_old, v_new, old, new)


def tasks_from_units(doc: str, v_old: dict, v_new: dict, old: list[dict], new: list[dict]) -> list[dict]:
    """Như docs_task nhưng nhận sẵn hai danh sách unit (bên cũ có thể là các node đang hiệu lực thay cho file phiên bản liền trước)."""
    al = S.align(old, new)
    if not (al["changed"] or al["new_only"] or al["old_only"]): return []
    sz = lambda u: u["n_tok"] * 2 if isinstance(u, tuple) is False else (u[0]["n_tok"] + u[1]["n_tok"])
    batches = [dict(pairs=c, olds=[], news=[]) for c in _chunks(al["changed"], size=lambda pr: pr[1]["n_tok"])]
    pos_new = {u["id"]: i / max(1, len(new)) for i, u in enumerate(new)}; pos_old = {u["id"]: i / max(1, len(old)) for i, u in enumerate(old)}
    news_b = [dict(pairs=[], olds=[], news=c) for c in _chunks(al["new_only"], size=lambda u: u["n_tok"])]
    for o in al["old_only"]:
        if news_b:
            tgt = min(news_b, key=lambda b: abs(sum(pos_new[u["id"]] for u in b["news"]) / len(b["news"]) - pos_old[o["id"]]))
            tgt["olds"].append(o)
        else: batches.append(dict(pairs=[], olds=[o], news=[]))
    tasks = []
    for b in batches + news_b:
        while len(b["olds"]) > MAX_SECTIONS:   # lô chỉ-mới nhận quá nhiều chỉ-cũ: tách phần dư sang lô chỉ-cũ riêng
            tasks.append(_human(doc, v_old, v_new, [], b["olds"][:MAX_SECTIONS], [])); b["olds"] = b["olds"][MAX_SECTIONS:]
        tasks.append(_human(doc, v_old, v_new, b["pairs"], b["olds"], b["news"]))
    for i, t in enumerate(tasks): t.update(doc=doc, old=v_old["version"], new=v_new["version"], n_same=len(al["same"]), batch=f"{i + 1}/{len(tasks)}")
    return tasks


def check_docs(t: dict, out: DocsOut) -> list[str]:
    errs, seen_o, seen_n = [], Counter(), Counter(); npair = t["n_pairs"]
    for d in out.decisions:
        if d.old_id: seen_o[d.old_id] += 1
        if d.new_id: seen_n[d.new_id] += 1
        if d.old_id and d.old_id not in t["O"]: errs.append(f"old_id lạ {d.old_id}")
        if d.new_id and d.new_id not in t["N"]: errs.append(f"new_id lạ {d.new_id}")
        need = dict(keep=(1, 1), modify=(1, 1), remove=(1, 0), add=(0, 1))[d.action]
        if (bool(d.old_id), bool(d.new_id)) != tuple(map(bool, need)): errs.append(f"{d.action} sai id: {d.old_id},{d.new_id}")
        if d.action in ("remove", "add") and d.old_id and d.old_id[1:].isdigit() and int(d.old_id[1:]) <= npair: errs.append(f"{d.action} trên cặp {d.old_id}")
        if d.action in ("modify", "remove") and not d.note.strip(): errs.append(f"{d.action} thiếu note")
    errs += [f"{i} thiếu/trùng ({seen_o[i]})" for i in t["O"] if seen_o[i] != 1] + [f"{i} thiếu/trùng ({seen_n[i]})" for i in t["N"] if seen_n[i] != 1]
    return errs


def repair_docs(t: dict, out: DocsOut) -> DocsOut:
    """Sau khi thử lại vẫn vi phạm: bỏ quyết định có id lạ hoặc sai dạng, bỏ id trùng (giữ lần đầu), id thiếu thì remove (cũ) / add (mới) ghi note 'unresolved'. Đánh dấu để đếm."""
    seen_o, seen_n, keep = set(), set(), []
    for d in out.decisions:
        need = dict(keep=(1, 1), modify=(1, 1), remove=(1, 0), add=(0, 1))[d.action]
        if (bool(d.old_id), bool(d.new_id)) != tuple(map(bool, need)): continue
        if (d.old_id and (d.old_id not in t["O"] or d.old_id in seen_o)) or (d.new_id and (d.new_id not in t["N"] or d.new_id in seen_n)): continue
        if d.action in ("remove", "add") and d.old_id and d.old_id[1:].isdigit() and int(d.old_id[1:]) <= t["n_pairs"]: continue
        if d.old_id: seen_o.add(d.old_id)
        if d.new_id: seen_n.add(d.new_id)
        keep.append(d)
    keep += [Decision(action="remove", old_id=i, note="unresolved") for i in t["O"] if i not in seen_o and not (i[1:].isdigit() and int(i[1:]) <= t["n_pairs"])]
    keep += [Decision(action="add", new_id=i) for i in t["N"] if i not in seen_n and not (i[1:].isdigit() and int(i[1:]) <= t["n_pairs"])]
    keep += [Decision(action="modify", old_id=f"O{k}", new_id=f"N{k}", note="unresolved") for k in range(1, t["n_pairs"] + 1) if f"O{k}" not in seen_o and f"N{k}" not in seen_n]
    return DocsOut(decisions=keep)


def run_docs(t, out: DocsOut) -> dict:
    rows = []
    for d in out.decisions:
        o = t["O"].get(d.old_id or ""); n = t["N"].get(d.new_id or ""); u = (n or o)
        diff = ""
        if d.action in ("modify", "keep") and o and n:
            diff = "\n".join(l for l in difflib.unified_diff(o["text"].splitlines(), n["text"].splitlines(), lineterm="", n=0) if not l.startswith(("---", "+++", "@@")))[:700]
        rows.append(dict(action=d.action, heading=head(u["key"]) if u else "", note=d.note, tok=u["n_tok"] if u else 0, diff=diff))
    return dict(decisions=rows)


def pick_docs(reg: dict, n: int, seed: int, max_tok: int, same_as: str | None = None):
    if same_as:   # dùng đúng các cặp phiên bản của một lần thử trước (để so công bằng); không áp --max-tok
        want = {(r["document"], r["old"], r["new"]): (r["category"], r["file"]) for r in map(json.loads, (ROOT / same_as).read_text().splitlines())}; tasks = []
        for c, ds in reg.items():
            for d, v in ds.items():
                vs = v["versions"]
                for i in range(1, len(vs)):
                    if (d, vs[i - 1]["version"], vs[i]["version"]) in want:
                        for t in docs_task(d, vs[i - 1], vs[i]): t.update(category=c, file=vs[i]["file"]); tasks.append(t)
        return tasks
    docs = [(c, d, v) for c, ds in reg.items() for d, v in ds.items() if v["doc_type"] == "documentation"]
    rnd = random.Random(seed); rnd.shuffle(docs); tasks, nd = [], 0
    for c, d, v in docs:
        vs = v["versions"]; idx = list(range(1, len(vs))); rnd.shuffle(idx)
        for i in idx:
            ts = docs_task(d, vs[i - 1], vs[i])
            if ts and sum(t["n_tok"] for t in ts) <= max_tok:
                for t in ts: t.update(category=c, file=vs[i]["file"])
                tasks += ts; nd += 1; break
        if nd == n: break
    return tasks


def heading_paths(lines: list[str]) -> list[str]:
    """Đường dẫn tiêu đề (markdown, ngoài khối code) đang hiệu lực tại từng dòng; mã đính vào mỗi mục changelog vì text cắt theo khoảng dòng không mang tiêu đề đứng trước."""
    out, path, fence = [], [], False
    for l in lines:
        if l.lstrip().startswith("```"): fence = not fence
        m = None if fence else S.H.match(l)
        if m: path = path[: len(m[1]) - 1] + [S.clean_heading(m[2])]
        out.append(" > ".join(path))
    return out


def changelog_task(c: str, d: str, v: dict) -> dict:
    lines = S.strip_header((CORPUS / v["file"]).read_text(errors="ignore")).splitlines()
    numbered = "\n".join(f"[L{i + 1}] {l}" for i, l in enumerate(lines) if l.strip())
    human = f"DOCUMENT: {d}\nRELEASE VERSION: {v['version']}\n\n{numbered}"
    return dict(category=c, doc=d, version=v["version"], file=v["file"], lines=lines, heads=heading_paths(lines), human=human, n_tok=S.tok(human))


def pick_changelog(reg: dict, n: int, seed: int, max_tok: int):
    rnd = random.Random(seed); per = max(1, n // 10); tasks = []
    for c, ds in sorted(reg.items()):
        for d, v in sorted(ds.items()):
            if v["doc_type"] != "changelog": continue
            vs = v["versions"][:]; rnd.shuffle(vs); got = 0
            for x in vs:
                t = changelog_task(c, d, x)
                if t["n_tok"] <= max_tok: tasks.append(t); got += 1
                if got == per: break
    return tasks


def check_changelog(t: dict, out: ChangeOut) -> list[str]:
    n = len(t["lines"]); return [f"entry {c.first_line}-{c.last_line}: " + ("outside the file" if not (1 <= c.first_line <= c.last_line <= n) else f"covers {c.last_line - c.first_line + 1} lines, the limit is 30; split it into one entry per bullet") for c in out.changes if not (1 <= c.first_line <= c.last_line <= n) or c.last_line - c.first_line + 1 > 30]


def run_changelog(t, out: ChangeOut) -> dict:
    lines = t["lines"]; rows, errs, covered = [], [], set()
    for ch in out.changes:
        a, b = ch.first_line, ch.last_line
        if a > b: a, b = b, a
        a, b = max(a, 1), min(b, len(lines))
        if a > b: errs.append(f"khoảng dòng ngoài file {ch.first_line}-{ch.last_line}"); continue
        if (a, b) != (ch.first_line, ch.last_line): errs.append(f"kẹp {ch.first_line}-{ch.last_line} -> {a}-{b}")
        text = "\n".join(l for l in lines[a - 1: b] if l.strip()); covered.update(range(a, b + 1))
        rows.append(dict(op=ch.op, lines=[a, b], section=t["heads"][a - 1], note=note_with_ids(ch.note, ch.identifiers), text=text, tok=S.tok(text), long=b - a + 1 > 30))   # một node = cả khoảng; chunk chỉ để nhúng (embed_chunks)
    bullets = [i + 1 for i, l in enumerate(lines) if re.match(r"\s*([-*+]|\d+[.)])\s", l)]
    return dict(changes=rows, errors=errs, bullets=len(bullets), bullets_covered=sum(1 for i in bullets if i in covered))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--kind", choices=["docs", "changelog"], required=True); ap.add_argument("--n", type=int, default=20); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-tok", type=int, default=15000); ap.add_argument("--workers", type=int, default=10); ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--profile", default="surplus_gpt_5_4_mini"); ap.add_argument("--registry", default="local/versionqa/registry.json"); ap.add_argument("--prompt"); ap.add_argument("--cache"); ap.add_argument("--same-as"); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    reg = json.loads((ROOT / a.registry).read_text()); kind = a.kind
    a.prompt = a.prompt or ("update_extra_m3" if kind == "docs" else "changelog_extra_m3"); a.cache = a.cache or f"surplus_gpt54mini_{'update_docs' if kind == 'docs' else 'changelog'}_m3"
    tasks = pick_docs(reg, a.n, a.seed, a.max_tok, a.same_as) if kind == "docs" else pick_changelog(reg, a.n, a.seed, a.max_tok)
    system = prompt_path(a.prompt).read_text(encoding="utf-8")
    print(f"{kind}: {len(tasks)} mẫu | token vào (không tính prompt hệ thống) {sum(t['n_tok'] for t in tasks):,} | median {sorted(t['n_tok'] for t in tasks)[len(tasks) // 2]:,} max {max(t['n_tok'] for t in tasks):,} | profile {a.profile} (thinking tắt) | cache {a.cache}")
    for t in tasks[:40]: print("  ", t["doc"], t.get("old", ""), t.get("new", t.get("version")), t["n_tok"], "tok", f"lô {t['batch']} cặp {t['n_pairs']} chỉ-cũ {t['n_old_only']} chỉ-mới {t['n_new_only']} giống {t['n_same']}" if kind == "docs" else "")
    if a.dry_run: sys.exit(0)
    cfg = load_config(); run_dir = setup_logging(cfg); llm = get_llm(cfg, a.profile); schema = DocsOut if kind == "docs" else ChangeOut; chain = llm.with_structured_output(schema)
    cache = SqliteCache(ROOT / "data/llm_cache" / a.cache / "cache.sqlite", threadsafe=True)
    def call(t):
        err = ""
        for n in range(a.retries + 1):
            with query_context(f"{kind}-{t['doc']}-{t.get('new', t.get('version'))}-{t.get('batch', '')}"):
                try:
                    r = invoke_structured(llm, chain, schema, [("system", system), ("human", t["human"])], cache=cache)
                    if r is not None and kind == "docs" and (errs := check_docs(t, r)):   # vi phạm ràng buộc: thử lại MỘT lần kèm danh sách lỗi
                        t["retried"] = True; r2 = invoke_structured(llm, chain, schema, [("system", system), ("human", t["human"] + "\n\nYOUR PREVIOUS ANSWER WAS INVALID: " + "; ".join(errs[:6]) + ". Return the full corrected answer.")], cache=cache)
                        r = r2 if r2 is not None else r
                    if r is not None and kind == "changelog" and (errs := check_changelog(t, r)):
                        t["retried"] = True; r2 = invoke_structured(llm, chain, schema, [("system", system), ("human", t["human"] + "\n\nYOUR PREVIOUS ANSWER WAS INVALID: " + "; ".join(errs[:6]) + ". Return the full corrected answer.")], cache=cache)
                        r = r2 if r2 is not None else r
                    if r is not None: return r
                    err = "định dạng"
                except Exception as e: err = repr(e)[:120]
            time.sleep(10 * (n + 1))
        return err
    with ThreadPoolExecutor(a.workers) as ex: res = list(ex.map(call, tasks))
    rows, bad = [], 0
    for t, r in zip(tasks, res):
        base = dict(category=t["category"], document=t["doc"], file=t["file"], n_tok=t["n_tok"], **({"batch": t["batch"]} if kind == "docs" else {}))
        if isinstance(r, str): bad += 1; rows.append(dict(base, error=r)); continue
        if kind == "docs":
            viol = check_docs(t, r); rep = False
            if viol: r = repair_docs(t, r); rep = True
            rows.append(dict(base, old=t["old"], new=t["new"], retried=t.get("retried", False), violations_before_repair=viol, repaired=rep, violations=check_docs(t, r), **run_docs(t, r)))
        else: rows.append(dict(base, version=t["version"], retried=t.get("retried", False), **run_changelog(t, r)))
    out = ROOT / f"local/versionqa/trial_{kind}.jsonl"; out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    print(f"gọi xong: {len(rows) - bad}/{len(rows)} mẫu, lỗi {bad} | log {run_dir} | kết quả {out}")
    if kind == "docs":
        c = Counter(d["action"] for r in rows for d in r.get("decisions", [])); print("hành động:", dict(c), "| mẫu phải thử lại:", sum(1 for r in rows if r.get("retried")), "| phải sửa bằng mã sau thử lại:", sum(1 for r in rows if r.get("repaired")), "| còn vi phạm sau sửa:", sum(1 for r in rows if r.get("violations")))
    else:
        c = Counter(x["op"] for r in rows for x in r.get("changes", [])); print("op:", dict(c), "| file phải thử lại:", sum(1 for r in rows if r.get("retried")), "| mục phải kẹp vào file:", sum(len(r.get("errors", [])) for r in rows), "| mục dài > 30 dòng (vẫn một node):", sum(1 for r in rows for x in r.get("changes", []) if x.get("long")), "| gạch đầu dòng được phủ:", sum(r.get("bullets_covered", 0) for r in rows), "/", sum(r.get("bullets", 0) for r in rows))
