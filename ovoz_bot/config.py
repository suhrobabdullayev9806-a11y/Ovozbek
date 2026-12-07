"""Sozlamalar — faqat .env dan o'qiladi."""
import json
import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def _ids(raw: str) -> list[int]:
    return [int(x) for x in raw.replace(";", ",").split(",") if x.strip().lstrip("-").isdigit()]


@dataclass
class Config:
    token: str = os.getenv("BOT_TOKEN", "9251677286:AAG5INdaEaZhIb4PUQjaTya7Ff5u4PaWhFs")
    admin_ids: list[int] = field(default_factory=lambda: _ids(os.getenv("ADMIN_IDS", "6816038229")))
    admin_username: str = os.getenv("ADMIN_USERNAME", "FEMA_ORG").lstrip("@")
    timezone: str = os.getenv("TIMEZONE", "Asia/Tashkent")
    db_path: str = os.getenv("DB_PATH", "data/bot.db")
    effect_id: str = os.getenv("EFFECT_ID", "5046509860389126442")
    custom_emoji: dict = field(default_factory=lambda: json.loads(os.getenv("CUSTOM_EMOJI", "{}") or "{}"))


cfg = Config()
