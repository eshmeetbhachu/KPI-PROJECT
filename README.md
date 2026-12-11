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

5. Set up the frontend (in a second terminal, from the project root).
   ```
   cd frontend
   npm install
   ```

## Run

1. Database (if not already running): `docker compose up -d`

2. Backend, from `backend/` with the virtual environment active:
   ```
   uvicorn app.main:app --reload --port 8000
   ```
   Check it works:
   - http://127.0.0.1:8000/health should show `{"status":"ok"}`
   - http://127.0.0.1:8000/health/db should show `{"db":1}`

3. Frontend, from `frontend/`:
   ```
   npm run dev
   ```
   Open http://localhost:5173. The page should say `Backend status: ok`.

## Stop

- Backend and frontend: press `Ctrl+C` in their terminals.
- Database: `docker compose down` (your data is kept in a Docker volume).
