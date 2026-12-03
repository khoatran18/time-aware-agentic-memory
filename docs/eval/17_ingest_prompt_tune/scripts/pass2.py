"""Bước LLM thứ hai: với mỗi dãy chunk liền nhau cùng tiêu đề (Title | Section), hỏi LLM `end` của giai đoạn mà mỗi chunk thuộc về. Chỉ KÉO DÀI `end`, không đổi `start`.
Dùng: set -a; source local/tune_ingest/.env.sh; set +a; python docs/eval/17_ingest_prompt_tune/scripts/pass2.py <extractions.jsonl vào> <extractions.jsonl ra>
Cache riêng data/llm_cache/pass2_<tag>; thinking tắt (profile surplus_gpt_4o_mini)."""
import json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from pydantic import BaseModel, Field
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "src"))
from tam.config.loader import load_config
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.llm.structured import invoke_structured
PROMPT = """You are checking how long the situation described by each chunk lasted. The chunks below are consecutive chunks of ONE document that share the same heading (`{heading}`). For each chunk you also get the `start` and `end` that a first pass assigned to it, using only that chunk and a few neighbours.

Task: for EACH chunk decide whether it describes a part of a longer episode (one stint at a club, one job or office, one marriage, one stay in a place) that goes on in the LATER chunks below and whose end is stated somewhere in these chunks. If so, give `episode_end`: the date the whole episode ended, copied from the text ("left in 2010", "until June 2014", "end of the 2009-10 season" -> 2010). Otherwise give null.

Rules:
- `episode_end` is either a date written in the chunk texts below, or the `end` that the first pass already gave to a LATER chunk of the same episode (for example a later chunk is the one that says the season or the stint ended). Write it as YYYY or YYYY-MM or YYYY-MM-DD. Never invent a date and never use a date from your own knowledge.
- Give a date only when the chunk and a later chunk are about the SAME episode. Separate posts, separate seasons told as unrelated events, separate awards are NOT one episode, even under one heading: a shared heading alone is not enough. Answer null for them.
- A single event inside an episode (an injury, a transfer fee, a match) does not end the episode: the later chunks show whether it went on.
- If nothing says when the episode ended, answer null. Do not guess.
- `reason` is ONE short sentence quoting the words that show the chunk and a later chunk are the same episode and when it ended, or saying why you answer null.

Chunks:
{chunks}

Reply as JSON: {{"items": [{{"index": 0, "reason": "...", "episode_end": "2010" or null}}, ...]}} with one item per chunk, in order."""
class Item(BaseModel):
    index: int
    reason: str = Field(description="One short sentence.")
    episode_end: str | None = None
class Pass2Result(BaseModel):
    items: list[Item]
def head(t): return t.split("\n", 1)[0].strip()
def main(src, dst, tag="gpt_q9v2", workers=15):
    rows = [json.loads(l) for l in open(src)]
    runs, i = [], 0
    while i < len(rows):
        j = i; h = head(rows[i]["text"])
        while "|" in h and j + 1 < len(rows) and head(rows[j + 1]["text"]) == h and rows[j + 1]["chunk_id"].rsplit("#", 1)[0] == rows[i]["chunk_id"].rsplit("#", 1)[0]: j += 1
        if j > i: runs.append((i, j))
        i = j + 1
    llm = get_llm(load_config(), "surplus_gpt_4o_mini")
    cache = SqliteCache(ROOT / f"data/llm_cache/pass2_{tag}/cache.sqlite", threadsafe=True)
    chain = llm.with_structured_output(Pass2Result)
    def ask(rg):
        a, b = rg; rr = rows[a:b + 1]
        body = "\n".join(f"[{k}] (start {r['start'] and r['start'][:10]}, end {r['end'] and r['end'][:10]}, {r['end_status']}) {r['text'].split(chr(10), 1)[-1][:900]}" for k, r in enumerate(rr))
        return rg, invoke_structured(llm, chain, Pass2Result, [("human", PROMPT.format(heading=head(rr[0]["text"]), chunks=body))], cache=cache)
    t0 = time.time(); out = list(rows); n_calls = n_changed = 0
    with ThreadPoolExecutor(workers) as ex:
        for (a, b), res in ex.map(ask, runs):
            n_calls += 1
            if res is None: continue
            blob = " ".join(r["text"] for r in rows[a:b + 1])
            for it in res.items:
                if not (0 <= it.index <= b - a) or not it.episode_end: continue
                m = re.fullmatch(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", it.episode_end.strip())
                if not m or (m.group(1) not in blob and not any(x["end"] and x["end"][:4] == m.group(1) for x in rows[a:b + 1])): continue
                r = dict(rows[a + it.index]); 
                if r["end_status"] == "ongoing" or not r["start"]: continue
                new = f"{m.group(1)}-{m.group(2) or '12'}-{m.group(3) or '28'}T00:00:00+00:00"
                if new[:7] <= (r["end"] or r["start"])[:7] and r["end_status"] == "known": continue
                if new[:4] < r["start"][:4]: continue
                r["end"] = new; r["end_status"] = "known"; r["pass2"] = it.reason; out[a + it.index] = r; n_changed += 1
    with open(dst, "w") as f:
        for r in out: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{src}: {len(runs)} dãy, {n_calls} lần gọi, {n_changed} chunk đổi `end`, {time.time()-t0:.0f}s")
if __name__ == "__main__": main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "gpt_q9v2")
