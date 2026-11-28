"""Cart and order workflow
Revision ID: 0004_cart_orders
Revises: 0003_stock_movements
Create Date: 2026-11-27
"""
from alembic import op
import sqlalchemy as sa
revision = "0004_cart_orders"
down_revision = "0003_stock_movements"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("cart_items",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),
        sa.Column("book_id",sa.Integer(),sa.ForeignKey("books.id",ondelete="CASCADE"),nullable=False),
        sa.Column("quantity",sa.Integer(),nullable=False),
        sa.Column("created_at",sa.DateTime(),nullable=False),
        sa.Column("updated_at",sa.DateTime(),nullable=False),
        sa.UniqueConstraint("user_id","book_id",name="uq_cart_user_book"))
    op.create_index("ix_cart_items_user_id","cart_items",["user_id"])
    op.create_index("ix_cart_items_book_id","cart_items",["book_id"])
    op.create_table("orders",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("order_number",sa.String(32),nullable=False),
        sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="RESTRICT"),nullable=False),
        sa.Column("status",sa.String(30),nullable=False),
        sa.Column("subtotal",sa.Numeric(12,2),nullable=False),
        sa.Column("total",sa.Numeric(12,2),nullable=False),
        sa.Column("customer_name",sa.String(200),nullable=False),
        sa.Column("phone",sa.String(40),nullable=False),
        sa.Column("email",sa.String(255),nullable=False),
        sa.Column("delivery_address",sa.Text(),nullable=False),
        sa.Column("comment",sa.Text(),nullable=True),
        sa.Column("payment_method",sa.String(30),nullable=False),
        sa.Column("created_at",sa.DateTime(),nullable=False),
        sa.Column("updated_at",sa.DateTime(),nullable=False),
        sa.UniqueConstraint("order_number"))
    op.create_index("ix_orders_order_number","orders",["order_number"])
    op.create_index("ix_orders_user_id","orders",["user_id"])
    op.create_index("ix_orders_status","orders",["status"])
    op.create_index("ix_orders_created_at","orders",["created_at"])
    op.create_table("order_items",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("order_id",sa.Integer(),sa.ForeignKey("orders.id",ondelete="CASCADE"),nullable=False),
        sa.Column("book_id",sa.Integer(),sa.ForeignKey("books.id",ondelete="SET NULL"),nullable=True),
        sa.Column("title_snapshot",sa.String(300),nullable=False),
        sa.Column("isbn_snapshot",sa.String(20),nullable=True),
        sa.Column("price_snapshot",sa.Numeric(10,2),nullable=False),
        sa.Column("quantity",sa.Integer(),nullable=False),
        sa.Column("line_total",sa.Numeric(12,2),nullable=False))
    op.create_index("ix_order_items_order_id","order_items",["order_id"])

def downgrade():
    op.drop_index("ix_order_items_order_id",table_name="order_items")
    op.drop_table("order_items")
    for idx in ["ix_orders_created_at","ix_orders_status","ix_orders_user_id","ix_orders_order_number"]:
        op.drop_index(idx,table_name="orders")
    op.drop_table("orders")
    op.drop_index("ix_cart_items_book_id",table_name="cart_items")
    op.drop_index("ix_cart_items_user_id",table_name="cart_items")
    op.drop_table("cart_items")
