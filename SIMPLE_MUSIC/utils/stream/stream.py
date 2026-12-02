# -----------------------------------------------
# 🔸 SIMPLE MUSIC Project - ULTRA FAST EDITION
# 🔹 Developed & Maintained by: Simple Boy (https://github.com/Simple-Boy-1k)
# 📅 Copyright © 2026 – All Rights Reserved
# -----------------------------------------------
import asyncio
import html
import re
from typing import Union

from pyrogram import enums
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import config
from SIMPLE_MUSIC import YouTube, app
from SIMPLE_MUSIC.core.call import SIMPLE
from SIMPLE_MUSIC.misc import db
from SIMPLE_MUSIC.utils.database import add_active_video_chat, is_active_chat
from SIMPLE_MUSIC.utils.exceptions import AssistantErr
from SIMPLE_MUSIC.utils.inline import aq_markup, close_markup, stream_markup
from SIMPLE_MUSIC.utils.pastebin import SIMPLEBin
from SIMPLE_MUSIC.utils.stream.queue import put_queue, put_queue_index

try:
    from SIMPLE_MUSIC.utils.stream.autoplay import record_played as _record_played
except Exception:
    _record_played = None

_BTN_STYLE_ENUM = getattr(enums, "ButtonStyle", None)
GREEN_STYLE = getattr(_BTN_STYLE_ENUM, "SUCCESS", None) if _BTN_STYLE_ENUM is not None else None

# Stream cards ke buttons ke liye unique custom emoji IDs
STREAM_EMOJI_IDS = {
    "autoplay": "5260726538302660868",
    "resume": "5298827659135243173",
    "pause": "5890925363067886150",
    "skip": "5938215362473496448",
    "stop": "5258267368877989660",
    "close": "5258093637450866522",
    "default": "5773626993010546707",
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


def _clean_text(text: str) -> str:
    cleaned = _NORMAL_EMOJI_RE.sub("", str(text or "")).strip()
    return re.sub(r"\s{2,}", " ", cleaned)


def _pick_emoji_key(btn: InlineKeyboardButton) -> str:
    cb = str(getattr(btn, "callback_data", "") or "").lower()
    txt = _clean_text(getattr(btn, "text", "") or "").lower()
    if "autoplay" in cb or "ᴀᴜᴛᴏᴘʟᴀʏ" in txt or "autoplay" in txt:
        return "autoplay"
    if "resume" in cb or "ʀᴇsᴜᴍᴇ" in txt:
        return "resume"
    if "pause" in cb or "ᴘᴀᴜsᴇ" in txt:
        return "pause"
    if "skip" in cb or "sᴋɪᴘ" in txt:
        return "skip"
    if "stop" in cb or "end" in cb or "sᴛᴏᴘ" in txt:
        return "stop"
    if "close" in cb or "ᴄʟᴏsᴇ" in txt:
        return "close"
    return "default"


def _btn_emoji_kwargs(key: str) -> dict:
    raw_id = STREAM_EMOJI_IDS.get(key) or STREAM_EMOJI_IDS.get("default")
    if not raw_id or not str(raw_id).strip().isdigit():
        return {}
    s_id = str(raw_id).strip()
    for attr in _detect_btn_emoji_attrs():
        if attr == "icon_custom_emoji_id":
            return {attr: s_id}
        return {attr: int(s_id)}
    return {}


def _green_style() -> dict:
    if getattr(config, "BUTTON_COLOUR", True) and GREEN_STYLE is not None:
        init_fn = getattr(InlineKeyboardButton, "__init__", None)
        varnames = getattr(getattr(init_fn, "__code__", None), "co_varnames", ())
        if "style" in varnames:
            return {"style": GREEN_STYLE}
    return {}


def _style_inline_markup(markup_or_rows) -> InlineKeyboardMarkup:
    if isinstance(markup_or_rows, InlineKeyboardMarkup):
        rows = markup_or_rows.inline_keyboard or []
    else:
        rows = markup_or_rows or []

    styled_rows = []
    for row in rows:
        new_row = []
        for btn in row:
            key = _pick_emoji_key(btn)
            cleaned_txt = _clean_text(getattr(btn, "text", "") or "") or " "
            kwargs = {
                "text": cleaned_txt,
                **_green_style(),
                **_btn_emoji_kwargs(key),
            }
            if getattr(btn, "url", None):
                kwargs["url"] = btn.url
            elif getattr(btn, "callback_data", None):
                kwargs["callback_data"] = btn.callback_data
            else:
                new_row.append(btn)
                continue
            new_row.append(InlineKeyboardButton(**kwargs))
        styled_rows.append(new_row)

    return InlineKeyboardMarkup(styled_rows)


def _mark_played(chat_id: int, vidid: str):
    if _record_played is not None and vidid:
        try:
            _record_played(chat_id, vidid)
        except Exception:
            pass


def _to_sc(text: str) -> str:
    mapping = {
        "a": "ᴀ", "b": "ʙ", "c": "ᴄ", "d": "ᴅ", "e": "ᴇ", "f": "ꜰ", "g": "ɢ", "h": "ʜ", "i": "ɪ", "j": "ᴊ",
        "k": "ᴋ", "l": "ʟ", "m": "ᴍ", "n": "ɴ", "o": "ᴏ", "p": "ᴘ", "q": "ǫ", "r": "ʀ", "s": "s", "t": "ᴛ",
        "u": "ᴜ", "v": "ᴠ", "w": "ᴡ", "x": "x", "y": "ʏ", "z": "ᴢ",
        "A": "ᴀ", "B": "ʙ", "C": "ᴄ", "D": "ᴅ", "E": "ᴇ", "F": "ꜰ", "G": "ɢ", "H": "ʜ", "I": "ɪ", "J": "ᴊ",
        "K": "ᴋ", "L": "ʟ", "M": "ᴍ", "N": "ɴ", "O": "ᴏ", "P": "ᴘ", "Q": "ǫ", "R": "ʀ", "S": "s", "T": "ᴛ",
        "U": "ᴜ", "V": "ᴠ", "W": "ᴡ", "X": "x", "Y": "ʏ", "Z": "ᴢ",
    }
    return "".join(mapping.get(c, c) for c in str(text or ""))


def _esc(val) -> str:
    return html.escape(_clean_text(val))


def _get_bot_username() -> str:
    me = getattr(app, "me", None)
    username = getattr(me, "username", None) or getattr(app, "username", None) or getattr(config, "BOT_USERNAME", "")
    return str(username or "").lstrip("@").strip()


def _build_now_playing_text(title: str, duration_min: str, user_name: str, link_url: str) -> str:
    clean_title = _clean_text(title or "Track").title()[:28]
    music_name = html.escape(clean_title)
    safe_dur = _esc(duration_min or "00:00")
    safe_link = html.escape(str(link_url or ""))
    safe_user = _clean_text(user_name or "User")
    return (
        f"❖ <b>{_to_sc('NOW PLAYING')}:</b> <a href=\"{safe_link}\">{music_name}</a>\n"
        f"❖ <b>{_to_sc('DURATION')}:</b> <code>{safe_dur}</code>\n"
        f"❖ <b>{_to_sc('REQUESTED BY')}:</b> {safe_user}"
    )


def _build_queue_added_text(position: int, title: str, duration_min: str, user_name: str) -> str:
    clean_title = _clean_text(title or "Track").title()[:27]
    music_name = html.escape(clean_title)
    safe_dur = _esc(duration_min or "00:00")
    safe_user = _clean_text(user_name or "User")
    return (
        f"❖ <b>{_to_sc('ADDED TO QUEUE')} #{_esc(position)}</b>\n"
        f"❖ <b>{_to_sc('TITLE')}:</b> {music_name}\n"
        f"❖ <b>{_to_sc('DURATION')}:</b> <code>{safe_dur}</code>\n"
        f"❖ <b>{_to_sc('BY')}:</b> {safe_user}"
    )


async def _send_stream_card(original_chat_id, vidid, title, duration_min, user_name, chat_id, _):
    """Send text-only now-playing card without YouTube thumbnail/photo"""
    try:
        button = _style_inline_markup(stream_markup(_, chat_id))
        bot_username = _get_bot_username()
        info_url = (
            f"https://t.me/{bot_username}?start=info_{vidid}"
            if bot_username
            else (getattr(config, "SUPPORT_CHAT", None) or "https://t.me")
        )
        text = _build_now_playing_text(title, duration_min, user_name, info_url)
        run = await app.send_message(
            chat_id=original_chat_id,
            text=text,
            reply_markup=button,
            disable_web_page_preview=True,
        )
        if db.get(chat_id):
            db[chat_id][0]["mystic"] = run
            db[chat_id][0]["markup"] = "stream"
    except Exception:
        pass


async def stream(
    _,
    mystic,
    user_id,
    result,
    chat_id,
    user_name,
    original_chat_id,
    video: Union[bool, str] = None,
    streamtype: Union[bool, str] = None,
    spotify: Union[bool, str] = None,
    forceplay: Union[bool, str] = None,
):
    if not result:
        return
    if forceplay:
        await SIMPLE.force_stop_stream(chat_id)

    if streamtype == "playlist":
        msg = f"{_clean_text(_['play_19'])}\n\n"
        count = 0
        position = 0
        for search in result:
            if int(count) == config.PLAYLIST_FETCH_LIMIT:
                continue
            try:
                (
                    title,
                    duration_min,
                    duration_sec,
                    thumbnail,
                    vidid,
                ) = await YouTube.details(search, False if spotify else True)
            except Exception:
                continue
            if str(duration_min) == "None":
                continue
            if duration_sec > config.DURATION_LIMIT:
                continue
            if await is_active_chat(chat_id):
                await put_queue(
                    chat_id,
                    original_chat_id,
                    f"vid_{vidid}",
                    title,
                    duration_min,
                    user_name,
                    vidid,
                    user_id,
                    "video" if video else "audio",
                )
                position = len(db.get(chat_id) or []) - 1
                count += 1
                msg += f"{count}. {_clean_text(title)[:70]}\n"
                msg += f"{_clean_text(_['play_20'])} {position}\n\n"
            else:
                if not forceplay:
                    db[chat_id] = []
                status = True if video else None
                try:
                    file_path = await YouTube.stream_link(vidid, video=status, videoid=True)
                    direct = True
                except Exception:
                    try:
                        file_path, direct = await YouTube.download(
                            vidid, mystic, video=status, videoid=True
                        )
                    except Exception:
                        raise AssistantErr(_["play_14"])
                await SIMPLE.join_call(
                    chat_id,
                    original_chat_id,
                    file_path,
                    video=status,
                    image=None,
                )
                await put_queue(
                    chat_id,
                    original_chat_id,
                    file_path if direct else f"vid_{vidid}",
                    title,
                    duration_min,
                    user_name,
                    vidid,
                    user_id,
                    "video" if video else "audio",
                    forceplay=forceplay,
                )
                _mark_played(chat_id, vidid)
                asyncio.create_task(
                    _send_stream_card(
                        original_chat_id, vidid, title, duration_min, user_name, chat_id, _
                    )
                )
        if count == 0:
            return
        else:
            link = await SIMPLEBin(msg)
            upl = _style_inline_markup(close_markup(_))
            return await app.send_message(
                chat_id=original_chat_id,
                text=(
                    f"❖ <b>{_to_sc('PLAYLIST ADDED')}</b>\n"
                    f"❖ <b>{_to_sc('POSITION')}:</b> <code>{_esc(position)}</code>\n"
                    f"❖ <b>{_to_sc('LIST')}:</b> <a href=\"{html.escape(str(link))}\">{_to_sc('VIEW TRACKS')}</a>"
                ),
                reply_markup=upl,
                disable_web_page_preview=True,
            )

    elif streamtype == "youtube":
        vidid = result["vidid"]
        title = (result["title"]).title()
        duration_min = result["duration_min"]
        status = True if video else None

        try:
            file_path = await YouTube.stream_link(vidid, video=status, videoid=True)
            direct = True
        except Exception:
            try:
                file_path, direct = await YouTube.download(
                    vidid, mystic, videoid=True, video=status
                )
            except Exception:
                raise AssistantErr(_["play_14"])

        if await is_active_chat(chat_id):
            await put_queue(
                chat_id,
                original_chat_id,
                file_path if direct else f"vid_{vidid}",
                title,
                duration_min,
                user_name,
                vidid,
                user_id,
                "video" if video else "audio",
            )
            position = len(db.get(chat_id) or []) - 1
            button = _style_inline_markup(aq_markup(_, chat_id))
            await app.send_message(
                chat_id=original_chat_id,
                text=_build_queue_added_text(position, title, duration_min, user_name),
                reply_markup=button,
                disable_web_page_preview=True,
            )
        else:
            if not forceplay:
                db[chat_id] = []

            await SIMPLE.join_call(
                chat_id,
                original_chat_id,
                file_path,
                video=status,
                image=None,
            )
            await put_queue(
                chat_id,
                original_chat_id,
                file_path if direct else f"vid_{vidid}",
                title,
                duration_min,
                user_name,
                vidid,
                user_id,
                "video" if video else "audio",
                forceplay=forceplay,
            )
            _mark_played(chat_id, vidid)
            asyncio.create_task(
                _send_stream_card(
                    original_chat_id, vidid, title, duration_min, user_name, chat_id, _
                )
            )

    elif streamtype == "soundcloud":
        file_path = result["filepath"]
        title = result["title"]
        duration_min = result["duration_min"]
        if await is_active_chat(chat_id):
            await put_queue(
                chat_id,
                original_chat_id,
                file_path,
                title,
                duration_min,
                user_name,
                streamtype,
                user_id,
                "audio",
            )
            position = len(db.get(chat_id) or []) - 1
            button = _style_inline_markup(aq_markup(_, chat_id))
            await app.send_message(
                chat_id=original_chat_id,
                text=_build_queue_added_text(position, title, duration_min, user_name),
                reply_markup=button,
                disable_web_page_preview=True,
            )
        else:
            if not forceplay:
                db[chat_id] = []
            await SIMPLE.join_call(chat_id, original_chat_id, file_path, video=None)
            await put_queue(
                chat_id,
                original_chat_id,
                file_path,
                title,
                duration_min,
                user_name,
                streamtype,
                user_id,
                "audio",
                forceplay=forceplay,
            )
            button = _style_inline_markup(stream_markup(_, chat_id))
            run = await app.send_message(
                chat_id=original_chat_id,
                text=_build_now_playing_text(
                    title,
                    duration_min,
                    user_name,
                    getattr(config, "SUPPORT_CHAT", None) or "https://t.me",
                ),
                reply_markup=button,
                disable_web_page_preview=True,
            )
            db[chat_id][0]["mystic"] = run
            db[chat_id][0]["markup"] = "tg"

    elif streamtype == "telegram":
        file_path = result["path"]
        link = result["link"]
        title = (result["title"]).title()
        duration_min = result["dur"]
        status = True if video else None
        if await is_active_chat(chat_id):
            await put_queue(
                chat_id,
                original_chat_id,
                file_path,
                title,
                duration_min,
                user_name,
                streamtype,
                user_id,
                "video" if video else "audio",
            )
            position = len(db.get(chat_id) or []) - 1
            button = _style_inline_markup(aq_markup(_, chat_id))
            await app.send_message(
                chat_id=original_chat_id,
                text=_build_queue_added_text(position, title, duration_min, user_name),
                reply_markup=button,
                disable_web_page_preview=True,
            )
        else:
            if not forceplay:
                db[chat_id] = []
            await SIMPLE.join_call(chat_id, original_chat_id, file_path, video=status)
            await put_queue(
                chat_id,
                original_chat_id,
                file_path,
                title,
                duration_min,
                user_name,
                streamtype,
                user_id,
                "video" if video else "audio",
                forceplay=forceplay,
            )
            if video:
                await add_active_video_chat(chat_id)
            button = _style_inline_markup(stream_markup(_, chat_id))
            run = await app.send_message(
                chat_id=original_chat_id,
                text=_build_now_playing_text(title, duration_min, user_name, link),
                reply_markup=button,
                disable_web_page_preview=True,
            )
            db[chat_id][0]["mystic"] = run
            db[chat_id][0]["markup"] = "tg"

    elif streamtype == "live":
        link = result["link"]
        vidid = result["vidid"]
        title = (result["title"]).title()
        duration_min = "Live Track"
        status = True if video else None
        if await is_active_chat(chat_id):
            await put_queue(
                chat_id,
                original_chat_id,
                f"live_{vidid}",
                title,
                duration_min,
                user_name,
                vidid,
                user_id,
                "video" if video else "audio",
            )
            position = len(db.get(chat_id) or []) - 1
            button = _style_inline_markup(aq_markup(_, chat_id))
            await app.send_message(
                chat_id=original_chat_id,
                text=_build_queue_added_text(position, title, duration_min, user_name),
                reply_markup=button,
                disable_web_page_preview=True,
            )
        else:
            if not forceplay:
                db[chat_id] = []
            n, file_path = await YouTube.video(link)
            if n == 0:
                raise AssistantErr(_["str_3"])
            await SIMPLE.join_call(
                chat_id,
                original_chat_id,
                file_path,
                video=status,
                image=None,
            )
            await put_queue(
                chat_id,
                original_chat_id,
                f"live_{vidid}",
                title,
                duration_min,
                user_name,
                vidid,
                user_id,
                "video" if video else "audio",
                forceplay=forceplay,
            )
            _mark_played(chat_id, vidid)
            asyncio.create_task(
                _send_stream_card(
                    original_chat_id, vidid, title, duration_min, user_name, chat_id, _
                )
            )

    elif streamtype == "index":
        link = result
        title = "Index or M3U8 Link"
        duration_min = "00:00"
        if await is_active_chat(chat_id):
            await put_queue_index(
                chat_id,
                original_chat_id,
                "index_url",
                title,
                duration_min,
                user_name,
                link,
                "video" if video else "audio",
            )
            position = len(db.get(chat_id) or []) - 1
            button = _style_inline_markup(aq_markup(_, chat_id))
            await mystic.edit_text(
                text=_build_queue_added_text(position, title, duration_min, user_name),
                reply_markup=button,
            )
        else:
            if not forceplay:
                db[chat_id] = []
            await SIMPLE.join_call(
                chat_id,
                original_chat_id,
                link,
                video=True if video else None,
            )
            await put_queue_index(
                chat_id,
                original_chat_id,
                "index_url",
                title,
                duration_min,
                user_name,
                link,
                "video" if video else "audio",
                forceplay=forceplay,
            )
            button = _style_inline_markup(stream_markup(_, chat_id))
            run = await app.send_message(
                chat_id=original_chat_id,
                text=_build_now_playing_text(title, duration_min, user_name, link),
                reply_markup=button,
                disable_web_page_preview=True,
            )
            db[chat_id][0]["mystic"] = run
            db[chat_id][0]["markup"] = "tg"
