import logging

import discord
from discord.ext import commands

from .moderation.engine import ModerationEngine
from .moderation.schemas import Action
from .settings import get_settings
from .storage import CaseStore


log = logging.getLogger("ant1p1d0r")


class Ant1p1d0rBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)
        settings = get_settings()
        self.store = CaseStore(settings.database_path)
        self.engine = ModerationEngine()
        self.mode = settings.moderation_mode

    async def on_ready(self):
        log.info("Connected as %s (%s)", self.user, self.user.id if self.user else "?")

    async def on_message(self, message: discord.Message):
        if message.author.bot or message.guild is None:
            return

        result = self.engine.analyze(
            guild_id=message.guild.id,
            channel_id=message.channel.id,
            message_id=message.id,
            user_id=message.author.id,
            content=message.content,
        )
        if result.action is not Action.IGNORE:
            self.store.save(result)
            log.info(
                "Moderation signal guild=%s user=%s score=%.3f action=%s",
                message.guild.id, message.author.id, result.score, result.action.value,
            )

        # Enforcement is deliberately disabled in the initial release.
        # Review mode records signals; it never deletes or times out users.
        await self.process_commands(message)


def run() -> None:
    settings = get_settings()
    if not settings.discord_token:
        raise RuntimeError("DISCORD_TOKEN is required")
    logging.basicConfig(level=settings.log_level.upper())
    Ant1p1d0rBot().run(settings.discord_token)
