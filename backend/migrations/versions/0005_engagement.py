"""Favorites, reviews, promotions and curated collections.
Revision ID: 0005_engagement
Revises: 0004_cart_orders
"""
from alembic import op
import sqlalchemy as sa
revision="0005_engagement"
down_revision="0004_cart_orders"
branch_labels=None
depends_on=None

def upgrade():
    op.add_column("orders",sa.Column("discount_amount",sa.Numeric(12,2),nullable=False,server_default="0"))
    op.add_column("orders",sa.Column("promotion_code",sa.String(50),nullable=True))
    op.create_table("favorites",sa.Column("id",sa.Integer(),primary_key=True),sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),sa.Column("book_id",sa.Integer(),sa.ForeignKey("books.id",ondelete="CASCADE"),nullable=False),sa.Column("created_at",sa.DateTime(),nullable=False),sa.UniqueConstraint("user_id","book_id",name="uq_favorite_user_book"))
    op.create_index("ix_favorites_user_id","favorites",["user_id"]); op.create_index("ix_favorites_book_id","favorites",["book_id"])
    op.create_table("reviews",sa.Column("id",sa.Integer(),primary_key=True),sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),sa.Column("book_id",sa.Integer(),sa.ForeignKey("books.id",ondelete="CASCADE"),nullable=False),sa.Column("rating",sa.Integer(),nullable=False),sa.Column("title",sa.String(200),nullable=True),sa.Column("body",sa.Text(),nullable=False),sa.Column("status",sa.String(20),nullable=False,server_default="pending"),sa.Column("verified_purchase",sa.Boolean(),nullable=False,server_default=sa.false()),sa.Column("created_at",sa.DateTime(),nullable=False),sa.Column("updated_at",sa.DateTime(),nullable=False),sa.UniqueConstraint("user_id","book_id",name="uq_review_user_book"))
    op.create_index("ix_reviews_user_id","reviews",["user_id"]); op.create_index("ix_reviews_book_id","reviews",["book_id"]); op.create_index("ix_reviews_status","reviews",["status"])
    op.create_table("promotions",sa.Column("id",sa.Integer(),primary_key=True),sa.Column("code",sa.String(50),nullable=False),sa.Column("description",sa.Text(),nullable=True),sa.Column("discount_type",sa.String(20),nullable=False),sa.Column("discount_value",sa.Numeric(10,2),nullable=False),sa.Column("minimum_order",sa.Numeric(10,2),nullable=False,server_default="0"),sa.Column("max_uses",sa.Integer(),nullable=True),sa.Column("uses_count",sa.Integer(),nullable=False,server_default="0"),sa.Column("starts_at",sa.DateTime(),nullable=True),sa.Column("ends_at",sa.DateTime(),nullable=True),sa.Column("is_active",sa.Boolean(),nullable=False,server_default=sa.true()),sa.Column("created_at",sa.DateTime(),nullable=False),sa.UniqueConstraint("code"))
    op.create_index("ix_promotions_code","promotions",["code"])
    op.create_table("promotion_uses",sa.Column("id",sa.Integer(),primary_key=True),sa.Column("promotion_id",sa.Integer(),sa.ForeignKey("promotions.id",ondelete="CASCADE"),nullable=False),sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),sa.Column("order_id",sa.Integer(),sa.ForeignKey("orders.id",ondelete="CASCADE"),nullable=False),sa.Column("discount_amount",sa.Numeric(10,2),nullable=False),sa.Column("created_at",sa.DateTime(),nullable=False),sa.UniqueConstraint("promotion_id","order_id",name="uq_promotion_order"))
    op.create_index("ix_promotion_uses_promotion_id","promotion_uses",["promotion_id"]); op.create_index("ix_promotion_uses_user_id","promotion_uses",["user_id"]); op.create_index("ix_promotion_uses_order_id","promotion_uses",["order_id"])
    op.create_table("collections",sa.Column("id",sa.Integer(),primary_key=True),sa.Column("title",sa.String(200),nullable=False),sa.Column("slug",sa.String(220),nullable=False),sa.Column("description",sa.Text(),nullable=True),sa.Column("cover_url",sa.String(500),nullable=True),sa.Column("is_active",sa.Boolean(),nullable=False,server_default=sa.true()),sa.Column("sort_order",sa.Integer(),nullable=False,server_default="0"),sa.Column("created_at",sa.DateTime(),nullable=False),sa.UniqueConstraint("slug"))
    op.create_index("ix_collections_slug","collections",["slug"]); op.create_index("ix_collections_is_active","collections",["is_active"])
    op.create_table("collection_books",sa.Column("id",sa.Integer(),primary_key=True),sa.Column("collection_id",sa.Integer(),sa.ForeignKey("collections.id",ondelete="CASCADE"),nullable=False),sa.Column("book_id",sa.Integer(),sa.ForeignKey("books.id",ondelete="CASCADE"),nullable=False),sa.Column("sort_order",sa.Integer(),nullable=False,server_default="0"),sa.UniqueConstraint("collection_id","book_id",name="uq_collection_book"))
    op.create_index("ix_collection_books_collection_id","collection_books",["collection_id"]); op.create_index("ix_collection_books_book_id","collection_books",["book_id"])

def downgrade():
    op.drop_table("collection_books"); op.drop_table("collections"); op.drop_table("promotion_uses"); op.drop_table("promotions"); op.drop_table("reviews"); op.drop_table("favorites"); op.drop_column("orders","promotion_code"); op.drop_column("orders","discount_amount")
