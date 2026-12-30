"""Admin buttons: forms (bouquet / single), their price, colors and photos."""
from io import BytesIO

from aiogram import F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton as Button, InlineKeyboardMarkup, Message

from .. import db
from ..catalog import COLORS, FORMS
from ..config import ADMIN_ID
from .keyboards import done_keyboard
from .setup import bot, dp


class Options(StatesGroup):
    price = State()
    photo = State()


def options_keyboard(product_id: int) -> InlineKeyboardMarkup:
    prices = {v["label"]: v["price"] for v in db.get_product(product_id)["variants"]}
    rows = [[Button(text=f"{name}: {prices.get(name, '—')}", callback_data=f"pform_{product_id}_{i}")]
            for i, name in enumerate(FORMS)]
    rows.append([Button(text="Done", callback_data=f"pdone_{product_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def form_keyboard(variant_id: int) -> InlineKeyboardMarkup:
    v = db.get_variant(variant_id)
    form = FORMS.index(v["label"])
    rows = []
    for key, name in COLORS.items():
        row = [Button(text=("✅ " if key in v["colors"] else "") + name, callback_data=f"vcol_{variant_id}_{key}")]
        if key in v["colors"]:
            row.append(Button(text="Photo ✓" if v["colors"][key] else "Add photo",
                              callback_data=f"vpic_{variant_id}_{key}"))
        rows.append(row)
    rows.append([Button(text=f"Price: {v['price']}", callback_data=f"vprice_{v['product_id']}_{form}")])
    rows.append([Button(text="Back", callback_data=f"popt_{v['product_id']}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _variant_id(product_id: int, form: int):
    return next((v["id"] for v in db.get_product(product_id)["variants"] if v["label"] == FORMS[form]), None)


@dp.callback_query(F.data.startswith("popt_"), F.from_user.id == ADMIN_ID)
async def show_options(callback: CallbackQuery):
    await callback.message.answer("Choose a form:", reply_markup=options_keyboard(int(callback.data[5:])))
    await callback.answer()


@dp.callback_query(F.data.startswith("pdone_"), F.from_user.id == ADMIN_ID)
async def done(callback: CallbackQuery):
    await callback.message.answer("Successfully updated! What to do next?",
                                  reply_markup=done_keyboard(int(callback.data[6:])))
    await callback.answer()


@dp.callback_query(F.data.startswith("pform_") | F.data.startswith("vprice_"), F.from_user.id == ADMIN_ID)
async def form_menu(callback: CallbackQuery, state: FSMContext):
    action, product_id, form = callback.data.split("_")
    variant_id = _variant_id(int(product_id), int(form))
    if variant_id and action == "pform":
        await callback.message.answer(f"{FORMS[int(form)]}: colors", reply_markup=form_keyboard(variant_id))
    else:
        await state.set_state(Options.price)
        await state.set_data({"product_id": int(product_id), "form": int(form)})
        await callback.message.answer(f"Price for {FORMS[int(form)]} (0 = not offered):")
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
    variant_id = _variant_id(data["product_id"], data["form"])
    keyboard = form_keyboard(variant_id) if variant_id else options_keyboard(data["product_id"])
    await message.answer("Saved.", reply_markup=keyboard)


@dp.callback_query(F.data.startswith("vcol_"), F.from_user.id == ADMIN_ID)
async def toggle(callback: CallbackQuery):
    _, variant_id, color = callback.data.split("_")
    db.toggle_color(int(variant_id), color)
    await callback.message.edit_reply_markup(reply_markup=form_keyboard(int(variant_id)))
    await callback.answer()


@dp.callback_query(F.data.startswith("vpic_"), F.from_user.id == ADMIN_ID)
async def ask_photo(callback: CallbackQuery, state: FSMContext):
    _, variant_id, color = callback.data.split("_")
    await state.set_state(Options.photo)
    await state.set_data({"variant_id": int(variant_id), "color": color})
    await callback.message.answer("Send a transparent PNG or WebP as a FILE (not as a photo).")
    await callback.answer()


@dp.message(Options.photo, F.from_user.id == ADMIN_ID, F.document)
async def save_photo(message: Message, state: FSMContext):
    data, buf = await state.get_data(), BytesIO()
    await bot.download(message.document, destination=buf)
    if not db.save_color_image(data["variant_id"], data["color"], buf.getvalue(), message.document.mime_type):
        await message.answer("Not saved: send a PNG or WebP under 5 MB, or /cancel.")
        return
    await state.clear()
    await message.answer("Photo saved.", reply_markup=form_keyboard(data["variant_id"]))


@dp.message(Options.photo, F.from_user.id == ADMIN_ID)
async def not_a_file(message: Message):
    await message.answer("Send it as a file, or /cancel.")
