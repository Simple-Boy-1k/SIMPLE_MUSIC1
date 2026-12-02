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
import time
from pyrogram import Client, errors
from pyrogram.enums import ChatMemberStatus, ParseMode
import config
from ..logging import LOGGER


class SIMPLE(Client):
    def __init__(self):
        LOGGER(__name__).info("Starting Bot...")
        self._attempt_counter = 0
        self._init_client(fresh=False)

    def _init_client(self, fresh: bool = True):
        self._attempt_counter += 1
        session_name = (
            "SIMPLE_MUSIC"
            if not fresh
            else f"SIMPLE_MUSIC_{self._attempt_counter}_{int(time.time()) % 100000}"
        )
        super().__init__(
            name=session_name,
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            bot_token="".join(str(config.BOT_TOKEN or "").split()).strip(),
            in_memory=True,
            max_concurrent_transmissions=7,
        )

    async def safe_reset(self):
        try:
            if getattr(self, "is_connected", False):
                await super().disconnect()
        except Exception:
            pass
        self._init_client(fresh=True)

    async def start(self):
        try:
            await super().start()
        except Exception:
            await self.safe_reset()
            raise

        self.id = self.me.id
        self.name = (self.me.first_name + " " + (self.me.last_name or "")).strip()
        self.username = self.me.username
        self.mention = self.me.mention

        try:
            await self.send_message(
                chat_id=config.LOGGER_ID,
                text=(
                    f"<u><b>» {self.mention} ʙᴏᴛ sᴛᴀʀᴛᴇᴅ :</b></u>\n\n"
                    f"ɪᴅ : <code>{self.id}</code>\n"
                    f"ɴᴀᴍᴇ : {self.name}\n"
                    f"ᴜsᴇʀɴᴀᴍᴇ : @{self.username}"
                ),
            )
        except (errors.ChannelInvalid, errors.PeerIdInvalid):
            LOGGER(__name__).error(
                "Bot has failed to access the log group/channel. Make sure that you have added your bot to your log group/channel."
            )
            exit()
        except Exception as ex:
            LOGGER(__name__).error(
                f"Bot has failed to access the log group/channel.\n  Reason : {type(ex).__name__}."
            )
            exit()

        a = await self.get_chat_member(config.LOGGER_ID, self.id)
        if a.status != ChatMemberStatus.ADMINISTRATOR:
            LOGGER(__name__).error(
                "Please promote your bot as an admin in your log group/channel."
            )
            exit()
        LOGGER(__name__).info(f"Music Bot Started as {self.name}")

    async def stop(self):
        try:
            await super().stop()
        except Exception:
            pass
