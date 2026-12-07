"""Admin panel — kengaytirilgan boshqaruv markazi.

Bo'limlar: dashboard, statistika, foydalanuvchilar (qidiruv, ban, ball, xabar),
konkurslar (ko'rish, yakunlash, qayta tanlash, o'chirish, eksport), majburiy obuna,
xabar yuborish (har qanday kontent), sozlamalar, adminlar, jurnal, CSV eksport, bot on/off.
"""
from __future__ import annotations

import asyncio
import csv
import io
import logging
import os
import time

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import BaseFilter, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, Message

import backup
import channels
import db
import services as sv
from config import cfg
from handlers.contests import delete_contest_full
from keyboards import back_row, btn, cut, e, kb, num, pager, urlbtn
from texts import t
from utils import normalize_channel, pages_of, show

log = logging.getLogger(__name__)
router = Router(name="admin")


class IsAdmin(BaseFilter):
    async def __call__(self, ev) -> bool:
        return ev.from_user is not None and db.is_admin(ev.from_user.id)


router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


class Admin(StatesGroup):
    search = State()
    points = State()
    umsg = State()
    fsub_add = State()
    bc = State()
    bc_confirm = State()
    setval = State()
    adm_add = State()
    ov_voter = State()
    fsub_link = State()
    restore = State()


def home_btn(text: str | None = None):
    return btn(text or t("back"), "a:menu", "primary", ce="back")


def cancel_admin():
    return [[btn(t("cancel"), "a:menu", "danger", ce="cancel")]]


# ═════════════ DASHBOARD ═════════════
async def menu_page(ev):
    s = db.stats()
    text = t("a_menu", users=num(s["users"]), active=s["active"],
             state=t("state_on") if db.get_flag("enabled") else t("state_off"))
    rows = [
        [btn("📊 Statistika", "a:stats", "primary"), btn("👥 Foydalanuvchilar", "a:users:0", "primary")],
        [btn("🎉 Konkurslar", "a:cl:all:0", "primary"), btn("📢 Majburiy obuna", "a:fsub", "primary")],
        [btn("🗳 Ovoz battle", "a:ov:0", "success"), btn("📣 Xabar yuborish", "a:bc", "success")],
        [btn("🛠 Sozlamalar", "a:set", "primary"), btn("👮 Adminlar", "a:adm", "primary")],
        [btn("🧾 Jurnal", "a:log:0", "primary"), btn("📦 Eksport (CSV)", "a:exp", "primary")],
        [btn("💾 Zaxira", "a:bk", "primary"), btn("🔄 Yangilash", "a:menu", "primary")],
        [
         btn("🔴 Botni o‘chirish" if db.get_flag("enabled") else "🟢 Botni yoqish", "a:botT",
             "danger" if db.get_flag("enabled") else "success")],
        back_row("main"),
    ]
    await show(ev, text, rows)


@router.message(Command("admin"))
async def cmd_admin(m: Message, state: FSMContext):
    await state.clear()
    await menu_page(m)


@router.callback_query(F.data == "a:menu")
async def cb_menu(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await menu_page(c)


# ═════════════ STATISTIKA ═════════════
@router.callback_query(F.data == "a:stats")
async def cb_stats(c: CallbackQuery):
    s = db.stats()
    text = t("a_stats", **{k: num(v) if isinstance(v, int) else v for k, v in s.items()
                           if k not in ("top", "top_creators")})
    for i, r in enumerate(s["top"], 1):
        name = "@" + r["username"] if r["username"] else r["name"]
        text += "\n" + t("a_stats_user", i=i, name=e(name), created=r["created"], joined=r["joined_cnt"],
                         wins=r["wins"], pts=r["points"])
    if s["top_creators"]:
        text += "\n\n🏗 <b>Eng ko‘p konkurs yaratganlar:</b>"
        for r in s["top_creators"]:
            text += f"\n• {e(db.user_label(r['owner'] if 'owner' in r else r['id']))} — {r['n']} ta"
    await c.answer()
    await show(c, text, [[btn("🔄 Yangilash", "a:stats", "success")], [home_btn()]])


# ═════════════ FOYDALANUVCHILAR ═════════════
USERS_PER = 8


async def users_page(ev, page: int):
    total = db.scalar("SELECT COUNT(*) FROM users")
    pages = pages_of(total, USERS_PER)
    page = max(0, min(page, pages - 1))
    rows = []
    for u in db.users_page(page * USERS_PER, USERS_PER):
        mark = "🚫" if u["banned"] else ("👮" if db.is_admin(u["id"]) else "👤")
        rows.append([btn(f"{mark} {cut(u['name'], 18)} • {u['id']}", f"a:u:{u['id']}", "primary")])
    rows.append([btn("🔎 Qidirish", "a:usearch", "success")])
    if pages > 1:
        rows.append(pager("a:users", page, pages))
    rows.append([home_btn()])
    await show(ev, t("users_title", page=page + 1, pages=pages, total=num(total)), rows)


@router.callback_query(F.data.startswith("a:users:"))
async def cb_users(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await users_page(c, int(c.data.split(":")[2]))


@router.callback_query(F.data == "a:usearch")
async def cb_usearch(c: CallbackQuery, state: FSMContext):
    await state.set_state(Admin.search)
    await c.answer()
    await show(c, t("users_search"), cancel_admin())


@router.message(Admin.search, F.text)
async def msg_search(m: Message, state: FSMContext):
    res = db.find_users(m.text)
    if not res:
        return await m.answer(t("users_none"), reply_markup=kb(cancel_admin()))
    await state.clear()
    if len(res) == 1:
        return await user_card(m, res[0]["id"])
    rows = [[btn(f"👤 {cut(u['name'], 18)} • {u['id']}", f"a:u:{u['id']}", "primary")] for u in res]
    rows.append([home_btn()])
    await m.answer(f"🔎 Topildi: <b>{len(res)}</b> ta", reply_markup=kb(rows))


async def user_card(ev, uid: int):
    u = db.q1("SELECT * FROM users WHERE id=?", (uid,))
    if not u:
        return await show(ev, t("users_none"), [[home_btn()]])
    flags = []
    if u["banned"]:
        flags.append("🚫 <b>Bloklangan</b>")
    if u["blocked"]:
        flags.append("🔕 Botni to‘xtatgan")
    if db.is_admin(uid):
        flags.append("👮 Admin")
    text = t("user_card", name=e(u["name"]), id=uid, username=("@" + e(u["username"])) if u["username"] else "—",
             joined=u["joined"], last=u["last_seen"] or "—", flags=" • ".join(flags) or "✅ Faol",
             created=u["created"], joined_cnt=u["joined_cnt"], wins=u["wins"], points=u["points"])
    rows = [
        [btn("✅ Blokdan chiqarish" if u["banned"] else "🚫 Bloklash", f"a:uban:{uid}",
             "success" if u["banned"] else "danger"), btn("⭐ Ball", f"a:upts:{uid}", "primary")],
        [btn("✉️ Xabar yuborish", f"a:umsg:{uid}", "primary"), btn("🎉 Konkurslari", f"a:cl:u{uid}:0", "primary")],
        [urlbtn("🔗 Profil", db.user_link(uid), "primary")],
        [btn(t("back"), "a:users:0", "primary", ce="back")],
    ]
    await show(ev, text, rows)


@router.callback_query(F.data.regexp(r"^a:u:\d+$"))
async def cb_user(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await user_card(c, int(c.data.split(":")[2]))


@router.callback_query(F.data.startswith("a:uban:"))
async def cb_uban(c: CallbackQuery):
    uid = int(c.data.split(":")[2])
    if db.is_admin(uid):
        return await c.answer("⛔️ Adminni bloklab bo‘lmaydi.", show_alert=True)
    u = db.get_user(uid)
    db.set_banned(uid, not u["banned"])
    db.log(c.from_user.id, "unban" if u["banned"] else "ban", str(uid))
    await c.answer("✅ Blokdan chiqarildi" if u["banned"] else "🚫 Bloklandi")
    await user_card(c, uid)


@router.callback_query(F.data.startswith("a:upts:"))
async def cb_upts(c: CallbackQuery, state: FSMContext):
    await state.set_state(Admin.points)
    await state.update_data(uid=int(c.data.split(":")[2]))
    await c.answer()
    await show(c, t("user_pts_prompt"), cancel_admin())


@router.message(Admin.points, F.text)
async def msg_points(m: Message, state: FSMContext):
    try:
        n = int(m.text.strip())
        assert -1_000_000 <= n <= 1_000_000
    except (ValueError, AssertionError):
        return await m.answer("❌ Butun son yuboring. Masalan: <code>10</code> yoki <code>-5</code>",
                              reply_markup=kb(cancel_admin()))
    uid = (await state.get_data())["uid"]
    await state.clear()
    db.adjust_points(uid, n)
    db.log(m.from_user.id, "points", f"{uid}: {n:+d}")
    await user_card(m, uid)


@router.callback_query(F.data.startswith("a:umsg:"))
async def cb_umsg(c: CallbackQuery, state: FSMContext):
    await state.set_state(Admin.umsg)
    await state.update_data(uid=int(c.data.split(":")[2]))
    await c.answer()
    await show(c, t("user_msg_prompt"), cancel_admin())


@router.message(Admin.umsg)
async def msg_umsg(m: Message, state: FSMContext):
    uid = (await state.get_data())["uid"]
    await state.clear()
    try:
        await m.copy_to(uid)
        await m.answer(t("user_msg_sent"))
        db.log(m.from_user.id, "dm", str(uid))
    except TelegramAPIError:
        await m.answer(t("user_msg_fail"))
    await user_card(m, uid)


# ═════════════ KONKURSLAR ═════════════
CL_PER = 8
FLT_NAMES = {"all": "Hammasi", "open": "Faol", "closed": "Yakunlangan"}


def _flt(token: str):
    """token -> (owner, status, nom)"""
    if token.startswith("u") and token[1:].isdigit():
        return int(token[1:]), None, f"foydalanuvchi {token[1:]}"
    return None, (token if token in ("open", "closed") else None), FLT_NAMES.get(token, "Hammasi")


async def contests_page(ev, token: str, page: int):
    owner, status, name = _flt(token)
    total = db.count_contests(owner, status)
    pages = pages_of(total, CL_PER)
    page = max(0, min(page, pages - 1))
    rows = [[btn(("• " if token == k else "") + v, f"a:cl:{k}:0", "primary" if token != k else "success")
             for k, v in FLT_NAMES.items()]]
    for c in db.list_contests(owner, status, CL_PER, page * CL_PER):
        mark = {"active": "▶️", "cancel": "🗑"}.get(c["status"], "🏁")
        stat = f"👥{c['count']} 🗳{c.get('votes', 0)}" if c.get("mode") == "ovoz" else f"👥{c['count']}/{c['max']}"
        rows.append([btn(f"{mark} #{c['id']} {cut(c['title'], 14)} {stat}",
                         f"a:c:{c['id']}", "primary")])
    if pages > 1:
        rows.append(pager(f"a:cl:{token}", page, pages))
    rows.append([home_btn()])
    text = t("cl_title", flt=e(name), total=num(total), page=page + 1, pages=pages)
    if not total:
        text += "\n\n" + t("cl_none")
    await show(ev, text, rows)


@router.callback_query(F.data.startswith("a:cl:"))
async def cb_cl(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    _, _, token, page = c.data.split(":")
    await contests_page(c, token, int(page))


async def contest_card(ev, cid: int):
    c = db.get_contest(cid)
    if not c:
        return await show(ev, t("join_notfound"), [[btn(t("back"), "a:cl:all:0", "primary")]])
    base = sv.result_text(c) if c["status"] in ("ended", "full") else sv.card_text(c)
    text = t("c_admin_card", card=base, owner=e(c["owner_name"] or c["owner"]), oid=c["owner"],
             chat=e(c["chat"] or str(c["chat_id"])), post=sv.post_link(c))
    rows = []
    if c["status"] == "active":
        rows.append([btn("🏁 Yakunlash", f"a:ask:end:{cid}", "success"), btn("🗑 O‘chirish", f"a:ask:del:{cid}", "danger")])
    elif c["status"] in ("ended", "full"):
        rows.append([btn("🔁 G‘olibni qayta tanlash", f"a:do:rep:{cid}", "primary"),
                     btn("🗑 O‘chirish", f"a:ask:del:{cid}", "danger")])
    rows.append([btn("📥 Ishtirokchilar (CSV)", f"a:cexp:{cid}", "primary")])
    if c.get("mode") == "ovoz":
        rows.append([btn("🗳 Ovoz boshqaruvi", f"a:ovc:{cid}", "success")])
    if sv.post_link(c) != "—":
        rows.append([urlbtn("📎 Postni ochish", sv.post_link(c), "primary")])
    rows.append([btn(t("back"), "a:cl:all:0", "primary", ce="back")])
    await show(ev, text, rows)


@router.callback_query(F.data.regexp(r"^a:c:\d+$"))
async def cb_c(c: CallbackQuery):
    await c.answer()
    await contest_card(c, int(c.data.split(":")[2]))


@router.callback_query(F.data.startswith("a:ask:"))
async def cb_ask(c: CallbackQuery):
    _, _, action, cid = c.data.split(":")
    cont = db.get_contest(int(cid))
    if not cont:
        return await c.answer(t("join_notfound"), show_alert=True)
    await c.answer()
    msg = t("c_end_ask") if action == "end" else t("c_del_ask")
    await show(c, f"<b>#{cid} {e(cont['title'])}</b>\n\n{msg}",
               [[btn(t("confirm"), f"a:do:{action}:{cid}", "success" if action == "end" else "danger"),
                 btn(t("cancel"), f"a:c:{cid}", "danger")]])


@router.callback_query(F.data.startswith("a:do:"))
async def cb_do(c: CallbackQuery):
    _, _, action, cid = c.data.split(":")
    cid = int(cid)
    cont = db.get_contest(cid)
    if not cont:
        return await c.answer(t("join_notfound"), show_alert=True)
    if action == "end":
        if cont["status"] != "active":
            return await c.answer(t("join_closed"), show_alert=True)
        await sv.finish_contest(c.bot, cont, "admin")
        await c.answer("🏆 " + t("c_end_auto"))
    elif action == "rep":
        if cont["status"] not in ("ended", "full"):
            return await c.answer(t("join_closed"), show_alert=True)
        await sv.finish_contest(c.bot, cont, "repick", repick=True)
        await c.answer("🔁 " + t("c_repick_ok"))
    elif action == "del":
        await delete_contest_full(c.bot, cont)
        db.log(c.from_user.id, "contest_delete", f"#{cid}")
        await c.answer(t("c_del_ok"))
        return await contests_page(c, "all", 0)
    db.log(c.from_user.id, f"contest_{action}", f"#{cid}")
    await contest_card(c, cid)


def _send_csv(rows: list[list], header: list[str], filename: str) -> BufferedInputFile:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    w.writerows(rows)
    return BufferedInputFile(buf.getvalue().encode("utf-8-sig"), filename=filename)


@router.callback_query(F.data.startswith("a:cexp:"))
async def cb_cexp(c: CallbackQuery):
    cid = int(c.data.split(":")[2])
    cont = db.get_contest(cid)
    ms = db.list_members(cid)
    vcounts = db.vote_counts(cid) if cont and cont.get("mode") == "ovoz" else {}
    rows = []
    for mm in ms:
        u = db.get_user(mm["user_id"])
        val = vcounts.get(int(mm["user_id"]), 0) if cont and cont.get("mode") == "ovoz" else (
            mm["num"] if mm["num"] is not None else "")
        rows.append([mm["user_id"], u["username"], u["name"], val,
                     time.strftime("%Y-%m-%d %H:%M", time.localtime(mm["at"]))])
    col = "ovozlar" if cont and cont.get("mode") == "ovoz" else "ball"
    await c.answer()
    await c.message.answer_document(_send_csv(rows, ["user_id", "username", "name", col, "vaqt"],
                                              f"contest_{cid}_members.csv"), caption=f"📥 Konkurs #{cid}: {len(rows)} ta")


# ═════════════ MAJBURIY OBUNA ═════════════
async def fsub_page(ev):
    forced = db.get_forced()
    on = db.get_flag("forced_on")
    text = t("fsub_title", state=t("fsub_on") if on else t("fsub_off"), n=len(forced),
             list="\n".join(f"🔒 {channels.label(ch)}" for ch in forced) or t("fsub_none"))
    rows = [[btn("➕ Kanal qo‘shish", "a:fadd", "success"),
             btn("⛔️ O‘chirish" if on else "✅ Yoqish", "a:ftog", "danger" if on else "success")]]
    for i, ch in enumerate(forced):
        rows.append([urlbtn(channels.label(ch), channels.url(ch), "primary"), btn("🗑", f"a:fdel:{i}", "danger")])
    if forced:
        rows.append([btn("🔍 Botning adminligini tekshirish", "a:fchk", "primary")])
    rows.append([home_btn()])
    await show(ev, text, rows)


@router.callback_query(F.data == "a:fsub")
async def cb_fsub(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await fsub_page(c)


@router.callback_query(F.data == "a:fadd")
async def cb_fadd(c: CallbackQuery, state: FSMContext):
    await state.set_state(Admin.fsub_add)
    await c.answer()
    await show(c, t("fsub_prompt"), [[btn(t("cancel"), "a:fsub", "danger")]])


async def _fsub_save(m: Message, state: FSMContext, entry: str, shown: str):
    forced = db.get_forced()
    db.set_forced(forced + [entry])
    db.log(m.from_user.id, "fsub_add", shown)
    await state.clear()
    await m.answer(t("fsub_added", ch=e(shown)))
    await fsub_page(m)


@router.message(Admin.fsub_add)
async def msg_fadd(m: Message, state: FSMContext):
    back = kb([[btn(t("cancel"), "a:fsub", "danger")]])
    forced = db.get_forced()
    if len(forced) >= db.get_int("max_forced"):
        return await m.answer(t("fsub_max", n=db.get_int("max_forced")), reply_markup=back)

    # 1) Yopiq kanaldan forward qilingan xabar -> ID olinadi, havola keyin so'raladi
    origin = getattr(m, "forward_origin", None)
    fchat = getattr(origin, "chat", None)
    if fchat is not None and getattr(fchat, "type", "") in ("channel", "supergroup"):
        if fchat.username:  # ochiq kanal — oddiy @username sifatida
            ch = fchat.username
            if ch in forced:
                return await m.answer(t("fsub_added", ch="@" + e(ch)), reply_markup=back)
            if not await sv.bot_is_admin(m.bot, fchat.id):
                return await m.answer(t("fsub_bad"), reply_markup=back)
            return await _fsub_save(m, state, ch, "@" + ch)
        if not await sv.bot_is_admin(m.bot, fchat.id):
            return await m.answer(t("fsub_bad"), reply_markup=back)
        await state.set_state(Admin.fsub_link)
        await state.update_data(fid=fchat.id, ftitle=fchat.title or "")
        return await m.answer(t("fsub_need_link", title=e(fchat.title or str(fchat.id))), reply_markup=back)

    text = m.text or ""
    # 2) "ID + invite havola" bir xabarda
    priv = channels.find_private(text)
    if priv:
        cid_, link = priv
        try:
            info = await m.bot.get_chat(cid_)
        except TelegramAPIError:
            return await m.answer(t("fsub_bad"), reply_markup=back)
        if not await sv.bot_is_admin(m.bot, cid_):
            return await m.answer(t("fsub_bad"), reply_markup=back)
        if any(x.startswith(f"{cid_}|") for x in forced):
            return await m.answer(t("fsub_added", ch=e(info.title or str(cid_))), reply_markup=back)
        return await _fsub_save(m, state, channels.make_private(cid_, link, info.title or ""), "🔒 " + (info.title or str(cid_)))

    # 3) Ochiq kanal @username
    ch = normalize_channel(text)
    if not ch:
        return await m.answer(t("channel_fmt"), reply_markup=back)
    if ch in forced:
        return await m.answer(t("fsub_added", ch="@" + e(ch)), reply_markup=back)
    try:
        info = await m.bot.get_chat("@" + ch)
    except TelegramAPIError:
        return await m.answer(t("fsub_bad"), reply_markup=back)
    if info.type not in ("channel", "group", "supergroup") or not await sv.bot_is_admin(m.bot, info.id):
        return await m.answer(t("fsub_bad"), reply_markup=back)
    await _fsub_save(m, state, ch, "@" + ch)


@router.message(Admin.fsub_link, F.text)
async def msg_flink(m: Message, state: FSMContext):
    back = kb([[btn(t("cancel"), "a:fsub", "danger")]])
    mm = channels.INVITE_RE.search(m.text or "")
    if not mm:
        return await m.answer(t("fsub_need_link", title="—"), reply_markup=back)
    d = await state.get_data()
    entry = channels.make_private(int(d["fid"]), mm.group(), d.get("ftitle", ""))
    await _fsub_save(m, state, entry, "🔒 " + (d.get("ftitle") or str(d["fid"])))


@router.callback_query(F.data.startswith("a:fdel:"))
async def cb_fdel(c: CallbackQuery):
    i = int(c.data.split(":")[2])
    forced = db.get_forced()
    if 0 <= i < len(forced):
        ch = forced.pop(i)
        db.set_forced(forced)
        db.log(c.from_user.id, "fsub_del", ch)
        await c.answer(t("fsub_removed", ch=channels.label(ch)))
    else:
        await c.answer("❌")
    await fsub_page(c)


@router.callback_query(F.data == "a:ftog")
async def cb_ftog(c: CallbackQuery):
    on = db.toggle_flag("forced_on")
    db.log(c.from_user.id, "fsub_toggle", "on" if on else "off")
    await c.answer("✅ Yoqildi" if on else "⛔️ O‘chirildi")
    await fsub_page(c)


@router.callback_query(F.data == "a:fchk")
async def cb_fchk(c: CallbackQuery):
    bad = []
    for ch in db.get_forced():
        try:
            info = await c.bot.get_chat(channels.chat(ch))
            if not await sv.bot_is_admin(c.bot, info.id):
                bad.append(ch)
        except TelegramAPIError:
            bad.append(ch)
    if bad:
        await c.answer("⚠️ Muammo: " + ", ".join(channels.label(b) for b in bad) + "\nBot admin emas yoki kanal topilmadi.",
                       show_alert=True)
    else:
        await c.answer("✅ Hammasi joyida: bot barcha kanallarda admin.", show_alert=True)


# ═════════════ XABAR YUBORISH (BROADCAST) ═════════════
_bc = {"running": False, "stop": False}
_tasks: set[asyncio.Task] = set()


@router.callback_query(F.data == "a:bc")
async def cb_bc(c: CallbackQuery, state: FSMContext):
    if _bc["running"]:
        await c.answer(t("bc_busy"), show_alert=True)
        return
    await state.set_state(Admin.bc)
    await c.answer()
    await show(c, t("bc_prompt"), cancel_admin())


@router.message(Admin.bc)
async def msg_bc(m: Message, state: FSMContext):
    await state.update_data(src_chat=m.chat.id, src_mid=m.message_id)
    await state.set_state(Admin.bc_confirm)
    total = len(db.broadcast_targets())
    await m.copy_to(m.chat.id)  # ko'rinish (preview)
    await m.answer(t("bc_confirm", total=num(total)), reply_markup=kb(
        [[btn(t("bc_go"), "a:bcgo", "success"), btn(t("bc_no"), "a:menu", "danger")]]))


async def _run_broadcast(bot, admin_chat: int, status_mid: int, src_chat: int, src_mid: int):
    targets = db.broadcast_targets()
    total = len(targets)
    ok = block = fail = 0
    start = time.time()
    stop_kb = kb([[btn("⏹ To‘xtatish", "a:bcstop", "danger")]])
    try:
        for i, uid in enumerate(targets, 1):
            if _bc["stop"]:
                break
            for attempt in (1, 2):
                try:
                    await bot.copy_message(uid, src_chat, src_mid)
                    ok += 1
                except TelegramRetryAfter as ex:
                    await asyncio.sleep(ex.retry_after + 1)
                    if attempt == 1:
                        continue
                    fail += 1
                except TelegramForbiddenError:
                    block += 1
                    db.set_blocked(uid)
                except TelegramAPIError:
                    fail += 1
                break
            if i % 25 == 0:
                try:
                    await bot.edit_message_text(t("bc_progress", done=i, total=total, ok=ok, block=block, fail=fail),
                                                chat_id=admin_chat, message_id=status_mid, reply_markup=stop_kb)
                except TelegramAPIError:
                    pass
            await asyncio.sleep(0.04)  # ~25 xabar/soniya (Telegram limiti ichida)
    finally:
        _bc["running"] = False
        _bc["stop"] = False
    db.log(admin_chat, "broadcast", f"ok={ok} block={block} fail={fail}")
    text = t("bc_done", ok=ok, block=block, fail=fail, sec=int(time.time() - start))
    try:
        await bot.edit_message_text(text, chat_id=admin_chat, message_id=status_mid, reply_markup=kb([[home_btn()]]))
    except TelegramAPIError:
        await bot.send_message(admin_chat, text, reply_markup=kb([[home_btn()]]))


@router.callback_query(F.data == "a:bcgo", Admin.bc_confirm)
async def cb_bcgo(c: CallbackQuery, state: FSMContext):
    if _bc["running"]:
        return await c.answer(t("bc_busy"), show_alert=True)
    d = await state.get_data()
    await state.clear()
    _bc["running"], _bc["stop"] = True, False
    await c.answer()
    await show(c, t("bc_progress", done=0, total=len(db.broadcast_targets()), ok=0, block=0, fail=0),
               [[btn("⏹ To‘xtatish", "a:bcstop", "danger")]])
    task = asyncio.create_task(_run_broadcast(c.bot, c.message.chat.id, c.message.message_id,
                                              d["src_chat"], d["src_mid"]))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


@router.callback_query(F.data == "a:bcstop")
async def cb_bcstop(c: CallbackQuery):
    _bc["stop"] = True
    await c.answer("⏹ To‘xtatilmoqda...")


# ═════════════ SOZLAMALAR ═════════════
SETTING_LABELS = {
    "pts_create": "Konkurs yaratganga ball", "pts_join": "Ishtirok uchun ball", "pts_win": "G‘olibga ball",
    "max_forced": "Maks majburiy kanal", "min_part": "Minimal limit", "max_part": "Maksimal limit",
    "backup_hours": "Zaxira oralig‘i (soat)",
}


OV_FLAGS = {
    "ov_votes_on": "🗳 Ovoz berish",
    "ov_self_vote": "🙋 O‘ziga ovoz berish",
    "ov_notify_owner": "🔔 Battle egasiga xabar",
    "ov_confirm": "✅ Ovoz tasdig‘i («Ovoz berasizmi?»)",
    "ov_captcha": "🤖 Captcha (matematik savol)",
    "backup_send": "📤 Zaxirani adminga yuborish",
}


async def settings_page(ev):
    vals = {k: num(db.get_int(k)) for k in SETTING_LABELS}
    text = t("set_title", **vals, ov_votes=t("on") if db.get_flag("ov_votes_on") else t("off"),
             ov_self=t("on") if db.get_flag("ov_self_vote") else t("off"),
             ov_notify=t("on") if db.get_flag("ov_notify_owner") else t("off"),
             ov_confirm=t("on") if db.get_flag("ov_confirm") else t("off"),
             ov_captcha=t("on") if db.get_flag("ov_captcha") else t("off"))
    rows = [[btn(f"✏️ {v}", f"a:setk:{k}", "primary")] for k, v in SETTING_LABELS.items()]
    for k, label in OV_FLAGS.items():
        on = db.get_flag(k)
        rows.append([btn(f"{'🟢' if on else '🔴'} {label}", f"a:tog:{k}", "success" if on else "danger")])
    rows.append([home_btn()])
    await show(ev, text, rows)


@router.callback_query(F.data.startswith("a:tog:"))
async def cb_tog(c: CallbackQuery):
    key = c.data.split(":")[2]
    if key not in OV_FLAGS:
        return await c.answer("❌")
    new = db.toggle_flag(key)
    db.log(c.from_user.id, "setting", f"{key}={int(new)}")
    await c.answer("🟢" if new else "🔴")
    await settings_page(c)


@router.callback_query(F.data == "a:set")
async def cb_set(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await settings_page(c)


@router.callback_query(F.data.startswith("a:setk:"))
async def cb_setk(c: CallbackQuery, state: FSMContext):
    key = c.data.split(":")[2]
    if key not in SETTING_LABELS:
        return await c.answer("❌")
    await state.set_state(Admin.setval)
    await state.update_data(key=key)
    await c.answer()
    await show(c, t("set_prompt", label=SETTING_LABELS[key]), [[btn(t("cancel"), "a:set", "danger")]])


@router.message(Admin.setval, F.text)
async def msg_setval(m: Message, state: FSMContext):
    key = (await state.get_data())["key"]
    s = m.text.strip()
    if not s.isdigit() or int(s) > 10_000_000:
        return await m.answer(t("set_bad"), reply_markup=kb([[btn(t("cancel"), "a:set", "danger")]]))
    v = int(s)
    if key in ("max_forced", "min_part", "max_part", "backup_hours") and v < 1:
        return await m.answer(t("set_bad"), reply_markup=kb([[btn(t("cancel"), "a:set", "danger")]]))
    if key == "max_forced" and v > 30:
        return await m.answer("❌ Maksimal 30 ta bo‘lishi mumkin.", reply_markup=kb([[btn(t("cancel"), "a:set", "danger")]]))
    db.set_setting(key, v)
    db.log(m.from_user.id, "setting", f"{key}={v}")
    await state.clear()
    await m.answer(t("set_ok"))
    await settings_page(m)


# ═════════════ ZAXIRA (baza saqlash / tiklash) ═════════════
async def backup_page(ev):
    i = backup.info()
    text = ("💾 <b>Baza zaxirasi</b>\n\n"
            f"📦 Baza hajmi: <b>{i['size'] / 1024:.0f} KB</b>\n🗂 Serverdagi nusxalar: <b>{i['count']}</b> ta (oxirgi {backup.KEEP} tasi saqlanadi)\n"
            f"🕒 Oxirgi zaxira: <b>{i['last_str']}</b>\n⏱ Avtomatik: har <b>{db.get_int('backup_hours')}</b> soatda\n"
            f"📤 Adminga yuborish: {t('on') if db.get_flag('backup_send') else t('off')}\n\n"
            "ℹ️ Bot qayta ishga tushsa, ma’lumotlar (foydalanuvchilar, statistika, konkurs va battlelar) saqlanib qoladi. "
            "Server almashsa — zaxira faylni <b>♻️ Tiklash</b> orqali yuklang.")
    on = db.get_flag("backup_send")
    rows = [[btn("💾 Hozir zaxira olish", "a:bk:now", "success")],
            [btn("📤 Yuborish: " + ("🟢" if on else "🔴"), "a:bk:tog", "success" if on else "danger"),
             btn("♻️ Tiklash", "a:bk:restore", "danger")],
            [home_btn()]]
    await show(ev, text, rows)


@router.callback_query(F.data == "a:bk")
async def cb_bk(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await backup_page(c)


@router.callback_query(F.data == "a:bk:tog")
async def cb_bktog(c: CallbackQuery):
    new = db.toggle_flag("backup_send")
    db.log(c.from_user.id, "setting", f"backup_send={int(new)}")
    await c.answer("🟢" if new else "🔴")
    await backup_page(c)


@router.callback_query(F.data == "a:bk:now")
async def cb_bknow(c: CallbackQuery):
    await c.answer("💾 ...")
    path = await asyncio.to_thread(backup.make_backup, "manual")
    db.log(c.from_user.id, "backup", path)
    await backup.send_backup(c.bot, path, [c.from_user.id])
    await backup_page(c)


@router.callback_query(F.data == "a:bk:restore")
async def cb_bkrestore(c: CallbackQuery, state: FSMContext):
    if not db.is_super(c.from_user.id):
        return await c.answer(t("not_super"), show_alert=True)
    await state.set_state(Admin.restore)
    await c.answer()
    await show(c, "♻️ <b>Bazani tiklash</b>\n\nZaxira <b>.db</b> faylini shu yerga yuboring.\n"
                  "<i>Hozirgi baza avval avtomatik zaxiralanadi.</i>", [[btn(t("cancel"), "a:bk", "danger")]])


@router.message(Admin.restore, F.document)
async def msg_restore(m: Message, state: FSMContext):
    if not db.is_super(m.from_user.id):
        return
    doc = m.document
    if (doc.file_size or 0) > 20 * 1024 * 1024:
        return await m.answer("❌ Bot orqali 20 MB gacha fayl yuklab olinadi. Kichikroq zaxira yuboring yoki faylni serverga qo‘lda qo‘ying.")
    tmp = os.path.join(backup.backup_dir(), f"_upload_{int(time.time())}.db")
    await m.bot.download(doc, destination=tmp)
    if not db.validate_db(tmp):
        os.remove(tmp)
        return await m.answer("❌ Bu to‘g‘ri baza fayli emas (users/contests/members/votes jadvallari topilmadi).",
                              reply_markup=kb([[btn(t("cancel"), "a:bk", "danger")]]))
    await state.clear()
    await state.update_data(restore_path=tmp)
    await m.answer("⚠️ <b>Hozirgi baza shu fayl bilan almashtiriladi.</b>\nTasdiqlaysizmi?",
                   reply_markup=kb([[btn(t("confirm"), "a:bk:go", "danger"), btn(t("cancel"), "a:bk", "primary")]]))


@router.callback_query(F.data == "a:bk:go")
async def cb_bkgo(c: CallbackQuery, state: FSMContext):
    if not db.is_super(c.from_user.id):
        return await c.answer(t("not_super"), show_alert=True)
    path = (await state.get_data()).get("restore_path")
    if not path or not os.path.exists(path):
        return await c.answer("❌ Fayl topilmadi. Qaytadan yuklang.", show_alert=True)
    await asyncio.to_thread(backup.make_backup, "before_restore")
    await asyncio.to_thread(db.restore_from, path)
    os.remove(path)
    await state.clear()
    db.log(c.from_user.id, "restore", "ok")
    await c.answer("✅ Baza tiklandi", show_alert=True)
    await menu_page(c)


# ═════════════ OVOZ BATTLE BOSHQARUVI ═════════════
OV_PER = 8
OV_STATUS = {"active": "▶️ Faol", "ended": "🏁 Yakunlangan", "full": "🏁 Yakunlangan", "cancel": "🗑 Bekor"}


async def ov_list_page(ev, page: int):
    total = db.count_ovoz_contests()
    pages = pages_of(total, OV_PER)
    page = max(0, min(page, pages - 1))
    s = db.stats()
    text = t("a_ov_title", total=num(total), active=db.count_ovoz_contests("open"), votes=num(s["votes_total"]),
             v24=num(s["votes24"]),
             state=t("a_ov_state_on") if db.get_flag("ov_votes_on") else t("a_ov_state_off"))
    if not total:
        text += "\n\n" + t("a_ov_none")
    rows = []
    for c in db.ovoz_contests(OV_PER, page * OV_PER):
        mark = {"active": "▶️", "cancel": "🗑"}.get(c["status"], "🏁")
        rows.append([btn(f"{mark} #{c['id']} {cut(c['title'], 14)} 👥{c['count']} 🗳{c['votes']}",
                         f"a:ovc:{c['id']}", "primary")])
    if pages > 1:
        rows.append(pager("a:ov", page, pages))
    on = db.get_flag("ov_votes_on")
    rows.append([btn("⏸ Ovozni to‘xtatish" if on else "▶️ Ovozni yoqish", "a:ovT", "danger" if on else "success")])
    rows.append([home_btn()])
    await show(ev, text, rows)


@router.callback_query(F.data.regexp(r"^a:ov:\d+$"))
async def cb_ov(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await ov_list_page(c, int(c.data.split(":")[2]))


@router.callback_query(F.data == "a:ovT")
async def cb_ovT(c: CallbackQuery):
    new = db.toggle_flag("ov_votes_on")
    db.log(c.from_user.id, "ov_votes_on", str(int(new)))
    await c.answer(t("a_ov_resumed") if new else t("a_ov_paused"), show_alert=True)
    await ov_list_page(c, 0)


def _timeline_text(cid: int) -> str:
    data = db.votes_timeline(cid, 12)
    mx = max((n for _, n in data), default=0)
    if mx == 0:
        return "Oxirgi 12 soatda ovoz yo‘q"
    return "\n".join(f"{h} {'█' * max(1, round(n * 10 / mx)) if n else '·'} {n}" for h, n in data)


async def ov_card(ev, cid: int):
    c = db.get_contest(cid)
    if not c or c.get("mode") != "ovoz":
        return await show(ev, t("join_notfound"), [[btn(t("back"), "a:ov:0", "primary")]])
    parts = db.list_ovoz_participants(cid)
    parts.sort(key=lambda m: (-m["votes"], m["at"]))
    medals = ["🥇", "🥈", "🥉"]
    refs = db.referral_counts(cid)
    top = "\n".join(f"{medals[i] if i < 3 else str(i + 1) + '.'} {e(db.user_label(m['user_id']))} — <b>{m['votes']}</b>"
                    f" • 👣{refs.get(int(m['user_id']), 0)}" for i, m in enumerate(parts[:10])) or t("a_ov_top_none")
    srcv = db.votes_by_src(cid)
    text = t("a_ov_card", id=cid, name=e(c["title"]), status=OV_STATUS.get(c["status"], c["status"]),
             count=num(c["count"]), votes=num(c["votes"]), top=top, timeline=_timeline_text(cid),
             v_ch=num(srcv["ch"]), v_ref=num(srcv["ref"]), came=num(sum(refs.values())))
    rows = [[btn("👥 Ishtirokchilar", f"a:ovp:{cid}", "primary"), btn("🚫 Ovozni bekor qilish", f"a:ovv:{cid}", "danger")],
            [btn("📥 Ovozlar CSV (kim → kimga)", f"a:ovx:{cid}", "primary"), btn("🔄 Yangilash", f"a:ovc:{cid}", "success")]]
    if c["status"] == "active":
        rows.append([btn("🏁 Yakunlash", f"a:ask:end:{cid}", "success"), btn("🗑 O‘chirish", f"a:ask:del:{cid}", "danger")])
    if sv.post_link(c) != "—":
        rows.append([urlbtn("📎 Postni ochish", sv.post_link(c), "primary")])
    rows.append([btn(t("back"), "a:ov:0", "primary", ce="back")])
    await show(ev, text, rows)


@router.callback_query(F.data.regexp(r"^a:ovc:\d+$"))
async def cb_ovc(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.answer()
    await ov_card(c, int(c.data.split(":")[2]))


@router.callback_query(F.data.regexp(r"^a:ovp:\d+$"))
async def cb_ovp(c: CallbackQuery):
    cid = int(c.data.split(":")[2])
    await c.answer()
    parts = db.list_ovoz_participants(cid)
    parts.sort(key=lambda m: (-m["votes"], m["at"]))
    rows = [[btn(f"🚷 {cut(db.user_label(m['user_id']), 20)} — {m['votes']} ovoz", f"a:ovpk:{cid}:{m['user_id']}", "danger")]
            for m in parts[:40]]
    rows.append([btn(t("back"), f"a:ovc:{cid}", "primary", ce="back")])
    await show(c, t("a_ov_part_title", id=cid), rows)


@router.callback_query(F.data.regexp(r"^a:ovpk:\d+:\d+$"))
async def cb_ovpk(c: CallbackQuery):
    _, _, cid, uid = c.data.split(":")
    cid, uid = int(cid), int(uid)
    await c.answer()
    await show(c, t("a_ov_part_ask", who=e(db.user_label(uid)), id=cid, n=db.target_vote_count(cid, uid)),
               [[btn(t("confirm"), f"a:ovpd:{cid}:{uid}", "danger"), btn(t("cancel"), f"a:ovp:{cid}", "primary")]])


@router.callback_query(F.data.regexp(r"^a:ovpd:\d+:\d+$"))
async def cb_ovpd(c: CallbackQuery):
    _, _, cid, uid = c.data.split(":")
    cid, uid = int(cid), int(uid)
    cont = db.get_contest(cid)
    if not cont:
        return await c.answer(t("join_notfound"), show_alert=True)
    n = db.remove_participant(cid, uid)
    db.log(c.from_user.id, "ov_kick", f"#{cid} user={uid} votes={n}")
    await sv.refresh_post(c.bot, cont)
    await c.answer(t("a_ov_part_ok", n=n), show_alert=True)
    await ov_card(c, cid)


@router.callback_query(F.data.regexp(r"^a:ovv:\d+$"))
async def cb_ovv(c: CallbackQuery, state: FSMContext):
    cid = int(c.data.split(":")[2])
    await state.set_state(Admin.ov_voter)
    await state.update_data(cid=cid)
    await c.answer()
    await show(c, t("a_ov_voter_prompt"), [[btn(t("cancel"), f"a:ovc:{cid}", "danger")]])


@router.message(Admin.ov_voter, F.text)
async def msg_ov_voter(m: Message, state: FSMContext):
    cid = int((await state.get_data())["cid"])
    term = m.text.strip()
    cands = [int(term)] if term.lstrip("-").isdigit() else [u["id"] for u in db.find_users(term, 10)]
    uid = next((u for u in cands if db.get_vote(cid, u)), None)
    if uid is None:
        return await m.answer(t("a_ov_voter_none"), reply_markup=kb([[btn(t("cancel"), f"a:ovc:{cid}", "danger")]]))
    db.remove_vote(cid, uid)
    db.log(m.from_user.id, "ov_unvote", f"#{cid} voter={uid}")
    await state.clear()
    cont = db.get_contest(cid)
    if cont:
        await sv.refresh_post(m.bot, cont)
    await m.answer(t("a_ov_voter_ok", who=e(db.user_label(uid))))
    await ov_card(m, cid)


@router.callback_query(F.data.regexp(r"^a:ovx:\d+$"))
async def cb_ovx(c: CallbackQuery):
    cid = int(c.data.split(":")[2])
    rows = []
    for v in db.list_votes(cid):
        voter, target = db.get_user(v["voter_id"]), db.get_user(v["target_id"])
        rows.append([v["voter_id"], voter["username"], voter["name"], v["target_id"], target["username"],
                     target["name"], time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(v["at"]))])
    await c.answer()
    await c.message.answer_document(
        _send_csv(rows, ["voter_id", "voter_username", "voter_name", "target_id", "target_username", "target_name", "vaqt"],
                  f"contest_{cid}_votes.csv"), caption=f"📥 Battle #{cid}: {len(rows)} ta ovoz")


# ═════════════ ADMINLAR (faqat bosh admin) ═════════════
async def admins_page(ev):
    supers = "\n".join(f"• <code>{i}</code> {e(db.user_label(i))}" for i in cfg.admin_ids) or "—"
    extra_l = db.list_admins()
    extra = "\n".join(f"• <code>{a['user_id']}</code> {e(db.user_label(a['user_id']))}" for a in extra_l) or "—"
    rows = [[btn("➕ Admin qo‘shish", "a:admadd", "success")]]
    for a in extra_l:
        rows.append([btn(f"🗑 {cut(db.user_label(a['user_id']), 20)} ({a['user_id']})", f"a:admdel:{a['user_id']}", "danger")])
    rows.append([home_btn()])
    await show(ev, t("adm_title", supers=supers, extra=extra), rows)


@router.callback_query(F.data.in_({"a:adm", "a:admadd"}) | F.data.startswith("a:admdel:"))
async def cb_adm(c: CallbackQuery, state: FSMContext):
    if not db.is_super(c.from_user.id):
        return await c.answer(t("not_super"), show_alert=True)
    await state.clear()
    if c.data == "a:admadd":
        await state.set_state(Admin.adm_add)
        await c.answer()
        return await show(c, t("adm_prompt"), [[btn(t("cancel"), "a:adm", "danger")]])
    if c.data.startswith("a:admdel:"):
        uid = int(c.data.split(":")[2])
        db.del_admin(uid)
        db.log(c.from_user.id, "admin_del", str(uid))
    await c.answer()
    await admins_page(c)


@router.message(Admin.adm_add, F.text)
async def msg_adm_add(m: Message, state: FSMContext):
    if not db.is_super(m.from_user.id):
        await state.clear()
        return await m.answer(t("not_super"))
    s = m.text.strip()
    if not s.isdigit():
        return await m.answer(t("adm_bad"), reply_markup=kb([[btn(t("cancel"), "a:adm", "danger")]]))
    db.add_admin(int(s), m.from_user.id)
    db.log(m.from_user.id, "admin_add", s)
    await state.clear()
    await m.answer(t("adm_added", id=s))
    await admins_page(m)


# ═════════════ JURNAL ═════════════
LOG_PER = 10


@router.callback_query(F.data.startswith("a:log:"))
async def cb_log(c: CallbackQuery):
    page = int(c.data.split(":")[2])
    total = db.scalar("SELECT COUNT(*) FROM logs")
    pages = pages_of(total, LOG_PER)
    page = max(0, min(page, pages - 1))
    rows = db.q("SELECT * FROM logs ORDER BY id DESC LIMIT ? OFFSET ?", (LOG_PER, page * LOG_PER))
    text = t("log_title", page=page + 1, pages=pages)
    text += "\n".join(f"\n🕐 {r['ts']}\n👤 <code>{r['actor']}</code> • <b>{e(r['action'])}</b> {e(r['detail'])}" for r in rows) \
        if rows else "\n😔 Jurnal bo‘sh."
    nav = [pager("a:log", page, pages)] if pages > 1 else []
    await c.answer()
    await show(c, text, nav + [[home_btn()]])


# ═════════════ EKSPORT ═════════════
@router.callback_query(F.data == "a:exp")
async def cb_exp(c: CallbackQuery):
    await c.answer()
    await show(c, "📦 <b>Eksport (CSV)</b>\n\nExcel / Google Sheets da ochiladi.", [
        [btn("👥 Foydalanuvchilar", "a:expu", "primary"), btn("🎉 Konkurslar", "a:expc", "primary")],
        [home_btn()]])


@router.callback_query(F.data == "a:expu")
async def cb_expu(c: CallbackQuery):
    rows = [[u["id"], u["username"], u["name"], u["joined"], u["last_seen"], u["banned"], u["blocked"],
             u["created"], u["joined_cnt"], u["wins"], u["points"]] for u in db.q("SELECT * FROM users ORDER BY id")]
    await c.answer()
    await c.message.answer_document(
        _send_csv(rows, ["id", "username", "name", "joined", "last_seen", "banned", "blocked", "created",
                         "joined_cnt", "wins", "points"], "users.csv"), caption=f"📦 Foydalanuvchilar: {len(rows)}")


@router.callback_query(F.data == "a:expc")
async def cb_expc(c: CallbackQuery):
    rows = [[x["id"], x["title"], x["prize"], x["owner"], x["chat"], x["mode"], x["status"], x["count"],
             x["max"], x["winner"], x["created_at"], x["ended_at"]]
            for x in db.list_contests(limit=100000)]
    await c.answer()
    await c.message.answer_document(
        _send_csv(rows, ["id", "title", "prize", "owner", "chat", "mode", "status", "count", "max", "winner",
                         "created_at", "ended_at"], "contests.csv"), caption=f"📦 Konkurslar: {len(rows)}")


# ═════════════ BOT ON/OFF ═════════════
@router.callback_query(F.data == "a:botT")
async def cb_bot_toggle(c: CallbackQuery):
    on = db.toggle_flag("enabled")
    db.log(c.from_user.id, "bot_toggle", "on" if on else "off")
    await c.answer(t("bot_on") if on else t("bot_off_ok"), show_alert=True)
    await menu_page(c)
