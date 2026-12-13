"""Cửa hàng tối giản và chính sách có phiên bản; giữ nguyên dữ liệu cũ."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "products",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("image_url", sa.String(1000), nullable=False),
        sa.Column("price_vnd", sa.Integer(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("updated_at", sa.String(40), nullable=False),
        sa.CheckConstraint("price_vnd > 0 AND price_vnd <= 100000000", name="ck_product_price"),
        sa.CheckConstraint("active IN (0,1)", name="ck_product_active"),
    )
    for column in [
        sa.Column(
            "total_vnd",
            sa.Integer(),
            sa.CheckConstraint("total_vnd IS NULL OR total_vnd >= 0", name="ck_order_total"),
        ),
        sa.Column(
            "shipping_fee",
            sa.Integer(),
            sa.CheckConstraint("shipping_fee >= 0", name="ck_order_shipping"),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "fulfillment_status",
            sa.String(20),
            sa.CheckConstraint(
                "fulfillment_status IN ('pending','confirmed','shipping','delivered','cancelled')",
                name="ck_order_fulfillment",
            ),
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "payment_method",
            sa.String(20),
            sa.CheckConstraint("payment_method IN ('cod','demo')", name="ck_order_payment_method"),
            nullable=False,
            server_default="cod",
        ),
        sa.Column(
            "payment_status",
            sa.String(20),
            sa.CheckConstraint(
                "(payment_method='cod' AND payment_status='unpaid') OR (payment_method='demo' AND payment_status='simulated')",
                name="ck_order_payment_status",
            ),
            nullable=False,
            server_default="unpaid",
        ),
        sa.Column("recipient_name", sa.String(100), nullable=False, server_default=""),
        sa.Column("phone", sa.String(30), nullable=False, server_default=""),
        sa.Column("address", sa.String(500), nullable=False, server_default=""),
        sa.Column(
            "revision",
            sa.Integer(),
            sa.CheckConstraint("revision >= 1", name="ck_order_revision"),
            nullable=False,
            server_default="1",
        ),
        sa.Column("created_at", sa.String(40), nullable=False, server_default=""),
        sa.Column("updated_at", sa.String(40), nullable=False, server_default=""),
    ]:
        op.add_column("orders", column)
    op.execute(
        "UPDATE orders SET total_vnd = CAST(total AS INTEGER) WHERE total NOT GLOB '*[^0-9]*' AND total != ''"
    )
    op.execute(
        "UPDATE orders SET fulfillment_status = CASE WHEN status = 'Đang giao hàng' THEN 'shipping' ELSE 'pending' END"
    )
    op.create_table(
        "order_items",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("order_code", sa.String(20), sa.ForeignKey("orders.code"), nullable=False),
        sa.Column("product_id", sa.String(32), sa.ForeignKey("products.id"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("price_vnd", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.UniqueConstraint("order_code", "product_id", name="uq_order_product"),
        sa.CheckConstraint("quantity BETWEEN 1 AND 99 AND price_vnd > 0", name="ck_order_item"),
    )
    op.create_index("ix_order_items_order_code", "order_items", ["order_code"])
    op.create_table(
        "checkout_requests",
        sa.Column("customer_id", sa.String(32), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("request_id", sa.String(80), primary_key=True),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column(
            "order_code", sa.String(20), sa.ForeignKey("orders.code"), nullable=False, unique=True
        ),
    )
    op.create_table(
        "policies",
        sa.Column("code", sa.String(40), primary_key=True),
        sa.Column("published_revision", sa.Integer()),
        sa.Column("revision", sa.Integer(), nullable=False),
    )
    op.create_table(
        "policy_revisions",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("policy_code", sa.String(40), sa.ForeignKey("policies.code"), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("sections_json", sa.Text(), nullable=False),
        sa.Column("author_id", sa.String(32), sa.ForeignKey("users.id")),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.UniqueConstraint("policy_code", "number", name="uq_policy_number"),
    )
    op.create_table(
        "audit_events",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("actor_id", sa.String(32), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("action", sa.String(60), nullable=False),
        sa.Column("resource", sa.String(120), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
    )


def downgrade():
    raise RuntimeError("Không hạ migration có dữ liệu đặt hàng; phục hồi bản backup đã kiểm.")
