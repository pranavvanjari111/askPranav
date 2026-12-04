import itertools
import json

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app.config import ROOT, Settings
from app.main import create_app
from app.site_data import load_guardrails, load_keyword_answers, load_site_files
from app.store import MemoryStore

DATA = ROOT / "data"


@pytest.fixture(scope="session")
def site():
    return load_site_files(DATA)


@pytest.fixture(scope="session")
def guardrails():
    return load_guardrails(DATA)


@pytest.fixture(scope="session")
def keyword_entries():
    return load_keyword_answers(DATA)


def fake_model(text: str):
    return GenericFakeChatModel(messages=itertools.cycle([AIMessage(content=text)]))


def make_settings(**over) -> Settings:
    base = dict(
        mongodb_uri="", openai_api_key="", admin_password="s3cret", data_dir=DATA,
        frontend_dist=ROOT / "does-not-exist", visitor_limit=30, site_model_limit=300,
    )
    base.update(over)
    return Settings(_env_file=None, **base)


@pytest.fixture
def client_factory():
    clients = []

    def build(models=None, **settings):
        client = TestClient(create_app(make_settings(**settings), store=MemoryStore(), models=models))
        client.__enter__()
        clients.append(client)
        return client

    yield build
    for c in clients:
        c.__exit__(None, None, None)


def parse_sse(text: str) -> list[dict]:
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]
