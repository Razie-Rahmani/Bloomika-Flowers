"""colors per form"""
from alembic import op
import sqlalchemy as sa

revision = "c8d2e3f4a5b6"
down_revision = "b7c1d2e3f4a5"
branch_labels = depends_on = None


def upgrade():
    table = op.create_table(
        "variant_colors", sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("variant_id", sa.Integer(), sa.ForeignKey("variants.id"), nullable=False, index=True),
        sa.Column("color", sa.String(), nullable=False),
        sa.Column("image_data", sa.LargeBinary()), sa.Column("image_mimetype", sa.String()))
    # existing colors apply to every form of the product
    old = op.get_bind().execute(sa.select(sa.column("id"), sa.column("colors", sa.JSON))
                                .select_from(sa.table("products"))).all()
    forms = sa.table("variants", sa.column("id"), sa.column("product_id"))
    for product_id, colors in old:
        for (variant_id,) in op.get_bind().execute(sa.select(forms.c.id).where(forms.c.product_id == product_id)).all():
            op.bulk_insert(table, [{"variant_id": variant_id, "color": c} for c in colors or []])


def downgrade():
    op.drop_table("variant_colors")
