"""Nạp một bộ trang vào Qdrant bằng prompt `extra` (GPT-4o-mini qua Surplus), cho bộ so sánh DyG-RAG (docs/eval/17 mục 36).
Khác `scripts/m1_temporal/ingest.py`: dùng profile LLM chỉ định (mặc định `surplus_gpt_4o_mini`, thinking mặc định của model), cache riêng `data/llm_cache/<--cache>`,
giữ chunk không mốc, không đụng M1. Embedding mặc định bge_m3 (như DyG-RAG). Cách chạy: (1) 8 tiến trình `--shard i/8 --dry-run` để điền cache LLM song song; (2) một tiến trình `--shard all/8 --collection tam_chunks_extra_c80_m3 --recreate` đọc cache và embed/nạp Qdrant
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from tam.config.loader import load_config
from tam.config.logging import get_logger, get_run_dir, setup_logging
from tam.embedding.factory import get_embedder_named
from tam.ingestion.loaders.timeqa import load_pages
from tam.ingestion.pipeline import IngestionPipeline, VectorSink
from tam.ingestion.time_extraction import TimeExtractor
from tam.llm.cache import SqliteCache
from tam.llm.factory import get_llm
from tam.stores.vector.qdrant_store import QdrantStore, collection_for


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--subset", required=True); ap.add_argument("--collection", required=True)
    ap.add_argument("--profile", default="surplus_gpt_4o_mini"); ap.add_argument("--cache", default="ingest_extra_c80")
    ap.add_argument("--embed", default="bge_m3", help="profile dense (embedding.profiles.dense)"); ap.add_argument("--dry-run", action="store_true", help="chỉ gọi LLM (điền cache), không embed, không ghi Qdrant"); ap.add_argument("--recreate", action="store_true"); ap.add_argument("--shard", default="0/1", help="i/n: chỉ nạp các trang thứ i, i+n, ... (n tiến trình song song, mỗi cái cache riêng); \"all/n\": một tiến trình chạy lần lượt cả n shard (đọc cache của từng shard, dùng sau --dry-run)"); ap.add_argument("--limit-pages", type=int, default=None)
    a = ap.parse_args()
    cfg = load_config(); setup_logging(cfg); log = get_logger("ingest_extra")
    all_pages = json.loads((ROOT / "dataset/eval" / f"{a.subset}_subset.json").read_text())["page_ids"][: a.limit_pages]
    who, sn = a.shard.split("/"); sn = int(sn); shards = list(range(sn)) if who == "all" else [int(who)]
    store = sinks = None
    if not a.dry_run:
        store = QdrantStore.from_config(cfg, get_embedder_named(cfg, a.embed), collection_for(cfg, a.subset, a.collection)); store.ensure_collection(recreate=a.recreate)
        sinks = [VectorSink(store)]
    llm = get_llm(cfg, a.profile); out = get_run_dir() / "extractions.jsonl"; totals = {}
    with open(out, "w", encoding="utf-8") as f:
        for si in shards:
            docs = load_pages(ROOT / "dataset/full_dataset/pages.jsonl", all_pages[si::sn])
            cache = SqliteCache(ROOT / "data/llm_cache" / (a.cache + (f"_s{si}" if who != "all" and sn > 1 else "")) / "cache.sqlite", threadsafe=True)  # cache cố định data/llm_cache/<--cache>; chỉ chạy song song i/n mới dùng thư mục shard tạm, gộp về cache chính sau đó
            ext = TimeExtractor(llm, cache=cache, prompt_version="extra")
            def record(rc, res):
                f.write(json.dumps({"chunk_id": rc.chunk_id, "start": res.span.start.isoformat() if res.span else None,
                                    "end": res.span.end.isoformat() if res.span and res.span.end else None, "ongoing": res.ongoing,
                                    "end_status": res.end_status if res.span else None, "skipped": res.reason, "text": rc.text[:300],
                                    "prompt_version": ext.prompt_version}, ensure_ascii=False) + "\n"); f.flush()
            stats = IngestionPipeline(ext, sinks or [], on_result=record, keep_undated=True).run(docs)
            for k, v in stats.to_dict().items(): totals[k] = totals.get(k, 0) + v
            print(f"shard {si}: cache {cache.hits} trúng, {cache.misses} gọi LLM", flush=True)
    log.info("Kết quả: %s", totals); print(f"{totals}\nChi tiết: {out}")


if __name__ == "__main__":
    main()
