"""trip owner details and traveler email index

Shared Trips show who owns them, but only the owner's id was stored. Existing
rows can't be filled in here: the name and email come from the owner's login.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-30 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Must match the expression the shared-Trip query filters on.
EMAIL_INDEX = "ix_travelers_email_normalized"


def upgrade() -> None:
    op.add_column("trips", sa.Column("owner_name", sa.String(), nullable=True))
    op.add_column("trips", sa.Column("owner_email", sa.String(), nullable=True))
    op.create_index(EMAIL_INDEX, "travelers", [sa.text("lower(trim(email))")])


def downgrade() -> None:
    op.drop_index(EMAIL_INDEX, table_name="travelers")
    op.drop_column("trips", "owner_email")
    op.drop_column("trips", "owner_name")
