"""The chat pipeline as a LangGraph state graph.

    START -> guard -> keyword -> retrieve -> generate -> validate -> END
              |         |           |           |
              +---------+-----------+-----------+--> END  (refusal / instant answer / offline answer / error)

guard     validation, prompt-injection and off-topic checks
keyword   deterministic answers (contact, CV, tech stack ...): no model call
retrieve  LangChain retrieval over data/documents (Atlas vector search, in-memory vectors, or keyword search)
generate  LangChain chat model (fallback chain); tokens are streamed out through LangGraph's "messages" stream
validate  output checks: prompt leaks and invented employers are replaced with a safe answer
"""
from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, TypedDict

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph

from .guard import Guard, RateLimiter
from .keyword_router import KeywordRouter
from .retriever import Retriever

log = logging.getLogger("pranav.graph")

HISTORY_TURNS = 5  # how many recent turns are sent to the model


class ChatState(TypedDict, total=False):
    messages: list[dict[str, str]]
    question: str
    route: str  # continue | blocked | structured | unavailable | semantic | offline | ratelimited | error
    reply: str  # a finished answer that needs no streaming
    context: str  # system prompt + retrieved chunks
    chunks: list[str]
    answer: str
    replaced: bool


@dataclass
class Deps:
    guard: Guard
    router: KeywordRouter
    retriever: Retriever
    limiter: RateLimiter
    system_prompt: str
    models: list[Any] = field(default_factory=list)


def _text(content: Any) -> str:
    """Message content as plain text (some providers return a list of content parts)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(p if isinstance(p, str) else str(p.get("text", "")) for p in content if isinstance(p, (str, dict)))
    return ""


def build_graph(deps: Deps):
    guard = deps.guard

    async def guard_node(state: ChatState) -> ChatState:
        refusal = guard.check_input(state["messages"])
        return {"route": "blocked", "reply": refusal} if refusal else {"route": "continue"}

    async def keyword_node(state: ChatState) -> ChatState:
        match = deps.router.route(state["question"])
        return {"route": "structured", "reply": match.response} if match else {"route": "continue"}

    async def retrieve_node(state: ChatState) -> ChatState:
        # Without the persona prompt the model would answer as a general assistant, so it is never called.
        if not deps.system_prompt.strip():
            log.error("System prompt missing; not calling the model")
            return {"route": "unavailable", "reply": guard.msg("unavailable")}
        docs = await deps.retriever.retrieve(state["question"])
        context = "\n\n".join([deps.system_prompt, "---", *[d.page_content for d in docs]])
        return {"route": "semantic", "context": context, "chunks": [d.page_content for d in docs]}

    async def generate_node(state: ChatState, config: RunnableConfig) -> ChatState:
        if not deps.models:  # no API key: answer straight from the best-matching document
            excerpt = (state.get("chunks") or [""])[0].strip()
            tail = guard.msg("unknown")
            return {"route": "offline", "reply": f"{excerpt}\n\n---\n{tail}" if excerpt else tail}
        if not deps.limiter.allow_model():
            return {"route": "ratelimited", "reply": guard.msg("rateLimit")}

        history = [
            (HumanMessage if m["role"] == "user" else AIMessage)(content=m["content"])
            for m in state["messages"][-HISTORY_TURNS:]
        ]
        prompt = [SystemMessage(content=state["context"]), *history]
        for model in deps.models:  # fallback chain: first model that answers wins
            try:
                result = await model.ainvoke(prompt, config=config)
                return {"route": "semantic", "answer": _text(result.content)}
            except Exception as exc:  # noqa: BLE001
                log.warning("Model %s failed: %s", getattr(model, "model_name", model), exc)
        return {"route": "error", "reply": guard.msg("noModel")}

    async def validate_node(state: ChatState) -> ChatState:
        replacement = guard.validate_output(state.get("answer", ""))
        if replacement:
            log.warning("Output validation replaced an answer")
            return {"replaced": True, "answer": replacement}
        return {"replaced": False}

    def after(next_node: str, *, when: str = "continue"):
        return lambda state: next_node if state.get("route") == when else END

    graph = StateGraph(ChatState)
    graph.add_node("guard", guard_node)
    graph.add_node("keyword", keyword_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("generate", generate_node)
    graph.add_node("validate", validate_node)
    graph.add_edge(START, "guard")
    graph.add_conditional_edges("guard", after("keyword"), ["keyword", END])
    graph.add_conditional_edges("keyword", after("retrieve"), ["retrieve", END])
    graph.add_conditional_edges("retrieve", after("generate", when="semantic"), ["generate", END])
    graph.add_conditional_edges("generate", after("validate", when="semantic"), ["validate", END])
    graph.add_edge("validate", END)
    return graph.compile()


def _json(body: dict[str, Any], status: int = 200) -> dict[str, Any]:
    return {"kind": "json", "status": status, "body": body}


def _sse(data: dict[str, Any]) -> dict[str, Any]:
    return {"kind": "sse", "data": data}


async def stream_chat(graph, messages: list[dict[str, str]], guard: Guard) -> AsyncIterator[dict[str, Any]]:
    """Runs the graph and yields what to send to the browser.

    The first event decides the HTTP shape: a "json" event is a complete answer (instant answers, refusals,
    errors); "sse" events are a streamed model answer (meta, token..., optional replace, done).
    """
    state: ChatState = {"messages": messages, "question": messages[-1]["content"]}
    streamed = False
    answer = ""

    async for mode, payload in graph.astream(state, stream_mode=["updates", "messages"]):
        if mode == "messages":
            chunk, meta = payload
            if meta.get("langgraph_node") != "generate":
                continue
            piece = _text(chunk.content)
            if not piece:
                continue
            if not streamed:
                streamed = True
                yield _sse({"type": "meta", "retrievalType": "semantic"})
            yield _sse({"type": "token", "content": piece})
            continue

        for node, update in payload.items():
            if not update:
                continue
            route = update.get("route")
            if node in ("guard", "keyword", "retrieve") and route in ("blocked", "structured", "unavailable"):
                yield _json({"type": "structured", "content": update["reply"], "retrievalType": "keyword"})
                return
            if node == "generate":
                if route == "offline":
                    yield _json({"type": "structured", "content": update["reply"], "retrievalType": "keyword"})
                    return
                if route == "ratelimited":
                    yield _json({"type": "error", "error": "Rate limited. Try again in an hour.", "content": update["reply"]}, 429)
                    return
                if route == "error":
                    if streamed:
                        yield _sse({"type": "error", "content": guard.msg("generic")})
                    else:
                        yield _json({"type": "error", "content": update["reply"]})
                    return
                if route == "semantic":
                    answer = update.get("answer", "")
                    if not streamed and answer:  # a model that did not stream: send its answer as one token
                        streamed = True
                        yield _sse({"type": "meta", "retrievalType": "semantic"})
                        yield _sse({"type": "token", "content": answer})
            if node == "validate" and update.get("replaced"):
                answer = update["answer"]
                yield _sse({"type": "replace", "content": answer})

    if streamed:
        yield _sse({"type": "done", "fullContent": answer})
