import json
from datetime import UTC, datetime, timedelta

from app.jobs.ingest import run
from app.models import Skill, Tip

NOW = datetime(2026, 12, 30, 12, tzinfo=UTC)


def skill(name, **changes):
    values = {"id": f"s:{name}", "source": "s", "name": name, "owner": "", "url": "https://x.com"}
    return Skill(**(values | {"description": "", "review": "none"} | changes))


def tip(source, url="https://x.com/a", **changes):
    values = {"id": url, "source": source, "title": "t", "url": url, "summary": ""}
    return Tip(**(values | {"published_at": "2026-12-29T00:00:00Z"} | changes))


def broken(client, now):
    raise RuntimeError("down")


def ingest(path, skills, tips=None, now=NOW):
    ok = run(None, now, path, skills, tips or {"t": lambda c, n: [tip("t")]})
    return ok, json.loads((path / "latest.json").read_text())


def test_first_run_is_a_baseline_then_additions_are_new(tmp_path):
    _, first = ingest(tmp_path, {"s": lambda c, n: [skill("a")]})
    assert first["skills"][0]["new_since"] is None

    both = {"s": lambda c, n: [skill("a"), skill("b")]}
    _, second = ingest(tmp_path, both, now=NOW + timedelta(days=1))
    assert [bool(s["new_since"]) for s in second["skills"]] == [False, True]

    _, later = ingest(tmp_path, both, now=NOW + timedelta(days=16))
    assert [bool(s["new_since"]) for s in later["skills"]] == [False, False]


def test_creation_date_wins_over_first_seen(tmp_path):
    dated = [
        skill("old", created_at="2025-01-01T00:00:00Z"),
        skill("new", created_at="2026-12-28T00:00:00Z"),
    ]
    _, data = ingest(tmp_path, {"s": lambda c, n: dated})
    assert [bool(s["new_since"]) for s in data["skills"]] == [False, True]


def test_new_clawhub_skill_needs_some_downloads(tmp_path):
    fresh = {"source": "clawhub", "created_at": "2026-12-28T00:00:00Z"}
    skills = [skill("unused", metric=99, **fresh), skill("used", metric=100, **fresh)]
    _, data = ingest(tmp_path, {"clawhub": lambda c, n: skills})
    assert [bool(s["new_since"]) for s in data["skills"]] == [False, True]


def test_broken_source_keeps_old_items_but_not_in_snapshot(tmp_path):
    ingest(tmp_path, {"s": lambda c, n: [skill("a", metric=5)]})
    ok, data = ingest(tmp_path, {"s": broken}, now=NOW + timedelta(days=1))
    assert ok
    assert [s["name"] for s in data["skills"]] == ["a"]
    assert data["sources"]["s"] == {"ok": False, "last_ok": NOW.isoformat()}
    assert json.loads((tmp_path / "snapshots/2026-12-30.json").read_text()) == {"s:a": 5}
    assert json.loads((tmp_path / "snapshots/2026-12-31.json").read_text()) == {}


def test_nothing_is_written_when_everything_fails(tmp_path):
    assert run(None, NOW, tmp_path, {"s": broken}, {"t": broken}) is False
    assert list(tmp_path.iterdir()) == []


def test_same_article_from_two_sources_appears_once(tmp_path):
    tips = {
        "blog": lambda c, n: [tip("blog")],
        "hn": lambda c, n: [tip("hn", discussion_url="https://hn/1", points=9)],
    }
    _, data = ingest(tmp_path, {"s": lambda c, n: [skill("a")]}, tips)
    assert [(t["source"], t["points"]) for t in data["tips"]] == [("blog", 9)]


def test_snapshot_uses_toronto_date(tmp_path):
    late = datetime(2026, 12, 31, 3, tzinfo=UTC)  # still 30 December in Toronto
    ingest(tmp_path, {"s": lambda c, n: [skill("a", metric=1)]}, now=late)
    assert (tmp_path / "snapshots/2026-12-30.json").exists()
