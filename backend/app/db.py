"""Every query in the app. The bot and the API both call these."""
from sqlalchemy import select, update

from .config import APP_ENV
from .orm import Base, Contact, Faq, Order, OrderItem, Product, Session, Variant, VariantColor, engine

# --- Order status values ---
# `WHERE status = ...` queries. Template uses underscores throughout.
STATUS_PENDING_PAYMENT = "pending_payment"
STATUS_PENDING_CONFIRMATION = "pending_confirmation"
STATUS_CONFIRMED = "confirmed"
STATUS_REJECTED = "rejected"
STATUS_DELIVERED = "delivered"


def init_db() -> None:
    """Creates missing tables and default texts. Safe to run on every boot."""
    # Production tables are managed by "alembic upgrade head".
    if APP_ENV == "development":
        Base.metadata.create_all(engine)
    with Session.begin() as s:
        if not s.scalar(select(Contact).limit(1)):
            s.add(Contact(content="📞 09120000000\n📷 instagram.com/bloomika_flowers\nپاسخگویی: هر روز ۹ صبح تا ۹ شب"))
        if not s.scalar(select(Faq).limit(1)):
            s.add_all([
                Faq(key="faq_availability", question="موجود است؟", answer="بله، محصولات موجود است!"),
                Faq(key="faq_price", question="قیمت چقدر است؟", answer="قیمت‌ها داخل مینی‌اپ مشخص شده."),
                Faq(key="faq_delivery", question="ارسال دارید؟", answer="بله، ارسال داریم."),
            ])


# --- Products ---

def _product(p: Product, has_image: bool) -> dict:
    variants = [{"id": v.id, "label": v.label, "price": v.price, "colors": [
        {"key": c.color, "image_url": f"/colors/{c.id}/photo" if c.image_mimetype else None}
        for c in v.colors]} for v in p.variants if v.active]
    return {"id": p.id, "name": p.name, "description": p.description, "price": p.price,
            "category": p.category, "has_image": has_image, "featured": p.featured, "variants": variants,
            "colors": list(dict.fromkeys(c["key"] for v in variants for c in v["colors"]))}


def _products(*where) -> list[dict]:
    query = select(Product, Product.image_data.is_not(None)).where(Product.active, *where).order_by(Product.id)
    with Session() as s:
        return [_product(p, has_image) for p, has_image in s.execute(query)]


def list_products():
    return _products()


def get_product(product_id: int):
    found = _products(Product.id == product_id)
    return found[0] if found else None


def create_product(name: str, price: int, category: str, description: str | None = None) -> int:
    with Session.begin() as s:
        product = Product(name=name, price=price, category=category, description=description)
        s.add(product)
        s.flush()
        return product.id


def _set(model, key, **values) -> None:
    with Session.begin() as s:
        row = s.get(model, key)
        if row:
            for name, value in values.items():
                setattr(row, name, value)


def update_product(product_id: int, **fields):
    _set(Product, product_id, **{k: v for k, v in fields.items() if v is not None})
    return get_product(product_id)


def toggle_color(variant_id: int, color: str) -> None:
    with Session.begin() as s:
        row = s.scalar(select(VariantColor).where(VariantColor.variant_id == variant_id, VariantColor.color == color))
        if row:
            s.delete(row)
        else:
            s.add(VariantColor(variant_id=variant_id, color=color))


def get_variant(variant_id: int):
    with Session() as s:
        v = s.get(Variant, variant_id)
        return v and {"id": v.id, "product_id": v.product_id, "label": v.label, "price": v.price,
                      "colors": {c.color: c.image_mimetype is not None for c in v.colors}}


def save_color_image(variant_id: int, color: str, data: bytes, mimetype: str) -> bool:
    start = IMAGE_STARTS.get(mimetype)
    if not start or len(data) > MAX_IMAGE_BYTES or not data.startswith(start):
        return False
    with Session.begin() as s:
        row = s.scalar(select(VariantColor).where(VariantColor.variant_id == variant_id, VariantColor.color == color))
        if not row:
            return False
        row.image_data, row.image_mimetype = data, mimetype
    return True


def get_color_image(color_id: int):
    with Session() as s:
        row = s.get(VariantColor, color_id)
        return (row.image_data, row.image_mimetype) if row and row.image_mimetype else None


def set_form_price(product_id: int, label: str, price: int) -> None:
    """Price 0 means the flower isn't offered in this form."""
    with Session.begin() as s:
        v = s.scalar(select(Variant).where(Variant.product_id == product_id, Variant.label == label))
        if not v:
            v = Variant(product_id=product_id, label=label, price=price)
            s.add(v)
        v.price, v.active = price or v.price, price > 0


def delete_product(product_id: int) -> None:
    """Hides the product, so it can be restored from the admin panel."""
    _set(Product, product_id, active=False)


MAX_IMAGE_BYTES = 5 * 1024 * 1024
IMAGE_STARTS = {"image/jpeg": b"\xff\xd8\xff", "image/png": b"\x89PNG", "image/webp": b"RIFF"}


def save_product_image(product_id: int, data: bytes, mimetype: str) -> bool:
    """False if the file is too big or isn't really that kind of image."""
    start = IMAGE_STARTS.get(mimetype)
    if not start or len(data) > MAX_IMAGE_BYTES or not data.startswith(start):
        return False
    _set(Product, product_id, image_data=data, image_mimetype=mimetype)
    return True


def set_receipt(order_id: int, file_id: str) -> None:
    _set(Order, order_id, receipt_file_id=file_id)


def get_product_image(product_id: int):
    with Session() as s:
        row = s.execute(select(Product.image_data, Product.image_mimetype)
                        .where(Product.id == product_id)).first()
    if not row or row[0] is None:
        return None
    return row[0], row[1] or "image/jpeg"


# --- Orders ---

def create_order(customer_telegram_id: str, customer_name: str, address: str,
                 phone_number: str, postal_code: str, lines: list[dict], total_price: int) -> int:
    with Session.begin() as s:
        order = Order(customer_telegram_id=customer_telegram_id, customer_name=customer_name,
                      address=address, phone_number=phone_number, postal_code=postal_code,
                      total_price=total_price, lines=[OrderItem(**line) for line in lines])
        s.add(order)
        s.flush()
        order_id = order.id
    choose_for_payment(order_id, customer_telegram_id)
    return order_id


def _order(o: Order) -> dict:
    data = {c.name: getattr(o, c.name) for c in Order.__table__.columns}
    data["items"] = {line.name: line.quantity for line in o.lines}
    data["lines"] = [{"name": x.name, "unit_price": x.unit_price, "quantity": x.quantity,
                      "product_id": x.product_id} for x in o.lines]
    return data


def _orders(*where, limit: int | None = None) -> list[dict]:
    query = select(Order).where(*where).order_by(Order.id.desc()).limit(limit)
    with Session() as s:
        return [_order(o) for o in s.scalars(query)]


def list_orders(limit: int | None = None):
    return _orders(limit=limit)


def get_order(order_id: int):
    found = _orders(Order.id == order_id)
    return found[0] if found else None


def list_customer_orders(customer_telegram_id: str, limit: int = 5):
    return _orders(Order.customer_telegram_id == customer_telegram_id, limit=limit)


def choose_for_payment(order_id: int, customer_telegram_id: str) -> dict | None:
    """The customer's next photo is the receipt of this order."""
    order = get_order(order_id)
    if (not order or order["customer_telegram_id"] != customer_telegram_id
            or order["status"] not in (STATUS_PENDING_PAYMENT, STATUS_REJECTED)):
        return None
    with Session.begin() as s:
        s.execute(update(Order).where(Order.customer_telegram_id == customer_telegram_id)
                  .values(awaiting_receipt=False))
        s.execute(update(Order).where(Order.id == order_id).values(awaiting_receipt=True))
    return order


def get_latest_pending_payment_order(customer_telegram_id: str):
    chosen = _orders(Order.customer_telegram_id == customer_telegram_id, Order.awaiting_receipt,
                     Order.status.in_([STATUS_PENDING_PAYMENT, STATUS_REJECTED]), limit=1)
    if chosen:
        return chosen[0]
    found = _orders(Order.customer_telegram_id == customer_telegram_id,
                    Order.status.in_([STATUS_PENDING_PAYMENT, STATUS_REJECTED]), limit=1)
    return found[0] if found else None


# new status -> statuses it may be reached from
ALLOWED_FROM = {
    STATUS_PENDING_CONFIRMATION: [STATUS_PENDING_PAYMENT, STATUS_REJECTED],
    STATUS_CONFIRMED: [STATUS_PENDING_PAYMENT, STATUS_PENDING_CONFIRMATION, STATUS_REJECTED],
    STATUS_REJECTED: [STATUS_PENDING_PAYMENT, STATUS_PENDING_CONFIRMATION],
    STATUS_DELIVERED: [STATUS_CONFIRMED],
}


def set_order_status(order_id: int, status: str):
    """None if the order is missing or the change isn't allowed. The check is
    inside the UPDATE, so a double tap can't notify twice."""
    with Session.begin() as s:
        changed = s.execute(update(Order).where(
            Order.id == order_id, Order.status.in_(ALLOWED_FROM.get(status, []))
        ).values(status=status)).rowcount
    return get_order(order_id) if changed else None


# --- FAQ and contact info ---

def _faq(f: Faq) -> dict:
    return {"key": f.key, "question": f.question, "answer": f.answer}


def get_faqs():
    with Session() as s:
        return [_faq(f) for f in s.scalars(select(Faq).order_by(Faq.key))]


def get_faq(key: str):
    with Session() as s:
        row = s.get(Faq, key)
        return _faq(row) if row else None


def update_faq_answer(key: str, answer: str):
    _set(Faq, key, answer=answer)
    return get_faq(key)


def get_contact_info():
    with Session() as s:
        return s.scalar(select(Contact.content).order_by(Contact.id).limit(1))


def update_contact_info(content: str):
    with Session.begin() as s:
        row = s.scalar(select(Contact).order_by(Contact.id).limit(1))
        if row:
            row.content = content
        else:
            s.add(Contact(content=content))
    return content
