import math

from app.config import settings
from app.embeddings import embed_query, embed_texts


def _cos(a, b):
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb) if na and nb else 0.0


def test_embedding_dim_and_determinism():
    vecs = embed_texts(["ransomware attack on a hospital", "ransomware attack on a hospital"])
    assert len(vecs) == 2
    assert len(vecs[0]) == settings.embed_dim
    assert _cos(vecs[0], vecs[1]) > 0.999  # identical text → identical vector


def test_relevant_ranks_above_irrelevant():
    docs = [
        "The claimant's bank account data was exposed in the NordBank breach.",
        "A recipe for traditional apple strudel with cinnamon.",
    ]
    dvecs = embed_texts(docs)
    q = embed_query("Which claimants had their banking data exposed?")
    assert _cos(q, dvecs[0]) > _cos(q, dvecs[1])
