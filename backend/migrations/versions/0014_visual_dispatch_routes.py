"""Persist visual dispatch route order.

Revision ID: 0014_visual_dispatch_routes
Revises: 0013_delivery_notifications
"""
from alembic import op
import sqlalchemy as sa
revision = "0014_visual_dispatch_routes"
down_revision = "0013_delivery_notifications"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("delivery_assignments", sa.Column("route_sequence", sa.Integer(), nullable=True))
    op.add_column("delivery_assignments", sa.Column("route_batch_id", sa.String(length=36), nullable=True))
    op.create_index("ix_delivery_assignments_route_sequence", "delivery_assignments", ["route_sequence"])
    op.create_index("ix_delivery_assignments_route_batch_id", "delivery_assignments", ["route_batch_id"])

def downgrade():
    op.drop_index("ix_delivery_assignments_route_batch_id", table_name="delivery_assignments")
    op.drop_index("ix_delivery_assignments_route_sequence", table_name="delivery_assignments")
    op.drop_column("delivery_assignments", "route_batch_id")
    op.drop_column("delivery_assignments", "route_sequence")
