"""Notification inbox and push device registration."""
from alembic import op
import sqlalchemy as sa
revision = "0013_delivery_notifications"
down_revision = "0012_courier_live_tracking"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("user_notifications",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),
        sa.Column("assignment_id",sa.Integer(),sa.ForeignKey("delivery_assignments.id",ondelete="SET NULL"),nullable=True),
        sa.Column("kind",sa.String(60),nullable=False),sa.Column("title",sa.String(160),nullable=False),
        sa.Column("message",sa.Text(),nullable=False),sa.Column("dedupe_key",sa.String(180),nullable=True),
        sa.Column("read_at",sa.DateTime(),nullable=True),sa.Column("created_at",sa.DateTime(),nullable=False))
    for col in ["user_id","assignment_id","kind","dedupe_key","created_at"]:
        op.create_index(f"ix_user_notifications_{col}","user_notifications",[col])
    op.create_table("push_devices",
        sa.Column("id",sa.Integer(),primary_key=True),sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),
        sa.Column("token",sa.String(500),nullable=False,unique=True),sa.Column("platform",sa.String(30),nullable=False),
        sa.Column("is_active",sa.Boolean(),nullable=False),sa.Column("updated_at",sa.DateTime(),nullable=False))
    op.create_index("ix_push_devices_user_id","push_devices",["user_id"])

def downgrade():
    op.drop_index("ix_push_devices_user_id",table_name="push_devices")
    op.drop_table("push_devices")
    for col in ["created_at","dedupe_key","kind","assignment_id","user_id"]:
        op.drop_index(f"ix_user_notifications_{col}",table_name="user_notifications")
    op.drop_table("user_notifications")
