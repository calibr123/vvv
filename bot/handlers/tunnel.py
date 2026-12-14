from __future__ import annotations

import html

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.config import Settings
from bot.db import Database
from bot.services import netcheck, redirect, tunnel

router = Router(name="tunnel")


def _report(endpoint: str, verdict: dict, settings: Settings) -> str:
    mark = "✅" if not verdict["issue"] else "⚠️"
    dns = "ок" if verdict["dns"] else "не резолвится"
    health = (
        f"/health · {verdict['status']}"
        if verdict["status"]
        else "/health · нет ответа"
    )
    lines = [
        f"{mark} <b>C2</b>",
        "",
        "<blockquote>",
        f"🔗 <code>{html.escape(endpoint or '—')}</code>",
        f"🌍 dns · {dns}",
        f"🩺 {health}",
        f"⏳ одноразовый · {'да' if verdict['quick'] else 'нет'}",
        f"🏠 постоянный адрес · {'да' if redirect.enabled(settings) else 'нет'}",
        "</blockquote>",
    ]
    if verdict["issue"]:
        lines += [
            "",
            f"⚠️ <b>{html.escape(verdict['issue'])}</b>",
            "",
            "<blockquote>"
            "📦 сборка вшивает этот адрес в exe навсегда\n"
            "🔁 /tunnel поднимет новый (одноразовый, умрёт с панелью)\n"
            "🏠 постоянный: tools/worker (Cloudflare) — адрес не меняется,\n"
            "   старые exe оживают после переустановки туннеля"
            "</blockquote>",
        ]
    else:
        lines += ["", "✅ можно собирать — адрес ответил"]
    return "\n".join(lines)


@router.message(Command("c2"))
async def handle_c2(message: Message, settings: Settings, is_admin: bool) -> None:
    """Diagnoses the address every new build embeds."""
    if not is_admin:
        await message.answer("Команда только для админов.")
        return

    endpoint = netcheck.preferred(settings)
    verdict = await netcheck.check(
        endpoint, expected=netcheck.fingerprint(settings.api_secret)
    )
    await message.answer(_report(endpoint, verdict, settings))


@router.message(Command("setc2"))
async def handle_setc2(
    message: Message, settings: Settings, db: Database, is_admin: bool
) -> None:
    """Sets the permanent address without editing .env and redeploying.

    On a host that gives the panel its own domain (bothost, Render, VPS) this is
    the address every build should carry. The value lives in the database, so a
    restart keeps it; `/setc2 off` puts it back to whatever .env says.
    """
    if not is_admin:
        await message.answer("Команда только для админов.")
        return

    parts = (message.text or "").split(maxsplit=1)
    argument = parts[1].strip() if len(parts) > 1 else ""

    if argument.lower() in ("off", "clear", "сброс", "выкл"):
        netcheck.set_override("")
        await db.set_setting("c2_url", "")
        await message.answer(
            "🧹 <b>Адрес сброшен</b>\n"
            "\n"
            "<blockquote>"
            f"теперь беру из окружения: "
            f"<code>{html.escape(settings.c2_public_url or '—')}</code>"
            "</blockquote>"
        )
        return

    if not argument:
        current = netcheck.permanent(settings) or "—"
        live = tunnel.current_url() or "—"
        await message.answer(
            "🌐 <b>Адрес C2</b>\n"
            "\n"
            "<blockquote>"
            f"🏠 постоянный · <code>{html.escape(current)}</code>\n"
            f"⏳ живой туннель · <code>{html.escape(live)}</code>\n"
            f"🏭 платформа · <code>{html.escape(netcheck.autodetect() or '—')}</code>"
            "</blockquote>\n"
            "\n"
            "📝 поставить свой — <code>/setc2 https://домен</code>\n"
            "🧹 вернуть из .env — <code>/setc2 off</code>"
        )
        return

    candidate = argument if argument.startswith("http") else "https://" + argument
    candidate = candidate.rstrip("/")
    if netcheck.is_quick(candidate):
        await message.answer(
            "⚠️ <b>Это одноразовый туннель</b>\n"
            "\n"
            "<blockquote>"
            "он умрёт вместе с процессом, и все сборки под ним замолчат\n"
            "🏠 нужен постоянный: домен панели, Funnel или tools/worker"
            "</blockquote>"
        )
        return

    verdict = await netcheck.check(
        candidate, expected=netcheck.fingerprint(settings.api_secret)
    )
    if verdict["issue"]:
        await message.answer(
            "⚠️ <b>Адрес не принят</b>\n"
            "\n"
            "<blockquote>"
            f"🔗 <code>{html.escape(candidate)}</code>\n"
            f"❌ {html.escape(verdict['issue'])}"
            "</blockquote>\n"
            "\n"
            "Адрес должен отвечать на <code>/health</code> кодом 200 — иначе exe "
            "будет стучаться в пустоту."
        )
        return

    netcheck.set_override(candidate)
    await db.set_setting("c2_url", candidate)
    await message.answer(
        "✅ <b>Адрес сохранён</b>\n"
        "\n"
        f"<code>{html.escape(candidate)}</code>\n"
        "\n"
        "<blockquote>"
        "📦 новые сборки вшивают его в exe\n"
        "🛠 сделанные раньше — только пересобрать: адрес внутри них уже не изменить"
        "</blockquote>"
    )


@router.message(Command("tunnel"))
async def handle_tunnel(message: Message, settings: Settings, is_admin: bool) -> None:
    if not is_admin:
        await message.answer("Команда только для админов.")
        return

    # A permanent address that is not a redirector needs no tunnel at all: the
    # panel is already reachable where the builds point.
    stable = netcheck.permanent(settings)
    if stable and not redirect.enabled(settings):
        await message.answer(
            "🏠 <b>Туннель не нужен</b>\n"
            "\n"
            f"<code>{html.escape(stable)}</code>\n"
            "\n"
            "<blockquote>"
            "постоянный адрес уже настроен — сборки ходят прямо в панель\n"
            "🔍 проверка — /c2\n"
            "📝 сменить — /setc2"
            "</blockquote>"
        )
        return

    status = await message.answer("Поднимаю тоннель, это до минуты…")
    try:
        url = await tunnel.start(settings.work_dir, settings.server_port)
    except RuntimeError as exc:
        await status.edit_text(f"⚠️ {exc}")
        return

    # A permanent address is the whole point: the tunnel is disposable, the
    # address the exes carry is not. Repointing it here means builds made
    # before this run start delivering again without being rebuilt.
    permanent = ""
    if redirect.enabled(settings):
        ok, info = await redirect.publish(settings, url)
        permanent = info if ok else f"⚠️ не опубликован: {info}"

    if permanent and not permanent.startswith("⚠️"):
        tail = (
            "🏠 <b>постоянный адрес обновлён</b>\n"
            f"<code>{html.escape(permanent)}</code>\n"
            "\n"
            "<blockquote>"
            "📦 сборки ссылаются на него, а не на туннель\n"
            "♻️ после рестарта тоннеля они оживают сами — пересобирать не надо"
            "</blockquote>"
        )
    elif permanent:
        tail = permanent + "\n\n" + (
            "<blockquote>"
            "⚠️ тоннель живёт, пока живёт панель: после рестарта адрес сменится,\n"
            "а exe со старым замолчит навсегда\n"
            "🛠 постоянный адрес — tools/worker (см. README рядом)"
            "</blockquote>"
        )
    else:
        tail = (
            "<blockquote>"
            "⚠️ адрес живёт, пока живёт панель: после рестарта он сменится,\n"
            "а exe со старым адресом замолчит навсегда\n"
            "🛠 сборки, сделанные раньше, надо пересобрать\n"
            "🏠 чтобы этого не было — постоянный адрес: tools/worker"
            "</blockquote>"
        )

    await status.edit_text(
        "🌐 <b>Тоннель поднят</b>\n"
        "\n"
        f"<code>{html.escape(url)}</code>\n"
        "\n"
        f"{tail}\n"
        "\n"
        "🔍 проверка — /c2"
    )
