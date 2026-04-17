# Reddit Research → Markdown Study Guide

Local web app that scrapes Reddit on a configurable topic and uses Claude to synthesize the results into a markdown study guide.

## Stack
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy + SQLite, PRAW (Reddit), Anthropic SDK (with prompt caching).
- **Frontend:** React + Vite + TypeScript, TanStack Query.

## One-time setup

### 1. Reddit credentials
1. Go to https://www.reddit.com/prefs/apps and click **create another app…**.
2. Pick **script**, set redirect URI to `http://localhost:8000` (it's unused but required).
3. Copy the `client_id` (under the app name) and `secret`.

### 2. Anthropic API key
Grab one from https://console.anthropic.com/settings/keys.

### 3. Backend env
```bash
cd backend
cp .env.example .env
# Edit .env with REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USER_AGENT, ANTHROPIC_API_KEY
```

### 4. Install backend deps
Using [uv](https://docs.astral.sh/uv/) (recommended):
```bash
cd backend
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]"
```
Or with plain pip:
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 5. Install frontend deps
```bash
cd frontend
pnpm install   # or: npm install
```

## Run

Two terminals:

**Backend** (`http://localhost:8000`):
```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

**Frontend** (`http://localhost:5173`):
```bash
cd frontend
pnpm dev   # or: npm run dev
```

Open http://localhost:5173.

## Workflow

1. **New research** → enter a topic (e.g. "code review skills"), subreddits, optional keywords and usernames, and limits.
2. **Start scrape** → PRAW collects posts + top comments into SQLite.
3. **Generate study guide** → Claude reads the corpus and writes the markdown guide.
4. **Download .md** → save to disk or copy to your notes.

## Tests
```bash
cd backend
source .venv/bin/activate
pytest
```

## Project layout
```
backend/
  app/
    main.py             FastAPI entrypoint
    config.py           env settings
    db.py               SQLAlchemy setup
    models.py           ORM: Research, Post, Comment, ScrapeJob, Synthesis
    schemas.py          Pydantic request/response
    reddit_client.py    PRAW scraping
    synth.py            Claude synthesis (with prompt caching)
    crud.py             upsert + corpus loader
    routes/             FastAPI routers
  data/                 SQLite + generated .md files
  tests/                pytest

frontend/
  src/
    main.tsx / App.tsx
    api/client.ts       typed fetch wrapper
    pages/              ResearchList, ResearchDetail, ExportView
    components/         TagInput, JobProgress, MarkdownPreview
```
