"""Majburiy obuna kanallari: ochiq (@username) va yopiq (invite havola) kanallar.

Saqlash formati (bitta satr):
  ochiq : "kanal_username"
  yopiq : "-1001234567890|https://t.me/+AbCdEf|Kanal nomi"
"""
from __future__ import annotations

import re

INVITE_RE = re.compile(r"https?://t\.me/(?:\+|joinchat/)[A-Za-z0-9_\-]+", re.I)
ID_RE = re.compile(r"(?<![\d])-100\d{5,}")


def is_private(ch: str) -> bool:
    return ch.startswith("-100") and "|" in ch


def make_private(chat_id: int, url: str, title: str = "") -> str:
    return f"{chat_id}|{url}|{(title or 'Yopiq kanal').replace('|', ' ')[:40]}"


def chat(ch: str):
    """get_chat_member / get_chat uchun manzil."""
    return int(ch.split("|")[0]) if is_private(ch) else "@" + ch


def url(ch: str) -> str:
    return ch.split("|")[1] if is_private(ch) else f"https://t.me/{ch}"


def label(ch: str) -> str:
    return "🔒 " + ch.split("|", 2)[2] if is_private(ch) else "@" + ch


def find_private(text: str) -> tuple[int, str] | None:
    """Matndan (kanal ID, invite havola) juftligini topadi."""
    i, u = ID_RE.search(text or ""), INVITE_RE.search(text or "")
    return (int(i.group()), u.group()) if i and u else None


def strip_private(text: str) -> str:
    """Yopiq kanal qismini olib tashlaydi (qolgani ochiq @username lar tahlili uchun)."""
    return INVITE_RE.sub(" ", ID_RE.sub(" ", text or ""))
