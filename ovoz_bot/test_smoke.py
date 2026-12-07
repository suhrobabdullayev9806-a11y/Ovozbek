"""Soxta Telegram sessiyasi bilan to'liq oqim testi (tarmoq kerak emas).  python test_smoke.py"""
import asyncio, os, sys, tempfile, time, datetime

os.environ.update(BOT_TOKEN="1:test", ADMIN_IDS="555000", DB_PATH=tempfile.mktemp(suffix=".db"))
sys.path.insert(0, os.path.dirname(__file__))

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.types import (CallbackQuery, Chat, ChatMemberAdministrator, ChatMemberLeft, ChatMemberMember, Message,
                           MessageId, Update, User)

import db, state, services as sv
from bot import build_dispatcher

NOW = datetime.datetime.now()
BOT_USER = User(id=1, is_bot=True, first_name="B", username="ovoz_test_bot")


class Fake(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls, self.mid = [], 1000
        self.left: set[int] = set()   # kanaldan chiqib ketgan (obuna bo'lmagan) foydalanuvchilar

    async def close(self): ...
    async def stream_content(self, *a, **k):
        yield b""

    async def make_request(self, bot, method, timeout=None):
        n = type(method).__name__
        self.calls.append((n, method))
        if n in ("SendMessage", "SendDocument", "EditMessageText"):
            self.mid += 1
            cid = getattr(method, "chat_id", 0) or 0
            return Message(message_id=getattr(method, "message_id", None) or self.mid, date=NOW,
                           chat=Chat(id=cid if isinstance(cid, int) else 777, type="private"))
        if n == "CopyMessage":
            return MessageId(message_id=1)
        if n == "GetChat":
            return Chat(id=-100500, type="channel", username="testchan", title="Test Channel")
        if n == "GetChatAdministrators":
            return [ChatMemberAdministrator(user=U(100, "Owner"), can_be_edited=False, is_anonymous=False,
                    can_manage_chat=True, can_delete_messages=True, can_manage_video_chats=True,
                    can_restrict_members=True, can_promote_members=True, can_change_info=True, can_invite_users=True,
                    can_post_stories=True, can_edit_stories=True, can_delete_stories=True, can_send_welcome_messages=True)]
        if n == "GetChatMember":
            uid = method.user_id
            if uid in self.left:
                return ChatMemberLeft(user=User(id=uid, is_bot=False, first_name="x"))
            if True:
                return ChatMemberAdministrator(user=User(id=uid, is_bot=False, first_name="x"), can_be_edited=False,
                    is_anonymous=False, can_manage_chat=True, can_delete_messages=True, can_manage_video_chats=True,
                    can_restrict_members=True, can_promote_members=True, can_change_info=True, can_invite_users=True,
                    can_post_stories=True, can_edit_stories=True, can_delete_stories=True, can_send_welcome_messages=True)
            return ChatMemberMember(user=User(id=uid, is_bot=False, first_name="x"))
        if n == "GetMe":
            return BOT_USER
        return True


fake = Fake()
bot = Bot("1:test", session=fake, default=DefaultBotProperties(parse_mode="HTML"))
dp = build_dispatcher()
state.bot_username = "ovoz_test_bot"
uid_ctr = [0]


def U(uid, name="User"):
    return User(id=uid, is_bot=False, first_name=name, username=f"u{uid}")


async def say(uid, text, chat_type="private", chat_id=None):
    uid_ctr[0] += 1
    m = Message(message_id=uid_ctr[0], date=NOW, chat=Chat(id=chat_id or uid, type=chat_type), from_user=U(uid), text=text)
    await dp.feed_update(bot, Update(update_id=uid_ctr[0], message=m))


async def press(uid, data, chat_type="private", chat_id=None):
    uid_ctr[0] += 1
    m = Message(message_id=50, date=NOW, chat=Chat(id=chat_id or uid, type=chat_type), from_user=BOT_USER, text="x")
    cq = CallbackQuery(id=str(uid_ctr[0]), from_user=U(uid), chat_instance="c", data=data, message=m)
    await dp.feed_update(bot, Update(update_id=uid_ctr[0], callback_query=cq))


async def ch_post(text, chat_id=-100500, username="testchan"):
    uid_ctr[0] += 1
    m = Message(message_id=uid_ctr[0], date=NOW, chat=Chat(id=chat_id, type="channel", username=username, title="Test"),
                text=text)
    await dp.feed_update(bot, Update(update_id=uid_ctr[0], channel_post=m))


def sent(since):  # oxirgi chaqiruvlar matni
    return [getattr(c, "text", "") or "" for n, c in fake.calls[since:] if n in ("SendMessage", "EditMessageText")]


def markups(since):
    return [getattr(c, "reply_markup", None) for n, c in fake.calls[since:] if n in ("SendMessage", "EditMessageText")]


async def main():
    ok = lambda cond, msg: print(("✅" if cond else "❌"), msg) or (cond or sys.exit(1))

    # 1) /start
    i = len(fake.calls); await say(100, "/start")
    ok(any("OVOZ BATL BOT" in s for s in sent(i)), "/start asosiy menyu")
    ok(db.q1("SELECT 1 FROM users WHERE id=100"), "foydalanuvchi bazaga yozildi")

    # 2) Konkurs wizardi
    await press(100, "create"); await say(100, "@testchan"); await say(100, "GIFT KONKURS"); await say(100, "15 PRO MAX")
    await press(100, "fpnext"); await say(100, "3"); await say(100, "0")
    i = len(fake.calls); await press(100, "gok")
    c = db.get_contest(1)
    ok(c and c["status"] == "active" and c["max"] == 3, "konkurs yaratildi")
    ok(c["post_mid"] is not None, "e'lon kanalga yuborildi")
    ok(db.get_user(100)["points"] == 2, "yaratganga +2 ball")

    # 3) Ishtirok -> limit -> avtomatik g'olib
    for u in (201, 202):
        await say(u, "/start join_1")
    ok(db.get_contest(1)["count"] == 2 and db.get_contest(1)["status"] == "active", "2 ishtirokchi, hali faol")
    await say(201, "/start join_1")
    ok(db.get_contest(1)["count"] == 2, "takroriy qatnashish rad etildi")
    await say(203, "/start join_1")
    c = db.get_contest(1)
    ok(c["status"] == "ended" and c["winner"] in (201, 202, 203) and c["reason"] == "limit", f"limit to'ldi -> g'olib {c['winner']}")
    ok(db.get_user(c["winner"])["wins"] == 1, "g'olibga ball berildi")

    # 4) Ballik battle (kanal): ball yuborish
    await press(100, "bcreate"); await say(100, "@testchan"); await say(100, "BALL"); await say(100, "Stars")
    await press(100, "fpnext"); await say(100, "5"); await say(100, "24"); await press(100, "gok")
    c2 = db.get_contest(2); ok(c2["mode"] == "ball" and c2["end_ts"] > time.time(), "ballik battle + muddat")
    await say(301, "/start join_2"); await say(301, "47")
    await say(302, "/start join_2"); await say(302, "99")
    await say(302, "150")
    ok(db.get_member(2, 302)["num"] == 99, "ball faqat bir marta qabul qilinadi")
    await press(100, "cstop:2")
    c2 = db.get_contest(2); ok(c2["status"] == "ended" and c2["winner"] == 302, "eng katta ball (99) yutdi")

    # 5) Vaqt tugashi
    db.update_contest(2, status="active", end_ts=int(time.time()) - 5, winner=0)
    for c in db.expired_contests(): await sv.auto_stop(bot, c, "time")
    ok(db.get_contest(2)["reason"] == "time", "vaqt tugaganda avtomatik yakunlandi")

    # 6) Foydalanuvchi sahifalari
    for d in ("rate", "rate_mine", "rnd", "rnd_go", "help", "bmenu", "mine", "cview:1", "cendask:1", "cdel:1", "cwin:1", "main"):
        await press(100, d)
    await press(100, "rnd_set"); await say(100, "5-10")
    ok(True, "foydalanuvchi tugmalari xatosiz ishladi")

    # 7) Admin panel — har bir tugma
    await say(555000, "/admin")
    for d in ("a:menu", "a:stats", "a:users:0", "a:u:100", "a:cl:all:0", "a:cl:open:0", "a:cl:closed:0", "a:cl:u100:0",
              "a:c:1", "a:c:2", "a:ask:del:1", "a:ask:end:2", "a:do:rep:1", "a:cexp:1", "a:fsub", "a:ftog", "a:ftog",
              "a:set", "a:adm", "a:log:0", "a:exp", "a:expu", "a:expc"):
        await press(555000, d)
    ok(True, "admin panel tugmalari xatosiz ishladi")

    await press(555000, "a:uban:201"); ok(db.get_user(201)["banned"] == 1, "foydalanuvchi bloklandi")
    i = len(fake.calls); await say(201, "/start")
    ok(any("bloklangansiz" in s for s in sent(i)), "bloklangan foydalanuvchiga ruxsat yo'q")
    await press(555000, "a:uban:201"); ok(db.get_user(201)["banned"] == 0, "blokdan chiqarildi")

    await press(555000, "a:upts:100"); await say(555000, "10"); ok(db.get_user(100)["points"] == 14, f"admin ball qo'shdi (2+2 konkurs +10 = {db.get_user(100)['points']})")
    await press(555000, "a:usearch"); await say(555000, "u202")
    await press(555000, "a:fadd"); await say(555000, "@kanal_test"); ok("kanal_test" in db.get_forced(), "majburiy kanal qo'shildi")
    await press(555000, "a:fchk"); await press(555000, "a:fdel:0"); ok(db.get_forced() == [], "majburiy kanal o'chirildi")
    await press(555000, "a:setk:pts_win"); await say(555000, "7"); ok(db.get_int("pts_win") == 7, "sozlama o'zgardi")
    await press(555000, "a:admadd"); await say(555000, "777"); ok(db.is_admin(777), "admin qo'shildi")
    await press(555000, "a:admdel:777"); ok(not db.is_admin(777), "admin o'chirildi")

    # 8) Oddiy foydalanuvchi admin panelga kira olmaydi
    i = len(fake.calls); await press(100, "a:stats")
    ok(any(n == "AnswerCallbackQuery" and "adminlar uchun" in (c.text or "") for n, c in fake.calls[i:]), "oddiy user admin panelga kira olmadi")

    # 9) Xabar yuborish
    await press(555000, "a:bc"); await say(555000, "Salom hammaga!"); await press(555000, "a:bcgo")
    await asyncio.sleep(1.5)
    copies = [c for n, c in fake.calls if n == "CopyMessage"]
    ok(len(copies) >= 5, f"broadcast {len(copies)} ta xabar nusxalandi")

    # 10) Majburiy obuna eshigi
    db.set_forced(["gatechan"]); fake.left.add(900)
    i = len(fake.calls); await say(900, "/start")
    ok(any("majburiy kanallarga" in s for s in sent(i)), "obuna bo'lmagan foydalanuvchi to'xtatildi")
    fake.left.discard(900)
    i = len(fake.calls); await say(900, "/start")
    ok(any("OVOZ BATL BOT" in s for s in sent(i)), "obuna bo'lgach o'tdi")

    # 11) Ovoz battle (bot wizard + #battle / #Batil + inline ovoz + natija)
    db.set_setting("ov_confirm", 0); db.set_setting("ov_captcha", 0)   # eski testlar tasdiqsiz; yangilari pastda
    await press(100, "ovcreate"); await say(100, "@testchan")
    await press(100, "ovname_def"); await press(100, "ovprize_secret")
    await say(100, "2 ovoz")
    i = len(fake.calls); await press(100, "gok")
    c3 = db.get_contest(3)
    ok(c3 and c3["mode"] == "ovoz" and c3["target_votes"] == 2 and c3["prize"] == "Hozircha sir", "ovoz battle wizard yaratdi")
    ok(any("Hozircha sir" in s for s in sent(i)), "sovrin Hozircha sir deb berkitildi")
    mk = [m for m in markups(i) if m]
    btn_texts = [b.text for row in mk[0].inline_keyboard for b in row]
    ok(any("Qatnashish" in x for x in btn_texts) and any("Natijalar" in x for x in btn_texts), "Qatnashish va Natijalar tugmalari chiqdi")

    # Qatnashish -> inline tugmada @username paydo bo'ladi
    i = len(fake.calls); await press(401, "ovjoin:3", chat_type="channel", chat_id=-100500)
    await press(402, "ovjoin:3", chat_type="channel", chat_id=-100500)
    mk2 = [m for m in markups(i) if m]
    btn_texts2 = [b.text for row in mk2[-1].inline_keyboard for b in row]
    ok(any("@u401 (0)" in x for x in btn_texts2) and any("@u402 (0)" in x for x in btn_texts2), "inline tugmada @username (0) chiqdi")

    # Ism tugmasi endi URL (botga o'tkazadi)
    mk_all = [m for m in markups(i) if m][-1]
    url_btns = [b for row in mk_all.inline_keyboard for b in row if "@u401" in b.text]
    ok(url_btns and url_btns[0].url == "https://t.me/ovoz_test_bot?start=vote_3_401" and not url_btns[0].callback_data,
       "ishtirokchi tugmasi botga o'tkazuvchi havola bo'ldi")

    # Eski postdagi callback tugma ham botga yo'naltiradi (answer url=...)
    i = len(fake.calls); await press(403, "ovvote:3:401", chat_type="channel", chat_id=-100500)
    ok(any(n == "AnswerCallbackQuery" and (getattr(c, "url", "") or "").endswith("start=vote_3_401") for n, c in fake.calls[i:]),
       "eski callback tugma botga yo'naltirdi")
    ok(db.target_vote_count(3, 401) == 0, "kanalda ovoz hisoblanmadi (ovoz botda beriladi)")

    await press(403, "ovres:3", chat_type="channel", chat_id=-100500)

    # MAJBURIY OBUNA: obuna bo'lmagan foydalanuvchi ovoz bera olmaydi, obunadan keyin ovoz avtomatik beriladi
    fake.left.add(403)
    i = len(fake.calls); await say(403, "/start vote_3_401")
    ok(any("Ovoz berish uchun avval" in x for x in sent(i)), "obunasiz foydalanuvchiga obuna talabi chiqdi")
    ok(db.target_vote_count(3, 401) == 0, "obunasiz ovoz hisoblanmadi")
    ok(db.get_pending(403) == "vote_3_401", "ovoz havolasi eslab qolindi")
    i = len(fake.calls); await press(403, "fcheck")   # hali obuna bo'lmadi
    ok(db.target_vote_count(3, 401) == 0, "obuna bo'lmasdan «Tekshirish» ovoz bermadi")
    fake.left.discard(403)
    i = len(fake.calls); await press(403, "fcheck")
    ok(db.target_vote_count(3, 401) == 1, "obunadan keyin ovoz avtomatik berildi")
    ok(any("Ovozingiz qabul qilindi" in x for x in sent(i)), "ovoz tasdig'i botda chiqdi")
    ok(db.get_pending(403) == "", "kutilayotgan havola tozalandi")
    ok(any("@u401 (1)" in b.text for m_ in markups(i) if m_ for row in m_.inline_keyboard for b in row), "kanal posti (1) ga yangilandi")

    # Takroriy ovoz, o'ziga ovoz
    i = len(fake.calls); await say(403, "/start vote_3_402")
    ok(db.target_vote_count(3, 402) == 0 and any("allaqachon ovoz" in x for x in sent(i)), "takroriy ovoz rad etildi")
    i = len(fake.calls); await say(402, "/start vote_3_402")
    ok(db.target_vote_count(3, 402) == 0 and any("o‘zingizga ovoz" in x.lower() for x in sent(i)), "o'ziga ovoz berish taqiqlandi")

    # Admin: ovoz bo'limi
    i = len(fake.calls); await press(555000, "a:ov:0")
    ok(any("Ovoz battle boshqaruvi" in x for x in sent(i)), "admin: ovoz battle bo'limi ochildi")
    i = len(fake.calls); await press(555000, "a:ovc:3")
    ok(any("Oxirgi 12 soat" in x and "@u401" in x for x in sent(i)), "admin: battle kartasi (TOP + soatlik grafik)")
    await press(555000, "a:ovp:3"); await press(555000, "a:ovx:3")
    ok(any(n == "SendDocument" for n, _ in fake.calls), "admin: ovozlar CSV yuborildi")
    # ovozni bekor qilish
    await press(555000, "a:ovv:3"); await say(555000, "403")
    ok(db.target_vote_count(3, 401) == 0 and db.get_vote(3, 403) is None, "admin ovozni bekor qildi")
    # ovozni to'xtatish
    await press(555000, "a:ovT")
    i = len(fake.calls); await say(403, "/start vote_3_401")
    ok(db.target_vote_count(3, 401) == 0 and any("to‘xtatilgan" in x for x in sent(i)), "ovoz berish to'xtatilganda ovoz o'tmadi")
    await press(555000, "a:ovT")
    # sozlamalar tugmalari
    await press(555000, "a:tog:ov_self_vote"); ok(db.get_flag("ov_self_vote"), "admin: o'ziga ovoz sozlamasi yoqildi")
    await press(555000, "a:tog:ov_self_vote"); ok(not db.get_flag("ov_self_vote"), "admin: o'ziga ovoz sozlamasi o'chirildi")

    # Ovoz berish -> kerakli ovozda tugash va @user tafsiloti
    await say(403, "/start vote_3_401")
    i = len(fake.calls); await say(404, "/start vote_3_401")
    c3 = db.get_contest(3)
    ok(c3["status"] == "ended" and c3["winner"] == 401 and c3["reason"] == "votes", "kerakli ovoz yig'ilganda tugadi")
    ok(any("@u403" in s_ and "@u404" in s_ for s_ in sent(i)), "kanalga kimlar ovoz bergani @username bilan chiqdi")

    # Admin: ishtirokchini chetlatish (unga berilgan ovozlar ham o'chadi)
    i = len(fake.calls); await press(555000, "a:ovpk:3:402")
    ok(any("chetlatasizmi" in x for x in sent(i)), "admin: chetlatish tasdig'i so'raldi")
    await press(555000, "a:ovpd:3:402")
    ok(db.get_member(3, 402) is None, "admin ishtirokchini chetlatdi")

    # Kanalda #Batil / #Battle posti bilan yaratish va vaqt tugashi
    await ch_post("#Batil Eng zo'r ovoz 1 soat")
    c4 = db.get_contest(4)
    ok(c4 and c4["mode"] == "ovoz" and c4["end_ts"] > time.time(), "#Batil kanal postidan ovoz battle yaratildi")
    await press(405, "ovjoin:4", chat_type="channel", chat_id=-100500)
    await say(406, "/start vote_4_405")
    db.update_contest(4, end_ts=int(time.time()) - 5)
    i = len(fake.calls)
    for cx in db.expired_contests():
        await sv.auto_stop(bot, cx, "time")
    c4 = db.get_contest(4)
    ok(c4["status"] == "ended" and c4["reason"] == "time" and c4["winner"] == 405, "ovoz battle vaqti tugaganda yakunlandi")
    ok(any("@u406" in s for s in sent(i)), "vaqt tugaganda ovoz bergan @user ko'rsatildi")

    # ═════ YANGI: tasdiq, captcha, referal, yopiq kanal, zaxira ═════
    import channels, backup
    from handlers import contests as hc
    db.set_forced([]); db.set_setting("ov_confirm", 1); db.set_setting("ov_captcha", 1)
    await ch_post("#Batil Referal test 1 soat")
    c5 = db.get_contest(5)
    ok(c5 and c5["mode"] == "ovoz", "yangi battle yaratildi (#5)")
    for u in (501, 502):
        await press(u, "ovjoin:5", chat_type="channel", chat_id=-100500)
    mk = [m_ for m_ in markups(len(fake.calls) - 1) if m_]
    all_btn = [b for m_ in [m_ for m_ in markups(0) if m_][-1:] for row in m_.inline_keyboard for b in row]
    ok(any((b.url or "").endswith("start=link_5") for b in all_btn), "postda «Shaxsiy havola» tugmasi bor")

    # Referal havola -> tasdiq oynasi (ovoz hali yo'q), referal hisoblandi
    i = len(fake.calls); await say(503, "/start ref_5_501")
    ok(any("ovoz bermoqchimisiz" in x for x in sent(i)), "ovozdan oldin tasdiq so'raldi")
    ok(db.target_vote_count(5, 501) == 0, "tasdiqsiz ovoz berilmadi")
    ok(db.referral_counts(5).get(501) == 1, "referal orqali kelgan hisoblandi")
    i = len(fake.calls); await press(503, "ovyes:5:501:ref")
    ok(any("Siz haqiqiy odammisiz" in x for x in sent(i)) and 503 in hc.CAPTCHAS, "tasdiqdan keyin captcha chiqdi")
    wrong = hc.CAPTCHAS[503]["ans"] + 50
    await press(503, f"ovcap:{wrong}")
    ok(db.target_vote_count(5, 501) == 0, "noto'g'ri captcha javobida ovoz berilmadi")
    i = len(fake.calls); await press(503, f"ovcap:{hc.CAPTCHAS[503]['ans']}")
    ok(db.target_vote_count(5, 501) == 1 and db.get_vote(5, 503)["src"] == "ref", "to'g'ri javobdan keyin ovoz berildi (src=ref)")
    ok(any("Ovozingiz qabul qilindi" in x for x in sent(i)), "ovoz tasdig'i chiqdi")

    # Kanal tugmasi orqali (vote_) + «Yo'q» tugmasi
    await say(504, "/start vote_5_502")
    i = len(fake.calls); await press(504, "ovno:5")
    ok(db.get_vote(5, 504) is None and any("bekor qilindi" in x for x in sent(i)), "«Yo'q» bosilganda ovoz berilmadi")
    await say(504, "/start vote_5_502"); await press(504, "ovyes:5:502:ch")
    ok(hc.CAPTCHA_OK.get(504, 0) == 0, "captcha hali o'tilmagan")
    await press(504, f"ovcap:{hc.CAPTCHAS[504]['ans']}")
    ok(db.get_vote(5, 504)["src"] == "ch", "kanal tugmasi orqali ovoz (src=ch)")
    ok(db.votes_by_src(5) == {"ch": 1, "ref": 1}, "ovozlar manba bo'yicha hisoblandi")

    # Shaxsiy havola sahifasi
    i = len(fake.calls); await say(501, "/start link_5")
    ok(any("start=ref_5_501" in x and "kelganlar" in x for x in sent(i)), "ishtirokchiga shaxsiy havola va statistika chiqdi")
    i = len(fake.calls); await say(599, "/start link_5")
    ok(any("Qatnashish" in x for x in sent(i)), "ishtirokchi bo'lmaganga havola berilmadi")

    # Admin ovoz kartasida referal/kanal statistikasi
    i = len(fake.calls); await press(555000, "a:ovc:5")
    ok(any("Referaldan" in x and "Kanaldan" in x for x in sent(i)), "admin kartada manba statistikasi bor")

    # YOPIQ KANAL (invite havola): admin qo'shadi, foydalanuvchi tekshiriladi
    await press(555000, "a:fadd"); await say(555000, "-1001234567890 https://t.me/+AbCdEf123")
    pf = [x for x in db.get_forced() if channels.is_private(x)]
    ok(len(pf) == 1 and pf[0].startswith("-1001234567890|https://t.me/+AbCdEf123|"), "admin yopiq kanalni (ID + invite havola) qo'shdi")
    fake.left.add(-1)  # yopiq kanal uchun get_chat_member user_id bo'yicha ishlaydi
    fake.left.add(700)
    i = len(fake.calls); await say(700, "/start")
    mk7 = [m_ for m_ in markups(i) if m_]
    ok(any("🔒" in x for x in sent(i)) and any(b.url == "https://t.me/+AbCdEf123" for row in mk7[-1].inline_keyboard for b in row),
       "obuna bo'lmagan foydalanuvchiga yopiq kanal invite havolasi ko'rsatildi")
    fake.left.discard(700)
    i = len(fake.calls); await say(700, "/start")
    ok(any("OVOZ BATL BOT" in x for x in sent(i)), "yopiq kanalga obuna bo'lgach o'tdi")
    await press(555000, "a:fdel:0"); db.set_forced([])

    # ZAXIRA va tiklash
    i = len(fake.calls); await press(555000, "a:bk")
    ok(any("Baza zaxirasi" in x for x in sent(i)), "admin: zaxira bo'limi ochildi")
    n_docs = len([1 for n, _ in fake.calls if n == "SendDocument"])
    await press(555000, "a:bk:now")
    ok(len([1 for n, _ in fake.calls if n == "SendDocument"]) == n_docs + 1 and backup.list_backups(), "zaxira olindi va adminga yuborildi")
    path = backup.make_backup("test")
    ok(db.validate_db(path), "zaxira fayli to'g'ri baza")
    users_before = db.scalar("SELECT COUNT(*) FROM users")
    await say(888, "/start")
    ok(db.scalar("SELECT COUNT(*) FROM users") == users_before + 1, "yangi foydalanuvchi qo'shildi")
    db.restore_from(path)
    ok(db.scalar("SELECT COUNT(*) FROM users") == users_before and db.get_contest(5) is not None,
       "bazani tiklash: foydalanuvchilar va battlelar zaxiradagidek")
    i = len(fake.calls); await backup.startup_report(bot, BOT_USER, None)
    ok(any("ishga tushdi" in x and "Foydalanuvchilar" in x for x in sent(i)), "ishga tushganda adminlarga hisobot yuborildi")
    ok(db.get_setting("bot_id") == "1", "baza bot tokeniga (ID) bog'landi")

    print("\nBARCHA TESTLAR O'TDI ✅")

asyncio.run(main())
