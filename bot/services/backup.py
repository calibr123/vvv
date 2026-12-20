from __future__ import annotations

import logging
import shutil
import sqlite3
import time
from pathlib import Path
from typing import Any

log = logging.getLogger("panel.backup")

# Tables that hold the things a wipe actually destroys. `settings` alone is not
# enough to tell an empty install from a destroyed one.
COUNTED = ("access", "audience", "builds", "logs")


def _counts(path: Path) -> dict[str, int]:
    if not path.exists():
        return {}
    try:
        db = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, timeout=5)
    except sqlite3.Error:
        return {}
    try:
        out: dict[str, int] = {}
        for table in COUNTED:
            try:
                out[table] = int(
                    db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                )
            except sqlite3.Error:
                continue
        return out
    finally:
        db.close()


def people(path: Path) -> int:
    """Rows that represent a human the panel knows about."""
    counts = _counts(path)
    return counts.get("access", 0) + counts.get("audience", 0)


def total(path: Path) -> int:
    return sum(_counts(path).values())


def inspect(path: Path) -> dict | None:
    """Reads a candidate file as a panel database, or None when it is not one.

    A restore from a chat attachment is irreversible, so the check happens on a
    read-only handle before the live file is touched: a JPEG with a `.db` name,
    a half-written copy, or some other SQLite file all have to be refused here,
    while the old database is still in place.
    """
    if not path.exists():
        return None
    try:
        db = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, timeout=10)
    except sqlite3.Error:
        return None
    try:
        tables = {
            str(row[0])
            for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        # `access` alone would accept any old copy; the pair is what a panel
        # database looks like, and what a stranger's sqlite file does not.
        if not {"access", "audience"} <= tables:
            return None
        counts: dict[str, int] = {}
        for table in COUNTED:
            if table in tables:
                try:
                    counts[table] = int(
                        db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                    )
                except sqlite3.Error:
                    counts[table] = 0
        return {
            "tables": sorted(tables),
            "counts": counts,
            "people": counts.get("access", 0) + counts.get("audience", 0),
            "rows": sum(counts.values()),
        }
    except sqlite3.Error:
        return None
    finally:
        db.close()


def newest(backups_dir: Path) -> Path | None:
    if not backups_dir.exists():
        return None
    snapshots = sorted(backups_dir.glob("panel-*.db"), key=lambda p: p.name)
    return snapshots[-1] if snapshots else None


def prune(backups_dir: Path, keep: int = 30) -> int:
    if keep <= 0 or not backups_dir.exists():
        return 0
    snapshots = sorted(backups_dir.glob("panel-*.db"), key=lambda p: p.name)
    stale = snapshots[:-keep]
    for path in stale:
        path.unlink(missing_ok=True)
    return len(stale)


def snapshot(db_path: Path, backups_dir: Path, keep: int = 30, tag: str = "auto") -> Path | None:
    """Copies the live database into backups/ through the SQLite backup API.

    The API takes a consistent copy while the bot keeps writing in WAL/journal
    mode, so the snapshot is never a half-written file. Returns None when the
    database does not exist yet or holds nothing worth keeping.
    """
    if not db_path.exists():
        return None
    try:
        src = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True, timeout=10)
    except sqlite3.Error as exc:
        log.warning("backup skipped: cannot open %s (%s)", db_path, exc)
        return None

    backups_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    target = backups_dir / f"panel-{stamp}-{tag}.db"
    try:
        dst = sqlite3.connect(target)
        try:
            src.backup(dst)
        finally:
            dst.close()
    except sqlite3.Error as exc:
        log.warning("backup failed: %s", exc)
        target.unlink(missing_ok=True)
        return None
    finally:
        src.close()

    removed = prune(backups_dir, keep)
    log.info(
        "backup: %s (%d rows, %d old snapshots pruned)",
        target.name,
        total(target),
        removed,
    )
    return target


def _set_aside(db_path: Path) -> None:
    """Moves the live database (and any WAL sidecars) out of the way.

    A stale -wal/-shm pair next to a freshly copied panel.db would be replayed
    on top of the restored file, so they travel with the database they belong
    to. Never deletes: the old file stays for inspection as *.wiped.
    """
    for path in (db_path, Path(str(db_path) + "-wal"), Path(str(db_path) + "-shm")):
        if not path.exists():
            continue
        target = Path(str(path) + ".wiped")
        try:
            shutil.move(str(path), str(target))
        except OSError as exc:
            log.warning("could not set aside %s: %s", path.name, exc)


def _snapshot_name(name: str) -> str:
    base = Path(name or "").name
    if not base.startswith("panel-") or not base.endswith(".db"):
        return ""
    return base


async def restore_from_telegram(bot: Any, settings: Any) -> Path | None:
    """Puts the newest pinned backup from an admin chat back after a wipe.

    A host without a persistent volume erases WORK_DIR (and backups/) on every
    rebuild, so the local snapshot is gone. Telegram is the copy that survives:
    the bot pins the latest snapshot in each admin chat, and `getChat` exposes
    the pinned message on a blank boot without reading chat history. Returns
    the restored path, or None when the live database has people or nothing
    usable was pinned.
    """
    if people(settings.db_path) > 0:
        return None
    candidates: list[tuple[str, int, str]] = []
    for admin_id in settings.admin_ids:
        try:
            chat = await bot.get_chat(admin_id)
        except Exception as exc:  # noqa: BLE001 - one unreachable admin is not a stop
            log.warning("restore: chat %s unavailable: %s", admin_id, exc)
            continue
        pinned = getattr(chat, "pinned_message", None)
        document = getattr(pinned, "document", None) if pinned is not None else None
        if document is None:
            continue
        name = _snapshot_name(document.file_name or "")
        if not name or not document.file_id:
            continue
        candidates.append((name, int(admin_id), str(document.file_id)))
    if not candidates:
        return None

    # Names carry the timestamp: the alphabetically last one is the newest.
    candidates.sort(reverse=True)
    for name, admin_id, file_id in candidates:
        incoming = settings.work_dir / f"telegram-{name}"
        settings.work_dir.mkdir(parents=True, exist_ok=True)
        try:
            await bot.download(file_id, destination=incoming)
        except Exception as exc:  # noqa: BLE001 - try the next admin's pin
            log.warning("restore: download %s failed: %s", name, exc)
            incoming.unlink(missing_ok=True)
            continue
        found = inspect(incoming)
        if not found or not found.get("people"):
            log.warning("restore: pinned %s is not a usable panel database", name)
            incoming.unlink(missing_ok=True)
            continue

        _set_aside(settings.db_path)
        shutil.copyfile(incoming, settings.db_path)
        try:
            settings.backups_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(incoming, settings.backups_dir / name)
        except OSError as exc:
            log.warning("restore: could not keep a local copy of %s: %s", name, exc)
        incoming.unlink(missing_ok=True)
        log.warning(
            "restored database from pinned backup %s in chat %s (%d people, %d rows)",
            name,
            admin_id,
            found["people"],
            found["rows"],
        )
        return settings.db_path
    return None


def restore_if_empty(db_path: Path, backups_dir: Path) -> Path | None:
    """Puts the newest snapshot back when the live database lost its people.

    A deploy without a persistent volume hands the bot a blank filesystem, so
    panel.db is either missing or freshly created by the schema. Both cases are
    indistinguishable from a first run — unless a snapshot exists. This runs
    before the bot connects, so a wiped install comes back with its join
    requests instead of an empty panel.
    """
    latest = newest(backups_dir)
    if latest is None:
        return None

    broken: Path | None = None
    if db_path.exists():
        live = people(db_path)
        if live > 0:
            return None
        saved = people(latest)
        if saved == 0:
            return None
        # Keep the broken file for inspection instead of deleting evidence.
        broken = db_path.with_suffix(db_path.suffix + ".wiped")
        try:
            shutil.move(str(db_path), str(broken))
        except OSError:
            broken = None
    else:
        saved = people(latest)

    db_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(latest, db_path)
    log.warning(
        "database was empty — restored %s (%d people) into %s",
        latest.name,
        saved,
        db_path,
    )
    if broken is not None:
        log.warning("previous empty database kept as %s", broken.name)
    return latest
