import asyncio
from app import rag

if __name__ == "__main__":
    print(f"Ingested {asyncio.run(rag.ingest())} policy chunks")
