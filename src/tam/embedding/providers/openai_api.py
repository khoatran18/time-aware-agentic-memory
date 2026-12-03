"""Embedding qua API kiểu OpenAI (`/embeddings`), dùng được cho mọi API kiểu OpenAI (vd `text-embedding-3-small` qua Surplus).
Không chạy được cục bộ (model đóng). Mọi lần gọi qua cache SQLite riêng (khóa = model + văn bản), nên nhúng lại cùng chuỗi không tốn lần gọi.
Một yêu cầu nhận cả mảng `input` (mặc định 256 chuỗi); không có Flex hay Batch cho embedding (chưa kiểm bằng lần gọi thật).

Profile (embedding.profiles.dense.<tên>): `provider: openai_api`, `model_id`, `api_key`, `base_url`, `dim` (bắt buộc: biết trước số chiều để dựng collection),
tùy chọn `batch_size`, `cache_dir` (mặc định data/llm_cache/embed_openai_api), `timeout`."""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from tam.config.logging import get_logger
from tam.embedding.base import DenseEmbedder
from tam.embedding.registry import register_dense
from tam.llm.cache import SqliteCache

logger = get_logger(__name__)


@register_dense("openai_api")
class OpenAIApiDense(DenseEmbedder):
    """Dense qua API OpenAI-tương-thích. Vector do model trả về (đã chuẩn hóa độ dài 1 với họ text-embedding-3)."""

    def __init__(self, model_id: str, api_key: str, base_url: str | None, dim: int, batch_size: int = 256,
                 cache_dir: str | None = None, timeout: float = 60.0, max_retries: int = 5, workers: int = 1) -> None:
        if not api_key:
            raise ValueError("Thiếu api_key cho embedding openai_api (đặt SURPLUS_EMBED_API_KEY trong .env)")
        from openai import OpenAI  # import trễ

        self._client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout, max_retries=0)
        self._model, self._batch, self._retries, self._workers = model_id, batch_size, max_retries, max(1, workers)
        self.dim = dim
        root = Path(cache_dir) if cache_dir else Path("data/llm_cache/embed_openai_api")
        self._cache = SqliteCache(root / "cache.sqlite", threadsafe=True)

    @classmethod
    def from_profile(cls, profile: dict[str, Any]) -> OpenAIApiDense:
        """Khóa dùng: `model_id`, `api_key`, `base_url`, `dim`, `batch_size`, `cache_dir`, `timeout`."""
        return cls(profile["model_id"], profile.get("api_key", ""), profile.get("base_url"), int(profile["dim"]),
                   int(profile.get("batch_size", 256)), profile.get("cache_dir"), float(profile.get("timeout", 60)), workers=int(profile.get("workers", 1)))

    def _call(self, chunk: list[str]) -> list[list[float]]:
        """Một yêu cầu; lỗi tạm thời (429/5xx/mạng) thì chờ 5, 10, 15... giây rồi gọi lại."""
        for attempt in range(1, self._retries + 1):
            try:
                r = self._client.embeddings.create(model=self._model, input=chunk)
                return [d.embedding for d in sorted(r.data, key=lambda d: d.index)]
            except Exception as exc:  # noqa: BLE001
                if attempt == self._retries:
                    raise
                logger.warning("Embedding lỗi (lần %d/%d): %s", attempt, self._retries, str(exc)[:160])
                time.sleep(5 * attempt)
        raise RuntimeError("không tới được")

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Trả vector theo đúng thứ tự `texts`; chuỗi đã có trong cache thì không gọi."""
        keys = [self._cache.key("embedding", self._model, t) for t in texts]
        out: list[list[float] | None] = []
        for k in keys:
            hit = self._cache.get(k)
            out.append(hit["v"] if hit else None)
        todo = [i for i, v in enumerate(out) if v is None]
        groups = [todo[s:s + self._batch] for s in range(0, len(todo), self._batch)]

        def run(idx: list[int]) -> None:
            vecs = self._call([texts[i] for i in idx])
            for i, v in zip(idx, vecs):
                if len(v) != self.dim:
                    raise ValueError(f"Model trả {len(v)} chiều, profile ghi dim={self.dim}")
                out[i] = v
                self._cache.put(keys[i], {"v": v}, meta={"schema": "embedding", "model": self._model, "preview": texts[i][:160]})

        if self._workers == 1 or len(groups) <= 1:
            for g in groups: run(g)
        else:
            with ThreadPoolExecutor(self._workers) as ex:
                for f in [ex.submit(run, g) for g in groups]: f.result()
        return out  # type: ignore[return-value]

    def embed_query(self, text: str) -> list[float]:
        """Câu hỏi và tài liệu cùng một model, không có tiền tố riêng."""
        return self.embed([text])[0]
