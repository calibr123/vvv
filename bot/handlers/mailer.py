"""Mailer: SMTP accounts and email campaigns, all from the panel.

Two wizards share the screen:

* **SMTP-аккаунт** — host, port, login, password, encryption, sender fields.
  The account card lets the operator send a test letter to their own mailbox
  or delete the account.

* **Рассылка** — pick an account, type subject and body, paste addresses (or
  drop a .txt file), confirm, and watch the progress screen. The loop runs in
  the handler: one worker thread per letter, a fixed pause between letters,
  and a Stop button that wins at the next address.

Every value a person typed is escaped before it lands in a bot message. Admins
add, test and delete accounts; the accounts of every admin in ADMIN_IDS form a
shared pool that any approved worker can pick for their own campaign. Campaign
history is filtered by owner.
"""

from __future__ import annotations

import asyncio
import html
import io
import logging
import re
import time

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from bot import keyboards, texts, ui
from bot.config import Settings
from bot.db import Database
from bot.services import mailer as mail_svc
from bot.services.mailer import (
    API_HOSTS,
    API_PROVIDERS,
    MAX_RECIPIENTS,
    PROVIDER_LABELS,
    SECURE_LABELS,
    SECURE_MODES,
    clean_header,
    parse_recipients,
    provider_of,
    send_one,
)

router = Router(name="mailer")
log = logging.getLogger("panel.mailer")

SEND_DELAY = 0.3
API_SEND_DELAY = 0.6
MAX_TXT_BYTES = 2 * 1024 * 1024
MAX_BODY_CHARS = 20_000
HOST_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]{0,251}")

# Progress messages the operator pressed Stop on. Keyed by the bot message id.
_STOP: set[int] = set()


class MailAccountForm(StatesGroup):
    provider = State()
    host = State()
    port = State()
    login = State()
    password = State()
    secure = State()
    from_email = State()
    from_name = State()
    api_key = State()
    api_from = State()
    api_name = State()


class MailCampaignForm(StatesGroup):
    account = State()
    subject = State()
    body = State()
    recipients = State()
    confirm = State()


def _stamp(ts: int) -> str:
    return time.strftime("%d.%m %H:%M", time.localtime(ts))


def _mask(password: str) -> str:
    if not password:
        return "—"
    return "•" * min(len(password), 8)


def _provider(row) -> str:
    try:
        return provider_of(row)
    except Exception:  # noqa: BLE001 - malformed row falls back to SMTP display
        return "smtp"


def _sender_label(row) -> str:
    name = row["from_name"] or ""
    addr = row["from_email"] or row["username"] or row["host"]
    return f"{name} <{addr}>" if name else addr


def _account_title(row) -> str:
    provider = _provider(row)
    who = row["from_email"] or row["username"] or row["host"]
    if provider in API_PROVIDERS:
        return f"{PROVIDER_LABELS.get(provider, provider)} · {who}"
    return f"{row['host']}:{row['port']} · {who}"


def _account_card(row) -> str:
    provider = _provider(row)
    if provider in API_PROVIDERS:
        return texts.MAIL_API_CARD.format(
            provider=html.escape(PROVIDER_LABELS.get(provider, provider)),
            masked=_mask(row["password"]),
            sender=html.escape(_sender_label(row)),
            id=row["id"],
        )
    return texts.MAIL_ACCOUNT_CARD.format(
        host=html.escape(row["host"]),
        port=row["port"],
        secure=html.escape(SECURE_LABELS.get(row["secure"], row["secure"])),
        login=html.escape(row["username"] or "—"),
        masked=_mask(row["password"]),
        sender=html.escape(_sender_label(row)),
        id=row["id"],
    )


def _pool(settings: Settings, owner: int) -> tuple[int, ...]:
    """Admin accounts a user may send from. Solo install (no ADMIN_IDS):
    everyone is an admin and the pool is their own rows."""
    return tuple(int(i) for i in settings.admin_ids) or (int(owner),)


async def show_menu(
    message: Message,
    db: Database,
    owner: int,
    *,
    settings: Settings,
    is_admin: bool,
    note: str = "",
) -> None:
    accounts = await db.list_mail_accounts_shared(_pool(settings, owner))
    if accounts:
        head = texts.MAIL_INTRO
    else:
        head = texts.MAIL_EMPTY if is_admin else texts.MAIL_EMPTY_WORKER
    await ui.show(
        message,
        head + (f"\n\n{note}" if note else ""),
        keyboards.mailer_menu(accounts, is_admin=is_admin),
    )


# Account wizard -----------------------------------------------------------


@router.callback_query(F.data == "menu:mailer")
async def handle_menu(
    call: CallbackQuery,
    state: FSMContext,
    db: Database,
    settings: Settings,
    is_admin: bool,
) -> None:
    await state.clear()
    await show_menu(
        call.message, db, call.from_user.id, settings=settings, is_admin=is_admin
    )
    await call.answer()


@router.message(Command("mailer"))
async def handle_command(
    message: Message,
    state: FSMContext,
    db: Database,
    settings: Settings,
    is_admin: bool,
) -> None:
    await state.clear()
    await show_menu(
        message, db, message.from_user.id, settings=settings, is_admin=is_admin
    )


@router.callback_query(F.data == "mail:add")
async def start_account(
    call: CallbackQuery, state: FSMContext, is_admin: bool
) -> None:
    if not is_admin:
        await call.answer(texts.MAIL_ADMIN_ONLY, show_alert=True)
        return
    await state.clear()
    await state.set_state(MailAccountForm.provider)
    await ui.show(call.message, texts.MAIL_ASK_PROVIDER, keyboards.mailer_providers())
    await call.answer()


@router.callback_query(F.data.startswith("mail:prov:"))
async def choose_provider(
    call: CallbackQuery, state: FSMContext, is_admin: bool
) -> None:
    if not is_admin:
        await call.answer(texts.MAIL_ADMIN_ONLY, show_alert=True)
        return
    mode = (call.data or "").split(":", 2)[2]
    if mode == "smtp":
        await state.set_state(MailAccountForm.host)
        await state.update_data(provider="smtp")
        await ui.show(call.message, texts.MAIL_ASK_HOST, keyboards.mailer_step())
        await call.answer()
        return
    if mode not in API_PROVIDERS:
        await call.answer("Неизвестный провайдер", show_alert=True)
        return
    await state.set_state(MailAccountForm.api_key)
    await state.update_data(provider=mode)
    label = PROVIDER_LABELS.get(mode, mode)
    await ui.show(
        call.message,
        texts.MAIL_ASK_API_KEY.format(provider=html.escape(label)),
        keyboards.mailer_step(),
    )
    await call.answer()


@router.message(MailAccountForm.api_key)
async def step_api_key(message: Message, state: FSMContext) -> None:
    value = (message.text or "").strip()
    # The key message does not stay in chat history.
    try:
        await message.delete()
    except TelegramBadRequest:
        pass
    if not value or len(value) > 512:
        await message.answer(texts.MAIL_BAD_API_KEY)
        return
    data = await state.get_data()
    provider = data.get("provider", "smtp")
    label = PROVIDER_LABELS.get(provider, provider)
    await state.update_data(password=value)
    await state.set_state(MailAccountForm.api_from)
    await message.answer(
        texts.MAIL_ASK_API_FROM.format(provider=html.escape(label))
    )


@router.message(MailAccountForm.api_from)
async def step_api_from(message: Message, state: FSMContext) -> None:
    value = clean_header(message.text or "")
    if not re.fullmatch(mail_svc.EMAIL_RE, value):
        await message.answer(texts.MAIL_BAD_EMAIL)
        return
    data = await state.get_data()
    provider = data.get("provider", "smtp")
    label = PROVIDER_LABELS.get(provider, provider)
    await state.update_data(from_email=value, login=value)
    await state.set_state(MailAccountForm.api_name)
    await message.answer(
        texts.MAIL_ASK_API_FROM_NAME.format(provider=html.escape(label)),
        reply_markup=keyboards.mailer_step(skip="name"),
    )


@router.message(MailAccountForm.api_name)
async def step_api_name(
    message: Message, state: FSMContext, db: Database, settings: Settings
) -> None:
    value = clean_header(message.text or "")[:64]
    if not value:
        await message.answer(texts.MAIL_BAD_FROM_NAME)
        return
    await state.update_data(from_name=value)
    await _finish_account(message, state, db, message.from_user.id, settings)


@router.message(MailAccountForm.host)
async def step_host(message: Message, state: FSMContext) -> None:
    value = (message.text or "").strip().lower()
    value = value.removeprefix("smtp://").removeprefix("https://").rstrip("/")
    value = value.split(":")[0] if value.count(":") == 1 and "." in value else value
    if (
        not value
        or not HOST_RE.fullmatch(value)
        or ("." not in value and value != "localhost")
    ):
        await message.answer(texts.MAIL_BAD_HOST)
        return
    await state.update_data(host=value)
    await state.set_state(MailAccountForm.port)
    await message.answer(texts.MAIL_ASK_PORT, reply_markup=keyboards.mailer_step())


@router.message(MailAccountForm.port)
async def step_port(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit() or not 0 < int(raw) < 65536:
        await message.answer(texts.MAIL_BAD_PORT)
        return
    await state.update_data(port=int(raw))
    await state.set_state(MailAccountForm.login)
    await message.answer(texts.MAIL_ASK_LOGIN, reply_markup=keyboards.mailer_step())


@router.message(MailAccountForm.login)
async def step_login(message: Message, state: FSMContext) -> None:
    value = clean_header(message.text or "")
    if not value or len(value) > 254:
        await message.answer("⚠️ логин пустой или длиннее 254 символов")
        return
    await state.update_data(login=value)
    await state.set_state(MailAccountForm.password)
    await message.answer(texts.MAIL_ASK_PASSWORD, reply_markup=keyboards.mailer_step())


@router.message(MailAccountForm.password)
async def step_password(message: Message, state: FSMContext) -> None:
    value = (message.text or "").strip()
    # The password message does not stay in chat history.
    try:
        await message.delete()
    except TelegramBadRequest:
        pass
    if not value or len(value) > 512:
        await message.answer("⚠️ пароль пустой или длиннее 512 символов")
        return
    await state.update_data(password=value)
    await state.set_state(MailAccountForm.secure)
    await message.answer(texts.MAIL_ASK_SECURE, reply_markup=keyboards.mailer_secure())


@router.callback_query(F.data.startswith("mail:secure:"))
async def step_secure(call: CallbackQuery, state: FSMContext) -> None:
    mode = (call.data or "").split(":", 2)[2]
    if mode not in SECURE_MODES:
        await call.answer("Неизвестный режим", show_alert=True)
        return
    await state.update_data(secure=mode)
    await state.set_state(MailAccountForm.from_email)
    await ui.show(
        call.message, texts.MAIL_ASK_FROM, keyboards.mailer_step(skip="from")
    )
    await call.answer()


@router.callback_query(F.data == "mail:skip:from")
async def skip_from(call: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(from_email="")
    await state.set_state(MailAccountForm.from_name)
    await ui.show(
        call.message, texts.MAIL_ASK_FROM_NAME, keyboards.mailer_step(skip="name")
    )
    await call.answer()


@router.message(MailAccountForm.from_email)
async def step_from_email(message: Message, state: FSMContext) -> None:
    value = clean_header(message.text or "")
    if not re.fullmatch(mail_svc.EMAIL_RE, value):
        await message.answer(texts.MAIL_BAD_EMAIL)
        return
    await state.update_data(from_email=value)
    await state.set_state(MailAccountForm.from_name)
    await message.answer(
        texts.MAIL_ASK_FROM_NAME, reply_markup=keyboards.mailer_step(skip="name")
    )


@router.callback_query(F.data == "mail:skip:name")
async def skip_name(
    call: CallbackQuery, state: FSMContext, db: Database, settings: Settings
) -> None:
    await state.update_data(from_name="")
    await _finish_account(call.message, state, db, call.from_user.id, settings)
    await call.answer()


@router.message(MailAccountForm.from_name)
async def step_from_name(
    message: Message, state: FSMContext, db: Database, settings: Settings
) -> None:
    value = clean_header(message.text or "")[:64]
    if not value:
        await message.answer(texts.MAIL_BAD_FROM_NAME)
        return
    await state.update_data(from_name=value)
    await _finish_account(message, state, db, message.from_user.id, settings)


async def _finish_account(
    message: Message,
    state: FSMContext,
    db: Database,
    owner: int,
    settings: Settings,
) -> None:
    data = await state.get_data()
    provider = data.get("provider", "smtp")
    sender = (
        f"{data.get('from_name')} <{data.get('from_email') or data.get('login', '')}>"
        if data.get("from_name")
        else (data.get("from_email") or data.get("login", ""))
    )
    if provider in API_PROVIDERS:
        host = API_HOSTS.get(provider, "")
        login = data.get("from_email") or data.get("login", "")
        if not host or not login or not data.get("password"):
            await state.clear()
            await show_menu(
                message,
                db,
                owner,
                settings=settings,
                is_admin=True,
                note="⚠️ данные аккаунта потерялись — начни заново",
            )
            return
        port = 443
        account_id = await db.add_mail_account(
            owner,
            host,
            port,
            "https",
            login,
            data.get("password", ""),
            data.get("from_email", ""),
            data.get("from_name", ""),
            provider=provider,
        )
        await state.clear()
        body = texts.MAIL_API_ACCOUNT_SAVED.format(
            provider=html.escape(PROVIDER_LABELS.get(provider, provider)),
            sender=html.escape(sender),
            id=account_id,
        )
    else:
        host = data.get("host")
        port = int(data.get("port") or 0)
        if not host or not port:
            await state.clear()
            await show_menu(
                message,
                db,
                owner,
                settings=settings,
                is_admin=True,
                note="⚠️ данные аккаунта потерялись — начни заново",
            )
            return
        account_id = await db.add_mail_account(
            owner,
            host,
            port,
            data.get("secure", "ssl"),
            data.get("login", ""),
            data.get("password", ""),
            data.get("from_email", ""),
            data.get("from_name", ""),
            provider="smtp",
        )
        await state.clear()
        body = texts.MAIL_ACCOUNT_SAVED.format(
            host=html.escape(host),
            port=port,
            secure=html.escape(SECURE_LABELS.get(data.get("secure", "ssl"), "ssl")),
            login=html.escape(data.get("login", "")),
            sender=html.escape(sender),
            id=account_id,
        )
    if isinstance(message, Message):
        await message.answer(body, reply_markup=keyboards.mailer_account_card(account_id))


@router.callback_query(F.data.startswith("mail:acc:"))
async def show_account(
    call: CallbackQuery,
    db: Database,
    settings: Settings,
    is_admin: bool,
) -> None:
    account_id = _int_tail(call.data)
    row = await db.get_mail_account_shared(
        account_id, _pool(settings, call.from_user.id)
    )
    if row is None:
        await call.answer(texts.MAIL_STALE, show_alert=True)
        return
    await ui.show(
        call.message,
        _account_card(row),
        keyboards.mailer_account_card(account_id, is_admin=is_admin),
    )
    await call.answer()


@router.callback_query(F.data.startswith("mail:test:"))
async def test_account(
    call: CallbackQuery,
    db: Database,
    settings: Settings,
    is_admin: bool,
) -> None:
    if not is_admin:
        await call.answer(texts.MAIL_ADMIN_ONLY, show_alert=True)
        return
    account_id = _int_tail(call.data)
    row = await db.get_mail_account_shared(
        account_id, _pool(settings, call.from_user.id)
    )
    if row is None:
        await call.answer(texts.MAIL_STALE, show_alert=True)
        return
    to = row["from_email"] or row["username"]
    if not to:
        await call.answer("У аккаунта нет адреса для теста", show_alert=True)
        return
    await call.answer("Шлю тест…")
    await call.message.answer(texts.MAIL_TEST_SENDING.format(to=html.escape(to)))
    subject = "Mailer test"
    body = "This is a test letter from the panel mailer. Sending works."
    try:
        await asyncio.to_thread(send_one, row, to, subject, body)
    except Exception as exc:  # noqa: BLE001 - surface any SMTP failure to the operator
        await call.message.answer(
            texts.MAIL_TEST_FAIL.format(error=html.escape(str(exc)[:300]))
        )
        return
    await call.message.answer(texts.MAIL_TEST_OK.format(to=html.escape(to)))


@router.callback_query(F.data.startswith("mail:accdel:"))
async def delete_account(
    call: CallbackQuery,
    db: Database,
    state: FSMContext,
    settings: Settings,
    is_admin: bool,
) -> None:
    if not is_admin:
        await call.answer(texts.MAIL_ADMIN_ONLY, show_alert=True)
        return
    account_id = _int_tail(call.data)
    deleted = await db.del_mail_account_shared(
        account_id, _pool(settings, call.from_user.id)
    )
    if not deleted:
        await call.answer(texts.MAIL_STALE, show_alert=True)
        return
    await state.clear()
    await show_menu(
        call.message,
        db,
        call.from_user.id,
        settings=settings,
        is_admin=is_admin,
        note=texts.MAIL_ACCOUNT_DELETED,
    )
    await call.answer("Удалён")


def _int_tail(data: str | None) -> int:
    try:
        return int((data or "").rsplit(":", 1)[1])
    except (IndexError, ValueError):
        return 0


# Campaign wizard ----------------------------------------------------------


@router.callback_query(F.data == "mail:new")
async def start_campaign(
    call: CallbackQuery,
    state: FSMContext,
    db: Database,
    settings: Settings,
    is_admin: bool,
) -> None:
    accounts = await db.list_mail_accounts_shared(
        _pool(settings, call.from_user.id)
    )
    if not accounts:
        await call.answer(
            texts.MAIL_NEW_ACCOUNT_NEEDED if is_admin else texts.MAIL_NEW_ACCOUNT_NEEDED_WORKER,
            show_alert=True,
        )
        return
    await state.clear()
    await state.set_state(MailCampaignForm.account)
    await ui.show(
        call.message, texts.MAIL_PICK_ACCOUNT, keyboards.mailer_accounts(accounts)
    )
    await call.answer()


@router.callback_query(F.data.startswith("mail:pick:"))
async def pick_account(
    call: CallbackQuery,
    state: FSMContext,
    db: Database,
    settings: Settings,
) -> None:
    account_id = _int_tail(call.data)
    row = await db.get_mail_account_shared(
        account_id, _pool(settings, call.from_user.id)
    )
    if row is None:
        await call.answer(texts.MAIL_STALE, show_alert=True)
        return
    await state.clear()
    await state.update_data(
        account_id=account_id,
        account_label=_account_title(row),
        account_provider=_provider(row),
    )
    await state.set_state(MailCampaignForm.subject)
    await ui.show(call.message, texts.MAIL_ASK_SUBJECT, keyboards.mailer_step())
    await call.answer()


@router.message(MailCampaignForm.subject)
async def step_subject(message: Message, state: FSMContext) -> None:
    value = clean_header(message.text or "")
    if not value:
        await message.answer("⚠️ тема пустая — пришли одной строкой")
        return
    await state.update_data(subject=value[:200])
    await state.set_state(MailCampaignForm.body)
    await message.answer(texts.MAIL_ASK_BODY, reply_markup=keyboards.mailer_step())


@router.message(MailCampaignForm.body)
async def step_body(message: Message, state: FSMContext) -> None:
    value = (message.text or "").strip()
    if not value:
        await message.answer("⚠️ текст письма пустой — пришли текст сообщением")
        return
    if len(value) > MAX_BODY_CHARS:
        await message.answer(
            f"⚠️ текст длиннее {MAX_BODY_CHARS} символов — сократи"
        )
        return
    await state.update_data(body=value)
    await state.set_state(MailCampaignForm.recipients)
    await message.answer(
        texts.MAIL_ASK_RECIPIENTS.format(limit=MAX_RECIPIENTS),
        reply_markup=keyboards.mailer_recipients_source(),
    )


@router.message(MailCampaignForm.recipients)
async def step_recipients(message: Message, state: FSMContext) -> None:
    if message.document:
        doc = message.document
        if doc.file_size and doc.file_size > MAX_TXT_BYTES:
            await message.answer(texts.MAIL_RECIPIENTS_TOO_BIG)
            return
        if doc.file_name and not doc.file_name.lower().endswith(".txt"):
            await message.answer(texts.MAIL_BAD_FILE)
            return
        buffer = io.BytesIO()
        try:
            await message.bot.download(doc, destination=buffer)
        except Exception as exc:  # noqa: BLE001
            await message.answer(
                f"⚠️ Telegram не отдал файл: <code>{html.escape(str(exc)[:200])}</code>"
            )
            return
        raw = buffer.getvalue()[:MAX_TXT_BYTES].decode("utf-8", "replace")
    else:
        raw = message.text or ""

    recipients = parse_recipients(raw, MAX_RECIPIENTS)
    if not recipients:
        await message.answer(texts.MAIL_RECIPIENTS_BAD)
        return
    await state.update_data(recipients=recipients, total_found=len(recipients))
    await state.set_state(MailCampaignForm.confirm)
    await _show_confirm(message, state)


async def _show_confirm(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    body = data.get("body", "")
    preview = html.escape(body if len(body) <= 120 else body[:120] + "…")
    delay = (
        API_SEND_DELAY
        if data.get("account_provider") in API_PROVIDERS
        else SEND_DELAY
    )
    await ui.show(
        message,
        texts.MAIL_CONFIRM.format(
            account=html.escape(str(data.get("account_label", "SMTP"))),
            subject=html.escape(data.get("subject", "")),
            count=len(data.get("recipients", [])),
            trimmed="",
            preview=preview,
            delay=delay,
        ),
        keyboards.mailer_confirm(),
    )


@router.callback_query(F.data == "mail:go")
async def run_campaign(
    call: CallbackQuery,
    state: FSMContext,
    db: Database,
    settings: Settings,
) -> None:
    data = await state.get_data()
    account_id = int(data.get("account_id") or 0)
    account = await db.get_mail_account_shared(
        account_id, _pool(settings, call.from_user.id)
    )
    if account is None:
        await call.answer(texts.MAIL_STALE, show_alert=True)
        return
    recipients = list(data.get("recipients") or [])
    subject = data.get("subject") or ""
    body = data.get("body") or ""
    if not recipients or not subject or not body:
        await call.answer("Черновик потерялся — начни рассылку заново", show_alert=True)
        return
    await state.clear()
    await call.answer("Поехали")

    progress = await call.message.answer(
        texts.MAIL_SENDING.format(
            subject=html.escape(subject), sent=0, total=len(recipients), failed=0
        ),
        reply_markup=keyboards.mailer_progress(),
    )
    total = len(recipients)
    sent = 0
    failed = 0
    last_error = ""
    stopped = False
    delay = API_SEND_DELAY if _provider(account) in API_PROVIDERS else SEND_DELAY
    try:
        for index, to in enumerate(recipients, start=1):
            if progress.message_id in _STOP:
                stopped = True
                break
            try:
                await asyncio.to_thread(send_one, account, to, subject, body)
                sent += 1
            except Exception as exc:  # noqa: BLE001 - one bad address must not kill the run
                failed += 1
                last_error = str(exc)[:200]
                log.info("mail to %s failed: %s", to, exc)
            if index % 5 == 0 or index == total:
                try:
                    await progress.edit_text(
                        texts.MAIL_SENDING.format(
                            subject=html.escape(subject),
                            sent=sent,
                            total=total,
                            failed=failed,
                        ),
                        reply_markup=keyboards.mailer_progress(),
                    )
                except TelegramBadRequest:
                    pass
            if index < total and delay:
                await asyncio.sleep(delay)
    finally:
        _STOP.discard(progress.message_id)

    campaign_id = await db.add_mail_campaign(
        call.from_user.id, account_id, subject, body, total, sent, failed
    )
    if stopped:
        result = texts.MAIL_STOPPED.format(
            sent=sent, total=total, failed=failed, campaign=campaign_id
        )
    else:
        result = texts.MAIL_DONE.format(
            total=total, sent=sent, failed=failed, campaign=campaign_id
        )
    if last_error and failed:
        result += f"\n\n<blockquote>⚠️ последняя ошибка · <code>{html.escape(last_error)}</code></blockquote>"
    await ui.show(progress, result, keyboards.mailer_result())


@router.callback_query(F.data == "mail:stop")
async def stop_campaign(call: CallbackQuery) -> None:
    _STOP.add(call.message.message_id)
    await call.answer("Останавливаю…")


@router.callback_query(F.data == "mail:hist")
async def show_history(call: CallbackQuery, db: Database) -> None:
    rows = await db.list_mail_campaigns(call.from_user.id, 5)
    if not rows:
        await ui.show(call.message, texts.MAIL_HISTORY_EMPTY, keyboards.back_menu())
        await call.answer()
        return
    lines = [texts.MAIL_HISTORY_HEAD.format(count=len(rows))]
    for row in rows:
        lines.append(
            texts.MAIL_HISTORY_LINE.format(
                subject=html.escape(row["subject"][:60] or "(без темы)"),
                sent=row["sent"],
                total=row["recipients"],
                failed=row["failed"],
                when=_stamp(row["created"]),
                id=row["id"],
            )
        )
    await ui.show(call.message, "\n".join(lines), keyboards.back_menu())
    await call.answer()
