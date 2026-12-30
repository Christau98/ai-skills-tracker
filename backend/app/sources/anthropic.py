"""Anthropic's official plugin list. It has no popularity numbers and no dates."""

from datetime import datetime

import httpx

from app.models import Skill
from app.text import canonical_url, shorten, squash

NAME = "anthropic"
REPO = "https://github.com/anthropics/claude-plugins-official"
URL = (
    "https://raw.githubusercontent.com/anthropics/claude-plugins-official"
    "/main/.claude-plugin/marketplace.json"
)


def fetch(client: httpx.Client, now: datetime) -> list[Skill]:
    response = client.get(URL)
    response.raise_for_status()
    return parse(response.json())


def parse(payload: dict) -> list[Skill]:
    skills = []
    for plugin in payload["plugins"]:
        source = plugin.get("source")
        source_url = source.get("url") if isinstance(source, dict) else None
        url = canonical_url(plugin.get("homepage")) or canonical_url(source_url) or REPO
        skills.append(
            Skill(
                id=f"anthropic:{plugin['name']}",
                source=NAME,
                name=plugin.get("displayName") or plugin["name"],
                owner=(plugin.get("author") or {}).get("name", ""),
                url=url.removesuffix(".git"),
                description=shorten(squash(plugin.get("description"))),
                review="listed",
            )
        )
    return sorted(skills, key=lambda s: s.name.lower())
