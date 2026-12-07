"""Tugmalar (klaviaturalar) va yordamchi funksiyalar."""
from __future__ import annotations

import html

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import channels as _ch
import db
from config import cfg
from texts import t

STYLES = {"danger", "success", "primary"}


def e(s) -> str:
    return html.escape(str(s), quote=True)


def num(n) -> str:
    return f"{int(n):,}".replace(",", " ")


def cut(s: str, n: int = 24) -> str:
    s = (s or "").strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def emoji_id(key: str) -> str:
    key = (key or "").split(":")[0]
    v = str(cfg.custom_emoji.get(key, "")).strip()
    return v if v.isdigit() else ""


def btn(text: str, data: str, style: str | None = None, ce: str | None = None) -> InlineKeyboardButton:
    kw = {}
    if style in STYLES:
        kw["style"] = style
    eid = emoji_id(ce or data)
    if eid:
        kw["icon_custom_emoji_id"] = eid
    return InlineKeyboardButton(text=text, callback_data=data, **kw)


def urlbtn(text: str, url: str, style: str | None = None) -> InlineKeyboardButton:
    kw = {"style": style} if style in STYLES else {}
    return InlineKeyboardButton(text=text, url=url, **kw)


def kb(rows: list[list[InlineKeyboardButton]]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_row(data: str = "main") -> list[InlineKeyboardButton]:
    return [btn(t("back"), data, "primary", ce="back")]


def cancel_kb() -> InlineKeyboardMarkup:
    return kb([[btn(t("cancel"), "cancel", "danger")]])


def admin_link() -> str:
    if cfg.admin_username:
        return f"https://t.me/{cfg.admin_username}"
    return f"tg://user?id={cfg.admin_ids[0]}" if cfg.admin_ids else "https://t.me/"


# ───────────── Foydalanuvchi menyulari ─────────────
def main_rows(uid: int) -> list[list[InlineKeyboardButton]]:
    rows = [
        [btn(t("btn_create"), "create", "success"), btn(t("btn_rate"), "rate", "primary")],
        [btn(t("btn_mine"), "mine", "primary"), btn(t("btn_random"), "rnd", "primary")],
        [btn(t("btn_ovoz"), "ovcreate", "success"), btn(t("btn_battle"), "bmenu", "primary")],
        [btn(t("btn_help"), "help", "primary")],
    ]
    if db.is_admin(uid):
        rows.append([btn(t("btn_admin"), "a:menu", "primary", ce="admin")])
    return rows


def main_kb(uid: int) -> InlineKeyboardMarkup:
    return kb(main_rows(uid))


def sub_rows(channels: list[str]) -> list[list[InlineKeyboardButton]]:
    rows = [[urlbtn(f"{_ch.label(ch)} — {t('forced_join')}", _ch.url(ch), "success")] for ch in channels]
    rows.append([btn(t("forced_check"), "fcheck", "success")])
    return rows


def rnd_kb() -> InlineKeyboardMarkup:
    return kb([[btn(t("rnd_again"), "rnd_go", "success"), btn(t("rnd_set"), "rnd_set", "primary")], back_row()])


def pager(prefix: str, page: int, pages: int) -> list[InlineKeyboardButton]:
    """Sahifalash qatori. prefix: 'a:users' -> 'a:users:3'"""
    nav = []
    if page > 0:
        nav.append(btn("◀️", f"{prefix}:{page - 1}", "primary"))
    nav.append(btn(f"{page + 1}/{pages}", "noop"))
    if page < pages - 1:
        nav.append(btn("▶️", f"{prefix}:{page + 1}", "primary"))
    return nav
