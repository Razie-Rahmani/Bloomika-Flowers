"""Admin buttons for a flower's colors and single/bouquet prices."""
from aiogram import F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from .. import db
from ..catalog import COLORS
from ..catalog import FORMS as FORM_NAMES
from ..config import ADMIN_ID
from .setup import dp

FORMS = {str(i): name for i, name in enumerate(FORM_NAMES)}


class Options(StatesGroup):
    price = State()


def options_keyboard(product_id: int) -> InlineKeyboardMarkup:
    product = db.get_product(product_id)
    colors = [InlineKeyboardButton(text=("✅ " if key in product["colors"] else "") + name,
                                   callback_data=f"pcol_{product_id}_{key}") for key, name in COLORS.items()]
    prices = {v["label"]: v["price"] for v in product["variants"]}
    forms = [[InlineKeyboardButton(text=f"{label}: {prices.get(label, '—')}",
                                   callback_data=f"pform_{product_id}_{key}")] for key, label in FORMS.items()]
    return InlineKeyboardMarkup(inline_keyboard=[colors[i:i + 3] for i in range(0, len(colors), 3)] + forms)


@dp.callback_query(F.data.startswith("popt_"), F.from_user.id == ADMIN_ID)
async def show_options(callback: CallbackQuery):
    product_id = int(callback.data.split("_")[1])
    await callback.message.answer("Tap colors to select. Tap a form to set its price.",
                                  reply_markup=options_keyboard(product_id))
    await callback.answer()


@dp.callback_query(F.data.startswith("pcol_"), F.from_user.id == ADMIN_ID)
async def toggle(callback: CallbackQuery):
    _, product_id, color = callback.data.split("_")
    db.toggle_color(int(product_id), color)
    await callback.message.edit_reply_markup(reply_markup=options_keyboard(int(product_id)))
    await callback.answer()


@dp.callback_query(F.data.startswith("pform_"), F.from_user.id == ADMIN_ID)
async def ask_price(callback: CallbackQuery, state: FSMContext):
    _, product_id, form = callback.data.split("_")
    await state.set_state(Options.price)
    await state.set_data({"product_id": int(product_id), "form": form})
    await callback.message.answer(f"Price for {FORMS[form]} (0 = not offered):")
    await callback.answer()


@dp.message(Options.price, F.from_user.id == ADMIN_ID)
async def save_price(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if not text.isdecimal() or len(text) > 10:
        await message.answer("Send numbers only, or /cancel.")
        return
    data = await state.get_data()
    db.set_form_price(data["product_id"], FORMS[data["form"]], int(text))
    await state.clear()
    await message.answer("Saved.", reply_markup=options_keyboard(data["product_id"]))
