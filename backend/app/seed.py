"""Push the data/ folder content into MongoDB:   python -m app.seed

(The server also does this on every start; this command is for doing it without starting the server.)"""
import asyncio

from .config import get_settings
from .site_data import load_site_files
from .store import MongoStore


async def main() -> None:
    s = get_settings()
    if not s.mongodb_uri:
        raise SystemExit("MONGODB_URI is not set (see .env.example).")
    store = MongoStore(s.mongodb_uri, s.mongodb_db)
    await store.init()
    for key, value in load_site_files(s.data_dir).items():
        await store.put_site(key, value)
        print(f"  synced {key}")
    await store.close()
    print(f"Done. Content is in database '{s.mongodb_db}', collection 'site'.")


if __name__ == "__main__":
    asyncio.run(main())
