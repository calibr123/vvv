from __future__ import annotations

# One visual language for every screen:
#
#   <emoji> <b>заголовок</b>
#   <i>подзаголовок</i>
#
#   <blockquote>строки данных, у каждой свой смайлик</blockquote>
#
#   <emoji> подсказка, что делать дальше
#
# Every emoji carries meaning: it names the field or the action. Nothing is
# sprinkled for decoration, and every block stays inside Telegram's HTML subset
# (<b>, <i>, <code>, <blockquote>) — anything else is shown as raw tags.

# Panel ------------------------------------------------------------------

MAIN = (
    "<b>{name}</b>\n"
    "<i>🎛 панель управления</i>\n"
    "\n"
    "<blockquote>"
    "🗂 сборок · <b>{builds}</b>\n"
    "🚀 запусков · <b>{runs}</b>\n"
    "📥 отчётов · <b>{uploads}</b>"
    "</blockquote>\n"
    "\n"
    "👇 <i>выбери раздел</i>"
)

MAIN_NO_BRAND = (
    "<b>🎛 Панель управления</b>\n"
    "<i>имя и описание ещё не заданы</i>\n"
    "\n"
    "<blockquote>"
    "🗂 сборок · <b>{builds}</b>\n"
    "🚀 запусков · <b>{runs}</b>\n"
    "📥 отчётов · <b>{uploads}</b>"
    "</blockquote>\n"
    "\n"
    "🎨 <i>открой <b>Брендинг</b> — поставить имя, описание и фото</i>"
)

# Branding ---------------------------------------------------------------

BRANDING = (
    "🎨 <b>Брендинг</b>\n"
    "<i>как бот выглядит для людей</i>\n"
    "\n"
    "<blockquote>"
    "🪪 имя · <b>{name}</b>\n"
    "📝 описание · {bio}\n"
    "🖼 фото на старте · {avatar}"
    "</blockquote>\n"
    "\n"
    "💡 <i>имя и описание уходят в бота сразу, фото висит над панелью после /start</i>"
)

BRAND_EMPTY = "—"

BRAND_ASK_NAME = (
    "✏️ <b>Имя бота</b>\n"
    "<i>до 64 символов</i>\n"
    "\n"
    "Пришли новое имя — оно станет профилем бота и заголовком панели.\n"
    "\n"
    "<blockquote>💡 например · <code>Ollie Panel</code></blockquote>"
)

BRAND_ASK_BIO = (
    "📝 <b>Описание</b>\n"
    "<i>до 512 символов</i>\n"
    "\n"
    "Пришли текст — его видно в профиле бота до нажатия «Старт».\n"
    "\n"
    "<blockquote>💡 например · <code>сборки, склейка, логи</code></blockquote>"
)

BRAND_ASK_AVATAR = (
    "🖼 <b>Фото на старте</b>\n"
    "<i>баннер над панелью</i>\n"
    "\n"
    "Пришли картинку — она станет тем кадром, который висит над меню после /start.\n"
    "\n"
    "<blockquote>📎 PNG · JPG · WebP или фото из галереи\n"
    "⚖️ до 10 МБ, любое соотношение</blockquote>"
)

BRAND_NAME_SAVED = "✅ <b>Имя сохранено</b>\n\n🪪 <b>{name}</b>{note}"
BRAND_BIO_SAVED = "✅ <b>Описание сохранено</b>{note}"
BRAND_AVATAR_SAVED = (
    "🖼 <b>Фото обновлено</b>\n"
    "\n"
    "Вот так панель выглядит при /start — рабочий экран ниже."
)
BRAND_AVATAR_RESET = "🗑 фото убрано — панель снова текстом"
BRAND_NAME_EMPTY = "✏️ пустое имя не подходит"
BRAND_BIO_EMPTY = "📝 пустое описание не подходит"
BRAND_BAD_IMAGE = "🖼 нужна картинка: фото или файл с изображением"
BRAND_TOO_BIG = "⚖️ картинка больше 10 МБ — пришли поменьше"
BRAND_TELEGRAM_REFUSED_NAME = (
    "\n\n⚠️ <i>Telegram не дал сменить имя: <code>{error}</code></i>"
)
BRAND_TELEGRAM_REFUSED_BIO = (
    "\n\n⚠️ <i>Telegram не дал сменить описание: <code>{error}</code></i>"
)
BRAND_TELEGRAM_NO_FILE = "⚠️ Telegram не отдал картинку: <code>{error}</code>"
BRAND_ADMIN_ONLY = "🎨 брендинг меняет только админ"

# Build ------------------------------------------------------------------

BUILD_MENU = (
    "🛠 <b>Сборка</b>\n"
    "<i>формат на выбор: exe · lnk · bat</i>\n"
    "\n"
    "<blockquote>"
    "⚙️ текущий C2 подставляется в конфиг\n"
    "🎨 своя иконка и имя файла\n"
    "📦 готовый файл выбранного формата сюда же в чат"
    "</blockquote>\n"
    "\n"
    "📁 <i>прошлые сборки — в <b>Мои сборки</b>, с числом запусков</i>"
)

BUILD_ASK_NAME = (
    "🛠 <b>Новая сборка</b>\n"
    "<i>шаг 1 из 3 — имя</i>\n"
    "\n"
    "Пришли имя файла: так будет называться сборка и метка в логах.\n"
    "\n"
    "<blockquote>💡 например · <code>invoice_2026</code></blockquote>"
)

BUILD_ASK_FORMAT = (
    "📦 <b>Формат сборки</b>\n"
    "<i>шаг 2 из 3 — что собираем</i>\n"
    "\n"
    "Выбери, какой файл получить в чат.\n"
    "\n"
    "<blockquote>"
    "💼 <b>EXE</b> — готовый exe с иконкой и конфигом\n"
    "🔗 <b>LNK</b> — ярлык: скачает exe с панели и запустит скрыто\n"
    "📄 <b>BAT</b> — bat-скрипт: то же самое через PowerShell"
    "</blockquote>"
)

BUILD_FORMAT_BAD = "📦 выбери формат кнопкой ниже: EXE, LNK или BAT"

BUILD_ASK_ICON = (
    "🖼 <b>Иконка сборки</b>\n"
    "<i>шаг 3 из 3</i>\n"
    "\n"
    "Пришли картинку — она станет иконкой собираемого exe.\n"
    "\n"
    "<blockquote>📎 PNG или JPG, лучше квадратная\n⏭ не нужна — жми «Без иконки»</blockquote>"
)

BUILD_ICON_BAD = "🖼 нужна картинка: PNG, JPG или файл с картинкой"
BUILD_ICON_TOO_BIG = "⚖️ картинка больше 8 МБ — пришли поменьше"
BUILD_PROGRESS = "🛠 <b>Сборка</b>\n\n<i>⏳ собираю {fmt}…</i>"

BUILD_DONE = (
    "✅ <b>Готово</b>\n"
    "\n"
    "<blockquote>"
    "🪪 имя · <b>{name}</b>\n"
    "🆔 id · <code>{id}</code>\n"
    "📦 формат · <b>{fmt}</b>\n"
    "⚖️ размер · {size}\n"
    "🎨 иконка · {icon}\n"
    "🌐 c2 · <code>{c2}</code>"
    "</blockquote>\n"
    "\n"
    "📎 файл ниже — отдавай как есть\n"
    "📊 запуски и отчёты придут в <b>Логи</b>"
)

# Shown when the address about to be baked into the exe does not answer. The
# build is not refused outright — the endpoint is sometimes fixed in a minute —
# but it never ships without the operator seeing why nothing will arrive.
BUILD_C2_WARN = (
    "🌐 <b>Эндпоинт не отвечает</b>\n"
    "<i>сборка уйдёт в пустоту</i>\n"
    "\n"
    "<blockquote>"
    "🔗 <code>{c2}</code>\n"
    "⚠️ {reason}"
    "</blockquote>\n"
    "\n"
    "📊 payload постучится три раза, а архив оставит в очереди до следующего\n"
    "запуска — но пока адрес мёртв, в чат не придёт ничего.\n"
    "\n"
    "👇 собрать всё равно или сначала починить c2"
)

BUILD_C2_STILL_DEAD = "🌐 адрес всё ещё не отвечает"
BUILD_C2_ALIVE = "✅ адрес отвечает — собираю"
BUILD_ADMIN_ONLY = "🛡 сборку подтверждает админ"

BUILD_FAILED = "⚠️ <b>Сборка не пошла</b>\n\n<code>{error}</code>"
BUILD_LIST_EMPTY = (
    "📁 <b>Мои сборки</b>\n"
    "\n"
    "<blockquote>🫙 пока пусто</blockquote>\n"
    "\n"
    "🛠 собери первую сборку в разделе <b>Сборка</b>"
)
BUILD_LIST_HEAD = (
    "📁 <b>Мои сборки</b>\n"
    "<i>жми на сборку — пришлю файл</i>\n"
    "\n"
)
BUILD_NOT_FOUND = "📁 сборка не найдена"
BUILD_FILE_GONE = "🗑 файл сборки удалён с диска"

BUILD_NO_GRABBER = (
    "⚠️ <b>Нет grabber.exe</b>\n"
    "\n"
    "Собери его:\n"
    "<code>cd stealer && cmake -S . -B build -G \"Visual Studio 17 2022\" -A x64 "
    "&& cmake --build build --config Release</code>"
)

# Merge ------------------------------------------------------------------

MERGE_INTRO = (
    "🧩 <b>Склейка</b>\n"
    "<i>твой файл снаружи, сборка внутри</i>\n"
    "\n"
    "<blockquote>"
    "📎 пришли файл — картинку, pdf, документ, чужой exe\n"
    "👀 снаружи он откроется как обычно\n"
    "🚀 нагрузка стартует рядом, в фоне\n"
    "📦 формат на выбор: PDF · EXE · LNK · BAT"
    "</blockquote>\n"
    "\n"
    "⚖️ <i>лимит Telegram на файл боту — 20 МБ</i>"
)

MERGE_PICK = (
    "🧩 <b>Склейка</b>\n"
    "<i>шаг 2 из 3 — что внутрь</i>\n"
    "\n"
    "<blockquote>📎 файл принят · <b>{name}</b> ({size})</blockquote>\n"
    "\n"
    "👇 выбери сборку"
)

MERGE_ASK_FORMAT = (
    "🧩 <b>Склейка</b>\n"
    "<i>шаг 3 из 3 — формат файла</i>\n"
    "\n"
    "<blockquote>"
    "📎 снаружи · <b>{name}</b>\n"
    "📦 внутри · <b>{build}</b>"
    "</blockquote>\n"
    "\n"
    "<blockquote>"
    "📄 <b>PDF</b> — обёртка PDF с запуском через Acrobat\n"
    "💼 <b>EXE</b> — склеенный exe как есть\n"
    "🔗 <b>LNK</b> — ярлык: скачает exe с панели и запустит скрыто\n"
    "📄 <b>BAT</b> — bat-скрипт: то же самое через PowerShell"
    "</blockquote>\n"
    "\n"
    "👇 выбери формат"
)

MERGE_BAD_FORMAT = "📦 выбери формат кнопкой ниже: PDF, EXE, LNK или BAT"

MERGE_DONE = (
    "✅ <b>Склейка готова</b>\n"
    "\n"
    "<blockquote>"
    "📎 снаружи · <b>{name}</b>\n"
    "📦 внутри · <b>{build}</b>\n"
    "📦 формат · <b>{fmt}</b>\n"
    "⚖️ размер · {size}"
    "</blockquote>\n"
    "\n"
    "👀 файл открывается как обычно, нагрузка стартует в фоне"
)

MERGE_NO_BUILDS = (
    "⚠️ <b>Сборок ещё нет</b>\n"
    "\n"
    "🛠 собери exe в разделе <b>Сборка</b> и возвращайся."
)

MERGE_NO_STUB = (
    "⚠️ <b>Нет stub.exe</b>\n"
    "\n"
    "Собери его:\n"
    "<code>cd tgbot/stub && cmake -S . -B build -G \"Visual Studio 17 2022\" -A x64 "
    "&& cmake --build build --config Release</code>"
)

MERGE_BAD_FILE = "📎 нужен файл документом — не текст и не фото"
MERGE_TOO_BIG = (
    "⚠️ <b>Слишком большой файл</b>\n"
    "\n"
    "<blockquote>"
    "📎 твой · <b>{size}</b>\n"
    "⚖️ лимит бота · <b>{limit}</b> на один файл"
    "</blockquote>"
)
MERGE_WORK = "🧩 <b>Склейка</b>\n\n<i>⏳ склеиваю…</i>"
MERGE_FAILED = "⚠️ <b>Склейка не пошла</b>\n\n<code>{error}</code>"
MERGE_NO_DOWNLOAD = (
    "⚠️ Telegram не отдал файл: <code>{error}</code>\n"
    "⚖️ лимит бота — {limit} на один файл"
)
MERGE_BAD_SELECT = "👇 выбери сборку кнопкой ниже"
MERGE_HOST_LOST = "📎 файл потерян, начни заново"
MERGE_NOT_FOUND = "📁 сборка не найдена"

# Logs -------------------------------------------------------------------

LOG_START = (
    "🚀 <b>Запуск</b>\n"
    "\n"
    "<blockquote>"
    "📦 сборка · <b>{label}</b>\n"
    "🆔 id · <code>{build}</code>\n"
    "💻 машина · <code>{host}</code>\n"
    "👤 пользователь · <code>{user}</code>\n"
    "🕒 время · {time}"
    "</blockquote>"
)

LOG_UPLOAD = (
    "📦 <b>Снято</b>\n"
    "\n"
    "<blockquote>"
    "📦 сборка · <b>{label}</b>\n"
    "🆔 id · <code>{build}</code>\n"
    "💻 машина · <code>{host}</code>\n"
    "👤 пользователь · <code>{user}</code>\n"
    "⚖️ размер · {size}\n"
    "🕒 время · {time}"
    "</blockquote>\n"
    "\n"
    "🗜 архив с папками данных — файлом ниже"
)

LOGS_HEAD = (
    "📊 <b>Логи</b>\n"
    "<i>свежие сверху</i>\n"
    "\n"
)
LOGS_EMPTY = (
    "📊 <b>Логи</b>\n"
    "\n"
    "<blockquote>🫙 тихо</blockquote>\n"
    "\n"
    "🚀 как только сборка запустится или пришлёт данные — всё появится здесь"
)
LOG_LINE = "{icon} <b>{event}</b> · {host}\\{user} · <code>{time}</code>\n"
LOG_DETAIL = "   └ <code>{text}</code>\n\n"

LOG_PERCENT_WORKER = (
    "\n\n🤝 <b>под процентами</b> · воркер {who}\n"
    "👇 жми «Принять» — лог закрепится за тобой, воркеру уйдёт уведомление"
)
LOG_PERCENT_START = "\n\n🤝 воркер {who}"

# What a worker under percent gets: the launch line only. Files and the card are
# the admin's business, the worker just needs to know his build went live.
WORKER_START = (
    "🚀 <b>Сборка запустилась</b>\n"
    "\n"
    "<blockquote>"
    "📦 сборка · <b>{label}</b>\n"
    "💻 машина · <code>{host}</code>\n"
    "🕒 время · {time}"
    "</blockquote>\n"
    "\n"
    "📥 файлы уходят админу — тебе приходит только запуск"
)

LOG_TAKEN_HEAD = (
    "📦 <b>Снято</b>\n"
    "\n"
    "<blockquote>"
    "🛡 взял · {admin}\n"
    "🕒 время · {time}"
    "</blockquote>"
)
LOG_TAKEN_ALREADY = "🤝 лог уже взят — {admin}"
LOG_TAKEN_DONE = "✅ лог твой, воркеру ушло"
LOG_TAKEN_MISSING = "📊 лог не найден"
LOG_TAKEN_NOT_PERCENT = "📊 это не лог под процентами"
LOG_TAKEN_ADMIN_ONLY = "🛡 лог забирает только админ"
LOG_ARCHIVE_GONE = "🗑 архив с диска уже удалён"
LOG_NOT_FOUND = "📊 лог не найден"
LOG_STALE = "📊 кнопка устарела"
LOG_SENT = "📤 отправлено"
LOG_DIGEST_FAILED = "⚠️ не собралось: {error}"
LOG_PART_FAILED = "⚠️ не отправилось {name}: {error}"

# Access (join requests) -------------------------------------------------

# Shown to anyone the panel has not admitted yet — before the request, while it
# waits, and after a rejection. An approved user never sees it.
ACCESS_SALE = (
    "🛒 <b>Купить доступ к боту</b>\n"
    "\n"
    "<blockquote>"
    "💬 писать · @teausd\n"
    "💬 писать · @PerooRami"
    "</blockquote>\n"
    "\n"
)

ACCESS_INTRO = (
    "🔒 <b>Доступ по заявке</b>\n"
    "<i>бот закрыт, пускают по одобрению</i>\n"
    "\n"
    "<blockquote>"
    "📨 жми кнопку ниже — заявка сразу уйдёт админам\n"
    "✅ как только её примут, откроется панель"
    "</blockquote>"
)

ACCESS_PENDING = (
    "⏳ <b>Заявка на рассмотрении</b>\n"
    "\n"
    "<blockquote>"
    "🆔 твой id · <code>{user_id}</code>\n"
    "🕒 подана · {when}\n"
    "📌 статус · <i>ждём админа</i>"
    "</blockquote>\n"
    "\n"
    "🔔 ответ придёт сюда же — или просто жми /start"
)

ACCESS_SENT = (
    "📨 <b>Заявка отправлена</b>\n"
    "\n"
    "<blockquote>"
    "🆔 твой id · <code>{user_id}</code>\n"
    "📌 статус · <i>ждём админа</i>"
    "</blockquote>\n"
    "\n"
    "🔔 ответ придёт сюда же, присылать больше ничего не нужно"
)

ACCESS_REJECTED = (
    "⛔ <b>Заявка отклонена</b>\n"
    "\n"
    "<blockquote>"
    "🆔 твой id · <code>{user_id}</code>\n"
    "🕒 решение · {when}"
    "</blockquote>\n"
    "\n"
    "🔁 если это ошибка — подай заново"
)

ACCESS_USER_REJECTED = (
    "⛔ <b>Заявка отклонена</b>\n"
    "\n"
    "🔁 если считаешь, что это ошибка — подай заново: /start"
)

ACCESS_USER_PERCENT = (
    "🤝 <b>Вы были приняты под проценты!</b>\n"
    "\n"
    "<blockquote>"
    "📊 расклад · <b>70/30 в сторону воркера</b>\n"
    "🛠 сборки и склейка открыты\n"
    "📤 логи уходят админам автоматически"
    "</blockquote>\n"
    "\n"
    "👇 панель уже ниже"
)

WORKER_LOG_TAKEN = (
    "✅ <b>Ваш лог был взят</b>\n"
    "\n"
    "<blockquote>"
    "🛡 взял · {admin}\n"
    "📌 статус · <b>вбиваем</b>"
    "</blockquote>"
)

WORKER_LOG_TAKEN_UNREACHABLE = (
    "⚠️ <b>Воркеру не доставлено</b>\n"
    "\n"
    "👤 {who} не открывал бота — уведомление про взятый лог не ушло."
)

ACCESS_UNREACHABLE = (
    "⚠️ <b>Не доставлено</b>\n"
    "\n"
    "👤 {who} не открывал бота — написать ему нельзя, пока он сам не нажмёт /start.\n"
    "✅ решение сохранено."
)

ACCESS_ALREADY = "✅ доступ уже открыт"

ACCESS_CARD = (
    "📨 <b>Новая заявка</b>\n"
    "<i>кто-то просится в бота</i>\n"
    "\n"
    "<blockquote>"
    "👤 {who}\n"
    "🕒 подана · {when}"
    "</blockquote>\n"
    "\n"
    "👇 принять, принять под проценты или отклонить"
)

ACCESS_CARD_PERCENT_TAG = "\n\n🤝 <i>принят под проценты · 70/30 в сторону воркера</i>"

ACCESS_CARD_DECIDED = (
    "📨 <b>Заявка</b>\n"
    "\n"
    "<blockquote>👤 {who}</blockquote>\n"
    "\n"
    "📌 решение · <b>{status}</b>\n"
    "🛡 разобрал · <code>{admin}</code>"
)

ACCESS_LIST = (
    "👥 <b>Доступ</b>\n"
    "<i>кто просится и кто уже внутри</i>\n"
    "\n"
    "<blockquote>"
    "⏳ ждёт · <b>{pending}</b>\n"
    "✅ открыт · <b>{approved}</b>\n"
    "🤝 под процентами · <b>{percent}</b>\n"
    "⛔ отклонено · <b>{rejected}</b>"
    "</blockquote>\n"
    "\n"
    "👇 жми на заявку — карточка с решением"
)

ACCESS_EMPTY = (
    "👥 <b>Доступ</b>\n"
    "\n"
    "<blockquote>🫙 заявок нет</blockquote>\n"
    "\n"
    "🔔 всё, что придёт, появится здесь и прилетит уведомлением"
)

# Appended when the pending list needs more than one screen — after a restore
# from a backup the queue can be long.
ACCESS_LIST_PAGE = "\n\n📄 страница · <b>{page}/{pages}</b>"

ACCESS_ADMIN_ONLY = "🛡 заявки разбирает только админ"
ACCESS_NOT_FOUND = "🔍 заявка не найдена"
ACCESS_DECIDED = "✅ готово"
ACCESS_ALREADY_SENT = "📨 заявка уже отправлена"
ACCESS_SENT_TOAST = "✅ заявка отправлена"
ACCESS_GATE_CLOSED = "🔒 доступ по заявке — жми /start"

ACCESS_STATUS_RU = {
    "pending": "ждёт решения",
    "approved": "открыт",
    "percent": "принят под проценты",
    "rejected": "отклонён",
    "banned": "забанен",
    "none": "не подавал заявку",
}

# Users (admin panel) ----------------------------------------------------

USERS_LIST = (
    "🛡 <b>Юзеры</b>\n"
    "<i>сначала бан и заявки, дальше остальные</i>\n"
    "\n"
    "<blockquote>"
    "👥 всего · <b>{total}</b>\n"
    "⛔ в бане · <b>{banned}</b>\n"
    "📄 страница · <b>{page}</b> из <b>{pages}</b>"
    "</blockquote>\n"
    "\n"
    "👇 жми на человека — карточка с киком и баном"
)

USERS_EMPTY = (
    "🛡 <b>Юзеры</b>\n"
    "\n"
    "<blockquote>🫙 бот ещё никого не видел</blockquote>\n"
    "\n"
    "🔔 как только кто-то нажмёт /start — он появится здесь"
)

USERS_CARD = (
    "🛡 <b>Карточка</b>\n"
    "\n"
    "<blockquote>"
    "👤 {who}\n"
    "🆔 <code>{user_id}</code>\n"
    "📌 статус · <b>{status}</b>"
    "</blockquote>\n"
    "\n"
    "👇 кик снимает доступ, бан закрывает вход совсем"
)

USERS_KICKED = (
    "👋 <b>Кикнут</b>\n"
    "\n"
    "<blockquote>"
    "👤 {who}\n"
    "📌 доступ снят · заявку надо подавать заново"
    "</blockquote>"
)

USERS_BANNED = (
    "⛔ <b>Забанен</b>\n"
    "\n"
    "<blockquote>"
    "👤 {who}\n"
    "📌 вход закрыт · /start больше ничего не откроет"
    "</blockquote>"
)

USERS_UNBANNED = (
    "✅ <b>Разбанен</b>\n"
    "\n"
    "<blockquote>"
    "👤 {who}\n"
    "📌 снова может подать заявку"
    "</blockquote>"
)

USERS_ADMIN_ONLY = "🛡 юзеров смотрит только админ"
USERS_NOT_FOUND = "🔍 юзер не найден"
USERS_SELF = "🛡 себя кикнуть или забанить нельзя"
USERS_ADMIN_TARGET = "🛡 другого админа не трогаем — сначала сними его из ADMIN_IDS"
USERS_STALE = "🕸 кнопка устарела — открой /start"

USERS_KICKED_TOAST = "👋 кикнут, уведомление ушло"
USERS_KICKED_NO_NOTIFY = "👋 кикнут, но бот ему не пишет (не открывал /start)"
USERS_BANNED_TOAST = "⛔ забанен, уведомление ушло"
USERS_BANNED_NO_NOTIFY = "⛔ забанен, но бот ему не пишет (не открывал /start)"
USERS_UNBANNED_TOAST = "✅ разбанен"

USER_KICKED_NOTICE = (
    "👋 <b>Доступ закрыт</b>\n"
    "\n"
    "🛡 админ снял доступ. Если это ошибка — подай заявку заново: /start"
)
USER_BANNED_NOTICE = (
    "⛔ <b>Вы забанены</b>\n"
    "\n"
    "🛡 доступ к боту закрыт админом."
)

ACCESS_BANNED = (
    "⛔ <b>Доступ забанен</b>\n"
    "\n"
    "<blockquote>📌 вход закрыт админом\n"
    "🔒 заявку подать нельзя</blockquote>"
)
ACCESS_BANNED_ALERT = "⛔ доступ забанен"

# Broadcast --------------------------------------------------------------

MM_ADMIN_ONLY = "🛡 рассылку делает только админ"
MM_NEED_TEXT = (
    "📣 <b>Рассылка</b>\n"
    "\n"
    "Пришли текст вместе с командой:\n"
    "<code>/mm ваш текст</code>"
)
MM_DONE = (
    "📣 <b>Рассылка ушла</b>\n"
    "\n"
    "<blockquote>"
    "👥 получателей · <b>{total}</b>\n"
    "✅ дошло · <b>{delivered}</b>\n"
    "⚠️ не дошло · <b>{failed}</b>"
    "</blockquote>"
)

# Mailer -----------------------------------------------------------------

MAIL_INTRO = (
    "✉️ <b>Мейлер</b>\n"
    "<i>SMTP-аккаунты и рассылки с панели</i>\n"
    "\n"
    "<blockquote>"
    "➕ <b>Аккаунт</b> — SMTP или HTTP API: Resend, Brevo\n"
    "📝 <b>Новая рассылка</b> — тема, текст, список адресов\n"
    "🧪 <b>Тест-письмо</b> — проверить аккаунт себе на ящик\n"
    "🕘 <b>История</b> — последние кампании и их счёт"
    "</blockquote>\n"
    "\n"
    "📎 <i>адресатов можно прислать текстом или .txt-файлом</i>"
)

MAIL_EMPTY = (
    "✉️ <b>Мейлер</b>\n"
    "\n"
    "<blockquote>🫙 аккаунтов пока нет</blockquote>\n"
    "\n"
    "➕ <i>жми «Аккаунт» — SMTP-ящик или HTTP API (Resend/Brevo)</i>"
)

MAIL_EMPTY_WORKER = (
    "✉️ <b>Мейлер</b>\n"
    "\n"
    "<blockquote>🫙 почт для рассылки пока нет</blockquote>\n"
    "\n"
    "⏳ <i>попроси админа добавить почту — с неё можно будет рассылать</i>"
)

MAIL_ADMIN_ONLY = "✉️ почты добавляет, проверяет и удаляет только админ"

MAIL_ASK_PROVIDER = (
    "✉️ <b>Аккаунт для рассылки</b>\n"
    "<i>выбери, как отправлять письма</i>\n"
    "\n"
    "<blockquote>"
    "📡 <b>SMTP</b> — свой ящик: хост, порт, логин, пароль приложения\n"
    "⚡ <b>Resend API</b> — HTTPS-API, без SMTP-портов\n"
    "📮 <b>Brevo API</b> — HTTPS-API, без SMTP-портов"
    "</blockquote>\n"
    "\n"
    "🔌 API ходит через 443 — работает там, где хостинг режет SMTP."
)

MAIL_ASK_API_KEY = (
    "⚡ <b>{provider}</b>\n"
    "<i>шаг 1/3 — API-ключ</i>\n"
    "\n"
    "Вставь ключ из личного кабинета {provider}.\n"
    "\n"
    "<blockquote>"
    "🔑 Resend · <code>resend.com/api-keys</code> → Create API Key\n"
    "🔑 Brevo · <code>app.brevo.com</code> → SMTP & API → API keys\n"
    "🔒 сообщение с ключом бот удалит из чата"
    "</blockquote>"
)

MAIL_ASK_API_FROM = (
    "⚡ <b>{provider}</b>\n"
    "<i>шаг 2/3 — адрес отправителя</i>\n"
    "\n"
    "С какого адреса уходят письма? Он должен быть подтверждён в {provider} "
    "(verified domain или verified sender).\n"
    "\n"
    "<blockquote>💡 например · <code>no-reply@example.com</code></blockquote>"
)

MAIL_ASK_API_FROM_NAME = (
    "⚡ <b>{provider}</b>\n"
    "<i>шаг 3/3 — имя отправителя</i>\n"
    "\n"
    "Что показывать в поле «От кого». Можно пропустить.\n"
    "\n"
    "<blockquote>💡 например · <code>Support</code> · <code>Billing</code></blockquote>"
)

MAIL_BAD_API_KEY = "⚠️ ключ пустой или длиннее 512 символов"

MAIL_API_ACCOUNT_SAVED = (
    "✅ <b>{provider} — аккаунт добавлен</b>\n"
    "\n"
    "<blockquote>"
    "📨 от кого · {sender}\n"
    "🆔 id · <code>{id}</code>"
    "</blockquote>\n"
    "\n"
    "🧪 <i>жми «Тест-письмо» — проверю ключ и отправителя</i>"
)

MAIL_API_CARD = (
    "⚡ <b>{provider}</b>\n"
    "\n"
    "<blockquote>"
    "🔌 протокол · HTTP API (443)\n"
    "🔑 ключ · <code>{masked}</code>\n"
    "📨 от кого · {sender}\n"
    "🆔 id · <code>{id}</code>"
    "</blockquote>\n"
    "\n"
    "🧪 <i>тест пришлёт письмо на адрес отправителя</i>"
)

MAIL_ASK_HOST = (
    "✉️ <b>SMTP-аккаунт</b>\n"
    "<i>шаг 1/6 — хост</i>\n"
    "\n"
    "Адрес SMTP-сервера без порта.\n"
    "\n"
    "<blockquote>💡 например · <code>smtp.gmail.com</code> · "
    "<code>smtp.yandex.ru</code> · <code>smtp.mail.ru</code></blockquote>"
)

MAIL_BAD_HOST = "⚠️ хост не похож на домен: дай адрес вида <code>smtp.example.com</code>"

MAIL_ASK_PORT = (
    "✉️ <b>SMTP-аккаунт</b>\n"
    "<i>шаг 2/6 — порт</i>\n"
    "\n"
    "Порт SMTP-сервера — число от 1 до 65535.\n"
    "\n"
    "<blockquote>💡 обычно · <code>465</code> для SSL · <code>587</code> для STARTTLS</blockquote>"
)

MAIL_BAD_PORT = "⚠️ нужен порт числом: <code>465</code>, <code>587</code> или <code>25</code>"

MAIL_ASK_LOGIN = (
    "✉️ <b>SMTP-аккаунт</b>\n"
    "<i>шаг 3/6 — логин</i>\n"
    "\n"
    "Логин SMTP — обычно это полный адрес ящика.\n"
    "\n"
    "<blockquote>💡 например · <code>user@example.com</code></blockquote>"
)

MAIL_ASK_PASSWORD = (
    "✉️ <b>SMTP-аккаунт</b>\n"
    "<i>шаг 4/6 — пароль</i>\n"
    "\n"
    "Пароль ящика или пароль приложения (для Gmail/Yandex с 2FA — именно "
    "пароль приложения).\n"
    "\n"
    "<blockquote>🔒 сообщение с паролем бот удалит из чата</blockquote>"
)

MAIL_ASK_SECURE = (
    "✉️ <b>SMTP-аккаунт</b>\n"
    "<i>шаг 5/6 — шифрование</i>\n"
    "\n"
    "Как соединяться с сервером.\n"
    "\n"
    "<blockquote>"
    "🔐 <b>SSL/TLS</b> — порт 465\n"
    "🔐 <b>STARTTLS</b> — порт 587\n"
    "📭 <b>без шифрования</b> — порт 25, только для локального релея"
    "</blockquote>"
)

MAIL_ASK_FROM = (
    "✉️ <b>SMTP-аккаунт</b>\n"
    "<i>шаг 6/6 — от кого</i>\n"
    "\n"
    "Адрес в поле «От кого». Пусто — подставлю логин.\n"
    "\n"
    "<blockquote>💡 например · <code>no-reply@example.com</code></blockquote>"
)

MAIL_ASK_FROM_NAME = (
    "✉️ <b>SMTP-аккаунт</b>\n"
    "<i>имя отправителя</i>\n"
    "\n"
    "Что показывать в поле «От кого» вместо голого адреса.\n"
    "\n"
    "<blockquote>💡 например · <code>Support</code> · <code>Billing</code></blockquote>"
)

MAIL_BAD_EMAIL = "⚠️ не похоже на адрес: нужен вид <code>name@example.com</code>"
MAIL_BAD_FROM_NAME = "⚠️ имя отправителя — одной строкой, до 64 символов"

MAIL_ACCOUNT_SAVED = (
    "✅ <b>SMTP-аккаунт добавлен</b>\n"
    "\n"
    "<blockquote>"
    "🌐 хост · <code>{host}:{port}</code>\n"
    "🔐 шифрование · <b>{secure}</b>\n"
    "👤 логин · <code>{login}</code>\n"
    "📨 от кого · {sender}\n"
    "🆔 id · <code>{id}</code>"
    "</blockquote>\n"
    "\n"
    "🧪 <i>жми «Тест-письмо» — проверю ящик до рассылки</i>"
)

MAIL_ACCOUNT_CARD = (
    "✉️ <b>SMTP-аккаунт</b>\n"
    "\n"
    "<blockquote>"
    "🌐 хост · <code>{host}:{port}</code>\n"
    "🔐 шифрование · <b>{secure}</b>\n"
    "👤 логин · <code>{login}</code>\n"
    "🔑 пароль · <code>{masked}</code>\n"
    "📨 от кого · {sender}\n"
    "🆔 id · <code>{id}</code>"
    "</blockquote>\n"
    "\n"
    "🧪 <i>тест пришлёт письмо на твой ящик</i>"
)

MAIL_ACCOUNT_DELETED = "🗑 Аккаунт удалён"

MAIL_TEST_SENDING = "🧪 <i>шлю тестовое письмо на {to}…</i>"
MAIL_TEST_OK = "✅ <b>Тест прошёл</b>\n\n<blockquote>📬 письмо ушло на <code>{to}</code></blockquote>"
MAIL_TEST_FAIL = "⚠️ <b>Тест не прошёл</b>\n\n<blockquote><code>{error}</code></blockquote>"

MAIL_NEW_ACCOUNT_NEEDED = "✉️ сначала добавь аккаунт для рассылки"

MAIL_NEW_ACCOUNT_NEEDED_WORKER = "✉️ почт для рассылки пока нет — попроси админа добавить почту"

MAIL_PICK_ACCOUNT = (
    "📝 <b>Новая рассылка</b>\n"
    "<i>шаг 1/5 — с какого аккаунта</i>\n"
    "\n"
    "👇 выбери аккаунт отправителя"
)

MAIL_ASK_SUBJECT = (
    "📝 <b>Новая рассылка</b>\n"
    "<i>шаг 2/5 — тема письма</i>\n"
    "\n"
    "Тема — одной строкой.\n"
    "\n"
    "<blockquote>💡 например · <code>Invoice #4821 — payment reminder</code></blockquote>"
)

MAIL_ASK_BODY = (
    "📝 <b>Новая рассылка</b>\n"
    "<i>шаг 3/5 — текст письма</i>\n"
    "\n"
    "Пришли текст письма одним сообщением. Переносы строк сохранятся, "
    "ссылки в HTML-версии станут кликабельными.\n"
    "\n"
    "<blockquote>📎 если это готовый текст — вставляй как есть</blockquote>"
)

MAIL_ASK_RECIPIENTS = (
    "📝 <b>Новая рассылка</b>\n"
    "<i>шаг 4/5 — получатели</i>\n"
    "\n"
    "Пришли адреса одним сообщением или .txt-файлом — по одному в строке, "
    "через запятую или как угодно, я вытащу все.\n"
    "\n"
    "<blockquote>⚖️ лимит · <b>{limit}</b> адресов на кампанию\n"
    "🧹 дубли уберу сам</blockquote>"
)

MAIL_RECIPIENTS_BAD = "⚠️ получатели не разобраны: не нашлось ни одного адреса вида <code>name@example.com</code>"
MAIL_RECIPIENTS_TOO_BIG = "⚠️ файл получателей больше 2 МБ — пришли список частями"
MAIL_BAD_FILE = "📎 нужен .txt-файл документом или текст сообщением"

MAIL_CONFIRM = (
    "📝 <b>Проверь рассылку</b>\n"
    "\n"
    "<blockquote>"
    "✉️ аккаунт · <code>{account}</code>\n"
    "📨 тема · <b>{subject}</b>\n"
    "👥 получателей · <b>{count}</b>{trimmed}\n"
    "📝 текст · {preview}"
    "</blockquote>\n"
    "\n"
    "👇 жми «Отправить» — письма пойдут по списку с паузой <b>{delay}</b> c"
)

MAIL_CONFIRM_TRIMMED = " <i>(отрезано от {total})</i>"

MAIL_SENDING = (
    "⏳ <b>Рассылка идёт</b>\n"
    "\n"
    "<blockquote>"
    "📨 тема · <b>{subject}</b>\n"
    "📊 отправлено · <b>{sent}</b> из <b>{total}</b>\n"
    "⚠️ ошибок · <b>{failed}</b>"
    "</blockquote>"
)

MAIL_DONE = (
    "✅ <b>Рассылка завершена</b>\n"
    "\n"
    "<blockquote>"
    "🎯 <b>{total}</b> получателей\n"
    "📬 дошло · <b>{sent}</b>\n"
    "⚠️ не дошло · <b>{failed}</b>\n"
    "🧾 кампания · <code>#{campaign}</code>"
    "</blockquote>\n"
    "\n"
    "🕘 <i>итог сохранён в истории</i>"
)

MAIL_STOPPED = (
    "⏹ <b>Рассылка остановлена</b>\n"
    "\n"
    "<blockquote>"
    "📬 дошло · <b>{sent}</b> из <b>{total}</b>\n"
    "⚠️ ошибок · <b>{failed}</b>\n"
    "🧾 кампания · <code>#{campaign}</code>"
    "</blockquote>"
)

MAIL_HISTORY_HEAD = (
    "🕘 <b>История рассылок</b>\n"
    "<i>последние {count} кампаний</i>\n"
    "\n"
)
MAIL_HISTORY_EMPTY = (
    "🕘 <b>История рассылок</b>\n"
    "\n"
    "<blockquote>🫙 кампаний ещё не было</blockquote>"
)
MAIL_HISTORY_LINE = (
    "<blockquote>"
    "📨 <b>{subject}</b>\n"
    "📊 дошло · {sent}/{total} · ⚠️ {failed}\n"
    "🕒 {when} · 🧾 <code>#{id}</code>"
    "</blockquote>"
)
MAIL_STALE = "🕸 кнопка устарела — открой мейлер заново"

# Refinery (auto handler) ------------------------------------------------

REF_SCREEN = (
    "🧪 <b>Авто-отрабочик</b>\n"
    "<i>каждый новый лог разбирается сам</i>\n"
    "\n"
    "<blockquote>"
    "🤖 авто-отработка · <b>{enabled}</b>\n"
    "📣 рассылка по токенам · <b>{spread}</b>\n"
    "💬 текст рассылки · {text}\n"
    "🔗 ссылка · {link}\n"
    "👥 лимит на токен · <b>{limit}</b>"
    "</blockquote>\n"
    "\n"
    "<blockquote>"
    "📦 из архива берутся токены Discord, куки Facebook, Discord и все "
    "остальные; паста уходит в чат лога. При включённой рассылке каждый "
    "живой токен пишет текст друзьям (или в каналы гильдий, если друзей нет)."
    "</blockquote>"
)

REF_ON = "вкл"
REF_OFF = "выкл"
REF_EMPTY = "<i>— не задано —</i>"
REF_ADMIN_ONLY = "🧪 отрабочик настраивает только админ"
REF_ASK_TEXT = (
    "💬 <b>Текст рассылки</b>\n"
    "\n"
    "Что пишут токены друзьям. Ссылка из настроек добавится отдельной строкой.\n"
    "\n"
    "<blockquote>💡 например · <code>забирай бесплатный нитро тут</code>\n"
    "✖️ «-» — очистить текст</blockquote>"
)
REF_ASK_LINK = (
    "🔗 <b>Ссылка в рассылке</b>\n"
    "\n"
    "URL, который добавится к тексту рассылки.\n"
    "\n"
    "<blockquote>💡 например · <code>https://example.com/file.exe</code>\n"
    "✖️ «-» — убрать ссылку</blockquote>"
)
REF_ASK_LIMIT = (
    "👥 <b>Лимит на токен</b>\n"
    "\n"
    "Сколько сообщений один токен отправит за одну отработку (1–100).\n"
    "\n"
    "<blockquote>💡 безопасно · <code>20</code></blockquote>"
)
REF_BAD_LINK = "⚠️ нужна ссылка вида <code>http://…</code> или <code>https://…</code>"
REF_BAD_LIMIT = "⚠️ нужно число от 1 до 100"

# Anon offer --------------------------------------------------------------

# The public offer screen is rendered in the language picked in the admin
# settings, so every locale carries the same blocks: offer, accepted, declined.
# Placeholders are already HTML-escaped by the handler.

ANON_CFG = (
    "⚙️ <b>Анон · настройки</b>\n"
    "<i>оффер анонимного номера в Telegram</i>\n"
    "\n"
    "<blockquote>"
    "👛 кошелёк · {wallet}\n"
    "🌐 язык · {lang}\n"
    "💵 цена · <b>${price}</b>\n"
    "📱 номер · {number}"
    "</blockquote>\n"
    "\n"
    "👇 жми на поле — пришлю новое значение"
)

ANON_CFG_EMPTY = "<i>— не задано —</i>"
ANON_ADMIN_ONLY = "🛡 настройки Анона меняет только админ"

# Buyer-owned Anon settings: unlocked by an accepted offer, rendered above the
# admin defaults. The panel chrome stays Russian; the offer itself follows the
# buyer's picked language (ru, en, japan, china).
ANON_MY_CFG = (
    "⚙️ <b>Анон · мои настройки</b>\n"
    "<i>доступ куплен — эти поля подставляются в твой оффер</i>\n"
    "\n"
    "<blockquote>"
    "👛 кошелёк · {wallet}\n"
    "🌐 язык · {lang}\n"
    "💵 цена · <b>${price}</b>\n"
    "📱 номер · {number}"
    "</blockquote>\n"
    "\n"
    "👇 жми на поле — сохраню лично для тебя, «-» вернёт значение админа"
)
ANON_MY_EMPTY = "<i>как у админа</i>"
ANON_MY_LANGS = (
    "🌐 <b>Мой язык Анона</b>\n"
    "<i>ru · en · japan · china</i>\n"
    "\n"
    "Каким языком бот пишет оффер и ответ на него лично тебе.\n"
    "\n"
    "👇 выбери язык"
)
ANON_MY_SAVED = "✅ сохранено"
ANON_MY_LANG_SAVED = "✅ язык Анона сохранён"
ANON_MY_RESET = "✅ возвращено значение админа"
ANON_ACCESS_REQUIRED = "🔒 настройки Анона открываются после покупки доступа за $50"
ANON_MY_ASK_WALLET = (
    "👛 <b>Мой кошелёк Анона</b>\n"
    "\n"
    "Пришли адрес кошелька — он попадёт в твой оффер как адрес оплаты.\n"
    "\n"
    "<blockquote>💡 например · <code>TQ…</code> · <code>0x…</code> · <code>bc1…</code>\n"
    "✖️ «-» — значение админа</blockquote>"
)
ANON_MY_ASK_PRICE = (
    "💵 <b>Моя цена Анона</b>\n"
    "\n"
    "Пришли цену числом в долларах — попадёт в твой оффер как «доступ за $N».\n"
    "\n"
    "<blockquote>💡 например · <code>50</code>\n"
    "✖️ «-» — значение админа</blockquote>"
)
ANON_MY_ASK_NUMBER = (
    "📱 <b>Мой номер Анона</b>\n"
    "\n"
    "Пришли анонимный номер в Telegram — он покажется в твоём оффере.\n"
    "\n"
    "<blockquote>💡 например · <code>+79990000000</code> · <code>@anon</code>\n"
    "✖️ «-» — значение админа</blockquote>"
)
ANON_ACCEPTED_BUYER = (
    "✅ <b>Доступ к Анону куплен</b>\n"
    "\n"
    "⚙️ <i>жми «Мои настройки» — выбери язык, кошелёк, цену и номер</i>"
)

ANON_ASK_WALLET = (
    "👛 <b>Кошелёк Анона</b>\n"
    "\n"
    "Пришли адрес кошелька — он попадёт в оффер как адрес оплаты.\n"
    "\n"
    "<blockquote>💡 например · <code>TQ…</code> · <code>0x…</code> · <code>bc1…</code>\n"
    "✖️ «-» — очистить</blockquote>"
)
ANON_ASK_PRICE = (
    "💵 <b>Цена Анона</b>\n"
    "\n"
    "Пришли цену числом в долларах — попадёт в оффер как «доступ за $N».\n"
    "\n"
    "<blockquote>💡 например · <code>50</code></blockquote>"
)
ANON_ASK_NUMBER = (
    "📱 <b>Номер Анона</b>\n"
    "\n"
    "Пришли анонимный номер в Telegram — он покажется в оффере и выдаче.\n"
    "\n"
    "<blockquote>💡 например · <code>+79990000000</code> · <code>@anon</code>\n"
    "✖️ «-» — очистить</blockquote>"
)
ANON_BAD_WALLET = "⚠️ кошелёк не похож на адрес: одна строка без пробелов, до 128 символов"
ANON_BAD_PRICE = "⚠️ нужна цена числом больше нуля, например <code>50</code>"
ANON_BAD_NUMBER = "⚠️ нужен номер одной строкой без пробелов, до 64 символов"
ANON_WALLET_SAVED = "✅ кошелёк сохранён"
ANON_PRICE_SAVED = "✅ цена сохранена"
ANON_NUMBER_SAVED = "✅ номер сохранён"
ANON_LANG_SAVED = "✅ язык оффера сохранён"
ANON_LANGS = (
    "🌐 <b>Язык оффера</b>\n"
    "\n"
    "Каким языком бот пишет оффер и ответ на него.\n"
    "\n"
    "👇 выбери язык"
)

ANON_NOTICE_ACCEPTED = (
    "🕶 <b>Анон · оффер принят</b>\n"
    "\n"
    "<blockquote>"
    "👤 {who}\n"
    "🆔 <code>{user_id}</code>\n"
    "📱 номер · <code>{number}</code>\n"
    "💵 цена · <b>${price}</b>\n"
    "👛 кошелёк · <code>{wallet}</code>\n"
    "🕒 время · {when}"
    "</blockquote>"
)
ANON_NOTICE_DECLINED = (
    "🕶 <b>Анон · оффер отклонён</b>\n"
    "\n"
    "<blockquote>"
    "👤 {who}\n"
    "🆔 <code>{user_id}</code>\n"
    "📱 номер · <code>{number}</code>\n"
    "🕒 время · {when}"
    "</blockquote>"
)

# ru / en / zh / ja share the same placeholders: number, price, wallet, when.
ANON_OFFER: dict[str, str] = {
    "ru": (
        "🕶 <b>Анон — доступ к функции</b>\n"
        "<i>оффер: анонимный номер в Telegram</i>\n"
        "\n"
        "<blockquote>"
        "📱 номер · <code>{number}</code>\n"
        "💵 доступ · <b>${price}</b>\n"
        "👛 кошелёк · <code>{wallet}</code>"
        "</blockquote>\n"
        "\n"
        "<b>Инструкция:</b>\n"
        "1. Нажми «✅ Принять» — заявка уйдёт админу.\n"
        "2. Переведи <b>${price}</b> на кошелёк из блока выше.\n"
        "3. После оплаты номер <code>{number}</code> придёт в этот чат.\n"
        "\n"
        "<i>Передумал — жми «❌ Отклонить».</i>"
    ),
    "en": (
        "🕶 <b>Anon — feature access</b>\n"
        "<i>offer: an anonymous Telegram number</i>\n"
        "\n"
        "<blockquote>"
        "📱 number · <code>{number}</code>\n"
        "💵 access · <b>${price}</b>\n"
        "👛 wallet · <code>{wallet}</code>"
        "</blockquote>\n"
        "\n"
        "<b>Instructions:</b>\n"
        "1. Tap “✅ Accept” — the request goes to the admin.\n"
        "2. Send <b>${price}</b> to the wallet above.\n"
        "3. Once paid, the number <code>{number}</code> arrives in this chat.\n"
        "\n"
        "<i>Changed your mind — tap “❌ Decline”.</i>"
    ),
    "zh": (
        "🕶 <b>Anon — 功能权限</b>\n"
        "<i>报价：Telegram 匿名号码</i>\n"
        "\n"
        "<blockquote>"
        "📱 号码 · <code>{number}</code>\n"
        "💵 权限 · <b>${price}</b>\n"
        "👛 钱包 · <code>{wallet}</code>"
        "</blockquote>\n"
        "\n"
        "<b>说明：</b>\n"
        "1. 点击“✅ 接受”——申请将发送给管理员。\n"
        "2. 向上述钱包转账 <b>${price}</b>。\n"
        "3. 付款后，号码 <code>{number}</code> 将发送到此聊天。\n"
        "\n"
        "<i>改变主意——点击“❌ 拒绝”。</i>"
    ),
    "ja": (
        "🕶 <b>Anon — 機能アクセス</b>\n"
        "<i>オファー：Telegram の匿名番号</i>\n"
        "\n"
        "<blockquote>"
        "📱 番号 · <code>{number}</code>\n"
        "💵 アクセス · <b>${price}</b>\n"
        "👛 ウォレット · <code>{wallet}</code>"
        "</blockquote>\n"
        "\n"
        "<b>手順：</b>\n"
        "1. 「✅ 承諾」を押すと、申請が管理者に届きます。\n"
        "2. 上のウォレットに <b>${price}</b> を送金します。\n"
        "3. 支払い後、番号 <code>{number}</code> がこのチャットに届きます。\n"
        "\n"
        "<i>気が変わったら「❌ 拒否」を押してください。</i>"
    ),
}

ANON_ACCEPTED: dict[str, str] = {
    "ru": (
        "✅ <b>Оффер принят</b>\n"
        "\n"
        "<blockquote>"
        "📱 номер · <code>{number}</code>\n"
        "💵 сумма · <b>${price}</b>\n"
        "👛 кошелёк · <code>{wallet}</code>\n"
        "🕒 время · {when}"
        "</blockquote>\n"
        "\n"
        "📲 Переведи <b>${price}</b> на кошелёк и пришли чек админу — "
        "номер закрепится за тобой."
    ),
    "en": (
        "✅ <b>Offer accepted</b>\n"
        "\n"
        "<blockquote>"
        "📱 number · <code>{number}</code>\n"
        "💵 amount · <b>${price}</b>\n"
        "👛 wallet · <code>{wallet}</code>\n"
        "🕒 time · {when}"
        "</blockquote>\n"
        "\n"
        "📲 Send <b>${price}</b> to the wallet and send the receipt to the admin — "
        "the number is reserved for you."
    ),
    "zh": (
        "✅ <b>已接受报价</b>\n"
        "\n"
        "<blockquote>"
        "📱 号码 · <code>{number}</code>\n"
        "💵 金额 · <b>${price}</b>\n"
        "👛 钱包 · <code>{wallet}</code>\n"
        "🕒 时间 · {when}"
        "</blockquote>\n"
        "\n"
        "📲 请向钱包转账 <b>${price}</b> 并将凭证发给管理员——号码将为你保留。"
    ),
    "ja": (
        "✅ <b>オファーを承諾しました</b>\n"
        "\n"
        "<blockquote>"
        "📱 番号 · <code>{number}</code>\n"
        "💵 金額 · <b>${price}</b>\n"
        "👛 ウォレット · <code>{wallet}</code>\n"
        "🕒 時刻 · {when}"
        "</blockquote>\n"
        "\n"
        "📲 ウォレットに <b>${price}</b> を送金し、領収書を管理者に送ってください——"
        "番号を確保します。"
    ),
}

ANON_DECLINED: dict[str, str] = {
    "ru": (
        "❌ <b>Оффер отклонён</b>\n"
        "\n"
        "<blockquote>📱 номер · <code>{number}</code></blockquote>\n"
        "\n"
        "<i>Предложение закрыто. Открыть заново — /start.</i>"
    ),
    "en": (
        "❌ <b>Offer declined</b>\n"
        "\n"
        "<blockquote>📱 number · <code>{number}</code></blockquote>\n"
        "\n"
        "<i>The offer is closed. Open it again — /start.</i>"
    ),
    "zh": (
        "❌ <b>已拒绝报价</b>\n"
        "\n"
        "<blockquote>📱 号码 · <code>{number}</code></blockquote>\n"
        "\n"
        "<i>报价已关闭。重新打开——/start。</i>"
    ),
    "ja": (
        "❌ <b>オファーを拒否しました</b>\n"
        "\n"
        "<blockquote>📱 番号 · <code>{number}</code></blockquote>\n"
        "\n"
        "<i>オファーは閉じました。再度開く——/start。</i>"
    ),
}

# Shared -----------------------------------------------------------------

CANCELLED = "✖️ отменено"
UNKNOWN = "🤔 не понял — жми /start"
STALE_BUTTON = "🕸 кнопка устарела — жми /start"
NEED_TEXT = "✏️ нужен текст: пришли его сообщением"
NEED_TEXT_NAME = "✏️ нужно текстовое имя файла"
ERROR_HEAD = "⚠️ ошибка"
