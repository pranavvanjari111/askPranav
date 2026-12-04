"""MongoStore exercised against an in-process MongoDB emulator (mongomock-motor).
This checks our query/aggregation logic; it is not a substitute for a real Atlas cluster."""
import pytest

mongomock_motor = pytest.importorskip("mongomock_motor")

from app.store import MongoStore


@pytest.fixture
async def store():
    s = MongoStore.__new__(MongoStore)
    s.client = mongomock_motor.AsyncMongoMockClient(tz_aware=True)
    s.db = s.client["t"]
    return s


async def test_site_roundtrip(store):
    await store.put_site("profile", {"name": "Pranav"})
    await store.put_site("profile", {"name": "Pranav K"})  # replace, not duplicate
    assert await store.get_site() == {"profile": {"name": "Pranav K"}}


async def test_analytics_flow(store):
    for ev, data in [("page_view", "home"), ("chat_message", "q1"), ("chat_message", "q1"), ("chat_message", "q2"), ("cv_download", None), ("chip_click", "c")]:
        await store.add_event(ev, data, "1.2.3.4", "UA", "sess")
    await store.add_event("page_view", "x", "5.6.7.8", "UA2", None)
    assert await store.stats(None, None) == {"totalEvents": 7, "totalVisitors": 2, "cvDownloads": 1, "chatMessages": 3, "chipClicks": 1}
    assert await store.top_questions(None, None) == [{"data": "q1", "count": 2}, {"data": "q2", "count": 1}]
    assert await store.chat_count() == 3
    visitors = await store.visitors(None, None)
    assert {v["ip"]: v["visitCount"] for v in visitors} == {"1.2.3.4": 6, "5.6.7.8": 1}
    assert all("_id" not in v for v in visitors)
    events = await store.recent_events(None, None)
    assert len(events) == 7 and "_id" not in events[0]
    daily = await store.daily_traffic(None, None)
    assert len(daily) == 1 and daily[0]["events"] == 7
    await store.set_visitor_country("1.2.3.4", "India")
    assert next(v for v in await store.visitors(None, None) if v["ip"] == "1.2.3.4")["country"] == "India"
    assert (await store.stats("2000-01-01", "2000-01-02"))["totalEvents"] == 0
