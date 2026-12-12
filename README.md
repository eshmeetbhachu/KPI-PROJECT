# Discussion Threads & Moderation Console

## Requirements

- Docker Desktop (for PostgreSQL)
- Python 3.11 or newer
- Node.js 20 or newer

## Setup

Run these from the project root.

1. Create your `.env` file from the example.

   Windows PowerShell:
   ```
   Copy-Item .env.example .env
   ```
   macOS/Linux:
   ```
   cp .env.example .env
   ```

2. Start the database. It listens on port 5433 on your machine.
   ```
   docker compose up -d
   ```

3. Set up the backend.

   Windows PowerShell:
   ```
   cd backend
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
   If PowerShell refuses to run `Activate.ps1`, run this once and try again:
   `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

   macOS/Linux:
   ```
   cd backend
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. Create the database tables (from `backend/`, with the virtual environment active).
   Safe to run again; it never deletes data.
   ```
   python -m scripts.init_db
   ```
   To start again with an empty database: `docker compose down -v`, then `docker compose up -d` and run this again.

5. Add test data: 2 threads, a reply chain 5 levels deep and a comment with 50 replies.
   Safe to run again; it does nothing if the data is already there.
   ```
   python -m scripts.seed
   ```

6. Set up the frontend (in a second terminal, from the project root).
   ```
   cd frontend
   npm install
   ```

## Run

1. Database (if not already running): `docker compose up -d`

2. Backend, from `backend/` with the virtual environment active:
   ```
   uvicorn app.main:app --reload --port 8000 --timeout-graceful-shutdown 3
   ```
   `--timeout-graceful-shutdown 3` matters: open live streams never end by themselves, so without it
   a reload or Ctrl+C waits forever for them. With it, the server closes them after 3 seconds and browsers reconnect.
   Check it works:
   - http://127.0.0.1:8000/health should show `{"status":"ok"}`
   - http://127.0.0.1:8000/health/db should show `{"db":1}`

3. Frontend, from `frontend/`:
   ```
   npm run dev
   ```
   Open http://localhost:5173. Type a name in "Viewing as", pick a thread, and post.
   To moderate, click Report on a comment, then switch to Moderator and open "Moderation queue" to approve or remove it.

## Try the API

With the backend running, open http://127.0.0.1:8000/docs to see every endpoint and send requests from the browser.

Posting is rate limited: at most 5 posts per person in any 60 seconds. To change this, set
`RATE_LIMIT_POSTS` and `RATE_LIMIT_WINDOW_SECONDS` in `.env` and restart the backend.

## Live updates

New comments, removed comments and moderation changes appear for other viewers without a refresh, using
Server-Sent Events. Every change writes a row to the `events` table in the same transaction. Each open page keeps
one stream open (`GET /threads/{id}/events`, or `GET /moderation/events` on the moderation page), and the server
checks that table for newer events once a second (`EVENTS_POLL_SECONDS`). If the connection drops, the browser
reconnects by itself and sends the last event id it saw, and the server replays everything after it. Events are kept
for 24 hours (`EVENTS_KEEP_HOURS`). A viewer away longer than that gets a "reset" and the page reloads the thread.
The badge next to the title shows "Live" or "Reconnecting...". If your database was created before this feature,
run `python -m scripts.init_db` once from `backend/` to add the `events` table (it keeps all existing data).

## AI check

Every new comment and reply is checked for spam and abuse in the background, so posting is never slowed down.
A flagged comment stays visible and goes into the moderation queue as "AI flagged: <reason>".

- **With a key:** the check uses Google Gemini (free tier). Get a free key at https://aistudio.google.com/apikey
  (sign in with a Google account, then "Create API key"), and put it in `.env` as `GEMINI_API_KEY=...`.
  The model is set by `GEMINI_MODEL` (default `gemini-3.1-flash-lite`). Never commit the key; `.env` is ignored by git.
- **Without a key:** the app still runs and uses a small fake checker that flags comments containing
  "buy now", "free money" or "http://".
- When the backend starts, it prints one line saying which checker is active, e.g. `AI check: Gemini (gemini-3.1-flash-lite)`.
- Gemini gets `AI_CHECK_TIMEOUT_SECONDS` (default 10) to answer and `AI_CHECK_RETRIES` (default 1) extra tries.
  After that, or on any error such as the free-tier limit (429), the check is marked failed. Moderators see failed checks
  under the queue and can click "Check again".
- Tests always use the fake checker and never call Gemini.

## Tests

The database must be running and the tables created. From `backend/`, with the virtual environment active:
```
python -m pytest -v
```
Each test makes its own thread and deletes it afterwards, so your data is not changed.

## Stop

- Backend and frontend: press `Ctrl+C` in their terminals.
- Database: `docker compose down` (your data is kept in a Docker volume).
