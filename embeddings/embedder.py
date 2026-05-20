from __future__ import annotations

from typing import Iterable
from config import settings


class Embedder:
    """Embedding wrapper. Supports `bge` (sentence-transformers/BAAI/bge-small-en-v1.5)
    and `gemini` (Google text-embedding-004)."""

    def __init__(self) -> None:
        self.provider = settings.EMBEDDING_PROVIDER.lower()
        self._bge = None
        self._gemini = None
        self._dim: int | None = None

    def _load_bge(self):
        if self._bge is None:
            from sentence_transformers import SentenceTransformer
            self._bge = SentenceTransformer("BAAI/bge-small-en-v1.5")
            self._dim = self._bge.get_sentence_embedding_dimension()
        return self._bge

    def _load_gemini(self):
        if self._gemini is None:
            import google.generativeai as genai
            if not settings.GEMINI_API_KEY:
                raise RuntimeError("GEMINI_API_KEY missing — cannot use gemini embeddings.")
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self._gemini = genai
            self._dim = 768
        return self._gemini

    @property
    def dimension(self) -> int:
        if self._dim is not None:
            return self._dim
        if self.provider == "gemini":
            self._load_gemini()
        else:
            self._load_bge()
        assert self._dim is not None
        return self._dim

    def embed(self, texts: Iterable[str]) -> list[list[float]]:
        texts = list(texts)
        if not texts:
            return []
        if self.provider == "gemini":
            genai = self._load_gemini()
            out: list[list[float]] = []
            for t in texts:
                resp = genai.embed_content(model="models/text-embedding-004", content=t)
                out.append(resp["embedding"])
            return out
        model = self._load_bge()
        vectors = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
        return vectors.tolist()

    def embed_one(self, text: str) -> list[float]:
        return self.embed([text])[0]


_embedder: Embedder | None = None


def get_embedder() -> Embedder:
    global _embedder
    if _embedder is None:
        _embedder = Embedder()
    return _embedder
