"""Reads the content files in the data/ folder. This folder is the single source of truth."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# key -> file. These are the "site content" keys: shown on the website and stored in MongoDB.
SITE_FILES: dict[str, str] = {
    "profile": "profile.json",
    "about": "about.json",
    "skills": "skills.json",
    "projects": "projects.json",
    "ai_expertise": "ai_expertise.json",
    "education": "education.json",
    "certifications": "certifications.json",
    "problem_solving": "problem_solving.json",
    "highlights": "highlights.json",
    "chat": "chat.json",
}


def read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def load_site_files(data_dir: Path) -> dict[str, Any]:
    """All site content keys read from the data/ folder."""
    return {key: read_json(data_dir / name) for key, name in SITE_FILES.items()}


def load_guardrails(data_dir: Path) -> dict[str, Any]:
    return read_json(data_dir / "guardrails.json")


def load_keyword_answers(data_dir: Path) -> list[dict[str, Any]]:
    return read_json(data_dir / "keyword_answers.json")


def load_system_prompt_template(data_dir: Path) -> str:
    path = data_dir / "ai" / "system_prompt.md"
    return path.read_text(encoding="utf-8") if path.exists() else ""
