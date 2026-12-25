"""SMTP mailer for the panel.

One letter is one SMTP session: open, EHLO/STARTTLS, login, send, quit. The
service keeps every value the operator typed (host, port, login) as-is and only
normalises what has to be well-formed — a header never carries CR/LF, and a
recipient is an address the regex accepted.

The bulk loop lives in the handler so it can update a Telegram message and
honour a stop button; this module only knows how to send one letter and how to
pull unique addresses out of a pasted blob or a .txt dump.
"""

from __future__ import annotations

import html
import re
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

MAX_RECIPIENTS = 5000
DEFAULT_TIMEOUT = 25.0

# Dot-atom local part, at least one dot in the domain. Deliberately not RFC 5322
# in full: the pasted dumps this parses are noisy, and a stricter grammar drops
# working addresses without raising the quality of the list.
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")

SECURE_MODES = ("ssl", "starttls", "none")
SECURE_LABELS = {
    "ssl": "SSL/TLS (465)",
    "starttls": "STARTTLS (587)",
    "none": "без шифрования (25)",
}


def parse_recipients(text: str, limit: int = MAX_RECIPIENTS) -> list[str]:
    """Pulls addresses out of pasted text or a file, lowercased, deduped, in order."""
    if not text:
        return []
    seen: set[str] = set()
    found: list[str] = []
    for hit in EMAIL_RE.findall(text):
        email = hit.strip(".").lower()
        if len(email) > 254 or email in seen:
            continue
        seen.add(email)
        found.append(email)
        if len(found) >= limit:
            break
    return found


def clean_header(value: str) -> str:
    """No CR/LF can reach a header: a subject is one line by definition."""
    return re.sub(r"[\r\n]+", " ", str(value or "")).strip()


def _val(account, key: str, default=""):
    try:
        value = account[key]
    except (KeyError, IndexError):
        return default
    return default if value is None else value


class MailError(RuntimeError):
    """The SMTP server refused the letter; the message is safe to show to an admin."""


def build_message(account, to: str, subject: str, body: str) -> EmailMessage:
    login = clean_header(str(_val(account, "username")))
    from_email = clean_header(str(_val(account, "from_email"))) or login
    from_name = clean_header(str(_val(account, "from_name")))

    msg = EmailMessage()
    msg["Subject"] = clean_header(subject)
    msg["From"] = formataddr((from_name, from_email)) if from_name else from_email
    msg["To"] = to
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=from_email.split("@")[-1] or None)

    # Plain part is the operator's text verbatim; the HTML twin escapes it and
    # keeps line breaks, so a letter without markup still renders like one.
    text = str(body or "")
    rich = html.escape(text).replace("\n", "<br>")
    rich = re.sub(
        r"(https?://[^\s<]+)",
        r'<a href="\1">\1</a>',
        rich,
    )
    msg.set_content(text)
    msg.add_alternative(
        "<!doctype html><html><body>"
        f'<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;'
        f'line-height:1.5;color:#222">{rich}</div>'
        "</body></html>",
        subtype="html",
    )
    return msg


def _connect(host: str, port: int, secure: str, timeout: float):
    context = ssl.create_default_context()
    if secure == "ssl":
        return smtplib.SMTP_SSL(host, port, timeout=timeout, context=context)
    client = smtplib.SMTP(host, port, timeout=timeout)
    client.ehlo()
    if secure == "starttls":
        client.starttls(context=context)
        client.ehlo()
    return client


def send_one(account, to: str, subject: str, body: str, timeout: float = DEFAULT_TIMEOUT) -> None:
    """Sends one message; raises MailError with a short reason on any failure."""
    host = clean_header(str(_val(account, "host")))
    try:
        port = int(_val(account, "port", 465) or 465)
    except (TypeError, ValueError):
        port = 465
    secure = str(_val(account, "secure", "ssl") or "ssl")
    if secure not in SECURE_MODES:
        secure = "ssl"
    login = clean_header(str(_val(account, "username")))
    password = str(_val(account, "password"))
    if not host:
        raise MailError("не задан SMTP-хост")

    msg = build_message(account, to, subject, body)
    try:
        client = _connect(host, port, secure, timeout)
    except (OSError, smtplib.SMTPException) as exc:
        raise MailError(f"соединение не открылось: {exc}") from exc
    try:
        if login:
            client.login(login, password)
        client.send_message(msg)
    except smtplib.SMTPAuthenticationError as exc:
        raise MailError("логин или пароль отклонён") from exc
    except smtplib.SMTPRecipientsRefused as exc:
        raise MailError("адрес получателя отклонён") from exc
    except (OSError, smtplib.SMTPException) as exc:
        raise MailError(str(exc)) from exc
    finally:
        try:
            client.quit()
        except Exception:  # noqa: BLE001 - a quit failure must not mask the send result
            try:
                client.close()
            except Exception:  # noqa: BLE001
                pass
