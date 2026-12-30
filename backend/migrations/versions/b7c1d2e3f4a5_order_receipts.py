"""order photos and chosen receipt order"""
from alembic import op
import sqlalchemy as sa

revision = "b7c1d2e3f4a5"
down_revision = "a59bc2efce12"
branch_labels = depends_on = None


def upgrade():
    op.add_column("orders", sa.Column("awaiting_receipt", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("order_items", sa.Column("product_id", sa.Integer(), nullable=True))


def downgrade():
    op.drop_column("order_items", "product_id")
    op.drop_column("orders", "awaiting_receipt")
