"""Barcha matnlar (lang.php dan ko'chirilgan va kengaytirilgan).
{kalit} — o'zgaruvchi qiymat. Matnlar HTML formatda.
"""

SEP = "━━━━━━━━━━━━━━━━━━━━"

T = {
    # ───── UMUMIY ─────
    "main_menu": "🎙 <b>OVOZ BATL BOT</b>\n\nKonkurs va battle yaratish, g‘olib aniqlash uchun yordamchi botman.\nQuyidagi tugmalardan foydalaning:",
    "back": "Orqaga", "cancel": "Bekor qilish", "confirm": "Tasdiqlash",
    "noop": "Bu tugma faqat ko‘rsatish uchun.",
    "not_admin": "⛔️ Bu bo‘lim faqat adminlar uchun.",
    "not_super": "⛔️ Bu amal faqat bosh admin uchun.",
    "bot_off": "🔴 Bot vaqtincha to‘xtatilgan.\n\nKeyinroq urinib ko‘ring.",
    "banned": "🚫 Siz botdan foydalanishdan bloklangansiz.",
    "unknown": "🤔 Tushunmadim.\nAsosiy menyuni ochish uchun /start ni bosing.",
    "effected": "✅ Bajarildi!",
    "too_long": "⚠️ Matn juda uzun (4096 belgidan oshmasin).",

    # ───── TUGMALAR ─────
    "btn_create": "Konkurs Yaratish", "btn_rate": "Haftalik Reyting",
    "btn_mine": "Mening Konkurslarim", "btn_random": "Random Son",
    "btn_ballik": "Ballik Batl Yaratish", "btn_gbattle": "Guruhda Battle Yaratish",
    "btn_ovoz": "Ovoz Battle Yaratish",
    "btn_battle": "Battle O‘yinlar", "btn_help": "Yordam & Qo‘llanma", "btn_admin": "Admin Panel",

    # ───── MAJBURIY OBUNA ─────
    "forced_need": "🔒 Avval majburiy kanallarga obuna bo‘ling, keyin davom eting.",
    "forced_join": "Obuna bo‘lish", "forced_check": "Tekshirish",
    "forced_ok": "✅ Barcha kanallarga obuna bo‘lgansiz. Rahmat!",
    "gc_forced_title": "4️⃣ <b>Majburiy obuna kanallari</b>\n\nTanlangan: <b>{n}</b> / {max}",
    "gc_fpick_empty": "Hali kanal tanlanmagan.",
    "gc_fpick_ask": "🔗 Kanal username yuboring:\n\nMasalan: <code>@kanal1</code>\n\nBir nechta kanalni birdan yuborsangiz ham bo‘ladi: <code>@kanal1, @kanal2</code>\n\n🔒 <b>Yopiq kanal</b> uchun kanal ID va invite havolani birga yuboring:\n<code>-1001234567890 https://t.me/+AbCdEf</code>\n<i>(Bot kanalda admin bo‘lishi shart. ID ni bilish: kanaldan postni @userinfobot ga forward qiling.)</i>\n\nMajburiy obuna kerak bo‘lmasa <b>Davom etish</b> ni bosing.",
    "gc_fpick_more": "➕ Yana qo‘shish uchun kanal yuboring yoki <b>Davom etish</b> ni bosing.",
    "gc_fpick_next": "Davom etish", "gc_fpick_del": "O‘chirish",
    "gc_fpick_full": "🛑 Maksimal {max} ta kanal to‘ldi.",
    "gc_fpick_added": "✅ Qo‘shildi: {list}",
    "gc_fpick_bad": "❌ Bot admin emas yoki kanal topilmadi: {list}",
    "gc_fpick_none": "ℹ️ Hech bir kanal tanlanmadi — majburiy obuna bo‘lmaydi.",

    # ───── KONKURS WIZARDI ─────
    "gc_intro": "🎉 <b>Konkurs yaratish</b>\n\nQuyidagi savollarga javob bering, so‘ng bot e’lonni kanalga joylaydi.\n\n⏱ Bekor qilish uchun <b>Bekor qilish</b> tugmasini bosing.",
    "gc_ask_ch": "1️⃣ <b>Kanal @username</b> kiriting.\n\nMasalan: <code>@my_channel</code>\n\n⚠️ Bot kanalda admin bo‘lishi shart.",
    "gc_ask_name": "2️⃣ <b>Konkurs nomini</b> kiriting.\n\nMasalan: <code>GIFT KONKURS</code>",
    "gc_ask_prize": "3️⃣ <b>Sovrin tavsifini</b> kiriting.\n\nMasalan: <code>15 PRO MAX</code> yoki <code>Stars</code>",
    "gc_ask_max": "5️⃣ <b>Maksimal ishtirokchilar sonini</b> kiriting.\n\nMasalan: <code>10000</code>\n\nℹ️ Shu songa yetganda konkurs avtomatik to‘xtaydi.",
    "gc_ask_hours": "6️⃣ <b>Konkurs necha soatdan keyin tugasin?</b>\n\nMasalan: <code>24</code> (1 kun), <code>72</code> (3 kun)\n\nVaqt bilan cheklamaslik uchun <code>0</code> yuboring.",
    "gc_bad_hours": "❌ Soat butun son bo‘lishi kerak (0 dan 720 gacha).",
    "gc_bad_ch": "❌ Kanal topilmadi. Username to‘g‘ri kiritildimi?",
    "gc_not_admin": "⛔️ Bot <b>@{ch}</b> da admin emas. Avval botni admin qilib qo‘shing.",
    "gc_user_no": "⛔️ Siz <b>@{ch}</b> da admin emassiz. Konkursni faqat admin yaratishi mumkin.",
    "gc_bad_name": "❌ Nom juda qisqa. Kamida 3 ta belgi kiriting.",
    "gc_bad_prize": "❌ Sovrin tavsifini kiriting.",
    "gc_bad_max": "❌ Son noto‘g‘ri. {min} dan {max} gacha bo‘lishi kerak.",
    "gc_done": "✅ Konkurs yaratildi va <b>@{ch}</b> ga yuborildi!\n\n🆔 Konkurs ID: <code>{id}</code>",
    "gc_canceled": "❌ Konkurs bekor qilindi. Hech narsa yuborilmadi.",
    "gc_preview_head": "📋 <b>Konkurs ma’lumotlari</b>",
    "post_note": "ℹ️ <i>Tasdiqlagandan keyin e’lon {chat} ga yuboriladi.</i>",
    "post_fail": "❌ <b>Xatolik!</b>\n\nBot e’lonni yubora olmadi. Bot <b>{chat}</b> da admin ekanini va xabar yuborish huquqi borligini tekshiring.",
    "restart": "Qayta o‘zgartirish",

    "battle_title": "🎮 <b>Battle O‘yinlar</b>\n\nO‘yin yaratish uchun bo‘limlardan birini tanlang:",
    "bb_intro": "🔥 <b>Ballik Battle yaratish</b>\n\nIshtirokchilar son (ball) yuboradi, eng katta ball egasi g‘olib bo‘ladi.\n\nQuyidagi savollarga javob bering:",
    "bb_ask_num": "🎯 Endi <b>ballingizni</b> yuboring (butun son).\n\nMasalan: <code>47</code>",
    "bb_num_bad": "❌ Faqat butun son yuboring. Masalan: <code>47</code>",
    "gb_intro": "🎮 <b>Guruhda Battle yaratish</b>\n\nBattle guruh ichida o‘tadi — ishtirokchilar to‘g‘ridan-to‘g‘ri guruhda qatnashadi.\n\nQuyidagi savollarga javob bering:",
    "gb_ask_ch": "1️⃣ <b>Guruh @username</b> kiriting.\n\nMasalan: <code>@my_group</code>\n\n⚠️ Bot guruhda admin bo‘lishi shart.",
    "gb_not_admin": "⛔️ Bot <b>@{ch}</b> guruhida admin emas. Botni guruhga admin qiling.",
    "gb_no_bot": "❌ Tur mos kelmadi. Kanal yoki guruh username‘ini to‘g‘ri kiriting.",

    # ───── OVOZ BATTLE ─────
    "ov_intro": "🎙 <b>Ovoz Battle yaratish</b>\n\nKanalda <b>Qatnashish</b> va inline tugmalar orqali ovoz berish o‘yinini yarating.\n<i>Sovrin e’londa «🔒 Hozircha sir» deb berkitilib turadi.</i>\n\nQuyidagi savollarga javob bering:",
    "ov_ask_name": "2️⃣ <b>Ovoz Battle nomini</b> kiriting.\n\nMasalan: <code>Eng faol obunachi</code>\n\nYoki standart nomdan foydalaning:",
    "ov_name_def_btn": "⏭ Standart: Ovoz Battle",
    "ov_ask_prize": "3️⃣ <b>Sovrin tavsifini</b> kiriting.\n\n⚠️ E’londa sovrin <b>«🔒 Hozircha sir»</b> deb berkitilib turadi.\n\nYoki hozircha sir qoldiring:",
    "ov_prize_secret_btn": "🔒 Hozircha sir qoldirish",
    "ov_prize_secret": "Hozircha sir",
    "ov_ask_cond": "4️⃣ <b>Battle qachon tugasin?</b>\n\nTugmalardan birini tanlang yoki to‘g‘ridan-to‘g‘ri yozing:\n• Ovoz soni: <code>20 ovoz</code>\n• Vaqt / muddat: <code>2 soat</code>, <code>30 daqiqa</code>, <code>18:30</code> yoki <code>2026-12-07 20:00</code>\n• Ikkalasi birga: <code>20 ovoz, 24 soat</code>",
    "ov_cond_votes_btn": "🗳 Ovoz soni bilan",
    "ov_cond_time_btn": "⏰ Vaqt bilan",
    "ov_cond_both_btn": "⏰+🗳 Ikkalasi ham",
    "ov_cond_none_btn": "♾ Cheklovsiz (qo‘lda)",
    "ov_ask_votes": "🗳 <b>Foydalanuvchi necha ovoz yig‘ganda battle tugasin?</b>\n\nMasalan: <code>20</code> yoki <code>50</code>",
    "ov_ask_time": "⏰ <b>Qachon tugasin?</b>\n\nSoat (<code>24</code>), daqiqa (<code>30 daqiqa</code>), kun (<code>2 kun</code>) yoki aniq vaqt (<code>18:30</code> / <code>2026-12-07 20:00</code>) kiriting.\n\nVaqt bilan cheklamaslik uchun <code>0</code> yuboring.",
    "ov_ask_both": "⏰+🗳 <b>Ovoz soni va vaqtni birga yozing:</b>\n\nMasalan: <code>20 ovoz, 24 soat</code> yoki <code>50 ovoz 18:30</code>",
    "ov_bad_cond": "❌ Format tushunilmadi.\n\nMasalan: <code>20 ovoz</code>, <code>2 soat</code>, <code>30 daqiqa</code>, <code>18:30</code> yoki <code>20 ovoz, 24 soat</code>",
    "ov_bad_votes": "❌ Ovoz soni 1 dan 1 000 000 gacha butun son bo‘lishi kerak.",
    "ov_bad_time": "❌ Vaqt noto‘g‘ri. Masalan: <code>24</code>, <code>30 daqiqa</code>, <code>18:30</code> yoki <code>2026-12-07 20:00</code>",
    "ov_card_head": "🎙 <b>OVOZ BATTLE • {name}</b>",
    "ov_card_prize": "💎 <b>Sovrin:</b> 🔒 Hozircha sir",
    "ov_card_participants": "👥 <b>Qatnashchilar:</b> {count} ta",
    "ov_card_votes": "🗳 <b>Jami ovozlar:</b> {votes} ta",
    "ov_card_target": "🎯 <b>Tugash sharti:</b> {target} ta ovoz yig‘ilsa",
    "ov_card_rules": "📌 <b>Qoidalar:</b>\n• Qatnashish uchun <b>Qatnashish</b> tugmasini bosing\n• Ovoz berish uchun ishtirokchi nomini bosing yoki uning shaxsiy havolasidan kiring — bot ochiladi\n• Ovoz berishdan oldin majburiy kanallarga obuna bo‘lish shart\n• Har bir foydalanuvchi 1 marta ovoz bera oladi",
    "ov_card_cta": "👇 <b>Qatnashish yoki ovoz berish uchun tugmalarni bosing:</b>",
    "ov_join_btn": "🙋‍♂️ Qatnashish", "ov_link_btn": "🔗 Shaxsiy havola",
    "ov_results_btn": "📊 Natijalar",
    "ov_joined_ok": "✅ Siz qatnashchilar ro‘yxatiga qo‘shildingiz!\n\n🔗 Shaxsiy havolangizni olish uchun postdagi «Shaxsiy havola» tugmasini bosing — do‘stlaringizga yuboring.",
    "ov_joined_again": "ℹ️ Siz allaqachon qatnashchilar ro‘yxatidasiz!",
    "ov_joined_full": "🛑 Qatnashchilar limiti to‘ldi (maksimal {max} ta).",
    "ov_vote_ok": "✅ Ovozingiz {target} uchun qabul qilindi! ({count} ta ovoz)",
    "ov_vote_again": "ℹ️ Siz bu battle'da allaqachon {target} ga ovoz bergansiz!",
    "ov_target_missing": "❌ Ishtirokchi topilmadi.",
    "ov_res_title": "🏆 <b>OVOZ BATTLE YAKUNLANDI</b>",
    "ov_voters_head": "📊 <b>Qaysi foydalanuvchiga kimlar ovoz berdi:</b>",
    "ov_no_voters": "—",

    # ───── KONKURS KARTASI ─────
    "card_head": "🏆 <b>KONKURS • {name}</b>",
    "card_prize": "💎 <b>Sovrin:</b> {prize}",
    "card_count": "👥 <b>Ishtirokchilar:</b> {count} / {max}",
    "card_pct": "📈 <b>To‘ldirilgan:</b> {p}%",
    "card_left": "🔓 <b>Qolgan joy:</b> {left}",
    "card_deadline": "⏰ <b>Tugash vaqti:</b> {date}",
    "card_forced": "📢 <b>Majburiy obuna</b> ({n} ta):",
    "card_date": "🕐 <b>Yaratilgan:</b> {date}",
    "card_id": "🆔 <b>Konkurs ID:</b> <code>{id}</code>",
    "card_mode_ball": "🎯 <b>Tur:</b> Ballik battle (eng katta ball yutadi)",
    "card_rules": "📌 <b>Qoidalar:</b>\n• Ishtirok uchun pastdagi tugmani bosing\n• Sovrin tashkilotchi tomonidan beriladi\n• G‘olib yakunda e’lon qilinadi",
    "card_cta": "👇 <b>Ishtirok etish uchun quyidagi tugmani bosing</b>",
    "card_full": "🛑 Maksimal ishtirokchiga yetildi — konkurs to‘xtatildi.",
    "card_end": "🏁 Konkurs yakunlandi!",
    "card_bye": "👋 Konkurs tugatildi. E’tiboringiz uchun rahmat!",
    "card_join": "Ishtirok etish", "card_join_grp": "Guruhda qatnashish",

    # ───── NATIJA ─────
    "res_title": "🏆 <b>KONKURS YAKUNLANDI</b>",
    "res_name": "🎉 <b>{name}</b>",
    "res_winner": "🥇 <b>G‘olib:</b> {winner}",
    "res_prize": "💎 <b>Sovrin:</b> {prize}",
    "res_count": "👥 <b>Ishtirokchilar:</b> {count}",
    "res_date": "🕐 <b>Tugadi:</b> {date}",
    "res_reason": "📌 <b>Sabab:</b> {reason}",
    "res_congrats": "🎉 G‘olibga tabriklaymiz! Sovrinni berishni unutmang.",
    "res_none": "😔 G‘olib tanlanmadi (ishtirokchi yo‘q yoki ball yuborilmagan).",
    "c_repick": "G‘olibni qayta tanlash",
    "c_end_auto": "🏁 Konkurs tugatildi va g‘olib e’lon qilindi.",
    "c_repick_ok": "🔁 G‘olib qayta tanlandi va e’lon qilindi.",
    "r_manual": "Qo‘lda yakunlash", "r_limit": "Ishtirokchi limiti to‘ldi",
    "r_repick": "G‘olib qayta tanlandi", "r_time": "Vaqt tugadi", "r_admin": "Admin yakunladi",
    "r_votes": "Kerakli ovoz yig‘ildi",
    "wp_title": "🎊🎉🥳 <b>KONKURS G‘OLIBI</b>",
    "wp_name": "🏆 <b>{name}</b>",
    "wp_winner": "🥇 <b>G‘olib:</b>\n<a href=\"{link}\">{winner}</a>",
    "wp_prize": "💎 <b>Sovrin:</b> {prize}",
    "wp_count": "👥 <b>Ishtirokchilar:</b> {count}",
    "wp_date": "🕐 <b>Yakunlandi:</b> {date}",
    "wp_note": "📌 <i>Bu xabarni istalgan kanalga ulashishingiz mumkin.</i>\n🤖 {bot}",
    "wp_none": "😔 <b>{name}</b>\n\nAfsuski, g‘olib tanlanmadi.",

    # ───── ISHTIROK ─────
    "join_ok": "✅ <b>{name}</b> konkursida ishtirok etyapsiz!\n\n🎁 Sovrin: <b>{prize}</b>\n👥 Ishtirokchilar: <b>{count}</b> / {max}",
    "join_full": "🛑 Bu konkursda ishtirokchi limiti to‘ldi.",
    "join_again": "ℹ️ Siz allaqachon qatnashgansiz. Omad! 👌",
    "join_need_sub": "🔒 Avval majburiy kanallarga obuna bo‘ling:\n{list}",
    "join_closed": "🛑 Bu konkurs tugatilgan.",
    "join_notfound": "❌ Konkurs topilmadi.",
    "join_own": "ℹ️ Tashkilotchi o‘z konkursida ishtirok eta olmaydi.",

    # ───── MENING KONKURSLARIM ─────
    "mine_title": "📁 <b>Mening konkurslarim</b>\n\nSiz yaratgan {n} ta konkurs (sahifa {page}/{pages}):",
    "mine_none": "📭 Siz hali konkurs yaratmadingiz.\n\n🎉 Boshlash uchun <b>Konkurs Yaratish</b> tugmasini bosing.",
    "st_active": "Faol", "st_full": "To‘ldi", "st_ended": "Yakunlandi", "st_cancel": "Bekor qilindi",
    "c_end": "Yakunlash", "c_del": "O‘chirish",
    "c_del_ok": "🗑 Konkurs o‘chirildi.",
    "c_del_ask": "🗑 Bu konkursni o‘chirishni tasdiqlaysizmi?\n\n⚠️ Qaytarib bo‘lmaydi.",
    "c_end_ask": "🏁 Bu konkursni yakunlashni tasdiqlaysizmi?\n\n🏆 <b>G‘olib avtomatik tanlanadi</b> va kanalda e’lon qilinadi.",
    "c_need_owner": "⛔️ Bu konkursga faqat tashkilotchi tegishi mumkin.",
    "c_you_win": "🎉 <b>Siz g‘olib bo‘ldingiz!</b>\n\n🏆 Konkurs: <b>{name}</b>\n🎁 Sovrin: <b>{prize}</b>\n\nSovrin uchun tashkilotchi siz bilan bog‘lanadi.",

    # ───── REYTING ─────
    "rate_title": "🏆 <b>Haftalik Reyting</b>\n\nHafta: <b>{week}</b>\n📅 {from_} — {to}\n\n🟢 +{pc} konkurs yaratish\n🔵 +{pj} ishtirok etish\n🥇 +{pw} g‘olib bo‘lish",
    "rate_top": "{medal} <b>{i}. {name}</b> — <b>{p}</b> ball",
    "rate_row": "{i}. {name} — <b>{p}</b> ball",
    "rate_empty": "😔 Bu haftada hech kim ball to‘plamagan.",
    "rate_my": "\n\n👤 Sizning natijangiz: <b>{p}</b> ball • 🏅 {place}\n📊 Umumiy ball: <b>{total}</b>",
    "rate_mine": "Mening natijam",

    # ───── RANDOM ─────
    "rnd_title": "🎲 <b>Random Son</b>\n\nTasodifiy son tushirish uchun pastdagi tugmani bosing.\n\n📌 O‘z diapazoningiz uchun <b>Diapazon</b> ni bosing.\nMasalan: <code>1 100</code> yoki <code>5-50</code>",
    "rnd_prompt": "🔢 Diapazon kiriting.\n\nMasalan: <code>1 100</code> yoki <code>1-100</code>",
    "rnd_bad": "❌ Noto‘g‘ri format. Masalan: <code>1 100</code>",
    "rnd_result": "🎲 <b>{from_}</b> dan <b>{to}</b> gacha:\n\n🎯 Natija: <b>{num}</b>",
    "rnd_again": "Yana", "rnd_set": "Diapazon",

    # ───── YORDAM ─────
    "help_title": (
        "ℹ️ <b>Yordam & Qo‘llanma</b>\n\n"
        "<b>🎉 Konkurs Yaratish</b>\n"
        "1️⃣ Kanal @username (bot admin bo‘lishi shart)\n2️⃣ Konkurs nomi\n3️⃣ Sovrin tavsifi\n"
        "4️⃣ Majburiy kanallar (ixtiyoriy)\n5️⃣ Maksimal ishtirokchi soni\n6️⃣ Tugash vaqti (soat, ixtiyoriy)\n"
        "7️⃣ Tasdiqlash → e’lon kanalga yuboriladi\n\n"
        "<b>🏆 Haftalik Reyting</b>\nKonkurs yaratish, ishtirok va g‘olib bo‘lish uchun ball beriladi.\n\n"
        "<b>📁 Mening Konkurslarim</b>\nO‘z konkurslaringizni ko‘rish, yakunlash, g‘olibni qayta tanlash, o‘chirish.\n\n"
        "<b>🎲 Random Son</b>\nTasodifiy son tushirish.\n\n"
        "<b>🎮 Ballik Batl</b>\nIshtirokchilar ball (son) yuboradi, eng kattasi g‘olib.\n\n"
        "<b>⚔️ Guruhda Battle</b>\nBattle guruh ichida o‘tadi.\n\n"
        "<b>🎙 Ovoz Battle</b>\nKanalda <code>#battle</code>, <code>#Battle</code> yoki <code>#Batil</code> deb yozing (yoki bot menyusidan yarating). "
        "Qatnashuvchilar inline tugmada @username bilan chiqadi va ovoz yig‘adi.\n\n"
        "<b>📌 Muhim qoidalar:</b>\n• Har bir kanalda bot admin bo‘lishi shart\n"
        "• Konkursni faqat kanal admini yaratadi\n• Majburiy kanallar maksimal {max} ta\n"
        "• Limit to‘lsa yoki vaqt tugasa konkurs avtomatik yakunlanadi\n\n📞 Savollar uchun: {admin}"
    ),

    # ───── ADMIN PANEL ─────
    "a_menu": "⚙️ <b>Admin Panel</b>\n\n👥 Foydalanuvchi: <b>{users}</b>  •  🎉 Faol konkurs: <b>{active}</b>\n🤖 Bot: {state}\n\nBo‘limni tanlang:",
    "a_stats": "📊 <b>Statistika</b>\n\n"
               "👥 Foydalanuvchilar: <b>{users}</b>\n"
               "🆕 24 soat: <b>{new24}</b> • 7 kun: <b>{new7}</b> • 30 kun: <b>{new30}</b>\n"
               "🟢 24 soatda faol: <b>{act24}</b>\n🚫 Bloklangan: <b>{banned}</b> • 🔕 Botni to‘xtatgan: <b>{blocked}</b>\n\n"
               "🎉 Konkurslar: <b>{contests}</b> (faol <b>{active}</b>, yakunlangan <b>{ended}</b>)\n"
               "🎯 Ballik battle: <b>{ball}</b> • 🎙 Ovoz battle: <b>{ovoz}</b> • 👥 Guruh battle: <b>{group}</b>\n"
               "🎟 Jami ishtirok: <b>{members}</b>\n🗳 Jami ovoz: <b>{votes_total}</b> (24 soatda <b>{votes24}</b>) • Ovoz berganlar: <b>{voters}</b>\n\n🔥 <b>Eng faol 5 ta foydalanuvchi:</b>",
    "a_stats_user": "{i}. {name} — 🎉 {created} • 🎯 {joined} • 🏆 {wins} • ⭐ {pts}",
    "fsub_title": "📢 <b>Majburiy obuna</b> (umumiy)\n\nHolat: {state}\n\nKanallar ({n} ta):\n{list}\n\nℹ️ Bu kanallarga obuna bo‘lmagan foydalanuvchi botdan foydalana olmaydi.",
    "fsub_none": "Hozircha kanal yo‘q.",
    "fsub_on": "✅ Yoqilgan", "fsub_off": "⛔️ O‘chirilgan",
    "fsub_prompt": "📢 Kanal username kiriting:\n\nMasalan: <code>@kanal1</code>\n\n🔒 <b>Yopiq kanal</b> bo‘lsa — kanaldan istalgan postni shu yerga <b>forward</b> qiling yoki ID va invite havolani birga yuboring:\n<code>-1001234567890 https://t.me/+AbCdEf</code>\n<i>(Bot kanalda admin bo‘lishi shart.)</i>",
    "fsub_added": "✅ Kanal qo‘shildi: <b>{ch}</b>",
    "fsub_need_link": "✅ Kanal topildi: <b>{title}</b>\n\nEndi shu kanalning <b>invite havolasini</b> yuboring (masalan <code>https://t.me/+AbCdEf</code>):",
    "fsub_removed": "🗑 O‘chirildi: {ch}",
    "fsub_bad": "❌ Kanal topilmadi yoki bot kanalda admin emas.",
    "fsub_max": "⚠️ Maksimal {n} ta kanal qo‘shish mumkin.",
    "channel_fmt": "❌ Format noto‘g‘ri. Masalan: <code>@kanal1</code>",
    "bc_prompt": "📣 <b>Xabar yuborish</b>\n\nYuboriladigan xabarni jo‘nating: matn, rasm, video, fayl — qanday bo‘lsa shunday (formati bilan) hammaga ko‘chiriladi.",
    "bc_confirm": "📣 Yuqoridagi xabar <b>{total}</b> ta foydalanuvchiga yuborilsinmi?",
    "bc_go": "Yuborish", "bc_no": "Yubormaslik",
    "bc_progress": "📤 Yuborilmoqda... {done}/{total}\n✅ {ok}  🚫 {block}  ❌ {fail}",
    "bc_done": "📣 <b>Xabar yuborish yakunlandi</b>\n\n✅ Yuborildi: <b>{ok}</b>\n🚫 Botni bloklagan: <b>{block}</b>\n❌ Xato: <b>{fail}</b>\n⏱ Vaqt: {sec} soniya",
    "bc_busy": "⏳ Hozir boshqa xabar yuborilmoqda. Tugashini kuting.",
    "users_title": "👥 <b>Foydalanuvchilar</b>\n\nSahifa {page}/{pages} • Jami <b>{total}</b> ta",
    "users_search": "🔎 Qidirish uchun <b>ID</b>, <b>@username</b> yoki <b>ism</b> yuboring:",
    "users_none": "😔 Hech narsa topilmadi.",
    "user_card": "👤 <b>{name}</b>\n🆔 <code>{id}</code> • {username}\n📅 Qo‘shilgan: {joined}\n🕐 Oxirgi faollik: {last}\n"
                 "{flags}\n\n🎉 Yaratgan: <b>{created}</b>\n🎯 Ishtirok: <b>{joined_cnt}</b>\n🏆 G‘olib: <b>{wins}</b>\n⭐ Ball: <b>{points}</b>",
    "user_pts_prompt": "⭐ Ball miqdorini yuboring (masalan <code>10</code> yoki <code>-5</code>):",
    "user_msg_prompt": "✉️ Foydalanuvchiga yuboriladigan xabar matnini yozing:",
    "user_msg_sent": "✅ Xabar yuborildi.",
    "user_msg_fail": "❌ Xabar yuborib bo‘lmadi (foydalanuvchi botni bloklagan bo‘lishi mumkin).",
    "cl_title": "🎉 <b>Konkurslar</b> — {flt}\n\nJami: <b>{total}</b> • Sahifa {page}/{pages}",
    "cl_none": "😔 Konkurs topilmadi.",
    "c_admin_card": "{card}\n\n━━━━━━━━━━━━━━\n👤 Tashkilotchi: {owner} (<code>{oid}</code>)\n📣 Kanal: @{chat}\n🔗 Post: {post}",
    "adm_title": "👮 <b>Adminlar</b>\n\n👑 Bosh adminlar:\n{supers}\n\n👮 Qo‘shimcha adminlar:\n{extra}",
    "adm_prompt": "👮 Yangi adminning Telegram <b>ID</b> raqamini yuboring:",
    "adm_added": "✅ Admin qo‘shildi: <code>{id}</code>",
    "adm_bad": "❌ ID noto‘g‘ri. Faqat raqam yuboring.",
    "set_title": "🛠 <b>Sozlamalar</b>\n\n"
                 "⭐ Konkurs yaratganga: <b>{pts_create}</b> ball\n🎯 Ishtirok uchun: <b>{pts_join}</b> ball\n🥇 G‘olibga: <b>{pts_win}</b> ball\n\n"
                 "📢 Konkursda maks majburiy kanal: <b>{max_forced}</b>\n👥 Minimal limit: <b>{min_part}</b>\n👥 Maksimal limit: <b>{max_part}</b>\n\n"
                 "🗳 <b>Ovoz battle:</b>\n• Ovoz berish: <b>{ov_votes}</b>\n• O‘ziga ovoz berish: <b>{ov_self}</b>\n• Egasiga xabar: <b>{ov_notify}</b>\n• Ovoz tasdig‘i: <b>{ov_confirm}</b>\n• Captcha: <b>{ov_captcha}</b>\n\n💾 Zaxira oralig‘i: <b>{backup_hours}</b> soat\n\nO‘zgartirish uchun tugmani bosing:",
    "set_prompt": "✏️ <b>{label}</b> uchun yangi qiymatni yuboring (butun son):",
    "set_ok": "✅ Saqlandi.",
    "set_bad": "❌ Noto‘g‘ri qiymat. 0 dan 10 000 000 gacha butun son yuboring.",
    "bot_title": "🔌 <b>Bot holati</b>\n\nHozir: {state}\n\n🟢 <b>ON</b> — hamma foydalanadi.\n🔴 <b>OFF</b> — faqat adminlar.",
    "bot_on": "✅ Bot yoqildi.", "bot_off_ok": "⛔️ Bot o‘chirildi.",
    "state_on": "🟢 ON", "state_off": "🔴 OFF",
    "log_title": "🧾 <b>Admin jurnali</b>\n\nSahifa {page}/{pages}\n",
    "export_done": "📦 Eksport tayyor.",
    # ───── OVOZ BERISH (botda) ─────
    "ov_dv_notfound": "❌ Bu battle topilmadi yoki o‘chirilgan.",
    "ov_dv_self": "🙅 O‘zingizga ovoz bera olmaysiz. Boshqa ishtirokchini tanlang.",
    "ov_dv_paused": "⏸ Ovoz berish vaqtincha to‘xtatilgan. Keyinroq urinib ko‘ring.",
    "ov_dv_need_sub": "🔒 <b>Ovoz berish uchun avval quyidagi kanallarga obuna bo‘ling:</b>\n\n{list}\n\n"
                      "Obuna bo‘lgach <b>«Tekshirish»</b> tugmasini bosing — ovozingiz avtomatik qabul qilinadi.",
    "ov_dv_ok": "✅ <b>Ovozingiz qabul qilindi!</b>\n\n🏷 Battle: <b>{name}</b>\n🗳 Siz ovoz berdingiz: {target}\n📊 Uning ovozlari: <b>{count}</b> ta",
    "ov_dv_again": "ℹ️ Siz bu battle’da allaqachon ovoz bergansiz: {target}\n\nHar bir foydalanuvchi faqat 1 marta ovoz bera oladi.",
    "ov_dv_post_btn": "📎 Postga qaytish",
    "ov_dv_confirm": "🗳 <b>{name}</b>\n\nSiz <b>{target}</b> ga ovoz bermoqchimisiz?\n📊 Hozir uning ovozlari: <b>{count}</b> ta\n\n⚠️ Ovozni keyin o‘zgartirib bo‘lmaydi — har kim faqat 1 marta ovoz beradi.",
    "ov_dv_yes": "✅ Ha, ovoz beraman", "ov_dv_no": "❌ Yo‘q",
    "ov_dv_cancelled": "❎ Ovoz berish bekor qilindi.",
    "ov_dv_captcha": "🤖 <b>Siz haqiqiy odammisiz?</b>\n\nOvoz berish uchun savolga javob bering:\n\n<b>{q} = ?</b>",
    "ov_dv_captcha_wrong": "❌ Noto‘g‘ri javob. Yangi savol berildi.",
    "ov_dv_captcha_old": "⌛ Savol eskirdi. Ovoz berish havolasini qaytadan bosing.",
    "ov_dv_captcha_block": "🚫 Juda ko‘p xato javob. Birozdan keyin havolani qaytadan bosing.",
    "ov_link_page": "🔗 <b>Shaxsiy havolangiz</b>\n🏷 Battle: <b>{name}</b>\n\n<code>{link}</code>\n\nBu havolani do‘stlaringizga yuboring — ular bosganda bot ochiladi va sizga ovoz berish oson bo‘ladi.\n\n🗳 Jami ovozlaringiz: <b>{votes}</b> (havola orqali: <b>{ref_votes}</b>)\n👥 Havola orqali kelganlar: <b>{came}</b>",
    "ov_link_notmember": "ℹ️ Avval kanal postidagi <b>«Qatnashish»</b> tugmasini bosib battle’ga qo‘shiling — shundan keyin shaxsiy havolangiz chiqadi.",
    "ov_link_share_btn": "📤 Do‘stlarga yuborish", "ov_link_share_text": "Menga ovoz bering!",
    "ov_dv_results_btn": "📊 Natijalar",
    "ov_dv_owner": "🗳 <b>{name}</b> battle’ida yangi ovoz!\n{target} — <b>{count}</b> ta ovoz (jami {total})",
    "ov_dv_top": "📊 <b>Hozirgi natijalar</b> (jami {total} ovoz):",

    # ───── ADMIN: OVOZ BATTLE ─────
    "a_ov_title": "🗳 <b>Ovoz battle boshqaruvi</b>\n\nJami battle: <b>{total}</b> • Faol: <b>{active}</b>\n🗳 Jami ovoz: <b>{votes}</b> (24 soatda <b>{v24}</b>)\n\nVoting: {state}\n\nBattle’ni tanlang:",
    "a_ov_none": "Hozircha ovoz battle yo‘q.",
    "a_ov_card": "🗳 <b>#{id} • {name}</b>\n{status}\n\n👥 Qatnashchilar: <b>{count}</b> • 🗳 Ovozlar: <b>{votes}</b>\n📣 Kanaldan: <b>{v_ch}</b> • 🔗 Referaldan: <b>{v_ref}</b> • 👣 Referal kelganlar: <b>{came}</b>\n\n{top}\n\n⏱ <b>Oxirgi 12 soat:</b>\n<code>{timeline}</code>",
    "a_ov_top_none": "Hali qatnashchi yo‘q.",
    "a_ov_part_title": "👥 <b>#{id} — ishtirokchilar</b>\n\nChetlatish uchun ishtirokchini tanlang (unga berilgan barcha ovozlar ham o‘chadi):",
    "a_ov_part_ask": "⚠️ <b>{who}</b> ni #{id} battle’dan chetlatasizmi?\n\nUnga berilgan <b>{n}</b> ta ovoz ham o‘chiriladi.",
    "a_ov_part_ok": "✅ Chetlatildi. O‘chirilgan ovozlar: {n}",
    "a_ov_voter_prompt": "🔎 Ovozi bekor qilinadigan foydalanuvchining <b>ID</b> yoki <b>@username</b> ini yuboring:",
    "a_ov_voter_none": "❌ Foydalanuvchi topilmadi yoki bu battle’da ovoz bermagan.",
    "a_ov_voter_ok": "✅ {who} ning ovozi bekor qilindi (u endi qayta ovoz bera oladi).",
    "a_ov_paused": "⏸ Ovoz berish to‘xtatildi.", "a_ov_resumed": "▶️ Ovoz berish yoqildi.",
    "a_ov_state_on": "🟢 yoqilgan", "a_ov_state_off": "⏸ to‘xtatilgan",
    "on": "🟢 Ha", "off": "🔴 Yo‘q",
}


def t(key: str, **kw) -> str:
    s = T.get(key, key)
    return s.format(**kw) if kw else s
