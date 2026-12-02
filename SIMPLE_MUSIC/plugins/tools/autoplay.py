import asyncio
import re

from pyrogram import enums, filters
from pyrogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

import config
from config import BANNED_USERS
from SIMPLE_MUSIC import LOGGER, app
from SIMPLE_MUSIC.misc import db
from SIMPLE_MUSIC.utils.database import is_active_chat
from SIMPLE_MUSIC.utils.stream.autoplay import (
    is_autoplay_enabled,
    set_autoplay_enabled,
    try_autoplay,
)

GREEN_STYLE = enums.ButtonStyle.SUCCESS

# Har autoplay state ke liye alag-alag (unique) custom emoji IDs
AUTOPLAY_EMOJI_IDS = {
    "autoplay_on": "5773626993010546707",
    "autoplay_off": "5774077015388852135",
}

_WATCHER_RUNNING: set[int] = set()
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
    raw_id = AUTOPLAY_EMOJI_IDS.get(key)
    if raw_id is None:
        return False
    return bool(str(raw_id).strip().isdigit())


def _clean_text(text: str) -> str:
    cleaned = _NORMAL_EMOJI_RE.sub("", str(text)).strip()
    return re.sub(r"\s{2,}", " ", cleaned)


def _btn_text(text: str, key: str) -> str:
    cleaned = _clean_text(text)
    if _has_valid_emoji_id(key):
        return cleaned if cleaned else " "
    return cleaned


def _btn_emoji_kwargs(key: str):
    if not _has_valid_emoji_id(key):
        return {}
    s_id = str(AUTOPLAY_EMOJI_IDS.get(key)).strip()
    for attr in _detect_btn_emoji_attrs():
        if attr == "icon_custom_emoji_id":
            return {attr: s_id}
        return {attr: int(s_id)}
    return {}


def _green_style():
    if getattr(config, "BUTTON_COLOUR", False):
        return {"style": GREEN_STYLE}
    return {}


def _make_autoplay_button(enabled: bool, cb_data: str, url: str | None = None) -> InlineKeyboardButton:
    key = "autoplay_on" if enabled else "autoplay_off"
    raw_text = "ᴀᴜᴛᴏᴘʟᴀʏ ᴏɴ" if enabled else "ᴀᴜᴛᴏᴘʟᴀʏ ᴏꜰꜰ"
    kwargs = {
        "text": _btn_text(raw_text, key),
        **_green_style(),
        **_btn_emoji_kwargs(key),
    }
    if url:
        kwargs["url"] = url
    else:
        kwargs["callback_data"] = cb_data
    return InlineKeyboardButton(**kwargs)


def _build_markup(chat_id: int, old_markup: InlineKeyboardMarkup | None, enabled: bool) -> InlineKeyboardMarkup:
    cb_data = f"SIMPLEAutoplay|{chat_id}"

    rows = []
    found = False
    if old_markup and getattr(old_markup, "inline_keyboard", None):
        for row in old_markup.inline_keyboard:
            new_row = []
            for btn in row:
                if btn.callback_data and btn.callback_data.startswith("SIMPLEAutoplay"):
                    new_row.append(_make_autoplay_button(enabled, cb_data, url=btn.url))
                    found = True
                else:
                    new_row.append(btn)
            rows.append(new_row)

    if not found:
        rows.insert(0, [_make_autoplay_button(enabled, cb_data)])

    return InlineKeyboardMarkup(rows)


async def _backup_watcher(chat_id: int, last_track: dict | None):
    if chat_id in _WATCHER_RUNNING:
        return
    _WATCHER_RUNNING.add(chat_id)
    try:
        await asyncio.sleep(2.5)
        if not is_autoplay_enabled(chat_id):
            return
        if db.get(chat_id):
            return
        if not await is_active_chat(chat_id):
            return
        LOGGER(__name__).info(f"[AUTOPLAY-BACKUP] Triggering backup autoplay for chat={chat_id}")
        await try_autoplay(chat_id, last_track or {})
    except Exception as e:
        LOGGER(__name__).warning(f"[AUTOPLAY-BACKUP] error in {chat_id}: {e}")
    finally:
        _WATCHER_RUNNING.discard(chat_id)


def schedule_autoplay_backup(chat_id: int, last_track: dict | None = None):
    try:
        asyncio.create_task(_backup_watcher(chat_id, last_track))
    except Exception:
        pass


@app.on_callback_query(filters.regex(r"^SIMPLEAutoplay") & ~BANNED_USERS, group=-1)
async def autoplay_toggle_callback(client, callback_query: CallbackQuery):
    data = callback_query.data or ""
    if "|" in data:
        try:
            chat_id = int(data.split("|", 1)[1])
        except Exception:
            chat_id = callback_query.message.chat.id if callback_query.message else 0
    else:
        chat_id = callback_query.message.chat.id if callback_query.message else 0

    new_state = set_autoplay_enabled(chat_id, not is_autoplay_enabled(chat_id))
    LOGGER(__name__).info(f"[AUTOPLAY] Button toggled chat={chat_id} -> {new_state}")

    try:
        if callback_query.message:
            await callback_query.message.edit_reply_markup(
                reply_markup=_build_markup(chat_id, callback_query.message.reply_markup, new_state)
            )
    except Exception:
        pass

    status_label = "ᴀᴜᴛᴏᴘʟᴀʏ ᴏɴ" if new_state else "ᴀᴜᴛᴏᴘʟᴀʏ ᴏꜰꜰ"
    try:
        await callback_query.answer(_clean_text(status_label), show_alert=False)
    except Exception:
        pass
