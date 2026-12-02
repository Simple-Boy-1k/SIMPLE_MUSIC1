# -----------------------------------------------
# 🔸 SIMPLE MUSIC Project
# 🔹 Developed & Maintained by: Simple Boy (https://github.com/Simple-Boy-1k)
# 📅 Copyright © 2026 – All Rights Reserved
# -----------------------------------------------

import re

from pyrogram import enums
from pyrogram.types import InlineKeyboardButton

import config
from SIMPLE_MUSIC import app

GREEN_STYLE = enums.ButtonStyle.SUCCESS

# Har active button ke liye alag-alag (unique) custom emoji IDs
START_EMOJI_IDS = {
    "add_me": "5312532427968023544",
    "add_group": "5116296632203216188",
    "owner": "5904630315946611415",
    "api_status": "6034969813032374911",
    "support": "5260268501515377807",
    "channel": "5257963315258204021",
    "help": "5116512467194741904",
}

_SUPPORTED_BTN_ATTRS = None
_NORMAL_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0001F1E6-\U0001F1FF"
    "\uFE0F\u20E3"
    "]+",
    flags=re.UNICODE,
)


def _detect_btn_emoji_attrs():
    global _SUPPORTED_BTN_ATTRS
    if _SUPPORTED_BTN_ATTRS is not None:
        return _SUPPORTED_BTN_ATTRS
    attrs = []
    init_fn = getattr(InlineKeyboardButton, "__init__", None)
    varnames = getattr(getattr(init_fn, "__code__", None), "co_varnames", ())
    for name in ("icon_custom_emoji_id", "custom_emoji_id"):
        if name in varnames:
            attrs.append(name)
    _SUPPORTED_BTN_ATTRS = tuple(attrs)
    return _SUPPORTED_BTN_ATTRS


def _has_valid_emoji_id(key: str) -> bool:
    raw_id = START_EMOJI_IDS.get(key)
    if raw_id is None:
        return False
    return bool(str(raw_id).strip().isdigit())


def _btn_text(text: str, key: str) -> str:
    cleaned = _NORMAL_EMOJI_RE.sub("", str(text)).strip()
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    if _has_valid_emoji_id(key):
        return cleaned if cleaned else " "
    return cleaned


def _btn_emoji_kwargs(key: str):
    if not _has_valid_emoji_id(key):
        return {}
    s_id = str(START_EMOJI_IDS.get(key)).strip()
    for attr in _detect_btn_emoji_attrs():
        if attr == "icon_custom_emoji_id":
            return {attr: s_id}
        return {attr: int(s_id)}
    return {}


def _green_style():
    if getattr(config, "BUTTON_COLOUR", False):
        return {"style": GREEN_STYLE}
    return {}


def _valid_url(url, fallback: str = "https://t.me/Simple_Boy_1k") -> str:
    if isinstance(url, str) and url.startswith(("https://", "http://")):
        return url
    return fallback


def start_panel(_):
    style_kw = _green_style()
    buttons = [
        [
            InlineKeyboardButton(
                text=_btn_text(_.get("S_B_1", "ᴀᴅᴅ ᴍᴇ"), "add_me"),
                url=f"https://t.me/{app.username}?startgroup=true",
                **style_kw,
                **_btn_emoji_kwargs("add_me"),
            ),
            InlineKeyboardButton(
                text=_btn_text(_.get("S_B_2", "ᴍʏ ɴᴇᴛᴡᴏʀᴋ"), "support"),
                url=_valid_url(getattr(config, "SUPPORT_CHAT", None)),
                **style_kw,
                **_btn_emoji_kwargs("support"),
            ),
        ],
    ]
    return buttons


def private_panel(_):
    style_kw = _green_style()
    buttons = [
        [
            InlineKeyboardButton(
                text=_btn_text(_.get("S_B_3", "ᴀᴅᴅ ᴍᴇ ɪɴ ɢʀᴏᴜᴘ"), "add_group"),
                url=f"https://t.me/{app.username}?startgroup=true",
                **style_kw,
                **_btn_emoji_kwargs("add_group"),
            )
        ],
        [
            InlineKeyboardButton(
                text=_btn_text(_.get("S_B_5", "ᴏᴡɴᴇʀ"), "owner"),
                user_id=config.OWNER_ID,
                **style_kw,
                **_btn_emoji_kwargs("owner"),
            ),
            InlineKeyboardButton(
                text=_btn_text(_.get("S_B_10", "ᴀᴘɪ"), "api_status"),
                callback_data="api_status",
                **style_kw,
                **_btn_emoji_kwargs("api_status"),
            ),
        ],
        [
            InlineKeyboardButton(
                text=_btn_text(_.get("S_B_2", "ᴍʏ ɴᴇᴛᴡᴏʀᴋ"), "support"),
                url=_valid_url(getattr(config, "SUPPORT_CHAT", None)),
                **style_kw,
                **_btn_emoji_kwargs("support"),
            ),
            InlineKeyboardButton(
                text=_btn_text(_.get("S_B_6", "ᴍʏ ʜᴏᴍᴇ"), "channel"),
                url=_valid_url(getattr(config, "SUPPORT_CHANNEL", None)),
                **style_kw,
                **_btn_emoji_kwargs("channel"),
            ),
        ],
        [
            InlineKeyboardButton(
                text=_btn_text(_.get("S_B_4", "ʜᴇʟᴘ + ᴄᴏᴍᴍᴀɴᴅs"), "help"),
                callback_data="settingsback_helper",
                **style_kw,
                **_btn_emoji_kwargs("help"),
            )
        ],
    ]
    return buttons
