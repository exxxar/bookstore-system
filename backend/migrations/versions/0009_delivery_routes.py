"""Persist route details returned by OSRM."""
from alembic import op
import sqlalchemy as sa

revision = "0009_delivery_routes"
down_revision = "0008_delivery_method"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("orders", sa.Column("delivery_duration_minutes", sa.Integer(), nullable=True))
    op.add_column("orders", sa.Column("delivery_route_geometry", sa.Text(), nullable=True))
    op.add_column("orders", sa.Column("delivery_route_source", sa.String(length=20), nullable=True))
    op.add_column("orders", sa.Column("delivery_zone_name", sa.String(length=120), nullable=True))
    op.add_column("orders", sa.Column("delivery_origin_latitude", sa.Numeric(10, 7), nullable=True))
    op.add_column("orders", sa.Column("delivery_origin_longitude", sa.Numeric(10, 7), nullable=True))

def downgrade():
    op.drop_column("orders", "delivery_origin_longitude")
    op.drop_column("orders", "delivery_origin_latitude")
    op.drop_column("orders", "delivery_zone_name")
    op.drop_column("orders", "delivery_route_source")
    op.drop_column("orders", "delivery_route_geometry")
    op.drop_column("orders", "delivery_duration_minutes")
