from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.middleware import RequestContextMiddleware, SecurityHeadersMiddleware
from app.core.observability import init_sentry
from app.core.rate_limit import install as install_rate_limiter
from app.routes import (
    audit, cache_admin, content, evaluation, feedback, flyer, inclusive, integrations,
    leaderboard, live, mentors, orchestrator, rag, search, similarity, submission,
)
from app.routes.admin_teams import router as admin_teams_router
from app.routes.auth import router as auth_router
from app.routes.events import router as events_router
from app.routes.teams import router as teams_router
from app.utils.database import create_db_and_tables, engine

configure_logging()
init_sentry()  # no-op without SENTRY_DSN
log = get_logger("app.startup")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run startup tasks before the server accepts requests."""
    create_db_and_tables()
    # Stash the engine on app.state so WS routes can grab a session without DI.
    app.state._engine = engine
    log.info("app.started", env=settings.ENV, debug=settings.DEBUG, db=settings.DATABASE_URL.split("@")[-1])
    yield


app = FastAPI(
    title="Girl Geeks Event OS",
    description="AI-powered Event Lifecycle Automation Platform",
    version="0.2.0",
    lifespan=lifespan,
)

# ─── Middleware order matters: request ctx FIRST so every other layer logs with id ──
app.add_middleware(RequestContextMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

install_rate_limiter(app)

# ─── Routers ────────────────────────────────────────────────────────────────
app.include_router(content.router, prefix="/api/v1", tags=["Content Generation"])
app.include_router(flyer.router, prefix="/api/v1", tags=["Flyer Generation"])
app.include_router(submission.router, prefix="/api/v1", tags=["Submissions"])
app.include_router(evaluation.router, prefix="/api/v1", tags=["Evaluation"])
app.include_router(similarity.router, prefix="/api/v1", tags=["Similarity Detection"])
app.include_router(orchestrator.router, prefix="/api/v1", tags=["Pipeline / Orchestrator"])

app.include_router(auth_router)
app.include_router(events_router)
app.include_router(teams_router)
app.include_router(admin_teams_router)

# ─── New routers (v0.2) ──────────────────────────────────────────────────────
app.include_router(audit.router)
app.include_router(cache_admin.router)
app.include_router(feedback.router)
app.include_router(inclusive.router)
app.include_router(integrations.router)
app.include_router(leaderboard.router)
app.include_router(live.router)
app.include_router(mentors.router)
app.include_router(rag.router)
app.include_router(search.router)


@app.get("/")
def health_check():
    return {"status": "ok", "message": "Girl Geeks Event OS is running", "version": "0.2.0"}


@app.get("/healthz")
def healthz():
    """Liveness probe used by Render / k8s."""
    return {"status": "ok"}
