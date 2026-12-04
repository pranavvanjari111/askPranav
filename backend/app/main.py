"""FastAPI application: REST API for the portfolio + streaming chat, and (in production) the built React app."""
from __future__ import annotations

import asyncio
import hmac
import ipaddress
import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from .ai.documents import SUPPORTED
from .ai.graph import stream_chat
from .ai.guard import parse_messages
from .config import Settings, get_settings
from .runtime import Runtime
from .store import Store, create_store

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("pranav")


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rt_of(request: Request) -> Runtime:
    return request.app.state.rt


def require_admin(request: Request, x_admin_password: str | None = Header(default=None)) -> None:
    expected = rt_of(request).settings.admin_password
    # No default password: while ADMIN_PASSWORD is empty the dashboard stays locked.
    if not expected or not x_admin_password or not hmac.compare_digest(x_admin_password.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Unauthorized")


class TrackBody(BaseModel):
    event: str = Field(max_length=64)
    data: str | None = Field(default=None, max_length=500)
    sessionId: str | None = Field(default=None, max_length=64)


class VerifyBody(BaseModel):
    password: str = Field(max_length=256)


_country_cache: dict[str, str | None] = {}


async def lookup_country(rt: Runtime, ip: str) -> None:
    """Optional, best effort (GEOIP_ENABLED). Runs after the response, never blocks a visitor."""
    if not rt.settings.geoip_enabled or ip in _country_cache:
        return
    try:
        if not ipaddress.ip_address(ip).is_global:
            return
        async with httpx.AsyncClient(timeout=2) as client:
            res = await client.get(f"http://ip-api.com/json/{ip}", params={"fields": "country"})
        country = res.json().get("country") if res.status_code == 200 else None
        _country_cache[ip] = country
        if country:
            await rt.store.set_visitor_country(ip, country)
    except Exception:  # noqa: BLE001
        pass


# ───────────────────────────── public API
api = APIRouter(prefix="/api")


@api.get("/health")
async def health(request: Request) -> dict[str, Any]:
    rt = rt_of(request)
    return {"status": "ok", "store": rt.store.kind, "retrieval": rt.retriever.mode, "llm": bool(rt.models)}


@api.get("/site")
async def site(request: Request) -> dict[str, Any]:
    """All portfolio content (profile, experience, skills, projects ...), loaded once by the React app."""
    return rt_of(request).site


@api.post("/track")
async def track(body: TrackBody, request: Request, background: BackgroundTasks) -> dict[str, bool]:
    rt, ip = rt_of(request), client_ip(request)
    try:
        await rt.store.add_event(body.event, body.data, ip, request.headers.get("user-agent", "")[:300], body.sessionId)
    except Exception as exc:  # noqa: BLE001 - analytics must never break the site
        log.error("track failed: %s", exc)
        return {"success": False}
    background.add_task(lookup_country, rt, ip)
    return {"success": True}


@api.get("/chat/stats")
async def chat_stats(request: Request) -> dict[str, int]:
    return {"totalMessages": await rt_of(request).store.chat_count()}


def _sse_line(data: dict[str, Any]) -> bytes:
    return f"data: {json.dumps(data)}\n\n".encode()


@api.post("/chat/stream")
async def chat_stream(request: Request):
    rt = rt_of(request)
    try:
        body = await request.json()
    except Exception:  # noqa: BLE001
        body = None
    messages = parse_messages(body.get("messages") if isinstance(body, dict) else None)
    if messages is None:
        return JSONResponse(
            {"type": "error", "error": "Messages must be a list of user and assistant turns with text content, ending with a question."},
            status_code=400,
        )
    if not rt.limiter.allow_visitor(client_ip(request)):
        return JSONResponse(
            {"type": "error", "error": "Rate limited. Try again in an hour.", "content": rt.guard.msg("rateLimit")}, status_code=429
        )

    events = stream_chat(rt.graph, messages, rt.guard)
    try:
        first = await anext(events)
    except StopAsyncIteration:
        return JSONResponse({"type": "error", "content": rt.guard.msg("generic")})
    except Exception as exc:  # noqa: BLE001
        log.exception("chat failed: %s", exc)
        return JSONResponse({"type": "error", "content": rt.guard.msg("generic")}, status_code=500)

    if first["kind"] == "json":
        return JSONResponse(first["body"], status_code=first["status"])

    async def body_stream():
        try:
            yield _sse_line(first["data"])
            async for event in events:
                if event["kind"] == "sse":
                    yield _sse_line(event["data"])
        except Exception as exc:  # noqa: BLE001
            log.exception("chat stream failed: %s", exc)
            yield _sse_line({"type": "error", "content": rt.guard.msg("generic")})

    headers = {"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"}
    return StreamingResponse(body_stream(), media_type="text/event-stream", headers=headers)


# ───────────────────────────── admin API (password in the X-Admin-Password header)
admin = APIRouter(prefix="/api/admin")
DateFrom = Query(default=None, alias="from")
DateTo = Query(default=None, alias="to")


@admin.post("/verify")
async def admin_verify(body: VerifyBody, request: Request) -> dict[str, bool]:
    expected = rt_of(request).settings.admin_password
    return {"valid": bool(expected) and hmac.compare_digest(body.password.encode(), expected.encode())}


@admin.get("/stats", dependencies=[Depends(require_admin)])
async def admin_stats(request: Request, date_from: str | None = DateFrom, date_to: str | None = DateTo):
    return await rt_of(request).store.stats(date_from, date_to)


@admin.get("/visitors", dependencies=[Depends(require_admin)])
async def admin_visitors(request: Request, date_from: str | None = DateFrom, date_to: str | None = DateTo):
    return await rt_of(request).store.visitors(date_from, date_to)


@admin.get("/top-questions", dependencies=[Depends(require_admin)])
async def admin_top_questions(request: Request, date_from: str | None = DateFrom, date_to: str | None = DateTo):
    return await rt_of(request).store.top_questions(date_from, date_to)


@admin.get("/recent-events", dependencies=[Depends(require_admin)])
async def admin_recent_events(request: Request, date_from: str | None = DateFrom, date_to: str | None = DateTo):
    return await rt_of(request).store.recent_events(date_from, date_to)


@admin.get("/daily-traffic", dependencies=[Depends(require_admin)])
async def admin_daily_traffic(request: Request, date_from: str | None = DateFrom, date_to: str | None = DateTo):
    return await rt_of(request).store.daily_traffic(date_from, date_to)


@admin.get("/documents", dependencies=[Depends(require_admin)])
async def admin_documents(request: Request) -> dict[str, Any]:
    """The files in data/documents/ that the AI answers from."""
    rt = rt_of(request)
    folder = rt.settings.data_dir / "documents"
    files = [
        {"name": p.name, "bytes": p.stat().st_size}
        for p in sorted(folder.iterdir())
        if p.is_file() and p.suffix.lower() in SUPPORTED and p.name.lower() != "readme.md" and not p.name.startswith("_")
    ]
    return {"files": files, "chunks": len(rt.retriever.chunks), "retrieval": rt.retriever.mode}


@admin.post("/reindex", dependencies=[Depends(require_admin)])
async def admin_reindex(request: Request) -> dict[str, Any]:
    """Re-read data/ (content, guardrails, documents) and rebuild the AI index, without restarting."""
    return await rt_of(request).reload(force_index=True)


# ───────────────────────────── app factory
def create_app(settings: Settings | None = None, store: Store | None = None, models: list[Any] | None = None, embeddings: Any = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        the_store = store or await create_store(settings.mongodb_uri, settings.mongodb_db)
        rt = Runtime(settings, the_store, models=models, embeddings=embeddings)
        await rt.reload()
        app.state.rt = rt
        log.info("Ready: store=%s retrieval=%s llm=%s", the_store.kind, rt.retriever.mode, bool(rt.models))
        yield
        await rt.close()

    app = app = FastAPI( title="Pranav portfolio API", lifespan=lifespan, telemetry={"logs": False}, )
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list, allow_methods=["*"], allow_headers=["*"])
    app.include_router(api)
    app.include_router(admin)

    dist: Path = settings.frontend_dist
    if dist.is_dir():
        index = dist / "index.html"

        @app.get("/{path:path}", include_in_schema=False)
        async def spa(path: str):
            if path.startswith("api/"):
                raise HTTPException(status_code=404)
            candidate = (dist / path).resolve()
            if path and candidate.is_file() and dist.resolve() in candidate.parents:
                return FileResponse(candidate)
            return FileResponse(index)  # client-side routes (/portfolio, /admin ...)

    return app


app = create_app()
