import asyncio
import html
import json
import os
import random
import re
import time

from pyrogram.types import InlineKeyboardMarkup

import config
from SIMPLE_MUSIC import LOGGER, YouTube, app
from SIMPLE_MUSIC.misc import db
from SIMPLE_MUSIC.utils.database import get_lang
from SIMPLE_MUSIC.utils.formatters import seconds_to_min
from SIMPLE_MUSIC.utils.stream.queue import put_queue
from strings import get_string

_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_STATE_FILE = os.path.abspath(os.path.join("cache", "autoplay_state.json"))
_AUTOPLAY_STATE: dict[int, bool] = {}
_HISTORY: dict[int, list[str]] = {}
_SUPPRESS_AUTOPLAY_UNTIL: dict[int, float] = {}
_QUERY_CURSOR: dict[int, int] = {}

_MAX_SINGLE_DURATION_SEC = 900  # 15 min cap so 10-20 song mixes are skipped

_MIX_BLOCK_PATTERNS = [
    r"\bmix\b",
    r"\bmashup\b",
    r"\bnon[\s-]?stop\b",
    r"\bjukebox\b",
    r"\bcompilation\b",
    r"\bfull\s+album\b",
    r"\bback\s+to\s+back\b",
    r"\ball\s+songs\b",
    r"\btop\s+\d+\s+songs\b",
    r"\b\d+\s+songs\b",
    r"\b\d+\s*(?:hr|hrs|hour|hours)\b",
]

_SINGLE_AUDIO_QUERIES = [
    "arijit singh hit song",
    "superhit punjabi song",
    "best romantic hindi song",
    "latest bollywood song",
    "atif aslam best song",
    "top punjabi song",
    "hindi single song",
    "shreya ghoshal hit song",
    "karan aujla hit song",
    "jubin nautiyal best song",
    "diljit dosanjh hit song",
    "old is gold hindi song",
]

_SINGLE_VIDEO_QUERIES = [
    "bollywood video song hd",
    "punjabi video song hd",
    "latest hindi video song",
    "top hindi video song",
    "romantic hindi video song",
    "hit punjabi video song",
]

_FALLBACK_TRACKS = [
    {"video_id": "jHNNOLIRGRs", "title": "Raataan Lambiyan", "duration": "03:50"},
    {"video_id": "sK7riqg2mr4", "title": "Apna Bana Le", "duration": "04:21"},
    {"video_id": "k2q5PPRaRs0", "title": "Hawayein", "duration": "04:50"},
    {"video_id": "2g811Eo7K8U", "title": "Kesariya", "duration": "04:28"},
    {"video_id": "T94PHku5NyU", "title": "Khairiyat", "duration": "04:40"},
    {"video_id": "c74SOqvy-RE", "title": " Shayad", "duration": "04:08"},
]


def _load_state_from_disk():
    try:
        if os.path.isfile(_STATE_FILE):
            with open(_STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for k, v in data.items():
                    try:
                        _AUTOPLAY_STATE[int(k)] = bool(v)
                    except Exception:
                        pass
    except Exception:
        pass


def _save_state_to_disk():
    try:
        os.makedirs(os.path.dirname(_STATE_FILE), exist_ok=True)
        tmp = _STATE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({str(k): bool(v) for k, v in _AUTOPLAY_STATE.items()}, f)
        os.replace(tmp, _STATE_FILE)
    except Exception:
        pass


_load_state_from_disk()


def _duration_to_seconds(dur) -> int:
    if dur is None:
        return 0
    if isinstance(dur, (int, float)):
        return int(dur)
    s = str(dur).strip()
    if s.isdigit():
        return int(s)
    parts = [p for p in s.split(":") if p.isdigit()]
    if not parts:
        return 0
    total = 0
    for p in parts:
        total = total * 60 + int(p)
    return total


def _is_single_duration(dur) -> bool:
    sec = _duration_to_seconds(dur)
    if sec <= 0:
        return True
    return sec <= _MAX_SINGLE_DURATION_SEC


def _is_mix_or_compilation(title: str) -> bool:
    t = str(title or "").lower()
    return any(re.search(pat, t) for pat in _MIX_BLOCK_PATTERNS)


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


def suppress_autoplay_on_skip(chat_id: int, seconds: float = 4.0):
    _SUPPRESS_AUTOPLAY_UNTIL[int(chat_id)] = time.monotonic() + float(seconds)


def is_autoplay_suppressed(chat_id: int) -> bool:
    return time.monotonic() < _SUPPRESS_AUTOPLAY_UNTIL.get(int(chat_id), 0.0)


def record_played(chat_id: int, vidid: str):
    if not vidid or vidid in ("telegram", "soundcloud"):
        return
    hist = _HISTORY.setdefault(int(chat_id), [])
    if vidid not in hist:
        hist.append(vidid)
        if len(hist) > 150:
            hist.pop(0)


def record_user_track(chat_id: int, user_key, track_info: dict):
    return None


def was_recently_played(chat_id: int, vidid: str) -> bool:
    return bool(vidid and vidid in _HISTORY.get(int(chat_id), []))


def discard_prefetch(chat_id: int):
    return None


def is_autoplay_enabled(chat_id: int) -> bool:
    cid = int(chat_id)
    if cid not in _AUTOPLAY_STATE:
        _load_state_from_disk()
    return bool(_AUTOPLAY_STATE.get(cid, False))


def set_autoplay_enabled(chat_id: int, enabled: bool) -> bool:
    val = bool(enabled)
    _AUTOPLAY_STATE[int(chat_id)] = val
    _save_state_to_disk()
    return val


def _next_queries(chat_id: int, video: bool) -> list[str]:
    base = list(_SINGLE_VIDEO_QUERIES if video else _SINGLE_AUDIO_QUERIES)
    idx = _QUERY_CURSOR.get(int(chat_id), 0) % len(base)
    rotated = base[idx:] + base[:idx]
    _QUERY_CURSOR[int(chat_id)] = (idx + 1) % len(base)
    return rotated[:3]


async def _get_good_candidates(chat_id: int, video: bool, source_id: str):
    candidates = []
    seen_ids = set()
    queries = _next_queries(chat_id, video)

    for query in queries:
        try:
            from py_yt import VideosSearch

            searcher = VideosSearch(query, limit=15)
            raw = await asyncio.wait_for(searcher.next(), timeout=10.0)
            items = list((raw or {}).get("result") or [])
            random.shuffle(items)
            for item in items:
                vid = item.get("id")
                if not vid or vid in seen_ids or vid == source_id:
                    continue
                t = item.get("title") or "Autoplay Track"
                d = item.get("duration") or 0
                if _is_mix_or_compilation(t) or not _is_single_duration(d):
                    continue
                seen_ids.add(vid)
                candidates.append(
                    {
                        "video_id": vid,
                        "title": t,
                        "duration": d,
                    }
                )
            if len(candidates) >= 10:
                break
        except Exception as e:
            LOGGER(__name__).warning(f"[AUTOPLAY] search failed ({query}): {e}")

    if not candidates and hasattr(YouTube, "track"):
        for q in queries[:2]:
            try:
                res = await asyncio.wait_for(YouTube.track(q, False), timeout=10.0)
                if isinstance(res, dict) and res.get("vidid"):
                    vid = res["vidid"]
                    d = res.get("duration_min") or res.get("duration") or 0
                    t = res.get("title") or "Autoplay Track"
                    if vid not in seen_ids and not _is_mix_or_compilation(t) and _is_single_duration(d):
                        seen_ids.add(vid)
                        candidates.append(
                            {
                                "video_id": vid,
                                "title": t,
                                "duration": d,
                            }
                        )
            except Exception as e:
                LOGGER(__name__).warning(f"[AUTOPLAY] YouTube.track fallback failed ({q}): {e}")

    valid_fb = [
        dict(x)
        for x in _FALLBACK_TRACKS
        if _ID_RE.match(x["video_id"])
        and x["video_id"] not in seen_ids
        and not _is_mix_or_compilation(x.get("title", ""))
        and _is_single_duration(x.get("duration"))
    ]
    random.shuffle(valid_fb)
    candidates.extend(valid_fb)

    return candidates


async def _resolve_fast(next_id: str, video: bool):
    if hasattr(YouTube, "stream_link"):
        try:
            link = await asyncio.wait_for(
                YouTube.stream_link(next_id, video=video, videoid=True),
                timeout=6.0,
            )
            if link:
                return link, True
        except Exception:
            pass

    try:
        file_path, direct = await asyncio.wait_for(
            YouTube.download(next_id, None, video=video, videoid=True),
            timeout=25.0,
        )
        if file_path and (str(file_path).startswith(("http://", "https://")) or os.path.exists(file_path)):
            return file_path, bool(direct)
    except Exception as e:
        LOGGER(__name__).warning(f"[AUTOPLAY] download failed ({next_id}): {e}")

    return None, False


async def try_autoplay(chat_id: int, popped) -> bool:
    if not is_autoplay_enabled(chat_id):
        LOGGER(__name__).info(f"[AUTOPLAY] skipped chat={chat_id} (autoplay is OFF)")
        return False

    if is_autoplay_suppressed(chat_id):
        LOGGER(__name__).info(f"[AUTOPLAY] skipped chat={chat_id} (suppressed after skip)")
        return False

    popped = popped if isinstance(popped, dict) else {}
    source_id = popped.get("vidid") or ""
    original_chat_id = popped.get("chat_id") or chat_id
    video = str(popped.get("streamtype") or "audio") == "video"

    if source_id and source_id not in ("telegram", "soundcloud"):
        record_played(chat_id, source_id)

    candidates = await _get_good_candidates(chat_id=chat_id, video=video, source_id=source_id)
    fresh_unplayed = [
        c
        for c in candidates
        if c.get("video_id") != source_id and not was_recently_played(chat_id, c.get("video_id", ""))
    ]
    fresh_any = [c for c in candidates if c.get("video_id") != source_id]

    # Agar saare history mein aa gaye hain to purani history reset karke unlimited chalate raho
    if not fresh_unplayed and int(chat_id) in _HISTORY:
        _HISTORY[int(chat_id)] = [source_id] if source_id else []
        fresh_unplayed = [c for c in candidates if c.get("video_id") != source_id]

    ordered_pool = fresh_unplayed + fresh_any + candidates
    if not ordered_pool:
        return False

    from SIMPLE_MUSIC.core.call import SIMPLE

    seen_tries = set()
    for chosen in ordered_pool:
        next_id = chosen.get("video_id")
        if not next_id or next_id in seen_tries:
            continue
        seen_tries.add(next_id)

        next_title = str(chosen.get("title") or "Autoplay Track").strip().title()
        raw_dur = chosen.get("duration") or 0
        if _is_mix_or_compilation(next_title) or not _is_single_duration(raw_dur):
            continue

        if isinstance(raw_dur, int) or str(raw_dur).isdigit():
            duration_min = seconds_to_min(int(raw_dur))
        else:
            duration_min = str(raw_dur) or "00:00"

        stream_target, direct = await _resolve_fast(next_id, video=video)
        if not stream_target:
            continue

        played_ok = False
        try:
            await SIMPLE.skip_stream(chat_id, stream_target, video=video)
            played_ok = True
        except Exception:
            try:
                await SIMPLE.join_call(chat_id, original_chat_id, stream_target, video=video, image=None)
                played_ok = True
            except Exception as e:
                LOGGER(__name__).warning(f"[AUTOPLAY] play failed for {next_id}: {e}")
                played_ok = False

        if not played_ok:
            continue

        record_played(chat_id, next_id)

        bot_id = getattr(app, "id", 0) or 0
        await put_queue(
            chat_id,
            original_chat_id,
            stream_target if direct else f"vid_{next_id}",
            next_title,
            duration_min,
            "ᴀᴜᴛᴏᴘʟᴀʏ",
            next_id,
            bot_id,
            "video" if video else "audio",
        )

        try:
            language = await get_lang(original_chat_id)
            _ = get_string(language)
        except Exception:
            _ = {}

        from SIMPLE_MUSIC.utils.inline import stream_markup

        bot_username = getattr(app, "username", None) or ""
        info_url = (
            f"https://t.me/{bot_username}?start=info_{next_id}"
            if bot_username
            else (getattr(config, "SUPPORT_CHAT", None) or "https://t.me")
        )
        text = (
            f"🥀 <b>{_to_sc('NOW PLAYING')}:</b> <a href=\"{_esc(info_url)}\">{_esc(next_title[:28])}</a>\n"
            f"⏳ <b>{_to_sc('DURATION')}:</b> <code>{_esc(duration_min)}</code>\n"
            f"👤 <b>{_to_sc('REQUESTED BY')}:</b> ᴀᴜᴛᴏᴘʟᴀʏ"
        )
        run = await app.send_message(
            chat_id=original_chat_id,
            text=text,
            reply_markup=InlineKeyboardMarkup(stream_markup(_, chat_id)),
            disable_web_page_preview=True,
        )
        if db.get(chat_id):
            db[chat_id][0]["mystic"] = run
            db[chat_id][0]["markup"] = "stream"

        LOGGER(__name__).info(f"[AUTOPLAY] playing single '{next_title}' ({next_id}) in {chat_id}")
        return True

    return False
