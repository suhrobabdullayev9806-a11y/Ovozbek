# 🎙 OVOZ BATL BOT — Python versiyasi (aiogram 3 + SQLite)

PHP botning to‘liq Python varianti. Konkurs (giveaway) va ballik battle yaratadi, majburiy obunani tekshiradi,
g‘olibni avtomatik aniqlaydi, haftalik reyting yuritadi. **Admin panel** sezilarli kengaytirilgan.

## ⚡ O‘rnatish

```bash
pip install -r requirements.txt
cp .env.example .env        # so‘ng .env ni oching: BOT_TOKEN va ADMIN_IDS ni yozing
python bot.py
```

VPS da doimiy ishlashi uchun: `tmux`/`screen`, yoki `systemd`, yoki `pm2 start "python bot.py" --name ovoz`.
Sinash (tarmoqsiz): `python test_smoke.py`

---

## 📁 Kod nimani qiladi (fayllar)

| Fayl | Vazifasi |
|---|---|
| `bot.py` | Ishga tushirish: botni ulaydi, routerlarni yig‘adi, har 30 soniyada vaqti tugagan konkurslarni yakunlovchi fon vazifani ishga tushiradi |
| `config.py` | `.env` dan token, admin ID lar, vaqt mintaqasi, custom emoji o‘qiydi |
| `db.py` | SQLite baza: foydalanuvchilar, konkurslar, ishtirokchilar, reyting, sozlamalar, adminlar, jurnal |
| `texts.py` | Barcha o‘zbekcha matnlar (PHP dagi `lang.php` ning o‘rni) |
| `keyboards.py` | Tugmalar yasash: rangli (`success`/`danger`/`primary`) va custom emoji li |
| `services.py` | Konkurs mantiqi: karta matni, kanalga e’lon, g‘olibni tanlash, natija, obuna tekshiruvi |
| `utils.py` | Xabarni tahrirlash/yuborish, kanal username tahlili, diapazon tahlili |
| `handlers/user.py` | `/start`, bosh menyu, reyting, random son, yordam, **eshik** (ban / bot o‘chiq / majburiy obuna) |
| `handlers/contests.py` | Konkurs yaratish wizardi, ishtirok, ball yuborish, «Mening konkurslarim» |
| `handlers/admin.py` | **Admin panel** (quyida) |
| `handlers/fallback.py` | Tushunilmagan xabar va eskirgan tugmalar uchun |
| `test_smoke.py` | Soxta Telegram bilan 28 ta tekshiruv |

## 🛠 Bot nimalar yaratadi

1. **Konkurs (giveaway)** — kanalga chiroyli e’lon + «Ishtirok etish» tugmasi. Limitga yetganda yoki vaqt tugaganda
   g‘olib **tasodifiy** tanlanadi, post yangilanadi, kanalga alohida «G‘olib» xabari tashlanadi va g‘olibga shaxsiy xabar boradi.
2. **Ballik Battle (kanal)** — ishtirokchi botga son (ball) yuboradi, **eng katta ball** yutadi.
3. **Guruhda Battle** — xuddi shu, lekin ball guruhning o‘zida yoziladi.
4. **Haftalik reyting** — konkurs yaratish +2, ishtirok +1, g‘olib bo‘lish +5 (adminda o‘zgartiriladi).
5. **Majburiy obuna** — umumiy (butun bot uchun) va har bir konkurs uchun alohida (10 tagacha).

Ma’lumotlar `data/bot.db` faylida saqlanadi (bitta fayl — nusxa olish oson).

---

## 🔘 Foydalanuvchi tugmalari

| Tugma | Nima qiladi |
|---|---|
| 🟢 **Konkurs Yaratish** | Wizard: kanal → nom → sovrin → majburiy kanallar → limit → muddat (soat) → ko‘rib chiqish → tasdiqlash |
| 🔵 **Haftalik Reyting** | Haftaning TOP-10 si va sizning o‘rningiz; «Mening natijam» — shaxsiy statistika |
| 🔵 **Mening Konkurslarim** | Siz yaratgan konkurslar (sahifalab). Ichida: **Yakunlash**, **G‘olibni qayta tanlash**, **O‘chirish**, postni ochish |
| 🔵 **Random Son** | Tasodifiy son (1–100). «Diapazon» — o‘zingiz yozasiz: `1 100` yoki `5-50`. «Yana» — qayta tashlash |
| 🔵 **Battle O‘yinlar** | «Ballik Batl Yaratish» (kanalda) va «Guruhda Battle Yaratish» |
| 🔵 **Yordam & Qo‘llanma** | Qo‘llanma va admin bilan bog‘lanish |
| 🔵 **Admin Panel** | Faqat adminlarga ko‘rinadi |

**Kanal postidagi tugmalar:** 🟢 *Ishtirok etish* (botga o‘tkazadi, `?start=join_ID`), 🔵 majburiy kanallar havolalari.
**Boshqa tugmalar:** 🟢 Tasdiqlash / 🔴 Bekor qilish / 🔵 Orqaga / 🟢 Tekshirish (obuna) / ◀️ ▶️ (sahifalar).

---

## ⚙️ Admin panel (kengaytirilgan)

`/admin` yoki bosh menyudagi «Admin Panel». Bosh sahifada foydalanuvchi soni, faol konkurslar va bot holati ko‘rinadi.

| Bo‘lim | Imkoniyatlari |
|---|---|
| 📊 **Statistika** | Foydalanuvchilar (24 soat / 7 / 30 kun), 24 soatda faollar, bloklanganlar, botni to‘xtatganlar, konkurslar (faol/yakunlangan, ballik/guruh), jami ishtirok, TOP-5 foydalanuvchi, eng ko‘p konkurs yaratganlar |
| 👥 **Foydalanuvchilar** | Sahifalash, **qidirish** (ID / @username / ism), foydalanuvchi kartasi: **🚫 bloklash / ✅ blokdan chiqarish**, **⭐ ball qo‘shish yoki ayirish**, **✉️ shaxsiy xabar yuborish**, konkurslarini ko‘rish, profilga havola |
| 🎉 **Konkurslar** | Barcha konkurslar (filtr: hammasi / faol / yakunlangan), to‘liq karta, **majburiy yakunlash**, **g‘olibni qayta tanlash**, **o‘chirish**, **ishtirokchilar ro‘yxatini CSV qilib yuklash** |
| 📢 **Majburiy obuna** | Umumiy kanallar: qo‘shish, o‘chirish, yoqish/o‘chirish, **«bot hali ham adminmi?» tekshiruvi** |
| 📣 **Xabar yuborish** | **Har qanday kontent** (matn, rasm, video, fayl — formati bilan), yuborishdan oldin ko‘rinishi (preview), jonli progress, **⏹ to‘xtatish tugmasi**, hisobot (yuborildi / bloklagan / xato). Botni bloklaganlar avtomatik belgilanadi va keyingi safar o‘tkazib yuboriladi |
| 🛠 **Sozlamalar** | Ballar (yaratish/ishtirok/g‘olib), konkursdagi maks majburiy kanal, minimal va maksimal ishtirokchi limiti — **kodga tegmasdan** |
| 👮 **Adminlar** | Qo‘shimcha adminlar qo‘shish/o‘chirish (faqat bosh admin) |
| 🧾 **Jurnal** | Kim, qachon, nima qilgani: ban, ball, xabar yuborish, sozlama, konkurs amallari |
| 📦 **Eksport** | `users.csv`, `contests.csv` (Excel/Google Sheets) |
| 🔴/🟢 **Bot on/off** | O‘chirilganda faqat adminlar ishlata oladi |

---

## 🔐 Ovoz xavfsizligi, referal, yopiq kanal, zaxira (yangi)

**Ovoz oqimi:** ism/havola → bot → majburiy obuna → «X ga ovoz bermoqchimisiz?» → captcha (`7 − 3 = ?`, 4 ta variant) → ovoz.
Tasdiq va captcha admin panel → Sozlamalar dan alohida yoqiladi/o‘chiriladi. Captcha 1 soat eslab qolinadi, 5 ta xatodan keyin to‘xtatiladi.

**Referal:** har ishtirokchi postdagi **«🔗 Shaxsiy havola»** tugmasi orqali o‘z havolasini (`?start=ref_<battle>_<user>`) oladi.
Havola orqali kelganlar hisoblanadi; ovozlar **kanaldan / referaldan** ajratib ko‘rsatiladi (admin panel → Ovoz battle). Kanal tugmasi ham ishlayveradi.

**Yopiq kanal (invite havola):** majburiy obunaga kanal ID + havolani birga yuboring: `-1001234567890 https://t.me/+AbCdEf`
(admin panelda kanaldan postni forward qilish ham mumkin). Bot kanalda **admin** bo‘lishi shart. Ochiq `@username` kanallar avvalgidek.

**Zaxira:** baza har `backup_hours` soatda `data/backups/` ga nusxalanadi va bosh adminlarga Telegramda yuboriladi.
Bot ishga tushganda baza yo‘q bo‘lsa — oxirgi zaxiradan o‘zi tiklanadi; adminlarga «ishga tushdi + foydalanuvchi/konkurs soni» hisoboti keladi.
Qo‘lda: admin panel → 💾 Zaxira (hozir olish / `.db` faylni yuklab tiklash). Baza qaysi bot tokeniga tegishli ekani eslab qolinadi.

## 🗳 Ovoz berish tartibi

1. Kanal postida ishtirokchi **ismi (@username) tugmasi** — bosilganda foydalanuvchi **botga o‘tadi** (`?start=vote_<battle>_<user>`).
2. Bot **majburiy obunani** tekshiradi (umumiy + battle kanallari). Obuna bo‘lmasa — kanallar ro‘yxati va **«Tekshirish»** tugmasi chiqadi, havola eslab qolinadi.
3. Obuna bo‘lgach **«Tekshirish»** bosilganda ovoz **avtomatik** beriladi (qaytadan ismni bosish shart emas).
4. Foydalanuvchiga tasdiq, hozirgi natijalar (TOP-10) va postga qaytish tugmasi chiqadi; kanal posti yangilanadi.
5. Eski postlardagi tugmalar ham botga yo‘naltiriladi. Har kim 1 marta ovoz beradi.

**Admin panel → 🗳 Ovoz battle:** battle ro‘yxati, TOP-10, soatlik ovozlar grafigi (shubhali sakrashni ko‘rish uchun),
ishtirokchini chetlatish (ovozlari bilan), foydalanuvchi ovozini bekor qilish, «kim → kimga» CSV, ovozni to‘xtatish/yoqish.
**🛠 Sozlamalar:** ovoz berish yoqish/o‘chirish, o‘ziga ovoz berish ruxsati, battle egasiga xabar.

## 🔄 PHP dan farqlari (yaxshilanishlar)

* **JSON fayllar o‘rniga SQLite** — bir vaqtda ko‘p foydalanuvchi bo‘lsa ham ma’lumot buzilmaydi.
* **Bir nechta admin** + bosh admin; PHP da faqat bitta admin edi.
* **Muddat bilan konkurs** (soat): vaqti tugagach avtomatik yakunlanadi (yangi).
* **Ball faqat bir marta** yuboriladi (PHP da qayta yuborib o‘zgartirish mumkin edi — «eng katta son» ni oson aldash mumkin bo‘lgan).
* **G‘olibni qayta tanlash** oldingi g‘olibni chiqarib tashlaydi (PHP da ballik rejimda har doim o‘sha odam chiqardi).
* Kanal postidan hammaga ko‘rinadigan «Konkursni yakunlash» tugmasi olib tashlandi — yakunlash «Mening konkurslarim» orqali.
* Matndagi «g‘olifa» yozuvi «g‘olib» ga tuzatildi.
* Xabar yuborish — faqat matn emas, istalgan turdagi xabar (`copy_message`).

## ⚠️ Eslatmalar

* Bot konkurs kanalida va majburiy kanallarda **admin** bo‘lishi shart.
* Wizard va admin dialoglari xotirada (`MemoryStorage`) saqlanadi: bot qayta ishga tushsa, tugallanmagan dialog bekor bo‘ladi (konkurslar va baza saqlanadi).
* Rangli tugmalar va custom emoji yangi Bot API imkoniyati; eski mijozlarda oddiy ko‘rinadi. Custom emoji uchun bot egasida Premium kerak (`.env` → `CUSTOM_EMOJI`).
* Tokenni hech kimga bermang va GitHub ga yuklamang (`.env` ni `.gitignore` ga qo‘shing).
