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
from typing import Union

from pyrogram import enums
from pyrogram.types import InlineKeyboardButton

import config

STYLES = [
    enums.ButtonStyle.PRIMARY,
    enums.ButtonStyle.SUCCESS,
    enums.ButtonStyle.DANGER,
]

# Har setting button ke liye alag-alag custom emoji IDs
SETTINGS_EMOJI_IDS = {
    "auth_users": "5298827659135243173",
    "language": "5350650670422695273",
    "play_mode": "5312532427968023544",
    "vote_mode": "5377523493549473594",
    "vote_toggle": "5368324170671202286",
    "vote_minus": "5283084342321772767",
    "vote_current": "5427181942934088912",
    "vote_plus": "5406745015365923821",
    "auth_toggle": "5260268501515377807",
    "auth_list": "5451646226975955576",
    "search_mode": "5260416304224936044",
    "search_val": "5257963315258204021",
    "admin_cmds": "5465665476971471368",
    "admin_val": "5258331647949729140",
    "play_type": "5449565774861755008",
    "play_type_val": "5298827659135243173",
    "back": "5305418899199441403",
    "close": "5258093637450866522",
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
    raw_id = SETTINGS_EMOJI_IDS.get(key)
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
    s_id = str(SETTINGS_EMOJI_IDS.get(key)).strip()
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


def setting_markup(_):
    buttons = [
        [
            _btn(_.get("ST_B_1", "ᴀᴜᴛʜ ᴜsᴇʀs"), "auth_users", "AU"),
            _btn(_.get("ST_B_3", "ʟᴀɴɢᴜᴀɢᴇ"), "language", "LG"),
        ],
        [
            _btn(_.get("ST_B_2", "ᴘʟᴀʏ ᴍᴏᴅᴇ"), "play_mode", "PM"),
        ],
        [
            _btn(_.get("ST_B_4", "ᴠᴏᴛɪɴɢ ᴍᴏᴅᴇ"), "vote_mode", "VM"),
        ],
        [
            _btn(_.get("CLOSE_BUTTON", "ᴄʟᴏsᴇ"), "close", "close"),
        ],
    ]
    return buttons


def vote_mode_markup(_, current, mode: Union[bool, str] = None):
    mode_text = _.get("ST_B_5", "ᴏɴ") if mode is True else _.get("ST_B_6", "ᴏғғ")
    buttons = [
        [
            _btn("ᴠᴏᴛɪɴɢ ᴍᴏᴅᴇ", "vote_mode", "VOTEANSWER"),
            _btn(mode_text, "vote_toggle", "VOMODECHANGE"),
        ],
        [
            _btn("-2", "vote_minus", "FERRARIUDTI M"),
            _btn(f"ᴄᴜʀʀᴇɴᴛ : {current}", "vote_current", "ANSWERVOMODE"),
            _btn("+2", "vote_plus", "FERRARIUDTI A"),
        ],
        [
            _btn(_.get("BACK_BUTTON", "ʙᴀᴄᴋ"), "back", "settings_helper"),
            _btn(_.get("CLOSE_BUTTON", "ᴄʟᴏsᴇ"), "close", "close"),
        ],
    ]
    return buttons


def auth_users_markup(_, status: Union[bool, str] = None):
    auth_text = _.get("ST_B_8", "ᴀᴅᴍɪɴs") if status is True else _.get("ST_B_9", "ᴇᴠᴇʀʏᴏɴᴇ")
    buttons = [
        [
            _btn(_.get("ST_B_7", "ᴀᴜᴛʜ ᴜsᴇʀs"), "auth_users", "AUTHANSWER"),
            _btn(auth_text, "auth_toggle", "AUTH"),
        ],
        [
            _btn(_.get("ST_B_1", "ᴀᴜᴛʜ ᴜsᴇʀs"), "auth_list", "AUTHLIST"),
        ],
        [
            _btn(_.get("BACK_BUTTON", "ʙᴀᴄᴋ"), "back", "settings_helper"),
            _btn(_.get("CLOSE_BUTTON", "ᴄʟᴏsᴇ"), "close", "close"),
        ],
    ]
    return buttons


def playmode_users_markup(
    _,
    Direct: Union[bool, str] = None,
    Group: Union[bool, str] = None,
    Playtype: Union[bool, str] = None,
):
    search_val_text = _.get("ST_B_11", "ᴅɪʀᴇᴄᴛ") if Direct is True else _.get("ST_B_12", "ɪɴʟɪɴᴇ")
    group_val_text = _.get("ST_B_8", "ᴀᴅᴍɪɴs") if Group is True else _.get("ST_B_9", "ᴇᴠᴇʀʏᴏɴᴇ")
    playtype_val_text = _.get("ST_B_8", "ᴀᴅᴍɪɴs") if Playtype is True else _.get("ST_B_9", "ᴇᴠᴇʀʏᴏɴᴇ")
    buttons = [
        [
            _btn(_.get("ST_B_10", "sᴇᴀʀᴄʜ ᴍᴏᴅᴇ"), "search_mode", "SEARCHANSWER"),
            _btn(search_val_text, "search_val", "MODECHANGE"),
        ],
        [
            _btn(_.get("ST_B_13", "ᴀᴅᴍɪɴ ᴄᴍᴅs"), "admin_cmds", "AUTHANSWER"),
            _btn(group_val_text, "admin_val", "CHANNELMODECHANGE"),
        ],
        [
            _btn(_.get("ST_B_14", "ᴘʟᴀʏ ᴛʏᴘᴇ"), "play_type", "PLAYTYPEANSWER"),
            _btn(playtype_val_text, "play_type_val", "PLAYTYPECHANGE"),
        ],
        [
            _btn(_.get("BACK_BUTTON", "ʙᴀᴄᴋ"), "back", "settings_helper"),
            _btn(_.get("CLOSE_BUTTON", "ᴄʟᴏsᴇ"), "close", "close"),
        ],
    ]
    return buttons
