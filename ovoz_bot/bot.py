"""OVOZ BATL BOT (Python / aiogram 3) — ishga tushirish fayli.

Ishga tushirish:   python bot.py
"""
import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

import backup
import db
import services as sv
import state
from config import cfg
from handlers import admin, contests, fallback, user

log = logging.getLogger("bot")


async def expiry_worker(bot: Bot) -> None:
    """Vaqti tugagan konkurslarni har 10 soniyada tekshirib, yakunlaydi."""
    while True:
        try:
            for c in db.expired_contests():
                log.info("Konkurs #%s vaqti tugadi", c["id"])
                await sv.auto_stop(bot, c, "time")
        except Exception:
            log.exception("expiry_worker xatosi")
        await asyncio.sleep(10)


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    gate = user.Gate()
    dp.message.outer_middleware(gate)
    dp.callback_query.outer_middleware(gate)
    dp.include_routers(user.router, contests.router, admin.router, fallback.router)
    return dp


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not cfg.token or "PASTE" in cfg.token:
        sys.exit("❌ .env faylida BOT_TOKEN ni kiriting (.env.example dan nusxa oling).")
    if not cfg.admin_ids:
        sys.exit("❌ .env faylida ADMIN_IDS ni kiriting.")
    restored = backup.auto_restore_if_missing()   # baza yo'q bo'lsa zaxiradan tiklaydi
    db.conn()
    bot = Bot(cfg.token, default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True))
    me = await bot.get_me()
    state.bot_username = me.username or ""
    await bot.delete_webhook(drop_pending_updates=False)
    await bot.set_my_commands([BotCommand(command="start", description="Asosiy menyu"),
                               BotCommand(command="cancel", description="Bekor qilish"),
                               BotCommand(command="admin", description="Admin panel")])
    log.info("🤖 @%s ishga tushdi", state.bot_username)
    await backup.startup_report(bot, me, restored)
    worker = asyncio.create_task(expiry_worker(bot))
    bk_worker = asyncio.create_task(backup.worker(bot))
    dp = build_dispatcher()
    try:
        await dp.start_polling(bot, allowed_updates=["message", "callback_query", "channel_post"])
    finally:
        worker.cancel()
        bk_worker.cancel()
        try:
            backup.make_backup("exit")   # to'xtashda oxirgi holatni saqlab qo'yamiz
        except Exception:
            log.exception("chiqishdagi zaxira olinmadi")
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
