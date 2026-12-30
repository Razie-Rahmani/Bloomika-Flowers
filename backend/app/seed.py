"""Demo catalog, used only by the development database."""
from .catalog import BOUQUET, SINGLE
from .db import create_product, get_product, list_products, set_form_price, toggle_color
from .orm import Product, Session

# name, category, colors, description, single price, bouquet price (0 = not offered)
FLOWERS = [
    ("رز", "رز", ["red", "pink", "white", "mixed"], "رز دست‌چین.", 60000, 450000),
    ("ادریسی", "ادریسی", ["blue", "purple"], "ادریسی تازه.", 0, 380000),
    ("لاله", "لاله", ["yellow", "red", "mixed"], "لاله‌ی شاداب.", 40000, 320000),
]


def seed() -> None:
    if list_products():
        return
    for i, (name, category, colors, text, single, bouquet) in enumerate(FLOWERS):
        pid = create_product(name, single or bouquet, category, text)
        with Session.begin() as s:
            p = s.get(Product, pid)
            p.colors, p.featured = colors, i == 0
        for label, price in ((SINGLE, single), (BOUQUET, bouquet)):
            if price:
                set_form_price(pid, label, price)
        for v in get_product(pid)["variants"]:
            for color in colors:
                toggle_color(v["id"], color)
