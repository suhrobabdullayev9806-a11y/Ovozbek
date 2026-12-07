"""Konkurs mantiqi: kartalar, e'lon qilish, yakunlash, obuna tekshiruvi."""
from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest

import channels
import db
import state
from config import cfg
from keyboards import admin_link, btn, cut, e, kb, main_kb, num, urlbtn
from texts import SEP, t

log = logging.getLogger(__name__)


# ───────────── Kanal / obuna ─────────────
async def bot_is_admin(bot: Bot, chat_id) -> bool:
    try:
        m = await bot.get_chat_member(chat_id, bot.id)
        return m.status in ("creator", "administrator")
    except TelegramAPIError:
        return False


async def user_is_admin(bot: Bot, chat_id, uid: int) -> bool:
    try:
        m = await bot.get_chat_member(chat_id, uid)
        return m.status in ("creator", "administrator")
    except TelegramAPIError:
        return False


async def is_member(bot: Bot, ch: str, uid: int) -> bool:
    try:
        m = await bot.get_chat_member(channels.chat(ch), uid)
        return m.status in ("creator", "administrator", "member", "restricted")
    except TelegramAPIError:
        return False


async def unsubscribed(bot: Bot, uid: int, extra: list[str] | None = None) -> list[str]:
    """Foydalanuvchi obuna bo'lmagan kanallar (umumiy + qo'shimcha)."""
    chans: list[str] = []
    if db.get_flag("forced_on"):
        chans += db.get_forced()
    for ch in extra or []:
        if ch not in chans:
            chans.append(ch)
    return [ch for ch in chans if not await is_member(bot, ch, uid)]


def forced_list_text(chs: list[str]) -> str:
    return "\n".join(f"📢 {channels.label(c)}" for c in chs)


# ───────────── Matnlar ─────────────
STATUS = {"active": "st_active", "full": "st_full", "ended": "st_ended", "cancel": "st_cancel"}


def status_label(st: str) -> str:
    return t(STATUS.get(st, "st_active"))


def deadline_text(c: dict) -> str:
    ts = int(c.get("end_ts") or 0)
    if not ts:
        return ""
    return datetime.fromtimestamp(ts, ZoneInfo(cfg.timezone)).strftime("%Y-%m-%d %H:%M")


def _ovoz_card_text(c: dict) -> str:
    s = t("ov_card_head", name=e(c["title"])) + f"\n{SEP}\n\n"
    s += t("ov_card_prize") + "\n"
    s += t("ov_card_participants", count=num(c.get("count", 0))) + "\n"
    s += t("ov_card_votes", votes=num(c.get("votes", 0))) + "\n"
    tv = int(c.get("target_votes") or 0)
    if tv > 0:
        s += t("ov_card_target", target=num(tv)) + "\n"
    if deadline_text(c):
        s += t("card_deadline", date=deadline_text(c)) + "\n"
    s += "\n"
    if c["forced"]:
        s += t("card_forced", n=len(c["forced"])) + "\n"
        s += "".join(f"• {channels.label(ch)}\n" for ch in c["forced"]) + "\n"
    s += t("ov_card_rules") + f"\n\n{SEP}\n\n"
    s += t("card_date", date=c.get("created_at") or "—") + "\n"
    s += t("card_id", id=c["id"]) + "\n\n"
    tail = {"active": t("ov_card_cta"), "full": t("card_full"), "ended": t("card_end"), "cancel": t("card_bye")}
    return s + tail.get(c["status"], "")


def card_text(c: dict) -> str:
    if c.get("mode") == "ovoz":
        return _ovoz_card_text(c)
    mx, cnt = int(c["max"]), int(c.get("count", 0))
    pct = min(100, round(cnt * 100 / mx)) if mx else 0
    s = t("card_head", name=e(c["title"])) + f"\n{SEP}\n\n"
    s += t("card_prize", prize=e(c["prize"])) + "\n"
    if c["mode"] == "ball":
        s += t("card_mode_ball") + "\n"
    s += t("card_count", count=num(cnt), max=num(mx)) + "\n"
    s += t("card_pct", p=pct) + "\n"
    s += t("card_left", left=num(max(0, mx - cnt))) + "\n"
    if deadline_text(c):
        s += t("card_deadline", date=deadline_text(c)) + "\n"
    s += "\n"
    if c["forced"]:
        s += t("card_forced", n=len(c["forced"])) + "\n"
        s += "".join(f"• {channels.label(ch)}\n" for ch in c["forced"]) + "\n"
    s += t("card_rules") + f"\n\n{SEP}\n\n"
    s += t("card_date", date=c.get("created_at") or "—") + "\n"
    s += t("card_id", id=c["id"]) + "\n\n"
    tail = {"active": t("card_cta"), "full": t("card_full"), "ended": t("card_end"), "cancel": t("card_bye")}
    return s + tail.get(c["status"], "")


def _user_mention_html(uid: int) -> str:
    u = db.get_user(uid)
    if u.get("username"):
        return "@" + e(u["username"])
    return f'<a href="tg://user?id={uid}">{e(u.get("name") or f"ID {uid}")}</a>'


def result_text(c: dict) -> str:
    is_ovoz = c.get("mode") == "ovoz"
    s = (t("ov_res_title") if is_ovoz else t("res_title")) + f"\n{SEP}\n\n" + t("res_name", name=e(c["title"])) + "\n\n"
    if c.get("winner"):
        w = f'<a href="{db.user_link(c["winner"])}">{e(db.user_label(c["winner"]))}</a>'
        if is_ovoz:
            vc = db.target_vote_count(c["id"], int(c["winner"]))
            w += f" ({num(vc)} ovoz)"
        s += t("res_winner", winner=w) + "\n"
    else:
        s += t("res_none") + "\n"
    s += t("res_prize", prize=e(c["prize"])) + "\n"
    if is_ovoz:
        s += t("ov_card_participants", count=num(c.get("count", 0))) + "\n"
        s += t("ov_card_votes", votes=num(c.get("votes", 0))) + "\n"
    else:
        s += t("res_count", count=num(c.get("count", 0))) + "\n"
    s += t("res_date", date=c.get("ended_at") or db.now_str()) + "\n"
    s += t("res_reason", reason=t("r_" + (c.get("reason") or "manual"))) + f"\n\n{SEP}\n"
    if c.get("winner"):
        s += t("res_congrats")
    return s


def vote_link(bot_username: str, cid: int, uid: int) -> str:
    return f"https://t.me/{bot_username}?start=vote_{cid}_{uid}"


def card_kb(c: dict, bot_username: str):
    rows = []
    if c.get("mode") == "ovoz":
        if c["status"] == "active":
            if isinstance(c.get("id"), int):
                for m in db.list_ovoz_participants(c["id"]):
                    lbl = f"{cut(db.user_label(m['user_id']), 24)} ({m['votes']})"
                    if bot_username:
                        # Ismni bosganda foydalanuvchi botga o'tadi va ovoz u yerda beriladi
                        rows.append([urlbtn(lbl, vote_link(bot_username, c["id"], m["user_id"]), "primary")])
                    else:
                        rows.append([btn(lbl, f"ovvote:{c['id']}:{m['user_id']}", "primary")])
            rows.append([btn(t("ov_join_btn"), f"ovjoin:{c['id']}", "success"),
                         btn(t("ov_results_btn"), f"ovres:{c['id']}", "primary")])
            if bot_username:
                rows.append([urlbtn(t("ov_link_btn"), f"https://t.me/{bot_username}?start=link_{c['id']}", "success")])
            for ch in c["forced"]:
                rows.append([urlbtn(channels.label(ch), channels.url(ch), "primary")])
        return kb(rows) if rows else None

    if c["status"] == "active":
        lbl = t("card_join_grp") if c["chat_type"] == "group" else t("card_join")
        if c["chat_type"] == "group":
            rows.append([btn(lbl, f"cjoin:{c['id']}", "success")])
        if bot_username:
            rows.append([urlbtn(lbl, f"https://t.me/{bot_username}?start=join_{c['id']}", "success")])
    for ch in c["forced"]:
        rows.append([urlbtn(channels.label(ch), channels.url(ch), "primary")])
    return kb(rows) if rows else None


def post_link(c: dict) -> str:
    if c.get("post_mid"):
        if c.get("chat"):
            return f"https://t.me/{c['chat']}/{c['post_mid']}"
        pc = str(c.get("post_chat") or c.get("chat_id") or "")
        if pc.startswith("-100"):
            return f"https://t.me/c/{pc[4:]}/{c['post_mid']}"
    return "—"


# ───────────── Kanalga e'lon ─────────────
async def publish_contest(bot: Bot, c: dict) -> bool:
    try:
        m = await bot.send_message(c["chat_id"], card_text(c), reply_markup=card_kb(c, state.bot_username))
    except TelegramAPIError as ex:
        log.warning("publish failed: %s", ex)
        return False
    db.update_contest(c["id"], post_chat=c["chat_id"], post_mid=m.message_id)
    return True


async def refresh_post(bot: Bot, c: dict) -> None:
    c = db.get_contest(c["id"]) or c
    if not c.get("post_mid"):
        return
    text = card_text(c) if c["status"] in ("active", "cancel") else result_text(c)
    try:
        await bot.edit_message_text(text, chat_id=c["post_chat"], message_id=c["post_mid"],
                                    reply_markup=card_kb(c, state.bot_username))
    except TelegramBadRequest:
        pass  # matn o'zgarmagan yoki xabar o'chirilgan
    except TelegramAPIError as ex:
        log.warning("refresh failed: %s", ex)


def ovoz_voters_chunks(c: dict) -> list[str]:
    """Ovoz battle yakunida g'olib va kim kimga ovoz bergani (@username) xabar(lar)ini tuzadi."""
    cid = c["id"]
    parts = db.list_ovoz_participants(cid)
    parts.sort(key=lambda m: (-m["votes"], m["at"]))
    by_target = db.voters_by_target(cid)

    head = t("ov_res_title") + f"\n{SEP}\n\n" + t("res_name", name=e(c["title"])) + "\n\n"
    if c.get("winner"):
        win_id = int(c["winner"])
        win_votes = db.target_vote_count(cid, win_id)
        head += f"🥇 <b>G‘olib:</b> {_user_mention_html(win_id)} (<b>{num(win_votes)}</b> ta ovoz)\n"
    else:
        head += t("res_none") + "\n"
    head += t("res_prize", prize=e(c["prize"])) + "\n"
    head += t("ov_card_votes", votes=num(c.get("votes", 0))) + "\n"
    head += t("res_reason", reason=t("r_" + (c.get("reason") or "manual"))) + "\n"
    head += t("res_date", date=c.get("ended_at") or db.now_str()) + f"\n\n{SEP}\n"

    if not parts:
        return [head + "😔 Hech kim qatnashmagan."]

    head += t("ov_voters_head") + "\n"
    chunks: list[str] = []
    cur = head

    for idx, m in enumerate(parts, 1):
        uid = int(m["user_id"])
        voters = by_target.get(uid, [])
        v_str = ", ".join(_user_mention_html(vid) for vid in voters) if voters else t("ov_no_voters")
        block = f"\n<b>{idx}.</b> {_user_mention_html(uid)} — <b>{num(m['votes'])}</b> ta ovoz\n└ Ovoz berganlar: {v_str}\n"
        if len(cur) + len(block) <= 3900:
            cur += block
        elif len(block) <= 3900:
            chunks.append(cur)
            cur = block.lstrip("\n")
        else:
            # Juda ko'p ovoz beruvchi bo'lsa bo'lib yuboramiz
            if cur.strip():
                chunks.append(cur)
            prefix = f"<b>{idx}.</b> {_user_mention_html(uid)} — <b>{num(m['votes'])}</b> ta ovoz\n└ Ovoz berganlar: "
            line = prefix
            for vi, vid in enumerate(voters):
                item = (", " if vi > 0 else "") + _user_mention_html(vid)
                if len(line) + len(item) > 3900:
                    chunks.append(line)
                    line = "└ (davomi): " + _user_mention_html(vid)
                else:
                    line += item
            cur = line + "\n"
    if cur.strip():
        chunks.append(cur)
    return chunks


async def winner_post(bot: Bot, c: dict) -> None:
    chat = c.get("post_chat") or c["chat_id"]
    try:
        if c.get("mode") == "ovoz":
            for chunk in ovoz_voters_chunks(c):
                await bot.send_message(chat, chunk)
            return
        if not c.get("winner"):
            await bot.send_message(chat, t("wp_none", name=e(c["title"])))
            return
        un = cfg.admin_username
        who = f'<a href="{admin_link()}">{"@" + e(un) if un else "Admin"}</a>'
        s = t("wp_title") + f"\n{SEP}\n\n" + t("wp_name", name=e(c["title"])) + "\n\n"
        s += t("wp_winner", link=db.user_link(c["winner"]), winner=e(db.user_label(c["winner"]))) + "\n"
        s += t("wp_prize", prize=e(c["prize"])) + "\n" + t("wp_count", count=num(c["count"])) + "\n"
        s += t("wp_date", date=c.get("ended_at") or db.now_str()) + f"\n\n{SEP}\n" + t("wp_note", bot=who)
        await bot.send_message(chat, s)
    except TelegramAPIError as ex:
        log.warning("winner_post failed: %s", ex)


async def finish_contest(bot: Bot, c: dict, reason: str = "manual", repick: bool = False,
                         already_claimed: bool = False) -> dict:
    """Konkursni yakunlaydi: g'olibni aniqlaydi, postni yangilaydi, g'olibga xabar yuboradi."""
    if not repick and not already_claimed:
        if not db.claim_finish(c["id"]):
            return db.get_contest(c["id"]) or c
    prev = int(c.get("winner") or 0)
    win = None if repick else (prev or None)
    if not win:
        win = db.pick_winner(c, exclude=prev if repick else 0)
    db.update_contest(c["id"], status="ended", winner=win or 0, reason=reason, ended_at=db.now_str())
    c = db.get_contest(c["id"])

    if c.get("post_mid"):
        try:
            await bot.edit_message_text(result_text(c), chat_id=c["post_chat"], message_id=c["post_mid"])
        except TelegramAPIError:
            pass
    await winner_post(bot, c)

    if win:
        if not repick or win != prev:
            db.add_points(win, "wins", db.get_int("pts_win"))
        try:
            await bot.send_message(win, t("c_you_win", name=e(c["title"]), prize=e(c["prize"])),
                                   reply_markup=main_kb(win))
        except TelegramAPIError:
            if c.get("owner"):
                try:
                    await bot.send_message(c["owner"], f"⚠️ G‘olibga xabar yuborib bo‘lmadi: {e(db.user_label(win))}")
                except TelegramAPIError:
                    pass
    return c


async def auto_stop(bot: Bot, c: dict, reason: str = "limit") -> dict:
    if not db.claim_finish(c["id"]):
        return db.get_contest(c["id"]) or c
    c = await finish_contest(bot, c, reason, already_claimed=True)
    msg = t("r_votes") if reason == "votes" else (t("card_full") if reason == "limit" else t("r_time"))
    if c.get("owner"):
        try:
            await bot.send_message(c["owner"], f"🛑 <b>{e(c['title'])}</b>\n\n{msg}\n\n{t('c_end_auto')}")
        except TelegramAPIError:
            pass
    return c
