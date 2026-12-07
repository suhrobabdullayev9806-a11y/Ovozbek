"""Bazani avtomatik saqlash va tiklash.

* Har N soatda (admin sozlaydi) `data/backups/` ga zaxira nusxa olinadi (oxirgi 14 tasi saqlanadi).
* Zaxira Telegram orqali bosh adminlarga fayl qilib yuboriladi — server o'chib/yo'qolib ketsa ham baza qoladi.
* Bot ishga tushganda baza fayli yo'q bo'lsa, oxirgi zaxiradan avtomatik tiklanadi.
* Bot ishga tushganda adminlarga holat hisoboti yuboriladi (foydalanuvchilar, konkurslar, battlelar soni).
"""
from __future__ import annotations

import asyncio
import glob
import logging
import os
import shutil
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import FSInputFile

import db
from config import cfg

log = logging.getLogger("backup")
KEEP = 14
TG_LIMIT = 49 * 1024 * 1024


def backup_dir() -> str:
    d = os.path.join(os.path.dirname(cfg.db_path) or ".", "backups")
    os.makedirs(d, exist_ok=True)
    return d


def list_backups() -> list[str]:
    return sorted(glob.glob(os.path.join(backup_dir(), "bot_*.db")), reverse=True)


def make_backup(tag: str = "auto") -> str:
    stamp = datetime.now(ZoneInfo(cfg.timezone)).strftime("%Y%m%d_%H%M%S")
    path = os.path.join(backup_dir(), f"bot_{stamp}_{tag}.db")
    db.backup_to(path)
    db.set_setting("last_backup", int(time.time()))
    for old in list_backups()[KEEP:]:
        try:
            os.remove(old)
        except OSError:
            pass
    return path


def auto_restore_if_missing() -> str | None:
    """Baza fayli yo'q (masalan, yangi serverga ko'chirilgan), lekin zaxira bor bo'lsa — tiklaydi.
    db.conn() dan OLDIN chaqiriladi."""
    if os.path.exists(cfg.db_path):
        return None
    for path in list_backups():
        if db.validate_db(path):
            os.makedirs(os.path.dirname(cfg.db_path) or ".", exist_ok=True)
            shutil.copyfile(path, cfg.db_path)
            log.warning("Baza zaxiradan tiklandi: %s", path)
            return path
    return None


def info() -> dict:
    last = int(db.get_setting("last_backup") or 0)
    size = os.path.getsize(cfg.db_path) if os.path.exists(cfg.db_path) else 0
    return {"size": size, "count": len(list_backups()), "last": last,
            "last_str": datetime.fromtimestamp(last, ZoneInfo(cfg.timezone)).strftime("%Y-%m-%d %H:%M") if last else "—"}


async def send_backup(bot: Bot, path: str, chat_ids: list[int], caption: str = "") -> int:
    if os.path.getsize(path) > TG_LIMIT:
        for cid in chat_ids:
            try:
                await bot.send_message(cid, "⚠️ Zaxira fayli 50 MB dan katta — Telegram orqali yuborib bo‘lmadi. "
                                            f"Serverdagi nusxa: <code>{path}</code>")
            except TelegramAPIError:
                pass
        return 0
    sent = 0
    s = db.stats()
    cap = caption or (f"💾 <b>Baza zaxirasi</b>\n👥 Foydalanuvchilar: <b>{s['users']}</b>\n"
                      f"🎉 Konkurs/battle: <b>{s['contests']}</b> • 🗳 Ovozlar: <b>{s['votes_total']}</b>")
    for cid in chat_ids:
        try:
            await bot.send_document(cid, FSInputFile(path, filename=os.path.basename(path)), caption=cap)
            sent += 1
        except TelegramAPIError as ex:
            log.warning("zaxira %s ga yuborilmadi: %s", cid, ex)
    return sent


def admin_targets() -> list[int]:
    return list(cfg.admin_ids)   # faqat bosh adminlar (baza maxfiy ma'lumot)


async def startup_report(bot: Bot, me, restored: str | None) -> None:
    """Bot ishga tushganda: baza qaysi bot uchun ekanini yozib qo'yadi va adminlarga holatni yuboradi."""
    prev = db.get_setting("bot_id")
    warn = ""
    if not prev:
        db.set_setting("bot_id", me.id)
    elif str(prev) != str(me.id):
        warn = ("\n\n⚠️ <b>Diqqat:</b> bu baza boshqa bot (token) uchun yaratilgan edi. "
                "Agar bu xato bo‘lsa, botni to‘xtatib, to‘g‘ri tokenni kiriting.")
    s, i = db.stats(), info()
    text = (f"🤖 <b>@{me.username} ishga tushdi</b>\n"
            f"{'♻️ Baza zaxiradan tiklandi.' if restored else '✅ Baza saqlangan holda yuklandi.'}\n\n"
            f"👥 Foydalanuvchilar: <b>{s['users']}</b>\n🎉 Konkurs/battle: <b>{s['contests']}</b> "
            f"(faol <b>{s['active']}</b>)\n🗳 Ovozlar: <b>{s['votes_total']}</b>\n"
            f"💾 Oxirgi zaxira: <b>{i['last_str']}</b>{warn}")
    for cid in admin_targets():
        try:
            await bot.send_message(cid, text)
        except TelegramAPIError:
            pass


async def worker(bot: Bot) -> None:
    """Muddat kelganda zaxira oladi va (yoqilgan bo'lsa) adminlarga yuboradi."""
    while True:
        try:
            hours = max(1, db.get_int("backup_hours"))
            if time.time() - int(db.get_setting("last_backup") or 0) >= hours * 3600:
                path = await asyncio.to_thread(make_backup, "auto")
                if db.get_flag("backup_send"):
                    await send_backup(bot, path, admin_targets())
                log.info("Zaxira olindi: %s", path)
        except Exception:
            log.exception("backup worker xatosi")
        await asyncio.sleep(60)
