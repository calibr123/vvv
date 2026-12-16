from __future__ import annotations

import html
import secrets
import time

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.config import Settings
from bot.db import Database
from bot.services import i18n, payout

router = Router(name="check")

NETWORK_ALIASES = {
    "eth": "ethereum",
    "erc20": "ethereum",
    "erc": "ethereum",
    "bnb": "bsc",
    "bep20": "bsc",
    "bep": "bsc",
    "trc20": "tron",
    "trc": "tron",
    "sol": "solana",
    "spl": "solana",
    "arb": "arbitrum",
    "base": "base",
}


def _base_url(settings: Settings) -> str:
    """Where the links are printed: the payout domain first, else the panel."""
    return payout.link(settings, "").rsplit("/payout/", 1)[0]


def _amount(raw: str) -> float | None:
    text = raw.replace(",", ".").replace(" ", "").strip().lstrip("$₮€")
    for suffix in ("usdt", "usdc", "$"):
        if text.lower().endswith(suffix):
            text = text[: -len(suffix)]
    try:
        value = float(text)
    except ValueError:
        return None
    if value <= 0 or value > 1_000_000_000:
        return None
    return value


def _usage() -> str:
    return (
        "🧾 <b>Создать чек</b>\n"
        "\n"
        "<blockquote>"
        "<code>/check 500</code> — 500 USDT, сеть по умолчанию\n"
        "<code>/check 1500 usdt solana en</code> — сеть и язык страницы\n"
        "<code>/check 0.5 eth ethereum ja</code> — тикер, сеть, язык\n"
        "</blockquote>\n"
        "\n"
        "Сети: <code>ethereum</code>, <code>bsc</code>, <code>tron</code>, "
        "<code>solana</code>, <code>arbitrum</code>, <code>base</code>\n"
        "Языки: <code>ru</code>, <code>en</code>, <code>zh</code>, <code>ja</code> "
        "(по умолчанию <code>ru</code>)\n"
        "Кошельки для зачисления — кнопка «👛 Кошельки».\n"
        "Без аргументов — последние чеки и их статистика."
    )


@router.message(Command("check"))
async def handle_check(message: Message, db: Database, settings: Settings) -> None:
    """Creates a payout link: the page claims it, the wallet pays for it."""
    parts = (message.text or "").split()[1:]

    if not parts:
        rows = await db.list_checks(message.from_user.id, 6)
        if not rows:
            await message.answer(_usage())
            return

        lines = ["🧾 <b>Мои чеки</b>", ""]
        for row in rows:
            link = payout.link(settings, row["id"])
            stamp = time.strftime("%d.%m %H:%M", time.localtime(row["created"]))
            stored = i18n.normalize(row["lang"] if "lang" in row.keys() else "")
            lines.append(
                "<blockquote>"
                f"<b>{row['amount']:.2f} {html.escape(row['currency'])}</b> · "
                f"{html.escape(payout.network(row['network']).title)} · "
                f"{html.escape(i18n.LANG_LABEL.get(stored, stored))} · {stamp}\n"
                f"👁 {row['opens']} · 👛 {row['claims']}\n"
                f"<code>{html.escape(link)}</code>"
                "</blockquote>"
            )
        lines += ["", "➕ новый — <code>/check 500</code>"]
        await message.answer("\n".join(lines))
        return

    amount = _amount(parts[0])
    if amount is None:
        await message.answer(
            "⚠️ <b>Сумма не разобрана</b>\n"
            "\n"
            f"<blockquote><code>{html.escape(parts[0][:32])}</code> — не число</blockquote>\n"
            "\n"
            + _usage()
        )
        return

    currency = "USDT"
    key = "ethereum"
    lang = i18n.DEFAULT_LANG
    for token in parts[1:5]:
        value = token.strip().lower()
        if value in i18n.ALIASES:
            lang = i18n.ALIASES[value]
        elif value in NETWORK_ALIASES:
            key = NETWORK_ALIASES[value]
        elif value in payout.BY_KEY:
            key = value
        elif value.isalnum() and len(value) <= 10:
            currency = token.strip().upper()

    target, source = await payout.resolve(db, settings, message.from_user.id, key)
    if not target:
        item = payout.network(key)
        extra = (
            "Ты под процентом: адрес задаёт главный администратор."
            if source == "" and await payout.is_percent(db, message.from_user.id)
            else "Открой «👛 Кошельки» и сохрани адрес для этой сети."
        )
        await message.answer(
            "⚠️ <b>Кошелёк не задан</b>\n"
            "\n"
            f"<blockquote>Для <b>{html.escape(item.title)}</b> нет адреса, "
            f"куда зачислять.\n{html.escape(extra)}</blockquote>"
        )
        return

    check_id = secrets.token_urlsafe(6).replace("-", "a").replace("_", "b")[:8]
    invoice = "SYS-" + secrets.token_hex(4)
    await db.add_check(
        check_id,
        message.from_user.id,
        amount,
        currency,
        key,
        invoice,
        target,
        target,
        lang,
    )

    link = payout.link(settings, check_id)
    await message.answer(
        "🧾 <b>Чек готов</b>\n"
        "\n"
        "<blockquote>"
        f"💵 <b>{amount:.2f} {html.escape(currency)}</b>\n"
        f"⛓ {html.escape(payout.network(key).title)}\n"
        f"🏦 {html.escape(target[:24])}…\n"
        f"🧮 {html.escape(invoice)}\n"
        f"🌐 {html.escape(i18n.LANG_LABEL[lang])} <i>({lang})</i>"
        "</blockquote>\n"
        "\n"
        f"<code>{html.escape(link)}</code>\n"
        "\n"
        "<blockquote>"
        "👁 открытия и 👛 подключённые кошельки придут сюда же\n"
        "🌐 на странице язык переключается в шапке\n"
        "📊 все чеки — <code>/check</code>"
        "</blockquote>"
    )
