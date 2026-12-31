"""Translations of pages (v0.6.0)

Revision: 0023_page_translations
Previous: 0022_page_width
Created: 2026-12-31

- `page_translations` (#1017, ADR 0063): the translation of a page into a language, shared by
  its readers, or kept for one of them.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0023_page_translations"
down_revision: str | None = "0022_page_width"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "page_translations",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("page_id", sa.Uuid(), nullable=False),
        sa.Column("language", sa.String(16), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("source", sa.String(64), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["page_id"], ["pages.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "page_id",
            "language",
            "user_id",
            name="uq_page_translations_page_language_user",
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_index("ix_page_translations_user_id", "page_translations", ["user_id"])


def downgrade() -> None:
    op.drop_table("page_translations")
