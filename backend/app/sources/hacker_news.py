"""Hacker News stories, through Algolia's search. A points threshold cuts the noise."""

import re
from datetime import datetime, timedelta

import httpx

from app.models import Tip
from app.text import canonical_url, html_to_text

NAME = "hacker_news"
URL = "https://hn.algolia.com/api/v1/search_by_date"
QUERIES = (("claude code", 30), ("agent skills", 10), ("AI agents", 80))  # words, minimum points

# Algolia also matches loosely related words, so the title itself must be about AI.
ABOUT_AI = re.compile(
    r"\b(ai|agents?|agentic|llms?|gpt|claude|anthropic|openai|codex|gemini|deepseek|copilot|mcp"
    r"|opus|sonnet|haiku|prompts?|prompting)\b",
    re.IGNORECASE,
)


def fetch(client: httpx.Client, now: datetime) -> list[Tip]:
    since = int((now - timedelta(days=14)).timestamp())
    found: dict[str, Tip] = {}
    for words, points in QUERIES:
        response = client.get(
            URL,
            params={
                "query": words,
                "tags": "story",
                "numericFilters": f"points>={points},created_at_i>={since}",
                "hitsPerPage": 20,
            },
        )
        response.raise_for_status()
        for tip in parse(response.json()):
            found[tip.id] = tip
    return list(found.values())


def parse(payload: dict) -> list[Tip]:
    tips = []
    for hit in payload["hits"]:
        title = html_to_text(hit["title"])
        if not ABOUT_AI.search(title):
            continue
        discussion = f"https://news.ycombinator.com/item?id={hit['objectID']}"
        url = canonical_url(hit.get("url")) or discussion  # "Ask HN" posts have no link
        tips.append(
            Tip(
                id=url,
                source=NAME,
                title=title,
                url=url,
                summary="",
                published_at=hit["created_at"],
                discussion_url=discussion,
                points=hit["points"],
            )
        )
    return tips
