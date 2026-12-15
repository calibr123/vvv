"""Dumps `custom_emoji_id` for every emoji in a premium emoji pack.

A premium (custom) emoji in a bot message is one HTML tag:

    <tg-emoji emoji-id="5368324170671202286">👍</tg-emoji>

The id is per sticker, not per emoji character: the same 👍 from two packs has
two ids, and an id from a pack that later goes private falls back to the plain
character inside the tags. So the ids are read from the pack itself.

Usage:
    python tools/emoji_ids.py <pack_name>
    python tools/emoji_ids.py <pack_name> --json

`pack_name` is the `t.me/addemoji/<name>` slug. The token comes from the same
place the bot reads it: BOT_TOKEN in .env (or the environment).
"""

from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.telegram.org/bot{token}/{method}"


def token() -> str:
    env = os.environ.get("BOT_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN")
    if env:
        return env.strip()
    dotenv = ROOT / ".env"
    if dotenv.exists():
        for line in dotenv.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" not in line or line.lstrip().startswith("#"):
                continue
            key, _, value = line.partition("=")
            if key.strip() in {"BOT_TOKEN", "TELEGRAM_BOT_TOKEN"}:
                return value.strip().strip('"').strip("'")
    raise SystemExit("no BOT_TOKEN in .env or the environment")


def call(method: str, **params):
    url = API.format(token=token(), method=method)
    data = urllib.parse.urlencode(params).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=30) as res:
            payload = json.loads(res.read())
    except urllib.error.HTTPError as exc:
        payload = json.loads(exc.read() or b"{}")
    if not payload.get("ok"):
        raise SystemExit(f"{method}: {payload.get('description') or payload}")
    return payload["result"]


def main() -> int:
    args = [item for item in sys.argv[1:] if not item.startswith("--")]
    if not args:
        raise SystemExit("usage: python tools/emoji_ids.py <pack_name> [--json]")
    pack = args[0].rstrip("/").rsplit("/", 1)[-1]

    stickers = call("getStickerSet", name=pack).get("stickers") or []
    rows = []
    for sticker in stickers:
        emoji = sticker.get("emoji") or ""
        custom = sticker.get("custom_emoji_id") or ""
        if emoji and custom:
            rows.append((emoji, custom))

    if "--json" in sys.argv:
        print(json.dumps({emoji: custom for emoji, custom in rows}, ensure_ascii=False, indent=2))
        return 0

    print(f"# {pack}: {len(rows)} emoji")
    print("E = {")
    for emoji, custom in rows:
        print(f'    "{emoji}": "{custom}",')
    print("}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
