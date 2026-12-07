"""Hech qaysi handler ushlamagan xabarlar/tugmalar uchun (eng oxirgi ulanadi)."""
from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

import db
from keyboards import main_kb
from texts import t

router = Router(name="fallback")


@router.callback_query(F.data.startswith("a:"))
async def cb_admin_fallback(c: CallbackQuery):
    if not db.is_admin(c.from_user.id):
        return await c.answer(t("not_admin"), show_alert=True)
    await c.answer("⌛ Sessiya tugagan. /admin ni qaytadan oching.", show_alert=True)


@router.callback_query()
async def cb_any(c: CallbackQuery):
    await c.answer(t("noop"))


@router.message(F.text, F.chat.type == "private")
async def msg_unknown(m: Message):
    await m.answer(t("unknown"), reply_markup=main_kb(m.from_user.id))
