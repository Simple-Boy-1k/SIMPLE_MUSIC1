import asyncio
import re
import time

from pyrogram import enums, filters
from pyrogram.errors import FloodWait
from pyrogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

import config
from config import BANNED_USERS, OWNER_ID
from SIMPLE_MUSIC import LOGGER, app
from SIMPLE_MUSIC.utils.database import get_authuser_names
from SIMPLE_MUSIC.utils.stream.autoplay import (
    is_autoplay_enabled,
    set_autoplay_enabled,
)

GREEN_STYLE = enums.ButtonStyle.SUCCESS

# Har autoplay state ke liye alag-alag (unique) custom emoji IDs
AUTOPLAY_EMOJI_IDS = {
    "autoplay_on": "5773626993010546707",
    "autoplay_off": "5774077015388852135",
}

_LAST_EDIT_TS: dict[int, float] = {}
_FLOOD_UNTIL: dict[int, float] = {}
_PENDING_MARKUP: dict[int, tuple[CallbackQuery, InlineKeyboardMarkup]] = {}
_DEBOUNCE_TASKS: dict[int, asyncio.Task] = {}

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


def _extract_chat_id(callback_query: CallbackQuery) -> int:
    data = str(callback_query.data or "").strip()
    if "|" in data:
        raw_id = data.split("|", 1)[1].strip()
        try:
            return int(raw_id)
        except Exception:
            pass
    if callback_query.message and callback_query.message.chat:
        return int(callback_query.message.chat.id)
    return 0


def _player_button_state_and_text(chat_id: int) -> tuple[str, str]:
    enabled = is_autoplay_enabled(int(chat_id))
    key = "autoplay_on" if enabled else "autoplay_off"
    raw = "ᴀᴜᴛᴏᴘʟᴀʏ ᴏɴ" if enabled else "ᴀᴜᴛᴏᴘʟᴀʏ ᴏꜰꜰ"
    return key, _btn_text(raw, key)


def _make_autoplay_button(chat_id: int, cb_data: str, url: str | None = None) -> InlineKeyboardButton:
    key, btn_text = _player_button_state_and_text(chat_id)
    kwargs = {
        "text": btn_text,
        **_green_style(),
        **_btn_emoji_kwargs(key),
    }
    if url:
        kwargs["url"] = url
    else:
        kwargs["callback_data"] = cb_data
    return InlineKeyboardButton(**kwargs)


def _build_markup(chat_id: int, old_markup: InlineKeyboardMarkup | None) -> InlineKeyboardMarkup:
    cid = int(chat_id)
    cb_data = f"SIMPLEAutoplay|{cid}"
    rows = []
    found = False

    if old_markup and getattr(old_markup, "inline_keyboard", None):
        for row in old_markup.inline_keyboard:
            new_row = []
            for btn in row:
                cb = str(btn.callback_data or "")
                txt = _clean_text(btn.text or "").lower()
                if cb.startswith("SIMPLEAutoplay") or "ᴀᴜᴛᴏᴘʟᴀʏ" in txt or "autoplay" in txt:
                    new_row.append(_make_autoplay_button(cid, cb_data, url=btn.url))
                    found = True
                else:
                    new_row.append(btn)
            rows.append(new_row)

    if not found:
        rows.insert(0, [_make_autoplay_button(cid, cb_data)])

    return InlineKeyboardMarkup(rows)


async def _is_admin_or_auth(chat_id: int, user_id: int | None) -> bool:
    if not user_id or not chat_id:
        return False
    owner_ids = OWNER_ID if isinstance(OWNER_ID, (list, tuple, set)) else {OWNER_ID}
    if user_id in owner_ids:
        return True
    try:
        auth_names = await get_authuser_names(chat_id)
        if auth_names and str(user_id) in {str(x) for x in auth_names}:
            return True
    except Exception:
        pass
    try:
        member = await app.get_chat_member(chat_id, user_id)
        if member.status in (enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER):
            return True
    except Exception:
        pass
    return False


async def _flush_markup_later(chat_id: int, delay: float):
    try:
        await asyncio.sleep(max(0.1, delay))
        item = _PENDING_MARKUP.pop(chat_id, None)
        if not item:
            return
        cq, markup = item
        if time.monotonic() < _FLOOD_UNTIL.get(chat_id, 0.0) or not cq.message:
            return
        _LAST_EDIT_TS[chat_id] = time.monotonic()
        try:
            await cq.message.edit_reply_markup(reply_markup=markup)
        except FloodWait as e:
            wait_sec = float(getattr(e, "value", 25) or 25)
            _FLOOD_UNTIL[chat_id] = time.monotonic() + wait_sec + 1.0
        except Exception as e:
            LOGGER(__name__).warning(f"[AUTOPLAY] edit_reply_markup delayed error: {e}")
    finally:
        _DEBOUNCE_TASKS.pop(chat_id, None)


async def _safe_edit_markup(callback_query: CallbackQuery, chat_id: int, markup: InlineKeyboardMarkup):
    if not callback_query.message:
        return
    now = time.monotonic()
    flood_rem = _FLOOD_UNTIL.get(chat_id, 0.0) - now
    if flood_rem > 0:
        _PENDING_MARKUP[chat_id] = (callback_query, markup)
        if chat_id not in _DEBOUNCE_TASKS:
            _DEBOUNCE_TASKS[chat_id] = asyncio.create_task(
                _flush_markup_later(chat_id, min(flood_rem + 1.0, 30.0))
            )
        return

    _PENDING_MARKUP.pop(chat_id, None)
    _LAST_EDIT_TS[chat_id] = now
    try:
        await callback_query.message.edit_reply_markup(reply_markup=markup)
    except FloodWait as e:
        wait_sec = float(getattr(e, "value", 25) or 25)
        _FLOOD_UNTIL[chat_id] = time.monotonic() + wait_sec + 1.0
        _PENDING_MARKUP[chat_id] = (callback_query, markup)
        if chat_id not in _DEBOUNCE_TASKS:
            _DEBOUNCE_TASKS[chat_id] = asyncio.create_task(
                _flush_markup_later(chat_id, min(wait_sec + 1.0, 30.0))
            )
    except Exception as e:
        LOGGER(__name__).warning(f"[AUTOPLAY] edit_reply_markup error: {e}")


@app.on_callback_query(filters.regex(r"^SIMPLEAutoplay") & ~BANNED_USERS, group=-1)
async def autoplay_toggle_callback(client, callback_query: CallbackQuery):
    chat_id = _extract_chat_id(callback_query)
    user_id = callback_query.from_user.id if callback_query.from_user else None

    if not await _is_admin_or_auth(chat_id, user_id):
        try:
            await callback_query.answer("Only admins can use the autoplay button.", show_alert=True)
        except Exception:
            pass
        return

    new_state = set_autoplay_enabled(chat_id, not is_autoplay_enabled(chat_id))
    LOGGER(__name__).info(f"[AUTOPLAY] Toggled chat={chat_id} -> {new_state} by {user_id}")

    status_label = "ᴀᴜᴛᴏᴘʟᴀʏ ᴏɴ" if new_state else "ᴀᴜᴛᴏᴘʟᴀʏ ᴏꜰꜰ"
    try:
        await callback_query.answer(_clean_text(status_label), show_alert=False)
    except Exception:
        pass

    if callback_query.message:
        await _safe_edit_markup(
            callback_query,
            chat_id,
            _build_markup(chat_id, callback_query.message.reply_markup),
        )
