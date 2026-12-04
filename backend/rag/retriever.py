from dataclasses import dataclass
from pathlib import Path

from backend.rag.chunker import DocumentChunk, MarkdownChunker
from backend.rag.vectorizer import TfIdfVectorizer


@dataclass(frozen=True)
class RetrievedChunk:
    chunk: DocumentChunk
    score: float


class ProjectRetriever:
    """Индексирует корпус документации проекта и извлекает Top-K релевантных фрагментов."""

    def __init__(self, base_dir: Path, chunker: MarkdownChunker, vectorizer: TfIdfVectorizer) -> None:
        self._base_dir = base_dir
        self._chunker = chunker
        self._vectorizer = vectorizer
        self._chunks: list[DocumentChunk] = []
        self._vectors: list[dict[str, float]] = []
        self._sources: list[str] = []

    def build_index(self) -> None:
        chunks = self._chunker.load_project_corpus(self._base_dir)
        corpus_texts = [f"{c.section}\n{c.text}" for c in chunks]
        self._vectorizer.fit(corpus_texts)
        vectors = [
            self._vectorizer.transform(c.text, boost_prefix=c.section)
            for c in chunks
        ]
        self._chunks = chunks
        self._vectors = vectors
        self._sources = sorted({c.source for c in chunks})

    def retrieve(self, query: str, top_k: int = 4, min_score: float = 0.06) -> list[RetrievedChunk]:
        if not self._chunks:
            self.build_index()
        q_vec = self._vectorizer.transform(query)
        scored: list[RetrievedChunk] = []
        for chunk, vec in zip(self._chunks, self._vectors):
            score = self._vectorizer.cosine_similarity(q_vec, vec)
            if score >= min_score:
                scored.append(RetrievedChunk(chunk=chunk, score=round(score, 4)))
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]

    def stats(self) -> dict[str, object]:
        return {
            "documents_count": len(self._sources),
            "chunks_count": len(self._chunks),
            "sources": self._sources,
        }