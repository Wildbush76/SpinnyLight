from __future__ import annotations

from logging import getLogger
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands

from ..client.light_client import get_light_client
from .bot_settings import get_bot_settings


class ShreddedCabbageCommands(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self._bot = bot
        self._logger = getLogger(ShreddedCabbageCommands.__name__)
        self._settings = get_bot_settings()
        self._red_light_client = get_light_client()

    async def _send_file(
        self, interaction: discord.Interaction, file: Path, message: str | None = None
    ):
        if not file.exists():
            await interaction.response.send_message(f"File: {file.name} not found!")
            self._logger.warning(f"Send-File: Failed to file file: {file.name}")
            return
        file = discord.File(file)
        await interaction.response.send_message(content=message, file=file)

    @app_commands.command(name="trigger_light")
    async def _trigger_light(self, interaction: discord.Interaction):
        if not self._red_light_client.connected:
            await interaction.response.send_message(
                "Light not connected cannot trigger :C"
            )
            return

        self._red_light_client.trigger()
        await interaction.response.send_message(
            "https://klipy.com/gifs/alarm-red-alert-2"
        )

    @app_commands.command(name="status")
    async def _status(self, interaction: discord.Interaction):
        status = "✅" if self._red_light_client.connected else "❌"
        embed = discord.Embed(
            color=discord.Color.green(),
            title="Light Status",
            description=f"Status -> {status}",
        )
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(ShreddedCabbageCommands(bot))
