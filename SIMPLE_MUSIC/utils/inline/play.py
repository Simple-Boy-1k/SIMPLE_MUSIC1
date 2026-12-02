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
import math
import random

from pyrogram import enums
from pyrogram.types import InlineKeyboardButton

import config
from SIMPLE_MUSIC import app
from SIMPLE_MUSIC.utils.formatters import time_to_seconds

STYLES = [
    enums.ButtonStyle.PRIMARY,
    enums.ButtonStyle.SUCCESS,
    enums.ButtonStyle.DANGER,
]

# Har button ke liye apni custom emoji ID yahan set karo (nahi chahiye to "" ya None)
BUTTON_EMOJI_IDS = {
    "audio": "5258289810082111221",
    "video": "5258334469152054985",
    "live": "5258334469152054985",
    "close": "5260342697075416641",
    "progress": "5359529383319084413",
    "autoplay_on": "5774077015388852135",
    "autoplay_off": "5773626993010546707",
    "resume": "",
    "pause": "",
    "replay": "5258420634785947640",
    "skip": "",
    "stop": "",
    "support": "5260268501515377807",
    "channel": "5257963315258204021",
    "slider": "5134476056241112076",
}

_SUPPORTED_BTN_ATTRS = None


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


def _get_style(style_val):
    if getattr(config, "BUTTON_COLOUR", False):
        return {"style": style_val}
    return {}


def _btn_emoji_kwargs(key: str):
    raw_id = BUTTON_EMOJI_IDS.get(key)
    if raw_id is None:
        return {}
    s_id = str(raw_id).strip()
    if not s_id.isdigit():
        return {}
    for attr in _detect_btn_emoji_attrs():
        if attr == "icon_custom_emoji_id":
            return {attr: s_id}
        return {attr: int(s_id)}
    return {}


def _is_autoplay_on(chat_id: int) -> bool:
    try:
        from SIMPLE_MUSIC.utils.stream.autoplay import is_autoplay_enabled

        return bool(is_autoplay_enabled(int(chat_id)))
    except Exception:
        return False


def _player_autoplay_text(chat_id: int) -> str:
    return "ᴛᴀʙ ᴛᴏ ᴀᴜᴛᴏᴘʟᴀʏ ᴏꜰꜰ" if _is_autoplay_on(chat_id) else "ᴛᴀʙ ᴛᴏ ᴀᴜᴛᴏᴘʟᴀʏ ᴏɴ"


def _player_autoplay_emoji_kwargs(chat_id: int):
    key = "autoplay_on" if _is_autoplay_on(chat_id) else "autoplay_off"
    return _btn_emoji_kwargs(key)


def track_markup(_, videoid, user_id, channel, fplay):
    r1, r2 = random.choices(STYLES, k=2)
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_1"],
                callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
                **_get_style(r1),
                **_btn_emoji_kwargs("audio"),
            ),
            InlineKeyboardButton(
                text=_["P_B_2"],
                callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
                **_get_style(r1),
                **_btn_emoji_kwargs("video"),
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {videoid}|{user_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("close"),
            )
        ],
    ]
    return buttons


def stream_markup_timer(_, chat_id, played, dur):
    played_sec = time_to_seconds(played)
    duration_sec = time_to_seconds(dur)

    remaining_sec = duration_sec - played_sec
    if remaining_sec < 0:
        remaining_sec = 0

    rem_min = remaining_sec // 60
    rem_sec = remaining_sec % 60
    remaining = f"{rem_min:02d}:{rem_sec:02d}"

    percentage = (played_sec / duration_sec) * 100 if duration_sec else 0
    umm = math.floor(percentage)

    if 0 < umm <= 10:
        bar = "|♬—————————|-"
    elif 10 < umm < 20:
        bar = "|—♬————————|-"
    elif 20 <= umm < 30:
        bar = "|——♬———————|-"
    elif 30 <= umm < 40:
        bar = "|———♬——————|-"
    elif 40 <= umm < 50:
        bar = "|————♬—————|-"
    elif 50 <= umm < 60:
        bar = "|—————♬————|-"
    elif 60 <= umm < 70:
        bar = "|——————♬———|-"
    elif 70 <= umm < 80:
        bar = "|———————♬——|-"
    elif 80 <= umm < 95:
        bar = "|————————♬—|-"
    else:
        bar = "|—————————♬|-"

    r1, r2, r3, r4, r5 = random.choices(STYLES, k=5)

    buttons = [
        [
            InlineKeyboardButton(
                text=f"{played} {bar} {remaining}",
                url=f"https://t.me/{app.username}?startgroup=true",
                **_get_style(r1),
                **_btn_emoji_kwargs("progress"),
            )
        ],
        [
            InlineKeyboardButton(
                text=_player_autoplay_text(chat_id),
                callback_data=f"SIMPLEAutoplay|{chat_id}",
                **_get_style(r2),
                **_player_autoplay_emoji_kwargs(chat_id),
            )
        ],
        [
            InlineKeyboardButton(
                text="▷",
                callback_data=f"ADMIN Resume|{chat_id}",
                **_get_style(r3),
                **_btn_emoji_kwargs("resume"),
            ),
            InlineKeyboardButton(
                text="II",
                callback_data=f"ADMIN Pause|{chat_id}",
                **_get_style(r3),
                **_btn_emoji_kwargs("pause"),
            ),
            InlineKeyboardButton(
                text="↻",
                callback_data=f"ADMIN Replay|{chat_id}",
                **_get_style(r3),
                **_btn_emoji_kwargs("replay"),
            ),
            InlineKeyboardButton(
                text="‣‣I",
                callback_data=f"ADMIN Skip|{chat_id}",
                **_get_style(r3),
                **_btn_emoji_kwargs("skip"),
            ),
            InlineKeyboardButton(
                text="▢",
                callback_data=f"ADMIN Stop|{chat_id}",
                **_get_style(r3),
                **_btn_emoji_kwargs("stop"),
            ),
        ],
        [
            InlineKeyboardButton(
                text="𝐌ʏ 𝐍ᴇᴛᴡᴏʀᴋ",
                url=config.SUPPORT_CHAT,
                **_get_style(r4),
                **_btn_emoji_kwargs("support"),
            ),
            InlineKeyboardButton(
                text="ꞋꞌꞋᴍʏ ʜᴏᴍᴇ",
                url=config.SUPPORT_CHANNEL,
                **_get_style(r4),
                **_btn_emoji_kwargs("channel"),
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data="close",
                **_get_style(r5),
                **_btn_emoji_kwargs("close"),
            )
        ],
    ]
    return buttons


def stream_markup(_, chat_id):
    r1, r2, r3, r4 = random.choices(STYLES, k=4)
    buttons = [
        [
            InlineKeyboardButton(
                text=_player_autoplay_text(chat_id),
                callback_data=f"SIMPLEAutoplay|{chat_id}",
                **_get_style(r1),
                **_player_autoplay_emoji_kwargs(chat_id),
            )
        ],
        [
            InlineKeyboardButton(
                text="▷",
                callback_data=f"ADMIN Resume|{chat_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("resume"),
            ),
            InlineKeyboardButton(
                text="II",
                callback_data=f"ADMIN Pause|{chat_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("pause"),
            ),
            InlineKeyboardButton(
                text="↻",
                callback_data=f"ADMIN Replay|{chat_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("replay"),
            ),
            InlineKeyboardButton(
                text="‣‣I",
                callback_data=f"ADMIN Skip|{chat_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("skip"),
            ),
            InlineKeyboardButton(
                text="▢",
                callback_data=f"ADMIN Stop|{chat_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("stop"),
            ),
        ],
        [
            InlineKeyboardButton(
                text="𝐌ʏ 𝐍ᴇᴛᴡᴏʀᴋ",
                url=config.SUPPORT_CHAT,
                **_get_style(r3),
                **_btn_emoji_kwargs("support"),
            ),
            InlineKeyboardButton(
                text="ꞋꞌꞋᴍʏ ʜᴏᴍᴇ",
                url=config.SUPPORT_CHANNEL,
                **_get_style(r3),
                **_btn_emoji_kwargs("channel"),
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data="close",
                **_get_style(r4),
                **_btn_emoji_kwargs("close"),
            )
        ],
    ]
    return buttons


def playlist_markup(_, videoid, user_id, ptype, channel, fplay):
    r1, r2 = random.choices(STYLES, k=2)
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_1"],
                callback_data=f"SIMPLEPlaylists {videoid}|{user_id}|{ptype}|a|{channel}|{fplay}",
                **_get_style(r1),
                **_btn_emoji_kwargs("audio"),
            ),
            InlineKeyboardButton(
                text=_["P_B_2"],
                callback_data=f"SIMPLEPlaylists {videoid}|{user_id}|{ptype}|v|{channel}|{fplay}",
                **_get_style(r1),
                **_btn_emoji_kwargs("video"),
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {videoid}|{user_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("close"),
            ),
        ],
    ]
    return buttons


def livestream_markup(_, videoid, user_id, mode, channel, fplay):
    r1, r2 = random.choices(STYLES, k=2)
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_3"],
                callback_data=f"LiveStream {videoid}|{user_id}|{mode}|{channel}|{fplay}",
                **_get_style(r1),
                **_btn_emoji_kwargs("live"),
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {videoid}|{user_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("close"),
            ),
        ],
    ]
    return buttons


def slider_markup(_, videoid, user_id, query, query_type, channel, fplay):
    query = f"{query[:20]}"
    r1, r2 = random.choices(STYLES, k=2)
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_1"],
                callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
                **_get_style(r1),
                **_btn_emoji_kwargs("audio"),
            ),
            InlineKeyboardButton(
                text=_["P_B_2"],
                callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
                **_get_style(r1),
                **_btn_emoji_kwargs("video"),
            ),
        ],
        [
            InlineKeyboardButton(
                text="◁",
                callback_data=f"slider B|{query_type}|{query}|{user_id}|{channel}|{fplay}",
                **_get_style(r2),
                **_btn_emoji_kwargs("slider"),
            ),
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {query}|{user_id}",
                **_get_style(r2),
                **_btn_emoji_kwargs("close"),
            ),
            InlineKeyboardButton(
                text="▷",
                callback_data=f"slider F|{query_type}|{query}|{user_id}|{channel}|{fplay}",
                **_get_style(r2),
                **_btn_emoji_kwargs("slider"),
            ),
        ],
    ]
    return buttons
