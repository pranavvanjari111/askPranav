"""Retrieval over data/documents/.

Three modes, chosen automatically (best first):
  atlas    MongoDB Atlas Vector Search through langchain-mongodb (persistent; re-embeds only when documents change)
  memory   LangChain InMemoryVectorStore, embedded at startup (used when there is an API key but no MongoDB)
  keyword  front-matter keywords + word overlap (no API key, or embeddings unavailable)
"""
from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime, timezone
from typing import Any

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore

from ..config import Settings
from .documents import index_fingerprint, load_documents, split_documents

log = logging.getLogger("pranav.retriever")

PRIORITY_WEIGHT = {"high": 3, "medium": 2, "low": 1}
STOPWORDS = {"the", "and", "for", "with", "his", "her", "what", "who", "how", "has", "have", "did", "does", "about", "tell", "me", "can", "you", "are", "was", "were"}
KNOWN_DIMENSIONS = {"text-embedding-3-small": 1536, "text-embedding-3-large": 3072, "text-embedding-ada-002": 1536}


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9+#.]{2,}", text.lower()) if t not in STOPWORDS}


class Retriever:
    def __init__(self, settings: Settings, embeddings: Embeddings | None, use_mongo: bool) -> None:
        self.settings = settings
        self.embeddings = embeddings
        self.use_mongo = use_mongo and bool(settings.mongodb_uri)
        self.chunks: list[Document] = []
        self.vector_store: Any = None
        self.mode = "keyword"
        self._sync_client: Any = None

    # ------------------------------------------------------------------ build
    async def build(self, force: bool = False) -> dict[str, Any]:
        """(Re)load the documents and (re)build the index. Never raises: it degrades to keyword mode."""
        docs = load_documents(self.settings.data_dir / "documents")
        self.chunks = split_documents(docs)
        self.vector_store, self.mode = None, "keyword"

        if not self.embeddings:
            log.info("No API key: retrieval runs in keyword mode (%d chunks from %d documents)", len(self.chunks), len(docs))
        elif not self.chunks:
            log.warning("No documents found in %s", self.settings.data_dir / "documents")
        else:
            try:
                if self.use_mongo:
                    await asyncio.to_thread(self._build_atlas, force)
                    self.mode = "atlas"
                else:
                    store = InMemoryVectorStore(self.embeddings)
                    await store.aadd_documents(self.chunks)
                    self.vector_store, self.mode = store, "memory"
            except Exception as exc:  # noqa: BLE001
                log.warning("Vector index unavailable (%s); using keyword retrieval", exc)
                self.vector_store, self.mode = None, "keyword"
        info = {"mode": self.mode, "documents": len(docs), "chunks": len(self.chunks)}
        log.info("Retriever ready: %s", info)
        return info

    def _build_atlas(self, force: bool) -> None:
        from langchain_mongodb import MongoDBAtlasVectorSearch
        from pymongo import MongoClient

        s = self.settings
        if self._sync_client is None:
            self._sync_client = MongoClient(s.mongodb_uri, serverSelectionTimeoutMS=5000)
        db = self._sync_client[s.mongodb_db]
        coll, meta = db["doc_chunks"], db["doc_index_meta"]
        fingerprint = index_fingerprint(self.chunks, s.embedding_model)

        store = MongoDBAtlasVectorSearch(
            collection=coll, embedding=self.embeddings, index_name=s.atlas_vector_index,
            relevance_score_fn="cosine", auto_create_index=False,
        )
        manifest = meta.find_one({"_id": "manifest"})
        stale = force or not manifest or manifest.get("hash") != fingerprint or coll.count_documents({}) == 0
        if stale:
            log.info("Embedding %d chunks into MongoDB Atlas...", len(self.chunks))
            coll.delete_many({})
            store.add_documents(self.chunks)
            meta.replace_one(
                {"_id": "manifest"},
                {"_id": "manifest", "hash": fingerprint, "chunks": len(self.chunks), "updatedAt": datetime.now(timezone.utc)},
                upsert=True,
            )
        try:  # the vector index is built by Atlas in the background (about a minute the first time)
            dims = KNOWN_DIMENSIONS.get(s.embedding_model) or len(self.embeddings.embed_query("dimension probe"))
            store.create_vector_search_index(dimensions=dims)
        except Exception as exc:  # noqa: BLE001 - already exists, or the Atlas tier does not allow it
            log.info("Vector index not created (%s). If it does not exist, create it in the Atlas UI; see README.", exc)
        self.vector_store = store

    # --------------------------------------------------------------- retrieve
    async def retrieve(self, query: str, k: int = 3) -> list[Document]:
        if self.vector_store is not None:
            try:
                found = await self.vector_store.asimilarity_search(query, k=k)
                if found:
                    return self._with_contact(found)
            except Exception as exc:  # noqa: BLE001
                log.warning("Vector search failed (%s); using keyword search", exc)
        return self._with_contact(self.keyword_search(query, k))

    def keyword_search(self, query: str, k: int = 3) -> list[Document]:
        lowered, words = query.lower(), _tokens(query)
        scored: list[tuple[int, Document]] = []
        for chunk in self.chunks:
            weight = PRIORITY_WEIGHT.get(chunk.metadata.get("priority", "medium"), 2)
            score = sum(3 * weight for kw in chunk.metadata.get("keywords", []) if kw in lowered)
            score += len(words & _tokens(chunk.page_content))
            if score:
                scored.append((score, chunk))
        scored.sort(key=lambda s: s[0], reverse=True)
        top = [c for _, c in scored[:k]]
        if not top:  # nothing matched: fall back to the overview
            top = [c for c in self.chunks if c.metadata.get("source") == "summary.md"][:1] or self.chunks[:1]
        return top

    def _with_contact(self, docs: list[Document]) -> list[Document]:
        """Always leave the contact details in the context so the assistant can point people to them."""
        if any(d.metadata.get("source") == "contact.md" for d in docs):
            return docs
        contact = next((c for c in self.chunks if c.metadata.get("source") == "contact.md"), None)
        return [*docs, contact] if contact else docs

    def close(self) -> None:
        if self._sync_client is not None:
            self._sync_client.close()
