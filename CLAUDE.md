# CLAUDE.md

Personal monorepo: a Python automation/bot codebase at the root, plus the
`jimbarrett.dev` Angular site under `website/`.

## Python (root)

- Always use `uv` for running Python commands (e.g. `uv run python ...`, `uv run pytest ...`).
- One project, `pyproject.toml` at the root; every package below is a top-level import.
- Tests live in `tests/`, run with `uv run pytest`.

| Path | What it is |
|---|---|
| `telegram_bot/`, `swedish/`, `minecraft/`, `photos/`, `memes/`, `dnd/` | Telegram bot surfaces, one per bot |
| `voice_notes/`, `handwritten_notes/` | Voice notes (local Whisper) and photos of handwritten notes (OpenRouter vision) → Obsidian vault; both on the voice notes bot |
| `remarkable_drive/` | Polls the reMarkable's export folders in Dropbox (`reMarkable/` in the server's app folder) and dispatches by folder; `Notes/` → the handwritten notes pipeline. Also sends kept papers to the tablet. Named for Google Drive, which it used before; the client and its login are `util/dropbox.py` |
| `triage/` | FastAPI backend for the paper-triage app; its UI is the separate `triage` Angular app in `website/projects/triage/` |
| `tapestry/` | Daily news-tapestry generator; writes SVG panels to Bunny storage (`util/bunny_storage.py`), rendered by the tapestry page in `website/` |
| `content_screening/` | Paper discovery/screening pipeline feeding `triage/` |
| `advent_of_code/`, `project_euler/` | Puzzle solutions; exported to JSON at site build time by `website/build-scripts/process-puzzles.js`. AoC inputs live under `data_path("aoc_inputs")`, gitignored |
| `llm/`, `agents/`, `util/` | Shared helpers |

## Runtime data

The SQLite databases and state files the bots write (`content_screening.db`,
`flashcards.db`, `dnd.db`, `memes/recent_templates.json`) are
**not** part of the checkout. Resolve their paths through `util.paths`
(`data_path`, `sqlite_url`) rather than relative to the cwd or `__file__`.

`JIMBARRETT_DATA_DIR` points that at a stable location; the server sets it so the
deploy clone stays disposable. Unset — dev and tests — everything resolves to the
repo root, exactly where these files have always lived. Alembic honours the same
variable via each `migrations/env.py`, so migrations and the app never disagree
about which file they mean.

## Website (`website/`)

Angular 21 SPA served by Bunny (storage zone + CDN). See `website/CLAUDE.md` for the full
picture — content pipeline, routing, deploy. Node is managed via nvm, so npm/ng are
only on PATH in an nvm-activated shell.

## The cross-cutting bit

Two features span both halves of this repo, and their contracts are the thing most
likely to break:

- **triage** — `triage/schemas.py` (FastAPI response models) ↔ `website/projects/triage/src/app/models/paper.model.ts`
- **tapestry** — the panel JSON written by `tapestry/storage.py` ↔ `website/src/app/core/models/tapestry.interface.ts`

Each side still **deploys on its own**, so the two can briefly skew even though they
land in one commit. Keep frontend reads of API fields defensive.

- **triage** is deployed by hand on the home server with `deploy/deploy.sh`: it restarts
  the systemd backend and rebuilds the static UI that Caddy serves on the tailnet.
- **tapestry**'s page ships with the site: Forgejo Actions → Bunny on merge to main.

## Builds

CI is Forgejo Actions (`.forgejo/workflows/`), on a runner on the home server. `pr.yml`
lints and builds the website and runs the Python tests on every pull request.
`deploy-site.yml` deploys the site on a merge to main that touches `website/**`,
`advent_of_code/**` or `project_euler/**` (the puzzles page is built from the last two).
A change to `website/projects/triage/` does trigger a site deploy, but the triage app
isn't part of it. Merging never deploys the Python side.
