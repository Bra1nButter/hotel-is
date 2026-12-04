"""CLI-утилита для запросов к встроенному RAG по документации проекта."""
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.core.config import AppConfig
from backend.rag.chunker import MarkdownChunker
from backend.rag.generator import LocalExtractiveGenerator, OpenAICompatibleGenerator
from backend.rag.rag_service import ProjectRagService
from backend.rag.retriever import ProjectRetriever
from backend.rag.vectorizer import TfIdfVectorizer


def main() -> None:
    config = AppConfig.from_env()
    local_gen = LocalExtractiveGenerator()
    generator = (
        OpenAICompatibleGenerator(
            api_key=config.llm_api_key,
            base_url=config.llm_base_url,
            model=config.llm_model,
            fallback=local_gen,
        )
        if config.llm_api_key
        else local_gen
    )
    service = ProjectRagService(
        ProjectRetriever(config.base_dir, MarkdownChunker(), TfIdfVectorizer()),
        generator,
    )
    service.initialize()

    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])
        res = service.ask(question)
        print("\n=== ОТВЕТ RAG ===")
        print(res["answer"])
        print("\n=== ИСТОЧНИКИ ===")
        for src in res["sources"]:
            print(f"- {src['source']} | {src['section']} (score={src['score']})")
        return

    print("Интерактивный режим RAG по проекту HotelFlow PMS. Введите 'exit' для выхода.")
    while True:
        try:
            q = input("\nВопрос> ").strip()
        except EOFError:
            break
        if not q or q.lower() in ("exit", "quit", "выход"):
            break
        res = service.ask(q)
        print("\n" + res["answer"])
        print("Источники:", ", ".join(f"{s['source']} ({s['score']})" for s in res["sources"]))


if __name__ == "__main__":
    main()