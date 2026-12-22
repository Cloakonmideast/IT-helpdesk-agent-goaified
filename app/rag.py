"""Policy retrieval on pgvector. Chunks are one per '##' section."""
from pathlib import Path

import psycopg

from . import llm
from .config import env

POLICY_DIR = Path(__file__).resolve().parent.parent / "policies"

def load_chunks(directory: Path = POLICY_DIR) -> list[tuple[str, str, str]]:
    chunks = []
    for path in sorted(directory.glob("*.md")):
        title, *sections = path.read_text(encoding="utf-8").split("\n## ")
        for section in sections:
            heading, _, body = section.partition("\n")
            text = f"{title.lstrip('# ').strip()} - {heading.strip()}\n{body.strip()}"
            chunks.append((path.name, heading.strip(), text))
    return chunks

def _vector(values: list[float]) -> str:
    return "[" + ",".join(map(str, values)) + "]"

async def ingest() -> int:
    chunks = load_chunks()
    vectors = await llm.embed([text for _, _, text in chunks])
    with psycopg.connect(env("ADMIN_DATABASE_URL")) as conn:
        conn.execute("DELETE FROM policy_chunks")
        for (source, section, text), vector in zip(chunks, vectors):
            conn.execute(
                "INSERT INTO policy_chunks (source, section, content, embedding) VALUES (%s, %s, %s, %s::vector)",
                (source, section, text, _vector(vector)),
            )
    return len(chunks)

async def search(query: str, k: int = 4) -> list[dict]:
    query_vector = _vector((await llm.embed([query]))[0])
    with psycopg.connect(env("DATABASE_URL")) as conn:
        rows = conn.execute(
            "SELECT source, section, content, 1 - (embedding <=> %s::vector) AS score "
            "FROM policy_chunks ORDER BY embedding <=> %s::vector LIMIT %s",
            (query_vector, query_vector, k),
        ).fetchall()
    minimum = float(env("RAG_MIN_SCORE", "0.55"))
    return [
        {"source": source, "section": section, "content": content, "score": round(float(score), 3)}
        for source, section, content, score in rows
        if float(score) >= minimum
    ]
