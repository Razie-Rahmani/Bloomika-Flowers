"""Database tables."""
from datetime import datetime

from sqlalchemy import JSON, ForeignKey, LargeBinary, create_engine, false, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from .config import DATABASE_URL

# The engine keeps a pool of connections and reuses them.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    description: Mapped[str | None]
    price: Mapped[int]
    category: Mapped[str]
    active: Mapped[bool] = mapped_column(default=True)
    featured: Mapped[bool] = mapped_column(default=False)
    tint: Mapped[str] = mapped_column(default="neutral")
    colors: Mapped[list] = mapped_column(JSON, default=list)
    image_data: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    image_mimetype: Mapped[str | None]
    variants: Mapped[list["Variant"]] = relationship(back_populates="product", order_by="Variant.id")

    def __str__(self):
        return self.name


class Variant(Base):
    __tablename__ = "variants"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    label: Mapped[str]
    tint: Mapped[str | None]
    price: Mapped[int]
    active: Mapped[bool] = mapped_column(default=True)
    product: Mapped[Product] = relationship(back_populates="variants")
    colors: Mapped[list["VariantColor"]] = relationship(order_by="VariantColor.id", lazy="selectin")

    def __str__(self):
        return self.label


class VariantColor(Base):
    """A color a form is available in, with its own optional photo."""
    __tablename__ = "variant_colors"
    id: Mapped[int] = mapped_column(primary_key=True)
    variant_id: Mapped[int] = mapped_column(ForeignKey("variants.id"), index=True)
    color: Mapped[str]
    image_data: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    image_mimetype: Mapped[str | None]


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_telegram_id: Mapped[str | None] = mapped_column(index=True)
    customer_name: Mapped[str]
    phone_number: Mapped[str | None]
    postal_code: Mapped[str]
    address: Mapped[str]
    total_price: Mapped[int]
    receipt_file_id: Mapped[str | None]
    awaiting_receipt: Mapped[bool] = mapped_column(default=False, server_default=false())
    status: Mapped[str] = mapped_column(default="pending_payment")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    lines: Mapped[list["OrderItem"]] = relationship(lazy="selectin", order_by="OrderItem.id")


class OrderItem(Base):
    """A copy of name and price, so later edits don't change old orders."""
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    name: Mapped[str]
    unit_price: Mapped[int]
    quantity: Mapped[int]
    product_id: Mapped[int | None]


class FsmState(Base):
    """Half-finished bot conversations, so a restart doesn't lose them."""
    __tablename__ = "fsm_state"
    key: Mapped[str] = mapped_column(primary_key=True)
    state: Mapped[str | None]
    data: Mapped[dict] = mapped_column(JSON, default=dict)


class Faq(Base):
    __tablename__ = "faq"
    key: Mapped[str] = mapped_column(primary_key=True)
    question: Mapped[str]
    answer: Mapped[str]


class Contact(Base):
    __tablename__ = "contact_info"
    id: Mapped[int] = mapped_column(primary_key=True)
    content: Mapped[str]
