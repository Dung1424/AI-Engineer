"""Thêm bảng orders để Agent tra cứu và cập nhật trạng thái hoàn tiền/voucher nguyên tử."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "\nCREATE TABLE orders (\n"
        "\towner VARCHAR(64) NOT NULL,\n"
        "\tid VARCHAR(20) NOT NULL,\n"
        "\tpayload TEXT NOT NULL,\n"
        "\tresolution_status VARCHAR(30) NOT NULL,\n"
        "\trefund_amount_vnd INTEGER NOT NULL,\n"
        "\tvoucher_code VARCHAR(40) NOT NULL,\n"
        "\tPRIMARY KEY (owner, id)\n"
        ")\n"
    )


def downgrade():
    op.drop_table("orders")
