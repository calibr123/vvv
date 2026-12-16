from __future__ import annotations

import asyncio
import html
import logging
import shutil

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import FSInputFile, Message

from bot.config import Settings
from bot.db import Database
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
        "контейнера. Восстановление — ответь на это сообщение <code>/restore</code>."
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


def _attached(message: Message):
    """The database file this /restore refers to: sent with it, or replied to."""
    if message.document is not None:
        return message.document
    reply = message.reply_to_message
    if reply is not None and reply.document is not None:
        return reply.document
    return None


@router.message(Command("restore"))
async def handle_restore(
    message: Message, settings: Settings, is_admin: bool, db: Database
) -> None:
    """Puts a backup file from the chat back in place of the live database.

    Reply to the file with /restore (or send the file with the command as its
    caption). Without a file the command explains where a copy goes instead of
    touching anything: overwriting the panel database is irreversible, so it
    only ever happens with an explicit attachment in hand.
    """
    if not is_admin:
        await message.answer("Команда только для админов.")
        return

    document = _attached(message)
    if document is not None:
        await _apply(message, settings, db, document)
        return

    latest = backup.newest(settings.backups_dir)
    lines = [
        "♻️ <b>Восстановление</b>",
        "",
        "<blockquote>",
        "📨 <b>из чата</b>",
        "   ответь на файл бэкапа командой <code>/restore</code> —",
        "   панель подменит базу этим файлом",
        "",
        "📥 <b>своя копия на хосте</b>",
        "   положи <code>panel.db</code> в <code>WORK_DIR</code>",
        "",
        "🤖 <b>только заявки</b>",
        "   <code>python tools/restore_access.py --db data/panel.db "
        "--from-db panel-….db</code>",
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


async def _apply(message: Message, settings: Settings, db: Database, document) -> None:
    """Downloads the attachment, checks it, then swaps it in for panel.db."""
    incoming = settings.work_dir / f"restore-{document.file_unique_id}.db"
    settings.work_dir.mkdir(parents=True, exist_ok=True)

    try:
        await message.bot.download(document, destination=incoming)
    except Exception as exc:  # noqa: BLE001 - a failed download must not touch the panel
        log.warning("restore download failed: %s", exc)
        incoming.unlink(missing_ok=True)
        await message.answer(
            "⚠️ <b>Файл не скачался</b>\n"
            f"\n<blockquote>{html.escape(str(exc)[:200])}</blockquote>"
        )
        return

    found = await asyncio.to_thread(backup.inspect, incoming)
    if found is None:
        incoming.unlink(missing_ok=True)
        await message.answer(
            "🚫 <b>Это не база панели</b>\n"
            "\n"
            "<blockquote>"
            "нет таблиц <code>access</code> и <code>audience</code>, "
            "или файл обрезан\n"
            "база осталась на месте\n"
            "</blockquote>"
        )
        return

    # Keep what is live now before it is replaced: a restore from an older
    # snapshot should never be the reason today's requests are gone too.
    await asyncio.to_thread(
        backup.snapshot,
        settings.db_path,
        settings.backups_dir,
        settings.backup_keep,
        "before-restore",
    )

    await db.close()
    previous = settings.db_path.with_suffix(settings.db_path.suffix + ".replaced")
    try:
        if settings.db_path.exists():
            shutil.move(str(settings.db_path), str(previous))
        shutil.copyfile(incoming, settings.db_path)
    except OSError as exc:
        log.error("restore swap failed: %s", exc)
        if previous.exists() and not settings.db_path.exists():
            shutil.move(str(previous), str(settings.db_path))
        await db.connect()
        incoming.unlink(missing_ok=True)
        await message.answer(
            "⚠️ <b>Не удалось подменить базу</b>\n"
            f"\n<blockquote>{html.escape(str(exc)[:200])}</blockquote>\n"
            "\nбаза осталась прежней"
        )
        return
    finally:
        incoming.unlink(missing_ok=True)

    await db.connect()

    log.warning(
        "database replaced from chat: %s (%d people, %d rows), previous kept as %s",
        document.file_name,
        found["people"],
        found["rows"],
        previous.name,
    )
    await message.answer(
        "♻️ <b>База восстановлена</b>\n"
        "\n"
        "<blockquote>"
        f"👥 людей · <b>{found['people']}</b>\n"
        f"📦 строк · {found['rows']}\n"
        f"🗂 заявок · {found['counts'].get('access', 0)}\n"
        f"📄 из файла · <code>{html.escape(document.file_name or previous.name)}</code>"
        "</blockquote>\n"
        "\n"
        "Заявки, брендинг и кошельки на месте. Прежняя база сохранена рядом "
        f"как <code>{html.escape(previous.name)}</code>."
    )
