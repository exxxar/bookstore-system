"""Courier assignments and delivery tracking."""
from alembic import op
import sqlalchemy as sa
revision = "0011_courier_logistics"
down_revision = "0010_saved_addresses_pickup_points"
branch_labels = None
depends_on = None

def upgrade():
    with op.batch_alter_table("orders") as batch:
        batch.add_column(sa.Column("delivery_confirmation_code", sa.String(8), nullable=True))
    op.create_table("delivery_assignments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.Integer(), sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("courier_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="assigned"),
        sa.Column("assigned_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("assigned_at", sa.DateTime(), nullable=False),
        sa.Column("accepted_at", sa.DateTime(), nullable=True),
        sa.Column("picked_up_at", sa.DateTime(), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("delivered_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("order_id", name="uq_delivery_assignment_order_id"))
    op.create_index("ix_delivery_assignments_order_id", "delivery_assignments", ["order_id"])
    op.create_index("ix_delivery_assignments_courier_id", "delivery_assignments", ["courier_id"])
    op.create_index("ix_delivery_assignments_status", "delivery_assignments", ["status"])
    op.create_table("delivery_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("assignment_id", sa.Integer(), sa.ForeignKey("delivery_assignments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("event_type", sa.String(40), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_index("ix_delivery_events_assignment_id", "delivery_events", ["assignment_id"])
    op.create_index("ix_delivery_events_actor_id", "delivery_events", ["actor_id"])
    op.create_index("ix_delivery_events_created_at", "delivery_events", ["created_at"])

def downgrade():
    op.drop_index("ix_delivery_events_created_at", table_name="delivery_events")
    op.drop_index("ix_delivery_events_actor_id", table_name="delivery_events")
    op.drop_index("ix_delivery_events_assignment_id", table_name="delivery_events")
    op.drop_table("delivery_events")
    op.drop_index("ix_delivery_assignments_status", table_name="delivery_assignments")
    op.drop_index("ix_delivery_assignments_courier_id", table_name="delivery_assignments")
    op.drop_index("ix_delivery_assignments_order_id", table_name="delivery_assignments")
    op.drop_table("delivery_assignments")
    with op.batch_alter_table("orders") as batch:
        batch.drop_column("delivery_confirmation_code")
