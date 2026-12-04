"""LangChain model factories. Without an API key both return nothing and the assistant runs in document-only mode."""
from __future__ import annotations

from typing import Any

from langchain_core.embeddings import Embeddings

from ..config import Settings


def _client_kwargs(settings: Settings) -> dict[str, Any]:
    kwargs: dict[str, Any] = {"api_key": settings.openai_api_key}
    if settings.openai_base_url:
        kwargs["base_url"] = settings.openai_base_url
    return kwargs


def build_chat_models(settings: Settings) -> list[Any]:
    """Chat models in fallback order (CHAT_MODELS). Streaming is on so tokens flow to the browser."""
    if not settings.openai_api_key:
        return []
    from langchain_openai import ChatOpenAI

    return [
        ChatOpenAI(model=name, temperature=0.7, max_tokens=1024, streaming=True, **_client_kwargs(settings))
        for name in settings.model_names
    ]


def build_embeddings(settings: Settings) -> Embeddings | None:
    if not settings.openai_api_key:
        return None
    from langchain_openai import OpenAIEmbeddings

    return OpenAIEmbeddings(model=settings.embedding_model, **_client_kwargs(settings))
