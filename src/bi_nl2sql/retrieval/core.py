from __future__ import annotations

import hashlib
import math
import re
from collections import Counter, deque
from typing import Iterable, Optional

try:
    import jieba
except ImportError:  # pragma: no cover
    jieba = None

from ..catalog import SchemaCatalog
from ..models import IntentResult, RetrievalResult

_TOKEN_RE = re.compile(r"[a-zA-Z0-9_]+|[一-鿿]")


def tokenize(text: str) -> list[str]:
    if jieba is not None:
        return [w.strip().lower() for w in jieba.lcut(text) if w.strip()]
    return [w.lower() for w in _TOKEN_RE.findall(text)]


class BM25:
    def __init__(self, docs: dict[str, str], k1: float = 1.5, b: float = 0.75) -> None:
        self.docs = docs
        self.k1 = k1
        self.b = b
        self.tokens = {key: tokenize(text) for key, text in docs.items()}
        self.doc_len = {key: len(value) for key, value in self.tokens.items()}
        self.avgdl = sum(self.doc_len.values()) / max(1, len(docs))
        self.df: Counter[str] = Counter()
        for values in self.tokens.values():
            for token in set(values):
                self.df[token] += 1
        self.n = len(docs)

    def score(self, query: str, doc_id: str) -> float:
        if doc_id not in self.tokens:
            return 0.0
        query_tokens = tokenize(query)
        doc_tokens = self.tokens[doc_id]
        doc_len = self.doc_len[doc_id]
        score = 0.0
        for token in query_tokens:
            freq = doc_tokens.count(token)
            if freq == 0:
                continue
            df = self.df.get(token, 0)
            idf = math.log(1 + (self.n - df + 0.5) / (df + 0.5))
            denominator = freq + self.k1 * (1 - self.b + self.b * doc_len / max(1, self.avgdl))
            score += idf * (freq * (self.k1 + 1)) / denominator
        return score

    def search(self, query: str, top_k: int = 20) -> list[tuple[str, float]]:
        scores = [(doc_id, self.score(query, doc_id)) for doc_id in self.docs]
        scores.sort(key=lambda item: item[1], reverse=True)
        return scores[:top_k]


def embed(text: str, dim: int = 256) -> list[float]:
    """Deterministic hashing embedding for demo. Replace with BGE in production."""
    vector = [0.0] * dim
    for token in tokenize(text):
        digest = hashlib.md5(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[index] += sign
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def rrf(rankings: Iterable[list[tuple[str, float]]], k: int = 60) -> dict[str, float]:
    scores: Counter[str] = Counter()
    for ranking in rankings:
        for rank, (doc_id, _) in enumerate(ranking, start=1):
            scores[doc_id] += 1.0 / (k + rank)
    return dict(scores)


class SchemaRetriever:
    """三路召回 + RRF + 列剪枝 + Join 扩展。"""

    def __init__(self, catalog: SchemaCatalog) -> None:
        self.catalog = catalog
        self.table_docs = {
            name: self._table_document(table) for name, table in catalog.tables.items()
        }
        self.column_docs = {
            f"{table_name}.{column.name}": self._column_document(column)
            for table_name, table in catalog.tables.items()
            for column in table.columns
        }
        self.table_bm25 = BM25(self.table_docs)
        self.column_bm25 = BM25(self.column_docs)
        self.table_vectors = {name: embed(doc) for name, doc in self.table_docs.items()}
        self.column_vectors = {name: embed(doc) for name, doc in self.column_docs.items()}

    @staticmethod
    def _table_document(table) -> str:
        parts = [table.name, table.description, " ".join(table.synonyms)]
        for column in table.columns:
            parts.extend([column.name, column.description, " ".join(column.synonyms)])
        return " ".join(parts)

    @staticmethod
    def _column_document(column) -> str:
        return " ".join([column.name, column.description, " ".join(column.synonyms), " ".join(column.sample_values)])

    def _dictionary_ranking(self, query: str, intent: Optional[IntentResult]) -> list[tuple[str, float]]:
        tokens = set(tokenize(query))
        if intent:
            tokens |= set(intent.metrics) | set(intent.dimensions)
        scores: dict[str, float] = {}
        for name, table in self.catalog.tables.items():
            text = " ".join([name, table.description, *table.synonyms])
            column_text = " ".join(
                " ".join([column.name, column.description, *column.synonyms])
                for column in table.columns
            )
            hits = len(tokens & set(tokenize(text + " " + column_text)))
            if hits:
                scores[name] = float(hits)
        return sorted(scores.items(), key=lambda item: item[1], reverse=True)

    def retrieve(self, query: str, intent: Optional[IntentResult] = None, top_k: int = 8) -> RetrievalResult:
        query_vector = embed(query)
        table_vector_rank = sorted(
            ((name, cosine(query_vector, vector)) for name, vector in self.table_vectors.items()),
            key=lambda item: item[1],
            reverse=True,
        )
        table_bm25_rank = self.table_bm25.search(query, top_k=len(self.table_docs))
        table_dict_rank = self._dictionary_ranking(query, intent)

        scores = rrf([table_vector_rank, table_bm25_rank, table_dict_rank])
        if intent:
            for metric_name in intent.metrics:
                metric = self.catalog.metrics.get(metric_name)
                if metric and metric.base_table in scores:
                    scores[metric.base_table] += 0.5

        ranked_tables = [name for name, _ in sorted(scores.items(), key=lambda item: item[1], reverse=True)]
        selected = ranked_tables[:top_k]

        # Join expansion: add bridge tables needed to connect selected tables.
        selected_set = set(selected)
        queue = deque(selected)
        while queue and len(selected_set) < top_k + 2:
            current = queue.popleft()
            for edge in self.catalog.joins:
                other = None
                if edge.left_table == current:
                    other = edge.right_table
                elif edge.right_table == current:
                    other = edge.left_table
                if other and other not in selected_set:
                    selected_set.add(other)
                    queue.append(other)
        selected = list(selected_set)

        # Column pruning: keep keys, query-related columns and metric-relevant columns.
        query_tokens = set(tokenize(query))
        if intent:
            query_tokens |= set(intent.metrics) | set(intent.dimensions)
        columns: dict[str, list[str]] = {}
        for table_name in selected:
            table = self.catalog.tables.get(table_name)
            if not table:
                continue
            keep: list[str] = []
            for column in table.columns:
                column_text = " ".join([column.name, column.description, *column.synonyms])
                if column.primary_key or column.foreign_key or (query_tokens & set(tokenize(column_text))):
                    keep.append(column.name)
            if not keep:
                keep = [column.name for column in table.columns[:6]]
            columns[table_name] = keep[:12]

        join_edges = [
            edge
            for edge in self.catalog.joins
            if edge.left_table in selected and edge.right_table in selected
        ]

        return RetrievalResult(
            tables=selected,
            columns=columns,
            join_edges=join_edges,
            scores={name: scores.get(name, 0.0) for name in selected},
            debug={
                "table_vector_rank": table_vector_rank[:top_k],
                "table_bm25_rank": table_bm25_rank[:top_k],
                "table_dict_rank": table_dict_rank[:top_k],
            },
        )
