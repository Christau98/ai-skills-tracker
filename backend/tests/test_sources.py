from datetime import UTC, datetime, timedelta

import httpx

from app.sources import anthropic, clawhub, feeds, github, hacker_news

NOW = datetime(2026, 12, 30, 12, tzinfo=UTC)
CHANGELOG = b"""<?xml version="1.0"?>
<rss xmlns:content="http://purl.org/rss/1.0/modules/content/" version="2.0"><channel>
<title>Claude Code changelog</title>
<item><title><![CDATA[2.1.358]]></title>
<link>https://code.claude.com/docs/en/changelog#2-1-358</link>
<pubDate>Thu, 24 Dec 2026 06:08:36 GMT</pubDate>
<content:encoded><![CDATA[<ul><li>Check <code>rm</code>, always</li>
<li>Two</li></ul>]]></content:encoded>
</item>
<item><title><![CDATA[2.1.357]]></title>
<link>https://code.claude.com/docs/en/changelog#2-1-357</link>
<pubDate>Wed, 23 Dec 2026 06:09:02 GMT</pubDate></item>
</channel></rss>"""


def repo(**changes):
    return {
        "id": 7,
        "name": "skills",
        "owner": {"login": "someone"},
        "html_url": "https://github.com/someone/skills",
        "description": None,
        "stargazers_count": 42,
        "created_at": "2026-12-20T00:00:00Z",
        "archived": False,
    } | changes


def test_github_skips_archived_and_allows_no_description():
    skills = github.parse({"items": [repo(), repo(id=8, archived=True)]})
    assert [(s.id, s.metric, s.description) for s in skills] == [("github:7", 42, "")]


def test_github_merges_topics_and_sends_token(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "abc")
    requests = []

    def reply(request):
        requests.append(request)
        return httpx.Response(200, json={"items": [repo()]})

    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        assert len(github.fetch(client, NOW)) == 1
    assert requests[0].headers["authorization"] == "Bearer abc"
    assert "created:>=2026-12-16" in requests[1].url.params["q"]


def test_clawhub_reads_milliseconds_and_missing_stats():
    row = {
        "ownerHandle": "steipete",
        "slug": "gifgrep",
        "displayName": "GifGrep",
        "summary": None,
        "stats": {"downloads": 12},
        "createdAt": 1766966400000,
    }
    first, second = clawhub.parse({"items": [row, row | {"stats": {}}]})
    assert first.url == "https://clawhub.ai/steipete/skills/gifgrep"
    assert first.created_at == "2025-12-29T00:00:00+00:00"
    assert (first.metric, second.metric) == (12, None)


def test_clawhub_pages_back_to_14_days_and_keeps_used_skills():
    def row(slug, days_old, downloads):
        created = int((NOW - timedelta(days=days_old)).timestamp() * 1000)
        return {
            "ownerHandle": "o",
            "slug": slug,
            "displayName": slug,
            "stats": {"downloads": downloads},
            "createdAt": created,
        }

    pages = {
        None: {"items": [row("used", 1, 150), row("unused", 1, 3)], "nextCursor": "2"},
        "2": {"items": [], "nextCursor": "3"},  # everything on this page was suspicious
        "3": {"items": [row("busy", 13, 900), row("too-old", 15, 999)], "nextCursor": "4"},
        "4": {"items": [row("older", 16, 999)], "nextCursor": "5"},
    }
    asked = []

    def reply(request):
        params = request.url.params
        if params["sort"] == "downloads":
            return httpx.Response(200, json={"items": [row("famous", 300, 5000)]})
        asked.append(params.get("cursor"))
        return httpx.Response(200, json=pages[params.get("cursor")])

    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        names = [s.name for s in clawhub.fetch(client, NOW)]
    assert names == ["famous", "busy", "used"]
    assert asked == [None, "2", "3", "4"]  # stops at the first page that is all too old


def test_anthropic_falls_back_to_a_safe_link():
    skills = anthropic.parse(
        {
            "plugins": [
                {"name": "b", "homepage": "javascript:alert(1)", "source": "./plugins/b"},
                {"name": "a", "source": {"source": "url", "url": "https://github.com/x/a.git"}},
            ]
        }
    )
    assert [(s.name, s.url) for s in skills] == [
        ("a", "https://github.com/x/a"),
        ("b", anthropic.REPO),
    ]


def test_changelog_versions_stay_separate():
    tips = feeds.parse(feeds.FEEDS[0], CHANGELOG)
    assert [t.title for t in tips] == ["Claude Code 2.1.358", "Claude Code 2.1.357"]
    assert len({t.id for t in tips}) == 2
    assert tips[0].summary == "Check rm, always Two"
    assert tips[0].published_at == "2026-12-24T06:08:36+00:00"


def test_feed_summary_does_not_repeat_the_title():
    content = CHANGELOG.replace(b"<li>Check", b"<li>2.1.358: Check")
    assert feeds.parse(feeds.FEEDS[0], content)[0].summary == "Check rm, always Two"


def test_hacker_news_drops_titles_that_are_not_about_ai():
    hit = {"objectID": "1", "created_at": "2026-12-29T10:00:00Z", "points": 99}
    titles = ["Which skills will you learn?", "A modern SVG editor", "Said it plainly", "AI agents"]
    tips = hacker_news.parse({"hits": [hit | {"title": t} for t in titles]})
    assert [t.title for t in tips] == ["AI agents"]


def test_hacker_news_post_without_link_uses_discussion():
    hit = {
        "objectID": "99",
        "title": "Ask HN: Claude &amp; skills?",
        "created_at": "2026-12-29T10:00:00Z",
        "points": 55,
    }
    tip = hacker_news.parse({"hits": [hit]})[0]
    assert tip.url == "https://news.ycombinator.com/item?id=99"
    assert tip.title == "Ask HN: Claude & skills?"
