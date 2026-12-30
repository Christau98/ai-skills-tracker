"""ClawHub's public API. Its terms ask us to cache and to link to the original page.

Docs: https://docs.openclaw.ai/clawhub/api
"""

from datetime import UTC, datetime
from urllib.parse import quote

import httpx

from app.models import Skill
from app.text import canonical_url, shorten, squash

NAME = "clawhub"
URL = "https://clawhub.ai/api/v1/skills"


def fetch(client: httpx.Client, now: datetime) -> list[Skill]:
    found: dict[str, Skill] = {}
    for sort in ("downloads", "createdAt"):
        response = client.get(URL, params={"sort": sort, "limit": 100, "nonSuspiciousOnly": "true"})
        response.raise_for_status()
        for skill in parse(response.json()):
            found[skill.id] = skill
    return list(found.values())


def parse(payload: dict) -> list[Skill]:
    skills = []
    for row in payload["items"]:
        owner, slug = row["ownerHandle"], row["slug"]
        stats = row.get("stats")
        downloads = stats.get("downloads") if isinstance(stats, dict) else None
        skills.append(
            Skill(
                id=f"clawhub:{owner}/{slug}",
                source=NAME,
                name=squash(row["displayName"]) or slug,
                owner=owner,
                url=canonical_url(f"https://clawhub.ai/{quote(owner)}/skills/{quote(slug)}"),
                description=shorten(squash(row.get("summary") or row.get("description"))),
                review="not_flagged",
                metric=int(downloads) if isinstance(downloads, int | float) else None,
                created_at=datetime.fromtimestamp(row["createdAt"] / 1000, UTC).isoformat(),
            )
        )
    return skills
