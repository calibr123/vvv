"""Is the C2 endpoint a build can actually reach?

A payload embeds its C2 address when the exe is linked. If that address is a
one-off quick tunnel, it stops resolving the moment the tunnel process dies —
the build keeps working, collects, posts three times and gives up. From the
chat that looks like "logs stopped coming at all", with nothing to point at.

This module answers the one question the panel has to ask before it links a
build: does the address it is about to bake into an exe exist right now, and
will it exist tomorrow?
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import socket
import urllib.error
import urllib.request
from urllib.parse import urlparse

# Hosts that are alive only while one process runs. A build pointing here works
# for minutes and is dead forever after, so it must never ship silently.
QUICK_TUNNEL_MARKERS: tuple[str, ...] = (
    "trycloudflare.com",
    "loca.lt",
    "ngrok.io",
    "ngrok-free.app",
    "ngrok.app",
    "pinggy.io",
    "pinggy.link",
    "serveo.net",
    "localhost.run",
    "bore.pub",
    "tunnelto.dev",
)


def host_of(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def is_quick(url: str) -> bool:
    host = host_of(url)
    return bool(host) and any(marker in host for marker in QUICK_TUNNEL_MARKERS)


# Hosted platforms know their own public address and pass it in the environment.
# Reading it means a panel on a host with a domain never needs a tunnel at all.
PLATFORM_URL_ENVS: tuple[str, ...] = (
    "C2_PUBLIC_URL",
    "PUBLIC_URL",
    "RENDER_EXTERNAL_URL",
    "WEB_URL",
    "APP_URL",
    "URL",
)
PLATFORM_DOMAIN_ENVS: tuple[tuple[str, str], ...] = (
    ("RAILWAY_PUBLIC_DOMAIN", "https://"),
    ("FLY_APP_NAME", "https://{}.fly.dev"),
    ("VERCEL_URL", "https://"),
    ("HEROKU_APP_NAME", "https://{}.herokuapp.com"),
)

# Set from /setc2 and restored from the database on boot: a host without a
# persistent volume loses it, but any host with one keeps it across deploys.
_override: str = ""


def set_override(url: str) -> None:
    global _override
    _override = (url or "").strip().rstrip("/")


def override() -> str:
    return _override


def autodetect() -> str:
    """The platform's own public address, or "" when it does not announce one."""
    for name in PLATFORM_URL_ENVS[1:]:
        value = os.environ.get(name, "").strip().rstrip("/")
        if value.startswith("http"):
            return value
    for name, template in PLATFORM_DOMAIN_ENVS:
        value = os.environ.get(name, "").strip()
        if not value:
            continue
        return template.format(value) if "{}" in template else template + value
    return ""


def permanent(settings) -> str:
    """The address that survives a restart: override, then env, then platform."""
    chosen = _override or (getattr(settings, "c2_public_url", "") or "").strip()
    if chosen and not is_quick(chosen):
        return chosen.rstrip("/")
    guessed = autodetect()
    if guessed and not is_quick(guessed):
        return guessed.rstrip("/")
    return ""


def _resolve(host: str) -> bool:
    try:
        socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
        return True
    except (socket.gaierror, OSError):
        return False


def _get(url: str, timeout: float) -> tuple[int, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "panel-c2-check"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status), response.read(4096).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return int(exc.code), ""
    except (urllib.error.URLError, OSError, ValueError):
        return 0, ""


def fingerprint(secret: str) -> str:
    """The label `/health` carries, derived from the API secret.

    It answers "is this host my panel?" — a marketing page, a parked domain, or
    somebody else's service all answer 200 on /health, and a build pointing at
    one of those is silent forever.
    """
    return hashlib.sha256((secret or "").encode("utf-8")).hexdigest()[:12]


async def check(url: str, timeout: float = 6.0, expected: str = "") -> dict:
    """One verdict on a C2 address: reachable, temporary, or dead.

    `issue` is the reason a build must not ship quietly, or "" when the endpoint
    answered `/health` with 200 and the right panel label.
    """
    url = (url or "").rstrip("/")
    result = {
        "url": url,
        "host": host_of(url),
        "quick": False,
        "dns": False,
        "panel": "",
        "status": 0,
        "health": "",
        "issue": "",
    }
    if not url:
        result["issue"] = "C2_PUBLIC_URL пустой — exe соберётся без адреса и не пошлёт ничего"
        return result

    result["quick"] = is_quick(url)
    result["dns"] = await asyncio.to_thread(_resolve, result["host"])
    if not result["dns"]:
        result["issue"] = "домен не резолвится"
        return result

    status, body = await asyncio.to_thread(_get, url + "/health", timeout)
    result["status"] = status
    result["health"] = body.strip()[:80]
    if status != 200:
        result["issue"] = f"/health ответил {status or 'ничем'}"
        return result

    if result["quick"]:
        # Alive this minute, but the address dies with the tunnel process: the
        # exe in a victim's folder outlives it by days.
        result["issue"] = "адрес одноразового туннеля — умрёт вместе с процессом"
        return result

    payload = {}
    try:
        payload = json.loads(body) if body.strip().startswith("{") else {}
    except ValueError:
        payload = {}
    result["panel"] = str(payload.get("panel", "")) if isinstance(payload, dict) else ""

    if expected and result["panel"] != expected:
        # 200 from a landing page looks exactly like 200 from the panel, and the
        # build made against one of those posts into a marketing page.
        result["issue"] = (
            "адрес отвечает, но это не эта панель — нет метки /health "
            "(проверь, что домен смотрит в контейнер, а не на сайт хостинга)"
        )
        return result

    return result


def healthy(result: dict) -> bool:
    return not result.get("issue")


def preferred(settings) -> str:
    """The address a new build should carry.

    A permanent address wins: the exe it lands in keeps working after the panel
    restarts. A quick tunnel is only used when there is nothing permanent, and
    then the build is a one-shot by definition.
    """
    from bot.services import tunnel

    fixed = permanent(settings)
    if fixed:
        return fixed
    return tunnel.current_url() or (getattr(settings, "c2_public_url", "") or "").rstrip("/")
