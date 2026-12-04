"""Storage layer: MongoDB Atlas (motor) in production, an in-memory twin when no database is configured.

Both implementations expose the same async interface, so the rest of the app never cares which one runs.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

log = logging.getLogger("pranav.store")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _range(date_from: str | None, date_to: str | None) -> tuple[datetime | None, datetime | None]:
    """'YYYY-MM-DD' strings -> [start of from, end of to] in UTC. Bad input is ignored."""
    start = end = None
    try:
        if date_from:
            start = datetime.fromisoformat(date_from[:10]).replace(tzinfo=timezone.utc)
        if date_to:
            end = datetime.fromisoformat(date_to[:10]).replace(tzinfo=timezone.utc) + timedelta(days=1) - timedelta(microseconds=1)
    except ValueError:
        pass
    return start, end


class Store(ABC):
    kind = "abstract"

    async def init(self) -> None: ...
    async def close(self) -> None: ...

    # --- site content
    @abstractmethod
    async def get_site(self) -> dict[str, Any]: ...
    @abstractmethod
    async def put_site(self, key: str, data: Any) -> None: ...

    # --- analytics
    @abstractmethod
    async def add_event(self, event: str, data: str | None, ip: str, user_agent: str, session_id: str | None) -> None: ...
    @abstractmethod
    async def set_visitor_country(self, ip: str, country: str) -> None: ...
    @abstractmethod
    async def chat_count(self) -> int: ...
    @abstractmethod
    async def stats(self, date_from: str | None, date_to: str | None) -> dict[str, int]: ...
    @abstractmethod
    async def visitors(self, date_from: str | None, date_to: str | None, limit: int = 50) -> list[dict]: ...
    @abstractmethod
    async def top_questions(self, date_from: str | None, date_to: str | None, limit: int = 20) -> list[dict]: ...
    @abstractmethod
    async def recent_events(self, date_from: str | None, date_to: str | None, limit: int = 100) -> list[dict]: ...
    @abstractmethod
    async def daily_traffic(self, date_from: str | None, date_to: str | None) -> list[dict]: ...


# ──────────────────────────────────────────────────────────────────────────────
class MemoryStore(Store):
    kind = "memory"

    def __init__(self) -> None:
        self._site: dict[str, Any] = {}
        self._events: list[dict] = []
        self._visitors: dict[str, dict] = {}

    async def get_site(self) -> dict[str, Any]:
        return dict(self._site)

    async def put_site(self, key: str, data: Any) -> None:
        self._site[key] = data

    async def add_event(self, event, data, ip, user_agent, session_id) -> None:
        now = _utcnow()
        self._events.append(
            {"event": event, "data": data, "ip": ip, "userAgent": user_agent, "sessionId": session_id, "createdAt": now}
        )
        self._events = self._events[-5000:]  # bounded: this store is only a fallback
        v = self._visitors.get(ip)
        if v:
            v["visitCount"] += 1
            v["lastVisit"] = now
        else:
            self._visitors[ip] = {"ip": ip, "userAgent": user_agent, "country": None, "visitCount": 1, "firstVisit": now, "lastVisit": now}

    async def set_visitor_country(self, ip, country) -> None:
        if ip in self._visitors:
            self._visitors[ip]["country"] = country

    def _events_in(self, date_from, date_to, event: str | None = None) -> list[dict]:
        start, end = _range(date_from, date_to)
        out = []
        for e in self._events:
            if event and e["event"] != event:
                continue
            if start and e["createdAt"] < start:
                continue
            if end and e["createdAt"] > end:
                continue
            out.append(e)
        return out

    async def chat_count(self) -> int:
        return sum(1 for e in self._events if e["event"] == "chat_message")

    async def stats(self, date_from, date_to) -> dict[str, int]:
        evs = self._events_in(date_from, date_to)
        c = Counter(e["event"] for e in evs)
        return {
            "totalEvents": len(evs),
            "totalVisitors": len(self._visitors),
            "cvDownloads": c["cv_download"],
            "chatMessages": c["chat_message"],
            "chipClicks": c["chip_click"],
        }

    async def visitors(self, date_from, date_to, limit=50) -> list[dict]:
        start, end = _range(date_from, date_to)
        rows = [
            v for v in self._visitors.values()
            if (not start or v["lastVisit"] >= start) and (not end or v["lastVisit"] <= end)
        ]
        return sorted(rows, key=lambda v: v["lastVisit"], reverse=True)[:limit]

    async def top_questions(self, date_from, date_to, limit=20) -> list[dict]:
        c = Counter(e["data"] for e in self._events_in(date_from, date_to, "chat_message"))
        return [{"data": d, "count": n} for d, n in c.most_common(limit)]

    async def recent_events(self, date_from, date_to, limit=100) -> list[dict]:
        return sorted(self._events_in(date_from, date_to), key=lambda e: e["createdAt"], reverse=True)[:limit]

    async def daily_traffic(self, date_from, date_to) -> list[dict]:
        c = Counter(e["createdAt"].strftime("%Y-%m-%d") for e in self._events_in(date_from, date_to))
        return [{"date": d, "events": n} for d, n in sorted(c.items())]


# ──────────────────────────────────────────────────────────────────────────────
class MongoStore(Store):
    """MongoDB Atlas via motor (async). Collections: site, analytics_events, visitors."""

    kind = "mongo"

    def __init__(self, uri: str, db_name: str) -> None:
        from motor.motor_asyncio import AsyncIOMotorClient

        self.client = AsyncIOMotorClient(uri, tz_aware=True, serverSelectionTimeoutMS=5000)
        self.db = self.client[db_name]

    async def init(self) -> None:
        await self.client.admin.command("ping")  # fail fast on a bad URI / blocked IP
        await self.db.analytics_events.create_index("createdAt")
        await self.db.analytics_events.create_index("event")
        await self.db.visitors.create_index("ip", unique=True)

    async def close(self) -> None:
        self.client.close()

    async def get_site(self) -> dict[str, Any]:
        return {d["_id"]: d["data"] async for d in self.db.site.find({})}

    async def put_site(self, key: str, data: Any) -> None:
        await self.db.site.replace_one({"_id": key}, {"_id": key, "data": data, "updatedAt": _utcnow()}, upsert=True)

    async def add_event(self, event, data, ip, user_agent, session_id) -> None:
        now = _utcnow()
        await self.db.visitors.update_one(
            {"ip": ip},
            {"$inc": {"visitCount": 1}, "$set": {"lastVisit": now}, "$setOnInsert": {"firstVisit": now, "userAgent": user_agent, "country": None}},
            upsert=True,
        )
        await self.db.analytics_events.insert_one(
            {"event": event, "data": data, "ip": ip, "userAgent": user_agent, "sessionId": session_id, "createdAt": now}
        )

    async def set_visitor_country(self, ip, country) -> None:
        await self.db.visitors.update_one({"ip": ip}, {"$set": {"country": country}})

    @staticmethod
    def _time_filter(field: str, date_from, date_to) -> dict:
        start, end = _range(date_from, date_to)
        cond: dict[str, Any] = {}
        if start:
            cond["$gte"] = start
        if end:
            cond["$lte"] = end
        return {field: cond} if cond else {}

    @staticmethod
    def _clean(doc: dict) -> dict:
        doc.pop("_id", None)
        return doc

    async def chat_count(self) -> int:
        return await self.db.analytics_events.count_documents({"event": "chat_message"})

    async def stats(self, date_from, date_to) -> dict[str, int]:
        base = self._time_filter("createdAt", date_from, date_to)
        count = self.db.analytics_events.count_documents
        return {
            "totalEvents": await count(base),
            "totalVisitors": await self.db.visitors.count_documents({}),
            "cvDownloads": await count({**base, "event": "cv_download"}),
            "chatMessages": await count({**base, "event": "chat_message"}),
            "chipClicks": await count({**base, "event": "chip_click"}),
        }

    async def visitors(self, date_from, date_to, limit=50) -> list[dict]:
        cur = self.db.visitors.find(self._time_filter("lastVisit", date_from, date_to)).sort("lastVisit", -1).limit(limit)
        return [self._clean(d) async for d in cur]

    async def top_questions(self, date_from, date_to, limit=20) -> list[dict]:
        pipeline = [
            {"$match": {"event": "chat_message", **self._time_filter("createdAt", date_from, date_to)}},
            {"$group": {"_id": "$data", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": limit},
        ]
        return [{"data": d["_id"], "count": d["count"]} async for d in self.db.analytics_events.aggregate(pipeline)]

    async def recent_events(self, date_from, date_to, limit=100) -> list[dict]:
        cur = self.db.analytics_events.find(self._time_filter("createdAt", date_from, date_to)).sort("createdAt", -1).limit(limit)
        return [self._clean(d) async for d in cur]

    async def daily_traffic(self, date_from, date_to) -> list[dict]:
        pipeline = [
            {"$match": self._time_filter("createdAt", date_from, date_to)},
            {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$createdAt"}}, "events": {"$sum": 1}}},
            {"$sort": {"_id": 1}},
        ]
        return [{"date": d["_id"], "events": d["events"]} async for d in self.db.analytics_events.aggregate(pipeline)]


async def create_store(mongodb_uri: str, db_name: str) -> Store:
    """MongoStore when a URI is set and reachable; otherwise the in-memory fallback (with a warning)."""
    if mongodb_uri:
        store = MongoStore(mongodb_uri, db_name)
        try:
            await store.init()
            log.info("Connected to MongoDB (database %r)", db_name)
            return store
        except Exception as exc:  # noqa: BLE001 - any connection problem should degrade, not crash
            log.error("MongoDB unavailable (%s). Falling back to in-memory storage; analytics will not persist.", exc)
            await store.close()
    else:
        log.warning("MONGODB_URI not set: running with in-memory storage (analytics reset on restart).")
    mem = MemoryStore()
    await mem.init()
    return mem
