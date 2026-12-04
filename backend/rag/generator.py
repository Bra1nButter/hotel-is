import json
import re
from typing import Protocol
import urllib.error
import urllib.request

from backend.rag.retriever import RetrievedChunk
from backend.rag.vectorizer import tokenize_with_char_ngrams


class AnswerGenerator(Protocol):
    """Контракт генератора ответа на основе найденного контекста (OCP/DIP)."""

    mode_name: str

    def generate(self, question: str, retrieved: list[RetrievedChunk]) -> str: ...


class LocalExtractiveGenerator:
    """Автономный локальный генератор: синтезирует ответ строго по найденным чанкам без внешних API."""

    mode_name = "local_extractive"

    def generate(self, question: str, retrieved: list[RetrievedChunk]) -> str:
        if not retrieved:
            return (
                "В базе знаний проекта не найдено релевантной информации по вашему вопросу. "
                "Попробуйте уточнить запрос (например: «таблицы базы данных», «система лояльности», "
                "«защита от овербукинга», «роли сотрудников», «принципы SOLID»)."
            )

        q_terms = {t for t in tokenize_with_char_ngrams(question) if not t.startswith("~")}
        parts: list[str] = ["По материалам проектной документации найдено следующее:\n"]

        for idx, item in enumerate(retrieved[:3], start=1):
            snippet = self._extract_best_lines(item.chunk.text, q_terms)
            parts.append(f"{idx}. [{item.chunk.source} — {item.chunk.section}]\n{snippet}")

        return "\n\n".join(parts)

    @staticmethod
    def _extract_best_lines(text: str, q_terms: set[str]) -> str:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if len(lines) <= 4:
            return "\n".join(lines)
        scored_lines: list[tuple[int, int, str]] = []
        for idx, ln in enumerate(lines):
            tokens = set(tokenize_with_char_ngrams(ln))
            overlap = len(tokens & q_terms)
            scored_lines.append((overlap, -idx, ln))
        scored_lines.sort(reverse=True)
        selected = sorted(scored_lines[:4], key=lambda item: -item[1])
        return "\n".join(item[2] for item in selected)


class OpenAICompatibleGenerator:
    """Опциональный LLM-генератор с автоматическим отказоустойчивым fallback на локальный синтез."""

    mode_name = "llm_openai_compatible"

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        fallback: AnswerGenerator,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._model = model
        self._fallback = fallback

    def generate(self, question: str, retrieved: list[RetrievedChunk]) -> str:
        if not retrieved or not self._api_key:
            return self._fallback.generate(question, retrieved)

        context_blocks = [
            f"Источник: {r.chunk.source} | Раздел: {r.chunk.section}\n{r.chunk.text}"
            for r in retrieved
        ]
        payload = {
            "model": self._model,
            "temperature": 0.2,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Ты технический ассистент проекта HotelFlow PMS. Отвечай на русском языке "
                        "строго на основе предоставленного контекста. Указывай названия источников."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Контекст:\n{'---'.join(context_blocks)}\n\nВопрос: {question}",
                },
            ],
        }
        req = urllib.request.Request(
            url=f"{self._base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return re.sub(r"\n{3,}", "\n\n", data["choices"][0]["message"]["content"].strip())
        except (urllib.error.URLError, KeyError, IndexError, TimeoutError):
            return self._fallback.generate(question, retrieved)