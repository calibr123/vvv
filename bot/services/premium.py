"""Premium (custom) emoji for every message the bot sends.

Telegram renders one custom emoji from a single HTML tag:

    <tg-emoji emoji-id="5368324170671202286">✅</tg-emoji>

The id belongs to a sticker in a pack, not to the character: the same ✅ from
two packs has two ids, and an id whose pack went private falls back to the
plain character between the tags. So the map below is dumped from the pack the
operator picked, one id per character:

    python tools/emoji_ids.py AdaptiveStatus --json

decorate() is the only entry point: it swaps every character it knows for its
tag and leaves the rest of the text alone. It is idempotent and never touches
<code>, <pre> or an already-wrapped emoji, so it can run both on the way
into the length-fitting step and again in the session without doubling a tag.
"""

from __future__ import annotations

import os
import re

from aiogram.client.session.aiohttp import AiohttpSession

# Bot API only lets a bot draw custom emoji when its owner holds Telegram
# Premium or the bot bought a username on Fragment. If that lapses, every call
# carrying a tag fails and the whole bot goes dark — so one switch turns the
# decoration off without touching a single string.
ENABLED = os.environ.get("PREMIUM_EMOJI", "1").strip().lower() not in {
    "0",
    "false",
    "no",
    "off",
}

# emoji -> custom_emoji_id, dumped from t.me/addemoji/AdaptiveStatus
E: dict[str, str] = {
    "✅": "5370993432716129583",
    "💜": "5319091153830688459",
    "👻": "5316623368701623632",
    "💙": "5318983895612404716",
    "🐾": "5316994101688677895",
    "⚡️": "5316702348855227508",
    "🦋": "5316790180936431490",
    "🪫": "5316523974568457893",
    "♥️": "5316558587709897824",
    "❤️": "5316630292188903702",
    "👛": "5316979275461573049",
    "🐶": "5319301933645707826",
    "🔝": "5319290036586296571",
    "⚙️": "5316832430529722441",
    "🚀": "5316571734604790521",
    "🔩": "5316603792240687281",
    "🥸": "5316722951813346475",
    "📍": "5316883252877738187",
    "✨": "5316698440434989602",
    "🚫": "5316538964004321334",
    "⏫": "5318974936310627698",
    "⏬": "5316815985099946114",
    "🫀": "5316505214151308770",
    "💪": "5316595051982239381",
    "🚨": "5316575892133132571",
    "👤": "5316992572680320646",
    "🎸": "5316809461044623413",
    "🕊": "5316691250659737086",
    "🌙": "5319224229097388294",
    "🎮": "5316728625465146646",
    "💤": "5317041973394160474",
    "🛸": "5317028126419597387",
    "🙏": "5316977222467206948",
    "👾": "5316877531981297949",
    "🔇": "5316639745411922559",
    "‼️": "5316826301611390284",
    "🔥": "5318765891662395565",
    "⭐️": "5316692281451887373",
    "🔘": "5316770651720137011",
    "💬": "5316558016479245582",
    "🆓": "5316902932417885675",
    "💰": "5316711376876485361",
    "❓": "5316738057213327417",
    "🧠": "5316765712507747050",
    "😐": "5316631550614322609",
    "🏴‍☠️": "5316560584869690299",
    "🐍": "5316881354502192070",
    "💼": "5317051834639071081",
    "🎥": "5318948019750581913",
    "🐈": "5319250759110374827",
    "📶": "5319164151094849427",
    "💦": "5316589275251226951",
    "⚪️": "5318770787925113164",
    "💡": "5316637280100693932",
    "⏰": "5316591603123502631",
    "⭕️": "5319090522470495400",
    "👎": "5316762594361488556",
    "💣": "5316690640774378899",
    "☢️": "5316832958810698866",
    "⏹": "5319109106793986870",
    "🐋": "5316709027529374004",
    "👣": "5316899608113200563",
    "💋": "5316683820366313472",
    "🫱": "5317017092648613267",
    "🐜": "5316613919773571522",
    "🌿": "5316784421385287192",
    "💫": "5316883317302246413",
    "🫗": "5317026537281697397",
    "🧪": "5316570171236694774",
    "🪐": "5316968838691043737",
    "🌳": "5316729308364945163",
    "0️⃣": "5316583502815181482",
    "1️⃣": "5316544002000958685",
    "2️⃣": "5316673387890751150",
    "3️⃣": "5316702039617583319",
    "4️⃣": "5316540608976798560",
    "5️⃣": "5316842188695419690",
    "6️⃣": "5316515891440008256",
    "7️⃣": "5316552445906663502",
    "8️⃣": "5316573804779026723",
    "9️⃣": "5316628690166102695",
    "🐆": "5318865517723792035",
    "🌱": "5316505549158756936",
    "🌟": "5316961545836574419",
    "☀️": "5318861536289108970",
    "❄️": "5316599316884766402",
    "📞": "5319164022245832659",
    "🍹": "5316789906058524037",
    "🦎": "5316949532813049280",
    "🎵": "5316710964559624097",
    "🩵": "5319154611972486828",
    "✈️": "5316823376738663082",
    "💔": "5316583309541651465",
    "🐉": "5316747214083603534",
    "🐺": "5316767877171263677",
    "🥺": "5316899719782348541",
    "🐎": "5319293330826212444",
    "🎼": "5316901708352207829",
    "🌈": "5316828569354123789",
    "🗣️": "5316756151910546445",
    "🫶": "5316731584697613423",
    "🕊️": "5316740183222140641",
    "🔒": "5316858509571144216",
    "🔋": "5316759424675625024",
    "🌐": "5316832074047441823",
    "💘": "5316726452211693769",
    "🔕": "5317012990954847445",
    "🔔": "5316773525053258010",
    "🆕": "5317031905990817482",
    "⚠️": "5316554554735607106",
    "🔗": "5316612764427367709",
    "📌": "5319211649138177073",
    "🖱️": "5316600120043649556",
    "⛔️": "5319112319429523945",
    "👋": "5319007286004299794",
    "👍": "5319164206929426020",
    "🌴": "5316941118972115293",
    "🦶": "5319119947291440757",
    "🍴": "5316519443377961171",
    "🚁": "5319186403320411600",
    "📷": "5316553695742147732",
    "▶️": "5316567469702264826",
    "😈": "5316931566964849347",
    "🐦": "5316925455226386139",
}

# The bot's own icon vocabulary is wider than one pack. These characters are the
# same idea in another glyph, so they borrow the pack's icon instead of staying
# plain: a shield next to "сборку подтверждает админ" reads as a lock, an image
# frame reads as a camera. Anything neither here nor in the pack stays as typed,
# because a wrong icon is worse than a plain one.
ALIAS: dict[str, str] = {
    "⛔": "⛔️",
    "⚠": "⚠️",
    "🛡": "🔒",
    "🛠": "⚙️",
    "🎛": "⚙️",
    "🪪": "👤",
    "👥": "👤",
    "🖼": "📷",
    "🕒": "⏰",
    "🕘": "⏰",
    "🕸": "🌐",
    "🌍": "🌐",
    "📣": "🗣️",
    "🤝": "🫶",
    "🗜": "🔩",
    "🤔": "🧠",
    "🛒": "💰",
    "💵": "💰",
    "💳": "💰",
    "✖️": "🚫",
    "❌": "🚫",
    "🗑": "🚫",
    "📨": "✈️",
    "👇": "⏬",
    "📤": "⏫",
    "📎": "📌",
    "🎨": "✨",
    "💻": "🖱️",
    "📦": "💼",
    "🧾": "💼",
    "⛓": "🔗",
    "🩺": "🫀",
    "🫙": "🫗",
    "🏦": "💰",
    "🏭": "⚙️",
    "🧩": "🎮",
    "🧮": "🧠",
    "➕": "🆕",
    "⬇️": "⏬",
    "📥": "⏬",
    "⏳": "⏰",
    "📊": "📶",
    "📁": "💼",
    "🗂": "💼",
    "🗄": "💼",
    "⏭": "▶️",
    "✏️": "✨",
    "📝": "💬",
    "🔄": "▶️",
    "♻️": "▶️",
    "🔁": "▶️",
    "📄": "💬",
    "🆔": "👤",
    "🛰": "🛸",
    "🟢": "✅",
    "🤖": "👾",
    "🧹": "✨",
    # No left arrow in the pack. The up arrow is the same gesture on a phone
    # keyboard: leave this screen, go back up the menu.
    "⬅️": "🔝",
}

# Alias first, then whatever the pack ships under its own character.
_RESOLVED: dict[str, str] = dict(E)
for _alias, _target in ALIAS.items():
    if _target in E and _alias not in _RESOLVED:
        _RESOLVED[_alias] = E[_target]

# Longest key first: ⚠️ must win over ⚠, or the variation selector is left
# behind and Telegram prints a plain emoji next to a premium one.
_KEYS = sorted(_RESOLVED, key=len, reverse=True)
_PATTERN = re.compile("|".join(re.escape(key) for key in _KEYS))

# Regions where a tag would break the message: a code block has no entities, and
# a second tag around an existing one is a parse error.
_SKIP = re.compile(
    r"(<(?:code|pre)\b[^>]*>.*?</(?:code|pre)>|<tg-emoji\b[^>]*>.*?</tg-emoji>)",
    re.S,
)


def tag(emoji: str) -> str:
    """One premium emoji, or the character itself when the pack has no id."""
    cid = _RESOLVED.get(emoji)
    if not cid:
        return emoji
    return f'<tg-emoji emoji-id="{cid}">{emoji}</tg-emoji>'


def decorate(text: str) -> str:
    """Every known emoji in the text becomes a premium one, in place."""
    if not ENABLED or not text:
        return text
    parts = _SKIP.split(text)
    for index in range(0, len(parts), 2):
        parts[index] = _PATTERN.sub(lambda hit: tag(hit.group(0)), parts[index])
    return "".join(parts)


def split_icon(text: str) -> tuple[str | None, str]:
    """(custom_emoji_id, label) for one inline button.

    A button carries its icon in `icon_custom_emoji_id`, not in the text: the
    Bot API draws that icon *before* the label, so an emoji left in the string
    shows up twice. The leading character supplies the icon and is cut from the
    label. A label that is nothing but an emoji keeps it as text — an empty
    button caption is not a button.
    """
    if not ENABLED or not text:
        return None, text

    body = text.lstrip()
    hit = _PATTERN.match(body)
    if not hit:
        return None, text

    rest = body[hit.end() :].lstrip()
    if not rest:
        return None, text

    return _RESOLVED[hit.group(0)], rest


# Only these parse HTML on the server. AnswerCallbackQuery also has a `text`,
# but it is shown as a plain toast: a tag there reaches the user's screen as
# `<tg-emoji emoji-id="…">`, so the whitelist is the guard, not the field name.
_TEXT_METHODS = {
    "sendMessage",
    "editMessageText",
    "editMessageCaption",
    "editMessageMedia",
    "sendPhoto",
    "sendVideo",
    "sendAnimation",
    "sendDocument",
    "sendAudio",
    "sendVoice",
    "sendMediaGroup",
}


def decorate_method(method) -> None:
    """Rewrites the text fields of an outgoing Bot API method in place.

    Entities win: when a caller supplied them, the offsets were computed
    against the raw string and rewriting it would shift every one of them.
    """
    if getattr(method, "__api_method__", "") not in _TEXT_METHODS:
        return
    if getattr(method, "entities", None):
        return
    text = getattr(method, "text", None)
    if isinstance(text, str):
        method.text = decorate(text)
    caption = getattr(method, "caption", None)
    if isinstance(caption, str) and not getattr(method, "caption_entities", None):
        method.caption = decorate(caption)
    media = getattr(method, "media", None)
    if isinstance(media, (list, tuple)):
        # InputMedia is frozen, so a caption is replaced by a copy, not in place.
        fixed = []
        changed = False
        for item in media:
            item_caption = getattr(item, "caption", None)
            if isinstance(item_caption, str) and not getattr(item, "caption_entities", None):
                item = item.model_copy(update={"caption": decorate(item_caption)})
                changed = True
            fixed.append(item)
        if changed:
            method.media = fixed
    elif media is not None:
        item_caption = getattr(media, "caption", None)
        if isinstance(item_caption, str) and not getattr(media, "caption_entities", None):
            method.media = media.model_copy(update={"caption": decorate(item_caption)})


class PremiumSession(AiohttpSession):
    """The bot's own session, with every outgoing text decorated first.

    One place instead of every handler: a message sent with message.answer,
    an edit of the previous screen, a photo caption and a media group all pass
    through here, so a new screen cannot forget the icons.
    """

    async def make_request(self, bot, method, timeout=None):
        decorate_method(method)
        return await super().make_request(bot, method, timeout)
