# -----------------------------------------------
# SIMPLE MUSIC - AUTO PM PROMOTION
# Developed by: Simple Boy
# -----------------------------------------------

import html
import logging
import re

import aiohttp
from pyrogram import enums, filters
from pyrogram.types import ChatJoinRequest, ChatMemberUpdated, Message

import config
from SIMPLE_MUSIC import app
from SIMPLE_MUSIC.utils.inline.start import private_panel
from strings import get_string

LOGGER = logging.getLogger(__name__)

BOT_API = f"https://api.telegram.org/bot{config.BOT_TOKEN}"
GREEN_STYLE = enums.ButtonStyle.SUCCESS

# Yahan se jo link set karoge wahi "girls hostel" inline button mein set hoga
EXTRA_GROUP_LINK = "https://t.me/+CBnAUbPjGdlmYzBk"

# Teeno buttons ke liye alag-alag (unique) custom emoji IDs
PROMO_BUTTON_EMOJI_IDS = {
    "add_group": "5346004239246183111",
    "network": "5258152182150077732",
    "girls_hostel": "6217238862045910969",
}

_NORMAL_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0001F1E6-\U0001F1FF"
    "\uFE0F\u20E3"
    "]+",
    flags=re.UNICODE,
)

ADMIN_GROUPS: set[int] = set()


def _clean_text(text: str) -> str:
    cleaned = _NORMAL_EMOJI_RE.sub("", str(text or "")).strip()
    return re.sub(r"\s{2,}", " ", cleaned)


def _has_valid_emoji_id(key: str) -> bool:
    raw_id = PROMO_BUTTON_EMOJI_IDS.get(key)
    if raw_id is None:
        return False
    return bool(str(raw_id).strip().isdigit())


def _btn_text(text: str, key: str) -> str:
    cleaned = _clean_text(text)
    if _has_valid_emoji_id(key):
        return cleaned if cleaned else " "
    return cleaned


def _build_inline_url_button(text: str, url: str, key: str) -> dict:
    btn = {
        "text": _btn_text(text, key),
        "url": url,
    }
    if getattr(config, "BUTTON_COLOUR", True):
        btn["style"] = "success"
    raw_id = PROMO_BUTTON_EMOJI_IDS.get(key)
    if raw_id and str(raw_id).strip().isdigit():
        btn["icon_custom_emoji_id"] = str(raw_id).strip()
    return btn


def strip_html_tags(text: str) -> str:
    cleaned = re.sub(r"<[^>]+>", "", text or "")
    return html.unescape(cleaned)


def get_bot_username() -> str:
    # contacts.ResolveUsername flood wait se bachne ke liye cached/config username hi use karein
    me = getattr(app, "me", None)
    username = getattr(me, "username", None) or getattr(config, "BOT_USERNAME", "")
    return str(username or "").lstrip("@").strip()


def get_promotion_photo() -> str | None:
    """config se DP / start image URL uthata hai."""
    candidates = [
        getattr(config, "START_IMG_URL", None),
        getattr(config, "START_PIC", None),
        getattr(config, "PING_IMG_URL", None),
        getattr(config, "STATS_IMG_URL", None),
    ]
    for img in candidates:
        if img and str(img).strip():
            return str(img).strip()
    return None


def get_configured_extra_link() -> str:
    """Jo link set hai wahi 'girls hostel' button ke URL mein set hoga."""
    for val in (
        getattr(config, "PROMO_GIRLS_GROUP_LINK", None),
        getattr(config, "GIRLS_GROUP_LINK", None),
        EXTRA_GROUP_LINK,
        getattr(config, "SUPPORT_GROUP", None),
        "https://t.me/telegram",
    ):
        if val and str(val).strip():
            return str(val).strip()
    return "https://t.me/telegram"


def find_panel_url_by_text(_, target_text: str) -> str | None:
    if not target_text:
        return None
    try:
        panel = private_panel(_)
        for row in panel:
            for button in row:
                btn_text = getattr(button, "text", None)
                btn_url = getattr(button, "url", None)
                if btn_text == target_text and btn_url:
                    return btn_url
    except Exception:
        LOGGER.debug("Skipping private_panel lookup in auto PM")
    return None


def make_promotion_keyboard(_):
    """Auto PM ke liye 3 inline URL buttons:
    1. add me in your group
    2. network
    3. girls hostel (EXTRA_GROUP_LINK / configured link ke saath)
    """
    bot_username = get_bot_username()

    btn_add_group = "ᴀᴅᴅ ᴍᴇ ɪɴ ʏᴏᴜʀ ɢʀᴏᴜᴘ"
    btn_network = "ɴᴇᴛᴡᴏʀᴋ"
    btn_girls_hostel = "ɢɪʀʟs ʜᴏsᴛᴇʟ"

    add_group_url = (
        f"https://t.me/{bot_username}?startgroup=true"
        if bot_username
        else getattr(config, "SUPPORT_GROUP", "https://t.me/telegram")
    )

    panel_network_label = _["S_B_2"] if "S_B_2" in _ else ""
    network_url = (
        find_panel_url_by_text(_, panel_network_label)
        or getattr(config, "SUPPORT_GROUP", None)
        or getattr(config, "NETWORK_URL", None)
        or getattr(config, "GROUP_LINK", None)
        or "https://t.me/telegram"
    )

    girls_hostel_url = get_configured_extra_link()

    keyboard = [
        [
            _build_inline_url_button(btn_add_group, add_group_url, "add_group"),
        ],
        [
            _build_inline_url_button(btn_network, network_url, "network"),
            _build_inline_url_button(btn_girls_hostel, girls_hostel_url, "girls_hostel"),
        ],
    ]

    return {"inline_keyboard": keyboard}


def build_caption(_, user_id: int, first_name_raw: str | None) -> str:
    clean_name = _clean_text(first_name_raw or "Friend") or "Friend"
    first_name = html.escape(clean_name)
    mention = f'<a href="tg://user?id={user_id}">{first_name}</a>'

    me = getattr(app, "me", None)
    bot_name = _clean_text(getattr(me, "first_name", None) or getattr(config, "BOT_NAME", None) or "Music Bot") or "Music Bot"
    bot_username = get_bot_username()
    bot_id = getattr(me, "id", None) or getattr(config, "BOT_ID", None)

    if bot_username:
        bot_mention = f'<a href="https://t.me/{html.escape(bot_username)}">{html.escape(bot_name)}</a>'
    elif bot_id:
        bot_mention = f'<a href="tg://user?id={bot_id}">{html.escape(bot_name)}</a>'
    else:
        bot_mention = f"<b>{html.escape(bot_name)}</b>"

    if "start_2" in _:
        raw_cap = _["start_2"].format(
            mention,
            bot_mention,
            html.escape("Mina 0.5s"),
            html.escape("0.2 GB"),
            html.escape("1.2%"),
            html.escape("14%"),
            html.escape("Fast"),
            html.escape("Active"),
        )
        return _clean_text(raw_cap)

    return _clean_text(f"<b>Hello {mention}! Welcome to {bot_mention}</b>")


async def bot_api_post(method: str, payload: dict, log_error: bool = True) -> dict:
    url = f"{BOT_API}/{method}"
    timeout = aiohttp.ClientTimeout(total=30)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, json=payload) as resp:
            data = await resp.json()
            if not data.get("ok") and log_error:
                LOGGER.error("Telegram Bot API %s error: %s", method, data)
            return data


async def send_promotion_pm(
    user_id: int,
    first_name: str | None,
    is_bot: bool = False,
    source: str = "promo",
):
    """User ke PM mein sirf pehla message bhejta hai (koi extra link message ya pin nahi)."""
    if not user_id or is_bot:
        return

    try:
        _ = get_string("en")
        caption = build_caption(_, user_id, first_name)
        reply_markup = make_promotion_keyboard(_)
        photo = get_promotion_photo()

        if photo:
            payload = {
                "chat_id": user_id,
                "photo": photo,
                "caption": caption,
                "parse_mode": "HTML",
                "reply_markup": reply_markup,
            }
            result = await bot_api_post("sendPhoto", payload, log_error=False)

            if not result.get("ok"):
                desc = str(result.get("description", ""))
                if "can't parse entities" in desc:
                    fallback_payload = {
                        "chat_id": user_id,
                        "photo": photo,
                        "caption": strip_html_tags(caption),
                        "reply_markup": reply_markup,
                    }
                    result = await bot_api_post("sendPhoto", fallback_payload, log_error=False)

                if not result.get("ok"):
                    new_desc = str(result.get("description", ""))
                    if (
                        "bot can't initiate conversation" in new_desc.lower()
                        or "blocked" in new_desc.lower()
                    ):
                        LOGGER.warning(
                            "User %s hasn't started bot or blocked PM (%s)",
                            user_id,
                            source,
                        )
                        return

                    msg_payload = {
                        "chat_id": user_id,
                        "text": strip_html_tags(caption),
                        "link_preview_options": {"is_disabled": True},
                        "reply_markup": reply_markup,
                    }
                    result = await bot_api_post("sendMessage", msg_payload, log_error=True)
        else:
            msg_payload = {
                "chat_id": user_id,
                "text": caption,
                "parse_mode": "HTML",
                "link_preview_options": {"is_disabled": True},
                "reply_markup": reply_markup,
            }
            result = await bot_api_post("sendMessage", msg_payload, log_error=True)

        if result.get("ok"):
            LOGGER.info("Promotion PM sent to user %s via %s", user_id, source)

    except Exception:
        LOGGER.exception("Failed to send promotion PM to %s", user_id)


@app.on_chat_join_request()
async def on_join_request(_, join_request: ChatJoinRequest):
    user = join_request.from_user
    if not user:
        return
    LOGGER.info(
        "Join request received from user %s in chat %s",
        user.id,
        join_request.chat.id if join_request.chat else None,
    )
    await send_promotion_pm(
        user_id=user.id,
        first_name=user.first_name,
        is_bot=bool(user.is_bot),
        source="chat_join_request",
    )


@app.on_chat_member_updated()
async def on_chat_member_update(_, update: ChatMemberUpdated):
    if update.new_chat_member and update.new_chat_member.user and update.new_chat_member.user.is_self:
        chat_id = update.chat.id if update.chat else None
        status = getattr(
            update.new_chat_member.status,
            "value",
            str(update.new_chat_member.status),
        ).lower()
        if chat_id and status in {
            "administrator",
            "creator",
            "chatmemberstatus.administrator",
            "chatmemberstatus.creator",
        }:
            ADMIN_GROUPS.add(chat_id)
            LOGGER.info("Bot promoted to %s in chat %s", status, chat_id)
        elif chat_id and status in {
            "left",
            "banned",
            "kicked",
            "chatmemberstatus.left",
            "chatmemberstatus.banned",
        }:
            ADMIN_GROUPS.discard(chat_id)
        return

    old_m = update.old_chat_member
    new_m = update.new_chat_member
    if not new_m or not new_m.user:
        return

    old_status = (
        getattr(old_m.status, "value", str(old_m.status)).lower()
        if old_m and old_m.status
        else "left"
    )
    new_status = (
        getattr(new_m.status, "value", str(new_m.status)).lower()
        if new_m.status
        else ""
    )

    joined_set = {
        "member",
        "administrator",
        "creator",
        "chatmemberstatus.member",
        "chatmemberstatus.administrator",
        "chatmemberstatus.creator",
    }
    left_set = {
        "left",
        "banned",
        "kicked",
        "restricted",
        "chatmemberstatus.left",
        "chatmemberstatus.banned",
        "chatmemberstatus.kicked",
        "",
    }

    if old_status in left_set and new_status in joined_set:
        user = new_m.user
        LOGGER.info(
            "Member joined: user %s in chat %s",
            user.id,
            update.chat.id if update.chat else None,
        )
        await send_promotion_pm(
            user_id=user.id,
            first_name=user.first_name,
            is_bot=bool(user.is_bot),
            source="chat_member_join",
        )


@app.on_message(filters.new_chat_members)
async def on_new_members_service(_, message: Message):
    if not message.new_chat_members:
        return
    chat_id = message.chat.id if message.chat else None
    for member in message.new_chat_members:
        if not member or member.is_bot:
            continue
        LOGGER.info("New member service message: user %s in chat %s", member.id, chat_id)
        await send_promotion_pm(
            user_id=member.id,
            first_name=member.first_name,
            is_bot=bool(member.is_bot),
            source="new_chat_members",
        )
