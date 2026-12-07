"""SQLite ma'lumotlar bazasi qatlami.

PHP versiyadagi JSON fayllar o'rniga bitta SQLite fayl ishlatiladi:
tezroq, xavfsizroq (tranzaksiyalar) va ko'p foydalanuvchida buzilmaydi.
"""
from __future__ import annotations

import json
import os
import random
import sqlite3
import threading
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from config import cfg

_lock = threading.RLock()
_conn: sqlite3.Connection | None = None

DEFAULTS = {
    "enabled": "1",        # bot yoqilgan
    "forced_on": "1",      # majburiy obuna yoqilgan
    "forced": "[]",        # umumiy majburiy kanallar (JSON)
    "pts_create": "2",     # konkurs yaratganga ball
    "pts_join": "1",       # qatnashganga ball
    "pts_win": "5",        # g'olibga ball
    "max_forced": "10",    # konkursdagi maks majburiy kanal
    "min_part": "2",       # minimal ishtirokchi limiti
    "max_part": "200000",  # maksimal ishtirokchi limiti
    "ov_votes_on": "1",    # ovoz berish yoqilgan (admin vaqtincha to'xtata oladi)
    "ov_self_vote": "0",   # ishtirokchi o'ziga ovoz bera oladimi (0 = yo'q)
    "ov_confirm": "1",     # ovozdan oldin «X ga ovoz berasizmi?» tasdig'i
    "ov_captcha": "1",     # ovozdan oldin oddiy matematik savol
    "backup_send": "1",    # zaxirani adminlarga Telegram orqali yuborish
    "backup_hours": "12",  # zaxira oralig'i (soat)
    "last_backup": "0",    # oxirgi zaxira vaqti (unix)
    "bot_id": "",          # baza qaysi bot (token) uchun yaratilgani
    "ov_notify_owner": "0",  # har yangi ovozda battle egasiga xabar (default o‘chiq)
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, name TEXT, username TEXT DEFAULT '',
  joined TEXT, last_seen TEXT, banned INTEGER DEFAULT 0, blocked INTEGER DEFAULT 0,
  created INTEGER DEFAULT 0, joined_cnt INTEGER DEFAULT 0, wins INTEGER DEFAULT 0,
  points INTEGER DEFAULT 0, ref INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS week_points(
  user_id INTEGER, week TEXT, p INTEGER DEFAULT 0, PRIMARY KEY(user_id, week));
CREATE TABLE IF NOT EXISTS contests(
  id INTEGER PRIMARY KEY AUTOINCREMENT, owner INTEGER, owner_name TEXT, owner_link TEXT,
  chat_id INTEGER, chat TEXT, chat_type TEXT, mode TEXT, title TEXT, prize TEXT,
  forced TEXT DEFAULT '[]', max INTEGER, target_votes INTEGER DEFAULT 0,
  status TEXT DEFAULT 'active', created_at TEXT,
  post_chat INTEGER, post_mid INTEGER, winner INTEGER DEFAULT 0, reason TEXT DEFAULT '',
  ended_at TEXT DEFAULT '', end_ts INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS members(
  contest_id INTEGER, user_id INTEGER, at INTEGER, num INTEGER,
  PRIMARY KEY(contest_id, user_id));
CREATE TABLE IF NOT EXISTS votes(
  contest_id INTEGER, target_id INTEGER, voter_id INTEGER, at INTEGER,
  PRIMARY KEY(contest_id, voter_id));
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS referrals(
  contest_id INTEGER, target_id INTEGER, user_id INTEGER, at INTEGER,
  PRIMARY KEY(contest_id, user_id));
CREATE INDEX IF NOT EXISTS ix_ref_ct ON referrals(contest_id, target_id);
CREATE TABLE IF NOT EXISTS pending(user_id INTEGER PRIMARY KEY, payload TEXT, at INTEGER);
CREATE TABLE IF NOT EXISTS admins(user_id INTEGER PRIMARY KEY, added_by INTEGER, added_at TEXT);
CREATE TABLE IF NOT EXISTS logs(
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, actor INTEGER, action TEXT, detail TEXT);
CREATE INDEX IF NOT EXISTS ix_members_c ON members(contest_id);
CREATE INDEX IF NOT EXISTS ix_votes_ct ON votes(contest_id, target_id);
CREATE INDEX IF NOT EXISTS ix_contests_owner ON contests(owner);
CREATE INDEX IF NOT EXISTS ix_contests_status ON contests(status);
"""


def now_str() -> str:
    return datetime.now(ZoneInfo(cfg.timezone)).strftime("%Y-%m-%d %H:%M")


def week_key(ts: float | None = None) -> str:
    d = datetime.fromtimestamp(ts or time.time(), ZoneInfo(cfg.timezone))
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def week_range(week: str) -> tuple[str, str]:
    y, w = week.split("-W")
    a = datetime.fromisocalendar(int(y), int(w), 1)
    b = datetime.fromisocalendar(int(y), int(w), 7)
    return a.strftime("%Y-%m-%d"), b.strftime("%Y-%m-%d")


def conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        os.makedirs(os.path.dirname(cfg.db_path) or ".", exist_ok=True)
        _conn = sqlite3.connect(cfg.db_path, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA journal_mode=WAL")
        _conn.execute("PRAGMA foreign_keys=ON")
        _conn.executescript(SCHEMA)
        cols = {r[1] for r in _conn.execute("PRAGMA table_info(contests)").fetchall()}
        if "target_votes" not in cols:
            _conn.execute("ALTER TABLE contests ADD COLUMN target_votes INTEGER DEFAULT 0")
        vcols = {r[1] for r in _conn.execute("PRAGMA table_info(votes)").fetchall()}
        if "src" not in vcols:
            _conn.execute("ALTER TABLE votes ADD COLUMN src TEXT DEFAULT 'ch'")
        _conn.commit()
    return _conn


def q(sql: str, args: tuple = ()) -> list[dict]:
    with _lock:
        return [dict(r) for r in conn().execute(sql, args).fetchall()]


def q1(sql: str, args: tuple = ()) -> dict | None:
    r = q(sql, args)
    return r[0] if r else None


def x(sql: str, args: tuple = ()) -> sqlite3.Cursor:
    with _lock:
        cur = conn().execute(sql, args)
        conn().commit()
        return cur


def scalar(sql: str, args: tuple = (), default=0):
    r = q(sql, args)
    if not r:
        return default
    v = list(r[0].values())[0]
    return default if v is None else v


# ───────────── Sozlamalar ─────────────
def get_setting(key: str) -> str:
    r = q1("SELECT value FROM settings WHERE key=?", (key,))
    return r["value"] if r else DEFAULTS[key]


def set_setting(key: str, value) -> None:
    x("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
      (key, str(value)))


def get_int(key: str) -> int:
    try:
        return int(get_setting(key))
    except ValueError:
        return int(DEFAULTS[key])


def get_flag(key: str) -> bool:
    return get_setting(key) == "1"


def toggle_flag(key: str) -> bool:
    new = not get_flag(key)
    set_setting(key, "1" if new else "0")
    return new


def get_forced() -> list[str]:
    try:
        return list(json.loads(get_setting("forced")))
    except Exception:
        return []


def set_forced(lst: list[str]) -> None:
    set_setting("forced", json.dumps(lst))


# ───────────── Adminlar ─────────────
def is_super(uid: int) -> bool:
    return uid in cfg.admin_ids


def is_admin(uid: int) -> bool:
    return is_super(uid) or q1("SELECT 1 FROM admins WHERE user_id=?", (uid,)) is not None


def list_admins() -> list[dict]:
    return q("SELECT * FROM admins ORDER BY added_at")


def add_admin(uid: int, by: int) -> None:
    x("INSERT OR IGNORE INTO admins(user_id,added_by,added_at) VALUES(?,?,?)", (uid, by, now_str()))


def del_admin(uid: int) -> None:
    x("DELETE FROM admins WHERE user_id=?", (uid,))


def log(actor: int, action: str, detail: str = "") -> None:
    x("INSERT INTO logs(ts,actor,action,detail) VALUES(?,?,?,?)", (now_str(), actor, action, detail[:300]))


# ───────────── Foydalanuvchilar ─────────────
def upsert_user(u) -> dict:
    """aiogram User obyektidan foydalanuvchini yaratadi/yangilaydi."""
    name = (u.first_name or "") + (f" {u.last_name}" if u.last_name else "")
    name = name.strip() or "Foydalanuvchi"
    uname = u.username or ""
    row = q1("SELECT * FROM users WHERE id=?", (u.id,))
    if row is None:
        x("INSERT INTO users(id,name,username,joined,last_seen) VALUES(?,?,?,?,?)",
          (u.id, name, uname, now_str(), now_str()))
    else:
        x("UPDATE users SET name=?,username=?,last_seen=?,blocked=0 WHERE id=?",
          (name, uname, now_str(), u.id))
    return q1("SELECT * FROM users WHERE id=?", (u.id,))


def get_user(uid: int) -> dict:
    r = q1("SELECT * FROM users WHERE id=?", (uid,))
    return r or {"id": uid, "name": "Foydalanuvchi", "username": "", "banned": 0, "created": 0,
                 "joined_cnt": 0, "wins": 0, "points": 0, "joined": "—", "last_seen": "—", "blocked": 0}


def user_label(uid: int) -> str:
    u = get_user(uid)
    if u.get("username"):
        return "@" + u["username"]
    return u.get("name") or f"ID {uid}"


def user_link(uid: int) -> str:
    u = get_user(uid)
    return f"https://t.me/{u['username']}" if u.get("username") else f"tg://user?id={uid}"


def find_users(term: str, limit: int = 10) -> list[dict]:
    term = term.strip().lstrip("@")
    if term.isdigit():
        return q("SELECT * FROM users WHERE id=?", (int(term),))
    like = f"%{term}%"
    return q("SELECT * FROM users WHERE username LIKE ? OR name LIKE ? ORDER BY points DESC LIMIT ?",
             (like, like, limit))


def set_banned(uid: int, value: bool) -> None:
    x("UPDATE users SET banned=? WHERE id=?", (1 if value else 0, uid))


def set_blocked(uid: int, value: bool = True) -> None:
    x("UPDATE users SET blocked=? WHERE id=?", (1 if value else 0, uid))


def add_points(uid: int, kind: str, n: int) -> None:
    """kind: created | joined | wins"""
    col = {"created": "created", "joined": "joined_cnt", "wins": "wins"}[kind]
    x(f"UPDATE users SET {col}={col}+1, points=points+? WHERE id=?", (n, uid))
    x("INSERT INTO week_points(user_id,week,p) VALUES(?,?,?) "
      "ON CONFLICT(user_id,week) DO UPDATE SET p=p+excluded.p", (uid, week_key(), n))


def adjust_points(uid: int, n: int) -> None:
    """Admin tomonidan qo'lda ball qo'shish/ayirish."""
    x("UPDATE users SET points=MAX(0,points+?) WHERE id=?", (n, uid))
    x("INSERT INTO week_points(user_id,week,p) VALUES(?,?,?) "
      "ON CONFLICT(user_id,week) DO UPDATE SET p=MAX(0,p+excluded.p)", (uid, week_key(), n))


def weekly_top(week: str, limit: int = 10) -> list[dict]:
    return q("SELECT w.user_id AS id, w.p AS p FROM week_points w "
             "WHERE w.week=? AND w.p>0 ORDER BY w.p DESC LIMIT ?", (week, limit))


def week_place(uid: int, week: str) -> tuple[int, int]:
    """(ball, o'rin) — o'rin 0 bo'lsa reytingda yo'q."""
    r = q1("SELECT p FROM week_points WHERE user_id=? AND week=?", (uid, week))
    p = r["p"] if r else 0
    if p <= 0:
        return 0, 0
    place = scalar("SELECT COUNT(*) FROM week_points WHERE week=? AND p>?", (week, p)) + 1
    return p, place


def users_page(offset: int, limit: int) -> list[dict]:
    return q("SELECT * FROM users ORDER BY joined DESC, id DESC LIMIT ? OFFSET ?", (limit, offset))


def broadcast_targets() -> list[int]:
    return [r["id"] for r in q("SELECT id FROM users WHERE banned=0 AND blocked=0")]


# ───────────── Konkurslar ─────────────
def _decode(c: dict | None) -> dict | None:
    if c is None:
        return None
    c["forced"] = json.loads(c.get("forced") or "[]")
    c["count"] = scalar("SELECT COUNT(*) FROM members WHERE contest_id=?", (c["id"],))
    c["votes"] = total_votes(c["id"]) if c.get("mode") == "ovoz" else 0
    return c


def create_contest(**f) -> int:
    f["forced"] = json.dumps(f.get("forced", []))
    f.setdefault("created_at", now_str())
    cols = ",".join(f)
    ph = ",".join("?" * len(f))
    return x(f"INSERT INTO contests({cols}) VALUES({ph})", tuple(f.values())).lastrowid


def get_contest(cid: int) -> dict | None:
    return _decode(q1("SELECT * FROM contests WHERE id=?", (cid,)))


def update_contest(cid: int, **f) -> None:
    if "forced" in f:
        f["forced"] = json.dumps(f["forced"])
    sets = ",".join(f"{k}=?" for k in f)
    x(f"UPDATE contests SET {sets} WHERE id=?", (*f.values(), cid))


def delete_contest(cid: int) -> None:
    x("DELETE FROM votes WHERE contest_id=?", (cid,))
    x("DELETE FROM members WHERE contest_id=?", (cid,))
    x("DELETE FROM contests WHERE id=?", (cid,))


def claim_finish(cid: int) -> bool:
    """Faol konkursni atomik ravishda yakunlashga ajratadi (ikki marta yakunlanmasligi uchun)."""
    with _lock:
        cur = conn().execute("UPDATE contests SET status='ending' WHERE id=? AND status='active'", (cid,))
        conn().commit()
        return cur.rowcount > 0


def list_contests(owner: int | None = None, status: str | None = None,
                  limit: int = 8, offset: int = 0) -> list[dict]:
    where, args = [], []
    if owner is not None:
        where.append("owner=?"); args.append(owner)
    if status == "open":
        where.append("status='active'")
    elif status == "closed":
        where.append("status!='active'")
    w = ("WHERE " + " AND ".join(where)) if where else ""
    rows = q(f"SELECT * FROM contests {w} ORDER BY id DESC LIMIT ? OFFSET ?", (*args, limit, offset))
    return [_decode(r) for r in rows]


def count_contests(owner: int | None = None, status: str | None = None) -> int:
    where, args = [], []
    if owner is not None:
        where.append("owner=?"); args.append(owner)
    if status == "open":
        where.append("status='active'")
    elif status == "closed":
        where.append("status!='active'")
    w = ("WHERE " + " AND ".join(where)) if where else ""
    return scalar(f"SELECT COUNT(*) FROM contests {w}", tuple(args))


def expired_contests() -> list[dict]:
    rows = q("SELECT * FROM contests WHERE status='active' AND end_ts>0 AND end_ts<=?", (int(time.time()),))
    return [_decode(r) for r in rows]


# ───────────── Ishtirokchilar ─────────────
def add_member(cid: int, uid: int) -> bool:
    cur = x("INSERT OR IGNORE INTO members(contest_id,user_id,at) VALUES(?,?,?)", (cid, uid, int(time.time())))
    return cur.rowcount > 0


def get_member(cid: int, uid: int) -> dict | None:
    return q1("SELECT * FROM members WHERE contest_id=? AND user_id=?", (cid, uid))


def set_member_num(cid: int, uid: int, num: int) -> None:
    x("UPDATE members SET num=? WHERE contest_id=? AND user_id=?", (num, cid, uid))


def list_members(cid: int) -> list[dict]:
    return q("SELECT * FROM members WHERE contest_id=? ORDER BY at", (cid,))


# ───────────── Kutilayotgan havola (obunadan keyin davom ettirish) ─────────────
def set_pending(uid: int, payload: str) -> None:
    x("INSERT INTO pending(user_id,payload,at) VALUES(?,?,?) "
      "ON CONFLICT(user_id) DO UPDATE SET payload=excluded.payload, at=excluded.at",
      (uid, payload, int(time.time())))


def get_pending(uid: int, ttl: int = 86400) -> str:
    """Kutilayotgan /start payload (24 soatdan eskirsa bo'sh)."""
    r = q1("SELECT payload, at FROM pending WHERE user_id=?", (uid,))
    if not r or int(time.time()) - int(r["at"] or 0) > ttl:
        return ""
    return r["payload"] or ""


def pop_pending(uid: int) -> str:
    p = get_pending(uid)
    x("DELETE FROM pending WHERE user_id=?", (uid,))
    return p


# ───────────── Ovoz battle ovozlari ─────────────
def get_vote(cid: int, voter_id: int) -> dict | None:
    return q1("SELECT * FROM votes WHERE contest_id=? AND voter_id=?", (cid, voter_id))


def remove_vote(cid: int, voter_id: int) -> bool:
    return x("DELETE FROM votes WHERE contest_id=? AND voter_id=?", (cid, voter_id)).rowcount > 0


def remove_participant(cid: int, uid: int) -> int:
    """Ishtirokchini chetlatadi va unga berilgan ovozlarni o'chiradi. Qaytaradi: o'chirilgan ovozlar soni."""
    n = x("DELETE FROM votes WHERE contest_id=? AND target_id=?", (cid, uid)).rowcount
    x("DELETE FROM members WHERE contest_id=? AND user_id=?", (cid, uid))
    return n


def list_votes(cid: int) -> list[dict]:
    return q("SELECT target_id, voter_id, at FROM votes WHERE contest_id=? ORDER BY at, rowid", (cid,))


def votes_timeline(cid: int, hours: int = 12) -> list[tuple[str, int]]:
    """Oxirgi N soat uchun soatlik ovozlar [(soat, son)], eskisidan yangisiga."""
    now = int(time.time())
    start = now - hours * 3600
    buckets = [0] * hours
    for r in q("SELECT at FROM votes WHERE contest_id=? AND at>=?", (cid, start)):
        idx = min(hours - 1, max(0, (int(r["at"]) - start) // 3600))
        buckets[idx] += 1
    tz = ZoneInfo(cfg.timezone)
    return [(datetime.fromtimestamp(start + (i + 1) * 3600, tz).strftime("%H:00"), n) for i, n in enumerate(buckets)]


# ───────────── Referal ─────────────
def add_referral(cid: int, target_id: int, uid: int) -> bool:
    """Shaxsiy havola orqali kelgan foydalanuvchini yozadi (har bir battle uchun bir marta)."""
    if uid == target_id:
        return False
    return x("INSERT OR IGNORE INTO referrals(contest_id,target_id,user_id,at) VALUES(?,?,?,?)",
             (cid, target_id, uid, int(time.time()))).rowcount > 0


def referral_counts(cid: int) -> dict[int, int]:
    rows = q("SELECT target_id, COUNT(*) AS n FROM referrals WHERE contest_id=? GROUP BY target_id", (cid,))
    return {int(r["target_id"]): int(r["n"]) for r in rows}


def votes_by_src(cid: int, target_id: int | None = None) -> dict[str, int]:
    sql, args = "SELECT src, COUNT(*) AS n FROM votes WHERE contest_id=?", [cid]
    if target_id is not None:
        sql += " AND target_id=?"; args.append(target_id)
    out = {"ch": 0, "ref": 0}
    for r in q(sql + " GROUP BY src", tuple(args)):
        out[r["src"] or "ch"] = int(r["n"])
    return out


# ───────────── Zaxira / tiklash ─────────────
def backup_to(path: str) -> None:
    with _lock:
        conn().commit()
        dst = sqlite3.connect(path)
        try:
            conn().backup(dst)
        finally:
            dst.close()


def validate_db(path: str) -> bool:
    try:
        c = sqlite3.connect(path)
        try:
            names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            ok = c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        finally:
            c.close()
        return ok and {"users", "contests", "members", "votes"} <= names
    except sqlite3.Error:
        return False


def restore_from(path: str) -> None:
    import shutil
    global _conn
    with _lock:
        if _conn is not None:
            _conn.commit()
            _conn.close()
            _conn = None
        for suf in ("-wal", "-shm"):
            try:
                os.remove(cfg.db_path + suf)
            except OSError:
                pass
        shutil.copyfile(path, cfg.db_path)
        conn()


def user_votes_given(uid: int) -> int:
    return int(scalar("SELECT COUNT(*) FROM votes WHERE voter_id=?", (uid,)))


def ovoz_contests(limit: int = 8, offset: int = 0, status: str | None = None) -> list[dict]:
    w = "mode='ovoz'" + (" AND status='active'" if status == "open" else (" AND status!='active'" if status == "closed" else ""))
    return [_decode(r) for r in q(f"SELECT * FROM contests WHERE {w} ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset))]


def count_ovoz_contests(status: str | None = None) -> int:
    w = "mode='ovoz'" + (" AND status='active'" if status == "open" else (" AND status!='active'" if status == "closed" else ""))
    return int(scalar(f"SELECT COUNT(*) FROM contests WHERE {w}"))


def add_vote(cid: int, target_id: int, voter_id: int, src: str = "ch") -> tuple[bool, int | None]:
    """Ovoz qo'shadi. Qaytaradi: (qo'shildimi, oldin_kim_uchun_ovoz_bergan)."""
    with _lock:
        old = conn().execute("SELECT target_id FROM votes WHERE contest_id=? AND voter_id=?", (cid, voter_id)).fetchone()
        if old is not None:
            return False, int(old["target_id"])
        conn().execute("INSERT INTO votes(contest_id,target_id,voter_id,at,src) VALUES(?,?,?,?,?)",
                       (cid, target_id, voter_id, int(time.time()), src))
        conn().commit()
        return True, None


def vote_counts(cid: int) -> dict[int, int]:
    rows = q("SELECT target_id, COUNT(*) AS n FROM votes WHERE contest_id=? GROUP BY target_id", (cid,))
    return {int(r["target_id"]): int(r["n"]) for r in rows}


def total_votes(cid: int) -> int:
    return int(scalar("SELECT COUNT(*) FROM votes WHERE contest_id=?", (cid,)))


def target_vote_count(cid: int, target_id: int) -> int:
    return int(scalar("SELECT COUNT(*) FROM votes WHERE contest_id=? AND target_id=?", (cid, target_id)))


def list_ovoz_participants(cid: int) -> list[dict]:
    """Ishtirokchilar ro'yxati ovozlar soni bilan (qo'shilish tartibida)."""
    counts = vote_counts(cid)
    ms = list_members(cid)
    for m in ms:
        m["votes"] = counts.get(int(m["user_id"]), 0)
    return ms


def voters_by_target(cid: int) -> dict[int, list[int]]:
    rows = q("SELECT target_id, voter_id FROM votes WHERE contest_id=? ORDER BY at, rowid", (cid,))
    out: dict[int, list[int]] = {}
    for r in rows:
        out.setdefault(int(r["target_id"]), []).append(int(r["voter_id"]))
    return out


def pick_winner(c: dict, exclude: int = 0) -> int | None:
    ms = [m for m in list_members(c["id"]) if m["user_id"] != exclude]
    if c["mode"] == "ball":
        ms = [m for m in ms if m["num"] is not None]
        if not ms:
            return None
        return max(ms, key=lambda m: (m["num"], -m["at"]))["user_id"]
    if c["mode"] == "ovoz":
        counts = vote_counts(c["id"])
        ms = [m for m in ms if counts.get(int(m["user_id"]), 0) > 0]
        if not ms:
            return None
        return max(ms, key=lambda m: (counts.get(int(m["user_id"]), 0), -m["at"]))["user_id"]
    return random.SystemRandom().choice(ms)["user_id"] if ms else None


# ───────────── Statistika ─────────────
def stats() -> dict:
    now = time.time()
    day = datetime.fromtimestamp(now - 86400, ZoneInfo(cfg.timezone)).strftime("%Y-%m-%d %H:%M")
    wk = datetime.fromtimestamp(now - 7 * 86400, ZoneInfo(cfg.timezone)).strftime("%Y-%m-%d %H:%M")
    mo = datetime.fromtimestamp(now - 30 * 86400, ZoneInfo(cfg.timezone)).strftime("%Y-%m-%d %H:%M")
    return {
        "users": scalar("SELECT COUNT(*) FROM users"),
        "new24": scalar("SELECT COUNT(*) FROM users WHERE joined>=?", (day,)),
        "new7": scalar("SELECT COUNT(*) FROM users WHERE joined>=?", (wk,)),
        "new30": scalar("SELECT COUNT(*) FROM users WHERE joined>=?", (mo,)),
        "act24": scalar("SELECT COUNT(*) FROM users WHERE last_seen>=?", (day,)),
        "banned": scalar("SELECT COUNT(*) FROM users WHERE banned=1"),
        "blocked": scalar("SELECT COUNT(*) FROM users WHERE blocked=1"),
        "contests": scalar("SELECT COUNT(*) FROM contests"),
        "active": scalar("SELECT COUNT(*) FROM contests WHERE status='active'"),
        "ended": scalar("SELECT COUNT(*) FROM contests WHERE status='ended' OR status='full'"),
        "members": scalar("SELECT COUNT(*) FROM members"),
        "ball": scalar("SELECT COUNT(*) FROM contests WHERE mode='ball'"),
        "ovoz": scalar("SELECT COUNT(*) FROM contests WHERE mode='ovoz'"),
        "group": scalar("SELECT COUNT(*) FROM contests WHERE chat_type='group'"),
        "votes_total": scalar("SELECT COUNT(*) FROM votes"),
        "votes24": scalar("SELECT COUNT(*) FROM votes WHERE at>=?", (int(now - 86400),)),
        "voters": scalar("SELECT COUNT(DISTINCT voter_id) FROM votes"),
        "refs": scalar("SELECT COUNT(*) FROM referrals"),
        "top": q("SELECT id,name,username,created,joined_cnt,wins,points FROM users "
                 "ORDER BY points DESC LIMIT 5"),
        "top_creators": q("SELECT owner AS id, COUNT(*) AS n FROM contests GROUP BY owner "
                          "ORDER BY n DESC LIMIT 3"),
    }
