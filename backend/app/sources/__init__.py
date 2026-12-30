"""Every source is a function (client, now) -> list. Register new ones here."""

from app.sources import anthropic, clawhub, github, hacker_news
from app.sources.feeds import FEEDS, fetcher

SKILL_SOURCES = {
    github.NAME: github.fetch,
    clawhub.NAME: clawhub.fetch,
    anthropic.NAME: anthropic.fetch,
}
TIP_SOURCES = {feed.name: fetcher(feed) for feed in FEEDS} | {hacker_news.NAME: hacker_news.fetch}
