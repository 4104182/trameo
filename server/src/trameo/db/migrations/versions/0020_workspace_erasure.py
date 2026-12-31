"""Workspaces being erased (v0.6.0)

Revision: 0020_workspace_erasure
Previous: 0019_reading_list
Created: 2026-12-31

- `workspaces.erasing_at` (#897): when the worker started to erase a deleted workspace for
  good; it can no longer be restored.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0020_workspace_erasure"
down_revision: str | None = "0019_reading_list"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("workspaces", sa.Column("erasing_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("workspaces", "erasing_at")
