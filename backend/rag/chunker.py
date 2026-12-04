from dataclasses import dataclass
from pathlib import Path
import re


@dataclass(frozen=True)
class DocumentChunk:
    """Единица индексируемого фрагмента документации/схемы (SRP)."""

    chunk_id: str
    source: str
    section: str
    text: str


class MarkdownChunker:
    """Разбивает Markdown-документы и SQL-схему на смысловые чанки с заголовками."""

    def __init__(self, max_chars: int = 750) -> None:
        self._max_chars = max_chars

    def load_project_corpus(self, base_dir: Path) -> list[DocumentChunk]:
        chunks: list[DocumentChunk] = []
        docs_dir = base_dir / "docs"
        targets: list[Path] = []
        if docs_dir.exists():
            targets.extend(sorted(docs_dir.glob("*.md")))
        readme_path = base_dir / "README.md"
        if readme_path.exists():
            targets.append(readme_path)
        sql_path = base_dir / "db" / "init.sql"
        if sql_path.exists():
            targets.append(sql_path)

        for path in targets:
            rel = path.relative_to(base_dir).as_posix()
            raw = path.read_text(encoding="utf-8")
            if path.suffix.lower() == ".sql":
                chunks.extend(self._chunk_sql(rel, raw))
            else:
                chunks.extend(self._chunk_markdown(rel, raw))
        return chunks

    def _chunk_markdown(self, source: str, content: str) -> list[DocumentChunk]:
        lines = content.splitlines()
        headings: dict[int, str] = {}
        current_lines: list[str] = []
        sections: list[tuple[str, str]] = []

        def flush() -> None:
            text = "\n".join(current_lines).strip()
            if text:
                crumbs = " > ".join(headings[lvl] for lvl in sorted(headings) if headings[lvl])
                sections.append((crumbs or "Общее описание", text))

        for line in lines:
            match = re.match(r"^(#{1,3})\s+(.+)$", line.strip())
            if match:
                flush()
                current_lines.clear()
                level = len(match.group(1))
                title = match.group(2).strip()
                headings[level] = title
                for deeper in [k for k in list(headings.keys()) if k > level]:
                    del headings[deeper]
            else:
                current_lines.append(line)
        flush()

        result: list[DocumentChunk] = []
        idx = 0
        for section_title, body in sections:
            for piece in self._split_long_text(body):
                idx += 1
                result.append(
                    DocumentChunk(
                        chunk_id=f"{source}#{idx}",
                        source=source,
                        section=section_title,
                        text=piece,
                    )
                )
        return result

    def _chunk_sql(self, source: str, content: str) -> list[DocumentChunk]:
        blocks = re.split(r"(?=CREATE TABLE IF NOT EXISTS )", content)
        result: list[DocumentChunk] = []
        idx = 0
        for block in blocks:
            cleaned = block.strip()
            if not cleaned or "CREATE TABLE" not in cleaned:
                continue
            table_match = re.search(r"CREATE TABLE IF NOT EXISTS\s+([a-zA-Z0-9_]+)", cleaned)
            table_name = table_match.group(1) if table_match else "schema"
            # Берем только DDL таблицы без длинного блока INSERT INTO seed data
            ddl_only = cleaned.split("-- =====")[0].split("INSERT INTO")[0].strip()
            for piece in self._split_long_text(ddl_only):
                idx += 1
                result.append(
                    DocumentChunk(
                        chunk_id=f"{source}#{idx}",
                        source=source,
                        section=f"Таблица БД: {table_name}",
                        text=piece,
                    )
                )
        return result

    def _split_long_text(self, text: str) -> list[str]:
        if len(text) <= self._max_chars:
            return [text]
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        chunks: list[str] = []
        buf = ""
        for para in paragraphs:
            if buf and len(buf) + len(para) + 2 > self._max_chars:
                chunks.append(buf)
                buf = para
            else:
                buf = f"{buf}\n\n{para}".strip() if buf else para
        if buf:
            chunks.append(buf)
        return chunks