"""Index data/documents/ for the AI assistant:   python -m app.ingest [--force]

With OPENAI_API_KEY and MONGODB_URI it embeds the chunks into MongoDB Atlas (vector search).
Without them it just validates the documents and shows how they are chunked."""
import asyncio
import sys

from .ai.models import build_embeddings
from .ai.retriever import Retriever
from .config import get_settings


async def main() -> None:
    s = get_settings()
    retriever = Retriever(s, build_embeddings(s), use_mongo=bool(s.mongodb_uri))
    info = await retriever.build(force="--force" in sys.argv)
    print(f"Retrieval mode: {info['mode']} | documents: {info['documents']} | chunks: {info['chunks']}")
    for source in sorted({c.metadata['source'] for c in retriever.chunks}):
        n = sum(1 for c in retriever.chunks if c.metadata["source"] == source)
        print(f"  {source}: {n} chunk(s)")
    if info["mode"] == "keyword":
        print("Note: keyword mode. Set OPENAI_API_KEY (and MONGODB_URI) to enable vector search.")
    retriever.close()


if __name__ == "__main__":
    asyncio.run(main())
