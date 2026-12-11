"""Local text embeddings.

Primary path: fastembed (ONNX, no torch) with a multilingual model — PII never
leaves the process, a deliberate GDPR design choice. If fastembed or the model
is unavailable (offline CI, no cache), fall back to a deterministic hashing
embedder so the app and tests still run. Both paths emit `settings.embed_dim`
vectors so the pgvector column stays consistent.
"""

from __future__ import annotations

import hashlib
import math
import re
import threading

from app.config import settings

_DIM = settings.embed_dim
_lock = threading.Lock()
_model = None
_backend = "uninitialized"


def _load_model():
    global _model, _backend
    if _backend != "uninitialized":
        return
    with _lock:
        if _backend != "uninitialized":
            return
        if settings.embed_fallback:
            _model = None
            _backend = "hash-fallback"
            return
        try:
            from fastembed import TextEmbedding

            _model = TextEmbedding(model_name=settings.embed_model)
            _backend = "fastembed"
        except Exception:  # noqa: BLE001 - any failure → deterministic fallback
            _model = None
            _backend = "hash-fallback"


def backend() -> str:
    _load_model()
    return _backend


def _fit_dim(vec: list[float]) -> list[float]:
    if len(vec) == _DIM:
        return vec
    if len(vec) > _DIM:
        return vec[:_DIM]
    return vec + [0.0] * (_DIM - len(vec))


def _normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0:
        return vec
    return [v / norm for v in vec]


_token_re = re.compile(r"\w+", re.UNICODE)


def _hash_embed(text: str) -> list[float]:
    vec = [0.0] * _DIM
    for tok in _token_re.findall(text.lower()):
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        idx = h % _DIM
        sign = 1.0 if (h >> 8) & 1 else -1.0
        vec[idx] += sign
    return _normalize(vec)


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    _load_model()
    if _backend == "fastembed" and _model is not None:
        out = [_normalize(_fit_dim(list(map(float, e)))) for e in _model.embed(texts)]
        return out
    return [_hash_embed(t) for t in texts]


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]
