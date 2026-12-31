# AI Skills 追蹤

A personal page that shows popular and new AI skills plus AI tips. Updated once a day. Costs $0.
The page text is Cantonese (Traditional Chinese). Fetched descriptions stay in English.

## Status

- [x] Stage 1: static page on GitHub Pages, data as JSON in this repo
- [x] Stage 2: checks on every pull request, Dependabot, daily data on the `data` branch.
      Still to do by hand on GitHub: a ruleset on `main`. Then delete the old `data/` from `main`
- [ ] Stage 3: FastAPI on Render, Neon Postgres. Import `snapshots/` from the `data` branch
- [ ] Stage 4: "rising" list, from 7-day star growth
- [ ] Stage 5: move to GCP Cloud Run

Do one stage at a time. Update this list when a stage is done.

## Layout

- `backend/app/sources/`: one module per source, each with `fetch(client, now)`; register in `__init__.py`
- `backend/app/jobs/ingest.py`: runs every source, writes `data/`
- `frontend/src/`: React page. `types.ts` must match `backend/app/models.py`
- `.github/workflows/checks.yml`: tests, on every pull request and before each deploy
- `.github/workflows/update-site.yml`: check, fetch, build, save data, deploy
- `scripts/data-branch.sh`: `load` or `save` the `data` branch

## Commands

    scripts/data-branch.sh load     # get the newest real data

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
- `data/` is written by the bot. Do not edit or commit it by hand.
- Change `main` only through a pull request.
- Tests use small made-up samples, never the network.
