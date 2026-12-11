from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class VectorHit:
    doc_id: str
    score: float
    metadata: dict


class VectorStore(Protocol):
    async def upsert(self, doc_id: str, vector: list[float], metadata: dict) -> None: ...
    async def search(self, vector: list[float], top_k: int = 20, filters: dict | None = None) -> list[VectorHit]: ...
    async def delete(self, doc_id: str) -> None: ...


class FaissVectorStore:
    """FAISS adapter placeholder. Use IndexFlatIP / IVF-PQ / HNSW by scale."""

    def __init__(self, dimension: int = 1024) -> None:
        self.dimension = dimension

    async def upsert(self, doc_id: str, vector: list[float], metadata: dict) -> None:
        raise NotImplementedError("wire FAISS index here")

    async def search(self, vector: list[float], top_k: int = 20, filters: dict | None = None) -> list[VectorHit]:
        raise NotImplementedError("wire FAISS search here")

    async def delete(self, doc_id: str) -> None:
        raise NotImplementedError("wire FAISS deletion here")


class MilvusVectorStore:
    """Milvus adapter placeholder for multi-tenant / large-scale deployments."""

    def __init__(self, uri: str, collection: str) -> None:
        self.uri = uri
        self.collection = collection

    async def upsert(self, doc_id: str, vector: list[float], metadata: dict) -> None:
        raise NotImplementedError("wire Milvus client here")

    async def search(self, vector: list[float], top_k: int = 20, filters: dict | None = None) -> list[VectorHit]:
        raise NotImplementedError("wire Milvus search here")

    async def delete(self, doc_id: str) -> None:
        raise NotImplementedError("wire Milvus deletion here")