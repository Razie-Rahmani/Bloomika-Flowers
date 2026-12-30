"""Order REST endpoints — create, list, and change status."""
import time

from aiogram.utils.web_app import safe_parse_webapp_init_data
from fastapi import APIRouter, Depends, HTTPException

from ..models import Order, StatusUpdate, Who
from ..deps import verify_admin_token
from .. import db
from ..catalog import CARD, COLORS, SINGLE, pay_text
from ..config import BOT_TOKEN
from ..bot.notifs import update_order_status_and_notify

router = APIRouter()


def _customer_id(init_data: str) -> str:
    """Accept only data signed by Telegram for this bot, at most a day old."""
    try:
        data = safe_parse_webapp_init_data(BOT_TOKEN, init_data)
    except ValueError:
        data = None
    if not data or not data.user or time.time() - data.auth_date.timestamp() > 86400:
        raise HTTPException(status_code=401, detail="Open the shop from the bot again")
    return str(data.user.id)


@router.post("/orders/")
def create_order(order: Order):
    customer_id = _customer_id(order.init_data)
    quantities: dict[tuple, int] = {}
    for item in order.items:
        key = (item.id, item.variant_id, tuple(sorted(set(item.colors))))
        quantities[key] = quantities.get(key, 0) + item.quantity

    lines, items, total = [], {}, 0
    for (product_id, variant_id, colors), quantity in quantities.items():
        product = db.get_product(product_id)
        if not product:
            raise HTTPException(status_code=400, detail="A product is no longer available")
        name, price = product["name"], product["price"]
        # A product with variants must be ordered as one of them.
        if product.get("variants") or variant_id is not None:
            variant = next((v for v in product.get("variants", []) if v["id"] == variant_id), None)
            if not variant:
                raise HTTPException(status_code=400, detail="Choose an available option")
            name, price = f"{name} - {variant['label']}", variant["price"]
        offered = product["colors"]
        single = name.endswith(SINGLE) or f" - {SINGLE}" in name
        if offered:
            if (not colors or not set(colors) <= set(offered)
                    or (len(colors) > 1 and (single or "mixed" in colors))):
                raise HTTPException(status_code=400, detail="Choose an available color")
            name += f" ({'، '.join(COLORS[c] for c in colors)})"
        elif colors:
            raise HTTPException(status_code=400, detail="Choose an available color")
        if name in items:
            name = f"{name} (#{variant_id or product_id})"
        items[name] = quantity
        lines.append({"name": name, "unit_price": price, "quantity": quantity, "product_id": product_id})
        total += price * quantity

    order_id = db.create_order(
        customer_id, order.customer_name, order.address,
        order.phone_number, order.postal_code, lines, total
    )
    return {"order_id": order_id, "status": db.STATUS_PENDING_PAYMENT,
            "items": items, "total_price": total}


@router.post("/orders/mine")
def my_orders(who: Who):
    keys = ("id", "status", "total_price", "lines", "created_at")
    return [{**{k: o[k] for k in keys}, "card": CARD, "pay_text": pay_text(o["id"])}
            for o in db.list_customer_orders(_customer_id(who.init_data), limit=20)]


@router.post("/orders/{order_id}/pay")
def pay(order_id: int, who: Who):
    if not db.choose_for_payment(order_id, _customer_id(who.init_data)):
        raise HTTPException(status_code=409, detail="This order can't be paid")
    return {"ok": True}


@router.get("/orders", dependencies=[Depends(verify_admin_token)])
def list_orders():
    return db.list_orders()


@router.patch("/orders/{order_id}", dependencies=[Depends(verify_admin_token)])
async def update_status(order_id: int, update: StatusUpdate):
    order = await update_order_status_and_notify(order_id, update.status)
    if order is None:
        raise HTTPException(status_code=409, detail="Order not found or change not allowed")
    return order