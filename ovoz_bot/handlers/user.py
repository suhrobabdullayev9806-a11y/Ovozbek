"""Oddiy foydalanuvchi: /start, menyu, reyting, random, yordam, majburiy obuna eshigi."""
from __future__ import annotations

import re

from aiogram import BaseMiddleware, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import db
from config import cfg
from keyboards import admin_link, back_row, btn, cancel_kb, e, kb, main_kb, main_rows, num, rnd_kb, sub_rows
from services import forced_list_text, unsubscribed
from texts import t
from utils import parse_range, show

router = Router(name="user")


class Rnd(StatesGroup):
    wait_range = State()


def _start_payload(m: Message) -> str:
    parts = (m.text or "").split(maxsplit=1)
    if parts and parts[0].split("@")[0] == "/start" and len(parts) > 1:
        return parts[1].strip()[:64]
    return ""


def parse_payload(payload: str) -> tuple[str, int, int]:
    """'vote_5_401' -> ('vote', 5, 401); 'join_3' -> ('join', 3, 0); boshqasi -> ('', 0, 0)"""
    m = re.fullmatch(r"vote_(\d+)_(\d+)", payload or "")
    if m:
        return "vote", int(m[1]), int(m[2])
    m = re.fullmatch(r"ref_(\d+)_(\d+)", payload or "")
    if m:
        return "ref", int(m[1]), int(m[2])
    m = re.fullmatch(r"link_(\d+)", payload or "")
    if m:
        return "link", int(m[1]), 0
    m = re.fullmatch(r"join_(\d+)", payload or "")
    if m:
        return "join", int(m[1]), 0
    return "", 0, 0


# ═════════════ Eshik (ban / bot o'chiq / majburiy obuna) ═════════════
class Gate(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = event.from_user
        if user is None or user.is_bot:
            return await handler(event, data)
        row = db.upsert_user(user)
        data["db_user"] = row
        is_cb = isinstance(event, CallbackQuery)
        chat = event.message.chat if is_cb and event.message else (None if is_cb else event.chat)
        private = chat is None or chat.type == "private"
        admin = db.is_admin(user.id)

        async def deny(text: str):
            if is_cb:
                await event.answer(text, show_alert=True)
            elif private:
                await event.answer(text)

        if row["banned"] and not admin:
            return await deny(t("banned"))
        if not db.get_flag("enabled") and not admin:
            return await deny(t("bot_off").replace("<b>", "").replace("</b>", ""))

        # Majburiy obuna faqat shaxsiy chatda, adminlarga tegmaydi
        if private and not admin and not (is_cb and event.data == "fcheck"):
            miss = await unsubscribed(event.bot, user.id)
            if miss:
                text = t("forced_need") + "\n\n" + forced_list_text(miss)
                payload = _start_payload(event) if isinstance(event, Message) else ""
                if payload:
                    # /start vote_.. yoki join_.. havolasini eslab qolamiz — obunadan keyin davom etadi
                    db.set_pending(user.id, payload)
                    if payload.startswith(("vote_", "ref_")):
                        text = t("ov_dv_need_sub", list=forced_list_text(miss))
                if is_cb:
                    await event.answer(t("forced_need"), show_alert=True)
                    await show(event, text, sub_rows(miss))
                else:
                    await event.answer(text, reply_markup=kb(sub_rows(miss)))
                return
        return await handler(event, data)


# ═════════════ Sahifalar ═════════════
async def main_page(ev, new: bool = False):
    uid = ev.from_user.id
    if new or isinstance(ev, Message):
        kw = {"message_effect_id": cfg.effect_id} if cfg.effect_id else {}
        target = ev if isinstance(ev, Message) else ev.message
        try:
            await target.answer(t("main_menu"), reply_markup=main_kb(uid), **kw)
        except Exception:
            await target.answer(t("main_menu"), reply_markup=main_kb(uid))
        return
    await show(ev, t("main_menu"), main_rows(uid))


@router.message(CommandStart())
async def cmd_start(m: Message, state: FSMContext):
    await state.clear()
    arg = _start_payload(m)
    db.pop_pending(m.from_user.id)  # eshikdan o'tdik — eski kutilayotgan havola kerak emas
    kind, cid, target = parse_payload(arg)
    if kind == "join":
        from handlers.contests import deep_join
        return await deep_join(m, state, cid)
    if kind in ("vote", "ref"):
        from handlers.contests import deep_vote
        return await deep_vote(m, cid, target, "ref" if kind == "ref" else "ch")
    if kind == "link":
        from handlers.contests import personal_link_page
        return await personal_link_page(m, cid)
    await main_page(m, new=True)


@router.message(Command("cancel"))
async def cmd_cancel(m: Message, state: FSMContext):
    await state.clear()
    await main_page(m, new=True)


@router.callback_query(F.data == "main")
async def cb_main(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await main_page(c)


@router.callback_query(F.data == "cancel")
async def cb_cancel(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer(t("effected"))
    await main_page(c)


@router.callback_query(F.data == "noop")
async def cb_noop(c: CallbackQuery):
    await c.answer(t("noop"))


@router.callback_query(F.data == "none")
async def cb_none(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()


@router.callback_query(F.data == "fcheck")
async def cb_fcheck(c: CallbackQuery, state: FSMContext):
    uid = c.from_user.id
    payload = db.get_pending(uid)
    kind, cid, target = parse_payload(payload)
    cont = db.get_contest(cid) if cid else None
    extra = cont["forced"] if cont else []
    miss = await unsubscribed(c.bot, uid, extra)
    if miss:
        await c.answer(t("forced_need"), show_alert=True)
        text = t("ov_dv_need_sub", list=forced_list_text(miss)) if kind in ("vote", "ref") \
            else t("forced_need") + "\n\n" + forced_list_text(miss)
        return await show(c, text, sub_rows(miss))
    db.pop_pending(uid)
    # Obunadan keyin to'xtab qolgan amalni davom ettiramiz
    if kind in ("vote", "ref"):
        from handlers.contests import deep_vote
        await c.answer(t("forced_ok"))
        return await deep_vote(c, cid, target, "ref" if kind == "ref" else "ch")
    if kind == "link":
        from handlers.contests import personal_link_page
        await c.answer(t("forced_ok"))
        return await personal_link_page(c, cid)
    if kind == "join":
        from handlers.contests import deep_join
        return await deep_join(c, state, cid)
    await c.answer(t("forced_ok"))
    await main_page(c)


# ─── Yordam ───
@router.callback_query(F.data == "help")
async def cb_help(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    text = t("help_title", max=db.get_int("max_forced"), admin=f'<a href="{admin_link()}">Admin</a>')
    await show(c, text, [back_row()])


# ─── Battle menyu ───
@router.callback_query(F.data == "bmenu")
async def cb_bmenu(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await show(c, t("battle_title"), [
        [btn(t("btn_ovoz"), "ovcreate", "success")],
        [btn(t("btn_ballik"), "bcreate", "primary")],
        [btn(t("btn_gbattle"), "gbcreate", "primary")],
        back_row(),
    ])


# ─── Reyting ───
async def rating_page(c: CallbackQuery, mine: bool = False):
    uid = c.from_user.id
    week = db.week_key()
    frm, to = db.week_range(week)
    if mine:
        u = db.get_user(uid)
        p, place = db.week_place(uid, week)
        text = (f"📈 <b>Mening natijam</b>\n\n🗓 Hafta: <b>{week}</b>\n📅 {frm} — {to}\n\n"
                f"🎉 Yaratgan konkurslarim: <b>{u['created']}</b>\n🎯 Ishtirok etganlarim: <b>{u['joined_cnt']}</b>\n"
                f"🏆 G‘oliblik: <b>{u['wins']}</b>\n⭐ Bu hafta: <b>{p}</b> ball • "
                f"{str(place) + '-o‘rin' if place else '—'}\n📊 Umumiy: <b>{u['points']}</b> ball")
        return await show(c, text, [back_row("rate")])
    text = t("rate_title", week=week, from_=frm, to=to, pc=db.get_int("pts_create"),
             pj=db.get_int("pts_join"), pw=db.get_int("pts_win"))
    top = db.weekly_top(week, 10)
    if not top:
        text += "\n\n" + t("rate_empty")
    else:
        medals = ["🥇", "🥈", "🥉"]
        for i, r in enumerate(top):
            name = e(db.user_label(r["id"]))
            if i < 3:
                text += "\n" + t("rate_top", medal=medals[i], i=i + 1, name=name, p=r["p"])
            else:
                text += "\n" + t("rate_row", i=i + 1, name=name, p=r["p"])
        p, place = db.week_place(uid, week)
        text += t("rate_my", p=p, place=f"{place}-o‘rin" if place else "reytingda emas",
                  total=db.get_user(uid)["points"])
    await show(c, text, [[btn(t("rate_mine"), "rate_mine", "primary")], back_row()])


@router.callback_query(F.data == "rate")
async def cb_rate(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await rating_page(c)


@router.callback_query(F.data == "rate_mine")
async def cb_rate_mine(c: CallbackQuery):
    await c.answer()
    await rating_page(c, mine=True)


# ─── Random son ───
import random as _random  # noqa: E402


async def random_page(ev, rng=None, roll=False):
    if roll:
        a, b = rng
        text = t("rnd_result", from_=num(a), to=num(b), num=num(_random.SystemRandom().randint(a, b)))
    else:
        text = t("rnd_title")
    await show(ev, text, rnd_kb())


@router.callback_query(F.data == "rnd")
async def cb_rnd(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await random_page(c)


@router.callback_query(F.data == "rnd_go")
async def cb_rnd_go(c: CallbackQuery, state: FSMContext):
    rng = (await state.get_data()).get("rnd_range") or (1, 100)
    await c.answer("🎲")
    await random_page(c, rng, roll=True)


@router.callback_query(F.data == "rnd_set")
async def cb_rnd_set(c: CallbackQuery, state: FSMContext):
    await state.set_state(Rnd.wait_range)
    await c.answer()
    await c.message.answer(t("rnd_prompt"), reply_markup=cancel_kb())


@router.message(Rnd.wait_range, F.text)
async def msg_rnd_range(m: Message, state: FSMContext):
    rng = parse_range(m.text)
    if rng is None:
        return await m.answer(t("rnd_bad"), reply_markup=cancel_kb())
    await state.clear()
    await state.update_data(rnd_range=rng)
    await random_page(m, rng, roll=True)
