"""sentence-transformers: chạy local (GPU nếu có), dùng cho model không có trong fastembed, vd BAAI/bge-m3 (embedding của DyG-RAG)."""
from __future__ import annotations

from typing import Any

from tam.config.logging import get_logger
from tam.embedding.base import DenseEmbedder
from tam.embedding.registry import register_dense

logger = get_logger(__name__)


@register_dense("sentence_transformers")
class SentenceTransformerDense(DenseEmbedder):
    """Dense qua sentence-transformers; vector chuẩn hóa độ dài 1 (cosine), fp16 trên GPU."""

    def __init__(self, model_id: str, cache_dir: str | None = None, batch_size: int = 16, max_seq_length: int = 512) -> None:
        import torch  # import trễ: nặng, test không cần
        from sentence_transformers import SentenceTransformer

        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info("Nạp sentence-transformers dense: %s trên %s", model_id, device)
        self._model = SentenceTransformer(model_id, device=device, cache_folder=cache_dir, model_kwargs={"torch_dtype": torch.float16} if device == "cuda" else {})
        self._model.max_seq_length = max_seq_length
        self._batch = batch_size
        self.dim = int(self._model.get_sentence_embedding_dimension())

    @classmethod
    def from_profile(cls, profile: dict[str, Any]) -> SentenceTransformerDense:
        """Khóa dùng: `model_id`, `cache_dir`, `batch_size`, `max_seq_length` (tùy chọn)."""
        return cls(profile["model_id"], profile.get("cache_dir"), int(profile.get("batch_size", 16)), int(profile.get("max_seq_length", 512)))

    def embed(self, texts: list[str]) -> list[list[float]]:
        return self._model.encode(texts, batch_size=self._batch, normalize_embeddings=True, show_progress_bar=False).tolist()

    def embed_query(self, text: str) -> list[float]:
        return self._model.encode([text], batch_size=1, normalize_embeddings=True, show_progress_bar=False)[0].tolist()
