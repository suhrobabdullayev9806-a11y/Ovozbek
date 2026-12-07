"""Konkurs / battle: yaratish wizardi, ishtirok, ball yuborish, mening konkurslarim."""
from __future__ import annotations

import random as _random
import re
import time

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import channels
import db
import services as sv
import state as appstate
from config import cfg
from keyboards import back_row, btn, cancel_kb, cut, e, kb, main_kb, num, pager, sub_rows, urlbtn
from texts import t
from utils import pages_of, parse_battle_hashtag, parse_channels, parse_ovoz_condition, normalize_channel, show

router = Router(name="contests")
PER_PAGE = 6
MAX_OVOZ_PARTICIPANTS = 90


class Create(StatesGroup):
    ch = State()
    name = State()
    prize = State()
    forced = State()
    max = State()
    hours = State()
    ovoz_cond = State()
    ovoz_votes = State()
    ovoz_time = State()
    ovoz_both = State()
    preview = State()


class BNum(StatesGroup):
    waiting = State()


# ═════════════ YARATISH WIZARDI ═════════════
async def start_create(ev: CallbackQuery, state: FSMContext, ctype: str, mode: str):
    await state.clear()
    await state.update_data(g_type=ctype, g_mode=mode)
    await state.set_state(Create.ch)
    if ctype == "group":
        intro = t("gb_intro")
    elif mode == "ball":
        intro = t("bb_intro")
    elif mode == "ovoz":
        intro = t("ov_intro")
    else:
        intro = t("gc_intro")
    ask = t("gb_ask_ch") if ctype == "group" else t("gc_ask_ch")
    await ev.answer()
    await ev.message.answer(f"{intro}\n\n{ask}", reply_markup=cancel_kb())


@router.callback_query(F.data == "create")
async def cb_create(c: CallbackQuery, state: FSMContext):
    await start_create(c, state, "channel", "random")


@router.callback_query(F.data == "bcreate")
async def cb_bcreate(c: CallbackQuery, state: FSMContext):
    await start_create(c, state, "channel", "ball")


@router.callback_query(F.data == "gbcreate")
async def cb_gbcreate(c: CallbackQuery, state: FSMContext):
    await start_create(c, state, "group", "ball")


@router.callback_query(F.data == "ovcreate")
async def cb_ovcreate(c: CallbackQuery, state: FSMContext):
    await start_create(c, state, "channel", "ovoz")


@router.message(Create.ch)
async def w_channel(m: Message, state: FSMContext):
    fwd_chat = getattr(m, "forward_from_chat", None)
    if fwd_chat is None and getattr(m, "forward_origin", None) is not None:
        fwd_chat = getattr(m.forward_origin, "chat", None)
    if fwd_chat is not None:
        chat_ref: str | int = fwd_chat.id
    else:
        raw = (m.text or "").strip()
        if re.fullmatch(r"-100\d{5,}", raw):
            chat_ref = int(raw)
        else:
            ref = normalize_channel(raw)
            if not ref:
                return await m.answer(t("gc_bad_ch"), reply_markup=cancel_kb())
            chat_ref = "@" + ref
    try:
        info = await m.bot.get_chat(chat_ref)
    except TelegramAPIError:
        return await m.answer(t("gc_bad_ch"), reply_markup=cancel_kb())
    ref = info.username or ""
    label = "@" + ref if ref else (info.title or str(info.id))
    d = await state.get_data()
    want = d.get("g_type")
    if (want == "channel" and info.type != "channel") or \
            (want == "group" and info.type not in ("group", "supergroup")):
        return await m.answer(t("gb_no_bot"), reply_markup=cancel_kb())
    if not await sv.bot_is_admin(m.bot, info.id):
        key = "gb_not_admin" if want == "group" else "gc_not_admin"
        return await m.answer(t(key, ch=e(ref or label)), reply_markup=cancel_kb())
    if not await sv.user_is_admin(m.bot, info.id, m.from_user.id):
        return await m.answer(t("gc_user_no", ch=e(ref or label)), reply_markup=cancel_kb())
    await state.update_data(g_ch=ref, g_chat_label=label, g_chat_id=info.id)
    await state.set_state(Create.name)
    if d.get("g_mode") == "ovoz":
        await m.answer(t("ov_ask_name"), reply_markup=kb([
            [btn(t("ov_name_def_btn"), "ovname_def", "primary")],
            [btn(t("cancel"), "cancel", "danger")],
        ]))
    else:
        await m.answer(t("gc_ask_name"), reply_markup=cancel_kb())


async def _ask_prize_step(ev: Message | CallbackQuery, state: FSMContext):
    d = await state.get_data()
    await state.set_state(Create.prize)
    if d.get("g_mode") == "ovoz":
        rows = [
            [btn(t("ov_prize_secret_btn"), "ovprize_secret", "primary")],
            [btn(t("cancel"), "cancel", "danger")],
        ]
        if isinstance(ev, CallbackQuery):
            await ev.message.answer(t("ov_ask_prize"), reply_markup=kb(rows))
        else:
            await ev.answer(t("ov_ask_prize"), reply_markup=kb(rows))
    else:
        target = ev.message if isinstance(ev, CallbackQuery) else ev
        await target.answer(t("gc_ask_prize"), reply_markup=cancel_kb())


@router.callback_query(F.data == "ovname_def", StateFilter(Create.name))
async def cb_ovname_def(c: CallbackQuery, state: FSMContext):
    await state.update_data(g_name="Ovoz Battle")
    await c.answer()
    await _ask_prize_step(c, state)


@router.message(Create.name, F.text)
async def w_name(m: Message, state: FSMContext):
    name = m.text.strip()
    if len(name) < 3:
        return await m.answer(t("gc_bad_name"), reply_markup=cancel_kb())
    await state.update_data(g_name=name[:64])
    await _ask_prize_step(m, state)


def _ovoz_cond_kb():
    return kb([
        [btn(t("ov_cond_votes_btn"), "ovcond:votes", "primary"),
         btn(t("ov_cond_time_btn"), "ovcond:time", "primary")],
        [btn(t("ov_cond_both_btn"), "ovcond:both", "primary"),
         btn(t("ov_cond_none_btn"), "ovcond:none", "primary")],
        [btn(t("cancel"), "cancel", "danger")],
    ])


@router.callback_query(F.data == "ovprize_secret", StateFilter(Create.prize))
async def cb_ovprize_secret(c: CallbackQuery, state: FSMContext):
    await state.update_data(g_prize=t("ov_prize_secret"), g_forced=[], g_max=MAX_OVOZ_PARTICIPANTS)
    await state.set_state(Create.ovoz_cond)
    await c.answer()
    await c.message.answer(t("ov_ask_cond"), reply_markup=_ovoz_cond_kb())


@router.message(Create.prize, F.text)
async def w_prize(m: Message, state: FSMContext):
    prize = m.text.strip()
    if not prize:
        return await m.answer(t("gc_bad_prize"), reply_markup=cancel_kb())
    d = await state.get_data()
    if d.get("g_mode") == "ovoz":
        await state.update_data(g_prize=prize[:200], g_forced=[], g_max=MAX_OVOZ_PARTICIPANTS)
        await state.set_state(Create.ovoz_cond)
        return await m.answer(t("ov_ask_cond"), reply_markup=_ovoz_cond_kb())
    await state.update_data(g_prize=prize[:200], g_forced=[])
    await state.set_state(Create.forced)
    await fpick_page(m, [])


@router.callback_query(F.data.startswith("ovcond:"), StateFilter(Create.ovoz_cond))
async def cb_ovcond(c: CallbackQuery, state: FSMContext):
    kind = c.data.split(":")[1]
    await c.answer()
    if kind == "none":
        await state.update_data(g_target_votes=0, g_end_ts=0)
        await state.set_state(Create.preview)
        return await preview_page(c, state)
    if kind == "votes":
        await state.set_state(Create.ovoz_votes)
        return await c.message.answer(t("ov_ask_votes"), reply_markup=cancel_kb())
    if kind == "time":
        await state.set_state(Create.ovoz_time)
        return await c.message.answer(t("ov_ask_time"), reply_markup=cancel_kb())
    await state.set_state(Create.ovoz_both)
    await c.message.answer(t("ov_ask_both"), reply_markup=cancel_kb())


@router.message(Create.ovoz_cond, F.text)
async def w_ovoz_cond(m: Message, state: FSMContext):
    res = parse_ovoz_condition(m.text, cfg.timezone, mode="auto")
    if res is None:
        return await m.answer(t("ov_bad_cond"), reply_markup=_ovoz_cond_kb())
    tv, end_ts = res
    await state.update_data(g_target_votes=tv, g_end_ts=end_ts)
    await state.set_state(Create.preview)
    await preview_page(m, state)


@router.message(Create.ovoz_votes, F.text)
async def w_ovoz_votes(m: Message, state: FSMContext):
    res = parse_ovoz_condition(m.text, cfg.timezone, mode="votes")
    if res is None:
        return await m.answer(t("ov_bad_votes"), reply_markup=cancel_kb())
    await state.update_data(g_target_votes=res[0], g_end_ts=0)
    await state.set_state(Create.preview)
    await preview_page(m, state)


@router.message(Create.ovoz_time, F.text)
async def w_ovoz_time(m: Message, state: FSMContext):
    res = parse_ovoz_condition(m.text, cfg.timezone, mode="time")
    if res is None:
        return await m.answer(t("ov_bad_time"), reply_markup=cancel_kb())
    await state.update_data(g_target_votes=0, g_end_ts=res[1])
    await state.set_state(Create.preview)
    await preview_page(m, state)


@router.message(Create.ovoz_both, F.text)
async def w_ovoz_both(m: Message, state: FSMContext):
    res = parse_ovoz_condition(m.text, cfg.timezone, mode="both")
    if res is None:
        return await m.answer(t("ov_bad_cond"), reply_markup=cancel_kb())
    await state.update_data(g_target_votes=res[0], g_end_ts=res[1])
    await state.set_state(Create.preview)
    await preview_page(m, state)


def fpick_text(lst: list[str], mx: int) -> str:
    s = t("gc_forced_title", n=len(lst), max=mx) + "\n\n"
    if not lst:
        s += t("gc_fpick_empty") + "\n\n" + t("gc_fpick_ask")
    else:
        s += "".join(f"✅ {channels.label(ch)}\n" for ch in lst) + "\n" + t("gc_fpick_more")
    if len(lst) >= mx:
        s += "\n" + t("gc_fpick_full", max=mx)
    return s


def fpick_rows(lst: list[str]):
    rows = [[urlbtn(channels.label(ch), channels.url(ch), "primary"), btn(t("gc_fpick_del"), f"fpd:{i}", "danger")]
            for i, ch in enumerate(lst)]
    rows.append([btn(t("gc_fpick_next"), "fpnext", "success")])
    rows.append([btn(t("cancel"), "cancel", "danger")])
    return rows


async def fpick_page(ev, lst: list[str]):
    await show(ev, fpick_text(lst, db.get_int("max_forced")), fpick_rows(lst))


@router.message(Create.forced, F.text)
async def w_forced(m: Message, state: FSMContext):
    d = await state.get_data()
    lst: list[str] = list(d.get("g_forced") or [])
    mx = db.get_int("max_forced")
    bad, added, full = [], [], False

    # Yopiq kanal: "-1001234567890 https://t.me/+AbCd..."
    priv = channels.find_private(m.text)
    if priv:
        cid_, link = priv
        try:
            info = await m.bot.get_chat(cid_)
            ok_ = await sv.bot_is_admin(m.bot, cid_)
        except TelegramAPIError:
            ok_ = False
        if not ok_:
            bad.append(str(cid_))
        elif not any(x.startswith(f"{cid_}|") for x in lst):
            if len(lst) >= mx:
                full = True
            else:
                lst.append(channels.make_private(cid_, link, info.title or ""))
                added.append("🔒 " + (info.title or str(cid_)))

    for ch in parse_channels(channels.strip_private(m.text)):
        if ch in lst:
            continue
        if not await sv.bot_is_admin(m.bot, "@" + ch):
            bad.append("@" + ch)
            continue
        if len(lst) >= mx:
            full = True
            break
        lst.append(ch)
        added.append("@" + ch)
    if not priv and not added and not bad and not full:
        return await fpick_page(m, lst)
    await state.update_data(g_forced=lst)
    msg = (t("gc_fpick_bad", list=", ".join(bad)) if bad else
           t("gc_fpick_full", max=mx) if full else
           t("gc_fpick_added", list=", ".join(added)))
    await m.answer(msg)
    await fpick_page(m, lst)


@router.callback_query(F.data.startswith("fpd:"), StateFilter(Create.forced))
async def cb_fpd(c: CallbackQuery, state: FSMContext):
    i = int(c.data.split(":", 1)[1])
    lst = list((await state.get_data()).get("g_forced", []))
    if 0 <= i < len(lst):
        lst.pop(i)
    await state.update_data(g_forced=lst)
    await c.answer()
    await fpick_page(c, lst)


@router.callback_query(F.data == "fpnext", StateFilter(Create.forced))
async def cb_fpnext(c: CallbackQuery, state: FSMContext):
    lst = (await state.get_data()).get("g_forced", [])
    await state.set_state(Create.max)
    await c.answer(t("effected") if lst else t("gc_fpick_none"))
    await c.message.answer(t("gc_ask_max"), reply_markup=cancel_kb())


@router.message(Create.max, F.text)
async def w_max(m: Message, state: FSMContext):
    mn, mx = db.get_int("min_part"), db.get_int("max_part")
    s = m.text.strip()
    if not s.isdigit() or not (mn <= int(s) <= mx):
        return await m.answer(t("gc_bad_max", min=mn, max=num(mx)), reply_markup=cancel_kb())
    await state.update_data(g_max=int(s))
    await state.set_state(Create.hours)
    await m.answer(t("gc_ask_hours"), reply_markup=cancel_kb())


@router.message(Create.hours, F.text)
async def w_hours(m: Message, state: FSMContext):
    s = m.text.strip()
    if not s.isdigit() or int(s) > 720:
        return await m.answer(t("gc_bad_hours"), reply_markup=cancel_kb())
    await state.update_data(g_hours=int(s))
    await state.set_state(Create.preview)
    await preview_page(m, state)


def _draft(d: dict) -> dict:
    if "g_end_ts" in d:
        end_ts = int(d.get("g_end_ts") or 0)
    else:
        end_ts = int(time.time()) + d.get("g_hours", 0) * 3600 if d.get("g_hours") else 0
    return {"id": "—", "title": d["g_name"], "prize": d["g_prize"], "forced": d.get("g_forced", []),
            "max": d["g_max"], "target_votes": d.get("g_target_votes", 0), "votes": 0,
            "count": 0, "mode": d["g_mode"], "status": "active",
            "created_at": db.now_str(), "end_ts": end_ts}


async def preview_page(ev, state: FSMContext):
    d = await state.get_data()
    if not all(k in d for k in ("g_name", "g_prize", "g_chat_id", "g_max")):
        await state.clear()
        return await show(ev, t("gc_canceled"), [back_row()])
    chat_label = d.get("g_chat_label") or ("@" + d["g_ch"])
    text = (t("gc_preview_head") + "\n\n" + sv.card_text(_draft(d)) + "\n\n"
            + t("post_note", chat=e(chat_label)))
    await show(ev, text, [[btn(t("confirm"), "gok", "success"), btn(t("cancel"), "gno", "danger")],
                          [btn(t("restart"), "grestart", "primary")]])


@router.callback_query(F.data == "gok", StateFilter(Create.preview))
async def cb_gok(c: CallbackQuery, state: FSMContext):
    d = await state.get_data()
    u = c.from_user
    await state.clear()
    await c.answer()
    dr = _draft(d)
    cid = db.create_contest(
        owner=u.id, owner_name=("@" + u.username) if u.username else u.full_name,
        chat_id=d["g_chat_id"], chat=d.get("g_ch", ""), chat_type=d["g_type"], mode=d["g_mode"],
        title=d["g_name"], prize=d["g_prize"], forced=d.get("g_forced", []), max=d["g_max"],
        target_votes=d.get("g_target_votes", 0), end_ts=dr["end_ts"],
    )
    cont = db.get_contest(cid)
    chat_label = d.get("g_chat_label") or ("@" + d["g_ch"])
    if not await sv.publish_contest(c.bot, cont):
        db.delete_contest(cid)
        return await show(c, t("post_fail", chat=e(chat_label)),
                          [[btn(t("confirm"), "ovcreate" if d["g_mode"] == "ovoz" else "create", "success"),
                            btn(t("back"), "main", "primary")]])
    db.add_points(u.id, "created", db.get_int("pts_create"))
    db.log(u.id, "contest_create", f"#{cid} {chat_label}")
    ch_disp = d["g_ch"] or chat_label.lstrip("@")
    await show(c, t("gc_done", ch=e(ch_disp), id=cid),
               [[btn(t("btn_mine"), "mine", "primary"), btn(t("back"), "main", "primary")]])


@router.callback_query(F.data == "gno", StateFilter(Create.preview))
async def cb_gno(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer(t("effected"))
    await show(c, t("gc_canceled"), [back_row()])


@router.callback_query(F.data == "grestart", StateFilter(Create.preview))
async def cb_grestart(c: CallbackQuery, state: FSMContext):
    d = await state.get_data()
    await start_create(c, state, d.get("g_type", "channel"), d.get("g_mode", "random"))


# ═════════════ ISHTIROK ═════════════
async def do_join(bot, c: dict | None, uid: int, ev, in_channel: bool, state: FSMContext | None = None):
    """Konkursga qo'shilish. ev — Message (deep-link) yoki CallbackQuery (guruh tugmasi)."""
    cb = ev if isinstance(ev, CallbackQuery) else None

    async def say(text: str, alert: bool = False, rows=None):
        if cb:
            await cb.answer(re.sub(r"<[^>]+>", "", text)[:200], show_alert=alert)
        else:
            await ev.answer(text, reply_markup=kb(rows) if rows else None)

    if not c:
        return await say(t("join_notfound"), True)
    if c["status"] != "active":
        return await say(t("join_closed"), True, [back_row()])
    if int(c["max"]) > 0 and c["count"] >= int(c["max"]):
        await sv.auto_stop(bot, c)
        return await say(t("join_full"), True, [back_row()])

    miss = await sv.unsubscribed(bot, uid, c["forced"])
    if miss:
        if cb:
            await cb.answer("🔒 " + t("forced_need"), show_alert=True)
            if not in_channel:
                await show(cb, t("join_need_sub", list=sv.forced_list_text(miss)), sub_rows(miss))
        else:
            await ev.answer(t("join_need_sub", list=sv.forced_list_text(miss)), reply_markup=kb(sub_rows(miss)))
        return

    if not db.add_member(c["id"], uid):
        return await say(t("join_again"), True, [back_row()])
    db.add_points(uid, "joined", db.get_int("pts_join"))
    c = db.get_contest(c["id"])
    text = t("join_ok", name=e(c["title"]), prize=e(c["prize"]), count=num(c["count"]), max=num(c["max"]))

    if cb:
        toast = "✅ " + re.sub(r"<[^>]+>", "", text)
        if in_channel and c["mode"] == "ball":
            toast += "\n\n🎯 Endi botga o‘tib ballingizni yuboring."
        await cb.answer(toast[:200], show_alert=in_channel)
        if in_channel:
            await sv.refresh_post(bot, c)
        else:
            await ev.message.answer(text)
    else:
        await ev.answer(text, reply_markup=kb([[urlbtn(channels.label(ch), channels.url(ch), "primary")] for ch in c["forced"]]
                                              + [back_row()]))

    if c["mode"] == "ball" and state is not None and not in_channel:
        await state.set_state(BNum.waiting)
        await state.update_data(cbid=c["id"])
        target = ev if not cb else ev.message
        await target.answer(t("bb_ask_num"), reply_markup=kb([back_row("none")]))

    if int(c["max"]) > 0 and c["count"] >= int(c["max"]):
        await sv.auto_stop(bot, db.get_contest(c["id"]))


async def deep_join(m: Message, state: FSMContext, cid: int):
    await do_join(m.bot, db.get_contest(cid), m.from_user.id, m, in_channel=False, state=state)


@router.callback_query(F.data.startswith("cjoin:"))
async def cb_cjoin(c: CallbackQuery, state: FSMContext):
    cid = int(c.data.split(":")[1])
    in_channel = c.message is not None and c.message.chat.type != "private"
    await do_join(c.bot, db.get_contest(cid), c.from_user.id, c, in_channel, state)


# ─── Ball yuborish ───
async def save_number(m: Message, cid: int, private: bool) -> bool:
    c = db.get_contest(cid)
    if not c or c["status"] != "active":
        await m.answer(t("join_closed"))
        return True
    me = db.get_member(cid, m.from_user.id)
    if not me:
        return False
    s = (m.text or "").strip()
    if not re.fullmatch(r"\d{1,9}", s):
        if private:
            await m.answer(t("bb_num_bad"))
        return True
    if me["num"] is not None:
        await m.answer(f"ℹ️ Ballingiz allaqachon qabul qilingan: <b>{num(me['num'])}</b>")
        return True
    db.set_member_num(cid, m.from_user.id, int(s))
    await m.answer(f"🎯 Ballingiz qabul qilindi: <b>{num(int(s))}</b>\n\n"
                   f"👥 Ishtirokchilar: <b>{num(c['count'])}</b> / {num(c['max'])}",
                   reply_markup=kb([back_row("main")]) if private else None)
    return True


@router.message(BNum.waiting, F.text, F.chat.type == "private")
async def msg_bnum(m: Message, state: FSMContext):
    cid = int((await state.get_data()).get("cbid", 0))
    ok = await save_number(m, cid, True)
    if ok:
        await state.clear()


@router.message(F.text, F.chat.type.in_({"group", "supergroup"}), F.text.regexp(r"^\s*\d{1,9}\s*$"))
async def msg_group_number(m: Message):
    """Guruhdagi ballik battle: ishtirokchi guruhga son yozadi."""
    rows = db.q("SELECT id FROM contests WHERE chat_id=? AND status='active' AND mode='ball' "
                "AND chat_type='group' ORDER BY id DESC", (m.chat.id,))
    for r in rows:
        if db.get_member(r["id"], m.from_user.id) is not None:
            await save_number(m, r["id"], False)
            return


# ═════════════ OVOZ BATTLE (KANAL POSTI & INLINE TUGMALAR) ═════════════
@router.channel_post()
async def ch_battle_trigger(m: Message):
    """Kanalda #battle / #Battle / #Batil yozilganda avtomatik Ovoz Battle boshlaydi."""
    text = (m.text or m.caption or "").strip()
    parsed = parse_battle_hashtag(text, cfg.timezone)
    if not parsed:
        return
    if not db.get_flag("enabled"):
        return
    if not await sv.bot_is_admin(m.bot, m.chat.id):
        return

    owner = m.from_user.id if m.from_user else 0
    if not owner:
        try:
            admins = await m.bot.get_chat_administrators(m.chat.id)
            creator = next((a for a in admins if a.status == "creator" and not a.user.is_bot), None)
            chosen = creator or next((a for a in admins if not a.user.is_bot), None)
            if chosen:
                db.upsert_user(chosen.user)
                owner = chosen.user.id
        except TelegramAPIError:
            pass
    if not owner and cfg.admin_ids:
        owner = cfg.admin_ids[0]

    cid = db.create_contest(
        owner=owner,
        owner_name=m.chat.title or (f"@{m.chat.username}" if m.chat.username else str(m.chat.id)),
        chat_id=m.chat.id,
        chat=m.chat.username or "",
        chat_type="channel",
        mode="ovoz",
        title=parsed["title"],
        prize=t("ov_prize_secret"),
        forced=[],
        max=MAX_OVOZ_PARTICIPANTS,
        target_votes=parsed["target_votes"],
        end_ts=parsed["end_ts"],
    )
    cont = db.get_contest(cid)
    if not await sv.publish_contest(m.bot, cont):
        db.delete_contest(cid)
        return
    if m.text:
        try:
            await m.delete()
        except TelegramAPIError:
            pass
    if owner:
        if db.q1("SELECT 1 FROM users WHERE id=?", (owner,)):
            db.add_points(owner, "created", db.get_int("pts_create"))
        db.log(owner, "ovoz_channel", f"#{cid} {m.chat.id}")


@router.callback_query(F.data.startswith("ovjoin:"))
async def cb_ovjoin(c: CallbackQuery):
    cid = int(c.data.split(":")[1])
    cont = db.get_contest(cid)
    if not cont or cont.get("mode") != "ovoz":
        return await c.answer(t("join_notfound"), show_alert=True)
    if cont["status"] != "active":
        return await c.answer(t("join_closed"), show_alert=True)
    uid = c.from_user.id
    miss = await sv.unsubscribed(c.bot, uid, cont["forced"])
    if miss:
        return await c.answer("🔒 Avval obuna bo‘ling: " + ", ".join(channels.label(ch) for ch in miss), show_alert=True)
    if db.get_member(cid, uid):
        return await c.answer(t("ov_joined_again"), show_alert=True)
    mx = int(cont.get("max") or MAX_OVOZ_PARTICIPANTS)
    if mx > 0 and cont["count"] >= mx:
        return await c.answer(t("ov_joined_full", max=mx), show_alert=True)

    db.add_member(cid, uid)
    db.add_points(uid, "joined", db.get_int("pts_join"))
    cont = db.get_contest(cid)
    await sv.refresh_post(c.bot, cont)
    await c.answer(t("ov_joined_ok"), show_alert=True)


# ───── Botda ovoz berish (kanal postidagi ism tugmasi / shaxsiy havola → bot → obuna → tasdiq → captcha → ovoz) ─────
# ───── Captcha (oddiy matematik savol) ─────
CAPTCHAS: dict[int, dict] = {}      # uid -> {"ans", "cid", "target", "src", "exp", "tries"}
CAPTCHA_OK: dict[int, float] = {}   # uid -> o'tgan vaqti (1 soat davomida qayta so'ralmaydi)
CAPTCHA_TTL, CAPTCHA_OK_TTL = 180, 3600


def _new_captcha(uid: int, cid: int, target: int, src: str, tries: int = 0) -> tuple[str, list[int]]:
    rnd = _random.SystemRandom()
    a, b = rnd.randint(2, 9), rnd.randint(2, 9)
    op = rnd.choice("+-*")
    ans = a + b if op == "+" else (a * b if op == "*" else a - b)
    if op == "-" and a < b:
        a, b, ans = b, a, b - a
    opts = {ans}
    while len(opts) < 4:
        opts.add(max(0, ans + rnd.choice([-3, -2, -1, 1, 2, 3, 4])))
    options = list(opts)
    rnd.shuffle(options)
    CAPTCHAS[uid] = {"ans": ans, "cid": cid, "target": target, "src": src, "exp": time.time() + CAPTCHA_TTL, "tries": tries}
    return f"{a} {'×' if op == '*' else op} {b}", options


def _captcha_rows(options: list[int]) -> list:
    return [[btn(str(o), f"ovcap:{o}", "primary") for o in options], [btn(t("cancel"), "cancel", "danger")]]


def _vote_done_rows(cont: dict) -> list:
    rows = [[btn(t("ov_dv_results_btn"), f"ovdres:{cont['id']}", "primary")]]
    link = sv.post_link(cont)
    if link != "—":
        rows.append([urlbtn(t("ov_dv_post_btn"), link, "primary")])
    rows.append(back_row("main"))
    return rows


async def deep_vote(ev, cid: int, target: int, src: str = "ch", step: str = "start"):
    """Botda ovoz berish. ev — Message (/start ...) yoki CallbackQuery.

    Tartib: battle tekshiruvi → majburiy obuna → tasdiq («X ga ovoz berasizmi?») → captcha → ovoz.
    step: "start" (havoladan) | "yes" (tasdiqlandi) | "human" (captcha o'tildi).
    Obuna yetishmasa havola `pending` ga yoziladi va obunadan keyin avtomatik davom etadi.
    """
    bot, uid = ev.bot, ev.from_user.id

    async def say(text: str, rows=None):
        await show(ev, text, rows)

    cont = db.get_contest(cid)
    if not cont or cont.get("mode") != "ovoz":
        return await say(t("ov_dv_notfound"), [back_row()])
    if cont["status"] != "active":
        return await say(t("join_closed"), _vote_done_rows(cont))
    if not db.get_flag("ov_votes_on"):
        return await say(t("ov_dv_paused"), [back_row()])
    if not db.get_member(cid, target):
        return await say(t("ov_target_missing"), [back_row()])
    if src == "ref":
        db.add_referral(cid, target, uid)   # shaxsiy havola orqali kelgani hisoblanadi
    if uid == target and not db.get_flag("ov_self_vote"):
        return await say(t("ov_dv_self"), [back_row()])

    prev = db.get_vote(cid, uid)
    if prev:
        db.pop_pending(uid)
        return await say(t("ov_dv_again", target=e(db.user_label(int(prev["target_id"])))), _vote_done_rows(cont))

    miss = await sv.unsubscribed(bot, uid, cont["forced"])
    if miss:
        db.set_pending(uid, f"{'ref' if src == 'ref' else 'vote'}_{cid}_{target}")
        return await say(t("ov_dv_need_sub", list=sv.forced_list_text(miss)), sub_rows(miss))

    if step == "start" and db.get_flag("ov_confirm"):
        return await say(t("ov_dv_confirm", name=e(cont["title"]), target=e(db.user_label(target)),
                           count=num(db.target_vote_count(cid, target))),
                         [[btn(t("ov_dv_yes"), f"ovyes:{cid}:{target}:{src}", "success"),
                           btn(t("ov_dv_no"), f"ovno:{cid}", "danger")]])

    if step in ("start", "yes") and db.get_flag("ov_captcha") and CAPTCHA_OK.get(uid, 0) < time.time():
        question, options = _new_captcha(uid, cid, target, src)
        return await say(t("ov_dv_captcha", q=question), _captcha_rows(options))

    added, prev_target = db.add_vote(cid, target, uid, src)
    db.pop_pending(uid)
    if not added:
        return await say(t("ov_dv_again", target=e(db.user_label(prev_target))), _vote_done_rows(cont))

    vcount = db.target_vote_count(cid, target)
    db.log(uid, "ovoz_vote", f"#{cid} -> {target} ({src})")
    await say(t("ov_dv_ok", name=e(cont["title"]), target=e(db.user_label(target)), count=num(vcount)),
              _vote_done_rows(cont))

    cont = db.get_contest(cid)
    if db.get_flag("ov_notify_owner") and cont.get("owner") and int(cont["owner"]) not in (uid, 0):
        try:
            await bot.send_message(cont["owner"], t("ov_dv_owner", name=e(cont["title"]),
                                                    target=e(db.user_label(target)), count=num(vcount),
                                                    total=num(cont["votes"])))
        except TelegramAPIError:
            pass
    tv = int(cont.get("target_votes") or 0)
    if tv > 0 and vcount >= tv:
        await sv.auto_stop(bot, cont, "votes")
    else:
        await sv.refresh_post(bot, cont)


@router.callback_query(F.data.regexp(r"^ovyes:\d+:\d+:(ch|ref)$"))
async def cb_ovyes(c: CallbackQuery):
    _, cid, target, src = c.data.split(":")
    await c.answer()
    await deep_vote(c, int(cid), int(target), src, step="yes")


@router.callback_query(F.data.startswith("ovno:"))
async def cb_ovno(c: CallbackQuery):
    db.pop_pending(c.from_user.id)
    await c.answer(t("ov_dv_cancelled"))
    cont = db.get_contest(int(c.data.split(":")[1]))
    link = sv.post_link(cont) if cont else "—"
    rows = ([[urlbtn(t("ov_dv_post_btn"), link, "primary")]] if link != "—" else []) + [back_row("main")]
    await show(c, t("ov_dv_cancelled"), rows)


@router.callback_query(F.data.regexp(r"^ovcap:\d+$"))
async def cb_ovcap(c: CallbackQuery):
    uid = c.from_user.id
    ch_ = CAPTCHAS.get(uid)
    if not ch_ or ch_["exp"] < time.time():
        CAPTCHAS.pop(uid, None)
        return await c.answer(t("ov_dv_captcha_old"), show_alert=True)
    if int(c.data.split(":")[1]) != ch_["ans"]:
        tries = ch_["tries"] + 1
        if tries >= 5:   # 5 ta xato — bir daqiqa kutish
            CAPTCHAS.pop(uid, None)
            CAPTCHA_OK.pop(uid, None)
            return await c.answer(t("ov_dv_captcha_block"), show_alert=True)
        await c.answer(t("ov_dv_captcha_wrong"), show_alert=True)
        question, options = _new_captcha(uid, ch_["cid"], ch_["target"], ch_["src"], tries)
        return await show(c, t("ov_dv_captcha", q=question), _captcha_rows(options))
    CAPTCHAS.pop(uid, None)
    CAPTCHA_OK[uid] = time.time() + CAPTCHA_OK_TTL
    await c.answer("✅")
    await deep_vote(c, ch_["cid"], ch_["target"], ch_["src"], step="human")


async def personal_link_page(ev, cid: int):
    """Ishtirokchining shaxsiy (referal) havolasi va statistikasi."""
    uid = ev.from_user.id
    cont = db.get_contest(cid)
    if not cont or cont.get("mode") != "ovoz":
        return await show(ev, t("ov_dv_notfound"), [back_row()])
    if not db.get_member(cid, uid):
        return await show(ev, t("ov_link_notmember"), [back_row()])
    link = f"https://t.me/{appstate.bot_username}?start=ref_{cid}_{uid}"
    src = db.votes_by_src(cid, uid)
    text = t("ov_link_page", name=e(cont["title"]), link=link, votes=num(src["ch"] + src["ref"]),
             ref_votes=num(src["ref"]), came=num(db.referral_counts(cid).get(uid, 0)))
    share = "https://t.me/share/url?url=" + link + "&text=" + t("ov_link_share_text").replace(" ", "%20")
    await show(ev, text, [[urlbtn(t("ov_link_share_btn"), share, "success")],
                          [btn("🔄 Yangilash", f"ovlink:{cid}", "primary")], back_row("main")])


@router.callback_query(F.data.startswith("ovlink:"))
async def cb_ovlink(c: CallbackQuery):
    await c.answer()
    await personal_link_page(c, int(c.data.split(":")[1]))


@router.callback_query(F.data.startswith("ovdres:"))
async def cb_ovdres(c: CallbackQuery):
    """Botdagi natijalar ro'yxati (TOP-10)."""
    cid = int(c.data.split(":")[1])
    cont = db.get_contest(cid)
    if not cont or cont.get("mode") != "ovoz":
        return await c.answer(t("join_notfound"), show_alert=True)
    await c.answer()
    parts = db.list_ovoz_participants(cid)
    parts.sort(key=lambda m: (-m["votes"], m["at"]))
    text = t("ov_dv_top", total=num(cont["votes"])) + "\n"
    medals = ["🥇", "🥈", "🥉"]
    for i, m in enumerate(parts[:10], 1):
        text += f"\n{medals[i - 1] if i <= 3 else str(i) + '.'} {e(db.user_label(m['user_id']))} — <b>{m['votes']}</b>"
    if not parts:
        text += "\n" + t("a_ov_top_none")
    rows = [[btn("🔄 Yangilash", f"ovdres:{cid}", "success")]]
    link = sv.post_link(cont)
    if link != "—":
        rows.append([urlbtn(t("ov_dv_post_btn"), link, "primary")])
    rows.append(back_row("main"))
    await show(c, text, rows)


@router.callback_query(F.data.startswith("ovvote:"))
async def cb_ovvote(c: CallbackQuery):
    parts = c.data.split(":")
    cid, target_uid = int(parts[1]), int(parts[2])
    # Eski postlardagi tugmalar ham botga yo'naltiriladi (ovoz botda beriladi)
    if appstate.bot_username:
        return await c.answer(url=sv.vote_link(appstate.bot_username, cid, target_uid))
    cont = db.get_contest(cid)
    if not cont or cont.get("mode") != "ovoz":
        return await c.answer(t("join_notfound"), show_alert=True)
    if cont["status"] != "active":
        return await c.answer(t("join_closed"), show_alert=True)
    uid = c.from_user.id
    miss = await sv.unsubscribed(c.bot, uid, cont["forced"])
    if miss:
        return await c.answer("🔒 Avval obuna bo‘ling: " + ", ".join(channels.label(ch) for ch in miss), show_alert=True)
    if not db.get_member(cid, target_uid):
        return await c.answer(t("ov_target_missing"), show_alert=True)

    added, prev_target = db.add_vote(cid, target_uid, uid)
    if not added:
        return await c.answer(t("ov_vote_again", target=db.user_label(prev_target)), show_alert=True)

    vcount = db.target_vote_count(cid, target_uid)
    await c.answer(t("ov_vote_ok", target=db.user_label(target_uid), count=num(vcount)), show_alert=True)
    cont = db.get_contest(cid)
    tv = int(cont.get("target_votes") or 0)
    if tv > 0 and vcount >= tv:
        await sv.auto_stop(c.bot, cont, "votes")
    else:
        await sv.refresh_post(c.bot, cont)


@router.callback_query(F.data.startswith("ovres:"))
async def cb_ovres(c: CallbackQuery):
    cid = int(c.data.split(":")[1])
    cont = db.get_contest(cid)
    if not cont or cont.get("mode") != "ovoz":
        return await c.answer(t("join_notfound"), show_alert=True)
    parts = db.list_ovoz_participants(cid)
    parts.sort(key=lambda m: (-m["votes"], m["at"]))
    total_v = sum(m["votes"] for m in parts)
    lines = [f"📊 Natijalar (Jami: {num(total_v)} ovoz):"]
    if not parts:
        lines.append("Hali qatnashchilar yo‘q.")
    else:
        for i, m in enumerate(parts[:6], 1):
            lines.append(f"{i}. {cut(db.user_label(m['user_id']), 18)} — {m['votes']}")
        if len(parts) > 6:
            lines.append(f"… yana {len(parts) - 6} ta")
    msg = "\n".join(lines)
    if len(msg) > 200:
        msg = msg[:197] + "…"
    await c.answer(msg, show_alert=True)


# ═════════════ MENING KONKURSLARIM ═════════════
def _mark(st: str) -> str:
    return "▶️" if st == "active" else ("🗑" if st == "cancel" else "🏁")


async def mine_page(ev, uid: int, page: int = 0):
    total = db.count_contests(owner=uid)
    if not total:
        return await show(ev, t("mine_none"), [[btn(t("btn_create"), "create", "success")], back_row()])
    pages = pages_of(total, PER_PAGE)
    page = max(0, min(page, pages - 1))
    items = db.list_contests(owner=uid, limit=PER_PAGE, offset=page * PER_PAGE)
    rows = []
    for c in items:
        stat = f"👥{c['count']} 🗳{c.get('votes', 0)}" if c.get("mode") == "ovoz" else f"👥{c['count']}/{c['max']}"
        lbl = f"{_mark(c['status'])} {cut(c['title'], 16)} — {sv.status_label(c['status'])} {stat}"
        if c["winner"]:
            lbl += " 🥇" + cut(db.user_label(c["winner"]), 10)
        rows.append([btn(lbl, f"cview:{c['id']}", "primary")])
    if pages > 1:
        rows.append(pager("mine", page, pages))
    rows.append([btn(t("btn_create"), "create", "success"), btn(t("back"), "main", "primary")])
    await show(ev, t("mine_title", n=total, page=page + 1, pages=pages), rows)


@router.callback_query(F.data.regexp(r"^mine(:\d+)?$"))
async def cb_mine(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    parts = c.data.split(":")
    await mine_page(c, c.from_user.id, int(parts[1]) if len(parts) > 1 else 0)


def can_manage(c: dict, uid: int) -> bool:
    return int(c["owner"]) == uid or db.is_admin(uid)


async def contest_view(ev, uid: int, cid: int):
    c = db.get_contest(cid)
    if not c:
        return await show(ev, t("join_notfound"), [back_row("mine")])
    rows = []
    if can_manage(c, uid):
        if c["status"] in ("ended", "full"):
            rows.append([btn(t("c_repick"), f"cwin:{cid}", "primary")])
        elif c["status"] == "active":
            rows.append([btn(t("c_end"), f"cendask:{cid}", "danger"), btn(t("c_del"), f"cdel:{cid}", "danger")])
    if sv.post_link(c) != "—":
        rows.append([urlbtn("📎 Postni ochish", sv.post_link(c), "primary")])
    rows.append(back_row("mine"))
    text = sv.result_text(c) if c["status"] in ("ended", "full") else sv.card_text(c)
    await show(ev, text, rows)


@router.callback_query(F.data.startswith("cview:"))
async def cb_cview(c: CallbackQuery):
    await c.answer()
    await contest_view(c, c.from_user.id, int(c.data.split(":")[1]))


@router.callback_query(F.data.startswith("cendask:"))
async def cb_cendask(c: CallbackQuery):
    cid = int(c.data.split(":")[1])
    cont = db.get_contest(cid)
    if not cont:
        return await c.answer(t("join_notfound"), show_alert=True)
    if not can_manage(cont, c.from_user.id):
        return await c.answer(t("c_need_owner"), show_alert=True)
    await c.answer()
    await show(c, f"🏁 <b>{e(cont['title'])}</b>\n\n{t('c_end_ask')}",
               [[btn(t("confirm"), f"cstop:{cid}", "success"), btn(t("cancel"), f"cno:{cid}", "danger")]])


@router.callback_query(F.data.startswith("cstop:"))
async def cb_cstop(c: CallbackQuery):
    cid = int(c.data.split(":")[1])
    cont = db.get_contest(cid)
    if not cont:
        return await c.answer(t("join_notfound"), show_alert=True)
    if not can_manage(cont, c.from_user.id):
        return await c.answer(t("c_need_owner"), show_alert=True)
    if cont["status"] != "active":
        return await c.answer(t("join_closed"), show_alert=True)
    cont = await sv.finish_contest(c.bot, cont, "manual")
    db.log(c.from_user.id, "contest_end", f"#{cid}")
    await c.answer("🏆 " + t("c_end_auto"))
    await contest_view(c, c.from_user.id, cid)


@router.callback_query(F.data.startswith("cwin:"))
async def cb_cwin(c: CallbackQuery):
    cid = int(c.data.split(":")[1])
    cont = db.get_contest(cid)
    if not cont:
        return await c.answer(t("join_notfound"), show_alert=True)
    if not can_manage(cont, c.from_user.id):
        return await c.answer(t("c_need_owner"), show_alert=True)
    if cont["status"] not in ("ended", "full"):
        return await c.answer(t("join_closed"), show_alert=True)
    await sv.finish_contest(c.bot, cont, "repick", repick=True)
    db.log(c.from_user.id, "contest_repick", f"#{cid}")
    await c.answer("🔁 " + t("c_repick_ok"))
    await contest_view(c, c.from_user.id, cid)


@router.callback_query(F.data.startswith("cdel:"))
async def cb_cdel(c: CallbackQuery):
    cid = int(c.data.split(":")[1])
    cont = db.get_contest(cid)
    if not cont:
        return await show(c, t("join_notfound"), [back_row("mine")])
    if not can_manage(cont, c.from_user.id):
        return await c.answer(t("c_need_owner"), show_alert=True)
    await c.answer()
    await show(c, f"🗑 <b>{e(cont['title'])}</b>\n\n{t('c_del_ask')}",
               [[btn(t("confirm"), f"cdelyes:{cid}", "danger"), btn(t("cancel"), f"cno:{cid}", "danger")]])


async def delete_contest_full(bot, cont: dict) -> None:
    db.update_contest(cont["id"], status="cancel")
    cont = db.get_contest(cont["id"])
    await sv.refresh_post(bot, cont)
    db.delete_contest(cont["id"])


@router.callback_query(F.data.startswith("cdelyes:"))
async def cb_cdelyes(c: CallbackQuery):
    cid = int(c.data.split(":")[1])
    cont = db.get_contest(cid)
    if not cont:
        return await c.answer(t("join_notfound"), show_alert=True)
    if not can_manage(cont, c.from_user.id):
        return await c.answer(t("c_need_owner"), show_alert=True)
    await delete_contest_full(c.bot, cont)
    db.log(c.from_user.id, "contest_delete", f"#{cid}")
    await c.answer()
    await show(c, t("c_del_ok"), [back_row("mine")])


@router.callback_query(F.data.startswith("cno:"))
async def cb_cno(c: CallbackQuery):
    await c.answer()
    await contest_view(c, c.from_user.id, int(c.data.split(":")[1]))
