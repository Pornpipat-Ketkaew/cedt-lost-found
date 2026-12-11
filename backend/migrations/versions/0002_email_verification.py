"""email verification columns

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-10

Adds what the 6-digit email code needs. Existing accounts start as
not verified, so they are asked to verify once (if verification is on).
"""
from alembic import op
import sqlalchemy as sa


revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('email_verified', sa.Boolean(), server_default=sa.false(), nullable=False))
        batch_op.add_column(sa.Column('verify_code_hash', sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column('verify_code_expires', sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column('verify_code_sent_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column('verify_attempts', sa.Integer(), server_default='0', nullable=False))


def downgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('verify_attempts')
        batch_op.drop_column('verify_code_sent_at')
        batch_op.drop_column('verify_code_expires')
        batch_op.drop_column('verify_code_hash')
        batch_op.drop_column('email_verified')
