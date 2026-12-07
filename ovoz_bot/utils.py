"""Umumiy yordamchilar: xabarni ko'rsatish, kanal username'larini tahlil qilish."""
from __future__ import annotations

import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

import db
from keyboards import kb
from texts import t


async def show(ev: Message | CallbackQuery, text: str, rows=None, effect: bool = False):
    """Callback bo'lsa xabarni tahrirlaydi, bo'lmasa yangi xabar yuboradi."""
    markup = rows if isinstance(rows, InlineKeyboardMarkup) else (kb(rows) if rows else None)
    if isinstance(ev, CallbackQuery):
        msg = ev.message
        if isinstance(msg, Message):
            try:
                await msg.edit_text(text, reply_markup=markup)
                return
            except TelegramBadRequest as ex:
                if "not modified" in str(ex):
                    return
            except TelegramAPIError:
                pass
            await msg.answer(text, reply_markup=markup)
            return
        await ev.bot.send_message(ev.from_user.id, text, reply_markup=markup)
        return
    await ev.answer(text, reply_markup=markup)


def normalize_channel(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    m = re.search(r"t\.me/([A-Za-z0-9_]{4,32})", s)
    if m:
        return m.group(1)
    s = re.sub(r"^https?://", "", s, flags=re.I)
    s = re.sub(r"^www\.", "", s, flags=re.I).lstrip("@")
    s = s.split("/")[0].strip()
    return s if re.fullmatch(r"[A-Za-z0-9_]{4,32}", s) else ""


def parse_channels(text: str) -> list[str]:
    out: list[str] = []
    for p in re.split(r"[\s,;]+", text.strip()):
        c = normalize_channel(p)
        if c and c not in out:
            out.append(c)
    return out


def parse_range(text: str):
    nums = re.findall(r"-?\d+", re.sub(r"(?<=\d)\s*-\s*(?=\d)", " ", text))
    if len(nums) != 2:
        return None
    a, b = int(nums[0]), int(nums[1])
    if b < a:
        a, b = b, a
    return None if b - a > 10_000_000 else (a, b)


def pages_of(total: int, per: int) -> int:
    return max(1, -(-total // per))


def _extract_time_tokens(text: str, tz_name: str) -> tuple[int, str]:
    """Matndan tugash vaqtini (unix ts) ajratib oladi. Qaytaradi: (end_ts, qolgan_matn)."""
    tz = ZoneInfo(tz_name)
    now_dt = datetime.now(tz)
    now_ts = int(now_dt.timestamp())
    end_ts = 0
    rest = text

    # 1) To'liq sana + vaqt: YYYY-MM-DD HH:MM yoki DD.MM.YYYY HH:MM
    m = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\s+(\d{1,2}):(\d{2})\b", rest)
    if m:
        try:
            dt = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)), tzinfo=tz)
            ts = int(dt.timestamp())
            if ts > now_ts:
                end_ts = ts
                rest = (rest[:m.start()] + " " + rest[m.end():]).strip()
                return end_ts, rest
        except ValueError:
            pass

    m = re.search(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\s+(\d{1,2}):(\d{2})\b", rest)
    if m:
        try:
            dt = datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)), int(m.group(4)), int(m.group(5)), tzinfo=tz)
            ts = int(dt.timestamp())
            if ts > now_ts:
                end_ts = ts
                rest = (rest[:m.start()] + " " + rest[m.end():]).strip()
                return end_ts, rest
        except ValueError:
            pass

    # 2) DD.MM HH:MM
    m = re.search(r"\b(\d{1,2})\.(\d{1,2})\s+(\d{1,2}):(\d{2})\b", rest)
    if m:
        try:
            dt = datetime(now_dt.year, int(m.group(2)), int(m.group(1)), int(m.group(3)), int(m.group(4)), tzinfo=tz)
            ts = int(dt.timestamp())
            if ts > now_ts:
                end_ts = ts
                rest = (rest[:m.start()] + " " + rest[m.end():]).strip()
                return end_ts, rest
        except ValueError:
            pass

    # 3) Faqat HH:MM
    m = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", rest)
    if m:
        dt = now_dt.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
        if dt.timestamp() <= now_ts:
            dt = dt + timedelta(days=1)
        end_ts = int(dt.timestamp())
        rest = (rest[:m.start()] + " " + rest[m.end():]).strip()
        return end_ts, rest

    # 4) Nisbiy muddat: kun / soat / daqiqa
    total_sec = 0
    for pat, mult in (
        (r"\b(\d{1,3})\s*(?:kun|d)\b", 86400),
        (r"\b(\d{1,4})\s*(?:soat|soatdan|h)\b|\b(\d{1,4})s\b", 3600),
        (r"\b(\d{1,5})\s*(?:daqiqa|daq|minut|min|m)\b", 60),
    ):
        for mm in re.finditer(pat, rest, re.I):
            val = next((g for g in mm.groups() if g is not None), "0")
            total_sec += int(val) * mult
        rest = re.sub(pat, " ", rest, flags=re.I)

    if 0 < total_sec <= 720 * 3600:
        end_ts = int(time.time()) + total_sec
    return end_ts, re.sub(r"\s+", " ", rest).strip()


def parse_ovoz_condition(text: str, tz_name: str, mode: str = "auto") -> tuple[int, int] | None:
    """Ovoz battle tugash shartini tahlil qiladi -> (target_votes, end_ts) yoki None."""
    s = (text or "").strip()
    if not s:
        return None
    if mode == "votes":
        m = re.fullmatch(r"(\d{1,7})(?:\s*(?:ta\s*)?(?:ovoz|ta))?", s, re.I)
        if not m:
            return None
        v = int(m.group(1))
        return (v, 0) if 1 <= v <= 1_000_000 else None
    if mode == "time":
        if s.isdigit():
            h = int(s)
            if h == 0:
                return (0, 0)
            return (0, int(time.time()) + h * 3600) if 1 <= h <= 720 else None
        end_ts, rest = _extract_time_tokens(s, tz_name)
        return (0, end_ts) if end_ts > 0 and not rest else None

    # auto / both
    end_ts, rest = _extract_time_tokens(s, tz_name)
    votes = 0
    m_v = re.search(r"\b(\d{1,7})\s*(?:ta\s*)?ovoz\b|\b(\d{1,7})\s*ta\b", rest, re.I)
    if m_v:
        votes = int(next(g for g in m_v.groups() if g is not None))
        rest = (rest[:m_v.start()] + " " + rest[m_v.end():]).strip()
    elif rest.isdigit():
        votes = int(rest)
        rest = ""
    rest = re.sub(r"^[\s,;|+]+|[\s,;|+]+$", "", rest)
    if votes > 1_000_000 or (votes == 0 and end_ts == 0) or rest:
        return None
    if mode == "both" and (votes == 0 or end_ts == 0):
        return None
    return (votes, end_ts)


def parse_battle_hashtag(text: str, tz_name: str) -> dict | None:
    """Kanal postida #battle / #Battle / #Batil borligini tekshirib, parametrlarni ajratadi."""
    raw = (text or "").strip()
    if not raw or not re.search(r"(?:^|\s)#(?:battle|batil)\b", raw, re.I):
        return None
    cleaned = re.sub(r"(?:^|\s)#(?:battle|batil)\b", " ", raw, flags=re.I)
    end_ts, rest = _extract_time_tokens(cleaned, tz_name)
    target_votes = 0
    m_v = re.search(r"\b(\d{1,7})\s*(?:ta\s*)?ovoz\b|\b(\d{1,7})\s*ta\b", rest, re.I)
    if m_v:
        target_votes = int(next(g for g in m_v.groups() if g is not None))
        rest = (rest[:m_v.start()] + " " + rest[m_v.end():]).strip()
    else:
        # Agar faqat bitta son alohida turgan bo'lsa (masalan: "#battle 20")
        m_n = re.fullmatch(r"[\s|,\-]*(\d{1,7})[\s|,\-]*", rest)
        if m_n:
            target_votes = int(m_n.group(1))
            rest = ""
    if not (0 <= target_votes <= 1_000_000):
        target_votes = 0
    title = re.sub(r"[\s|]+", " ", rest).strip(" ,;|-")[:64] or "Ovoz Battle"
    return {"title": title, "target_votes": target_votes, "end_ts": end_ts}
