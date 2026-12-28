"""Local multilingual semantic indexing using BGE-M3 embeddings."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Protocol

MODEL_ID = "BAAI/bge-m3"


class Encoder(Protocol):
    def encode(self, texts: list[str]) -> list[list[float]]: ...


class BgeM3Encoder:
    """Loads BGE-M3 from the Hugging Face cache; first use downloads the model."""

    def __init__(self, device: str | None = None):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "Le module de recherche sémantique n'est pas installé. "
                "Cette fonction nécessite le composant local 'embeddings'."
            ) from exc
        self.model = SentenceTransformer(MODEL_ID, device=device) if device else SentenceTransformer(MODEL_ID)

    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = self.model.encode(texts, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
        return vectors.tolist()


def paper_text(paper: dict) -> str:
    parts = [paper.get("title") or "", paper.get("abstract") or ""]
    return "\n\n".join(part.strip() for part in parts if part and part.strip())


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or len(a) != len(b):
        raise ValueError("Vecteurs vides ou de dimensions différentes.")
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if not norm_a or not norm_b:
        return 0.0
    return dot / (norm_a * norm_b)


@dataclass
class SemanticResult:
    paper: dict
    similarity: float


class SemanticSearch:
    def __init__(self, db, encoder: Encoder | None = None):
        self.db = db
        self.encoder = encoder

    def _get_encoder(self) -> Encoder:
        if self.encoder is None:
            self.encoder = BgeM3Encoder()
        return self.encoder

    def index_pending(self, limit: int = 100) -> int:
        with self.db.connect() as con:
            rows = con.execute(
                "SELECT p.* FROM papers p LEFT JOIN semantic_vectors v ON v.paper_id=p.id "
                "WHERE v.paper_id IS NULL ORDER BY p.id LIMIT ?", (limit,)
            ).fetchall()
        if not rows:
            return 0
        papers = [dict(row) for row in rows]
        texts = [paper_text(p) for p in papers]
        valid = [(p, t) for p, t in zip(papers, texts) if t]
        if not valid:
            return 0
        vectors = self._get_encoder().encode([t for _, t in valid])
        if len(vectors) != len(valid):
            raise RuntimeError("Le modèle a renvoyé un nombre inattendu de vecteurs.")
        with self.db.connect() as con:
            for (paper, source_text), vector in zip(valid, vectors):
                con.execute(
                    "INSERT OR REPLACE INTO semantic_vectors(paper_id, model_id, dimensions, vector_json, source_chars, indexed_at) "
                    "VALUES(?,?,?,?,?,CURRENT_TIMESTAMP)",
                    (paper["id"], MODEL_ID, len(vector), json.dumps(vector), len(source_text)),
                )
        return len(valid)

    def search(self, query: str, limit: int = 20, min_year: int | None = None,
               min_relevance: float | None = None) -> list[SemanticResult]:
        query = query.strip()
        if not query:
            return []
        query_vector = self._get_encoder().encode([query])[0]
        clauses, params = ["v.model_id=?"], [MODEL_ID]
        if min_year is not None:
            clauses.append("(p.year IS NULL OR p.year>=?)")
            params.append(min_year)
        if min_relevance is not None:
            clauses.append("(p.relevance IS NOT NULL AND p.relevance>=?)")
            params.append(min_relevance)
        sql = "SELECT p.*,v.vector_json,v.dimensions FROM semantic_vectors v JOIN papers p ON p.id=v.paper_id WHERE " + " AND ".join(clauses)
        with self.db.connect() as con:
            rows = con.execute(sql, params).fetchall()
        results = []
        for row in rows:
            if row["dimensions"] != len(query_vector):
                continue
            score = cosine_similarity(query_vector, json.loads(row["vector_json"]))
            results.append(SemanticResult(dict(row), score))
        return sorted(results, key=lambda item: item.similarity, reverse=True)[:max(1, limit)]

    def indexed_count(self) -> int:
        with self.db.connect() as con:
            return int(con.execute("SELECT COUNT(*) FROM semantic_vectors WHERE model_id=?", (MODEL_ID,)).fetchone()[0])
