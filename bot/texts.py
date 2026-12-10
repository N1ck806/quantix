"""Bot copy in Russian, Uzbek and English."""
from __future__ import annotations

from html import escape

LANGUAGES = ("ru", "uz", "en")
DEFAULT_LANGUAGE = "ru"


TEXTS = {
    "ru": {
        "start_guest": (
            "👋 <b>Привет, {name}!</b>\n\n"
            "Я — бот <b>Quantix</b>. Помогу привязать аккаунт, открыть мини-приложение "
            "и войти на сайт.\n\n"
            "Начните с привязки аккаунта по номеру телефона — это займёт меньше минуты."
        ),
        "start_linked": (
            "👋 <b>С возвращением, {name}!</b>\n\n"
            "Аккаунт <b>{account}</b> привязан к Telegram. "
            "Откройте мини-приложение или войдите на сайт."
        ),
        "help": (
            "ℹ️ <b>Quantix — помощь</b>\n\n"
            "/start — главное меню\n"
            "/app — мини-приложение\n"
            "/login — войти на сайт\n"
            "/profile — профиль\n"
            "/status — статус привязки\n"
            "/language — язык\n"
            "/unlink — отвязать Telegram\n\n"
            "🔐 <b>Привязка:</b> «Привязать аккаунт» → «Поделиться номером» → подтвердить. "
            "Номер проверяется Telegram и не показывается публично.\n\n"
            "🔑 Можно также отправить 8-символьный код из настроек Quantix."
        ),
        "link_intro": (
            "🔐 <b>Привязка аккаунта</b>\n\n"
            "Нажмите кнопку ниже, чтобы поделиться номером телефона. "
            "Telegram подтвердит, что номер принадлежит вам.\n\n"
            "Если аккаунт с этим номером уже есть на Quantix, мы привяжем его. "
            "Если нет — предложим создать новый."
        ),
        "share_phone": "📱 Поделиться номером",
        "phone_received": "✅ Номер получен. Проверьте данные ниже.",
        "link_phone_wrong_user": (
            "⚠️ Этот контакт принадлежит другому пользователю Telegram. "
            "Отправьте свой номер через кнопку ниже."
        ),
        "link_phone_invalid": (
            "⚠️ Не удалось распознать номер. Нужен узбекский номер "
            "в формате +998 XX XXX XX XX. Попробуйте ещё раз."
        ),
        "link_confirm_existing": (
            "✅ <b>Проверьте привязку</b>\n\n"
            "Номер: <b>{phone}</b>\n"
            "Аккаунт: <b>{account}</b>\n\n"
            "Подтвердите, что хотите привязать этот Telegram к аккаунту Quantix."
        ),
        "link_confirm_create": (
            "🆕 <b>Аккаунт не найден</b>\n\n"
            "Номер: <b>{phone}</b>\n\n"
            "Аккаунта Quantix с этим номером пока нет. "
            "Создать новый аккаунт и привязать его к Telegram?\n\n"
            "<i>Пароль можно установить позже в мини-приложении.</i>"
        ),
        "confirm_button": "✅ Подтвердить",
        "cancel_button": "Отмена",
        "link_cancelled": "Привязка отменена.",
        "link_success_existing": (
            "🎉 <b>Готово!</b>\n\n"
            "Telegram привязан к аккаунту <b>{account}</b>.\n\n"
            "Теперь можно открыть мини-приложение или войти на сайт."
        ),
        "link_success_new": (
            "🎉 <b>Аккаунт создан!</b>\n\n"
            "Добро пожаловать в Quantix, <b>{name}</b>! "
            "Telegram привязан, номер подтверждён.\n\n"
            "Установите пароль в мини-приложении, чтобы входить на сайт и без Telegram."
        ),
        "link_chat_in_use": (
            "⚠️ Этот Telegram уже привязан к другому аккаунту Quantix. "
            "Сначала отвяжите его командой /unlink."
        ),
        "link_account_linked_elsewhere": (
            "⚠️ Этот аккаунт Quantix уже привязан к другому Telegram. "
            "Сначала отвяжите его на сайте в настройках."
        ),
        "link_already_linked": "✅ Этот Telegram уже привязан к аккаунту <b>{account}</b>.",
        "link_phone_exists": "⚠️ Аккаунт с этим номером уже существует. Начните привязку заново.",
        "link_code_invalid": (
            "❌ Код недействителен или истёк. Создайте новый код в настройках Quantix "
            "или привяжите аккаунт по номеру телефона."
        ),
        "link_code_success": "✅ Telegram привязан к аккаунту <b>{account}</b> по коду.",
        "link_code_prompt": (
            "🔑 Отправьте 8-символьный код из настроек Quantix "
            "(раздел «Контакты и привязки»)."
        ),
        "link_expired": "⌛ Запрос истёк. Начните привязку заново.",
        "link_not_found": "Запрос не найден. Начните привязку заново.",
        "link_processed": "Этот запрос уже обработан.",
        "link_remind_phone": (
            "Нажмите кнопку «Поделиться номером» ниже или отправьте /cancel."
        ),
        "login_link_text": (
            "🔗 <b>Вход на сайт Quantix</b>\n\n"
            "Одноразовая ссылка действует {minutes} мин. "
            "Откройте её в браузере — вы войдёте под аккаунтом <b>{account}</b>."
        ),
        "login_button": "Открыть Quantix",
        "app_text": (
            "📱 <b>Мини-приложение Quantix</b>\n\n"
            "Профиль, статистика, безопасность и быстрый вход на сайт — "
            "всё внутри Telegram."
        ),
        "app_button": "Открыть мини-приложение",
        "app_unavailable": (
            "Мини-приложение пока недоступно: не задан публичный HTTPS-адрес. "
            "Запустите проект через run.py."
        ),
        "profile_text": (
            "👤 <b>{name}</b>\n\n"
            "Телефон: <b>{phone}</b>\n"
            "Telegram: {telegram}\n"
            "Email: {email}\n"
            "Город: {city}\n"
            "С нами: {days} дн.\n"
            "Пароль: {password}\n\n"
            "Аккаунт Quantix: <code>#{user_id}</code>"
        ),
        "profile_not_linked": "Аккаунт ещё не привязан. Нажмите «Привязать аккаунт».",
        "status_text": (
            "📊 <b>Статус</b>\n\n"
            "Telegram: {telegram}\n"
            "Аккаунт: {account}\n"
            "Номер: {phone}\n"
            "Пароль: {password}"
        ),
        "status_linked": "привязан",
        "status_not_linked": "не привязан",
        "status_phone_verified": "подтверждён",
        "status_phone_not_verified": "не подтверждён",
        "status_password_set": "установлен",
        "status_password_not_set": "не установлен",
        "unlink_confirm": (
            "⚠️ <b>Отвязать Telegram?</b>\n\n"
            "Мини-приложение и вход через бота перестанут работать. "
            "Аккаунт Quantix и пароль останутся."
        ),
        "unlink_confirm_button": "Отвязать",
        "unlink_done": "Telegram отвязан от аккаунта Quantix.",
        "unlink_not_linked": "Этот Telegram не привязан к Quantix.",
        "unlink_cancelled": "Отвязка отменена.",
        "language_text": "🌐 <b>Язык интерфейса</b>\n\nВыберите язык бота и мини-приложения.",
        "language_changed": "✅ Язык изменён: <b>{language}</b>.",
        "language_name_ru": "Русский",
        "language_name_en": "English",
        "language_name_uz": "O'zbek",
        "main_menu": "Главное меню",
        "choose_action": "Выберите действие:",
        "unknown": "Не понял команду. Откройте /help или выберите действие в меню.",
        "error_generic": "Что-то пошло не так. Попробуйте ещё раз.",
        "not_private": "Бот работает в личных сообщениях.",
        "menu_profile": "👤 Профиль",
        "menu_login": "🔗 Войти на сайт",
        "menu_link": "🔐 Привязать аккаунт",
        "menu_app": "📱 Мини-приложение",
        "menu_language": "🌐 Язык",
        "menu_help": "ℹ️ Помощь",
        "menu_unlink": "🚪 Отвязать Telegram",
        "menu_status": "📊 Статус",
        "menu_site": "🌍 Открыть сайт",
        "menu_home": "← В меню",
        "login_unavailable": (
            "Публичный адрес сайта ещё не готов. Запустите проект через run.py "
            "и попробуйте снова."
        ),
        "login_failed": "Не удалось создать ссылку для входа.",
        "not_set": "не указан",
        "none": "—",
    },
    "en": {
        "start_guest": (
            "👋 <b>Hi, {name}!</b>\n\n"
            "I am the <b>Quantix</b> bot. I can link your account, open the mini app "
            "and sign you in to the site.\n\n"
            "Start by linking your account with your phone number — it takes less than a minute."
        ),
        "start_linked": (
            "👋 <b>Welcome back, {name}!</b>\n\n"
            "Account <b>{account}</b> is linked to Telegram. "
            "Open the mini app or sign in to the site."
        ),
        "help": (
            "ℹ️ <b>Quantix help</b>\n\n"
            "/start — main menu\n"
            "/app — mini app\n"
            "/login — sign in to the site\n"
            "/profile — profile\n"
            "/status — link status\n"
            "/language — language\n"
            "/unlink — unlink Telegram\n\n"
            "🔐 <b>Linking:</b> “Link account” → “Share number” → confirm. "
            "The number is verified by Telegram and never shown publicly.\n\n"
            "🔑 You can also send the 8-character code from Quantix settings."
        ),
        "link_intro": (
            "🔐 <b>Link your account</b>\n\n"
            "Tap the button below to share your phone number. "
            "Telegram will confirm that the number belongs to you.\n\n"
            "If a Quantix account with this number exists, we will link it. "
            "If not, we will offer to create a new one."
        ),
        "share_phone": "📱 Share phone number",
        "phone_received": "✅ Number received. Check the details below.",
        "link_phone_wrong_user": (
            "⚠️ This contact belongs to another Telegram user. "
            "Please share your own number using the button below."
        ),
        "link_phone_invalid": (
            "⚠️ Could not recognise the number. An Uzbek number in the format "
            "+998 XX XXX XX XX is required. Please try again."
        ),
        "link_confirm_existing": (
            "✅ <b>Check the link</b>\n\n"
            "Phone: <b>{phone}</b>\n"
            "Account: <b>{account}</b>\n\n"
            "Confirm that you want to link this Telegram to the Quantix account."
        ),
        "link_confirm_create": (
            "🆕 <b>Account not found</b>\n\n"
            "Phone: <b>{phone}</b>\n\n"
            "There is no Quantix account with this number yet. "
            "Create a new account and link it to Telegram?\n\n"
            "<i>You can set a password later in the mini app.</i>"
        ),
        "confirm_button": "✅ Confirm",
        "cancel_button": "Cancel",
        "link_cancelled": "Linking cancelled.",
        "link_success_existing": (
            "🎉 <b>Done!</b>\n\n"
            "Telegram is linked to <b>{account}</b>.\n\n"
            "You can now open the mini app or sign in to the site."
        ),
        "link_success_new": (
            "🎉 <b>Account created!</b>\n\n"
            "Welcome to Quantix, <b>{name}</b>! Telegram is linked and the number is confirmed.\n\n"
            "Set a password in the mini app to sign in to the site without Telegram."
        ),
        "link_chat_in_use": (
            "⚠️ This Telegram is already linked to another Quantix account. "
            "Unlink it first with /unlink."
        ),
        "link_account_linked_elsewhere": (
            "⚠️ This Quantix account is already linked to another Telegram. "
            "Unlink it on the site settings first."
        ),
        "link_already_linked": "✅ This Telegram is already linked to <b>{account}</b>.",
        "link_phone_exists": "⚠️ An account with this number already exists. Start linking again.",
        "link_code_invalid": (
            "❌ The code is invalid or expired. Create a new code in Quantix settings "
            "or link your account by phone number."
        ),
        "link_code_success": "✅ Telegram linked to <b>{account}</b> with the code.",
        "link_code_prompt": (
            "🔑 Send the 8-character code from Quantix settings "
            "(“Contacts and links”)."
        ),
        "link_expired": "⌛ The request has expired. Start linking again.",
        "link_not_found": "Request not found. Start linking again.",
        "link_processed": "This request has already been processed.",
        "link_remind_phone": "Tap “Share phone number” below or send /cancel.",
        "login_link_text": (
            "🔗 <b>Sign in to Quantix</b>\n\n"
            "The one-time link is valid for {minutes} min. "
            "Open it in your browser to sign in as <b>{account}</b>."
        ),
        "login_button": "Open Quantix",
        "app_text": (
            "📱 <b>Quantix mini app</b>\n\n"
            "Profile, stats, security and quick site sign-in — all inside Telegram."
        ),
        "app_button": "Open mini app",
        "app_unavailable": (
            "The mini app is not available yet: no public HTTPS URL is configured. "
            "Start the project with run.py."
        ),
        "profile_text": (
            "👤 <b>{name}</b>\n\n"
            "Phone: <b>{phone}</b>\n"
            "Telegram: {telegram}\n"
            "Email: {email}\n"
            "City: {city}\n"
            "With us: {days} days\n"
            "Password: {password}\n\n"
            "Quantix account: <code>#{user_id}</code>"
        ),
        "profile_not_linked": "The account is not linked yet. Tap “Link account”.",
        "status_text": (
            "📊 <b>Status</b>\n\n"
            "Telegram: {telegram}\n"
            "Account: {account}\n"
            "Phone: {phone}\n"
            "Password: {password}"
        ),
        "status_linked": "linked",
        "status_not_linked": "not linked",
        "status_phone_verified": "confirmed",
        "status_phone_not_verified": "not confirmed",
        "status_password_set": "set",
        "status_password_not_set": "not set",
        "unlink_confirm": (
            "⚠️ <b>Unlink Telegram?</b>\n\n"
            "The mini app and bot sign-in will stop working. "
            "Your Quantix account and password will remain."
        ),
        "unlink_confirm_button": "Unlink",
        "unlink_done": "Telegram has been unlinked from your Quantix account.",
        "unlink_not_linked": "This Telegram is not linked to Quantix.",
        "unlink_cancelled": "Unlinking cancelled.",
        "language_text": "🌐 <b>Interface language</b>\n\nChoose the language for the bot and mini app.",
        "language_changed": "✅ Language changed: <b>{language}</b>.",
        "language_name_ru": "Русский",
        "language_name_en": "English",
        "language_name_uz": "O'zbek",
        "main_menu": "Main menu",
        "choose_action": "Choose an action:",
        "unknown": "I did not understand that. Open /help or choose an action from the menu.",
        "error_generic": "Something went wrong. Please try again.",
        "not_private": "The bot works in private chats.",
        "menu_profile": "👤 Profile",
        "menu_login": "🔗 Sign in to the site",
        "menu_link": "🔐 Link account",
        "menu_app": "📱 Mini app",
        "menu_language": "🌐 Language",
        "menu_help": "ℹ️ Help",
        "menu_unlink": "🚪 Unlink Telegram",
        "menu_status": "📊 Status",
        "menu_site": "🌍 Open the site",
        "menu_home": "← Back to menu",
        "login_unavailable": (
            "The public site URL is not ready yet. Start the project with run.py "
            "and try again."
        ),
        "login_failed": "Could not create a sign-in link.",
        "not_set": "not set",
        "none": "—",
    },
    "uz": {
        "start_guest": (
            "👋 <b>Salom, {name}!</b>\n\n"
            "Men <b>Quantix</b> botiman. Akkauntni bog'lash, mini ilovani ochish va "
            "saytga kirishda yordam beraman.\n\n"
            "Akkauntni telefon raqami bilan bog'lashdan boshlang — bir daqiqadan kam vaqt oladi."
        ),
        "start_linked": (
            "👋 <b>Xush kelibsiz, {name}!</b>\n\n"
            "<b>{account}</b> akkaunti Telegram bilan bog'langan. "
            "Mini ilovani oching yoki saytga kiring."
        ),
        "help": (
            "ℹ️ <b>Quantix yordami</b>\n\n"
            "/start — asosiy menyu\n"
            "/app — mini ilova\n"
            "/login — saytga kirish\n"
            "/profile — profil\n"
            "/status — bog'lanish holati\n"
            "/language — til\n"
            "/unlink — Telegram'ni uzish\n\n"
            "🔐 <b>Bog'lash:</b> «Akkauntni bog'lash» → «Raqamni ulashish» → tasdiqlash. "
            "Raqam Telegram tomonidan tekshiriladi va ommaviy ko'rsatilmaydi.\n\n"
            "🔑 Quantix sozlamalaridagi 8 belgili kodni ham yuborishingiz mumkin."
        ),
        "link_intro": (
            "🔐 <b>Akkauntni bog'lash</b>\n\n"
            "Telefon raqamingizni ulashish uchun quyidagi tugmani bosing. "
            "Telegram raqam sizga tegishli ekanini tasdiqlaydi.\n\n"
            "Agar bu raqam bilan Quantix akkaunti mavjud bo'lsa, uni bog'laymiz. "
            "Aks holda yangisini yaratishni taklif qilamiz."
        ),
        "share_phone": "📱 Raqamni ulashish",
        "phone_received": "✅ Raqam qabul qilindi. Quyidagi ma'lumotlarni tekshiring.",
        "link_phone_wrong_user": (
            "⚠️ Bu kontakt boshqa Telegram foydalanuvchisiga tegishli. "
            "Quyidagi tugma orqali o'z raqamingizni yuboring."
        ),
        "link_phone_invalid": (
            "⚠️ Raqamni aniqlab bo'lmadi. +998 XX XXX XX XX formatidagi "
            "o'zbek raqami kerak. Qayta urinib ko'ring."
        ),
        "link_confirm_existing": (
            "✅ <b>Bog'lanishni tekshiring</b>\n\n"
            "Raqam: <b>{phone}</b>\n"
            "Akkaunt: <b>{account}</b>\n\n"
            "Bu Telegram'ni Quantix akkauntiga bog'lashni tasdiqlaysizmi?"
        ),
        "link_confirm_create": (
            "🆕 <b>Akkaunt topilmadi</b>\n\n"
            "Raqam: <b>{phone}</b>\n\n"
            "Bu raqam bilan Quantix akkaunti hali yo'q. "
            "Yangi akkaunt yaratib, Telegram bilan bog'laymizmi?\n\n"
            "<i>Parolni keyinroq mini ilovada o'rnatishingiz mumkin.</i>"
        ),
        "confirm_button": "✅ Tasdiqlash",
        "cancel_button": "Bekor qilish",
        "link_cancelled": "Bog'lash bekor qilindi.",
        "link_success_existing": (
            "🎉 <b>Tayyor!</b>\n\n"
            "Telegram <b>{account}</b> akkauntiga bog'landi.\n\n"
            "Endi mini ilovani oching yoki saytga kiring."
        ),
        "link_success_new": (
            "🎉 <b>Akkaunt yaratildi!</b>\n\n"
            "Quantix'ga xush kelibsiz, <b>{name}</b>! "
            "Telegram bog'landi, raqam tasdiqlandi.\n\n"
            "Saytga Telegram'siz kirish uchun mini ilovada parol o'rnating."
        ),
        "link_chat_in_use": (
            "⚠️ Bu Telegram boshqa Quantix akkauntiga bog'langan. "
            "Avval /unlink buyrug'i bilan uzing."
        ),
        "link_account_linked_elsewhere": (
            "⚠️ Bu Quantix akkaunti boshqa Telegram bilan bog'langan. "
            "Avval sayt sozlamalarida uzing."
        ),
        "link_already_linked": "✅ Bu Telegram allaqachon <b>{account}</b> akkauntiga bog'langan.",
        "link_phone_exists": "⚠️ Bu raqam bilan akkaunt allaqachon mavjud. Bog'lashni qaytadan boshlang.",
        "link_code_invalid": (
            "❌ Kod noto'g'ri yoki muddati tugagan. Quantix sozlamalarida yangi kod yarating "
            "yoki akkauntni telefon raqami bilan bog'lang."
        ),
        "link_code_success": "✅ Telegram kod orqali <b>{account}</b> akkauntiga bog'landi.",
        "link_code_prompt": (
            "🔑 Quantix sozlamalaridagi («Kontaktlar va bog'lanishlar») "
            "8 belgili kodni yuboring."
        ),
        "link_expired": "⌛ So'rov muddati tugadi. Bog'lashni qaytadan boshlang.",
        "link_not_found": "So'rov topilmadi. Bog'lashni qaytadan boshlang.",
        "link_processed": "Bu so'rov allaqachon ko'rib chiqilgan.",
        "link_remind_phone": "Quyidagi «Raqamni ulashish» tugmasini bosing yoki /cancel yuboring.",
        "login_link_text": (
            "🔗 <b>Quantix saytiga kirish</b>\n\n"
            "Bir martalik havola {minutes} daqiqa amal qiladi. "
            "Uni brauzerda oching — <b>{account}</b> akkaunti bilan kirasiz."
        ),
        "login_button": "Quantix'ni ochish",
        "app_text": (
            "📱 <b>Quantix mini ilovasi</b>\n\n"
            "Profil, statistika, xavfsizlik va saytga tez kirish — "
            "hammasi Telegram ichida."
        ),
        "app_button": "Mini ilovani ochish",
        "app_unavailable": (
            "Mini ilova hali mavjud emas: ommaviy HTTPS manzil berilmagan. "
            "Loyihani run.py orqali ishga tushiring."
        ),
        "profile_text": (
            "👤 <b>{name}</b>\n\n"
            "Telefon: <b>{phone}</b>\n"
            "Telegram: {telegram}\n"
            "Email: {email}\n"
            "Shahar: {city}\n"
            "Biz bilan: {days} kun\n"
            "Parol: {password}\n\n"
            "Quantix akkaunti: <code>#{user_id}</code>"
        ),
        "profile_not_linked": "Akkaunt hali bog'lanmagan. «Akkauntni bog'lash» tugmasini bosing.",
        "status_text": (
            "📊 <b>Holat</b>\n\n"
            "Telegram: {telegram}\n"
            "Akkaunt: {account}\n"
            "Raqam: {phone}\n"
            "Parol: {password}"
        ),
        "status_linked": "bog'langan",
        "status_not_linked": "bog'lanmagan",
        "status_phone_verified": "tasdiqlangan",
        "status_phone_not_verified": "tasdiqlanmagan",
        "status_password_set": "o'rnatilgan",
        "status_password_not_set": "o'rnatilmagan",
        "unlink_confirm": (
            "⚠️ <b>Telegram'ni uzasizmi?</b>\n\n"
            "Mini ilova va bot orqali kirish ishlamaydi. "
            "Quantix akkaunti va parol saqlanib qoladi."
        ),
        "unlink_confirm_button": "Uzish",
        "unlink_done": "Telegram Quantix akkauntidan uzildi.",
        "unlink_not_linked": "Bu Telegram Quantix'ga bog'lanmagan.",
        "unlink_cancelled": "Uzish bekor qilindi.",
        "language_text": "🌐 <b>Interfeys tili</b>\n\nBot va mini ilova tilini tanlang.",
        "language_changed": "✅ Til o'zgartirildi: <b>{language}</b>.",
        "language_name_ru": "Русский",
        "language_name_en": "English",
        "language_name_uz": "O'zbek",
        "main_menu": "Asosiy menyu",
        "choose_action": "Amalni tanlang:",
        "unknown": "Buyruqni tushunmadim. /help ni oching yoki menyudan amal tanlang.",
        "error_generic": "Nimadir xato ketdi. Qayta urinib ko'ring.",
        "not_private": "Bot shaxsiy chatlarda ishlaydi.",
        "menu_profile": "👤 Profil",
        "menu_login": "🔗 Saytga kirish",
        "menu_link": "🔐 Akkauntni bog'lash",
        "menu_app": "📱 Mini ilova",
        "menu_language": "🌐 Til",
        "menu_help": "ℹ️ Yordam",
        "menu_unlink": "🚪 Telegram'ni uzish",
        "menu_status": "📊 Holat",
        "menu_site": "🌍 Saytni ochish",
        "menu_home": "← Menyuga",
        "login_unavailable": (
            "Saytning ommaviy manzili hali tayyor emas. Loyihani run.py orqali "
            "ishga tushirib, qayta urinib ko'ring."
        ),
        "login_failed": "Kirish havolasini yaratib bo'lmadi.",
        "not_set": "ko'rsatilmagan",
        "none": "—",
    },
}


def normalize_language(value: str | None) -> str:
    value = (value or "").lower().split("-")[0]
    return value if value in LANGUAGES else DEFAULT_LANGUAGE


def language_name(lang: str) -> str:
    lang = normalize_language(lang)
    return TEXTS[lang]["language_name_" + lang]


def t(lang: str, key: str, **kwargs) -> str:
    lang = normalize_language(lang)
    text = TEXTS.get(lang, {}).get(key)
    if text is None:
        text = TEXTS[DEFAULT_LANGUAGE].get(key, key)
    if kwargs:
        safe = {name: escape(str(value)) if isinstance(value, str) else value for name, value in kwargs.items()}
        try:
            return text.format(**safe)
        except (KeyError, ValueError):
            return text
    return text
