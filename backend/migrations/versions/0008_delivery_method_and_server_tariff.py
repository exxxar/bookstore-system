"""Add delivery method to orders; tariff settings remain in store_settings."""
from alembic import op
import sqlalchemy as sa

revision = "0008_delivery_method"
down_revision = "0007_delivery_quote"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("orders", sa.Column("delivery_method", sa.String(length=20), nullable=False, server_default="courier"))

def downgrade():
    op.drop_column("orders", "delivery_method")
