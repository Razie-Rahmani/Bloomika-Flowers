"""
Customer-facing bot handlers.

/start branches into either the customer welcome menu or the admin panel
based on ADMIN_ID. The admin branch here just shows the
keyboard; the actual admin flows live in admin.py.
"""
from io import BytesIO

from aiogram import F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from .. import db
from ..catalog import CARD, pay_text
from ..config import ADMIN_ID, SHOP_NAME
from .setup import bot, dp
from .keyboards import admin_menu_keyboard, customer_main_menu_keyboard, faq_menu_keyboard
from .notifs import STATUS_LABELS, notify_admin_receipt, update_order_status_and_notify


@dp.message(Command("start"))
async def start(message: Message):
    if message.from_user.id == ADMIN_ID:
        await message.answer(f"{SHOP_NAME} admin panel", reply_markup=admin_menu_keyboard())
        return

    text = f"به بلومیکا خوش آمدید! 🌸 برای دیدن گل‌ها و ثبت سفارش، فروشگاه را باز کنید."
    await message.answer(text, reply_markup=customer_main_menu_keyboard())


# Registered here (before admin.py's input handler) so they aren't read as input.
@dp.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("لغو شد. برای منو /start را بفرستید.")


async def send_orders(message: Message, user_id: int):
    orders = db.list_customer_orders(str(user_id), limit=10)
    if not orders:
        await message.answer("هنوز سفارشی ندارید.")
    for o in orders:  # newest first
        items = "\n".join(f"• {x['name']} × {x['quantity']}: {x['unit_price']:,}" for x in o["lines"])
        unpaid = o["status"] in (db.STATUS_PENDING_PAYMENT, db.STATUS_REJECTED)
        button = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
            text="💳 پرداخت", callback_data=f"pay_{o['id']}")]]) if unpaid else None
        await message.answer(
            f"سفارش #{o['id']}\n{items}\nجمع: {o['total_price']:,} تومان\n"
            f"وضعیت: {STATUS_LABELS.get(o['status'], o['status'])}", reply_markup=button)


@dp.message(Command("myorders"))
async def my_orders(message: Message):
    await send_orders(message, message.from_user.id)


@dp.callback_query(F.data == "my_orders")
async def my_orders_button(callback: CallbackQuery):
    await send_orders(callback.message, callback.from_user.id)
    await callback.answer()


@dp.callback_query(F.data.startswith("pay_"))
async def pay(callback: CallbackQuery):
    order = db.choose_for_payment(int(callback.data[4:]), str(callback.from_user.id))
    if not order:
        await callback.answer("این سفارش قابل پرداخت نیست.", show_alert=True)
        return
    items = "\n".join(f"• {x['name']} × {x['quantity']}: {x['unit_price'] * x['quantity']:,}" for x in order["lines"])
    await callback.message.answer(
        f"رسید سفارش #{order['id']}\n{items}\nجمع: {order['total_price']:,} تومان\n\n"
        f"کارت: {CARD}\n\n{pay_text(order['id'])}")
    await callback.answer()


@dp.callback_query(F.data == "faq_menu")
async def show_faq_menu(callback: CallbackQuery):
    faqs = db.get_faqs()
    await callback.message.answer("یک سؤال انتخاب کنید:", reply_markup=faq_menu_keyboard(faqs))
    await callback.answer()


@dp.callback_query(F.data.startswith("faq_") & ~F.data.contains("menu"))
async def answer_faq(callback: CallbackQuery):
    faq = db.get_faq(callback.data)
    answer = faq["answer"] if faq else "هنوز پاسخی برای این سؤال ثبت نشده است."
    await callback.message.answer(answer)
    await callback.answer()


@dp.callback_query(F.data == "contact_us")
async def show_contact_us(callback: CallbackQuery):
    text = db.get_contact_info() or "اطلاعات تماس هنوز ثبت نشده است."
    await callback.message.answer(text)
    await callback.answer()


# ============================================================
# Receipt intake. Receipts come in as a normal Telegram photo message to
# the bot (not a REST upload) — large uploads were silently dropped at the
# platform/proxy level before reaching the backend, and small uploads were
# flaky specifically inside Telegram's iOS Mini App WebView. Neither is
# fixable from application code, so this reuses the same bot.download()
# mechanism already used for product photos, which is proven reliable.
#
# Tradeoff: only works for customers who opened the shop through the bot
# (so customer_telegram_id is populated) — opening the frontend URL
# directly in a browser is not a supported path for payment.
# ============================================================

@dp.message(F.photo, F.from_user.id != ADMIN_ID)
async def customer_receipt_photo(message: Message):
    order = db.get_latest_pending_payment_order(str(message.from_user.id))
    if not order:
        await message.answer(
            "سفارشی برای این رسید پیدا نشد. لطفاً اول سفارش ثبت کنید و بعد رسید را بفرستید."
        )
        return

    largest = message.photo[-1]
    buf = BytesIO()
    await bot.download(largest, destination=buf)
    contents = buf.getvalue()

    order_id = order["id"]
    order = await update_order_status_and_notify(order_id, db.STATUS_PENDING_CONFIRMATION)
    if not order:  # e.g. two photos sent at once
        return
    db.set_receipt(order_id, largest.file_id)

    await notify_admin_receipt(order, contents, f"receipt_{order['id']}.jpg")