# AI Skills 追蹤

A personal page that shows popular and new AI skills plus AI tips. Updated once a day. Costs $0.
The page text is Cantonese (Traditional Chinese). Fetched descriptions stay in English.

## Status

- [x] Stage 1: static page on GitHub Pages, data as JSON in this repo
- [ ] Stage 2: checks on every pull request, rules on `main`, Dependabot.
      Move the daily data commit to a `data` branch, because the rules will block the bot on `main`
- [ ] Stage 3: FastAPI on Render, Neon Postgres. Import `data/snapshots/`
- [ ] Stage 4: "rising" list, from 7-day star growth
- [ ] Stage 5: move to GCP Cloud Run

Do one stage at a time. Update this list when a stage is done.

## Layout

- `backend/app/sources/`: one module per source, each with `fetch(client, now)`; register in `__init__.py`
- `backend/app/jobs/ingest.py`: runs every source, writes `data/`
- `frontend/src/`: React page. `types.ts` must match `backend/app/models.py`
- `.github/workflows/update-site.yml`: test, fetch, build, commit data, deploy

## Commands

    cd backend
    python3 -m venv .venv && . .venv/bin/activate
    pip install -r requirements-dev.txt
    pytest && ruff check . && ruff format .
    python -m app.jobs.ingest

    cd frontend
    npm ci
    npm run dev
    npm test && npm run build

## Rules

- Fetched text is untrusted. Show it as plain text, never as HTML, and allow only http(s) links.
- Never install or run a skill. Never call one safe: show only what its source says.
- One broken source must not stop the others.
- Do not compare stars with downloads. Rank each source on its own.
- `data/` is written by the bot. Do not edit it by hand, and run `git pull` before starting work.
- Tests use small made-up samples, never the network.
