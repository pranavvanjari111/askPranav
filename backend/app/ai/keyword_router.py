"""Keyword router: deterministic, instant answers for clear-cut questions (contact, CV, skills, projects ...).
No model call. Entries live in data/keyword_answers.json; answers are filled from the site data."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable

from .guard import fmt, profile_values

SKILL_LABELS = {"language": "Languages", "framework": "Frameworks", "database": "Databases", "tool": "Tools"}


@dataclass(frozen=True)
class Match:
    category: str
    response: str


def _hit(lowered: str, keyword: str) -> bool:
    # very short keywords ("cv", "ai", "dsa") must match whole words, or "cv" would fire inside "recovery"
    if len(keyword) <= 3 and keyword.isalnum():
        return re.search(rf"\b{re.escape(keyword)}\b", lowered) is not None
    return keyword in lowered


class KeywordRouter:
    def __init__(self, entries: list[dict[str, Any]], site: dict[str, Any]) -> None:
        self.site = site
        self.values = profile_values(site)
        self._builtins: dict[str, Callable[[], str]] = {
            "about": self._about, "skills": self._skills, "projects": self._projects, "ai_expertise": self._ai_expertise,
            "education": self._education, "certifications": self._certifications,
            "problem_solving": self._problem_solving, "metrics": self._metrics, "why_hire": self._why_hire,
        }
        self.entries: list[tuple[dict[str, Any], list[str]]] = []
        for entry in entries:
            required = entry.get("requires")
            if required and not self.values.get(required):
                continue  # e.g. a phone answer is skipped when no phone number is set
            keywords = [fmt(k, **self.values).lower() for k in entry["keywords"]]
            self.entries.append((entry, keywords))

    def route(self, query: str) -> Match | None:
        lowered = query.lower()
        for entry, keywords in self.entries:
            if any(_hit(lowered, k) for k in keywords):
                return Match(entry["category"], self._render(entry))
        return None

    def _render(self, entry: dict[str, Any]) -> str:
        if "builtin" in entry:
            return self._builtins[entry["builtin"]]()
        return fmt(entry["response"], **self.values)

    # --- answers built from the data files, one per portfolio section
    def _about(self) -> str:
        v, about = self.values, self.site["about"]
        goals = "\n".join(f"- {g}" for g in about["careerGoals"])
        return (
            f"**{v['name']}** — {v['title']}.\n\n" + "\n\n".join(about["introduction"]) + "\n\n" + "\n\n".join(about["summary"])
            + f"\n\n**Career goals**\n{goals}"
        )

    def _skills(self) -> str:
        groups: dict[str, list[str]] = {}
        for s in self.site["skills"]:
            groups.setdefault(s["category"], []).append(s["name"])
        rows = [f"{self.values['name']}'s technical skills:\n"]
        for cat, label in SKILL_LABELS.items():
            if cat in groups:
                rows.append(f"**{label}:** " + ", ".join(groups[cat]))
        return "\n\n".join(rows)

    def _projects(self) -> str:
        projects = self.site["projects"]["featured"]
        rows = [f"{self.values['name']}'s {len(projects)} major projects:\n"]
        for p in projects:
            title = f"[{p['title']}]({p['repoUrl']})" if p.get("repoUrl") else p["title"]
            rows.append(f"**{title}**\n{p['description']}\n*Tech:* {', '.join(p['tech'])}")
        return "\n\n".join(rows)

    def _ai_expertise(self) -> str:
        rows = [f"{self.values['name']}'s AI expertise:\n"]
        for item in self.site["ai_expertise"]:
            rows.append(f"**{item['title']}** — {item['description']}")
        return "\n\n".join(rows)

    def _education(self) -> str:
        rows = [f"{self.values['name']}'s academic background:\n"]
        for e in self.site["education"]:
            score = f" · {e['score']}" if e.get("score") else ""
            rows.append(f"**{e['school']}** ({e['year']}{score})\n{e['degree']}")
        return "\n\n".join(rows)

    def _certifications(self) -> str:
        rows = [f"{self.values['name']}'s certifications:\n"]
        rows += [f"- **{c['title']}** — {c['issuer']}" + (f" · {c['note']}" if c.get("note") else "") for c in self.site["certifications"]]
        return "\n".join(rows)

    def _problem_solving(self) -> str:
        ps = self.site["problem_solving"]
        rows = [ps["summary"], ""]
        rows += [f"- **[{p['name']}]({p['url']})** (@{p['handle']}) — {p['stat']} {p['statLabel']}" for p in ps["platforms"]]
        rows += ["", "**DSA topics:** " + ", ".join(ps["topics"])]
        return "\n".join(rows)

    def _metrics(self) -> str:
        rows = [f"{self.values['name']} in numbers:\n", "| Metric | Value | Context |", "|--------|-------|---------|"]
        rows += [f"| {h['label']} | {h['metric']} | {h['context']} |" for h in self.site["highlights"]]
        return "\n".join(rows)

    def _why_hire(self) -> str:
        v = self.values
        points = [f"- **{h['metric']}** — {h['label']} ({h['context']})" for h in self.site["highlights"][:3]]
        return f"**Why {v['name']}?** The short version:\n\n" + "\n".join(points) + (
            f"\n\nHe combines full-stack development with hands-on Generative AI and agentic AI projects. "
            f"{v['availability']}. Reach him at [{v['email']}](mailto:{v['email']})."
        )
