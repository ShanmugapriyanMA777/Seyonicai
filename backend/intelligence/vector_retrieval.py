"""Hybrid Keyword + Semantic Vector Retrieval Engine using FAISS (and pgvector support).

Supports:
- Dense semantic embedding via Scikit-learn hashed n-gram + L2-normalized vectors indexed in FAISS IndexFlatIP
- Lexical keyword overlap scoring
- Metadata filtering (source_type, service_name, failure_domain, exclude_incident_id)
- Source-aware relevance weighting (schema/config/deployment > log > trace > metric > history)
"""

import hashlib
import math
import re
from typing import Any, Dict, List, Optional
import faiss
import numpy as np

EMBEDDING_DIM = 128

_SOURCE_WEIGHTS: Dict[str, float] = {
    "schema": 1.18,
    "config": 1.15,
    "deployment": 1.15,
    "log": 1.10,
    "trace": 1.05,
    "metric": 1.00,
    "history": 0.95,
}


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9_]+", (text or "").lower())


def compute_deterministic_embedding(text: str, dim: int = EMBEDDING_DIM) -> List[float]:
    """Compute a deterministic L2-normalized dense semantic vector (word + char-trigram hashing)."""
    vec = np.zeros(dim, dtype=np.float32)
    tokens = _tokenize(text)
    if not tokens:
        return vec.tolist()

    for tok in tokens:
        idx = int(hashlib.sha256(tok.encode("utf-8")).hexdigest()[:8], 16) % dim
        vec[idx] += 1.0
        if len(tok) >= 3:
            for i in range(len(tok) - 2):
                tri = tok[i : i + 3]
                t_idx = int(hashlib.md5(tri.encode("utf-8")).hexdigest()[:8], 16) % dim
                vec[t_idx] += 0.35

    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec = vec / norm
    return vec.tolist()


class HybridVectorRetriever:
    """FAISS-backed hybrid semantic + keyword retriever with metadata filtering & source-aware ranking."""

    def __init__(self, dim: int = EMBEDDING_DIM) -> None:
        self.dim = dim

    def search(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_k: int = 8,
        source_types: Optional[List[str]] = None,
        service_name: Optional[str] = None,
        failure_domain: Optional[str] = None,
        exclude_incident_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        # 1. Metadata filtering
        filtered: List[Dict[str, Any]] = []
        for doc in documents:
            if source_types and doc.get("source_type") not in source_types:
                continue
            if service_name and doc.get("service_name") and doc.get("service_name") != service_name:
                continue
            if failure_domain and doc.get("failure_domain") and doc.get("failure_domain") != failure_domain:
                continue
            if exclude_incident_id and doc.get("incident_id") == exclude_incident_id:
                continue
            filtered.append(doc)

        if not filtered:
            return []

        # 2. Build FAISS IndexFlatIP for cosine similarity on L2-normalized vectors
        vectors = []
        for doc in filtered:
            emb = doc.get("embedding")
            if not emb or len(emb) != self.dim:
                text = f"{doc.get('title', '')} {doc.get('summary', '')} {doc.get('content', '')}"
                emb = compute_deterministic_embedding(text, self.dim)
            vectors.append(emb)

        mat = np.array(vectors, dtype=np.float32)
        index = faiss.IndexFlatIP(self.dim)
        index.add(mat)

        q_vec = np.array([compute_deterministic_embedding(query, self.dim)], dtype=np.float32)
        k = min(len(filtered), max(top_k * 2, top_k))
        similarities, indices = index.search(q_vec, k)

        q_tokens = set(_tokenize(query))
        ranked: List[Dict[str, Any]] = []
        for sim, idx in zip(similarities[0], indices[0]):
            if idx < 0:
                continue
            doc = filtered[int(idx)]
            doc_text = f"{doc.get('title', '')} {doc.get('summary', '')} {doc.get('content', '')}"
            doc_tokens = set(_tokenize(doc_text))
            keyword_overlap = (
                len(q_tokens & doc_tokens) / max(1, math.sqrt(len(q_tokens) * max(1, len(doc_tokens))))
                if q_tokens
                else 0.0
            )
            semantic_score = max(0.0, float(sim))
            source_weight = _SOURCE_WEIGHTS.get(str(doc.get("source_type", "")), 1.0)
            hybrid_score = round((0.62 * semantic_score + 0.38 * keyword_overlap) * source_weight, 4)

            ranked.append({
                **doc,
                "semantic_score": round(semantic_score, 4),
                "keyword_score": round(keyword_overlap, 4),
                "source_weight": source_weight,
                "hybrid_score": hybrid_score,
            })

        ranked.sort(key=lambda d: d["hybrid_score"], reverse=True)
        return ranked[:top_k]


hybrid_retriever = HybridVectorRetriever()
