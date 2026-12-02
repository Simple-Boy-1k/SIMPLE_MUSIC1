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
import random
import asyncio
import config
from SIMPLE_MUSIC import app
from pyrogram import Client, filters, enums
from pyrogram.errors import RPCError
from pyrogram.types import ChatMemberUpdated
from os import environ
from typing import Union, Optional

LEFT_AUTO_DELETE_SECONDS = 20


async def _delete_left_msg_after_delay(message, delay: int = LEFT_AUTO_DELETE_SECONDS):
    await asyncio.sleep(delay)
    try:
        await message.delete()
    except Exception:
        pass


@app.on_chat_member_updated(filters.group, group=20)
async def member_has_left(client: app, member: ChatMemberUpdated):

    if (
        not member.new_chat_member
        and member.old_chat_member.status not in {
            "banned", "left", "restricted"
        }
        and member.old_chat_member
    ):
        pass
    else:
        return

    user = (
        member.old_chat_member.user
        if member.old_chat_member
        else member.from_user
    )

    try:
        text = f"**{user.first_name} ᴅᴇᴋʜʟᴏ ʙʜᴀɪ ʟᴇꜰᴛ ʜᴏ ɢʏᴀ 👀**"

        sent_msg = await client.send_message(
            chat_id=member.chat.id,
            text=text
        )
        asyncio.create_task(_delete_left_msg_after_delay(sent_msg, LEFT_AUTO_DELETE_SECONDS))

    except RPCError as e:
        print(e)
        return
