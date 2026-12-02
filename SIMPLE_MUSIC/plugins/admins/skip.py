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
import asyncio
import html

from pyrogram import filters
from pyrogram.types import InlineKeyboardMarkup, Message

import config
from config import BANNED_USERS
from SIMPLE_MUSIC import LOGGER, YouTube, app
from SIMPLE_MUSIC.core.call import SIMPLE
from SIMPLE_MUSIC.misc import db
from SIMPLE_MUSIC.utils.database import get_loop
from SIMPLE_MUSIC.utils.decorators import AdminRightsCheck
from SIMPLE_MUSIC.utils.inline import close_markup, stream_markup
from SIMPLE_MUSIC.utils.stream.autoclear import auto_clean

try:
    from SIMPLE_MUSIC.utils.stream.autoplay import suppress_autoplay_on_skip
except Exception:
    suppress_autoplay_on_skip = None

try:
    from SIMPLE_MUSIC.utils.stream.history import record_played
except Exception:
    record_played = None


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
    return html.escape(str(val or ""))


def _format_skip_now_playing(link_url: str, title: str, duration_min: str, user_name: str) -> str:
    music_name = _esc(str(title or "Track").title()[:28])
    safe_dur = _esc(duration_min or "00:00")
    safe_link = _esc(link_url)
    return (
        f"🥀 <b>{_to_sc('SKIPPED & NOW PLAYING')}:</b> <a href=\"{safe_link}\">{music_name}</a>\n"
        f"⏳ <b>{_to_sc('DURATION')}:</b> <code>{safe_dur}</code>\n"
        f"👤 <b>{_to_sc('REQUESTED BY')}:</b> {user_name}"
    )


def _mark_skip_suppressed(chat_id: int, seconds: float = 8.0):
    if suppress_autoplay_on_skip is not None:
        try:
            suppress_autoplay_on_skip(chat_id, seconds=seconds)
        except Exception:
            pass


def _is_autoplay_entry(entry) -> bool:
    return isinstance(entry, dict) and str(entry.get("by") or "") == "ᴀᴜᴛᴏᴘʟᴀʏ"


async def _send_next_card(chat_id: int, message: Message, _, caption: str):
    button = stream_markup(_, chat_id)
    return await message.reply_text(
        text=caption,
        reply_markup=InlineKeyboardMarkup(button),
    )


async def _handle_queue_empty(message: Message, _, chat_id: int, popped=None):
    _mark_skip_suppressed(chat_id, seconds=8.0)

    user_mention = message.from_user.mention if message.from_user else "Admin"
    chat_title = _esc(message.chat.title or "Group")
    stop_text = (
        f"🥀 <b>{_to_sc('QUEUE ENDED & STREAM STOPPED')}</b>\n"
        f"👤 <b>{_to_sc('BY')}:</b> {user_mention}\n"
        f"💬 <b>{_to_sc('GROUP')}:</b> {_to_sc(chat_title)}"
    )

    try:
        await message.reply_text(
            text=stop_text,
            reply_markup=close_markup(_),
        )
    except Exception as e:
        LOGGER(__name__).warning(f"[SKIP] stop reply error: {e}")

    try:
        await SIMPLE.stop_stream(chat_id)
    except Exception as e:
        LOGGER(__name__).error(f"[SKIP] stop_stream error: {e}")


@app.on_message(
    filters.command(["skip", "cskip", "next", "cnext"]) & filters.group & ~BANNED_USERS
)
@AdminRightsCheck
async def skip(cli, message: Message, _, chat_id):
    _mark_skip_suppressed(chat_id, seconds=8.0)

    check = db.get(chat_id)
    if not check:
        await _handle_queue_empty(message, _, chat_id, None)
        return

    current_track = check[0] if len(check) > 0 else {}
    if _is_autoplay_entry(current_track) and len(check) <= 1:
        popped = check.pop(0)
        try:
            asyncio.create_task(auto_clean(popped))
        except Exception as e:
            LOGGER(__name__).warning(f"[SKIP] auto_clean warning: {e}")
        await _handle_queue_empty(message, _, chat_id, popped)
        return

    if len(message.command) >= 2:
        loop = await get_loop(chat_id)
        if loop != 0:
            return await message.reply_text(
                f"🥀 <b>{_to_sc('DISABLE LOOP MODE FIRST BEFORE SKIPPING MULTIPLE TRACKS.')}</b>"
            )

        state = message.text.split(None, 1)[1].strip()
        if not state.isnumeric():
            return await message.reply_text(
                f"🥀 <b>{_to_sc('PLEASE PROVIDE A VALID TRACK NUMBER')}</b> <code>/skip 2</code>"
            )

        state = int(state)
        count = len(check)
        if count <= 2:
            return await message.reply_text(
                f"🥀 <b>{_to_sc('NOT ENOUGH TRACKS IN QUEUE TO SKIP MULTIPLE SONGS.')}</b>"
            )

        max_skip = count - 1
        if not (1 <= state <= max_skip):
            return await message.reply_text(
                f"🥀 <b>{_to_sc('CHOOSE A NUMBER BETWEEN 1 AND')} {_esc(max_skip)}.</b>"
            )

        last_popped = None
        for _ in range(state):
            if len(check) <= 1:
                break
            popped = check.pop(0)
            last_popped = popped
            if popped:
                try:
                    asyncio.create_task(auto_clean(popped))
                except Exception as e:
                    LOGGER(__name__).warning(f"[SKIP] auto_clean warning: {e}")

        if not check:
            await _handle_queue_empty(message, _, chat_id, last_popped)
            return

    else:
        if len(check) <= 1:
            popped = check.pop(0)
            try:
                asyncio.create_task(auto_clean(popped))
            except Exception as e:
                LOGGER(__name__).warning(f"[SKIP] auto_clean warning: {e}")
            await _handle_queue_empty(message, _, chat_id, popped)
            return

        popped = check.pop(0)
        try:
            asyncio.create_task(auto_clean(popped))
        except Exception as e:
            LOGGER(__name__).warning(f"[SKIP] auto_clean warning: {e}")

    if not check:
        await _handle_queue_empty(message, _, chat_id)
        return

    next_track = check[0]
    queued = next_track.get("file")
    title = str(next_track.get("title") or "Track").title()
    user = next_track.get("by") or "User"
    streamtype = next_track.get("streamtype")
    videoid = next_track.get("vidid")

    if not queued:
        LOGGER(__name__).error(f"[SKIP] Missing 'file' in next_track for {chat_id}")
        return await message.reply_text(
            f"🥀 <b>{_to_sc('FAILED TO SWITCH STREAM.')}</b>"
        )

    if record_played is not None and videoid and videoid not in ("telegram", "soundcloud"):
        try:
            record_played(chat_id, videoid)
        except Exception as e:
            LOGGER(__name__).warning(f"[SKIP] record_played warning: {e}")

    status = True if str(streamtype) == "video" else None
    next_track["played"] = 0
    exis = next_track.get("old_dur")
    if exis:
        next_track["dur"] = exis
        next_track["seconds"] = next_track.get("old_second", 0)
        next_track["speed_path"] = None
        next_track["speed"] = 1.0

    queued_str = str(queued)
    bot_username = getattr(app, "username", None) or ""
    info_link = (
        f"https://t.me/{bot_username}?start=info_{videoid}"
        if bot_username
        else (getattr(config, "SUPPORT_CHAT", None) or "https://t.me")
    )
    dur_text = next_track.get("dur", "00:00")

    if "live_" in queued_str:
        n, link = await YouTube.video(videoid, True)
        if n == 0 or not link:
            return await message.reply_text(
                f"🥀 <b>{_to_sc('FAILED TO FETCH LIVE STREAM FOR')} {_esc(title)}.</b>"
            )
        try:
            await SIMPLE.skip_stream(chat_id, link, video=status, image=None)
        except Exception as e:
            LOGGER(__name__).error(f"[SKIP] live skip_stream error: {e}")
            return await message.reply_text(
                f"🥀 <b>{_to_sc('FAILED TO SWITCH STREAM.')}</b>"
            )

        run = await _send_next_card(
            chat_id=chat_id,
            message=message,
            _=_,
            caption=_format_skip_now_playing(info_link, title, dur_text, user),
        )
        next_track["mystic"] = run
        next_track["markup"] = "tg"

    elif "vid_" in queued_str:
        mystic = await message.reply_text(
            f"🥀 <b>{_to_sc('SWITCHING TRACK...')}</b>"
        )
        try:
            file_path, direct = await YouTube.download(
                videoid,
                mystic,
                videoid=True,
                video=status,
            )
        except Exception as e:
            LOGGER(__name__).error(f"[SKIP] YouTube.download error: {e}")
            return await mystic.edit_text(
                f"🥀 <b>{_to_sc('FAILED TO SWITCH STREAM.')}</b>"
            )

        if not file_path:
            return await mystic.edit_text(
                f"🥀 <b>{_to_sc('FAILED TO SWITCH STREAM.')}</b>"
            )

        try:
            await SIMPLE.skip_stream(chat_id, file_path, video=status, image=None)
        except Exception as e:
            LOGGER(__name__).error(f"[SKIP] vid skip_stream error: {e}")
            return await mystic.edit_text(
                f"🥀 <b>{_to_sc('FAILED TO SWITCH STREAM.')}</b>"
            )

        run = await _send_next_card(
            chat_id=chat_id,
            message=message,
            _=_,
            caption=_format_skip_now_playing(info_link, title, dur_text, user),
        )
        next_track["mystic"] = run
        next_track["markup"] = "stream"
        try:
            await mystic.delete()
        except Exception:
            pass

    elif "index_" in queued_str:
        try:
            await SIMPLE.skip_stream(chat_id, videoid, video=status)
        except Exception as e:
            LOGGER(__name__).error(f"[SKIP] index skip_stream error: {e}")
            return await message.reply_text(
                f"🥀 <b>{_to_sc('FAILED TO SWITCH STREAM.')}</b>"
            )

        run = await _send_next_card(
            chat_id=chat_id,
            message=message,
            _=_,
            caption=(
                f"🥀 <b>{_to_sc('STREAMING STARTED')}</b>\n"
                f"👤 <b>{_to_sc('BY')}:</b> {user}"
            ),
        )
        next_track["mystic"] = run
        next_track["markup"] = "tg"

    else:
        try:
            await SIMPLE.skip_stream(chat_id, queued_str, video=status, image=None)
        except Exception as e:
            LOGGER(__name__).error(f"[SKIP] standard skip_stream error: {e}")
            return await message.reply_text(
                f"🥀 <b>{_to_sc('FAILED TO SWITCH STREAM.')}</b>"
            )

        if videoid == "telegram":
            target_link = getattr(config, "SUPPORT_CHAT", None) or "https://t.me"
        elif videoid == "soundcloud":
            target_link = getattr(config, "SUPPORT_CHAT", None) or "https://t.me"
        else:
            target_link = info_link

        run = await _send_next_card(
            chat_id=chat_id,
            message=message,
            _=_,
            caption=_format_skip_now_playing(target_link, title, dur_text, user),
        )
        next_track["mystic"] = run
        next_track["markup"] = "stream" if videoid not in ("telegram", "soundcloud") else "tg"
