"""fase 4b: add users.name (nome informado no registo deixa de ser descartado)

Revision ID: 2c7a91f5d6e3
Revises: 09e5efbeb476
Create Date: 2026-07-21 09:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2c7a91f5d6e3'
down_revision: Union[str, Sequence[str], None] = '09e5efbeb476'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Backfill existing rows with a placeholder default, then drop the
    # server default so new inserts are forced to supply a real name
    # (matches the ORM model, which has no Python-side default either).
    op.add_column(
        'users',
        sa.Column('name', sa.String(length=255), nullable=False, server_default='Utilizador Nutri AI'),
    )
    op.alter_column('users', 'name', server_default=None)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('users', 'name')
