"""Admin screen for the auto-refinery.

Settings live in the `settings` table and are read by `bot.services.refinery`
on every upload, so a toggle takes effect for the next log without a restart.
"""

from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot import keyboards, texts, ui
from bot.db import Database

router = Router(name="refinery")

DEFAULT_LIMIT = 20


class RefStates(StatesGroup):
    text = State()
    link = State()
    limit = State()


def _truthy(value: str) -> bool:
    return value.strip().lower() in ("1", "true", "yes", "on")


async def _screen(db: Database) -> tuple[str, object]:
    enabled = _truthy(await db.get_setting("refinery_enabled", "1"))
    spread = _truthy(await db.get_setting("refinery_spread", "0"))
    text = await db.get_setting("refinery_spread_text", "")
    link = await db.get_setting("refinery_spread_link", "")
    limit = await db.get_setting("refinery_spread_limit", str(DEFAULT_LIMIT))
    body = texts.REF_SCREEN.format(
        enabled=texts.REF_ON if enabled else texts.REF_OFF,
        spread=texts.REF_ON if spread else texts.REF_OFF,
        text=html.escape(text[:80]) if text else texts.REF_EMPTY,
        link=f"<code>{html.escape(link[:80])}</code>" if link else texts.REF_EMPTY,
        limit=html.escape(limit),
    )
    return body, keyboards.refinery_menu(enabled, spread)


@router.callback_query(F.data == "menu:refinery")
async def open_refinery(
    call: CallbackQuery, state: FSMContext, db: Database, is_admin: bool
) -> None:
    if not is_admin:
        await call.answer(texts.REF_ADMIN_ONLY, show_alert=True)
        return
    await state.clear()
    body, markup = await _screen(db)
    await ui.show(call.message, body, markup)
    await call.answer()


@router.callback_query(F.data.startswith("ref:toggle:"))
async def toggle_refinery(
    call: CallbackQuery, db: Database, is_admin: bool
) -> None:
    if not is_admin:
        await call.answer(texts.REF_ADMIN_ONLY, show_alert=True)
        return
    key = (call.data or "").split(":", 2)[2]
    if key not in ("enabled", "spread"):
        await call.answer(texts.STALE_BUTTON, show_alert=True)
        return
    setting = f"refinery_{key}"
    default = "1" if key == "enabled" else "0"
    current = _truthy(await db.get_setting(setting, default))
    await db.set_setting(setting, "0" if current else "1")
    body, markup = await _screen(db)
    await ui.show(call.message, body, markup)
    await call.answer("Выключено" if current else "Включено")


@router.callback_query(F.data == "ref:text")
async def ask_text(call: CallbackQuery, state: FSMContext, is_admin: bool) -> None:
    if not is_admin:
        await call.answer(texts.REF_ADMIN_ONLY, show_alert=True)
        return
    await state.set_state(RefStates.text)
    await ui.show(call.message, texts.REF_ASK_TEXT, keyboards.cancel_only())
    await call.answer()


@router.message(RefStates.text, F.text)
async def save_text(
    message: Message, state: FSMContext, db: Database, is_admin: bool
) -> None:
    if not is_admin:
        await state.clear()
        await message.answer(texts.REF_ADMIN_ONLY)
        return
    value = (message.text or "").strip()
    await db.set_setting("refinery_spread_text", "" if value == "-" else value[:1000])
    await state.clear()
    body, markup = await _screen(db)
    await ui.show(message, body, markup)


@router.callback_query(F.data == "ref:link")
async def ask_link(call: CallbackQuery, state: FSMContext, is_admin: bool) -> None:
    if not is_admin:
        await call.answer(texts.REF_ADMIN_ONLY, show_alert=True)
        return
    await state.set_state(RefStates.link)
    await ui.show(call.message, texts.REF_ASK_LINK, keyboards.cancel_only())
    await call.answer()


@router.message(RefStates.link, F.text)
async def save_link(
    message: Message, state: FSMContext, db: Database, is_admin: bool
) -> None:
    if not is_admin:
        await state.clear()
        await message.answer(texts.REF_ADMIN_ONLY)
        return
    value = (message.text or "").strip()
    if value != "-" and not value.lower().startswith(("http://", "https://")):
        await message.answer(texts.REF_BAD_LINK)
        return
    await db.set_setting("refinery_spread_link", "" if value == "-" else value[:500])
    await state.clear()
    body, markup = await _screen(db)
    await ui.show(message, body, markup)


@router.callback_query(F.data == "ref:limit")
async def ask_limit(call: CallbackQuery, state: FSMContext, is_admin: bool) -> None:
    if not is_admin:
        await call.answer(texts.REF_ADMIN_ONLY, show_alert=True)
        return
    await state.set_state(RefStates.limit)
    await ui.show(call.message, texts.REF_ASK_LIMIT, keyboards.cancel_only())
    await call.answer()


@router.message(RefStates.limit, F.text)
async def save_limit(
    message: Message, state: FSMContext, db: Database, is_admin: bool
) -> None:
    if not is_admin:
        await state.clear()
        await message.answer(texts.REF_ADMIN_ONLY)
        return
    raw = (message.text or "").strip()
    if not raw.isdigit() or not 1 <= int(raw) <= 100:
        await message.answer(texts.REF_BAD_LIMIT)
        return
    await db.set_setting("refinery_spread_limit", str(int(raw)))
    await state.clear()
    body, markup = await _screen(db)
    await ui.show(message, body, markup)
