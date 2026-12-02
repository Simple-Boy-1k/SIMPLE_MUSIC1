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
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import config

STYLES = [
    enums.ButtonStyle.PRIMARY,
    enums.ButtonStyle.SUCCESS,
    enums.ButtonStyle.DANGER,
]

# Har button ke liye alag-alag custom emoji IDs
PLAYLIST_EMOJI_IDS = {
    "playlist_mode": "5118590136149345664",
    "top_global": "5255813559572508065",
    "top_group": "5116110535565247270",
    "top_personal": "5427181942934088912",
    "audio": "5134186747244053395",
    "video": "5116414868357907335",
    "delete_all": "5258331647949729140",
    "back": "5305418899199441403",
    "close": "5774077015388852135",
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
    raw_id = PLAYLIST_EMOJI_IDS.get(key)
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
    s_id = str(PLAYLIST_EMOJI_IDS.get(key)).strip()
    for attr in _detect_btn_emoji_attrs():
        if attr == "icon_custom_emoji_id":
            return {attr: s_id}
        return {attr: int(s_id)}
    return {}


def get_random_style():
    if getattr(config, "BUTTON_COLOUR", False):
        return {"style": random.choice(STYLES)}
    return {}


def _btn(_, lang_key: str, default_text: str, emoji_key: str, **kwargs):
    raw_text = _.get(lang_key, default_text)
    return InlineKeyboardButton(
        text=_btn_text(raw_text, emoji_key),
        **kwargs,
        **get_random_style(),
        **_btn_emoji_kwargs(emoji_key),
    )


def botplaylist_markup(_):
    buttons = [
        [
            _btn(_, "PL_B_1", "ᴘʟᴀʏʟɪsᴛ", "playlist_mode", callback_data="get_playlist_playmode"),
        ],
        [
            _btn(_, "CLOSE_BUTTON", "ᴄʟᴏsᴇ", "close", callback_data="close"),
        ],
    ]
    return buttons


def top_play_markup(_):
    buttons = [
        [_btn(_, "PL_B_9", "ɢʟᴏʙᴀʟ", "top_global", callback_data="SERVERTOP Global")],
        [_btn(_, "PL_B_10", "ɢʀᴏᴜᴘ", "top_group", callback_data="SERVERTOP Group")],
        [_btn(_, "PL_B_11", "ᴘᴇʀsᴏɴᴀʟ", "top_personal", callback_data="SERVERTOP Personal")],
        [
            _btn(_, "BACK_BUTTON", "ʙᴀᴄᴋ", "back", callback_data="get_playmarkup"),
            _btn(_, "CLOSE_BUTTON", "ᴄʟᴏsᴇ", "close", callback_data="close"),
        ],
    ]
    return buttons


def get_playlist_markup(_):
    buttons = [
        [
            _btn(_, "P_B_1", "ᴀᴜᴅɪᴏ", "audio", callback_data="play_playlist a"),
            _btn(_, "P_B_2", "ᴠɪᴅᴇᴏ", "video", callback_data="play_playlist v"),
        ],
        [
            _btn(_, "BACK_BUTTON", "ʙᴀᴄᴋ", "back", callback_data="home_play"),
            _btn(_, "CLOSE_BUTTON", "ᴄʟᴏsᴇ", "close", callback_data="close"),
        ],
    ]
    return buttons


def failed_top_markup(_):
    buttons = [
        [
            _btn(_, "BACK_BUTTON", "ʙᴀᴄᴋ", "back", callback_data="get_top_playlists"),
            _btn(_, "CLOSE_BUTTON", "ᴄʟᴏsᴇ", "close", callback_data="close"),
        ],
    ]
    return buttons


def warning_markup(_):
    upl = InlineKeyboardMarkup(
        [
            [
                _btn(_, "PL_B_7", "ᴅᴇʟᴇᴛᴇ", "delete_all", callback_data="delete_whole_playlist"),
            ],
            [
                _btn(_, "BACK_BUTTON", "ʙᴀᴄᴋ", "back", callback_data="del_back_playlist"),
                _btn(_, "CLOSE_BUTTON", "ᴄʟᴏsᴇ", "close", callback_data="close"),
            ],
        ]
    )
    return upl


def close_markup(_):
    upl = InlineKeyboardMarkup(
        [
            [
                _btn(_, "CLOSE_BUTTON", "ᴄʟᴏsᴇ", "close", callback_data="close"),
            ]
        ]
    )
    return upl
