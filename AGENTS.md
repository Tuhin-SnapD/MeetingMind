# AGENTS.md

Working notes for coding agents (and humans) changing MeetingMind. CONTRIBUTING.md covers the human side; this file covers what an agent needs before editing.

## What this repo is

MeetingMind is a local-first meeting assistant: a FastAPI backend (`backend/`) and a React frontend (`frontend/`). It transcribes meetings, generates structured minutes, and surfaces email and Microsoft Teams items. Credentials stay on the user's machine; the user brings their own provider keys.

Two things are deliberately true today and must stay true in anything you write:

- The streaming pipeline uses local **faster-whisper**. The AssemblyAI and Deepgram clients exist but are **not** wired into the WebSocket flow. Do not describe them as working.
- The automated suite currently covers todo list ordering. Do not claim broader coverage or call a change verified because it compiles.

## Setup, run

```bash
cp backend/.env.example backend/.env      # add at least one AI provider key
docker compose up --build                 # backend + frontend

# or run the two halves directly
cd backend && python -m venv venv && source venv/bin/activate && pip install -r requirements.txt && uvicorn app.main:app --reload
cd frontend && npm install && npm run dev
```

Most UI work needs no real provider keys: MeetingMind falls back to demo data when Microsoft Graph is unavailable.

## Where things live

- `backend/app/main.py` - FastAPI app and router wiring.
- `backend/app/api/` - HTTP routes (meetings, transcription, minutes, email, Teams, Jira).
- `backend/app/services/` - transcription, summarisation, minute generation.
- `backend/app/integrations/` - Microsoft Graph, Jira, AI provider clients.
- `backend/app/models/`, `backend/app/database.py` - persistence.
- `frontend/src/` - React app; the meeting view and minutes view are the core screens.
- `docs/` - roadmap and provider notes.

## Rules

1. Never commit keys, tokens or `.env` files. Configuration comes from the environment.
2. Provider clients degrade gracefully: a missing key disables the feature with a clear message, never a stack trace in the UI.
3. Keep the local-first promise: no telemetry, and no data leaving the machine except to the provider the user configured.
4. When you add behaviour, say in the pull request how you verified it by running the stack (what you clicked, what you expected, what you saw). Run the relevant regression tests when they cover your change.
5. If you add tests, say so in the README; a small honest suite beats a claim.

## Style

- Python: keep the existing module layout and naming; dependencies are pinned in `backend/requirements.txt`, so a new dependency needs a reason.
- Frontend: React function components, existing CSS conventions.
- Commits: imperative subject, body explains the user-visible behaviour.
