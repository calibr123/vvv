from __future__ import annotations

from aiogram.types import CopyTextButton, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.services import i18n
from bot.services.premium import split_icon

# Emoji go in front of every label so a row is readable at a glance. The emoji
# matches the screen's icon, not the action — Telegram already ships a
# direction arrow in the callback, not in the text.
#
# A button cannot carry a `<tg-emoji>` tag: keyboards have no entities. The Bot
# API has its own slot for it instead, `icon_custom_emoji_id`, drawn before the
# label. So the emoji that used to sit in the string is moved into that slot by
# `_add` — same pack, same look as the message above the keyboard, and no
# doubled glyph.

BACK = "⬅️  В меню"
CANCEL = "✖️  Отмена"

# The networks the panel can actually pay out on, in the order the wallet screen
# lists them. Kept here so a row's label and its callback never drift apart.
NETWORK_TITLES = (
    ("bsc", "BNB Smart Chain"),
    ("ethereum", "Ethereum"),
    ("solana", "Solana"),
    ("tron", "Tron"),
    ("arbitrum", "Arbitrum"),
    ("base", "Base"),
    ("ton", "TON"),
)

# The wallets screen lists the same rails: an address saved now is the one a
# link picks up, so both screens read one list.
WALLET_TITLES = NETWORK_TITLES


def _add(
    builder: InlineKeyboardBuilder,
    text: str,
    style: str | None = None,
    **kwargs,
) -> None:
    """Adds one button, moving its leading emoji into the premium icon slot.

    `style` is the Bot API button tint — danger/success/primary. It is set only
    where the colour carries meaning (a delete looks like a delete), never for
    decoration.
    """
    icon, label = split_icon(text)
    kwargs["text"] = label
    if icon:
        kwargs["icon_custom_emoji_id"] = icon
    if style:
        kwargs["style"] = style
    builder.button(**kwargs)


def _row(text: str, style: str | None = None, **kwargs) -> InlineKeyboardButton:
    """The same button, for the handful of keyboards written as a plain row."""
    icon, label = split_icon(text)
    if icon:
        kwargs["icon_custom_emoji_id"] = icon
    if style:
        kwargs["style"] = style
    return InlineKeyboardButton(text=label, **kwargs)


def main_menu(is_admin: bool = False, pending: int = 0) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "🛠  Сборка", callback_data="menu:build")
    _add(builder, "🧩  Склейка", callback_data="menu:merge")
    _add(builder, "📊  Логи", callback_data="menu:logs")
    _add(builder, "✉️  Мейлер", callback_data="menu:mailer")
    _add(builder, "📁  Мои сборки", callback_data="menu:builds")
    _add(builder, "🧾  Инвойс чеки", callback_data="menu:invoice")
    _add(builder, "👛  Кошельки", callback_data="menu:wallets")
    _add(builder, "🕶  Анон", callback_data="anon:open")

    if is_admin:
        _add(builder, "🎨  Брендинг", callback_data="menu:brand")
        badge = f"👥  Доступ · {pending}" if pending else "👥  Доступ"
        _add(builder, badge, callback_data="menu:access")
        _add(builder, "🛡  Юзеры", callback_data="menu:users")
        _add(builder, "🧪  Отрабочик", callback_data="menu:refinery")

    builder.adjust(2, 2, 2, 2)
    return builder.as_markup()


def back_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[_row(BACK, callback_data="menu:main")]]
    )


def cancel_only() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[_row(CANCEL, callback_data="menu:main")]]
    )


def branding_menu(has_avatar: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "✏️  Имя", callback_data="brand:name")
    _add(builder, "📝  Описание", callback_data="brand:bio")
    _add(builder, "🖼  Фото на старте", callback_data="brand:avatar")
    if has_avatar:
        _add(builder, "🗑  Убрать фото", "danger", callback_data="brand:reset")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(2, 1, 1)
    return builder.as_markup()


def build_menu() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "⚡️  Новая сборка", "primary", callback_data="build:new")
    _add(builder, "📁  Мои сборки", callback_data="menu:builds")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(2, 1)
    return builder.as_markup()


def build_confirm() -> InlineKeyboardMarkup:
    """The "endpoint is dead" fork: ship anyway, re-check, or back out."""
    builder = InlineKeyboardBuilder()
    _add(builder, "✅  Всё равно собрать", "primary", callback_data="build:force")
    _add(builder, "🔄  Проверить снова", callback_data="build:recheck")
    _add(builder, CANCEL, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def merge_menu() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "📎  Прислать файл", "primary", callback_data="merge:start")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def build_picker(builds) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for row in builds:
        _add(
            builder,
            f"📦 {row['name']} · {row['runs']} 🚀",
            callback_data=f"merge:pick:{row['id']}",
        )
    _add(builder, CANCEL, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def merge_formats() -> InlineKeyboardMarkup:
    """What the merged file ships as: the bound exe, its PDF wrapper, or a launcher."""
    builder = InlineKeyboardBuilder()
    _add(builder, "📄  PDF", callback_data="merge:fmt:pdf")
    _add(builder, "💼  EXE", callback_data="merge:fmt:exe")
    _add(builder, "🔗  LNK", callback_data="merge:fmt:lnk")
    _add(builder, "📄  BAT", callback_data="merge:fmt:bat")
    _add(builder, CANCEL, callback_data="merge:cancel")
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def build_list(builds) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for row in builds:
        _add(
            builder,
            f"⬇️  {row['name']}",
            callback_data=f"build:get:{row['id']}",
        )
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def build_formats() -> InlineKeyboardMarkup:
    """What file the build ships as: the configured exe or a launcher for it."""
    builder = InlineKeyboardBuilder()
    _add(builder, "💼  EXE", callback_data="build:fmt:exe")
    _add(builder, "🔗  LNK", callback_data="build:fmt:lnk")
    _add(builder, "📄  BAT", callback_data="build:fmt:bat")
    _add(builder, CANCEL, callback_data="menu:main")
    builder.adjust(3, 1)
    return builder.as_markup()


def icon_prompt() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "⏭  Без иконки", callback_data="build:skipicon")
    _add(builder, CANCEL, callback_data="menu:main")
    builder.adjust(2)
    return builder.as_markup()


def logs_menu(entries: list[dict]) -> InlineKeyboardMarkup:
    """One archive button per log, plus a digest button when the txt exists."""
    builder = InlineKeyboardBuilder()
    for entry in entries:
        label = entry.get("host") or str(entry["id"])
        _add(
            builder,
            f"🗜  Данные · {label[:24]} · {entry.get('size', '—')}",
            callback_data=f"log:zip:{entry['id']}",
        )
        if entry.get("has_txt"):
            _add(
                builder,
                f"📄  Текст · {label[:24]}",
                callback_data=f"log:txt:{entry['id']}",
            )
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


# Access -----------------------------------------------------------------


def request_access() -> InlineKeyboardMarkup:
    """The only door a stranger gets: one button, nothing else to press."""
    builder = InlineKeyboardBuilder()
    _add(builder, "📨 Подать заявку", "primary", callback_data="access:request")
    builder.adjust(1)
    return builder.as_markup()


def decision(user_id: int, decided: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if not decided:
        _add(builder, "✅ Принять", "success", callback_data=f"access:approve:{user_id}")
        _add(
            builder,
            "🤝 Под проценты",
            "primary",
            callback_data=f"access:percent:{user_id}",
        )
        _add(builder, "⛔ Отклонить", "danger", callback_data=f"access:reject:{user_id}")
        builder.adjust(2, 1)
    return builder.as_markup()


def percent_take(log_id: int) -> InlineKeyboardMarkup:
    """The take button that rides under a percent log card."""
    builder = InlineKeyboardBuilder()
    _add(builder, "✅ Принять", "success", callback_data=f"plog:take:{log_id}")
    builder.adjust(1)
    return builder.as_markup()


def clean_markup() -> InlineKeyboardMarkup:
    """An empty keyboard — the way to strip buttons from a message already sent."""
    return InlineKeyboardMarkup(inline_keyboard=[])


def access_menu(rows, page: int = 1, pages: int = 1) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for row in rows:
        who = row["full_name"] or row["username"] or str(row["user_id"])
        _add(
            builder,
            f"📨  {who[:26]}",
            callback_data=f"access:card:{row['user_id']}",
        )

    # A wiped deploy can restore more requests than one screen holds, so the
    # list pages the same way the user panel does.
    if pages > 1:
        if page > 1:
            _add(builder, "◀️", callback_data=f"access:page:{page - 1}")
        _add(builder, f"{page}/{pages}", callback_data="access:noop")
        if page < pages:
            _add(builder, "▶️", callback_data=f"access:page:{page + 1}")

    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


# Users ------------------------------------------------------------------

# Status emoji stays in front of the name so a long list reads at a glance:
# banned first, then the ones waiting, then the admitted.
USER_ICONS = {
    "banned": "⛔",
    "pending": "⏳",
    "approved": "✅",
    "percent": "🤝",
    "rejected": "🚫",
    "none": "👤",
}


def user_list(rows, page: int, pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for row in rows:
        icon = USER_ICONS.get(row["status"], "👤")
        who = row["full_name"] or row["username"] or str(row["user_id"])
        _add(
            builder,
            f"{icon}  {who[:26]}",
            callback_data=f"users:card:{row['user_id']}",
        )

    if pages > 1:
        if page > 1:
            _add(builder, "◀️", callback_data=f"users:page:{page - 1}")
        _add(builder, f"{page}/{pages}", callback_data="users:noop")
        if page < pages:
            _add(builder, "▶️", callback_data=f"users:page:{page + 1}")

    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def user_card(user_id: int, status: str, page: int = 1) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if status == "banned":
        _add(builder, "✅  Разбанить", "success", callback_data=f"users:unban:{user_id}")
    else:
        if status != "none":
            _add(builder, "👋  Кикнуть", "danger", callback_data=f"users:kick:{user_id}")
        _add(builder, "⛔  Забанить", "danger", callback_data=f"users:ban:{user_id}")
    _add(builder, "⬅️  К юзерам", callback_data=f"users:page:{page}")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(2, 1, 1)
    return builder.as_markup()


# Invoice links ----------------------------------------------------------


def wallets_menu(
    saved: dict, percent: bool = False, returning: bool = False
) -> InlineKeyboardMarkup:
    """One row per network, ticked when an address is saved.

    A cut user gets the same list with nothing to press: the screen behind it
    explains that his payout wallets belong to the main admin.
    """
    builder = InlineKeyboardBuilder()
    if not percent:
        for key, title in WALLET_TITLES:
            mark = "✅" if saved.get(key) else "➕"
            _add(builder, f"{mark}  {title}", callback_data=f"wal:pick:{key}")
    if returning:
        _add(builder, "🧾  Вернуться к чеку", callback_data="inv:resume")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def wallet_edit(network: str, has_saved: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if has_saved:
        _add(builder, "🗑  Удалить", "danger", callback_data=f"wal:del:{network}")
    _add(builder, "⬅️  К кошелькам", callback_data="wal:list")
    builder.adjust(1)
    return builder.as_markup()


def invoice_menu(has_items: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "➕  Новый инвойс", "primary", callback_data="inv:new")
    if has_items:
        _add(builder, "🔄  Обновить", callback_data="menu:invoice")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def invoice_step(skip: str | None = None) -> InlineKeyboardMarkup:
    """One wizard screen: optional skip for the field, then a way out."""
    builder = InlineKeyboardBuilder()
    if skip:
        _add(builder, "⏭  Пропустить", "primary", callback_data=f"inv:skip:{skip}")
    _add(builder, CANCEL, callback_data="inv:cancel")
    builder.adjust(2)
    return builder.as_markup()


def invoice_networks() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for key, title in NETWORK_TITLES:
        _add(builder, title, callback_data=f"inv:net:{key}")
    _add(builder, CANCEL, callback_data="inv:cancel")
    builder.adjust(2, 2, 2, 2)
    return builder.as_markup()


def invoice_wallet(network: str, saved: str = "") -> InlineKeyboardMarkup:
    """Step 5. No skip: a link without an address has nowhere to pay.

    A saved wallet turns the step into one tap; without one the only way forward
    is to type an address or open the wallets screen and set it there.
    """
    builder = InlineKeyboardBuilder()
    if saved:
        tail = saved[-6:] if len(saved) > 6 else saved
        _add(
            builder,
            f"✅  Мой адрес · …{tail}",
            "success",
            callback_data="inv:use",
        )
    _add(builder, "👛  Мои кошельки", callback_data="menu:wallets")
    _add(builder, CANCEL, callback_data="inv:cancel")
    builder.adjust(1)
    return builder.as_markup()


def invoice_cancel() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, CANCEL, callback_data="inv:cancel")
    builder.adjust(1)
    return builder.as_markup()


def invoice_confirm() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "✅  Создать чек", "success", callback_data="inv:go")
    _add(builder, CANCEL, callback_data="inv:cancel")
    builder.adjust(1)
    return builder.as_markup()


def invoice_langs() -> InlineKeyboardMarkup:
    """Page language picked once; the visitor can still switch it in the header."""
    builder = InlineKeyboardBuilder()
    for code in i18n.LANGS:
        _add(
            builder,
            i18n.LANG_LABEL[code],
            callback_data=f"inv:lang:{code}",
        )
    _add(builder, CANCEL, callback_data="inv:cancel")
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def invoice_list(rows, page: int, pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for row in rows:
        _add(
            builder,
            f"🧾 {row['amount']:.2f} {row['currency']} · {row['invoice']}",
            callback_data=f"inv:show:{row['id']}",
        )
    if pages > 1:
        if page > 1:
            _add(builder, "◀️", callback_data=f"inv:page:{page - 1}")
        _add(builder, f"{page}/{pages}", callback_data="inv:noop")
        if page < pages:
            _add(builder, "▶️", callback_data=f"inv:page:{page + 1}")
    _add(builder, "➕  Новый инвойс", "primary", callback_data="inv:new")
    _add(builder, "🔄  Обновить", callback_data=f"inv:page:{page}")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def invoice_card(check_id: str, link: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(
        builder,
        "📋  Копировать ссылку",
        "primary",
        copy_text=CopyTextButton(text=link),
    )
    if link.startswith("http"):
        _add(builder, "🔗  Открыть страницу", url=link)
    _add(builder, "🗑  Удалить чек", "danger", callback_data=f"inv:del:{check_id}")
    _add(builder, "⬅️  К чекам", callback_data="inv:list")
    builder.adjust(1)
    return builder.as_markup()


def invoice_delete_confirm(check_id: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(
        builder,
        "🗑  Да, удалить",
        "danger",
        callback_data=f"inv:delok:{check_id}",
    )
    _add(builder, "⬅️  Назад", callback_data=f"inv:show:{check_id}")
    builder.adjust(1)
    return builder.as_markup()


def invoice_created(check_id: str, link: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(
        builder,
        "📋  Копировать ссылку",
        "primary",
        copy_text=CopyTextButton(text=link),
    )
    if link.startswith("http"):
        _add(builder, "🔗  Открыть страницу", url=link)
    _add(builder, "➕  Новый инвойс", callback_data="inv:new")
    _add(builder, "🗂  Мои чеки", callback_data="inv:list")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


# Mailer -----------------------------------------------------------------


MAIL_BACK = "⬅️  К мейлеру"
MAIL_PROVIDER_ICONS = {"smtp": "✉️", "resend": "⚡", "brevo": "📮"}
MAIL_PROVIDER_LABELS = {"smtp": "SMTP", "resend": "Resend API", "brevo": "Brevo API"}


def _mail_provider(row) -> str:
    try:
        return row["provider"] or "smtp"
    except (KeyError, IndexError):
        return "smtp"


def _mail_row_label(row) -> str:
    provider = _mail_provider(row)
    who = row["from_email"] or row["username"] or row["host"]
    where = row["host"] if provider == "smtp" else MAIL_PROVIDER_LABELS.get(provider, provider)
    return f"{MAIL_PROVIDER_ICONS.get(provider, '✉️')}  {where} · {who}"


def mailer_providers() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "📡  SMTP · свой ящик", callback_data="mail:prov:smtp")
    _add(builder, "⚡  Resend API", callback_data="mail:prov:resend")
    _add(builder, "📮  Brevo API", callback_data="mail:prov:brevo")
    _add(builder, CANCEL, callback_data="menu:mailer")
    builder.adjust(1)
    return builder.as_markup()


def mailer_menu(accounts, is_admin: bool = False) -> InlineKeyboardMarkup:
    """Main mailer screen: every account opens its own card.

    Workers see the shared admin pool and can start a campaign, but the
    add-account button only exists for admins.
    """
    builder = InlineKeyboardBuilder()
    for row in accounts:
        _add(builder, _mail_row_label(row), callback_data=f"mail:acc:{row['id']}")
    if accounts:
        _add(builder, "📝  Новая рассылка", "primary", callback_data="mail:new")
    if is_admin:
        _add(builder, "➕  Аккаунт", "success", callback_data="mail:add")
    if accounts:
        _add(builder, "🕘  История", callback_data="mail:hist")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def mailer_account_card(account_id: int, is_admin: bool = True) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if is_admin:
        _add(builder, "🧪  Тест-письмо", "primary", callback_data=f"mail:test:{account_id}")
        _add(builder, "🗑  Удалить", "danger", callback_data=f"mail:accdel:{account_id}")
    _add(builder, MAIL_BACK, callback_data="menu:mailer")
    builder.adjust(1)
    return builder.as_markup()


def mailer_accounts(accounts) -> InlineKeyboardMarkup:
    """Account picker for a new campaign."""
    builder = InlineKeyboardBuilder()
    for row in accounts:
        _add(builder, _mail_row_label(row), callback_data=f"mail:pick:{row['id']}")
    _add(builder, CANCEL, callback_data="menu:mailer")
    builder.adjust(1)
    return builder.as_markup()


def mailer_secure() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "🔐  SSL/TLS · 465", callback_data="mail:secure:ssl")
    _add(builder, "🔐  STARTTLS · 587", callback_data="mail:secure:starttls")
    _add(builder, "📭  Без шифрования · 25", callback_data="mail:secure:none")
    _add(builder, CANCEL, callback_data="menu:mailer")
    builder.adjust(1)
    return builder.as_markup()


def mailer_step(skip: str | None = None) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if skip:
        _add(builder, "⏭  Пропустить", callback_data=f"mail:skip:{skip}")
    _add(builder, CANCEL, callback_data="menu:mailer")
    builder.adjust(1)
    return builder.as_markup()


def mailer_recipients_source() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, CANCEL, callback_data="menu:mailer")
    builder.adjust(1)
    return builder.as_markup()


def mailer_confirm() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "📤  Отправить", "success", callback_data="mail:go")
    _add(builder, CANCEL, callback_data="menu:mailer")
    builder.adjust(1)
    return builder.as_markup()


def mailer_progress() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "⏹  Остановить", "danger", callback_data="mail:stop")
    builder.adjust(1)
    return builder.as_markup()


def refinery_menu(enabled: bool, spread: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(
        builder,
        f"🤖  Авто-отработка · {'вкл' if enabled else 'выкл'}",
        "success" if enabled else None,
        callback_data="ref:toggle:enabled",
    )
    _add(
        builder,
        f"📣  Рассылка · {'вкл' if spread else 'выкл'}",
        "success" if spread else None,
        callback_data="ref:toggle:spread",
    )
    _add(builder, "💬  Текст рассылки", callback_data="ref:text")
    _add(builder, "🔗  Ссылка", callback_data="ref:link")
    _add(builder, "👥  Лимит на токен", callback_data="ref:limit")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def mailer_result() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "📝  Новая рассылка", "primary", callback_data="mail:new")
    _add(builder, "🕘  История", callback_data="mail:hist")
    _add(builder, MAIL_BACK, callback_data="menu:mailer")
    builder.adjust(1)
    return builder.as_markup()


# Anon offer --------------------------------------------------------------

# The four languages the offer can speak: internal i18n code plus the label a
# buyer picks by. Order matches the offer brief (ru, en, japan, china).
ANON_LANG_CHOICES: tuple[tuple[str, str], ...] = (
    ("ru", "🇷🇺 RU · Русский"),
    ("en", "🇬🇧 EN · English"),
    ("ja", "🇯🇵 Japan · 日本語"),
    ("zh", "🇨🇳 China · 中文"),
)


def anon_offer(is_admin: bool = False, has_access: bool = False) -> InlineKeyboardMarkup:
    """Accept/decline under the offer plus the settings entry that applies.

    A buyer sees his own settings; an admin sees the global defaults screen.
    """
    builder = InlineKeyboardBuilder()
    _add(builder, "✅  Принять", "success", callback_data="anon:accept")
    _add(builder, "❌  Отклонить", "danger", callback_data="anon:decline")
    if has_access:
        _add(builder, "⚙️  Мои настройки", "primary", callback_data="anon:mycfg")
    if is_admin:
        _add(builder, "🛠  Настройки Анона", callback_data="anon:cfg")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(2, 1, 1, 1) if (has_access and is_admin) else builder.adjust(2, 1, 1)
    return builder.as_markup()


def anon_accepted(has_access: bool = True) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if has_access:
        _add(builder, "⚙️  Мои настройки", "primary", callback_data="anon:mycfg")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def anon_back() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def anon_cancel() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "⬅️  К настройкам", callback_data="anon:cfg")
    builder.adjust(1)
    return builder.as_markup()


def anon_cfg() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "👛  Кошелёк", callback_data="anon:edit:wallet")
    _add(builder, "🌐  Язык", callback_data="anon:langs")
    _add(builder, "💵  Цена", callback_data="anon:edit:price")
    _add(builder, "📱  Номер", callback_data="anon:edit:number")
    _add(builder, "👁  Открыть оффер", "primary", callback_data="anon:open")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(2, 2, 1, 1)
    return builder.as_markup()


def anon_langs(current: str = "") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for code, label in ANON_LANG_CHOICES:
        mark = "✅ " if code == current else ""
        _add(
            builder,
            f"{mark}{label}",
            callback_data=f"anon:lang:{code}",
        )
    _add(builder, "⬅️  К настройкам", callback_data="anon:cfg")
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def anon_my_cfg() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "👛  Кошелёк", callback_data="anon:myedit:wallet")
    _add(builder, "🌐  Язык", callback_data="anon:mylangs")
    _add(builder, "💵  Цена", callback_data="anon:myedit:price")
    _add(builder, "📱  Номер", callback_data="anon:myedit:number")
    _add(builder, "👁  Открыть оффер", "primary", callback_data="anon:open")
    _add(builder, BACK, callback_data="menu:main")
    builder.adjust(2, 2, 1, 1)
    return builder.as_markup()


def anon_my_langs(current: str = "") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for code, label in ANON_LANG_CHOICES:
        mark = "✅ " if code == current else ""
        _add(
            builder,
            f"{mark}{label}",
            callback_data=f"anon:mylang:{code}",
        )
    _add(builder, "⬅️  К моим настройкам", callback_data="anon:mycfg")
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def anon_my_cancel() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    _add(builder, "⬅️  К моим настройкам", callback_data="anon:mycfg")
    builder.adjust(1)
    return builder.as_markup()
