"""Hybrid retrieval over law articles: BM25 keywords + embeddings, merged by reciprocal rank fusion."""
import json
import re
from pathlib import Path

import numpy as np
import snowballstemmer
from rank_bm25 import BM25Okapi

DATA = Path(__file__).resolve().parent.parent / "data"
# Static embeddings: numpy only (no onnxruntime), so it runs on any Python and on Streamlit Cloud.
EMBED_MODEL = "minishlab/potion-retrieval-32M"
STOP = set("a an the of to in on for and or is are be by with as at from that this it its any his her their shall may".split())


_stemmer = snowballstemmer.stemmer("english")  # so "probation"/"probationary" and "worker"/"workers" match


def tokenize(text: str) -> list[str]:
    words = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]
    # Snowball keeps "-ary" ("probationary" becomes "probationari"); strip it so it meets "probation".
    words = [w[:-3] if w.endswith("ary") and len(w) > 8 else w for w in words]
    return _stemmer.stemWords(words)


def load_articles(path: Path = DATA / "articles.json") -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def article_text(a: dict) -> str:
    """What gets indexed: source, article number, title and body."""
    return f"{a['source_name']} Article {a['number']}: {a['title']}\n{a['text']}"


_embedder = None


def get_embedder():
    global _embedder
    if _embedder is None:
        from model2vec import StaticModel

        _embedder = StaticModel.from_pretrained(EMBED_MODEL)
    return _embedder


def embed(texts: list[str]) -> np.ndarray:
    vecs = np.asarray(get_embedder().encode(texts), dtype=np.float32)
    return vecs / np.linalg.norm(vecs, axis=1, keepdims=True)


class Retriever:
    def __init__(self, articles: list[dict], vectors: np.ndarray | None = None, query_embed=None):
        self.articles = articles
        self.bm25 = BM25Okapi([tokenize(article_text(a)) for a in articles])
        self.vectors = vectors
        self.query_embed = query_embed or (lambda q: embed([q])[0])

    @classmethod
    def load(cls, use_vectors: bool = True) -> "Retriever":
        arts = load_articles()
        vec_path = DATA / "vectors.npy"
        vectors = np.load(vec_path) if use_vectors and vec_path.exists() else None
        return cls(arts, vectors)

    def bm25_ranking(self, question: str) -> list[int]:
        scores = self.bm25.get_scores(tokenize(question))
        return [int(i) for i in np.argsort(-scores)]

    def vector_ranking(self, question: str) -> list[int]:
        sims = self.vectors @ self.query_embed(question)
        return [int(i) for i in np.argsort(-sims)]

    def rankings(self, query: str, mode: str) -> list[list[int]]:
        if mode == "bm25" or self.vectors is None:
            return [self.bm25_ranking(query)]
        if mode == "vector":
            return [self.vector_ranking(query)]
        return [self.bm25_ranking(query), self.vector_ranking(query)]

    def search(self, question: str, k: int = 5, mode: str = "hybrid", extra_queries: list[str] | None = None) -> list[dict]:
        """mode: 'hybrid', 'bm25' or 'vector'. extra_queries (e.g. a rewrite in the law's terms) are
        searched too, and every ranking is merged by reciprocal rank fusion. Returns the top k with 'rank'."""
        rankings = []
        for query in [question, *(extra_queries or [])]:
            rankings += self.rankings(query, mode)
        if len(rankings) == 1:
            order = rankings[0]
        else:
            fused: dict[int, float] = {}
            for ranking in rankings:
                for r, i in enumerate(ranking[:50]):
                    fused[i] = fused.get(i, 0.0) + 1.0 / (60 + r)
            order = sorted(fused, key=fused.get, reverse=True)
        return [{**self.articles[i], "rank": r + 1} for r, i in enumerate(order[:k])]
