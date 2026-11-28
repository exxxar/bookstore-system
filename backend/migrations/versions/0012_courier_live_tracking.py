"""Courier GPS snapshots."""
from alembic import op
import sqlalchemy as sa
revision = "0012_courier_live_tracking"
down_revision = "0011_courier_logistics"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("courier_locations",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("assignment_id",sa.Integer(),sa.ForeignKey("delivery_assignments.id",ondelete="CASCADE"),nullable=False),
        sa.Column("courier_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),
        sa.Column("latitude",sa.Float(),nullable=False),sa.Column("longitude",sa.Float(),nullable=False),
        sa.Column("accuracy_m",sa.Float(),nullable=True),sa.Column("heading",sa.Float(),nullable=True),
        sa.Column("speed_mps",sa.Float(),nullable=True),sa.Column("recorded_at",sa.DateTime(),nullable=False))
    op.create_index("ix_courier_locations_assignment_id","courier_locations",["assignment_id"])
    op.create_index("ix_courier_locations_courier_id","courier_locations",["courier_id"])
    op.create_index("ix_courier_locations_recorded_at","courier_locations",["recorded_at"])

def downgrade():
    op.drop_index("ix_courier_locations_recorded_at",table_name="courier_locations")
    op.drop_index("ix_courier_locations_courier_id",table_name="courier_locations")
    op.drop_index("ix_courier_locations_assignment_id",table_name="courier_locations")
    op.drop_table("courier_locations")
