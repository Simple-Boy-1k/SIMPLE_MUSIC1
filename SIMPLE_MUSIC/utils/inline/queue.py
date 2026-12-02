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
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import config
from SIMPLE_MUSIC import app

STYLES = [
    enums.ButtonStyle.PRIMARY,
    enums.ButtonStyle.SUCCESS,
    enums.ButtonStyle.DANGER,
]

# Har button ke liye alag-alag custom emoji IDs
QUEUE_EMOJI_IDS = {
    "queue_list": "5312532427968023544",
    "timer": "5451646226975955576",
    "add_group": "5368324170671202286",
    "resume": "5350650670422695273",
    "pause": "5427181942934088912",
    "replay": "5305418899199441403",
    "skip": "5283084342321772767",
    "stop": "5258331647949729140",
    "support": "5260268501515377807",
    "channel": "5257963315258204021",
    "back": "5406745015365923821",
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
    raw_id = QUEUE_EMOJI_IDS.get(key)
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
    s_id = str(QUEUE_EMOJI_IDS.get(key)).strip()
    for attr in _detect_btn_emoji_attrs():
        if attr == "icon_custom_emoji_id":
            return {attr: s_id}
        return {attr: int(s_id)}
    return {}


def _get_style(style_val):
    if getattr(config, "BUTTON_COLOUR", False):
        return {"style": style_val}
    return {}


def _valid_url(url, fallback: str = "https://t.me/Simple_Boy_1k") -> str:
    if isinstance(url, str) and url.startswith(("https://", "http://")):
        return url
    return fallback


def queue_markup(
    _,
    DURATION,
    CPLAY,
    videoid,
    played: Union[bool, int] = None,
    dur: Union[bool, int] = None,
):
    r1, r2 = random.choices(STYLES, k=2)
    not_dur = [
        [
            InlineKeyboardButton(
                text=_btn_text(_.get("QU_B_1", "ǫᴜᴇᴜᴇ"), "queue_list"),
                callback_data=f"GetQueued {CPLAY}|{videoid}",
                **_get_style(r1),
                **_btn_emoji_kwargs("queue_list"),
            ),
            InlineKeyboardButton(
                text=_btn_text(_.get("CLOSE_BUTTON", "ᴄʟᴏsᴇ"), "close"),
                callback_data="close",
                **_get_style(r1),
                **_btn_emoji_kwargs("close"),
            ),
        ]
    ]
    timer_raw = _.get("QU_B_2", "{0} — {1}").format(played, dur)
    dur_list = [
        [
            InlineKeyboardButton(
                text=_btn_text(timer_raw, "timer"),
                callback_data="GetTimer",
                **_get_style(r1),
                **_btn_emoji_kwargs("timer"),
            )
        ],
        [
            InlineKeyboardButton(
                text=_btn_text(_.get("QU_B_1", "ǫᴜᴇᴜᴇ"), "queue_list"),
                callback_data=f"GetQueued {CPLAY}|{videoid}",
                **_get_style(r2),
                **_btn_emoji_kwargs("queue_list"),
            ),
            InlineKeyboardButton(
                text=_btn_text(_.get("CLOSE_BUTTON", "ᴄʟᴏsᴇ"), "close"),
                callback_data="close",
                **_get_style(r2),
                **_btn_emoji_kwargs("close"),
            ),
        ],
    ]
    upl = InlineKeyboardMarkup(not_dur if DURATION == "Unknown" else dur_list)
    return upl


def queue_back_markup(_, CPLAY):
    r1 = random.choice(STYLES)
    upl = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text=_btn_text(_.get("BACK_BUTTON", "ʙᴀᴄᴋ"), "back"),
                    callback_data=f"queue_back_timer {CPLAY}",
                    **_get_style(r1),
                    **_btn_emoji_kwargs("back"),
                ),
                InlineKeyboardButton(
                    text=_btn_text(_.get("CLOSE_BUTTON", "ᴄʟᴏsᴇ"), "close"),
                    callback_data="close",
                    **_get_style(r1),
                    **_btn_emoji_kwargs("close"),
                ),
            ]
        ]
    )
    return upl


def aq_markup(_, chat_id):
    r1, r2, r3, r4 = random.choices(STYLES, k=4)
    buttons = [
        [
            InlineKeyboardButton(
                text=_btn_text(_.get("S_B_3", "ᴀᴅᴅ ᴍᴇ ɪɴ ɢʀᴏᴜᴘ"), "add_group"),
                url=f"https://t.me/{app.username}?startgroup=true",
                **_get_style(r1),
                **_btn_emoji_kwargs("add_group"),
            )
        ],
        [
            InlineKeyboardButton(
                text=_btn_text("▷", "resume"),
                callback_data=f"ADMIN Resume|{chat_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("resume"),
            ),
            InlineKeyboardButton(
                text=_btn_text("II", "pause"),
                callback_data=f"ADMIN Pause|{chat_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("pause"),
            ),
            InlineKeyboardButton(
                text=_btn_text("↻", "replay"),
                callback_data=f"ADMIN Replay|{chat_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("replay"),
            ),
            InlineKeyboardButton(
                text=_btn_text("‣‣I", "skip"),
                callback_data=f"ADMIN Skip|{chat_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("skip"),
            ),
            InlineKeyboardButton(
                text=_btn_text("▢", "stop"),
                callback_data=f"ADMIN Stop|{chat_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("stop"),
            ),
        ],
        [
            InlineKeyboardButton(
                text=_btn_text("𝐌ʏ 𝐍ᴇᴛᴡᴏʀᴋ", "support"),
                url=_valid_url(getattr(config, "SUPPORT_CHAT", None)),
                **_get_style(r3),
                **_btn_emoji_kwargs("support"),
            ),
            InlineKeyboardButton(
                text=_btn_text("ꞋꞌꞋᴍʏ ʜᴏᴍᴇ", "channel"),
                url=_valid_url(getattr(config, "SUPPORT_CHANNEL", None)),
                **_get_style(r3),
                **_btn_emoji_kwargs("channel"),
            ),
        ],
        [
            InlineKeyboardButton(
                text=_btn_text(_.get("CLOSE_BUTTON", "ᴄʟᴏsᴇ"), "close"),
                callback_data="close",
                **_get_style(r4),
                **_btn_emoji_kwargs("close"),
            )
        ],
    ]
    return buttons
