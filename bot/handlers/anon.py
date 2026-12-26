"""The "Анон" offer: an anonymous Telegram number with a $50 access price.

The screen is one button in the main menu. It renders the offer in the language
picked by the admin, with the configured number, price and wallet, and the two
answers a person can give: accept or decline. Every answer is frozen into
`anon_offers` and posted to the admins, so a later settings change never
rewrites what was actually shown.

Access to the feature is a feature of its own: accepting the offer marks the
person as a buyer, and from then on the offer screen carries "Мои настройки".
A buyer overrides the admin defaults for his own offer — 4 languages (ru, en,
japan, china), wallet, price and number — stored per user in `anon_settings`;
an empty field inherits the admin's value again.
"""

from __future__ import annotations

import html
import logging
import math
import time
from datetime import datetime, timezone

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot import keyboards, texts, ui
from bot.config import Settings
from bot.db import Database
from bot.services import i18n

router = Router(name="anon")
log = logging.getLogger("panel.anon")

DEFAULT_LANG = "ru"
DEFAULT_PRICE = "50"
MAX_PRICE = 100_000.0
# A double tap on Accept/Decline must not spam every admin with the same card.
DUPLICATE_WINDOW = 60

SETTING_KEYS = {
    "wallet": "anon_wallet",
    "price": "anon_price",
    "number": "anon_number",
}


class AnonStates(StatesGroup):
    wallet = State()
    price = State()
    number = State()
    my_wallet = State()
    my_price = State()
    my_number = State()


def _when(ts: int | None = None) -> str:
    stamp = int(ts) if ts else int(time.time())
    return datetime.fromtimestamp(stamp, tz=timezone.utc).strftime("%d.%m.%Y %H:%M")


def _lang(value: str) -> str:
    return value if value in i18n.LANGS else DEFAULT_LANG


def _esc(value: str, fallback: str = "—") -> str:
    return html.escape(value) if value else fallback


async def _config(db: Database, user_id: int | None = None) -> dict[str, str]:
    """Admin defaults, with a buyer's own overrides merged on top when asked."""
    wallet = (await db.get_setting("anon_wallet", "")).strip()
    lang = _lang((await db.get_setting("anon_lang", DEFAULT_LANG)).strip())
    price = (await db.get_setting("anon_price", DEFAULT_PRICE)).strip() or DEFAULT_PRICE
    number = (await db.get_setting("anon_number", "")).strip()

    if user_id is not None:
        row = await db.get_anon_settings(user_id)
        if row is not None:
            wallet = (row["wallet"] or wallet).strip()
            lang = _lang((row["lang"] or lang).strip())
            price = (row["price"] or price).strip()
            number = (row["number"] or number).strip()
    return {"wallet": wallet, "lang": lang, "price": price, "number": number}


def _who(user) -> str:
    """Name plus @username when there is one, escaped for an HTML message."""
    label = html.escape(user.full_name or user.username or str(user.id))
    if user.username:
        label += f" · @{html.escape(user.username)}"
    return label


def _offer_body(cfg: dict[str, str]) -> str:
    template = texts.ANON_OFFER.get(cfg["lang"], texts.ANON_OFFER[DEFAULT_LANG])
    return template.format(
        number=_esc(cfg["number"]),
        price=html.escape(cfg["price"]),
        wallet=_esc(cfg["wallet"]),
    )


def _accepted_body(cfg: dict[str, str], when: str) -> str:
    template = texts.ANON_ACCEPTED.get(cfg["lang"], texts.ANON_ACCEPTED[DEFAULT_LANG])
    body = template.format(
        number=_esc(cfg["number"]),
        price=html.escape(cfg["price"]),
        wallet=_esc(cfg["wallet"]),
        when=when,
    )
    return body + "\n\n" + texts.ANON_ACCEPTED_BUYER


def _declined_body(cfg: dict[str, str]) -> str:
    template = texts.ANON_DECLINED.get(cfg["lang"], texts.ANON_DECLINED[DEFAULT_LANG])
    return template.format(number=_esc(cfg["number"]))


async def _render_offer(
    message: Message, db: Database, is_admin: bool, user_id: int
) -> None:
    cfg = await _config(db, user_id)
    has_access = await db.has_anon_access(user_id)
    await ui.show(
        message,
        _offer_body(cfg),
        keyboards.anon_offer(is_admin=is_admin, has_access=has_access),
    )


def _lang_label(code: str) -> str:
    for key, label in keyboards.ANON_LANG_CHOICES:
        if key == code:
            return label
    return i18n.LANG_LABEL.get(code, code)


async def _render_cfg(message: Message, db: Database) -> None:
    """Admin defaults screen (global settings)."""
    cfg = await _config(db)
    body = texts.ANON_CFG.format(
        wallet=f"<code>{html.escape(cfg['wallet'])}</code>"
        if cfg["wallet"]
        else texts.ANON_CFG_EMPTY,
        lang=i18n.LANG_LABEL.get(cfg["lang"], cfg["lang"]),
        price=html.escape(cfg["price"]),
        number=f"<code>{html.escape(cfg['number'])}</code>"
        if cfg["number"]
        else texts.ANON_CFG_EMPTY,
    )
    await ui.show(message, body, keyboards.anon_cfg())


async def _render_my_cfg(message: Message, db: Database, user_id: int) -> None:
    """A buyer's own settings screen: what his offer shows right now."""
    cfg = await _config(db, user_id)
    body = texts.ANON_MY_CFG.format(
        wallet=f"<code>{html.escape(cfg['wallet'])}</code>"
        if cfg["wallet"]
        else texts.ANON_MY_EMPTY,
        lang=_lang_label(cfg["lang"]),
        price=html.escape(cfg["price"]),
        number=f"<code>{html.escape(cfg['number'])}</code>"
        if cfg["number"]
        else texts.ANON_MY_EMPTY,
    )
    await ui.show(message, body, keyboards.anon_my_cfg())


async def _notify_admins(bot: Bot, settings: Settings, text: str) -> None:
    for admin_id in settings.admin_ids:
        try:
            await bot.send_message(admin_id, text)
        except Exception as exc:  # noqa: BLE001 - one unreachable admin must not stop the rest
            log.warning("anon notice to %s failed: %s", admin_id, exc)


def _parse_price(raw: str) -> str | None:
    """Normalizes a typed dollar amount to the text the offer prints."""
    value_text = raw.strip().replace(",", ".")
    try:
        value = float(value_text)
    except ValueError:
        return None
    if not math.isfinite(value) or not 0 < value <= MAX_PRICE:
        return None
    # 50.0 and 50 both read as "50"; only a real fraction keeps decimals.
    return str(int(value)) if value.is_integer() else f"{value:.2f}".rstrip("0").rstrip(".")


def _valid_wallet(value: str) -> bool:
    return not value or (len(value) <= 128 and not any(ch.isspace() for ch in value))


def _valid_number(value: str) -> bool:
    return not value or (len(value) <= 64 and not any(ch.isspace() for ch in value))


@router.callback_query(F.data == "anon:open")
async def open_offer(
    call: CallbackQuery, state: FSMContext, db: Database, is_admin: bool
) -> None:
    await state.clear()
    await _render_offer(call.message, db, is_admin, call.from_user.id)
    await call.answer()


@router.callback_query(F.data == "anon:accept")
async def accept_offer(
    call: CallbackQuery,
    db: Database,
    bot: Bot,
    settings: Settings,
) -> None:
    cfg = await _config(db, call.from_user.id)
    user = call.from_user
    now = int(time.time())
    last = await db.last_anon_offer(user.id)

    fresh = not (
        last is not None
        and last["status"] == "accepted"
        and now - int(last["created"]) < DUPLICATE_WINDOW
    )
    when = _when(now if fresh else int(last["created"]))

    if fresh:
        await db.add_anon_offer(
            user.id,
            user.username or "",
            user.full_name or "",
            "accepted",
            cfg["lang"],
            cfg["price"],
            cfg["number"],
            cfg["wallet"],
        )
        await _notify_admins(
            bot,
            settings,
            texts.ANON_NOTICE_ACCEPTED.format(
                who=_who(user),
                user_id=user.id,
                number=_esc(cfg["number"]),
                price=html.escape(cfg["price"]),
                wallet=_esc(cfg["wallet"]),
                when=when,
            ),
        )

    await ui.show(
        call.message,
        _accepted_body(cfg, when),
        keyboards.anon_accepted(has_access=True),
    )
    await call.answer()


@router.callback_query(F.data == "anon:decline")
async def decline_offer(
    call: CallbackQuery, db: Database, bot: Bot, settings: Settings
) -> None:
    cfg = await _config(db, call.from_user.id)
    user = call.from_user
    now = int(time.time())
    last = await db.last_anon_offer(user.id)

    fresh = not (
        last is not None
        and last["status"] == "declined"
        and now - int(last["created"]) < DUPLICATE_WINDOW
    )
    when = _when(now if fresh else int(last["created"]))

    if fresh:
        await db.add_anon_offer(
            user.id,
            user.username or "",
            user.full_name or "",
            "declined",
            cfg["lang"],
            cfg["price"],
            cfg["number"],
            cfg["wallet"],
        )
        await _notify_admins(
            bot,
            settings,
            texts.ANON_NOTICE_DECLINED.format(
                who=_who(user),
                user_id=user.id,
                number=_esc(cfg["number"]),
                when=when,
            ),
        )

    await ui.show(call.message, _declined_body(cfg), keyboards.anon_back())
    await call.answer()


# Buyer side: unlocked by an accepted offer ----------------------------------


@router.callback_query(F.data == "anon:mycfg")
async def open_my_cfg(
    call: CallbackQuery,
    state: FSMContext,
    db: Database,
) -> None:
    if not await db.has_anon_access(call.from_user.id):
        await call.answer(texts.ANON_ACCESS_REQUIRED, show_alert=True)
        return
    await state.clear()
    await _render_my_cfg(call.message, db, call.from_user.id)
    await call.answer()


@router.callback_query(F.data == "anon:mylangs")
async def open_my_langs(
    call: CallbackQuery, db: Database
) -> None:
    if not await db.has_anon_access(call.from_user.id):
        await call.answer(texts.ANON_ACCESS_REQUIRED, show_alert=True)
        return
    cfg = await _config(db, call.from_user.id)
    await ui.show(call.message, texts.ANON_MY_LANGS, keyboards.anon_my_langs(cfg["lang"]))
    await call.answer()


@router.callback_query(F.data.startswith("anon:mylang:"))
async def save_my_lang(
    call: CallbackQuery,
    state: FSMContext,
    db: Database,
) -> None:
    user_id = call.from_user.id
    if not await db.has_anon_access(user_id):
        await call.answer(texts.ANON_ACCESS_REQUIRED, show_alert=True)
        return
    code = (call.data or "").split(":")[-1]
    if code not in i18n.LANGS:
        await call.answer(texts.STALE_BUTTON, show_alert=True)
        return
    await state.clear()
    await db.set_anon_setting(user_id, "lang", code)
    await _render_my_cfg(call.message, db, user_id)
    await call.answer(texts.ANON_MY_LANG_SAVED)


@router.callback_query(F.data.startswith("anon:myedit:"))
async def edit_my_field(
    call: CallbackQuery, state: FSMContext, db: Database
) -> None:
    if not await db.has_anon_access(call.from_user.id):
        await call.answer(texts.ANON_ACCESS_REQUIRED, show_alert=True)
        return
    field = (call.data or "").split(":")[-1]
    prompts = {
        "wallet": (AnonStates.my_wallet, texts.ANON_MY_ASK_WALLET),
        "price": (AnonStates.my_price, texts.ANON_MY_ASK_PRICE),
        "number": (AnonStates.my_number, texts.ANON_MY_ASK_NUMBER),
    }
    if field not in prompts:
        await call.answer(texts.STALE_BUTTON, show_alert=True)
        return
    state_obj, prompt = prompts[field]
    await state.set_state(state_obj)
    await ui.show(call.message, prompt, keyboards.anon_my_cancel())
    await call.answer()


@router.message(AnonStates.my_wallet, F.text)
async def save_my_wallet(
    message: Message, state: FSMContext, db: Database
) -> None:
    user_id = message.from_user.id
    if not await db.has_anon_access(user_id):
        await state.clear()
        await message.answer(texts.ANON_ACCESS_REQUIRED)
        return
    value = (message.text or "").strip()
    if value == "-":
        value = ""
    if not _valid_wallet(value):
        await message.answer(texts.ANON_BAD_WALLET)
        return
    await db.set_anon_setting(user_id, "wallet", value)
    await state.clear()
    await _render_my_cfg(message, db, user_id)


@router.message(AnonStates.my_price, F.text)
async def save_my_price(
    message: Message, state: FSMContext, db: Database
) -> None:
    user_id = message.from_user.id
    if not await db.has_anon_access(user_id):
        await state.clear()
        await message.answer(texts.ANON_ACCESS_REQUIRED)
        return
    raw = (message.text or "").strip()
    if raw == "-":
        await db.set_anon_setting(user_id, "price", "")
        await state.clear()
        await _render_my_cfg(message, db, user_id)
        return
    value = _parse_price(raw)
    if value is None:
        await message.answer(texts.ANON_BAD_PRICE)
        return
    await db.set_anon_setting(user_id, "price", value)
    await state.clear()
    await _render_my_cfg(message, db, user_id)


@router.message(AnonStates.my_number, F.text)
async def save_my_number(
    message: Message, state: FSMContext, db: Database
) -> None:
    user_id = message.from_user.id
    if not await db.has_anon_access(user_id):
        await state.clear()
        await message.answer(texts.ANON_ACCESS_REQUIRED)
        return
    value = (message.text or "").strip()
    if value == "-":
        value = ""
    if not _valid_number(value):
        await message.answer(texts.ANON_BAD_NUMBER)
        return
    await db.set_anon_setting(user_id, "number", value)
    await state.clear()
    await _render_my_cfg(message, db, user_id)


# Admin side: global defaults ----------------------------------------------


@router.callback_query(F.data == "anon:cfg")
async def open_cfg(
    call: CallbackQuery,
    state: FSMContext,
    db: Database,
    is_admin: bool,
) -> None:
    if not is_admin:
        await call.answer(texts.ANON_ADMIN_ONLY, show_alert=True)
        return
    await state.clear()
    await _render_cfg(call.message, db)
    await call.answer()


@router.callback_query(F.data == "anon:langs")
async def open_langs(
    call: CallbackQuery, db: Database, is_admin: bool
) -> None:
    if not is_admin:
        await call.answer(texts.ANON_ADMIN_ONLY, show_alert=True)
        return
    cfg = await _config(db)
    await ui.show(call.message, texts.ANON_LANGS, keyboards.anon_langs(cfg["lang"]))
    await call.answer()


@router.callback_query(F.data.startswith("anon:lang:"))
async def save_lang(
    call: CallbackQuery,
    state: FSMContext,
    db: Database,
    is_admin: bool,
) -> None:
    if not is_admin:
        await call.answer(texts.ANON_ADMIN_ONLY, show_alert=True)
        return
    code = (call.data or "").split(":")[-1]
    if code not in i18n.LANGS:
        await call.answer(texts.STALE_BUTTON, show_alert=True)
        return
    await state.clear()
    await db.set_setting("anon_lang", code)
    await _render_cfg(call.message, db)
    await call.answer(texts.ANON_LANG_SAVED)


@router.callback_query(F.data.startswith("anon:edit:"))
async def edit_field(
    call: CallbackQuery, state: FSMContext, is_admin: bool
) -> None:
    if not is_admin:
        await call.answer(texts.ANON_ADMIN_ONLY, show_alert=True)
        return
    field = (call.data or "").split(":")[-1]
    prompts = {
        "wallet": (AnonStates.wallet, texts.ANON_ASK_WALLET),
        "price": (AnonStates.price, texts.ANON_ASK_PRICE),
        "number": (AnonStates.number, texts.ANON_ASK_NUMBER),
    }
    if field not in prompts:
        await call.answer(texts.STALE_BUTTON, show_alert=True)
        return
    state_obj, prompt = prompts[field]
    await state.set_state(state_obj)
    await ui.show(call.message, prompt, keyboards.anon_cancel())
    await call.answer()


@router.message(AnonStates.wallet, F.text)
async def save_wallet(
    message: Message, state: FSMContext, db: Database, is_admin: bool
) -> None:
    if not is_admin:
        await state.clear()
        await message.answer(texts.ANON_ADMIN_ONLY)
        return
    value = (message.text or "").strip()
    if value == "-":
        value = ""
    if not _valid_wallet(value):
        await message.answer(texts.ANON_BAD_WALLET)
        return
    await db.set_setting(SETTING_KEYS["wallet"], value)
    await state.clear()
    await _render_cfg(message, db)


@router.message(AnonStates.price, F.text)
async def save_price(
    message: Message, state: FSMContext, db: Database, is_admin: bool
) -> None:
    if not is_admin:
        await state.clear()
        await message.answer(texts.ANON_ADMIN_ONLY)
        return
    value = _parse_price((message.text or "").strip())
    if value is None:
        await message.answer(texts.ANON_BAD_PRICE)
        return
    await db.set_setting(SETTING_KEYS["price"], value)
    await state.clear()
    await _render_cfg(message, db)


@router.message(AnonStates.number, F.text)
async def save_number(
    message: Message, state: FSMContext, db: Database, is_admin: bool
) -> None:
    if not is_admin:
        await state.clear()
        await message.answer(texts.ANON_ADMIN_ONLY)
        return
    value = (message.text or "").strip()
    if value == "-":
        value = ""
    if not _valid_number(value):
        await message.answer(texts.ANON_BAD_NUMBER)
        return
    await db.set_setting(SETTING_KEYS["number"], value)
    await state.clear()
    await _render_cfg(message, db)
