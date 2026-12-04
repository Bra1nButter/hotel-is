from typing import Any

from backend.rag.generator import AnswerGenerator
from backend.rag.retriever import ProjectRetriever


class ProjectRagService:
    """Фасад RAG-системы по проекту (объединяет Retriever и AnswerGenerator)."""

    def __init__(self, retriever: ProjectRetriever, generator: AnswerGenerator) -> None:
        self._retriever = retriever
        self._generator = generator

    def initialize(self) -> None:
        self._retriever.build_index()

    def ask(self, question: str, top_k: int = 4) -> dict[str, Any]:
        retrieved = self._retriever.retrieve(question, top_k=top_k)
        answer = self._generator.generate(question, retrieved)
        return {
            "question": question,
            "answer": answer,
            "generator_mode": self._generator.mode_name,
            "sources": [
                {
                    "source": item.chunk.source,
                    "section": item.chunk.section,
                    "score": item.score,
                    "excerpt": item.chunk.text[:360] + ("..." if len(item.chunk.text) > 360 else ""),
                }
                for item in retrieved
            ],
        }

    def reindex(self) -> dict[str, Any]:
        self._retriever.build_index()
        return self.stats()

    def stats(self) -> dict[str, Any]:
        return {
            **self._retriever.stats(),
            "generator_mode": self._generator.mode_name,
        }