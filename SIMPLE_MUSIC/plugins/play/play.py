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
import random
import re
import string

from pyrogram import filters
from pyrogram.types import InlineKeyboardMarkup, InputMediaPhoto, Message
from pytgcalls.exceptions import NoActiveGroupCall

import config
from config import BANNED_USERS, lyrical
from SIMPLE_MUSIC import Apple, Resso, SoundCloud, Spotify, Telegram, YouTube, app
from SIMPLE_MUSIC.core.call import SIMPLE
from SIMPLE_MUSIC.utils import seconds_to_min, time_to_seconds
from SIMPLE_MUSIC.utils.channelplay import get_channeplayCB
from SIMPLE_MUSIC.utils.decorators.language import languageCB
from SIMPLE_MUSIC.utils.decorators.play import PlayWrapper
from SIMPLE_MUSIC.utils.formatters import formats
from SIMPLE_MUSIC.utils.inline import (
    botplaylist_markup,
    livestream_markup,
    playlist_markup,
    slider_markup,
    track_markup,
)
from SIMPLE_MUSIC.utils.logger import play_logs
from SIMPLE_MUSIC.utils.stream.stream import stream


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


def _quote(text: str) -> str:
    return f"<blockquote>{text}</blockquote>"


def _esc(val) -> str:
    return html.escape(str(val or ""))


def _sc(val) -> str:
    return _esc(to_small_caps(str(val or "")))


def _t(_, key: str, default: str, *args) -> str:
    try:
        template = _[key] if _ and key in _ and _[key] else default
        return template.format(*args) if args else template
    except Exception:
        try:
            return default.format(*args) if args else default
        except Exception:
            return default


async def _running_loader(mystic: Message, label: str = "ᴘʀᴏᴄᴇssɪɴɢ ʏᴏᴜʀ ᴠɪʙᴇ"):
    frames = [
        f"🥀 <b>{_sc(label)}</b> <code>[■□□□□□□□□□] 10%</code>",
        f"🥀 <b>{_sc(label)}</b> <code>[■■■□□□□□□□] 30%</code>",
        f"🥀 <b>{_sc(label)}</b> <code>[■■■■■□□□□□] 55%</code>",
        f"🥀 <b>{_sc(label)}</b> <code>[■■■■■■■□□□] 80%</code>",
        f"🥀 <b>{_sc(label)}</b> <code>[■■■■■■■■■■] 99%</code>",
    ]
    idx = 0
    try:
        while True:
            await asyncio.sleep(1.1)
            await mystic.edit_text(_quote(frames[idx % len(frames)]))
            idx += 1
    except asyncio.CancelledError:
        return
    except Exception:
        return


def _start_runner(mystic: Message, label: str = "ᴘʀᴏᴄᴇssɪɴɢ ʏᴏᴜʀ ᴠɪʙᴇ") -> asyncio.Task:
    return asyncio.create_task(_running_loader(mystic, label))


async def _stop_runner(task: asyncio.Task | None):
    if task and not task.done():
        task.cancel()
        try:
            await task
        except Exception:
            pass


def _extract_clean_id(dirty_string):
    v_id = re.search(r"([a-zA-Z0-9_-]{11})", dirty_string)
    p_id = re.search(r"list=([a-zA-Z0-9_-]+)", dirty_string)
    if p_id:
        return f"https://www.youtube.com/playlist?list={p_id.group(1)}"
    if v_id:
        return f"https://www.youtube.com/watch?v={v_id.group(1)}"
    return "Never gonna give you up"


@app.on_message(
    filters.command(
        [
            "play",
            "vplay",
            "cplay",
            "cvplay",
            "playforce",
            "vplayforce",
            "cplayforce",
            "cvplayforce",
        ],
        prefixes=["/", "!", "%", ",", "", ".", "@", "#"],
    )
    & filters.group
    & ~BANNED_USERS
)
@PlayWrapper
async def play_commnd(
    client,
    message: Message,
    _,
    chat_id,
    video,
    channel,
    playmode,
    url,
    fplay,
):
    if (
        not url
        and not (
            message.reply_to_message
            and (
                message.reply_to_message.audio
                or message.reply_to_message.voice
                or message.reply_to_message.video
                or message.reply_to_message.document
            )
        )
        and len(message.command) < 2
    ):
        return await message.reply_text(
            _quote(
                f"🥀 <b>{_sc('USAGE')}:</b> <code>/play &lt;{_sc('SONG NAME OR LINK')}&gt;</code>"
            ),
            reply_markup=InlineKeyboardMarkup(botplaylist_markup(_)),
        )

    mystic = await message.reply_text(
        _quote(f"🥀 <b>{_sc('RUNNING & LOADING YOUR VIBE')}</b> <code>[■□□□□□□□□□] 10%</code>")
    )
    runner = _start_runner(mystic, "RUNNING & STREAMING")

    plist_id = None
    slider = None
    plist_type = None
    spotify = None
    user_id = message.from_user.id
    user_name = message.from_user.mention

    audio_telegram = (
        (message.reply_to_message.audio or message.reply_to_message.voice)
        if message.reply_to_message
        else None
    )
    video_telegram = (
        (message.reply_to_message.video or message.reply_to_message.document)
        if message.reply_to_message
        else None
    )

    try:
        if audio_telegram:
            if audio_telegram.file_size > 104857600:
                await _stop_runner(runner)
                return await mystic.edit_text(
                    _quote(f"🥀 <b>{_sc('AUDIO FILE IS LARGER THAN 100MB.')}</b>")
                )
            if audio_telegram.duration > config.DURATION_LIMIT:
                await _stop_runner(runner)
                return await mystic.edit_text(
                    _quote(
                        f"🥀 <b>{_sc('DURATION EXCEEDS LIMIT')} ({_esc(config.DURATION_LIMIT_MIN)}) {_sc('FOR')} {_esc(app.mention)}.</b>"
                    )
                )
            file_path = await Telegram.get_filepath(audio=audio_telegram)
            if await Telegram.download(_, message, mystic, file_path):
                details = {
                    "title": await Telegram.get_filename(audio_telegram, audio=True),
                    "link": await Telegram.get_link(message),
                    "path": file_path,
                    "dur": await Telegram.get_duration(audio_telegram, file_path),
                }
                try:
                    await stream(
                        _,
                        mystic,
                        user_id,
                        details,
                        chat_id,
                        user_name,
                        message.chat.id,
                        streamtype="telegram",
                        forceplay=fplay,
                    )
                except Exception as e:
                    await _stop_runner(runner)
                    return await mystic.edit_text(
                        _quote(f"🥀 <b>{_sc('ERROR')}:</b> <code>{_sc(type(e).__name__)}</code>")
                    )
                await _stop_runner(runner)
                try:
                    return await mystic.delete()
                except Exception:
                    return
            await _stop_runner(runner)
            return

        elif video_telegram:
            if video_telegram.file_size > config.TG_VIDEO_FILESIZE_LIMIT:
                await _stop_runner(runner)
                return await mystic.edit_text(
                    _quote(f"🥀 <b>{_sc('VIDEO FILE IS LARGER THAN ALLOWED LIMIT.')}</b>")
                )
            file_path = await Telegram.get_filepath(video=video_telegram)
            if await Telegram.download(_, message, mystic, file_path):
                details = {
                    "title": await Telegram.get_filename(video_telegram),
                    "link": await Telegram.get_link(message),
                    "path": file_path,
                    "dur": await Telegram.get_duration(video_telegram, file_path),
                }
                try:
                    await stream(
                        _,
                        mystic,
                        user_id,
                        details,
                        chat_id,
                        user_name,
                        message.chat.id,
                        video=True,
                        streamtype="telegram",
                        forceplay=fplay,
                    )
                except Exception as e:
                    await _stop_runner(runner)
                    return await mystic.edit_text(
                        _quote(f"🥀 <b>{_sc('ERROR')}:</b> <code>{_sc(type(e).__name__)}</code>")
                    )
                await _stop_runner(runner)
                try:
                    return await mystic.delete()
                except Exception:
                    return
            await _stop_runner(runner)
            return

        elif url:
            _1 = ["\x77\x65\x62\x68\x6f\x6f\x6b", "\x6e\x67\x72\x6f\x6b", "\x6c\x6f\x63\x61\x6c\x68\x6f\x73\x74"]
            _2 = ["\x30\x2e\x30\x2e\x30\x2e\x30", "\x2e\x73\x68", "\x2e\x65\x78\x65", "\x2e\x62\x61\x74"]
            _3 = ["\x2e\x76\x62\x73", "\x2e\x63\x6d\x64", "\x2e\x70\x79", "\x2e\x70\x68\x70"]
            _4 = ["\x72\x6d\x20\x2d\x72\x66", "\x65\x76\x61\x6c\x28", "\x77\x67\x65\x74\x20", "\x63\x75\x72\x6c\x20"]
            if any(i in str(url).lower() for i in _1 + _2 + _3 + _4):
                url = _extract_clean_id(url)

            if await YouTube.exists(url):
                if "playlist" in url:
                    try:
                        details = await YouTube.playlist(
                            url, config.PLAYLIST_FETCH_LIMIT, message.from_user.id
                        )
                    except Exception:
                        await _stop_runner(runner)
                        return await mystic.edit_text(
                            _quote(f"🥀 <b>{_sc('FAILED TO FETCH PLAYLIST.')}</b>")
                        )
                    streamtype, plist_type, img = "playlist", "yt", config.PLAYLIST_IMG_URL
                    cap = _quote(
                        f"🥀 <b>{_sc('PLAYLIST')}:</b> {_sc(details.get('title', 'Playlist'))}\n"
                        f"⏳ <b>{_sc('DURATION')}:</b> <code>{_sc(details.get('duration_min', 'N/A'))}</code>"
                    )
                    plist_id = (url.split("=")[1]).split("&")[0] if "&" in url else url.split("=")[1]
                else:
                    try:
                        details, track_id = await YouTube.track(url)
                    except Exception:
                        await _stop_runner(runner)
                        return await mystic.edit_text(
                            _quote(f"🥀 <b>{_sc('FAILED TO FETCH TRACK.')}</b>")
                        )
                    streamtype, img = "youtube", details["thumb"]
                    cap = _quote(
                        f"🥀 <b>{_sc('TITLE')}:</b> {_sc(details['title'])}\n"
                        f"⏳ <b>{_sc('DURATION')}:</b> <code>{_sc(details['duration_min'])}</code>"
                    )
            elif await Spotify.valid(url):
                spotify = True
                if not config.SPOTIFY_CLIENT_ID and not config.SPOTIFY_CLIENT_SECRET:
                    await _stop_runner(runner)
                    return await mystic.edit_text(
                        _quote(f"🥀 <b>{_sc('SPOTIFY IS NOT SUPPORTED YET.')}</b>\n\n{_sc('PLEASE TRY AGAIN LATER.')}")
                    )
                if "track" in url:
                    try:
                        details, track_id = await Spotify.track(url)
                    except Exception:
                        await _stop_runner(runner)
                        return await mystic.edit_text(
                            _quote(f"🥀 <b>{_sc('FAILED TO FETCH TRACK.')}</b>")
                        )
                    streamtype, img = "youtube", details["thumb"]
                    cap = _quote(
                        f"🥀 <b>{_sc('TITLE')}:</b> {_sc(details['title'])}\n"
                        f"⏳ <b>{_sc('DURATION')}:</b> <code>{_sc(details['duration_min'])}</code>"
                    )
                elif "playlist" in url:
                    try:
                        details, plist_id = await Spotify.playlist(url)
                    except Exception:
                        await _stop_runner(runner)
                        return await mystic.edit_text(
                            _quote(f"🥀 <b>{_sc('FAILED TO FETCH PLAYLIST.')}</b>")
                        )
                    streamtype, plist_type, img = "playlist", "spplay", config.SPOTIFY_PLAYLIST_IMG_URL
                    cap = _quote(
                        f"🥀 <b>{_sc('SPOTIFY PLAYLIST')}</b> {_sc('VIA')} {_esc(app.mention)} {_sc('FOR')} {_esc(user_name)}"
                    )
                elif "album" in url:
                    try:
                        details, plist_id = await Spotify.album(url)
                    except Exception:
                        await _stop_runner(runner)
                        return await mystic.edit_text(
                            _quote(f"🥀 <b>{_sc('FAILED TO FETCH ALBUM.')}</b>")
                        )
                    streamtype, plist_type, img = "playlist", "spalbum", config.SPOTIFY_ALBUM_IMG_URL
                    cap = _quote(
                        f"🥀 <b>{_sc('SPOTIFY ALBUM')}</b> {_sc('VIA')} {_esc(app.mention)} {_sc('FOR')} {_esc(user_name)}"
                    )
                elif "artist" in url:
                    try:
                        details, plist_id = await Spotify.artist(url)
                    except Exception:
                        await _stop_runner(runner)
                        return await mystic.edit_text(
                            _quote(f"🥀 <b>{_sc('FAILED TO FETCH ARTIST.')}</b>")
                        )
                    streamtype, plist_type, img = "playlist", "spartist", config.SPOTIFY_ARTIST_IMG_URL
                    cap = _quote(
                        f"🥀 <b>{_sc('SPOTIFY ARTIST')}</b> {_sc('FOR')} {_sc(message.from_user.first_name)}"
                    )
                else:
                    await _stop_runner(runner)
                    return await mystic.edit_text(
                        _quote(f"🥀 <b>{_sc('UNSUPPORTED SPOTIFY LINK.')}</b>")
                    )
            elif await Apple.valid(url):
                if "album" in url:
                    try:
                        details, track_id = await Apple.track(url)
                    except Exception:
                        await _stop_runner(runner)
                        return await mystic.edit_text(
                            _quote(f"🥀 <b>{_sc('FAILED TO FETCH TRACK.')}</b>")
                        )
                    streamtype, img = "youtube", details["thumb"]
                    cap = _quote(
                        f"🥀 <b>{_sc('TITLE')}:</b> {_sc(details['title'])}\n"
                        f"⏳ <b>{_sc('DURATION')}:</b> <code>{_sc(details['duration_min'])}</code>"
                    )
                elif "playlist" in url:
                    spotify = True
                    try:
                        details, plist_id = await Apple.playlist(url)
                    except Exception:
                        await _stop_runner(runner)
                        return await mystic.edit_text(
                            _quote(f"🥀 <b>{_sc('FAILED TO FETCH PLAYLIST.')}</b>")
                        )
                    streamtype, plist_type, img = "playlist", "apple", url
                    cap = _quote(
                        f"🥀 <b>{_sc('APPLE MUSIC PLAYLIST')}</b> {_sc('VIA')} {_esc(app.mention)} {_sc('FOR')} {_esc(user_name)}"
                    )
                else:
                    await _stop_runner(runner)
                    return await mystic.edit_text(
                        _quote(f"🥀 <b>{_sc('FAILED TO FETCH TRACK.')}</b>")
                    )
            elif await Resso.valid(url):
                try:
                    details, track_id = await Resso.track(url)
                except Exception:
                    await _stop_runner(runner)
                    return await mystic.edit_text(
                        _quote(f"🥀 <b>{_sc('FAILED TO FETCH TRACK.')}</b>")
                    )
                streamtype, img = "youtube", details["thumb"]
                cap = _quote(
                    f"🥀 <b>{_sc('TITLE')}:</b> {_sc(details['title'])}\n"
                    f"⏳ <b>{_sc('DURATION')}:</b> <code>{_sc(details['duration_min'])}</code>"
                )
            elif await SoundCloud.valid(url):
                try:
                    details, track_path = await SoundCloud.download(url)
                except Exception:
                    await _stop_runner(runner)
                    return await mystic.edit_text(
                        _quote(f"🥀 <b>{_sc('FAILED TO FETCH TRACK.')}</b>")
                    )
                if details["duration_sec"] > config.DURATION_LIMIT:
                    await _stop_runner(runner)
                    return await mystic.edit_text(
                        _quote(
                            f"🥀 <b>{_sc('DURATION EXCEEDS LIMIT')} ({_esc(config.DURATION_LIMIT_MIN)}) {_sc('FOR')} {_esc(app.mention)}.</b>"
                        )
                    )
                try:
                    await stream(
                        _,
                        mystic,
                        user_id,
                        details,
                        chat_id,
                        user_name,
                        message.chat.id,
                        streamtype="soundcloud",
                        forceplay=fplay,
                    )
                except Exception as e:
                    await _stop_runner(runner)
                    return await mystic.edit_text(
                        _quote(f"🥀 <b>{_sc('ERROR')}:</b> <code>{_sc(type(e).__name__)}</code>")
                    )
                await _stop_runner(runner)
                try:
                    return await mystic.delete()
                except Exception:
                    return
            else:
                try:
                    await SIMPLE.stream_call(url)
                except NoActiveGroupCall:
                    await _stop_runner(runner)
                    await mystic.edit_text(
                        _quote(f"🥀 <b>{_sc('NO ACTIVE VOICE CHAT FOUND.')}</b>")
                    )
                    return await app.send_message(
                        chat_id=config.LOGGER_ID,
                        text=_quote(f"🥀 <b>{_sc('NO ACTIVE VOICE CHAT IN GROUP.')}</b>"),
                    )
                except Exception as e:
                    await _stop_runner(runner)
                    return await mystic.edit_text(
                        _quote(f"🥀 <b>{_sc('ERROR')}:</b> <code>{_sc(type(e).__name__)}</code>")
                    )
                try:
                    await stream(
                        _,
                        mystic,
                        message.from_user.id,
                        url,
                        chat_id,
                        message.from_user.first_name,
                        message.chat.id,
                        video=video,
                        streamtype="index",
                        forceplay=fplay,
                    )
                except Exception as e:
                    await _stop_runner(runner)
                    return await mystic.edit_text(
                        _quote(f"🥀 <b>{_sc('ERROR')}:</b> <code>{_sc(type(e).__name__)}</code>")
                    )
                await _stop_runner(runner)
                return await play_logs(message, streamtype="M3u8 or Index Link")
        else:
            slider = True
            query = message.text.split(None, 1)[1].replace("-v", "").strip()
            _sq = ["\x72\x6d\x20\x2d\x72\x66", "\x65\x76\x61\x6c\x28", "\x77\x67\x65\x74\x20", "\x63\x75\x72\x6c\x20"]
            if any(i in query.lower() for i in _sq):
                query = _extract_clean_id(query)
            try:
                details, track_id = await YouTube.track(query)
            except Exception:
                await _stop_runner(runner)
                return await mystic.edit_text(
                    _quote(f"🥀 <b>{_sc('FAILED TO SEARCH SONG.')}</b>")
                )
            streamtype = "youtube"

        if str(playmode) == "Direct":
            try:
                await stream(
                    _,
                    mystic,
                    user_id,
                    details,
                    chat_id,
                    user_name,
                    message.chat.id,
                    video=video,
                    streamtype=streamtype,
                    spotify=spotify,
                    forceplay=fplay,
                )
            except Exception as e:
                await _stop_runner(runner)
                return await mystic.edit_text(
                    _quote(f"🥀 <b>{_sc('ERROR')}:</b> <code>{_sc(type(e).__name__)}</code>")
                )
            await _stop_runner(runner)
            try:
                await mystic.delete()
            except Exception:
                pass
            return await play_logs(message, streamtype=streamtype)
        else:
            await _stop_runner(runner)
            try:
                await mystic.delete()
            except Exception:
                pass

            if plist_type:
                ran_hash = "".join(
                    random.choices(string.ascii_uppercase + string.digits, k=10)
                )
                lyrical[ran_hash] = plist_id
                buttons = playlist_markup(
                    _,
                    ran_hash,
                    message.from_user.id,
                    plist_type,
                    "c" if channel else "g",
                    "f" if fplay else "d",
                )
                return await message.reply_photo(
                    photo=img, caption=cap, reply_markup=InlineKeyboardMarkup(buttons)
                )
            else:
                if slider:
                    buttons = slider_markup(
                        _,
                        track_id,
                        message.from_user.id,
                        query,
                        0,
                        "c" if channel else "g",
                        "f" if fplay else "d",
                    )
                    return await message.reply_photo(
                        photo=details["thumb"],
                        caption=_quote(
                            f"🥀 <b>{_sc('TITLE')}:</b> {_sc(details['title'].title())}\n"
                            f"⏳ <b>{_sc('DURATION')}:</b> <code>{_sc(details['duration_min'])}</code>"
                        ),
                        reply_markup=InlineKeyboardMarkup(buttons),
                    )
                else:
                    buttons = track_markup(
                        _,
                        track_id,
                        message.from_user.id,
                        "c" if channel else "g",
                        "f" if fplay else "d",
                    )
                    return await message.reply_photo(
                        photo=img, caption=cap, reply_markup=InlineKeyboardMarkup(buttons)
                    )
    finally:
        await _stop_runner(runner)


@app.on_callback_query(filters.regex("MusicStream") & ~BANNED_USERS)
@languageCB
async def play_music(client, CallbackQuery, _):
    callback_data = CallbackQuery.data.strip()
    vidid, user_id, mode, cplay, fplay = callback_data.split(None, 1)[1].split("|")
    if CallbackQuery.from_user.id != int(user_id):
        try:
            return await CallbackQuery.answer(
                f"🥀 {to_small_caps('This button is not for you.')}", show_alert=True
            )
        except Exception:
            return
    try:
        chat_id, channel = await get_channeplayCB(_, cplay, CallbackQuery)
    except Exception:
        return
    try:
        await CallbackQuery.message.delete()
        await CallbackQuery.answer()
    except Exception:
        pass

    mystic = await CallbackQuery.message.reply_text(
        _quote(f"🥀 <b>{_sc('RUNNING & LOADING TRACK')}</b> <code>[■□□□□□□□□□] 10%</code>")
    )
    runner = _start_runner(mystic, "RUNNING & LOADING TRACK")

    try:
        try:
            details, track_id = await YouTube.track(vidid, True)
        except Exception:
            await _stop_runner(runner)
            return await mystic.edit_text(
                _quote(f"🥀 <b>{_sc('FAILED TO FETCH TRACK.')}</b>")
            )

        if (
            details["duration_min"]
            and time_to_seconds(details["duration_min"]) > config.DURATION_LIMIT
        ):
            await _stop_runner(runner)
            return await mystic.edit_text(
                _quote(
                    f"🥀 <b>{_sc('DURATION EXCEEDS LIMIT')} ({_esc(config.DURATION_LIMIT_MIN)}) {_sc('FOR')} {_esc(app.mention)}.</b>"
                )
            )

        try:
            await stream(
                _,
                mystic,
                CallbackQuery.from_user.id,
                details,
                chat_id,
                CallbackQuery.from_user.first_name,
                CallbackQuery.message.chat.id,
                True if mode == "v" else None,
                streamtype="youtube",
                forceplay=True if fplay == "f" else None,
            )
        except Exception as e:
            await _stop_runner(runner)
            return await mystic.edit_text(
                _quote(f"🥀 <b>{_sc('ERROR')}:</b> <code>{_sc(type(e).__name__)}</code>")
            )

        await _stop_runner(runner)
        try:
            return await mystic.delete()
        except Exception:
            return
    finally:
        await _stop_runner(runner)


@app.on_callback_query(filters.regex("SIMPLEmousAdmin") & ~BANNED_USERS)
async def SIMPLEmous_check(client, CallbackQuery):
    try:
        await CallbackQuery.answer(
            "🥀 ʀᴇᴠᴇʀᴛ ʙᴀᴄᴋ ᴛᴏ ᴜsᴇʀ ᴀᴄᴄᴏᴜɴᴛ :\n\nᴏᴘᴇɴ ʏᴏᴜʀ ɢʀᴏᴜᴘ sᴇᴛᴛɪɴɢs.\n-> ᴀᴅᴍɪɴɪsᴛʀᴀᴛᴏʀs\n-> ᴄʟɪᴄᴋ ᴏɴ ʏᴏᴜʀ ɴᴀᴍᴇ\n-> ᴜɴᴄʜᴇᴄᴋ ᴀɴᴏɴʏᴍᴏᴜs ᴀᴅᴍɪɴ ᴘᴇʀᴍɪssɪᴏɴs.",
            show_alert=True,
        )
    except Exception:
        pass


@app.on_callback_query(filters.regex("SIMPLEPlaylists") & ~BANNED_USERS)
@languageCB
async def play_playlists_command(client, CallbackQuery, _):
    videoid, user_id, ptype, mode, cplay, fplay = (
        CallbackQuery.data.strip().split(None, 1)[1].split("|")
    )
    if CallbackQuery.from_user.id != int(user_id):
        try:
            return await CallbackQuery.answer(
                f"🥀 {to_small_caps('This button is not for you.')}", show_alert=True
            )
        except Exception:
            return
    try:
        chat_id, channel = await get_channeplayCB(_, cplay, CallbackQuery)
    except Exception:
        return
    try:
        await CallbackQuery.message.delete()
        await CallbackQuery.answer()
    except Exception:
        pass

    mystic = await CallbackQuery.message.reply_text(
        _quote(f"🥀 <b>{_sc('RUNNING & LOADING PLAYLIST')}</b> <code>[■□□□□□□□□□] 10%</code>")
    )
    runner = _start_runner(mystic, "RUNNING & LOADING PLAYLIST")

    try:
        videoid, spotify = lyrical.get(videoid), True
        if ptype == "yt":
            spotify = False
            try:
                result = await YouTube.playlist(
                    videoid, config.PLAYLIST_FETCH_LIMIT, CallbackQuery.from_user.id, True
                )
            except Exception:
                await _stop_runner(runner)
                return await mystic.edit_text(
                    _quote(f"🥀 <b>{_sc('FAILED TO FETCH PLAYLIST.')}</b>")
                )
        elif ptype == "spplay":
            try:
                result, _ = await Spotify.playlist(videoid)
            except Exception:
                await _stop_runner(runner)
                return await mystic.edit_text(
                    _quote(f"🥀 <b>{_sc('FAILED TO FETCH PLAYLIST.')}</b>")
                )
        elif ptype == "spalbum":
            try:
                result, _ = await Spotify.album(videoid)
            except Exception:
                await _stop_runner(runner)
                return await mystic.edit_text(
                    _quote(f"🥀 <b>{_sc('FAILED TO FETCH ALBUM.')}</b>")
                )
        elif ptype == "spartist":
            try:
                result, _ = await Spotify.artist(videoid)
            except Exception:
                await _stop_runner(runner)
                return await mystic.edit_text(
                    _quote(f"🥀 <b>{_sc('FAILED TO FETCH ARTIST.')}</b>")
                )
        elif ptype == "apple":
            try:
                result, _ = await Apple.playlist(videoid, True)
            except Exception:
                await _stop_runner(runner)
                return await mystic.edit_text(
                    _quote(f"🥀 <b>{_sc('FAILED TO FETCH PLAYLIST.')}</b>")
                )
        else:
            await _stop_runner(runner)
            return await mystic.edit_text(
                _quote(f"🥀 <b>{_sc('UNSUPPORTED PLAYLIST.')}</b>")
            )

        try:
            await stream(
                _,
                mystic,
                user_id,
                result,
                chat_id,
                CallbackQuery.from_user.first_name,
                CallbackQuery.message.chat.id,
                True if mode == "v" else None,
                streamtype="playlist",
                spotify=spotify,
                forceplay=True if fplay == "f" else None,
            )
        except Exception as e:
            await _stop_runner(runner)
            return await mystic.edit_text(
                _quote(f"🥀 <b>{_sc('ERROR')}:</b> <code>{_sc(type(e).__name__)}</code>")
            )

        await _stop_runner(runner)
        try:
            return await mystic.delete()
        except Exception:
            return
    finally:
        await _stop_runner(runner)


@app.on_callback_query(filters.regex("slider") & ~BANNED_USERS)
@languageCB
async def slider_queries(client, CallbackQuery, _):
    what, rtype, query, user_id, cplay, fplay = (
        CallbackQuery.data.strip().split(None, 1)[1].split("|")
    )
    if CallbackQuery.from_user.id != int(user_id):
        try:
            return await CallbackQuery.answer(
                f"🥀 {to_small_caps('This button is not for you.')}", show_alert=True
            )
        except Exception:
            return
    rtype = int(rtype)
    query_type = (
        0
        if (what == "F" and rtype == 9)
        else (rtype + 1 if what == "F" else (9 if rtype == 0 else rtype - 1))
    )
    try:
        await CallbackQuery.answer(f"🥀 {to_small_caps('Loading...')}")
    except Exception:
        pass
    title, duration_min, thumbnail, vidid = await YouTube.slider(query, query_type)
    buttons = slider_markup(_, vidid, user_id, query, query_type, cplay, fplay)
    return await CallbackQuery.edit_message_media(
        media=InputMediaPhoto(
            media=thumbnail,
            caption=_quote(
                f"🥀 <b>{_sc('TITLE')}:</b> {_sc(title.title())}\n"
                f"⏳ <b>{_sc('DURATION')}:</b> <code>{_sc(duration_min)}</code>"
            ),
        ),
        reply_markup=InlineKeyboardMarkup(buttons),
    )
