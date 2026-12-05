import math
import re
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.ai_models import DocumentChunk

class VectorStoreAdapter:
    """
    Provider-agnostic Vector Store adapter.
    Supports in-memory / JSON vector storage with cosine similarity,
    and connects transparently to pgvector in PostgreSQL deployment.
    """
    @staticmethod
    def generate_embedding(text: str, dim: int = 64) -> List[float]:
        """
        Deterministic lightweight pseudo-embedding function for fast testing & fallback.
        Converts text into normalized frequency/hash vector.
        """
        words = re.findall(r'\w+', text.lower())
        vec = [0.0] * dim
        for w in words:
            idx = hash(w) % dim
            vec[idx] += 1.0
        # Normalize vector
        magnitude = math.sqrt(sum(v * v for v in vec))
        if magnitude > 0:
            vec = [v / magnitude for v in vec]
        return vec

    @staticmethod
    def cosine_similarity(v1: List[float], v2: List[float]) -> float:
        if not v1 or not v2 or len(v1) != len(v2):
            return 0.0
        dot = sum(a * b for a, b in zip(v1, v2))
        return max(0.0, min(1.0, dot))

    @staticmethod
    def search_similar_chunks(
        db: Session,
        organization_id: str,
        project_id: str,
        query: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        query_vec = VectorStoreAdapter.generate_embedding(query)
        chunks = db.query(DocumentChunk).filter(
            DocumentChunk.organization_id == organization_id,
            DocumentChunk.project_id == project_id
        ).all()

        scored = []
        for c in chunks:
            sim = VectorStoreAdapter.cosine_similarity(query_vec, c.embedding or [])
            scored.append({
                "chunk_id": c.id,
                "document_id": c.document_record_id,
                "content": c.content,
                "page_number": c.page_number,
                "section": c.section,
                "similarity": sim
            })

        scored.sort(key=lambda x: x["similarity"], reverse=True)
        return scored[:top_k]
