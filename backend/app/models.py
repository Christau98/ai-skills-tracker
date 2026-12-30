"""The two things the app tracks. Every source returns lists of these."""

from dataclasses import dataclass


@dataclass
class Skill:
    id: str  # stable and unique, e.g. "github:12345"
    source: str
    name: str
    owner: str
    url: str
    description: str
    review: str  # "none" | "listed" | "not_flagged": what the source says, never "safe"
    metric: int | None = None  # stars or downloads; None if the source has no such number
    created_at: str | None = None  # ISO date-time, if the source gives one
    new_since: str | None = None  # filled in by the ingest job


@dataclass
class Tip:
    id: str
    source: str
    title: str
    url: str
    summary: str
    published_at: str
    discussion_url: str | None = None
    points: int | None = None
