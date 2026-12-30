"""Skill repos on GitHub, found by topic. Stars belong to the repo, not to one skill."""

import os
from datetime import datetime, timedelta

import httpx

from app.models import Skill
from app.text import canonical_url, shorten, squash

NAME = "github"
TOPICS = ("claude-skills", "agent-skills", "claude-code-skills")
MIN_STARS_WHEN_NEW = 5


def fetch(client: httpx.Client, now: datetime) -> list[Skill]:
    headers = {"Accept": "application/vnd.github+json"}
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    since = (now - timedelta(days=14)).date().isoformat()

    found: dict[str, Skill] = {}
    for topic in TOPICS:
        for query in (
            f"topic:{topic}",
            f"topic:{topic} created:>={since} stars:>={MIN_STARS_WHEN_NEW}",
        ):
            response = client.get(
                "https://api.github.com/search/repositories",
                params={"q": query, "sort": "stars", "order": "desc", "per_page": 100},
                headers=headers,
            )
            response.raise_for_status()
            for skill in parse(response.json()):
                found[skill.id] = skill
    return list(found.values())


def parse(payload: dict) -> list[Skill]:
    skills = []
    for repo in payload["items"]:
        url = canonical_url(repo["html_url"])
        if repo.get("archived") or not url:
            continue
        skills.append(
            Skill(
                id=f"github:{repo['id']}",  # the numeric id survives a rename
                source=NAME,
                name=repo["name"],
                owner=repo["owner"]["login"],
                url=url,
                description=shorten(squash(repo.get("description"))),
                review="none",
                metric=repo["stargazers_count"],
                created_at=repo["created_at"],
            )
        )
    return skills
