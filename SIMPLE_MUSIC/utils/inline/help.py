# -----------------------------------------------
# 🔸 SIMPLE MUSIC Project
# 🔹 Developed & Maintained by: Simple Boy (https://github.com/Simple-Boy-1k)
# 📅 Copyright © 2026 – All Rights Reserved
# -----------------------------------------------

import re
from typing import Union

from pyrogram import enums
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import config
from SIMPLE_MUSIC import app

GREEN_STYLE = enums.ButtonStyle.SUCCESS

# Har kaam ke button ki alag-alag (unique) custom emoji IDs
HELP_EMOJI_IDS = {
    "hb1": "6032609071373226027",   # Admin
    "hb2": "6028338546736107668",   # Auth
    "hb6": "6039381989985882045",   # C-Play
    "hb8": "5445388803223091254",   # Loop
    "hb9": "5447421246172069841",   # Log
    "hb10": "4917985158784615388",  # Ping
    "hb11": "5172447776205702031",  # Play
    "hb12": "5447448489149625830",  # Shuffle
    "hb13": "5082478549340783285",  # Seek
    "hb14": "5172447776205702031",  # Song
    "hb15": "5116113383128564448",  # Speed
    "hb17": "5116414868357907335",  # Groups
    "hb19": "5116159438062879454",  # Tag-All
    "hb20": "4918465056955434053",  # Info
    "hb24": "6032850693348399258",  # Search
    "prev_btn": "6039539366177541657",
    "next_btn": "6037622221625626773",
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
    raw_id = HELP_EMOJI_IDS.get(key)
    if raw_id is None:
        return False
    return bool(str(raw_id).strip().isdigit())


def _btn_text(text: str, key: str) -> str:
    if _has_valid_emoji_id(key):
        cleaned = _NORMAL_EMOJI_RE.sub("", str(text)).strip()
        cleaned = re.sub(r"\s{2,}", " ", cleaned)
        return cleaned if cleaned else " "
    return _NORMAL_EMOJI_RE.sub("", str(text)).strip()


def _btn_emoji_kwargs(key: str):
    if not _has_valid_emoji_id(key):
        return {}
    s_id = str(HELP_EMOJI_IDS.get(key)).strip()
    for attr in _detect_btn_emoji_attrs():
        if attr == "icon_custom_emoji_id":
            return {attr: s_id}
        return {attr: int(s_id)}
    return {}


def _green_style():
    if getattr(config, "BUTTON_COLOUR", False):
        return {"style": GREEN_STYLE}
    return {}


def _home_or_close_text(_, START) -> str:
    raw = "ʜᴏᴍᴇ" if START else _.get("CLOSE_BUTTON", "ᴄʟᴏsᴇ")
    return _NORMAL_EMOJI_RE.sub("", str(raw)).strip()


def _nav_row(_, START: Union[bool, int], prev_cb: str, next_cb: str):
    style_kw = _green_style()
    return [
        InlineKeyboardButton(
            text=_btn_text("", "prev_btn"),
            callback_data=prev_cb,
            **style_kw,
            **_btn_emoji_kwargs("prev_btn"),
        ),
        InlineKeyboardButton(
            text=_home_or_close_text(_, START),
            callback_data="home" if START else "close",
            **style_kw,
        ),
        InlineKeyboardButton(
            text=_btn_text("", "next_btn"),
            callback_data=next_cb,
            **style_kw,
            **_btn_emoji_kwargs("next_btn"),
        ),
    ]


def help_pannel_page1(_, START: Union[bool, int] = None):
    style_kw = _green_style()
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_1", "ᴀᴅᴍɪɴ"), "hb1"),
                    callback_data="help_callback hb1",
                    **style_kw,
                    **_btn_emoji_kwargs("hb1"),
                ),
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_2", "ᴀᴜᴛʜ"), "hb2"),
                    callback_data="help_callback hb2",
                    **style_kw,
                    **_btn_emoji_kwargs("hb2"),
                ),
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_11", "ᴘʟᴀʏ"), "hb11"),
                    callback_data="help_callback hb11",
                    **style_kw,
                    **_btn_emoji_kwargs("hb11"),
                ),
            ],
            [
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_6", "ᴄ-ᴘʟᴀʏ"), "hb6"),
                    callback_data="help_callback hb6",
                    **style_kw,
                    **_btn_emoji_kwargs("hb6"),
                ),
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_8", "ʟᴏᴏᴘ"), "hb8"),
                    callback_data="help_callback hb8",
                    **style_kw,
                    **_btn_emoji_kwargs("hb8"),
                ),
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_12", "sʜᴜғғʟᴇ"), "hb12"),
                    callback_data="help_callback hb12",
                    **style_kw,
                    **_btn_emoji_kwargs("hb12"),
                ),
            ],
            [
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_13", "sᴇᴇᴋ"), "hb13"),
                    callback_data="help_callback hb13",
                    **style_kw,
                    **_btn_emoji_kwargs("hb13"),
                ),
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_14", "sᴏɴɢ"), "hb14"),
                    callback_data="help_callback hb14",
                    **style_kw,
                    **_btn_emoji_kwargs("hb14"),
                ),
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_15", "sᴘᴇᴇᴅ"), "hb15"),
                    callback_data="help_callback hb15",
                    **style_kw,
                    **_btn_emoji_kwargs("hb15"),
                ),
            ],
            _nav_row(_, START, "help_page_2", "help_page_2"),
        ]
    )


def help_pannel_page2(_, START: Union[bool, int] = None):
    style_kw = _green_style()
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_9", "ʟᴏɢ"), "hb9"),
                    callback_data="help_callback hb9",
                    **style_kw,
                    **_btn_emoji_kwargs("hb9"),
                ),
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_10", "ᴘɪɴɢ"), "hb10"),
                    callback_data="help_callback hb10",
                    **style_kw,
                    **_btn_emoji_kwargs("hb10"),
                ),
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_17", "ɢʀᴏᴜᴘs"), "hb17"),
                    callback_data="help_callback hb17",
                    **style_kw,
                    **_btn_emoji_kwargs("hb17"),
                ),
            ],
            [
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_19", "ᴛᴀɢ-ᴀʟʟ"), "hb19"),
                    callback_data="help_callback hb19",
                    **style_kw,
                    **_btn_emoji_kwargs("hb19"),
                ),
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_20", "ɪɴғᴏ"), "hb20"),
                    callback_data="help_callback hb20",
                    **style_kw,
                    **_btn_emoji_kwargs("hb20"),
                ),
                InlineKeyboardButton(
                    text=_btn_text(_.get("H_B_24", "sᴇᴀʀᴄʜ"), "hb24"),
                    callback_data="help_callback hb24",
                    **style_kw,
                    **_btn_emoji_kwargs("hb24"),
                ),
            ],
            _nav_row(_, START, "help_page_1", "help_page_1"),
        ]
    )


def help_pannel_page3(_, START: Union[bool, int] = None):
    return help_pannel_page1(_, START=START)


def help_pannel_page4(_, START: Union[bool, int] = None):
    return help_pannel_page2(_, START=START)


def help_back_markup(_, page: int = 1):
    safe_page = page if page in (1, 2) else 1
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text=_NORMAL_EMOJI_RE.sub("", str(_.get("BACK_BUTTON", "ʙᴀᴄᴋ"))).strip(),
                    callback_data=f"help_page_{safe_page}",
                    **_green_style(),
                )
            ]
        ]
    )


def private_help_panel(_):
    return [
        [
            InlineKeyboardButton(
                text=_NORMAL_EMOJI_RE.sub("", str(_.get("S_B_4", "ʜᴇʟᴘ + ᴄᴏᴍᴍᴀɴᴅs"))).strip(),
                url=f"https://t.me/{app.username}?start=help",
                **_green_style(),
            ),
        ]
    ]
