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
import html
import re

from pyrogram import Client, enums, filters
from pyrogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

import config
from config import OWNER_ID
from SIMPLE_MUSIC import app

GREEN_STYLE = enums.ButtonStyle.SUCCESS

# Har button ke liye alag-alag (unique) custom emoji IDs
VC_WATCHER_EMOJI_IDS = {
    "join_vc": "5134202243486057363",
    "add_me": "5172447776205702031",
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
    raw_id = VC_WATCHER_EMOJI_IDS.get(key)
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
    s_id = str(VC_WATCHER_EMOJI_IDS.get(key)).strip()
    for attr in _detect_btn_emoji_attrs():
        if attr == "icon_custom_emoji_id":
            return {attr: s_id}
        return {attr: int(s_id)}
    return {}


def _green_style():
    if getattr(config, "BUTTON_COLOUR", False):
        return {"style": GREEN_STYLE}
    return {}


def _make_green_url_button(text: str, url: str, key: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(
        text=_btn_text(text, key),
        url=url,
        **_green_style(),
        **_btn_emoji_kwargs(key),
    )


def to_small_caps(text: str) -> str:
    if not text:
        return ""
    mapping = {
        "a": "ᴀ", "b": "ʙ", "c": "ᴄ", "d": "ᴅ", "e": "ᴇ", "f": "ꜰ", "g": "ɢ", "h": "ʜ", "i": "ɪ", "j": "ᴊ",
        "k": "ᴋ", "l": "ʟ", "m": "ᴍ", "n": "ɴ", "o": "ᴏ", "p": "ᴘ", "q": "ǫ", "r": "ʀ", "s": "s", "t": "ᴛ",
        "u": "ᴜ", "v": "ᴠ", "w": "ᴡ", "x": "x", "y": "ʏ", "z": "ᴢ",
        "A": "ᴀ", "B": "ʙ", "C": "ᴄ", "D": "ᴅ", "E": "ᴇ", "F": "ꜰ", "G": "ɢ", "H": "ʜ", "I": "ɪ", "J": "ᴊ",
        "K": "ᴋ", "L": "ʟ", "M": "ᴍ", "N": "ɴ", "O": "ᴏ", "P": "ᴘ", "Q": "ǫ", "R": "ʀ", "S": "s", "T": "ᴛ",
        "U": "ᴜ", "V": "ᴠ", "W": "ᴡ", "X": "x", "Y": "ʏ", "Z": "ᴢ",
    }
    return "".join(mapping.get(c, c) for c in str(text))


def _format_duration_hms(seconds: int | None) -> str:
    sec = max(0, int(seconds or 0))
    hours, rem = divmod(sec, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours}h {minutes:02d}m {secs:02d}s"


async def _get_add_bot_url(client: Client, fallback_user_id: int = 0) -> str:
    try:
        me = client.me or await client.get_me()
        bot_username = getattr(me, "username", None)
    except Exception:
        bot_username = getattr(app, "username", None)

    if bot_username:
        return f"https://t.me/{bot_username}?startgroup=true"
    return f"tg://user?id={fallback_user_id}" if fallback_user_id else "https://t.me"


def _get_vc_link(chat_id: int) -> str:
    clean_id = str(chat_id).replace("-100", "").lstrip("-")
    return f"https://t.me/c/{clean_id}/1?videochat"


# Automatic VC Service Watcher (sirf ek card bhejega, koi duplicate ya auto-delete nahi)
@app.on_message(filters.group, group=-1)
async def universal_vc_service_watcher(client: Client, message: Message):
    # 1. VC Started
    if getattr(message, "video_chat_started", None) is not None:
        raw_title = _clean_text(getattr(message.chat, "title", None) or "Group")
        group_title = html.escape(to_small_caps(raw_title))
        final_text = (
            "<blockquote>"
            "<b>#ᴠᴏɪᴄᴇ_ᴄʜᴀᴛ_ꜱᴛᴀʀᴛᴇᴅ</b>\n"
            f"<b>❖ {to_small_caps('ɢʀᴏᴜᴩ')}:</b> {group_title}\n"
            f"<b>❖ {to_small_caps('ᴠᴏɪᴄᴇ ᴄʜᴀᴛ ɪꜱ ɴᴏᴡ ʟɪᴠᴇ!')}</b>\n"
            f"<b>❖ {to_small_caps('ᴛᴀʙ ʙᴇʟᴏᴡ ᴛᴏ ᴊᴏɪɴ')}</b>"
            "</blockquote>"
        )
        add_bot_url = await _get_add_bot_url(
            client,
            getattr(message.from_user, "id", 0),
        )
        vc_link = _get_vc_link(message.chat.id)
        reply_markup = InlineKeyboardMarkup(
            [
                [
                    _make_green_url_button("ᴊᴏɪɴ ᴠᴄ", vc_link, "join_vc"),
                    _make_green_url_button("ᴀᴅᴅ ᴍᴇ", add_bot_url, "add_me"),
                ]
            ]
        )
        try:
            await client.send_message(
                chat_id=message.chat.id,
                text=final_text,
                reply_markup=reply_markup,
                disable_web_page_preview=True,
                reply_to_message_id=message.id,
            )
        except Exception:
            await client.send_message(
                chat_id=message.chat.id,
                text=final_text,
                reply_markup=reply_markup,
                disable_web_page_preview=True,
            )
        return

    # 2. VC Ended
    if getattr(message, "video_chat_ended", None) is not None:
        raw_title = _clean_text(getattr(message.chat, "title", None) or "Group")
        group_title = html.escape(to_small_caps(raw_title))
        ended_obj = message.video_chat_ended
        duration_text = _format_duration_hms(getattr(ended_obj, "duration", 0))

        final_text = (
            "<blockquote>"
            "<b>#ᴠᴏɪᴄᴇ_ᴄʜᴀᴛ_ᴇɴᴅᴇᴅ</b>\n"
            f"<b>❖ {to_small_caps('ᴅᴜʀᴀᴛɪᴏɴ')}:</b> {duration_text}\n"
            f"<b>❖ {to_small_caps('ɢʀᴏᴜᴩ')}:</b> {group_title}\n"
            f"<b>❖ {to_small_caps('ᴛʜᴇ ᴠᴏɪᴄᴇ ᴄʜᴀᴛ ʜᴀꜱ ʙᴇᴇɴ ᴇɴᴅᴇᴅ.')}</b>"
            "</blockquote>"
        )
        add_bot_url = await _get_add_bot_url(
            client,
            getattr(message.from_user, "id", 0),
        )
        reply_markup = InlineKeyboardMarkup(
            [
                [
                    _make_green_url_button("ᴀᴅᴅ ᴍᴇ", add_bot_url, "add_me"),
                ]
            ]
        )
        try:
            await client.send_message(
                chat_id=message.chat.id,
                text=final_text,
                reply_markup=reply_markup,
                disable_web_page_preview=True,
                reply_to_message_id=message.id,
            )
        except Exception:
            await client.send_message(
                chat_id=message.chat.id,
                text=final_text,
                reply_markup=reply_markup,
                disable_web_page_preview=True,
            )
        return

    # 3. VC Members Invited
    invited_obj = getattr(message, "video_chat_members_invited", None)
    if invited_obj is not None:
        users = getattr(invited_obj, "users", None) or []
        if not users:
            return

        if message.from_user:
            inviter_id = message.from_user.id
            inviter_clean = _clean_text(message.from_user.first_name or "Member")
            inviter_name = html.escape(to_small_caps(inviter_clean))
            inviter_mention = f'<a href="tg://user?id={inviter_id}">{inviter_name}</a>'
        elif getattr(message, "sender_chat", None):
            inviter_id = 0
            s_clean = _clean_text(message.sender_chat.title or "Admin")
            s_title = html.escape(to_small_caps(s_clean))
            inviter_mention = f"<b>{s_title}</b>"
        else:
            inviter_id = 0
            inviter_mention = f"<b>{to_small_caps('SOMEONE')}</b>"

        invited_users_list = []
        for user in users:
            try:
                uid = getattr(user, "id", None)
                if not uid:
                    continue
                u_clean = _clean_text(getattr(user, "first_name", None) or f"User {uid}")
                uname = html.escape(to_small_caps(u_clean))
                invited_users_list.append(f'<a href="tg://user?id={uid}">{uname}</a>')
            except Exception:
                continue

        if not invited_users_list:
            return

        invited_members = ", ".join(invited_users_list)
        raw_title = _clean_text(getattr(message.chat, "title", None) or "Group")
        group_title = html.escape(to_small_caps(raw_title))

        final_text = (
            "<blockquote>"
            f"<b>❖ {inviter_mention}</b>\n"
            f"<b>{to_small_caps('ɪɴᴠɪᴛᴇᴅ')}</b>\n"
            f"<b>❖ {invited_members}</b>\n"
            f"<b>❖ {to_small_caps('ɢʀᴏᴜᴩ')}:</b> {group_title}\n"
            f"<b>❖ {to_small_caps('ᴛᴀʙ ʙᴇʟᴏᴡ ᴛᴏ ᴊᴏɪɴ')}</b>"
            "</blockquote>"
        )

        add_bot_url = await _get_add_bot_url(client, inviter_id)
        reply_markup = InlineKeyboardMarkup(
            [
                [
                    _make_green_url_button("ᴀᴅᴅ ᴍᴇ", add_bot_url, "add_me"),
                ]
            ]
        )

        try:
            await client.send_message(
                chat_id=message.chat.id,
                text=final_text,
                reply_markup=reply_markup,
                disable_web_page_preview=True,
                reply_to_message_id=message.id,
            )
        except Exception:
            await client.send_message(
                chat_id=message.chat.id,
                text=final_text,
                reply_markup=reply_markup,
                disable_web_page_preview=True,
            )


# Math Command
@app.on_message(filters.command("math"))
async def calculate_math(client: Client, message: Message):
    if len(message.command) < 2:
        return await message.reply_text(
            "❖ Usage:\n`/math 2+2`",
            quote=True,
        )

    expression = message.text.split(None, 1)[1]

    try:
        result = eval(expression, {"__builtins__": {}})
        response = f"❖ **Result:** `{result}`"
    except Exception:
        response = "❖ **Invalid expression**"

    await message.reply_text(response, quote=True)


# Leave Group Command
@app.on_message(filters.command("leavegroup") & filters.user(OWNER_ID))
async def bot_leave(client: Client, message: Message):
    chat_id = message.chat.id
    text = "sᴜᴄᴄᴇssғᴜʟʟʏ   ʟᴇғᴛ  !!."
    await message.reply_text(text)
    await client.leave_chat(chat_id=chat_id, delete=True)
