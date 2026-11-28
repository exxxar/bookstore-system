"""Persist delivery quote and destination coordinates."""
from alembic import op
import sqlalchemy as sa

revision = "0007_delivery_quote"
down_revision = "0006_admin_tools"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("orders", sa.Column("delivery_fee", sa.Numeric(12, 2), nullable=False, server_default="0"))
    op.add_column("orders", sa.Column("delivery_distance_km", sa.Numeric(10, 3), nullable=True))
    op.add_column("orders", sa.Column("delivery_latitude", sa.Numeric(10, 7), nullable=True))
    op.add_column("orders", sa.Column("delivery_longitude", sa.Numeric(10, 7), nullable=True))


def downgrade():
    op.drop_column("orders", "delivery_longitude")
    op.drop_column("orders", "delivery_latitude")
    op.drop_column("orders", "delivery_distance_km")
    op.drop_column("orders", "delivery_fee")
