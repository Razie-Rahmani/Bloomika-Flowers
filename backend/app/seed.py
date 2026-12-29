"""Demo catalog, used only by the development database."""
from .db import create_product, list_products
from .orm import Product, Session, Variant

# name, category, price, tint, description, variants (label, price, tint)
FLOWERS = [
    ("رز عشق", "دسته‌گل", 450000, "red", "رز تازه با برگ اکالیپتوس.", [("۷ شاخه", 450000, "red"), ("۱۲ شاخه", 720000, "red")]),
    ("ادریسی آسمان", "گلدان", 380000, "blue", "ادریسی آبی در گلدان سرامیکی.", []),
    ("لاله آفتاب", "دسته‌گل", 320000, "yellow", "لاله‌های زرد و شاداب.", []),
    ("ارکیده", "گلدان", 690000, "purple", "ارکیده‌ی دو شاخه.", [("بنفش", 690000, "purple"), ("سفید", 690000, "neutral")]),
    ("رنگین‌کمان", "باکس گل", 850000, "mixed", "ترکیب گل‌های فصل.", []),
]


def seed() -> None:
    if list_products():
        return
    for i, (name, category, price, tint, text, variants) in enumerate(FLOWERS):
        pid = create_product(name, price, category, text)
        with Session.begin() as s:
            p = s.get(Product, pid)
            p.tint, p.featured = tint, i == 0
            s.add_all(Variant(product_id=pid, label=a, price=b, tint=c) for a, b, c in variants)
