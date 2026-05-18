<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12,20,24&height=200&section=header&text=Girl%20Geeks%20Event%20OS&fontSize=58&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=AI-Powered%20Hackathon%20Platform%20for%20Women-in-Tech%20Communities&descAlignY=58&descAlign=50" alt="banner" />

<a href="https://github.com/faisalimam1/automated-events-os">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1200&color=A855F7&center=true&vCenter=true&width=720&lines=Automating+the+full+hackathon+lifecycle.;AI+content+%E2%80%A2+team+submissions+%E2%80%A2+scoring+%E2%80%A2+plagiarism+detection.;Built+for+women-in-tech.+Runs+on+free+tier." alt="typing" />
</a>

<br/>

<p>
  <img src="https://img.shields.io/badge/python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black" />
  <img src="https://img.shields.io/badge/Vite-5-646CFF?style=for-the-badge&logo=vite&logoColor=white" />
  <img src="https://img.shields.io/badge/Tailwind-3-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white" />
</p>
<p>
  <img src="https://img.shields.io/badge/SQLite-dev-003B57?style=flat-square&logo=sqlite&logoColor=white" />
  <img src="https://img.shields.io/badge/Postgres%2BpgVector-prod-336791?style=flat-square&logo=postgresql&logoColor=white" />
  <img src="https://img.shields.io/badge/Groq-Llama%203.3%2070B-F55036?style=flat-square" />
  <img src="https://img.shields.io/badge/Whisper-local-9146FF?style=flat-square" />
  <img src="https://img.shields.io/badge/arq-workers-DC382D?style=flat-square&logo=redis&logoColor=white" />
</p>
<p>
  <img src="https://img.shields.io/github/license/faisalimam1/automated-events-os?style=flat-square&color=A855F7" />
  <img src="https://img.shields.io/github/last-commit/faisalimam1/automated-events-os?style=flat-square&color=A855F7" />
  <img src="https://img.shields.io/github/languages/code-size/faisalimam1/automated-events-os?style=flat-square&color=A855F7" />
  <img src="https://img.shields.io/badge/tests-16%20passing-2ea043?style=flat-square" />
  <img src="https://img.shields.io/badge/routes-60-A855F7?style=flat-square" />
</p>

<p>
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-features">Features</a> •
  <a href="#-architecture">Architecture</a> •
  <a href="#-api">API</a> •
  <a href="#-deploy">Deploy</a> •
  <a href="#-roadmap">Roadmap</a>
</p>

</div>

---

## ✨ Why this exists

Running a hackathon is mostly **logistics**: writing copy, fielding submissions, judging fairly, catching plagiarism, telling people what's happening. Girl Geeks Event OS automates the boring parts so organisers can focus on the community.

It's **opinionated for women-in-tech events** — inclusive-language linting, mentor matchmaking, RAG-assisted judging, and a public leaderboard you can freeze before the reveal. All on free-tier infrastructure (Railway + Vercel + Groq) — designed to cost **\$0–2/month**.

---

## 🎯 Features

<table>
<tr>
<td width="50%" valign="top">

### 🤖 AI Pipeline
- **Multi-model judging** (Groq Llama 3.3 70B + Gemini) with disagreement flags
- **RAG judge assistant** — surfaces precedents from prior events
- **Content generation** for descriptions, emails, social, agendas
- **HTML flyer rendering** from AI copy + Jinja templates
- **Whisper transcription** + speaker diarization (flagged)
- **Slide-image OCR** for text trapped in screenshots

### 🔍 Integrity
- **Cross-event plagiarism** via persistent embeddings
- **Semantic search** over every submission ever made
- **6-criterion rubric** with rule-based + semantic adjustments
- **Judge override** per criterion, score recomputes live
- **Append-only audit log** for every privileged action

</td>
<td width="50%" valign="top">

### 👥 People & Community
- **RBAC** — admin / judge / mentor / applicant
- **Mentor matchmaking** ranked by embedding similarity
- **Public leaderboard** with freeze mode for the reveal
- **Inclusive-language linter** flags gendered, ableist, loaded copy
- **Google OAuth + email/password + magic-link reset**

### ⚡ Ops & Scale
- **arq async workers** with inline fallback for dev
- **WebSocket + SSE** live status without polling
- **slowapi rate limits** + **magic-byte upload validation**
- **structlog** with request IDs, **Sentry** gated by DSN
- **Slack / Discord** webhooks for broadcasts
- **Alembic migrations**, Postgres+pgvector seam, Supabase Storage stub

</td>
</tr>
</table>

---

## 🏗️ Architecture

```mermaid
flowchart LR
  classDef ui fill:#A855F7,stroke:#7E22CE,color:#fff
  classDef api fill:#009688,stroke:#00796B,color:#fff
  classDef worker fill:#F55036,stroke:#B73C2A,color:#fff
  classDef data fill:#336791,stroke:#1E3A5F,color:#fff
  classDef ai fill:#F59E0B,stroke:#B45309,color:#fff

  U[👩‍💻 Participant]:::ui
  J[⚖️ Judge]:::ui
  A[🛡️ Admin]:::ui
  M[🎓 Mentor]:::ui

  subgraph Frontend["Frontend · Vercel"]
    R[React 18 + Vite]:::ui
  end

  subgraph Backend["Backend · Railway"]
    F[FastAPI]:::api
    W[arq Worker]:::worker
    Q[(Redis / inline)]:::data
  end

  subgraph AIPlane["AI Plane"]
    G[Groq Llama 3.3]:::ai
    GE[Gemini]:::ai
    HF[HF Fallback]:::ai
    WH[Whisper local]:::ai
    EM[sentence-transformers]:::ai
  end

  subgraph DataPlane["Data Plane"]
    DB[(SQLite dev / Postgres+pgvector prod)]:::data
    ST[Local FS / Supabase Storage]:::data
  end

  U --> R
  J --> R
  A --> R
  M --> R
  R -- /api/* /auth/* --> F
  F --> Q
  Q --> W
  W --> WH
  W --> EM
  F --> G
  F --> GE
  F --> HF
  F --> DB
  W --> DB
  F --> ST
  W --> ST
  F -. Slack/Discord webhooks .-> A
```

---

## 🚀 Quick Start

> **Prereqs:** Python 3.11 · Node 18+ · `ffmpeg` on PATH · a free [Groq API key](https://console.groq.com/keys)

```bash
# 1. Clone & install backend
git clone https://github.com/faisalimam1/automated-events-os.git
cd automated-events-os
python -m venv venv
# Windows: venv\Scripts\activate
source venv/bin/activate
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
# edit .env — paste GROQ_API_KEY, generate JWT_SECRET

# 3. Backend
uvicorn app.main:app --reload
# 👉 http://localhost:8000/docs

# 4. Frontend (new terminal)
cd frontend
npm install
npm run dev
# 👉 http://localhost:5173
```

<details>
<summary><b>🔑 Required environment variables</b></summary>

| Variable | Purpose | Where |
|---|---|---|
| `GROQ_API_KEY` | LLM judging + content | backend |
| `JWT_SECRET` | session signing (`openssl rand -hex 32`) | backend |
| `ADMIN_EMAILS` | grant admin role on first login | backend |
| `CORS_ORIGINS` | comma-separated frontend origins | backend |
| `APP_BASE_URL` | absolute URL for email links | backend |
| `VITE_GOOGLE_CLIENT_ID` | Google OAuth | frontend |

Optional: `SENTRY_DSN`, `HF_API_KEY`, `SLACK_WEBHOOK_URL`, `DISCORD_WEBHOOK_URL`, `REDIS_URL`, `DATABASE_URL`, `STORAGE_BACKEND`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `WHISPER_MODEL`, `LOG_FORMAT`.

</details>

<details>
<summary><b>⚙️ Run the async worker (optional)</b></summary>

In dev with no `REDIS_URL`, the pipeline runs inline on the request thread — fine for laptops. For prod / heavy load:

```bash
# 1. Start Redis (any 6.x+)
# 2. In a second shell:
python -m app.workers.runner
```

The worker handles: extraction · evaluation · similarity · embedding index updates.

</details>

---

## 🧠 The judging pipeline

```
POST /submit
  → files saved, DB record created
  → orchestrator.dispatch_submission_received()    [plugin hook]
  → 🛰️  extraction (background)
       • PPT text via python-pptx
       • video via Whisper (tiny, local)
       • speaker diarization (flagged)
       • slide OCR (flagged)
  → 🤖  evaluation
       • Groq scores 6 criteria + reasoning
       • secondary model scores → disagreement flag
       • rule-based adjustments (±5)
       • semantic consistency PPT↔video (±3)
       • final score persisted, audit log appended
  → 🔬  embedding index updated
  → 📣  Slack/Discord ping
```

**Rubric:** Innovation · Problem-Solution Fit · Technical Depth · Presentation · Feasibility & Impact · Demo Quality — each 0–10, normalized to 100.

---

## 📡 API

Full interactive docs at **`/docs`** when the server runs. A taste:

<details>
<summary><b>📋 Submissions & Pipeline</b></summary>

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/submit` | Submit PPT + demo video |
| `GET`  | `/api/v1/submissions` | List submissions |
| `GET`  | `/api/v1/pipeline/event/{event}` | All statuses for an event |
| `POST` | `/api/v1/pipeline/run/{id}` | Retry a stalled pipeline |
| `GET`  | `/api/v1/live/status/{id}` | SSE live status stream |
| `WS`   | `/api/v1/live/ws` | WebSocket fanout |

</details>

<details>
<summary><b>⚖️ Evaluation & Judging</b></summary>

| Method | Endpoint | Description |
|---|---|---|
| `GET`   | `/api/v1/evaluations/{id}` | Get evaluation |
| `PATCH` | `/api/v1/evaluations/{id}` | Override a criterion (audited) |
| `GET`   | `/api/v1/rag/precedents` | RAG-surfaced prior judgments |
| `GET`   | `/api/v1/leaderboard/{event}` | Public leaderboard |
| `POST`  | `/api/v1/leaderboard/{event}/freeze` | Freeze for the reveal |

</details>

<details>
<summary><b>🔬 Integrity & Search</b></summary>

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/similarity/check/{event}` | Run pairwise check |
| `GET`  | `/api/v1/similarity/{event}/flagged` | Flagged pairs only |
| `GET`  | `/api/v1/search` | Semantic search over all submissions |
| `GET`  | `/api/v1/inclusive/check` | Inclusive-language lint |
| `GET`  | `/api/v1/audit` | Audit log (admin) |

</details>

<details>
<summary><b>🎓 People & Auth</b></summary>

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Email/password register |
| `POST` | `/api/v1/auth/login` | Login → JWT |
| `POST` | `/api/v1/auth/google` | Google OAuth |
| `POST` | `/api/v1/auth/forgot` | Password reset email |
| `GET`  | `/api/v1/mentors/match` | Embedding-ranked matches |
| `POST` | `/api/v1/feedback/{id}` | Applicant-facing AI feedback |

</details>

---

## 🛰️ Deploy

Designed for free-tier in 30 minutes end-to-end. Full runbook in [`docs/deploy.md`](docs/deploy.md).

```
GitHub  ─┬─►  Railway   (FastAPI · /healthz · ffmpeg)
         └─►  Vercel    (Vite build · /api/* rewritten to Railway)

later:    Supabase  (Postgres + pgvector + Storage)
optional: Sentry    (errors)  ·  UptimeRobot  (pings)
```

| Service | Tier | Why |
|---|---|---|
| **Railway** | $5 free credit → $0 on hobby plan | Auto-builds from Git, ffmpeg via nixpacks |
| **Vercel** | Hobby (free) | Vite preset, edge rewrites, preview deploys |
| **Groq** | Free | Llama 3.3 70B at sub-second latency |
| **Supabase** | Free | 500 MB Postgres + Storage when you outgrow SQLite |
| **CodeQL** | Free for public repos | Security scanning in CI |

---

## 🧪 Testing

```bash
pytest                           # 16 tests, runs against in-memory SQLite
npm --prefix frontend run build  # frontend type-check + bundle
npx playwright test              # e2e smoke (requires both servers running)
```

CI matrix (`.github/workflows/`):
- **`ci.yml`** — backend lint + tests + frontend build on every PR
- **`codeql.yml`** — weekly security scan
- **`e2e.yml`** — Playwright smoke, daily + manual

---

## 🗺️ Roadmap

- [ ] Native `vector(384)` columns + ANN index on Postgres
- [ ] Redis pub/sub for multi-worker status fanout
- [ ] Slack slash-command bot (beyond webhooks)
- [ ] Localize beyond English (Hindi, Spanish, Portuguese)
- [ ] Property-based tests for the score pipeline
- [ ] Public hackathon directory + discoverability

---

## 🤝 Contributing

PRs welcome — small fixes, feature ideas, accessibility improvements, translations. Please:

1. Open an issue first for anything larger than a one-line fix
2. Run `pytest` and `npm run build` before pushing
3. Keep commits scoped — one logical change per commit

---

## 📜 License

[MIT](LICENSE) — do whatever you want, just don't blame us if it crashes.

---

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12,20,24&height=120&section=footer&fontColor=ffffff" alt="footer" />

<sub>Built with 💜 for women-in-tech communities.</sub>

</div>
