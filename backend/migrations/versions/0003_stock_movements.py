"""Add stock movement audit log

Revision ID: 0003_stock_movements
Revises: 0002_users_roles
Create Date: 2026-11-27
"""
from alembic import op
import sqlalchemy as sa
revision = "0003_stock_movements"
down_revision = "0002_users_roles"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("stock_movements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("book_id", sa.Integer(), sa.ForeignKey("books.id", ondelete="CASCADE"), nullable=False),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("resulting_stock", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=300), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_stock_movements_book_id", "stock_movements", ["book_id"])

def downgrade():
    op.drop_index("ix_stock_movements_book_id", table_name="stock_movements")
    op.drop_table("stock_movements")
