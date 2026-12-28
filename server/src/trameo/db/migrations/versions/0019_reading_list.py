"""Reading list, and the tokens that only save to it (v0.5.0)

Revision: 0019_reading_list
Previous: 0018_automation_buttons
Created: 2026-12-28

- `pages.saved_at` (#889, ADR 0060): when an item of the reading list was saved (null for any
  other page), projected from the root document like `scratchpad_at`.
- `api_tokens.access`: a third value, `save`, for a token that only saves to the list.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0019_reading_list"
down_revision: str | None = "0018_automation_buttons"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("pages", sa.Column("saved_at", sa.DateTime(timezone=True), nullable=True))
    op.drop_constraint(op.f("ck_api_tokens_access_known"), "api_tokens", type_="check")
    op.create_check_constraint(
        op.f("ck_api_tokens_access_known"), "api_tokens", "access IN ('read', 'write', 'save')"
    )


def downgrade() -> None:
    op.execute("DELETE FROM api_tokens WHERE access = 'save'")
    op.drop_constraint(op.f("ck_api_tokens_access_known"), "api_tokens", type_="check")
    op.create_check_constraint(
        op.f("ck_api_tokens_access_known"), "api_tokens", "access IN ('read', 'write')"
    )
    op.drop_column("pages", "saved_at")
