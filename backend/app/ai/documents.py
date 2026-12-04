"""Loads the AI knowledge base from data/documents/ (.md, .txt, .pdf) and splits it into chunks."""
from __future__ import annotations

import hashlib
import logging
from pathlib import Path

import frontmatter
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

log = logging.getLogger("pranav.documents")

SUPPORTED = {".md", ".txt", ".pdf"}
CHUNK_SIZE = 900
CHUNK_OVERLAP = 100


def _read_pdf(path: Path) -> str:
    from pypdf import PdfReader

    return "\n\n".join((page.extract_text() or "") for page in PdfReader(str(path)).pages)


def _keywords(value) -> list[str]:
    if isinstance(value, str):
        value = [v.strip() for v in value.split(",")]
    return [str(k).lower() for k in (value or []) if str(k).strip()]


def load_documents(doc_dir: Path) -> list[Document]:
    """One Document per file. Files named README.md or starting with '_' are ignored."""
    docs: list[Document] = []
    if not doc_dir.is_dir():
        log.warning("Documents folder not found: %s", doc_dir)
        return docs
    for path in sorted(doc_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED:
            continue
        if path.name.lower() == "readme.md" or path.name.startswith("_"):
            continue
        try:
            if path.suffix.lower() == ".pdf":
                meta, text = {}, _read_pdf(path)
            else:
                post = frontmatter.loads(path.read_text(encoding="utf-8"))
                meta, text = dict(post.metadata), post.content
        except Exception as exc:  # noqa: BLE001 - one bad file must not take the assistant down
            log.warning("Skipping %s: %s", path.name, exc)
            continue
        text = text.strip()
        if not text:
            log.warning("Skipping %s: no text found", path.name)
            continue
        docs.append(
            Document(
                page_content=text,
                metadata={
                    "source": path.name,
                    "title": str(meta.get("title") or path.stem.replace("-", " ").title()),
                    "keywords": _keywords(meta.get("keywords")),
                    "priority": str(meta.get("priority") or "medium").lower(),
                },
            )
        )
    return docs


def split_documents(docs: list[Document]) -> list[Document]:
    """Chunks that keep their file's title so a chunk still makes sense on its own."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP, separators=["\n## ", "\n### ", "\n\n", "\n", " ", ""]
    )
    chunks: list[Document] = []
    for doc in docs:
        for i, piece in enumerate(splitter.split_text(doc.page_content)):
            text = f"{doc.metadata['title']}\n\n{piece.strip()}"
            chunks.append(Document(page_content=text, metadata={**doc.metadata, "chunk": i}))
    return chunks


def index_fingerprint(chunks: list[Document], model: str) -> str:
    """Changes whenever any chunk or the embedding model changes (decides when to re-embed)."""
    h = hashlib.sha256(model.encode())
    for c in chunks:
        h.update(c.page_content.encode())
    return h.hexdigest()[:16]
