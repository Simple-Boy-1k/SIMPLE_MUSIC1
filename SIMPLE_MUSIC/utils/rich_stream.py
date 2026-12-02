import html
from pyrogram.types import InlineKeyboardMarkup

import config
from SIMPLE_MUSIC.utils.inline.play import stream_markup


def _esc(val) -> str:
    return html.escape(str(val or ""))


def _parse_stream_text(text: str, chat_id: int) -> str:
    lines = [ln.strip() for ln in str(text or "").splitlines() if ln.strip()]
    title = lines[0] if len(lines) > 0 else "Track"
    duration = lines[1] if len(lines) > 1 else "00:00"
    by = lines[2] if len(lines) > 2 else "ᴀᴜᴛᴏᴘʟᴀʏ"
    url = lines[3] if len(lines) > 3 else (getattr(config, "SUPPORT_CHAT", None) or "https://t.me")

    return (
        f"🥀 <b>ɴᴏᴡ ᴘʟᴀʏɪɴɢ:</b> <a href=\"{_esc(url)}\">{_esc(title[:28])}</a>\n"
        f"⏳ <b>ᴅᴜʀᴀᴛɪᴏɴ:</b> <code>{_esc(duration)}</code>\n"
        f"👤 <b>ʀᴇǫᴜᴇsᴛᴇᴅ ʙʏ:</b> {_esc(by)}"
    )


async def send_now_playing_rich(client, chat_id: int, original_chat_id: int, img, text: str, _=None):
    lang_map = _ if isinstance(_, dict) else {}
    markup = InlineKeyboardMarkup(stream_markup(lang_map, chat_id))
    formatted = _parse_stream_text(text, chat_id)
    return await client.send_message(
        chat_id=original_chat_id,
        text=formatted,
        reply_markup=markup,
        disable_web_page_preview=True,
    )
