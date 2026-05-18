# Deployment runbook

Hobby-grade, free-tier deploy. ~30 minutes end-to-end if accounts are ready.

```
GitHub (code)
  └── Railway   → backend (FastAPI, port 8000, /healthz)
  └── Vercel    → frontend (Vite build, /api/* rewritten to Railway)
  └── Supabase  → Postgres (later — SQLite is fine for hobby usage)
  └── Sentry    → error tracking (optional)
  └── UptimeRobot → uptime pings (optional)
```

---

## 0. Before you push to GitHub

**Never commit secrets.** `.gitignore` already blocks `.env`, but verify:

```bash
git ls-files | grep -E '\.env($|\.)'
```

If anything shows up, run `scripts/scrub_env_history.sh` *before* the first push.
After scrubbing, rotate every key that was ever in the file — treat them as leaked.

---

## 1. GitHub repo

1. Create the repo as **public** (unlocks free CodeQL).
2. `git init && git add . && git commit -m "Initial commit"`
3. `git remote add origin git@github.com:<you>/<repo>.git && git push -u origin main`
4. **Settings → Branches → Add rule** for `main`: require PR + passing CI.

CI workflows already in `.github/workflows/`:
- `ci.yml` — lint + tests + frontend build (on every PR)
- `codeql.yml` — security scan (weekly + on PR)
- `e2e.yml` — Playwright smoke (daily, manual trigger)

---

## 2. Railway (backend)

1. railway.app → New Project → Deploy from GitHub repo.
2. Set environment variables (copy from `.env.example`):
   - `GROQ_API_KEY` (required)
   - `JWT_SECRET` (generate with `openssl rand -hex 32`)
   - `ADMIN_EMAILS=you@example.com`
   - `CORS_ORIGINS=https://<your-vercel-domain>.vercel.app`
   - `APP_BASE_URL=https://<your-vercel-domain>.vercel.app`
   - `LOG_FORMAT=json`
   - Optional: `SENTRY_DSN`, `HF_API_KEY`, `SLACK_WEBHOOK_URL`, …
3. Railway auto-detects `railway.json` + `nixpacks.toml`. Build installs Python 3.11 + ffmpeg.
4. After first deploy, hit `https://<railway-host>/healthz` to confirm.
5. Copy the Railway domain — you'll paste it into `frontend/vercel.json` next.

**Free-tier notes**
- 512 MB RAM, 1 GB disk, 1 CPU. Whisper `tiny` model fits; `base` does not — leave `WHISPER_MODEL=tiny`.
- Disk doesn't persist across redeploys. That's why the storage abstraction exists — switch to Supabase Storage when local disk becomes a problem.

---

## 3. Vercel (frontend)

1. vercel.com → Add New Project → Import the same GitHub repo.
2. **Root directory:** `frontend`. Vercel auto-detects Vite.
3. Edit `frontend/vercel.json` and replace `REPLACE_WITH_RAILWAY_URL` with your Railway host (the rewrites proxy `/api/*` and `/auth/*` to the backend so the browser sees a single origin — no CORS preflights).
4. Set env vars in Vercel project settings:
   - `VITE_GOOGLE_CLIENT_ID`
   - `VITE_SENTRY_DSN` (optional)
5. Deploy. Vercel runs `npm ci && npm run build`.
6. Test: open the Vercel URL → home page loads → `/leaderboard/test` renders.

---

## 4. Supabase (database — when you outgrow SQLite)

SQLite is fine for hobby use. Switch when:
- multiple Railway dynos are running (SQLite can't share writes)
- you need data to survive a Railway redeploy
- you want pgvector ANN search for `embeddings_index`

Steps:

1. supabase.com → New Project (free tier: 500 MB Postgres).
2. Project Settings → Database → Connection string → URI.
3. In Railway env: `DATABASE_URL=postgresql+psycopg://<from-supabase>`
4. Uncomment in `requirements.txt`:
   ```
   psycopg[binary]==3.2.1
   pgvector==0.3.2
   ```
5. Re-deploy. App boots, `create_db_and_tables()` runs, pgvector is auto-enabled.
6. If you have existing SQLite data, run the (one-off) `scripts/migrate_sqlite_to_supabase.py` — currently a TODO; the schema is identical so a `sqlite3 .dump | psql` works for most tables.

To also move files to Supabase Storage:
- Create a bucket called `girlgeeks-submissions`.
- In Railway env: `STORAGE_BACKEND=supabase`, `SUPABASE_URL=...`, `SUPABASE_SERVICE_KEY=...`.
- New uploads go to Supabase; old local files stay accessible by their `data/submissions/...` path.

---

## 5. Sentry (error tracking)

Optional but recommended.

1. sentry.io → New Project → Python (FastAPI).
2. Copy DSN.
3. Railway env: `SENTRY_DSN=...`, `SENTRY_ENVIRONMENT=production`.
4. Vercel env: `VITE_SENTRY_DSN=...`.
5. Install:
   - Backend: add `sentry-sdk[fastapi]==2.10.0` to `requirements.txt`.
   - Frontend: `npm i @sentry/react` in `frontend/`.
6. Re-deploy. Trigger a test error to verify capture.

If the DSN is absent, Sentry init is a silent no-op — code remains identical.

---

## 6. UptimeRobot (uptime monitoring)

1. uptimerobot.com → New Monitor → HTTP(s).
2. URL: `https://<railway-host>/healthz`, interval 5 min.
3. Add another monitor for the Vercel URL.
4. Add your email + (optionally) the Discord/Slack webhook for alerts.

---

## 7. Secrets you need before first deploy

| Where | Variable | Required? |
|---|---|---|
| Railway | `GROQ_API_KEY` | yes |
| Railway | `JWT_SECRET` | yes |
| Railway | `ADMIN_EMAILS` | yes |
| Railway | `CORS_ORIGINS` | yes |
| Railway | `APP_BASE_URL` | yes |
| Railway | `SMTP_USER` / `SMTP_PASSWORD` | only if you want emails |
| Railway | `SENTRY_DSN` | optional |
| Railway | `HF_API_KEY` | optional (Groq fallback) |
| Railway | `DATABASE_URL` | when migrating to Postgres |
| Railway | `STORAGE_BACKEND` + Supabase creds | when migrating storage |
| Vercel | `VITE_GOOGLE_CLIENT_ID` | yes (Google OAuth login) |
| Vercel | `VITE_SENTRY_DSN` | optional |

---

## 8. Troubleshooting

**Backend boots locally but 503s on Railway**
Check the Railway logs. Most common: missing env var, ffmpeg missing (covered by `nixpacks.toml`), or Whisper trying to download the model with no disk room.

**Frontend says CORS error**
The Vercel rewrites in `frontend/vercel.json` should make `/api/*` same-origin. If you see CORS errors, the rewrites didn't pick up the right backend URL — verify `vercel.json` was committed with the real Railway host.

**`alembic upgrade head` fails**
The baseline revision `0001_baseline` is intentionally empty. For an existing SQLite DB, run `alembic stamp head` once to align state.

**Cache never warms up**
By design: each redeploy starts with an empty in-process cache. To verify it's working, hit `GET /api/v1/cache/stats` as admin after a few content-generation calls.
