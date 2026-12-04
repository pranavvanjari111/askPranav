"""Wires everything together: store, site content, guardrails, keyword router, retriever and the chat graph."""
from __future__ import annotations

import logging
from typing import Any

from .ai.graph import Deps, build_graph
from .ai.guard import Guard, RateLimiter, build_system_prompt, make_canary
from .ai.keyword_router import KeywordRouter
from .ai.models import build_chat_models, build_embeddings
from .ai.retriever import Retriever
from .config import Settings
from .site_data import load_guardrails, load_keyword_answers, load_site_files, load_system_prompt_template
from .store import Store

log = logging.getLogger("pranav.runtime")


class Runtime:
    """Everything the request handlers need. `reload()` re-reads the data/ folder without a restart."""

    def __init__(self, settings: Settings, store: Store, models: list[Any] | None = None, embeddings: Any = None) -> None:
        self.settings = settings
        self.store = store
        self._models_override = models
        self._embeddings_override = embeddings
        self.limiter = RateLimiter(settings.visitor_limit, settings.site_model_limit)
        self.canary = make_canary()
        self.site: dict[str, Any] = {}
        self.guard: Guard | None = None
        self.retriever: Retriever | None = None
        self.graph = None
        self.models: list[Any] = []

    async def load_site(self) -> dict[str, Any]:
        """data/ folder is the source of truth. With MongoDB the files are synced up and served back from it."""
        files = load_site_files(self.settings.data_dir)
        if self.store.kind == "mongo":
            try:
                for key, value in files.items():
                    await self.store.put_site(key, value)
                stored = await self.store.get_site()
                return {key: stored.get(key, files[key]) for key in files}
            except Exception as exc:  # noqa: BLE001
                log.error("Could not sync site content to MongoDB (%s); serving from the data/ folder", exc)
        return files

    async def reload(self, force_index: bool = False) -> dict[str, Any]:
        s = self.settings
        self.site = await self.load_site()
        self.guard = Guard(load_guardrails(s.data_dir), self.site, self.canary)
        router = KeywordRouter(load_keyword_answers(s.data_dir), self.site)
        prompt = build_system_prompt(load_system_prompt_template(s.data_dir), self.site, self.canary)

        self.models = self._models_override if self._models_override is not None else build_chat_models(s)
        embeddings = self._embeddings_override if self._embeddings_override is not None else build_embeddings(s)
        if self.retriever:
            self.retriever.close()
        self.retriever = Retriever(s, embeddings, use_mongo=self.store.kind == "mongo")
        index = await self.retriever.build(force=force_index)

        self.graph = build_graph(
            Deps(guard=self.guard, router=router, retriever=self.retriever, limiter=self.limiter, system_prompt=prompt, models=self.models)
        )
        return index

    async def close(self) -> None:
        if self.retriever:
            self.retriever.close()
        await self.store.close()
