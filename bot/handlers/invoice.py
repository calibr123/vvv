"""Invoice links: the panel button that builds a payout page field by field.

`/check 500` is the fast path; this is the same link with the fields the page
prints taken from the operator instead of defaults — sender, description, the
card's last four, network, page language, recipient wallet and amount.

Two rules decide the receive address and neither can be skipped:

* a person approved normally pays out to the wallets he saved in the "Кошельки"
  screen; no saved wallet for that network means no link;
* a person approved under a cut never sets an address — his links pay to the
  main admin's wallets, so the money lands where the cut is counted.

Every link has a card with its fields, stats, copy/open buttons and a delete
action; the list pages through all of the owner's links.
"""

from __future__ import annotations

import html
import math
import re
import secrets
import time

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot import keyboards, ui
from bot.config import Settings
from bot.db import Database
from bot.services import i18n, payout
from bot.handlers.check import _amount
from bot.services import netcheck

router = Router(name="invoice")

DEFAULT_SENDER = "Web Payee"
DEFAULT_DESC = "Payout"
CHECKS_PER_PAGE = 5

STEPS_TOTAL = 7


class InvoiceForm(StatesGroup):
    amount = State()
    sender = State()
    desc = State()
    card = State()
    network = State()
    lang = State()
    wallet = State()


def _base_url(settings: Settings) -> str:
    """Host the links are printed on: the payout domain first, else the panel."""
    return (
        settings.payout_public_url
        or netcheck.permanent(settings)
        or (settings.c2_public_url or "")
    ).rstrip("/")


def _intro() -> str:
    return (
        "🧾 <b>Инвойс чеки</b>\n"
        "\n"
        "<blockquote>"
        "Страница выплаты, собранная под конкретный случай: отправитель, "
        "описание, последние 4 цифры карты, сеть, язык страницы, кошелёк "
        "получателя и сумма.\n"
        "Ссылка одна на чек, язык страницы переключается в её шапке."
        "</blockquote>\n"
        "\n"
        "Жми «Новый инвойс» и отвечай по шагам."
    )


def _col(row, name: str, default=""):
    return row[name] if name in row.keys() else default


def _stamp(ts: int) -> str:
    return time.strftime("%d.%m %H:%M", time.localtime(ts))


def _card_label(card: str | None) -> str:
    return f"Visa **** {card}" if card else "Visa **** (по умолчанию)"


def _summary(data: dict) -> str:
    amount = data.get("amount") or 0
    network = data.get("network") or "ethereum"
    wallet = data.get("wallet") or "—"
    whose = {
        "admin": "кошелёк администратора",
        "own": "твой кошелёк",
        "settings": "из настроек",
    }.get(data.get("wallet_source", ""), "")
    tail = f" <i>({whose})</i>" if whose else ""
    return (
        "<blockquote>"
        f"💵 <b>{amount:.2f} {html.escape(data.get('currency', 'USDT'))}</b>\n"
        f"👤 отправитель · {html.escape(data.get('sender') or DEFAULT_SENDER)}\n"
        f"📝 описание · {html.escape(data.get('desc') or DEFAULT_DESC)}\n"
        f"💳 карта · {html.escape(_card_label(data.get('card')))}\n"
        f"⛓ сеть · {html.escape(payout.network(network).title)}\n"
        f"🏦 зачисление · <code>{html.escape(wallet[:44])}</code>{tail}\n"
        f"🌐 язык · {html.escape(i18n.LANG_LABEL.get(i18n.normalize(data.get('lang')), i18n.DEFAULT_LANG))}"
        "</blockquote>"
    )


def _card_view(row, settings: Settings) -> str:
    """Full invoice card: every field the page prints, stats and the link."""
    link = payout.link(settings, row["id"])
    stored = i18n.normalize(_col(row, "lang", ""))
    return (
        f"🧾 <b>Чек {html.escape(row['invoice'])}</b>\n"
        "\n"
        "<blockquote>"
        f"💵 <b>{row['amount']:.2f} {html.escape(row['currency'])}</b>\n"
        f"👤 отправитель · {html.escape(_col(row, 'sender') or DEFAULT_SENDER)}\n"
        f"📝 описание · {html.escape(_col(row, 'desc_text') or DEFAULT_DESC)}\n"
        f"💳 карта · {html.escape(_card_label(_col(row, 'card')))}\n"
        f"⛓ сеть · {html.escape(payout.network(row['network']).title)}\n"
        f"🏦 зачисление · <code>{html.escape(row['wallet'] or '—')}</code>\n"
        f"🌐 язык · {html.escape(i18n.LANG_LABEL.get(stored, stored))}\n"
        f"🕒 создан · {_stamp(row['created'])}\n"
        f"📊 👁 открытий · {row['opens']} · 👛 подключений · {row['claims']}"
        "</blockquote>\n"
        "\n"
        f"<code>{html.escape(link)}</code>"
    )


def _step(title: str, body: str) -> str:
    return f"🧾 <b>{title}</b>\n\n<blockquote>{body}</blockquote>"


async def _owned(db: Database, owner: int, check_id: str):
    row = await db.get_check(check_id)
    if row is None or int(row["owner"]) != int(owner):
        return None
    return row


async def show_list(
    message: Message,
    db: Database,
    owner: int,
    settings: Settings,
    page: int = 1,
) -> None:
    total = await db.count_checks(owner)
    if not total:
        await ui.show(message, _intro(), keyboards.invoice_menu(False))
        return

    pages = max(1, math.ceil(total / CHECKS_PER_PAGE))
    page = min(max(1, page), pages)
    rows = await db.list_checks(
        owner, CHECKS_PER_PAGE, offset=(page - 1) * CHECKS_PER_PAGE
    )

    lines = [
        "🧾 <b>Инвойс чеки</b>",
        f"<i>страница {page}/{pages} · всего {total}</i>",
        "",
    ]
    for row in rows:
        link = payout.link(settings, row["id"])
        stored = i18n.normalize(_col(row, "lang", ""))
        lines.append(
            "<blockquote>"
            f"<b>{row['amount']:.2f} {html.escape(row['currency'])}</b> · "
            f"{html.escape(payout.network(row['network']).title)} · "
            f"{html.escape(i18n.LANG_LABEL.get(stored, stored))}\n"
            f"🧮 {html.escape(row['invoice'])} · 🕒 {_stamp(row['created'])}\n"
            f"👁 {row['opens']} · 👛 {row['claims']}\n"
            f"<code>{html.escape(link)}</code>"
            "</blockquote>"
        )
    lines += ["", "👇 жми на чек — карточка с копированием и удалением"]
    await ui.show(message, "\n".join(lines), keyboards.invoice_list(rows, page, pages))


async def _prompt_amount(message: Message) -> None:
    await ui.show(
        message,
        _step(
            f"Новый инвойс · шаг 1/{STEPS_TOTAL}",
            "Сумма чека — число, можно с тикером:\n"
            "<code>500</code>, <code>1 250</code>, <code>0.75 eth</code>",
        ),
        keyboards.invoice_step(skip=None),
    )


async def _prompt_sender(message: Message) -> None:
    await ui.show(
        message,
        _step(
            f"Шаг 2/{STEPS_TOTAL} · отправитель",
            f"Что стоит в строке «Отправитель».\n"
            f"Пропустить — <b>{DEFAULT_SENDER}</b>.",
        ),
        keyboards.invoice_step(skip="sender"),
    )


async def _prompt_desc(message: Message) -> None:
    await ui.show(
        message,
        _step(
            f"Шаг 3/{STEPS_TOTAL} · описание",
            f"Строка «Описание».\nПропустить — <b>{DEFAULT_DESC}</b>.",
        ),
        keyboards.invoice_step(skip="desc"),
    )


async def _prompt_card(message: Message) -> None:
    await ui.show(
        message,
        _step(
            f"Шаг 4/{STEPS_TOTAL} · карта",
            "Последние 4 цифры карты.\n"
            "Можно целиком — возьму последние четыре.\n"
            "Пропустить — подставлю из номера чека.",
        ),
        keyboards.invoice_step(skip="card"),
    )


async def _prompt_network(message: Message) -> None:
    await ui.show(
        message,
        _step(
            f"Шаг 5/{STEPS_TOTAL} · сеть",
            "Сеть, в которой чек будет выплачен.\n"
            "Кошелёк получателя берётся под эту сеть.",
        ),
        keyboards.invoice_networks(),
    )


async def _prompt_lang(message: Message) -> None:
    await ui.show(
        message,
        _step(
            f"Шаг 6/{STEPS_TOTAL} · язык страницы",
            "Язык, на котором страница откроется по умолчанию.\n"
            "Посетитель сможет переключить его в шапке страницы.",
        ),
        keyboards.invoice_langs(),
    )


@router.callback_query(F.data == "menu:invoice")
async def handle_menu(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    await state.clear()
    await show_list(call.message, db, call.from_user.id, settings)
    await call.answer()


@router.message(Command("invoice"))
async def handle_command(
    message: Message, state: FSMContext, db: Database, settings: Settings
) -> None:
    await state.clear()
    await show_list(message, db, message.from_user.id, settings)


@router.callback_query(F.data == "inv:new")
async def handle_new(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.update_data(lang=i18n.DEFAULT_LANG)
    await state.set_state(InvoiceForm.amount)
    await _prompt_amount(call.message)
    await call.answer()


@router.callback_query(F.data == "inv:cancel")
async def handle_cancel(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    await state.clear()
    await show_list(call.message, db, call.from_user.id, settings)
    await call.answer()


@router.callback_query(F.data == "inv:noop")
async def handle_noop(call: CallbackQuery) -> None:
    await call.answer()


@router.callback_query(F.data == "inv:list")
async def handle_list(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    await state.clear()
    await show_list(call.message, db, call.from_user.id, settings, page=1)
    await call.answer()


@router.callback_query(F.data.startswith("inv:page:"))
async def handle_page(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    raw = (call.data or "").split(":", 2)[2]
    try:
        page = int(raw)
    except ValueError:
        page = 1
    await state.clear()
    await show_list(call.message, db, call.from_user.id, settings, page=page)
    await call.answer()


@router.callback_query(F.data.startswith("inv:show:"))
async def handle_show(
    call: CallbackQuery, db: Database, settings: Settings
) -> None:
    check_id = (call.data or "").split(":", 2)[2]
    row = await _owned(db, call.from_user.id, check_id)
    if row is None:
        await call.answer("Чек не найден", show_alert=True)
        return
    link = payout.link(settings, check_id)
    await ui.show(
        call.message, _card_view(row, settings), keyboards.invoice_card(check_id, link)
    )
    await call.answer()


@router.callback_query(F.data.startswith("inv:del:"))
async def handle_delete_ask(
    call: CallbackQuery, db: Database, settings: Settings
) -> None:
    check_id = (call.data or "").split(":", 2)[2]
    row = await _owned(db, call.from_user.id, check_id)
    if row is None:
        await call.answer("Чек не найден", show_alert=True)
        return
    await ui.show(
        call.message,
        "🗑 <b>Удалить чек?</b>\n"
        "\n"
        "<blockquote>"
        f"🧮 {html.escape(row['invoice'])} · "
        f"<b>{row['amount']:.2f} {html.escape(row['currency'])}</b>\n"
        f"⛓ {html.escape(payout.network(row['network']).title)} · "
        f"👁 {row['opens']} · 👛 {row['claims']}\n"
        "Ссылка перестанет открываться сразу после удаления."
        "</blockquote>",
        keyboards.invoice_delete_confirm(check_id),
    )
    await call.answer()


@router.callback_query(F.data.startswith("inv:delok:"))
async def handle_delete(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    check_id = (call.data or "").split(":", 2)[2]
    deleted = await db.del_check(check_id, call.from_user.id)
    if not deleted:
        await call.answer("Чек не найден", show_alert=True)
        return
    await state.clear()
    await show_list(call.message, db, call.from_user.id, settings, page=1)
    await call.answer("Удалён")


@router.message(InvoiceForm.amount)
async def step_amount(message: Message, state: FSMContext) -> None:
    amount = _amount((message.text or "").strip())
    if amount is None:
        await message.answer(
            "⚠️ Это не сумма. Число: <code>500</code> или <code>0.75 eth</code>."
        )
        return

    currency = "USDT"
    raw = (message.text or "").strip().lower().split()
    if len(raw) > 1 and raw[-1].isalpha() and len(raw[-1]) <= 10:
        if raw[-1] not in i18n.ALIASES and raw[-1] not in (
            "eth",
            "ethereum",
            "bsc",
            "bnb",
            "tron",
            "trc20",
            "sol",
            "solana",
            "spl",
            "erc20",
            "bep20",
        ):
            currency = raw[-1].upper()

    await state.update_data(amount=amount, currency=currency)
    await state.set_state(InvoiceForm.sender)
    await _prompt_sender(message)


@router.callback_query(F.data == "inv:skip:sender")
async def skip_sender(call: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(sender=DEFAULT_SENDER)
    await state.set_state(InvoiceForm.desc)
    await _prompt_desc(call.message)
    await call.answer()


@router.message(InvoiceForm.sender)
async def step_sender(message: Message, state: FSMContext) -> None:
    value = (message.text or "").strip()[:48] or DEFAULT_SENDER
    await state.update_data(sender=value)
    await state.set_state(InvoiceForm.desc)
    await _prompt_desc(message)


@router.callback_query(F.data == "inv:skip:desc")
async def skip_desc(call: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(desc=DEFAULT_DESC)
    await state.set_state(InvoiceForm.card)
    await _prompt_card(call.message)
    await call.answer()


@router.message(InvoiceForm.desc)
async def step_desc(message: Message, state: FSMContext) -> None:
    value = (message.text or "").strip()[:64] or DEFAULT_DESC
    await state.update_data(desc=value)
    await state.set_state(InvoiceForm.card)
    await _prompt_card(message)


@router.callback_query(F.data == "inv:skip:card")
async def skip_card(call: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(card="")
    await state.set_state(InvoiceForm.network)
    await _prompt_network(call.message)
    await call.answer()


@router.message(InvoiceForm.card)
async def step_card(message: Message, state: FSMContext) -> None:
    digits = re.sub(r"\D", "", message.text or "")
    if len(digits) < 4:
        await message.answer(
            "⚠️ Нужны хотя бы 4 цифры. Например <code>1234</code>."
        )
        return
    await state.update_data(card=digits[-4:])
    await state.set_state(InvoiceForm.network)
    await _prompt_network(message)


@router.callback_query(F.data.startswith("inv:net:"))
async def step_network(call: CallbackQuery, state: FSMContext) -> None:
    key = (call.data or "").split(":", 2)[2]
    # A rail kept only as a receive address has no payout path, so a link on it
    # would open a wallet that cannot pay. The button is not shown; this also
    # refuses a crafted callback.
    if key not in payout.BY_KEY or not payout.network(key).payable:
        await call.answer("Неизвестная сеть", show_alert=True)
        return
    await state.update_data(network=key)
    await state.set_state(InvoiceForm.lang)
    await call.answer()
    await _prompt_lang(call.message)


@router.callback_query(InvoiceForm.lang, F.data.startswith("inv:lang:"))
async def step_lang(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    code = (call.data or "").split(":", 2)[2]
    if code not in i18n.LANGS:
        await call.answer("Неизвестный язык", show_alert=True)
        return
    await state.update_data(lang=code)
    await call.answer()
    await _ask_wallet(call.message, state, db, settings, call.from_user.id)


async def _ask_wallet(
    message: Message,
    state: FSMContext,
    db: Database,
    settings: Settings,
    user_id: int,
) -> None:
    """Step 7 resolves itself; only a person who must type gets a prompt.

    A cut user has no address to enter — his target is the admin's wallet or the
    link cannot be made. Everyone else sees his saved wallet as one tap.
    """
    data = await state.get_data()
    key = data.get("network") or "ethereum"
    item = payout.network(key)

    if await payout.is_percent(db, user_id):
        target = await payout.admin_target(db, settings, key)
        if not target:
            await ui.show(
                message,
                "⚠️ <b>Сеть не настроена</b>\n"
                "\n"
                f"<blockquote>Ты под процентом: чеки уходят на кошельки "
                f"главного администратора, а для <b>{html.escape(item.title)}</b> "
                f"он ещё не задал адрес.\n"
                f"Напиши админу, чтобы он открыл «👛 Кошельки» и заполнил "
                f"{html.escape(item.title)}.</blockquote>",
                keyboards.invoice_menu(False),
            )
            await state.clear()
            return
        await state.update_data(wallet=target, wallet_source="admin")
        await _confirm(message, state, settings)
        return

    saved = await db.get_wallet(user_id, key)
    if payout.fits(key, saved):
        await state.set_state(InvoiceForm.wallet)
        await ui.show(
            message,
            _step(
                f"Шаг 7/{STEPS_TOTAL} · кошелёк получателя",
                f"Твой сохранённый адрес для <b>{html.escape(item.title)}</b>:\n"
                f"<code>{html.escape(saved)}</code>\n"
                f"Жми «Мой адрес» — или пришли другой.",
            ),
            keyboards.invoice_wallet(key, saved),
        )
        return

    await state.set_state(InvoiceForm.wallet)
    await ui.show(
        message,
        _step(
            f"Шаг 7/{STEPS_TOTAL} · кошелёк получателя",
            f"Для <b>{html.escape(item.title)}</b> адрес не сохранён.\n"
            f"Нужен {html.escape(item.hint)} — пришли его одним сообщением "
            f"или заполни «👛 Кошельки».\n"
            f"<i>Без адреса чек не создаётся: страница не должна "
            f"обещать выплату, которой некуда прийти.</i>",
        ),
        keyboards.invoice_wallet(key, ""),
    )


@router.callback_query(F.data == "inv:use")
async def use_saved(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    data = await state.get_data()
    key = data.get("network") or "ethereum"
    saved = await db.get_wallet(call.from_user.id, key)
    if not payout.fits(key, saved):
        await call.answer("Адрес пропал — пришли его заново", show_alert=True)
        return
    await state.update_data(wallet=saved, wallet_source="own")
    await _confirm(call.message, state, settings)
    await call.answer()


@router.message(InvoiceForm.wallet)
async def step_wallet(
    message: Message, state: FSMContext, db: Database, settings: Settings
) -> None:
    data = await state.get_data()
    key = data.get("network") or "ethereum"
    item = payout.network(key)
    value = (message.text or "").strip().replace(" ", "")

    if await payout.is_percent(db, message.from_user.id):
        await message.answer(
            "⚠️ <b>Под процентом свой адрес не ставится</b>\n"
            "\n"
            "<blockquote>Твои чеки зачисляются на кошельки главного "
            "администратора — он задаёт их в «👛 Кошельки».</blockquote>",
            reply_markup=keyboards.invoice_cancel(),
        )
        return

    if not payout.fits(key, value):
        await message.answer(
            f"⚠️ Не похоже на адрес <b>{html.escape(item.title)}</b>.\n"
            f"<blockquote>Нужен {html.escape(item.hint)}</blockquote>"
        )
        return

    await db.set_wallet(message.from_user.id, key, value)
    await state.update_data(wallet=value, wallet_source="own")
    await _confirm(message, state, settings)


async def _confirm(message: Message, state: FSMContext, settings: Settings) -> None:
    data = await state.get_data()
    note = (
        "Средства уйдут на кошелёк администратора: ты под процентом."
        if data.get("wallet_source") == "admin"
        else "Средства уйдут на твой сохранённый кошелёк."
    )
    await state.set_state(InvoiceForm.wallet)
    await ui.show(
        message,
        "🧾 <b>Проверь чек</b>\n\n" + _summary(data) + f"\n\n<i>{note}</i>",
        keyboards.invoice_confirm(),
    )


@router.callback_query(F.data == "inv:resume")
async def resume_invoice(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    """Back from the wallets screen: the draft is intact, re-ask for the step."""
    data = await state.get_data()
    if not data.get("amount"):
        await state.clear()
        await show_list(call.message, db, call.from_user.id, settings)
        await call.answer("Чек потерялся — начни заново", show_alert=True)
        return
    if data.get("wallet_source") == "own" and data.get("wallet"):
        await _confirm(call.message, state, settings)
    else:
        await _ask_wallet(call.message, state, db, settings, call.from_user.id)
    await call.answer()


@router.callback_query(F.data == "inv:go")
async def handle_create(
    call: CallbackQuery,
    state: FSMContext,
    db: Database,
    settings: Settings,
) -> None:
    data = await state.get_data()
    amount = float(data.get("amount") or 0)
    if amount <= 0:
        await call.answer("Сумма потерялась — начни заново", show_alert=True)
        return

    key = data.get("network") or "ethereum"
    target, source = await payout.resolve(db, settings, call.from_user.id, key)
    if not target:
        await call.answer(
            "Кошелёк не задан — открой «👛 Кошельки» и заполни сеть",
            show_alert=True,
        )
        return

    base = _base_url(settings)
    if not base:
        await call.answer("Нет постоянного адреса — задай C2_PUBLIC_URL", show_alert=True)
        return

    check_id = secrets.token_urlsafe(6).replace("-", "a").replace("_", "b")[:8]
    invoice = "SYS-" + secrets.token_hex(4)
    await db.add_check(
        check_id,
        call.from_user.id,
        amount,
        data.get("currency", "USDT"),
        key,
        invoice,
        target,
        target,
        data.get("lang", i18n.DEFAULT_LANG),
        sender=data.get("sender") or DEFAULT_SENDER,
        desc_text=data.get("desc") or DEFAULT_DESC,
        card=data.get("card") or "",
    )
    await state.clear()

    link = payout.link(settings, check_id)
    await ui.show(
        call.message,
        "🧾 <b>Чек готов</b>\n\n"
        + _summary({**data, "network": key, "wallet": target,
                    "wallet_source": source})
        + "\n\n"
        f"🧮 <code>{html.escape(invoice)}</code>\n"
        f"<code>{html.escape(link)}</code>\n"
        "\n"
        "<blockquote>📋 копирование и 🔗 открытие — кнопками ниже\n"
        "🗂 все чеки и удаление — в «Мои чеки»\n"
        "🌐 язык переключается в шапке страницы</blockquote>",
        keyboards.invoice_created(check_id, link),
    )
    await call.answer("Создан")
