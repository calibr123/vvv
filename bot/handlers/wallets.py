"""The "Кошельки" screen: one address per network, saved once, used by links.

Same shape as the wallet list on the exchange app: a row per network, the
address under it, set / change / delete. A user approved under a cut sees the
screen read-only and is told why — his links pay to the main admin, not to him.
"""

from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot import keyboards, ui
from bot.config import Settings
from bot.handlers import invoice
from bot.db import PERCENT, Database
from bot.services import payout

router = Router(name="wallets")


class WalletForm(StatesGroup):
    address = State()


def _short(address: str) -> str:
    if len(address) <= 14:
        return address
    return f"{address[:8]}…{address[-6:]}"


def _screen(saved: dict[str, str], percent: bool) -> str:
    head = "👛 <b>Кошельки</b>"
    if percent:
        return (
            head
            + "\n\n<blockquote>Ты принят под процент — свой кошелёк поставить "
            "нельзя.\nВсе чеки, которые ты создаёшь, зачисляются на кошельки "
            "главного администратора.</blockquote>\n\n"
            + _rows(saved, mask=True)
        )
    return (
        head
        + "\n\n<blockquote>Адреса, куда зачисляются средства по твоим чекам.\n"
        "Один раз заполнил — ссылки берут их сами.</blockquote>\n\n"
        + _rows(saved)
        + "\n\nЖми сеть, чтобы вписать адрес."
    )


def _rows(saved: dict[str, str], mask: bool = False) -> str:
    """One line per network.

    Under a cut the addresses are not printed: they belong to the main admin and
    the person only needs to know the rail is covered.
    """
    lines: list[str] = []
    for item in payout.NETWORKS:
        address = saved.get(item.key, "")
        if address and mask:
            mark = "✅ задан"
        elif address:
            mark = f"✅ <code>{html.escape(_short(address))}</code>"
        else:
            mark = "— не задан"
        lines.append(f"<b>{html.escape(item.title)}</b> · {mark}")
    return "\n".join(lines)


async def show(
    message: Message,
    db: Database,
    settings: Settings,
    user_id: int,
    returning: bool = False,
) -> None:
    """The screen, and a way back to an unfinished invoice when there is one."""
    percent = await payout.is_percent(db, user_id)
    owner = settings.main_admin if percent else user_id
    saved = await db.list_wallets(owner)
    await ui.show(
        message,
        _screen(saved, percent),
        keyboards.wallets_menu(saved, percent, returning),
    )


@router.callback_query(F.data == "menu:wallets")
async def handle_menu(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    """Opens the wallet list; from the invoice's wallet step, keeps the draft."""
    returning = await state.get_state() == invoice.InvoiceForm.wallet.state
    if returning:
        await state.update_data(from_invoice=True)
    else:
        await state.clear()
    await show(call.message, db, settings, call.from_user.id, returning)
    await call.answer()


@router.message(Command("wallets"))
async def handle_command(
    message: Message, state: FSMContext, db: Database, settings: Settings
) -> None:
    await state.clear()
    await show(message, db, settings, message.from_user.id)


@router.callback_query(F.data.startswith("wal:pick:"))
async def handle_pick(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    user_id = call.from_user.id
    if await payout.is_percent(db, user_id):
        await call.answer(
            "Под процентом кошельки задаёт администратор", show_alert=True
        )
        return

    key = (call.data or "").split(":", 2)[2]
    item = payout.BY_KEY.get(key)
    if item is None:
        await call.answer("Неизвестная сеть", show_alert=True)
        return

    saved = await db.get_wallet(user_id, key)
    returning = (await state.get_data()).get("from_invoice", False)
    await state.set_state(WalletForm.address)
    await state.update_data(network=key, from_invoice=returning)

    current = (
        f"\nСейчас: <code>{html.escape(saved)}</code>" if saved else "\nСейчас пусто."
    )
    await ui.show(
        call.message,
        f"👛 <b>{html.escape(item.title)}</b>\n"
        f"\n"
        f"<blockquote>Пришли адрес для <b>{html.escape(item.title)}</b> "
        f"({html.escape(item.rail)}).\n"
        f"Нужен {html.escape(item.hint)}.{current}</blockquote>",
        keyboards.wallet_edit(key, bool(saved)),
    )
    await call.answer()


@router.callback_query(F.data == "wal:list")
async def handle_back(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    await state.clear()
    await show(call.message, db, settings, call.from_user.id)
    await call.answer()


@router.callback_query(F.data.startswith("wal:del:"))
async def handle_delete(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    key = (call.data or "").split(":", 2)[2]
    if not await payout.is_percent(db, call.from_user.id):
        await db.del_wallet(call.from_user.id, key)
    returning = await state.get_state() == invoice.InvoiceForm.wallet.state
    if returning:
        await state.update_data(from_invoice=True)
    else:
        await state.clear()
    await show(call.message, db, settings, call.from_user.id, returning)
    await call.answer("Удалён")


@router.message(WalletForm.address)
async def step_address(
    message: Message, state: FSMContext, db: Database, settings: Settings
) -> None:
    data = await state.get_data()
    key = data.get("network") or "ethereum"
    item = payout.network(key)
    value = (message.text or "").strip().replace(" ", "")

    if await payout.is_percent(db, message.from_user.id):
        await state.clear()
        await show(message, db, settings, message.from_user.id)
        return

    if not payout.fits(key, value):
        await message.answer(
            f"⚠️ Не похоже на адрес <b>{html.escape(item.title)}</b>.\n"
            f"<blockquote>Нужен {html.escape(item.hint)}</blockquote>"
        )
        return

    await db.set_wallet(message.from_user.id, key, value)
    returning = bool(data.get("from_invoice"))
    saved = await db.list_wallets(message.from_user.id)

    note = "Теперь чеки на этой сети зачисляются сюда."
    if not returning:
        await state.clear()
    if returning:
        # The invoice draft lives in the same FSM data: put the state back so the
        # "вернуться" button lands on the confirm screen, not on step one.
        await state.update_data(wallet=value, wallet_source="own")
        await state.set_state(invoice.InvoiceForm.wallet)
        note = "Возвращайся к чеку — адрес подставлен."

    await ui.show(
        message,
        f"✅ <b>{html.escape(item.title)}</b> сохранён\n"
        f"\n"
        f"<code>{html.escape(value)}</code>\n"
        f"\n"
        f"<blockquote>{note}</blockquote>",
        keyboards.wallets_menu(saved, False, returning),
    )


@router.callback_query(F.data == "wal:noop")
async def handle_noop(call: CallbackQuery) -> None:
    await call.answer()


@router.callback_query(F.data == "wal:hint")
async def handle_hint(call: CallbackQuery, db: Database, settings: Settings) -> None:
    percent = await payout.is_percent(db, call.from_user.id)
    if percent:
        await call.answer(
            "Под процентом кошельки задаёт администратор", show_alert=True
        )
        return
    await call.answer(
        "Жми на сеть — пришли адрес одним сообщением", show_alert=True
    )


__all__ = ["router", "show", "PERCENT"]
