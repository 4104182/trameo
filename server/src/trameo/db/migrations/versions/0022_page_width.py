"""Default width of pages (v0.6.0)

Revision: 0022_page_width
Previous: 0021_shared_files
Created: 2026-12-31

- `workspaces.default_page_width` (#1039): the width given to the new pages.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0022_page_width"
down_revision: str | None = "0021_shared_files"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "workspaces",
        sa.Column("default_page_width", sa.String(16), nullable=False, server_default="narrow"),
    )


def downgrade() -> None:
    op.drop_column("workspaces", "default_page_width")
