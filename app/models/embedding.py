"""
embedding.py
------------
Persisted submission embeddings — enables cross-event plagiarism detection
and semantic search without re-encoding on every query.

We store the 384-dim float vector as JSON (portable across SQLite and
Postgres). On Postgres + pgvector, you can later migrate to a real
`vector(384)` column for ANN index speedups. The python ANN search in
embeddings_index.py works either way.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class SubmissionEmbedding(SQLModel, table=True):
    model_config = {"protected_namespaces": ()}

    id: Optional[int] = Field(default=None, primary_key=True)
    submission_id: int = Field(index=True, unique=True)
    event_name: str = Field(index=True)
    kind: str = Field(default="combined", index=True)  # combined | ppt | transcript
    model_name: str
    dim: int
    vector_json: str  # JSON-encoded list[float]
    created_at: datetime = Field(default_factory=datetime.utcnow)
