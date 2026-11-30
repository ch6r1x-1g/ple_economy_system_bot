from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import discord
from discord import app_commands
from discord.ext import commands

from economy import EconomyStore
from presentation import guild_id, send_card

log = logging.getLogger("points-bot.daily")


class Daily(commands.Cog):
    def __init__(self, store: EconomyStore, reward: int, timezone: ZoneInfo) -> None:
        self.store = store
        self.reward = reward
        self.timezone = timezone

    @app_commands.command(name="일일", description="하루 한 번 월령을 받습니다.")
    @app_commands.guild_only()
    async def daily(self, interaction: discord.Interaction) -> None:
        today = datetime.now(self.timezone).date().isoformat()
        claimed, value = await asyncio.to_thread(
            self.store.claim_daily,
            guild_id(interaction),
            interaction.user.id,
            today,
            self.reward,
        )
        if not claimed:
            # Nothing is granted here, so the notice stays private and can
            # still include the balance.
            await send_card(
                interaction,
                "오늘 보상은 이미 받았습니다",
                f"현재 잔액: **{value:,} 월령**",
                color=discord.Color.orange(),
                ephemeral=True,
            )
            return

        # Legal review [법률-적합성-신청/18]: a public card may carry only the
        # reward receipt and the amount paid, so the balance is kept out of it and
        # sent afterwards as a card only the claimant can see.
        try:
            await send_card(
                interaction,
                "일일 보상 지급 완료",
                f"일일 보상 **{self.reward:,} 월령**를 받았습니다!",
                color=discord.Color.green(),
                ephemeral=False,
            )
        except discord.HTTPException:
            # The reward is already saved; never report it as a failed command.
            log.exception("Could not announce daily reward for %s", interaction.user.id)

        try:
            await send_card(
                interaction,
                "현재 보유 월령",
                f"현재 잔액: **{value:,} 월령**\n"
                "> 이 잔액 안내는 본인에게만 보입니다.",
                color=discord.Color.green(),
                ephemeral=True,
            )
        except discord.HTTPException:
            log.exception("Could not send daily balance for %s", interaction.user.id)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Daily(bot.store, bot.settings.daily_reward, bot.settings.timezone))
