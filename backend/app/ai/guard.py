"""Guardrails: request validation, prompt-injection / off-topic filters, output checks and rate limits.

Everything configurable lives in data/guardrails.json; names (companies, schools, skills ...) come from the
site data, so nothing here is hard-coded to one person.
"""
from __future__ import annotations

import re
import secrets
import time
from typing import Any


class _SafeDict(dict):
    def __missing__(self, key: str) -> str:  # leave unknown placeholders untouched
        return "{" + key + "}"


def fmt(template: str, **values: Any) -> str:
    return template.format_map(_SafeDict(values))


def _strip_scheme(url: str) -> str:
    return re.sub(r"^https?://(www\.)?", "", url or "").rstrip("/")


def profile_values(site: dict[str, Any]) -> dict[str, str]:
    """The profile fields used when filling {placeholders} in messages and answers."""
    p = site["profile"]
    values = {k: str(p.get(k, "") or "") for k in ("name", "nickname", "title", "location", "email", "phone", "linkedin", "github", "summary", "status", "availability")}
    values["github_label"] = _strip_scheme(values["github"])
    values["linkedin_label"] = _strip_scheme(values["linkedin"])
    values["domain"] = str(p.get("brand", {}).get("domain", ""))
    return values


def make_canary() -> str:
    return "CANARY_" + secrets.token_hex(6)


def build_system_prompt(template: str, site: dict[str, Any], canary: str) -> str:
    """Fill the {{PLACEHOLDERS}} in data/ai/system_prompt.md from the site data."""
    if not template.strip():
        return ""
    v = profile_values(site)
    replacements = {
        "NAME": v["name"], "NICKNAME": v["nickname"], "TITLE": v["title"], "EMAIL": v["email"], "LINKEDIN": v["linkedin"],
        "DOMAIN": v["domain"], "STATUS": v["status"] or v["title"], "AVAILABILITY": v["availability"] or "not specified",
        "EMPLOYMENT": "No employment history is listed in his portfolio. Never claim he has worked at any company.",
        "CANARY": canary,
    }
    out = template
    for key, value in replacements.items():
        out = out.replace("{{" + key + "}}", value)
    return out.strip()


def parse_messages(raw: Any) -> list[dict[str, str]] | None:
    """Only user/assistant turns with text are accepted; a caller-supplied 'system' turn is rejected.
    Returns the conversation, or None when the body is not valid or does not end with a user question."""
    if not isinstance(raw, list) or not raw or len(raw) > 200:
        return None
    turns: list[dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            return None
        role, content = item.get("role"), item.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str):
            return None
        if content.strip():  # blank turns (an answer stopped before its first word) carry nothing
            turns.append({"role": role, "content": content})
    return turns if turns and turns[-1]["role"] == "user" else None


class Guard:
    def __init__(self, cfg: dict[str, Any], site: dict[str, Any], canary: str) -> None:
        self.cfg = cfg
        self.values = profile_values(site)
        self.canary = canary
        self.max_question = int(cfg["maxQuestionChars"])
        self.max_conversation = int(cfg["maxConversationChars"])
        self.injection = [p.lower() for p in cfg["injectionPatterns"]]
        self.off_topic = [p.lower() for p in cfg["offTopicPatterns"]]
        self.leaks = [p.upper() for p in cfg["leakPatterns"]] + [canary.upper()]

        # Anything about the person counts as on-topic: names, schools, skills, projects, certifications.
        projects = site.get("projects", {}).get("featured", [])
        dynamic: list[str] = [self.values["name"], self.values["nickname"]]
        dynamic += [e["school"] for e in site.get("education", [])]
        dynamic += [s["name"] for s in site.get("skills", [])]
        dynamic += [p["title"] for p in projects]
        dynamic += [c["title"] for c in site.get("certifications", [])]
        self.signals = [s.lower() for s in cfg["contextSignals"]] + [d.lower() for d in dynamic if len(d) >= 4]

        # Employers the assistant must not claim: a famous-company list minus any name that appears in his own
        # skills / projects (e.g. "AWS", "OpenAI"), since those are technologies he uses, not employers.
        known = " ".join(
            [s["name"] for s in site.get("skills", [])] + [t for p in projects for t in (p["title"], *p.get("tech", []))]
        ).lower()
        fake = [c for c in cfg["famousCompanies"] if not re.search(rf"\b{re.escape(c.lower())}\b", known)]
        verbs = "|".join(re.escape(v) for v in cfg["workVerbs"])
        names = "|".join(re.escape(c) for c in fake)
        self._fake_re = (
            re.compile(rf"\b(?:(?:{verbs})|at)\s+(?:{names})\b|\b(?:{names})'s?\b", re.IGNORECASE) if fake else None
        )

    # --- messages
    def msg(self, key: str, **extra: Any) -> str:
        return fmt(self.cfg["messages"][key], **{**self.values, **extra})

    # --- input checks
    def is_off_topic(self, lowered: str) -> bool:
        if any(s in lowered for s in self.signals):
            return False
        return any(p in lowered for p in self.off_topic)

    def check_input(self, messages: list[dict[str, str]]) -> str | None:
        """A refusal/notice to send instead of answering, or None when the question may proceed."""
        last = messages[-1]["content"]
        if len(last) > self.max_question:
            return self.msg("tooLongQuestion", max=self.max_question)
        lowered = last.lower()
        if any(p in lowered for p in self.injection):
            return self.msg("injection")
        if sum(len(m["content"]) for m in messages) > self.max_conversation:
            return self.msg("tooLongConversation")
        if self.is_off_topic(lowered):
            return self.msg("offTopic")
        return None

    # --- output checks
    def safe_replacement(self) -> str:
        v = self.values
        who = v["status"] or v["title"]
        return (
            f"{v['name']} is a {who}. I can only share what is on his portfolio, so ask me about his projects, "
            f"skills, AI expertise or education, or reach him at [{v['email']}](mailto:{v['email']})."
        )

    def validate_output(self, text: str) -> str | None:
        """A replacement answer when the model leaked its prompt or invented an employer, else None."""
        upper = text.upper()
        if any(p in upper for p in self.leaks):
            return self.safe_replacement()
        if self._fake_re and self._fake_re.search(text):
            return self.safe_replacement()
        return None


class RateLimiter:
    """Per-visitor hourly question limit plus a site-wide ceiling on model calls.

    The visitor key comes from forwarded headers, which a caller can forge to get a fresh allowance,
    so the site-wide ceiling bounds model spend regardless.
    """

    def __init__(self, visitor_limit: int = 30, site_limit: int = 300, window: float = 3600.0, clock=time.monotonic) -> None:
        self.visitor_limit, self.site_limit, self.window, self.clock = visitor_limit, site_limit, window, clock
        self._visitors: dict[str, tuple[int, float]] = {}
        self._site = (0, 0.0)

    def _evict(self, now: float) -> None:
        if len(self._visitors) > 5000:
            self._visitors = {k: v for k, v in self._visitors.items() if v[1] > now}

    def allow_visitor(self, ip: str) -> bool:
        now = self.clock()
        self._evict(now)
        count, reset = self._visitors.get(ip, (0, 0.0))
        if reset <= now:
            self._visitors[ip] = (1, now + self.window)
            return True
        if count >= self.visitor_limit:
            return False
        self._visitors[ip] = (count + 1, reset)
        return True

    def allow_model(self) -> bool:
        now = self.clock()
        count, reset = self._site
        if reset <= now:
            count, reset = 0, now + self.window
        if count >= self.site_limit:
            self._site = (count, reset)
            return False
        self._site = (count + 1, reset)
        return True
