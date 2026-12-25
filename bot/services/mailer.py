"""Mailer for the panel: SMTP accounts and HTTP API providers (Resend, Brevo).

One letter is one session: SMTP opens TLS, logs in, sends and quits; API sends
one HTTPS POST. The service keeps every value the operator typed (host, port,
login) as-is and only normalises what has to be well-formed — a header never
carries CR/LF, and a recipient is an address the regex accepted.

The bulk loop lives in the handler so it can update a Telegram message and
honour a stop button; this module only knows how to send one letter and how to
pull unique addresses out of a pasted blob or a .txt dump.
"""

from __future__ import annotations

import html
import json
import re
import smtplib
import ssl
import time
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MAX_RECIPIENTS = 5000
DEFAULT_TIMEOUT = 25.0
API_MAX_RETRIES = 2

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

PROVIDERS = ("smtp", "resend", "brevo")
API_PROVIDERS = ("resend", "brevo")
PROVIDER_LABELS = {
    "smtp": "SMTP",
    "resend": "Resend API",
    "brevo": "Brevo API",
}
API_HOSTS = {
    "resend": "api.resend.com",
    "brevo": "api.brevo.com",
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
    """The server refused the letter; the message is safe to show to an admin."""


def provider_of(account) -> str:
    provider = str(_val(account, "provider", "smtp") or "smtp").strip().lower()
    return provider if provider in PROVIDERS else "smtp"


def render_bodies(body: str) -> tuple[str, str]:
    """The operator's text and its HTML twin with line breaks and links."""
    text = str(body or "")
    rich = html.escape(text).replace("\n", "<br>")
    rich = re.sub(
        r"(https?://[^\s<]+)",
        r'<a href="\1">\1</a>',
        rich,
    )
    wrapped = (
        "<!doctype html><html><body>"
        f'<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;'
        f'line-height:1.5;color:#222">{rich}</div>'
        "</body></html>"
    )
    return text, wrapped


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
    text, rich = render_bodies(body)
    msg.set_content(text)
    msg.add_alternative(rich, subtype="html")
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


def _retry_after(exc: HTTPError, parsed) -> float:
    wait = 1.0
    headers = getattr(exc, "headers", None)
    raw = headers.get("Retry-After") if headers else None
    if raw:
        try:
            wait = float(raw)
        except (TypeError, ValueError):
            pass
    elif isinstance(parsed, dict) and parsed.get("retry_after"):
        try:
            wait = float(parsed["retry_after"])
        except (TypeError, ValueError):
            pass
    return min(max(wait, 0.5), 30.0)


def _error_text(exc: HTTPError, raw: bytes, parsed) -> str:
    if isinstance(parsed, dict):
        message = (
            parsed.get("message")
            or parsed.get("error")
            or parsed.get("name")
            or parsed.get("code")
            or ""
        )
        if message:
            return clean_header(str(message))[:200]
    text = raw.decode("utf-8", "replace") if raw else ""
    return clean_header(text)[:200] or str(exc.reason)


def _post_json(url: str, headers: dict[str, str], payload: dict, timeout: float):
    """POSTs JSON; retries 429 by retry_after; raises MailError on any failure."""
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(url, data=data, headers=headers, method="POST")
    for attempt in range(API_MAX_RETRIES + 1):
        try:
            with urlopen(request, timeout=timeout) as resp:
                raw = resp.read()
                status = getattr(resp, "status", None) or resp.getcode()
                try:
                    parsed = json.loads(raw.decode("utf-8")) if raw else {}
                except ValueError:
                    parsed = {}
                return int(status or 0), parsed
        except HTTPError as exc:
            raw = b""
            try:
                raw = exc.read() or b""
            except Exception:  # noqa: BLE001 - the body is best-effort
                pass
            parsed = {}
            try:
                parsed = json.loads(raw.decode("utf-8")) if raw else {}
            except ValueError:
                parsed = {}
            if exc.code == 429 and attempt < API_MAX_RETRIES:
                time.sleep(_retry_after(exc, parsed))
                continue
            raise MailError(f"HTTP {exc.code}: {_error_text(exc, raw, parsed)}") from exc
        except (URLError, OSError, TimeoutError) as exc:
            reason = getattr(exc, "reason", exc)
            raise MailError(f"сеть недоступна: {str(reason)[:150]}") from exc
    raise MailError("сеть недоступна: не дождались ответа API")


def send_via_api(
    account, to: str, subject: str, body: str, timeout: float = DEFAULT_TIMEOUT
) -> None:
    """Sends one message through Resend or Brevo over HTTPS (port 443)."""
    provider = provider_of(account)
    key = str(_val(account, "password")).strip()
    from_email = clean_header(str(_val(account, "from_email"))) or clean_header(
        str(_val(account, "username"))
    )
    from_name = clean_header(str(_val(account, "from_name")))
    if not key:
        raise MailError("не задан API-ключ")
    if not from_email:
        raise MailError("не задан адрес отправителя")
    if not EMAIL_RE.fullmatch(from_email):
        raise MailError("адрес отправителя не похож на email")

    text, rich = render_bodies(body)
    clean_subject = clean_header(subject)

    if provider == "resend":
        sender = formataddr((from_name, from_email)) if from_name else from_email
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "ollie-panel-mailer/1.0",
        }
        payload = {
            "from": sender,
            "to": [to],
            "subject": clean_subject,
            "html": rich,
            "text": text,
        }
        status, _ = _post_json(
            "https://api.resend.com/emails", headers, payload, timeout
        )
        if status not in (200, 201, 202):
            raise MailError(f"Resend ответил HTTP {status}")
        return

    if provider == "brevo":
        headers = {
            "api-key": key,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "ollie-panel-mailer/1.0",
        }
        payload = {
            "sender": {"email": from_email, "name": from_name or from_email},
            "to": [{"email": to}],
            "subject": clean_subject,
            "htmlContent": rich,
            "textContent": text,
        }
        status, _ = _post_json(
            "https://api.brevo.com/v3/smtp/email", headers, payload, timeout
        )
        if status not in (200, 201, 202):
            raise MailError(f"Brevo ответил HTTP {status}")
        return

    raise MailError(f"провайдер {provider} не поддерживает HTTP API")


def _send_smtp(
    account, to: str, subject: str, body: str, timeout: float = DEFAULT_TIMEOUT
) -> None:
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


def send_one(account, to: str, subject: str, body: str, timeout: float = DEFAULT_TIMEOUT) -> None:
    """Sends one message (SMTP or API); raises MailError with a short reason."""
    if provider_of(account) in API_PROVIDERS:
        try:
            send_via_api(account, to, subject, body, timeout=timeout)
        except MailError:
            raise
        except Exception as exc:  # noqa: BLE001 - map anything unexpected to MailError
            raise MailError(f"API: {str(exc)[:200]}") from exc
        return
    _send_smtp(account, to, subject, body, timeout=timeout)
