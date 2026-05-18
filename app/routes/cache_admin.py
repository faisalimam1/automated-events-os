"""
cache_admin.py
--------------
Tiny admin window into the AI response cache.

  GET    /api/v1/cache/stats   admin
  DELETE /api/v1/cache         admin
"""
from fastapi import APIRouter, Depends

from app.core import cache
from app.services.auth_service import require_admin

router = APIRouter(prefix="/api/v1/cache", tags=["Cache"])


@router.get("/stats")
def get_cache_stats(_admin = Depends(require_admin)):
    return cache.stats()


@router.delete("")
def clear_cache(_admin = Depends(require_admin)):
    cache.clear()
    return {"status": "cleared"}
