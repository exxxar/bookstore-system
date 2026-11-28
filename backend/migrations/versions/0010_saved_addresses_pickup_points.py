"""Saved addresses and pickup points."""
from alembic import op
import sqlalchemy as sa
revision = "0010_saved_addresses_pickup_points"
down_revision = "0009_delivery_routes"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("saved_addresses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("label", sa.String(80), nullable=False, server_default="Адрес"),
        sa.Column("address", sa.Text(), nullable=False),
        sa.Column("latitude", sa.Numeric(10,7), nullable=True),
        sa.Column("longitude", sa.Numeric(10,7), nullable=True),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_saved_addresses_user_id", "saved_addresses", ["user_id"])
    op.create_table("pickup_points",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("address", sa.Text(), nullable=False),
        sa.Column("latitude", sa.Numeric(10,7), nullable=False),
        sa.Column("longitude", sa.Numeric(10,7), nullable=False),
        sa.Column("opening_hours", sa.String(250), nullable=True),
        sa.Column("phone", sa.String(40), nullable=True),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_pickup_points_is_active", "pickup_points", ["is_active"])
    with op.batch_alter_table("orders") as batch:
        batch.add_column(sa.Column("pickup_point_id", sa.Integer(), nullable=True))
        batch.create_foreign_key("fk_orders_pickup_point_id_pickup_points", "pickup_points", ["pickup_point_id"], ["id"], ondelete="SET NULL")

def downgrade():
    with op.batch_alter_table("orders") as batch:
        batch.drop_constraint("fk_orders_pickup_point_id_pickup_points", type_="foreignkey")
        batch.drop_column("pickup_point_id")
    op.drop_index("ix_pickup_points_is_active", table_name="pickup_points")
    op.drop_table("pickup_points")
    op.drop_index("ix_saved_addresses_user_id", table_name="saved_addresses")
    op.drop_table("saved_addresses")
