"""baseline schema

Revision ID: 0001_baseline
Revises:
Create Date: 2026-05-15

Captures the schema as it exists at the time of introducing Alembic.

Strategy: stamp this revision on existing dev databases so future
autogenerate revisions only contain diffs from here on.

Existing dev setups:
    alembic stamp head

New environments (fresh DB):
    alembic upgrade head
"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001_baseline"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Tables are created from SQLModel metadata via create_db_and_tables()
    # at app startup. This baseline exists only as an Alembic anchor.
    # Use `alembic revision --autogenerate -m "..."` for future schema diffs.
    pass


def downgrade() -> None:
    pass
