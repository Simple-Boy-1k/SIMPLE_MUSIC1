import asyncio
import os
import wave
from datetime import datetime, timedelta
from typing import Union

from ntgcalls import ConnectionNotFound, TelegramServerError
from pyrogram import Client
from pytgcalls import PyTgCalls, exceptions, types
from pytgcalls.pytgcalls_session import PyTgCallsSession

import config
from SIMPLE_MUSIC import LOGGER, YouTube, app
from SIMPLE_MUSIC.misc import db
from SIMPLE_MUSIC.utils.database import (
    add_active_chat,
    add_active_video_chat,
    get_lang,
    get_loop,
    group_assistant,
    is_active_chat,
    is_autoend,
    music_on,
    remove_active_chat,
    remove_active_video_chat,
    set_loop,
)
from SIMPLE_MUSIC.utils.exceptions import AssistantErr
from SIMPLE_MUSIC.utils.formatters import check_duration, seconds_to_min, speed_converter
from SIMPLE_MUSIC.utils.rich_stream import send_now_playing_rich
from SIMPLE_MUSIC.utils.stream.autoclear import auto_clean
from SIMPLE_MUSIC.utils.stream.autoplay import (
    discard_prefetch,
    is_autoplay_suppressed,
    record_user_track,
    suppress_autoplay_on_skip,
    try_autoplay,
)
from SIMPLE_MUSIC.utils.stream.history import record_played
from SIMPLE_MUSIC.utils.thumbnails import get_thumb
from strings import get_string

autoend = {}
counter = {}


async def _clear_(chat_id):
    db[chat_id] = []
    discard_prefetch(chat_id)
    await remove_active_video_chat(chat_id)
    await remove_active_chat(chat_id)


PLACEHOLDER_SECONDS = 120

_video_placeholder_lock = asyncio.Lock()


def _silence_path():
    path = os.path.abspath(os.path.join("cache", "silence.wav"))
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with wave.open(path, "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(1)
            f.setframerate(8000)
            f.writeframes(b"\x80" * 8000 * PLACEHOLDER_SECONDS)
    return path


async def _silence_video_path():
    path = os.path.abspath(os.path.join("cache", "silence.mp4"))
    if os.path.isfile(path) and os.path.getsize(path) > 0:
        return path
    async with _video_placeholder_lock:
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "color=c=black:s=320x180:r=15",
            "-f", "lavfi", "-i", "anullsrc=r=8000:cl=mono",
            "-t", str(PLACEHOLDER_SECONDS),
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", "-f", "mp4", tmp,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await proc.communicate()
        if proc.returncode != 0 or not os.path.isfile(tmp) or os.path.getsize(tmp) == 0:
            if os.path.isfile(tmp):
                os.remove(tmp)
            raise RuntimeError("silent video placeholder generation failed")
        os.replace(tmp, path)
    return path


def _make_stream(source: str, video: bool = False, ffmpeg: str | None = None) -> types.MediaStream:
    return types.MediaStream(
        media_path=source,
        audio_parameters=types.AudioQuality.HIGH,
        video_parameters=types.VideoQuality.HD_720p,
        audio_flags=types.MediaStream.Flags.REQUIRED,
        video_flags=(
            types.MediaStream.Flags.AUTO_DETECT
            if video
            else types.MediaStream.Flags.IGNORE
        ),
        ffmpeg_parameters=ffmpeg,
    )


class Call(PyTgCalls):
    def __init__(self):
        PyTgCallsSession.notice_displayed = True
        self.userbot1 = Client(
            name="SIMPLEAss1",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            session_string=str(config.STRING1),
        )
        self.one = PyTgCalls(self.userbot1)
        self.userbot2 = Client(
            name="SIMPLEAss2",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            session_string=str(config.STRING2),
        )
        self.two = PyTgCalls(self.userbot2)
        self.userbot3 = Client(
            name="SIMPLEAss3",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            session_string=str(config.STRING3),
        )
        self.three = PyTgCalls(self.userbot3)
        self.userbot4 = Client(
            name="SIMPLEAss4",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            session_string=str(config.STRING4),
        )
        self.four = PyTgCalls(self.userbot4)
        self.userbot5 = Client(
            name="SIMPLEAss5",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            session_string=str(config.STRING5),
        )
        self.five = PyTgCalls(self.userbot5)
        self._prejoin_tasks = {}
        self._prejoin_video = {}
        self._chat_locks = {}

    def chat_lock(self, chat_id: int):
        lock = self._chat_locks.get(chat_id)
        if lock is None:
            lock = asyncio.Lock()
            self._chat_locks[chat_id] = lock
        return lock

    async def _assistant_join(self, assistant, chat_id: int, stream, _):
        try:
            await assistant.play(
                chat_id=chat_id,
                stream=stream,
                config=types.GroupCallConfig(auto_start=False),
            )
        except exceptions.NoActiveGroupCall:
            raise AssistantErr(_["call_8"])
        except (ConnectionNotFound, TelegramServerError):
            raise AssistantErr(_["call_10"])
        except Exception:
            raise AssistantErr(_["call_10"])

    async def _run_prejoin(self, chat_id: int, video: bool = False):
        assistant = await group_assistant(self, chat_id)
        _ = get_string(await get_lang(chat_id))
        used_video = False
        if video:
            try:
                video_path = await _silence_video_path()
                stream = _make_stream(video_path, video=True)
                used_video = True
            except Exception:
                stream = _make_stream(_silence_path(), video=False)
        else:
            stream = _make_stream(_silence_path(), video=False)
        self._prejoin_video[chat_id] = used_video
        await self._assistant_join(assistant, chat_id, stream, _)

    async def prejoin_start(self, chat_id: int, video: bool = False) -> bool:
        if chat_id in self._prejoin_tasks or await is_active_chat(chat_id):
            return False
        self._prejoin_tasks[chat_id] = asyncio.ensure_future(
            self._run_prejoin(chat_id, video)
        )
        return True

    async def await_prejoin(self, chat_id: int):
        task = self._prejoin_tasks.get(chat_id)
        if task is not None:
            await asyncio.shield(task)

    async def prejoin_settle(self, chat_id: int):
        async with self.chat_lock(chat_id):
            task = self._prejoin_tasks.pop(chat_id, None)
            self._prejoin_video.pop(chat_id, None)
            if task is None:
                return
            try:
                await task
            except Exception:
                return
            try:
                assistant = await group_assistant(self, chat_id)
                await assistant.leave_call(chat_id, close=False)
            except Exception:
                pass

    async def pause_stream(self, chat_id: int):
        assistant = await group_assistant(self, chat_id)
        await assistant.pause(chat_id)

    async def resume_stream(self, chat_id: int):
        assistant = await group_assistant(self, chat_id)
        await assistant.resume(chat_id)

    async def stop_stream(self, chat_id: int):
        suppress_autoplay_on_skip(chat_id, seconds=8.0)
        assistant = await group_assistant(self, chat_id)
        try:
            await _clear_(chat_id)
            await assistant.leave_call(chat_id, close=False)
        except:
            pass

    async def stop_stream_force(self, chat_id: int):
        suppress_autoplay_on_skip(chat_id, seconds=8.0)
        try:
            if config.STRING1:
                await self.one.leave_call(chat_id, close=False)
        except:
            pass
        try:
            if config.STRING2:
                await self.two.leave_call(chat_id, close=False)
        except:
            pass
        try:
            if config.STRING3:
                await self.three.leave_call(chat_id, close=False)
        except:
            pass
        try:
            if config.STRING4:
                await self.four.leave_call(chat_id, close=False)
        except:
            pass
        try:
            if config.STRING5:
                await self.five.leave_call(chat_id, close=False)
        except:
            pass
        try:
            await _clear_(chat_id)
        except:
            pass

    async def speedup_stream(self, chat_id: int, file_path, speed, playing):
        assistant = await group_assistant(self, chat_id)
        if str(speed) != str("1.0"):
            base = os.path.basename(file_path)
            chatdir = os.path.join(os.getcwd(), "playback", str(speed))
            if not os.path.isdir(chatdir):
                os.makedirs(chatdir)
            out = os.path.join(chatdir, base)
            if not os.path.isfile(out):
                if str(speed) == str("0.5"):
                    vs = 2.0
                if str(speed) == str("0.75"):
                    vs = 1.35
                if str(speed) == str("1.5"):
                    vs = 0.68
                if str(speed) == str("2.0"):
                    vs = 0.5
                proc = await asyncio.create_subprocess_shell(
                    cmd=(
                        "ffmpeg "
                        "-i "
                        f"{file_path} "
                        "-filter:v "
                        f"setpts={vs}*PTS "
                        "-filter:a "
                        f"atempo={speed} "
                        f"{out}"
                    ),
                    stdin=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                await proc.communicate()
            else:
                pass
        else:
            out = file_path
        dur = await asyncio.get_event_loop().run_in_executor(None, check_duration, out)
        dur = int(dur)
        played, con_seconds = speed_converter(playing[0]["played"], speed)
        duration = seconds_to_min(dur)
        stream = _make_stream(
            out,
            video=playing[0]["streamtype"] == "video",
            ffmpeg=f"-ss {played} -to {duration}",
        )
        if str(db[chat_id][0]["file"]) == str(file_path):
            await assistant.play(
                chat_id=chat_id,
                stream=stream,
                config=types.GroupCallConfig(auto_start=False),
            )
        else:
            raise AssistantErr("Umm")
        if str(db[chat_id][0]["file"]) == str(file_path):
            exis = (playing[0]).get("old_dur")
            if not exis:
                db[chat_id][0]["old_dur"] = db[chat_id][0]["dur"]
                db[chat_id][0]["old_second"] = db[chat_id][0]["seconds"]
            db[chat_id][0]["played"] = con_seconds
            db[chat_id][0]["dur"] = duration
            db[chat_id][0]["seconds"] = dur
            db[chat_id][0]["speed_path"] = out
            db[chat_id][0]["speed"] = speed

    async def force_stop_stream(self, chat_id: int):
        suppress_autoplay_on_skip(chat_id, seconds=8.0)
        assistant = await group_assistant(self, chat_id)
        try:
            check = db.get(chat_id)
            check.pop(0)
        except:
            pass
        await remove_active_video_chat(chat_id)
        await remove_active_chat(chat_id)
        try:
            await assistant.leave_call(chat_id, close=False)
        except:
            pass

    async def skip_stream(
        self,
        chat_id: int,
        link: str,
        video: Union[bool, str] = None,
        image: Union[bool, str] = None,
    ):
        assistant = await group_assistant(self, chat_id)
        stream = _make_stream(link, video=bool(video))
        await assistant.play(
            chat_id=chat_id,
            stream=stream,
            config=types.GroupCallConfig(auto_start=False),
        )

    async def seek_stream(self, chat_id, file_path, to_seek, duration, mode):
        assistant = await group_assistant(self, chat_id)
        stream = _make_stream(
            file_path,
            video=mode == "video",
            ffmpeg=f"-ss {to_seek} -to {duration}",
        )
        await assistant.play(
            chat_id=chat_id,
            stream=stream,
            config=types.GroupCallConfig(auto_start=False),
        )

    async def stream_call(self, link):
        assistant = await group_assistant(self, config.LOGGER_ID)
        await assistant.play(
            chat_id=config.LOGGER_ID,
            stream=_make_stream(link, video=True),
            config=types.GroupCallConfig(auto_start=False),
        )
        await asyncio.sleep(0.2)
        await assistant.leave_call(config.LOGGER_ID, close=False)

    async def join_call(
        self,
        chat_id: int,
        original_chat_id: int,
        link,
        video: Union[bool, str] = None,
        image: Union[bool, str] = None,
    ):
        assistant = await group_assistant(self, chat_id)
        language = await get_lang(chat_id)
        _ = get_string(language)
        stream = _make_stream(link, video=bool(video))
        joined = False
        task = self._prejoin_tasks.pop(chat_id, None)
        if task is not None:
            await task
            prejoin_was_video = self._prejoin_video.pop(chat_id, False)
            if bool(video) == prejoin_was_video:
                try:
                    await assistant.play(
                        chat_id=chat_id,
                        stream=stream,
                        config=types.GroupCallConfig(auto_start=False),
                    )
                    joined = True
                except Exception:
                    try:
                        await assistant.leave_call(chat_id, close=False)
                    except Exception:
                        pass
            else:
                try:
                    await assistant.leave_call(chat_id, close=False)
                except Exception:
                    pass
        if not joined:
            await self._assistant_join(assistant, chat_id, stream, _)
        await add_active_chat(chat_id)
        await music_on(chat_id)
        if video:
            await add_active_video_chat(chat_id)
        if await is_autoend():
            counter[chat_id] = {}
            users = len(await assistant.get_participants(chat_id))
            if users == 1:
                autoend[chat_id] = datetime.now() + timedelta(minutes=1)

    async def change_stream(self, client, chat_id):
        check = db.get(chat_id)
        popped = None
        loop = await get_loop(chat_id)
        try:
            if loop == 0:
                popped = check.pop(0)
            else:
                loop = loop - 1
                await set_loop(chat_id, loop)
            await auto_clean(popped)
            if not check:
                if not is_autoplay_suppressed(chat_id):
                    if await try_autoplay(chat_id, popped):
                        return
                await _clear_(chat_id)
                return await client.leave_call(chat_id, close=False)
        except:
            try:
                await _clear_(chat_id)
                return await client.leave_call(chat_id, close=False)
            except:
                return
        else:
            queued = check[0]["file"]
            language = await get_lang(chat_id)
            _ = get_string(language)
            title = (check[0]["title"]).title()
            user = check[0]["by"]
            original_chat_id = check[0]["chat_id"]
            streamtype = check[0]["streamtype"]
            videoid = check[0]["vidid"]
            if videoid and videoid not in ("telegram", "soundcloud"):
                record_played(chat_id, videoid)
                try:
                    record_user_track(chat_id, check[0].get("user_id") or user, check[0])
                except Exception:
                    pass
            db[chat_id][0]["played"] = 0
            exis = (check[0]).get("old_dur")
            if exis:
                db[chat_id][0]["dur"] = exis
                db[chat_id][0]["seconds"] = check[0]["old_second"]
                db[chat_id][0]["speed_path"] = None
                db[chat_id][0]["speed"] = 1.0
            video = True if str(streamtype) == "video" else False
            if "live_" in queued:
                n, link = await YouTube.video(videoid, True)
                if n == 0:
                    return await app.send_message(
                        original_chat_id,
                        text=_["call_6"],
                    )
                stream = _make_stream(link, video=video)
                try:
                    await client.play(
                        chat_id=chat_id,
                        stream=stream,
                        config=types.GroupCallConfig(auto_start=False),
                    )
                except Exception:
                    return await app.send_message(
                        original_chat_id,
                        text=_["call_6"],
                    )
                img = await get_thumb(videoid)
                run = await send_now_playing_rich(
                    app,
                    chat_id,
                    original_chat_id,
                    img,
                    _["stream_1"].format(
                        f"https://t.me/{app.username}?start=info_{videoid}",
                        title[:23],
                        check[0]["dur"],
                        user,
                    ),
                )
                db[chat_id][0]["mystic"] = run
                db[chat_id][0]["markup"] = "tg"
            elif "vid_" in queued:
                mystic = await app.send_message(original_chat_id, _["call_7"])
                try:
                    file_path, direct = await YouTube.download(
                        videoid,
                        mystic,
                        videoid=True,
                        video=True if str(streamtype) == "video" else False,
                    )
                except:
                    return await mystic.edit_text(
                        _["call_6"], disable_web_page_preview=True
                    )
                stream = _make_stream(file_path, video=video)
                try:
                    await client.play(
                        chat_id=chat_id,
                        stream=stream,
                        config=types.GroupCallConfig(auto_start=False),
                    )
                except:
                    return await app.send_message(
                        original_chat_id,
                        text=_["call_6"],
                    )
                img = await get_thumb(videoid)
                await mystic.delete()
                run = await send_now_playing_rich(
                    app,
                    chat_id,
                    original_chat_id,
                    img,
                    _["stream_1"].format(
                        f"https://t.me/{app.username}?start=info_{videoid}",
                        title[:23],
                        check[0]["dur"],
                        user,
                    ),
                )
                db[chat_id][0]["mystic"] = run
                db[chat_id][0]["markup"] = "stream"
            elif "index_" in queued:
                stream = _make_stream(videoid, video=str(streamtype) == "video")
                try:
                    await client.play(
                        chat_id=chat_id,
                        stream=stream,
                        config=types.GroupCallConfig(auto_start=False),
                    )
                except:
                    return await app.send_message(
                        original_chat_id,
                        text=_["call_6"],
                    )
                run = await send_now_playing_rich(
                    app,
                    chat_id,
                    original_chat_id,
                    config.STREAM_IMG_URL,
                    _["stream_2"].format(user),
                )
                db[chat_id][0]["mystic"] = run
                db[chat_id][0]["markup"] = "tg"
            else:
                stream = _make_stream(queued, video=video)
                try:
                    await client.play(
                        chat_id=chat_id,
                        stream=stream,
                        config=types.GroupCallConfig(auto_start=False),
                    )
                except:
                    return await app.send_message(
                        original_chat_id,
                        text=_["call_6"],
                    )
                if videoid == "telegram":
                    run = await send_now_playing_rich(
                        app,
                        chat_id,
                        original_chat_id,
                        config.TELEGRAM_AUDIO_URL
                        if str(streamtype) == "audio"
                        else config.TELEGRAM_VIDEO_URL,
                        _["stream_1"].format(
                            config.SUPPORT_CHAT, title[:23], check[0]["dur"], user
                        ),
                    )
                    db[chat_id][0]["mystic"] = run
                    db[chat_id][0]["markup"] = "tg"
                elif videoid == "soundcloud":
                    run = await send_now_playing_rich(
                        app,
                        chat_id,
                        original_chat_id,
                        config.SOUNCLOUD_IMG_URL,
                        _["stream_1"].format(
                            config.SUPPORT_CHAT, title[:23], check[0]["dur"], user
                        ),
                    )
                    db[chat_id][0]["mystic"] = run
                    db[chat_id][0]["markup"] = "tg"
                else:
                    img = await get_thumb(videoid)
                    run = await send_now_playing_rich(
                        app,
                        chat_id,
                        original_chat_id,
                        img,
                        _["stream_1"].format(
                            f"https://t.me/{app.username}?start=info_{videoid}",
                            title[:23],
                            check[0]["dur"],
                            user,
                        ),
                    )
                    db[chat_id][0]["mystic"] = run
                    db[chat_id][0]["markup"] = "stream"

    async def ping(self):
        pings = []
        if config.STRING1:
            pings.append(self.one.ping)
        if config.STRING2:
            pings.append(self.two.ping)
        if config.STRING3:
            pings.append(self.three.ping)
        if config.STRING4:
            pings.append(self.four.ping)
        if config.STRING5:
            pings.append(self.five.ping)
        return str(round(sum(pings) / len(pings), 3))

    async def start(self):
        LOGGER(__name__).info("Starting PyTgCalls Client...\n")
        if config.STRING1:
            await self.one.start()
        if config.STRING2:
            await self.two.start()
        if config.STRING3:
            await self.three.start()
        if config.STRING4:
            await self.four.start()
        if config.STRING5:
            await self.five.start()

    async def decorators(self):
        for string, client in [
            (config.STRING1, self.one),
            (config.STRING2, self.two),
            (config.STRING3, self.three),
            (config.STRING4, self.four),
            (config.STRING5, self.five),
        ]:
            if not string:
                continue

            @client.on_update()
            async def _update_handler(_, update: types.Update, _client=client):
                if isinstance(update, types.StreamEnded):
                    if update.stream_type == types.StreamEnded.Type.AUDIO:
                        if update.chat_id in self._prejoin_tasks:
                            return
                        await self.change_stream(_client, update.chat_id)
                elif isinstance(update, types.ChatUpdate):
                    if update.status in [
                        types.ChatUpdate.Status.KICKED,
                        types.ChatUpdate.Status.LEFT_GROUP,
                        types.ChatUpdate.Status.CLOSED_VOICE_CHAT,
                    ]:
                        await self.stop_stream(update.chat_id)


SIMPLE = Call()
