"""Admin audit log and store settings.
Revision ID: 0006_admin_tools
Revises: 0005_engagement
"""
from alembic import op
import sqlalchemy as sa
revision="0006_admin_tools"
down_revision="0005_engagement"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("audit_logs",sa.Column("id",sa.Integer(),primary_key=True),sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="SET NULL"),nullable=True),sa.Column("user_email",sa.String(255),nullable=True),sa.Column("action",sa.String(30),nullable=False),sa.Column("endpoint",sa.String(500),nullable=False),sa.Column("status_code",sa.Integer(),nullable=False),sa.Column("details",sa.Text(),nullable=True),sa.Column("created_at",sa.DateTime(),nullable=False))
    op.create_index("ix_audit_logs_user_id","audit_logs",["user_id"]);op.create_index("ix_audit_logs_action","audit_logs",["action"]);op.create_index("ix_audit_logs_created_at","audit_logs",["created_at"])
    op.create_table("store_settings",sa.Column("id",sa.Integer(),primary_key=True),sa.Column("key",sa.String(100),nullable=False),sa.Column("value",sa.Text(),nullable=False,server_default=""),sa.Column("updated_at",sa.DateTime(),nullable=False))
    op.create_index("ix_store_settings_key","store_settings",["key"],unique=True)
def downgrade():
    op.drop_table("store_settings");op.drop_table("audit_logs")
