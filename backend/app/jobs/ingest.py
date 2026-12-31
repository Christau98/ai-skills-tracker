"""Fetch every source and write the JSON files the web page reads.

Run from backend/:  python -m app.jobs.ingest

data/latest.json          what the page shows
data/snapshots/DATE.json  that day's stars and downloads, for the later "rising" list
data/first_seen.json      when we first saw items whose source gives no date

Safe to run again: a second run on the same day replaces that day's snapshot.
"""

import json
import logging
import sys
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from app.models import Skill, Tip
from app.sources import SKILL_SOURCES, TIP_SOURCES, clawhub, github

DATA_DIR = Path(__file__).resolve().parents[3] / "data"
TIMEZONE = ZoneInfo("America/Toronto")
NEW_FOR = timedelta(days=14)
MAX_TIPS = 80
# Anyone can publish, so a new skill needs some use before it is worth showing.
MIN_METRIC_WHEN_NEW = {
    github.NAME: github.MIN_STARS_WHEN_NEW,
    clawhub.NAME: clawhub.MIN_DOWNLOADS_WHEN_NEW,
}

log = logging.getLogger("ingest")


def run(
    client: httpx.Client,
    now: datetime,
    data_dir: Path = DATA_DIR,
    skill_sources: dict = SKILL_SOURCES,
    tip_sources: dict = TIP_SOURCES,
) -> bool:
    """Returns False if every source failed. In that case nothing is written."""
    previous = _read(data_dir / "latest.json", {"skills": [], "tips": [], "sources": {}})
    status: dict[str, dict] = {}

    skills = _collect(skill_sources, Skill, previous["skills"], previous, status, client, now)
    tips = _collect(tip_sources, Tip, previous["tips"], previous, status, client, now)
    if not any(s["ok"] for s in status.values()):
        return False

    fresh = {name for name, s in status.items() if s["ok"]}
    first_seen = _read(data_dir / "first_seen.json", {})
    _mark_new(skills, first_seen, fresh, now)
    _write(data_dir / "first_seen.json", first_seen)

    day = now.astimezone(TIMEZONE).date().isoformat()
    metrics = {s.id: s.metric for s in skills if s.metric is not None and s.source in fresh}
    _write(data_dir / "snapshots" / f"{day}.json", metrics)

    _write(
        data_dir / "latest.json",
        {
            "updated_at": now.isoformat(),
            "sources": status,
            "skills": [asdict(s) for s in skills],
            "tips": [asdict(t) for t in _newest_unique(tips)],
        },
    )
    return True


def _collect(sources, model, old_items, previous, status, client, now) -> list:
    """One broken source must not stop the others: it keeps its last good items."""
    items = []
    for name, fetch in sources.items():
        try:
            got = fetch(client, now)
            if not got:
                raise ValueError("no items returned")
        except Exception as error:  # noqa: BLE001 - any failure is contained here
            log.warning("%s failed: %s", name, error)
            got = [model(**item) for item in old_items if item["source"] == name]
            last_ok = previous["sources"].get(name, {}).get("last_ok")
            status[name] = {"ok": False, "last_ok": last_ok}
        else:
            log.info("%s: %d items", name, len(got))
            status[name] = {"ok": True, "last_ok": now.isoformat()}
        items.extend(got)
    return items


def _mark_new(skills: list[Skill], first_seen: dict, fresh: set[str], now: datetime) -> None:
    """Set new_since on recent skills.

    A source's creation date wins. Without one we use the day we first saw the item, except on
    that source's first run: then everything is unseen, so it is recorded as "baseline" instead.
    """
    known_sources = {item_id.split(":", 1)[0] for item_id in first_seen}
    for skill in skills:
        when = skill.created_at
        if when is None:
            if skill.source in fresh and skill.id not in first_seen:
                seen_before = skill.source in known_sources
                first_seen[skill.id] = now.isoformat() if seen_before else "baseline"
            when = first_seen.get(skill.id, "baseline")
        is_new = when != "baseline" and now - datetime.fromisoformat(when) <= NEW_FOR
        used = skill.metric is None or skill.metric >= MIN_METRIC_WHEN_NEW.get(skill.source, 0)
        skill.new_since = when if is_new and used else None


def _newest_unique(tips: list[Tip]) -> list[Tip]:
    by_url: dict[str, Tip] = {}
    for tip in tips:
        kept = by_url.setdefault(tip.id, tip)
        if kept is not tip and tip.discussion_url:  # same article, also on Hacker News
            kept.discussion_url, kept.points = tip.discussion_url, tip.points
    newest = sorted(
        by_url.values(), key=lambda t: datetime.fromisoformat(t.published_at), reverse=True
    )
    return newest[:MAX_TIPS]


def _read(path: Path, default):
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def _write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False, indent=1, sort_keys=path.name != "latest.json")
    path.write_text(text + "\n", "utf-8")


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    headers = {"User-Agent": "ai-skills-tracker (personal, runs once a day)"}
    with httpx.Client(timeout=30, follow_redirects=True, headers=headers) as client:
        if run(client, datetime.now(UTC)):
            return 0
    log.error("Every source failed. Kept the old data.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
