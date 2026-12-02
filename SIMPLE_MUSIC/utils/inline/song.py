# -----------------------------------------------
# 🔸 SIMPLE MUSIC Project
# 🔹 Developed & Maintained by: Simple Boy (https://github.com/Simple-Boy-1k)
# 📅 Copyright © 2026 – All Rights Reserved
#
# 📖 License:
# This source code is open for educational and non-commercial use ONLY.
# You are required to retain this credit in all copies or substantial portions of this file.
# Commercial use, redistribution, or removal of this notice is strictly prohibited
# without prior written permission from the author.
#
# ❤️ Made with dedication and love by Simple_Boy_1k
# -----------------------------------------------

import random
import re

from pyrogram import enums
from pyrogram.types import InlineKeyboardButton

import config

STYLES = [
    enums.ButtonStyle.PRIMARY,
    enums.ButtonStyle.SUCCESS,
    enums.ButtonStyle.DANGER,
]

# Har song button ke liye alag-alag custom emoji IDs
SONG_EMOJI_IDS = {
    "audio": "4916035479855432890",
    "video": "5116110535565247270",
    "close": "5084923566848213749",
}

_SUPPORTED_BTN_ATTRS = None
_NORMAL_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0001F1E6-\U0001F1FF"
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
    raw_id = SONG_EMOJI_IDS.get(key)
    if raw_id is None:
        return False
    return bool(str(raw_id).strip().isdigit())


def _btn_text(text: str, key: str) -> str:
    if _has_valid_emoji_id(key):
        cleaned = _NORMAL_EMOJI_RE.sub("", str(text)).strip()
        return re.sub(r"\s{2,}", " ", cleaned)
    return str(text).strip()


def _btn_emoji_kwargs(key: str):
    if not _has_valid_emoji_id(key):
        return {}
    s_id = str(SONG_EMOJI_IDS.get(key)).strip()
    for attr in _detect_btn_emoji_attrs():
        if attr == "icon_custom_emoji_id":
            return {attr: s_id}
        return {attr: int(s_id)}
    return {}


def get_random_style():
    if getattr(config, "BUTTON_COLOUR", False):
        return {"style": random.choice(STYLES)}
    return {}


def _btn(text: str, emoji_key: str, callback_data: str):
    return InlineKeyboardButton(
        text=_btn_text(text, emoji_key),
        callback_data=callback_data,
        **get_random_style(),
        **_btn_emoji_kwargs(emoji_key),
    )


def song_markup(_, vidid):
    buttons = [
        [
            _btn(_.get("SG_B_2", "ᴀᴜᴅɪᴏ"), "audio", f"song_helper audio|{vidid}"),
            _btn(_.get("SG_B_3", "ᴠɪᴅᴇᴏ"), "video", f"song_helper video|{vidid}"),
        ],
        [
            _btn(_.get("CLOSE_BUTTON", "ᴄʟᴏsᴇ"), "close", "close"),
        ],
    ]
    return buttons
