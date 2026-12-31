"""Tips from RSS and Atom feeds. To add a feed, add one line to FEEDS."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

import feedparser
import httpx

from app.models import Tip
from app.text import canonical_url, html_to_text, shorten


@dataclass(frozen=True)
class Feed:
    name: str
    url: str
    limit: int
    title_prefix: str = ""
    keep_fragment: bool = False  # the changelog's entries differ only after the "#"


FEEDS = (
    Feed(
        "claude_code",
        "https://code.claude.com/docs/en/changelog/rss.xml",
        limit=15,
        title_prefix="Claude Code ",
        keep_fragment=True,
    ),
    Feed("simon_willison", "https://simonwillison.net/atom/everything/", limit=20),
    Feed("openai", "https://openai.com/news/rss.xml", limit=15),
)


def fetcher(feed: Feed) -> Callable[[httpx.Client, datetime], list[Tip]]:
    def fetch(client: httpx.Client, now: datetime) -> list[Tip]:
        response = client.get(feed.url)
        response.raise_for_status()
        return parse(feed, response.content)

    return fetch


def parse(feed: Feed, content: bytes) -> list[Tip]:
    tips = []
    for entry in feedparser.parse(content).entries:
        url = canonical_url(entry.get("link"), keep_fragment=feed.keep_fragment)
        when = entry.get("published_parsed") or entry.get("updated_parsed")
        if not url or not when:
            continue
        body = entry.get("summary") or (entry.get("content") or [{}])[0].get("value", "")
        title = html_to_text(entry.get("title"))
        summary = html_to_text(body).removeprefix(title).lstrip(" :-")
        tips.append(
            Tip(
                id=url,
                source=feed.name,
                title=feed.title_prefix + title,
                url=url,
                summary=shorten(summary),
                published_at=datetime(*when[:6], tzinfo=UTC).isoformat(),
            )
        )
    tips.sort(key=lambda t: t.published_at, reverse=True)
    return tips[: feed.limit]
