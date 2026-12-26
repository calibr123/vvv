"""The "Анон" offer: an anonymous Telegram number behind a $50 access.

A worker opens `/anon` (or the «🕶 Анон» menu button). Without paid access he
sees the locked screen and a «Купить доступ» button that names the contacts —
@teausd and @vbilads — who sell the access. An admin toggles the access per
worker in «Юзеры»; from then on `/anon` renders the offer: price, number and
the wallet to send the money to.

The offer speaks the worker's own language (ru/en/ja/zh) picked under the
offer; empty means the admin's default from `settings`. The admin configures
wallet, default language, price and number globally.
"""

from __future__ import annotations

import html
import logging
import math

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot import keyboards, texts, ui
from bot.db import Database
from bot.services import i18n

router = Router(name="anon")
log = logging.getLogger("panel.anon")

DEFAULT_LANG = "ru"
DEFAULT_PRICE = "50"
MAX_PRICE = 100_000.0
# Telegram usernames that sell Anon access; shown on the locked screen.
BUY_CONTACTS: tuple[str, ...] = ("teausd", "vbilads")

SETTING_KEYS = {
    "wallet": "anon_wallet",
    "price": "anon_price",
    "number": "anon_number",
}


class AnonStates(StatesGroup):
    wallet = State()
    price = State()
    number = State()


def _lang(value: str) -> str:
    return value if value in i18n.LANGS else DEFAULT_LANG


def _esc(value: str, fallback: str = "—") -> str:
    return html.escape(value) if value else fallback


def _contacts_html() -> str:
    return " · ".join(
        f'<a href="https://t.me/{name}">@{name}</a>' for name in BUY_CONTACTS
    )


def _lang_label(code: str) -> str:
    for key, label in keyboards.ANON_LANG_CHOICES:
        if key == code:
            return label
    return i18n.LANG_LABEL.get(code, code)


async def _config(db: Database, user_id: int | None = None) -> dict[str, str]:
    """Admin defaults; `lang` picks up the worker's own choice when there is one."""
    wallet = (await db.get_setting("anon_wallet", "")).strip()
    default_lang = _lang((await db.get_setting("anon_lang", DEFAULT_LANG)).strip())
    price = (await db.get_setting("anon_price", DEFAULT_PRICE)).strip() or DEFAULT_PRICE
    number = (await db.get_setting("anon_number", "")).strip()

    lang = default_lang
    if user_id is not None:
        row = await db.anon_row(user_id)
        if row is not None and row["lang"]:
            lang = _lang(row["lang"].strip())
    return {
        "wallet": wallet,
        "lang": lang,
        "default_lang": default_lang,
        "price": price,
        "number": number,
    }


def _offer_body(cfg: dict[str, str]) -> str:
    template = texts.ANON_OFFER.get(cfg["lang"], texts.ANON_OFFER[DEFAULT_LANG])
    return template.format(
        number=_esc(cfg["number"]),
        price=html.escape(cfg["price"]),
        wallet=_esc(cfg["wallet"]),
    )


async def _render_anon(
    message: Message, db: Database, is_admin: bool, user_id: int
) -> None:
    cfg = await _config(db, user_id)
    granted = is_admin or await db.anon_granted(user_id)
    if not granted:
        await ui.show(
            message,
            texts.ANON_LOCKED.format(price=html.escape(cfg["price"])),
            keyboards.anon_offer(granted=False, is_admin=is_admin),
        )
        return
    await ui.show(
        message,
        _offer_body(cfg),
        keyboards.anon_offer(granted=True, is_admin=is_admin),
    )


async def _render_cfg(message: Message, db: Database) -> None:
    cfg = await _config(db)
    body = texts.ANON_CFG.format(
        wallet=f"<code>{html.escape(cfg['wallet'])}</code>"
        if cfg["wallet"]
        else texts.ANON_CFG_EMPTY,
        lang=i18n.LANG_LABEL.get(cfg["default_lang"], cfg["default_lang"]),
        price=html.escape(cfg["price"]),
        number=f"<code>{html.escape(cfg['number'])}</code>"
        if cfg["number"]
        else texts.ANON_CFG_EMPTY,
    )
    await ui.show(message, body, keyboards.anon_cfg())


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


# Worker side ---------------------------------------------------------------


@router.message(Command("anon"))
async def anon_command(message: Message, db: Database, is_admin: bool) -> None:
    await _render_anon(message, db, is_admin, message.from_user.id)


@router.callback_query(F.data == "anon:open")
async def open_offer(
    call: CallbackQuery, state: FSMContext, db: Database, is_admin: bool
) -> None:
    await state.clear()
    await _render_anon(call.message, db, is_admin, call.from_user.id)
    await call.answer()


@router.callback_query(F.data == "anon:buy")
async def buy_access(call: CallbackQuery, db: Database) -> None:
    price = (await db.get_setting("anon_price", DEFAULT_PRICE)).strip() or DEFAULT_PRICE
    await ui.show(
        call.message,
        texts.ANON_BUY.format(
            price=html.escape(price),
            contacts=_contacts_html(),
        ),
        keyboards.anon_buy_back(),
    )
    await call.answer()


@router.callback_query(F.data == "anon:lang")
async def open_langs(call: CallbackQuery, db: Database, is_admin: bool) -> None:
    if not (is_admin or await db.anon_granted(call.from_user.id)):
        await call.answer(texts.ANON_LOCKED_ALERT, show_alert=True)
        return
    cfg = await _config(db, call.from_user.id)
    await ui.show(
        call.message, texts.ANON_LANG_MENU, keyboards.anon_lang_menu(cfg["lang"])
    )
    await call.answer()


@router.callback_query(F.data.startswith("anon:lang:"))
async def save_lang(
    call: CallbackQuery, state: FSMContext, db: Database, is_admin: bool
) -> None:
    user_id = call.from_user.id
    if not (is_admin or await db.anon_granted(user_id)):
        await call.answer(texts.ANON_LOCKED_ALERT, show_alert=True)
        return
    code = (call.data or "").split(":")[-1]
    if code not in i18n.LANGS:
        await call.answer(texts.STALE_BUTTON, show_alert=True)
        return
    await state.clear()
    await db.set_anon_lang(user_id, code)
    await _render_anon(call.message, db, is_admin, user_id)
    await call.answer(texts.ANON_MY_LANG_SAVED)


# Admin side: global defaults ----------------------------------------------


@router.callback_query(F.data == "anon:cfg")
async def open_cfg(
    call: CallbackQuery, state: FSMContext, db: Database, is_admin: bool
) -> None:
    if not is_admin:
        await call.answer(texts.ANON_ADMIN_ONLY, show_alert=True)
        return
    await state.clear()
    await _render_cfg(call.message, db)
    await call.answer()


@router.callback_query(F.data == "anon:glang")
async def open_glangs(call: CallbackQuery, db: Database, is_admin: bool) -> None:
    if not is_admin:
        await call.answer(texts.ANON_ADMIN_ONLY, show_alert=True)
        return
    cfg = await _config(db)
    await ui.show(
        call.message, texts.ANON_LANGS, keyboards.anon_glangs(cfg["default_lang"])
    )
    await call.answer()


@router.callback_query(F.data.startswith("anon:glang:"))
async def save_glang(
    call: CallbackQuery, state: FSMContext, db: Database, is_admin: bool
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
