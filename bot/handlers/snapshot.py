from __future__ import annotations

import asyncio
import html
import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import FSInputFile, Message

from bot.config import Settings
from bot.services import backup

router = Router(name="backup")
log = logging.getLogger("panel.backup")


@router.message(Command("backup"))
async def handle_backup(message: Message, settings: Settings, is_admin: bool) -> None:
    """Sends the live database into the admin chat, on demand.

    A host without a persistent volume erases `panel.db` on every deploy, and a
    join request (or the evidence that a build ran) is stored nowhere else. The
    scheduled snapshots already go to Telegram; this is the "give me one right
    now, before I redeploy" button.
    """
    if not is_admin:
        await message.answer("Команда только для админов.")
        return

    path = await asyncio.to_thread(
        backup.snapshot,
        settings.db_path,
        settings.backups_dir,
        settings.backup_keep,
        "manual",
    )
    if path is None:
        await message.answer(
            "🗄 <b>Бэкап не снят</b>\n"
            "\n"
            "<blockquote>"
            "базы пока нет — она появится после первой заявки\n"
            "</blockquote>"
        )
        return

    people = backup.people(path)
    builds = backup.total(path)
    caption = (
        "🗄 <b>Бэкап вручную</b>\n"
        "\n"
        "<blockquote>"
        f"👥 людей в базе · <b>{people}</b>\n"
        f"📦 строк в базе · {builds}\n"
        f"📄 <code>{html.escape(path.name)}</code>"
        "</blockquote>\n"
        "\n"
        "Сохрани файл: с него восстанавливается панель после пересборки "
        "контейнера. Восстановление — <code>/restore</code> рядом с файлом."
    )

    try:
        await message.answer_document(
            FSInputFile(path, filename=path.name), caption=caption
        )
    except Exception as exc:  # noqa: BLE001 - the snapshot stays on disk either way
        log.warning("manual snapshot delivery failed: %s", exc)
        await message.answer(
            "⚠️ <b>Файл не ушёл</b>\n"
            "\n"
            f"<blockquote>{html.escape(str(exc)[:200])}</blockquote>\n"
            "\n"
            f"Снапшот лежит на диске: <code>{html.escape(path.name)}</code>"
        )
        return

    log.info("manual snapshot sent: %s (%d people)", path.name, people)


@router.message(Command("restore"))
async def handle_restore(message: Message, settings: Settings, is_admin: bool) -> None:
    """Explains what to do with a backup file: reply to it with /restore.

    Overwriting the live database from a chat attachment is a destructive,
    irreversible write, so it is spelled out instead of silently applied: the
    snapshot the bot itself holds is the newest one on disk, and that is what a
    wiped container restores at boot.
    """
    if not is_admin:
        await message.answer("Команда только для админов.")
        return

    latest = backup.newest(settings.backups_dir)
    lines = [
        "♻️ <b>Восстановление</b>",
        "",
        "<blockquote>",
        "📥 <b>своя копия с диска</b>",
        "   положи <code>panel.db</code> в <code>WORK_DIR</code>,",
        "   рядом не должно быть пустой базы",
        "",
        "📨 <b>из чата</b>",
        "   скачай файл из сообщения с бэкапом,",
        "   залей его на хост в <code>WORK_DIR/panel.db</code>",
        "",
        "🤖 <b>локально</b>",
        "   <code>python tools/restore_access.py --db data/panel.db "
        "--from-db panel-….db</code> —",
        "   переносит только заявки, не трогая логи",
        "</blockquote>",
    ]
    if latest is not None:
        lines += [
            "",
            "🕘 последний снапшот на диске:",
            f"<code>{html.escape(latest.name)}</code> · "
            f"👥 {backup.people(latest)} людей",
        ]
    else:
        lines += [
            "",
            "🕘 снапшотов на диске нет — если они приходили в чат, "
            "бери оттуда",
        ]

    await message.answer("\n".join(lines))
