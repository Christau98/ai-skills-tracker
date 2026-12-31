"""ClawHub's public API. Its terms ask us to cache and to link to the original page.

Docs: https://docs.openclaw.ai/clawhub/api
"""

from datetime import UTC, datetime, timedelta
from urllib.parse import quote

import httpx

from app.models import Skill
from app.text import canonical_url, shorten, squash

NAME = "clawhub"
URL = "https://clawhub.ai/api/v1/skills"
MIN_DOWNLOADS_WHEN_NEW = 100
MAX_NEW = 100
MAX_PAGES = 60  # about 14 days needs 35; the limit only stops a runaway loop


def fetch(client: httpx.Client, now: datetime) -> list[Skill]:
    popular = parse(_get(client, sort="downloads", limit=100))
    return list({skill.id: skill for skill in popular + _new_and_used(client, now)}.values())


def _new_and_used(client: httpx.Client, now: datetime) -> list[Skill]:
    """Read back through the newest skills to 14 days ago, and keep the most downloaded.

    Hundreds are published every day and most are never used, so one page is not enough.
    """
    since = now - timedelta(days=14)
    kept: list[Skill] = []
    cursor = None
    for _ in range(MAX_PAGES):
        payload = _get(client, sort="createdAt", limit=200, cursor=cursor)
        page = parse(payload)
        recent = [s for s in page if datetime.fromisoformat(s.created_at) >= since]
        kept += [s for s in recent if (s.metric or 0) >= MIN_DOWNLOADS_WHEN_NEW]
        cursor = payload.get("nextCursor")
        # A page can be empty, because suspicious skills are removed from it: keep going then.
        if not cursor or (page and not recent):
            break
    return sorted(kept, key=lambda s: s.metric, reverse=True)[:MAX_NEW]


def _get(client: httpx.Client, **params) -> dict:
    params = {"nonSuspiciousOnly": "true"} | {k: v for k, v in params.items() if v is not None}
    response = client.get(URL, params=params)
    response.raise_for_status()
    return response.json()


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
