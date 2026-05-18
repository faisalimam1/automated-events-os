# Girl Geeks Event OS

**AI-powered Event Lifecycle Automation Platform** built for women-in-tech communities.

Automates the full hackathon lifecycle: content generation, team submissions, AI scoring, plagiarism detection, and an admin dashboard — all on free-tier infrastructure.

> **v0.2 highlights** — multi-model judging with disagreement flags, RAG-based judge assistant, cross-event semantic search, mentor matchmaking, live SSE/WebSocket status, public leaderboard with freeze mode, email/password + Google OAuth + password reset, slowapi rate limits, magic-byte upload validation, structured JSON logs with request IDs, audit log for every privileged action, arq background workers, Alembic migrations, Postgres + pgvector path, optional speaker diarization + slide-image OCR, inclusive-language linter, Slack/Discord broadcasts, i18n-ready frontend, accessible Tailwind UI, GitHub Actions CI, pytest scaffold.

---

## Features

| Feature | Details |
|---------|---------|
| **AI Content Generation** | Event descriptions, email copy, social posts, agenda — via Groq (Llama 3.3 70B) |
| **Flyer Generation** | HTML flyers rendered from templates using AI-generated content |
| **Team Submissions** | PPT + demo video upload with file validation |
| **Automated Extraction** | Slide text via `python-pptx`; video transcribed locally via Whisper (no API cost) |
| **AI Evaluation** | 6-criterion rubric scoring with reasoning, rule-based + semantic adjustments |
| **Judge Override** | Any AI score can be overridden per-criterion; final score recomputes automatically |
| **Similarity Detection** | Pairwise cosine similarity — flags plagiarism across PPT, transcript, and combined text |
| **Orchestrator** | Plugin-based pipeline coordinator with hooks for Google Forms/Sheets (ready to implement) |
| **Admin Dashboard** | Leaderboard, submission tracker, evaluation viewer, similarity report |
| **Participant Portal** | Submission form + live status tracking with auto-polling |

---

## Tech Stack

**Backend:** Python 3.11 · FastAPI · SQLModel (SQLite) · Groq API · sentence-transformers · Whisper · python-pptx

**Frontend:** React 18 · Vite · Tailwind CSS · React Router v6

**Deploy:** Render (backend) · Vercel (frontend) — both free tier

---

## Project Structure

```
GirlGeeks/
├── app/
│   ├── main.py                    # FastAPI app, CORS, router registration
│   ├── routes/                    # content, flyer, submission, evaluation, similarity, orchestrator
│   ├── services/
│   │   ├── content_agent.py       # Groq content generation
│   │   ├── extraction_service.py  # PPT text + Whisper transcription
│   │   ├── evaluation_agent.py    # AI scoring (Groq + rules + embeddings)
│   │   ├── similarity.py          # Pairwise plagiarism detection
│   │   ├── orchestrator.py        # Pipeline coordinator + plugin system
│   │   └── notification_service.py # Gmail SMTP admin notifications
│   ├── models/                    # event, submission, evaluation, similarity
│   └── utils/database.py          # SQLite engine + session
├── templates/flyer.html           # Event flyer template
├── data/submissions/              # Uploaded files (per-team folders)
├── frontend/
│   └── src/
│       ├── api/client.js          # All API calls in one place
│       ├── components/            # Layout, StatusBadge, ScoreBar
│       ├── pages/participant/     # Submit, TrackSubmission
│       └── pages/admin/           # Dashboard, Submissions, EvaluationView, SimilarityView
├── requirements.txt
└── .env.example
```

---

## Evaluation Rubric

Each submission is scored across 6 criteria (0–10 each):

| Criterion | What it measures |
|-----------|-----------------|
| Innovation | Originality and creativity of the idea |
| Problem-Solution Fit | Does the solution address the stated problem? |
| Technical Depth | Quality of implementation and tools used |
| Presentation Clarity | Structure and clarity of the slide deck |
| Feasibility & Impact | Realism and real-world value |
| Demo Quality | Video confidence, clarity, and completeness |

**Scoring pipeline:**
```
AI raw total (out of 60)
  → normalized to 100
  → rule-based adjustment (slide count, transcript length):  ±5
  → semantic consistency (PPT vs video, via embeddings):     ±3
  → clamped to [0, 100]
  → final_score
```

Judges can override any criterion individually. Final score recomputes automatically.

---

## Setup

**Prerequisites:** Python 3.11+, Node.js 18+, `ffmpeg` on PATH (required by Whisper)

```bash
# 1. Clone and install backend
git clone <repo-url>
cd GirlGeeks
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env — add GROQ_API_KEY (free at https://console.groq.com)

# 3. Start backend
uvicorn app.main:app --reload
# API docs available at: http://localhost:8000/docs

# 4. Start frontend (new terminal)
cd frontend
npm install
npm run dev
# App available at: http://localhost:5173
```

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/generate-content` | Generate event content (AI) |
| `POST` | `/api/v1/generate-flyer` | Generate HTML flyer |
| `POST` | `/api/v1/submit` | Submit PPT + video |
| `GET`  | `/api/v1/submissions` | List all submissions |
| `GET`  | `/api/v1/evaluations/{submission_id}` | Get evaluation result |
| `PATCH`| `/api/v1/evaluations/{submission_id}` | Judge score override |
| `POST` | `/api/v1/similarity/check/{event}` | Run similarity check |
| `GET`  | `/api/v1/similarity/{event}/flagged` | Flagged pairs only |
| `GET`  | `/api/v1/pipeline/event/{event}` | All submissions status |
| `POST` | `/api/v1/pipeline/run/{submission_id}` | Retry failed pipeline |

Full interactive docs at `/docs` when the server is running.

---

## Demo Flow

1. **Generate event content** — `POST /api/v1/generate-content` with event details
2. **Generate a flyer** — `POST /api/v1/generate-flyer` with content from step 1
3. **Submit a team** — frontend `/submit` page, upload PPT + demo video
4. **Track processing** — frontend auto-polls pipeline status every 5 seconds
5. **View evaluation** — admin opens `/admin/evaluation/{id}`, sees AI scores + reasoning
6. **Override a score** — judge enters new value, final score recomputes live
7. **Run similarity check** — admin dashboard, click "Run Similarity Check"
8. **Review flagged pairs** — `/admin/similarity/{event}` shows visual similarity bars

---

## Automated Pipeline

Once a team submits, everything runs hands-free:

```
POST /submit
  → files saved to disk + DB record created
  → orchestrator.dispatch_submission_received()   [plugin hook]
  → extraction runs in background
      → PPT text extracted (python-pptx)
      → video transcribed (Whisper, local)
      → evaluation auto-triggered
          → Groq scores 6 criteria with reasons
          → rule-based adjustments applied
          → semantic consistency scored
          → final score saved to DB
          → orchestrator.dispatch_evaluation_complete()   [plugin hook]
          → admin notified via email
```

---

## What's new in v0.2

Backend
- `app/core/` — config, structured logging, request-context middleware, rate limiter, upload validator, password hashing + single-use tokens, security headers, async queue
- `app/workers/` — arq tasks: `run_extraction`, `run_evaluation`, `run_similarity`, `index_submission`
- `app/services/multi_model_judge.py` — primary + secondary model scoring with disagreement flag (#6)
- `app/services/rag_assistant.py` — judge precedents via embeddings (#7)
- `app/services/embeddings_index.py` — persistent submission embeddings; cross-event matches + semantic search (#10, #11)
- `app/services/diarization_service.py` — speaker diarization (feature-flagged) (#8)
- `app/services/slide_ocr_service.py` — OCR over images embedded in PPTX (feature-flagged) (#9)
- `app/services/mentor_matching.py` — embedding-ranked mentor matches (#12)
- `app/services/inclusive_check.py` — gendered / loaded / ableist language linter (#25)
- `app/services/chat_notifier.py` — Slack + Discord webhook broadcasts (#16)
- `app/services/audit_service.py` + `app/models/audit.py` — append-only audit log (#18)

Routes
- `audit`, `feedback`, `inclusive`, `integrations`, `leaderboard`, `live` (WS + SSE), `mentors`, `rag`, `search`
- Hardened: `auth` (Google + email/password + reset + verify), `submission` (rate-limited, magic-byte validated, queue-aware), `evaluation` (RBAC + audit on override)

Frontend
- New routes: `/leaderboard/:event`, `/admin/search`, `/judge` (mobile-first), `/mentor/profile`, `/applicant/feedback/:id`, `/forgot-password`, `/reset-password`
- `src/i18n/` — react-i18next bootstrap (English baseline)
- `RequireRole` guard + accessible Tailwind components (semantic markup, ARIA labels)

Ops
- `alembic/` migrations scaffold
- `tests/` pytest scaffold with TestClient + in-memory SQLite
- `.github/workflows/ci.yml` — backend lint+tests + frontend build
- `app/utils/database.py` switches between SQLite (default) and Postgres via `DATABASE_URL`; pgvector auto-enabled when present

## Running the worker (optional)

In dev, leave `REDIS_URL` empty and the pipeline runs inline. For prod:

```bash
# 1. Start Redis (any 6.x+)
# 2. Run the worker
python -m app.workers.runner
```

## Roadmap (v0.3 ideas)

- Migrate vector JSON column to native `vector(384)` on Postgres + add an ANN index
- Push status_bus to Redis pub/sub for multi-worker deployments
- Add a Slack slash-command bot (token-based, beyond webhooks)
- Localize beyond English (Hindi, Spanish, Portuguese)
- Property-based tests for the score pipeline

---

## License

MIT
