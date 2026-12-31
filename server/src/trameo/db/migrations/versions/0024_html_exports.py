"""Exports of a page (v0.6.0)

Revision: 0024_html_exports
Previous: 0023_page_translations
Created: 2026-12-31

- `export_jobs.page_id`, `export_jobs.subpages` (#101, ADR 0064): the page or folder an HTML
  export holds, with what is under it or not; none for a whole workspace.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0024_html_exports"
down_revision: str | None = "0023_page_translations"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("export_jobs", sa.Column("page_id", sa.Uuid(), nullable=True))
    op.add_column(
        "export_jobs",
        sa.Column("subpages", sa.Boolean(), server_default=sa.true(), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("export_jobs", "subpages")
    op.drop_column("export_jobs", "page_id")
