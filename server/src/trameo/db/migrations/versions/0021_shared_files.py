"""Files shared in a workspace (v0.6.0)

Revision: 0021_shared_files
Previous: 0020_workspace_erasure
Created: 2026-12-31

- `attachment_history_refs.granted` (#1070): the page has cited the file with a granted
  citation. It starts from the citations granted today.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0021_shared_files"
down_revision: str | None = "0020_workspace_erasure"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "attachment_history_refs",
        sa.Column("granted", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.execute(
        "UPDATE attachment_history_refs h SET granted = true FROM attachment_refs r"
        " WHERE r.attachment_id = h.attachment_id AND r.page_id = h.page_id AND r.granted"
    )


def downgrade() -> None:
    op.drop_column("attachment_history_refs", "granted")
