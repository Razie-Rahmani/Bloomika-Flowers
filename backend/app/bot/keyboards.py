"""
Every InlineKeyboardMarkup the bot sends, in one place.
"""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from ..config import SHOP_FRONTEND_URL

BACK_BUTTON = InlineKeyboardButton(text="Back", callback_data="admin_back")


def admin_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Edit Products", callback_data="admin_products")],
        [InlineKeyboardButton(text="View Orders", callback_data="admin_orders")],
        [InlineKeyboardButton(text="Edit FAQ", callback_data="admin_faq")],
        [InlineKeyboardButton(text="Edit Contact Info", callback_data="admin_contact")],
    ])


def customer_main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="سفارش‌های من", callback_data="my_orders")],
        [InlineKeyboardButton(text="سؤالات متداول", callback_data="faq_menu")],
        [InlineKeyboardButton(text="تماس با ما", callback_data="contact_us")],
        [InlineKeyboardButton(text="ورود به فروشگاه 🌸", web_app=WebAppInfo(url=SHOP_FRONTEND_URL))],
    ])


def faq_menu_keyboard(faqs: list[dict]) -> InlineKeyboardMarkup:
    """Built from whatever's actually in the faq table, so a new/renamed FAQ
    entry shows up here automatically."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f["question"], callback_data=f["key"])]
        for f in faqs
    ])


def order_list_keyboard(orders: list[dict]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=f"#{o['id']} - {o['customer_name']} ({o['status']})", callback_data=f"oview_{o['id']}")]
        for o in orders
    ]
    buttons.append([BACK_BUTTON])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def order_detail_keyboard(order_id: int, include_deliver: bool = True) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="Confirm", callback_data=f"confirm_{order_id}")],
        [InlineKeyboardButton(text="Reject", callback_data=f"reject_{order_id}")],
    ]
    if include_deliver:
        buttons.append([InlineKeyboardButton(text="Mark Delivered", callback_data=f"deliver_{order_id}")])
    buttons.append([InlineKeyboardButton(text="Back", callback_data="admin_orders")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def product_list_keyboard(products: list[dict]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=f"{p['name']} - {p['price']}", callback_data=f"pview_{p['id']}")]
        for p in products
    ]
    buttons.append([InlineKeyboardButton(text="Add New Product", callback_data="padd")])
    buttons.append([BACK_BUTTON])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def product_detail_keyboard(product_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Name", callback_data=f"pedit_name_{product_id}")],
        [InlineKeyboardButton(text="Price", callback_data=f"pedit_price_{product_id}")],
        [InlineKeyboardButton(text="Description", callback_data=f"pedit_description_{product_id}")],
        [InlineKeyboardButton(text="Photo", callback_data=f"pedit_photo_{product_id}")],
        [InlineKeyboardButton(text="Colors and forms", callback_data=f"popt_{product_id}")],
        [InlineKeyboardButton(text="Delete", callback_data=f"pdel_{product_id}")],
        [InlineKeyboardButton(text="Back", callback_data="admin_products")],
    ])


def faq_admin_list_keyboard(faqs: list[dict]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=f["question"], callback_data=f"faqedit_{f['key']}")]
        for f in faqs
    ]
    buttons.append([BACK_BUTTON])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def done_keyboard(product_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Main menu", callback_data="admin_back")],
        [InlineKeyboardButton(text="Continue editing", callback_data=f"pview_{product_id}")],
        [InlineKeyboardButton(text="Edit or add another", callback_data="admin_products")],
    ])
