import asyncio
import logging
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import discord
from discord import app_commands
from discord.ext import commands, tasks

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
        self.case_retention_days = settings.case_retention_days

    async def setup_hook(self):
        await self.tree.sync()

    async def on_ready(self):
        log.info("Connected as %s (%s)", self.user, self.user.id if self.user else "?")
        if not self.retention_loop.is_running():
            self.retention_loop.start()

    @tasks.loop(hours=24)
    async def retention_loop(self):
        cutoff = (datetime.now(UTC) - timedelta(days=self.case_retention_days)).isoformat()
        counts = await asyncio.to_thread(self.store.prune_before, cutoff)
        log.info("Retention cleanup completed: %s", counts)

    @retention_loop.before_loop
    async def before_retention_loop(self):
        await self.wait_until_ready()

    async def on_message(self, message: discord.Message):
        if message.author.bot or message.guild is None:
            return

        policy = await asyncio.to_thread(self.store.get_policy, message.guild.id)
        if message.channel.id in policy.ignored_channels:
            await self.process_commands(message)
            return
        if any(role.id in policy.trusted_roles for role in getattr(message.author, "roles", [])):
            await self.process_commands(message)
            return

        result = await asyncio.to_thread(
            self.engine.analyze, guild_id=message.guild.id,
            channel_id=message.channel.id, message_id=message.id,
            user_id=message.author.id, content=message.content, policy=policy,
        )
        if result.action is not Action.IGNORE:
            await asyncio.to_thread(self.store.save, result)
            log.info("Signal guild=%s user=%s score=%.3f action=%s",
                     message.guild.id, message.author.id, result.score, result.action.value)

        if result.action is Action.DELETE and self.mode == "enforce":
            me = message.guild.me
            if me and me.guild_permissions.manage_messages:
                try:
                    await message.delete()
                    await asyncio.to_thread(
                        self.store.log_action, message.guild.id,
                        self.user.id if self.user else None, message.author.id,
                        "auto_delete", "; ".join(s.reason for s in result.signals),
                    )
                except discord.HTTPException:
                    log.exception("Failed to delete flagged message")
        await self.process_commands(message)


bot = Ant1p1d0rBot()


def moderator_only():
    return app_commands.checks.has_permissions(manage_messages=True)


@bot.tree.command(name="ant1p1d0r", description="Show Ant1p1d0r moderation status")
@app_commands.guild_only()
@app_commands.default_permissions(manage_guild=True)
async def status(interaction: discord.Interaction):
    policy = await asyncio.to_thread(bot.store.get_policy, interaction.guild_id)
    embed = discord.Embed(title="Ant1p1d0r", color=discord.Color.blurple())
    embed.add_field(name="Mode", value=bot.mode, inline=True)
    embed.add_field(name="Review threshold", value=str(policy.review_threshold), inline=True)
    embed.add_field(name="Automatic deletion", value="Enabled" if policy.auto_delete else "Disabled",
                    inline=True)
    embed.add_field(name="Blocked domains", value=str(len(policy.blocked_domains)), inline=True)
    embed.add_field(name="Ignored channels", value=str(len(policy.ignored_channels)), inline=True)
    embed.add_field(name="Trusted roles", value=str(len(policy.trusted_roles)), inline=True)
    embed.add_field(name="Case retention", value=f"{bot.case_retention_days} days", inline=True)
    embed.set_footer(text="Hybrid moderation • local-first")
    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name="ant1p1d0r_policy", description="Configure moderation thresholds")
@app_commands.guild_only()
@app_commands.default_permissions(manage_guild=True)
@app_commands.describe(review_threshold="Risk score that sends a message to review (0.0–1.0)")
async def set_review_threshold(interaction: discord.Interaction,
                               review_threshold: app_commands.Range[float, 0.1, 1.0]):
    policy = await asyncio.to_thread(bot.store.get_policy, interaction.guild_id)
    updated = replace(policy, review_threshold=float(review_threshold))
    if updated.review_threshold < updated.log_threshold or updated.review_threshold > updated.delete_threshold:
        await interaction.response.send_message(
            "Threshold must be between the log and delete thresholds.", ephemeral=True
        )
        return
    await asyncio.to_thread(bot.store.set_policy, interaction.guild_id, updated)
    await interaction.response.send_message(
        f"Review threshold updated to {updated.review_threshold:.2f}.", ephemeral=True
    )


@bot.tree.command(name="mod_warn", description="Issue and record a moderation warning")
@app_commands.guild_only()
@moderator_only()
async def warn(interaction: discord.Interaction, member: discord.Member, reason: str):
    if (member.bot or member.id == interaction.user.id
            or member.top_role >= interaction.user.top_role):
        await interaction.response.send_message(
            "The selected member cannot be warned by this moderator.", ephemeral=True
        )
        return
    warning_id = await asyncio.to_thread(
        bot.store.add_warning, interaction.guild_id, member.id, interaction.user.id, reason
    )
    await asyncio.to_thread(
        bot.store.log_action, interaction.guild_id, interaction.user.id,
        member.id, "warning", reason, {"warning_id": warning_id},
    )
    try:
        await member.send(f"You received a moderation warning in **{interaction.guild.name}**.\nReason: {reason[:500]}")
    except discord.Forbidden:
        pass
    await interaction.response.send_message(
        f"Warning #{warning_id} recorded for {member.mention}.", ephemeral=True
    )


@bot.tree.command(name="mod_timeout", description="Temporarily restrict a member")
@app_commands.guild_only()
@moderator_only()
@app_commands.describe(minutes="Duration in minutes (1–10080)", reason="Reason for timeout")
async def timeout(interaction: discord.Interaction, member: discord.Member,
                  minutes: app_commands.Range[int, 1, 10080], reason: str):
    if (member.bot or member.id == interaction.user.id
            or member.top_role >= interaction.user.top_role):
        await interaction.response.send_message(
            "The selected member cannot be timed out by this moderator.", ephemeral=True
        )
        return
    try:
        await member.timeout(timedelta(minutes=int(minutes)), reason=reason[:500])
    except (discord.Forbidden, discord.HTTPException):
        await interaction.response.send_message("Discord rejected the timeout action.", ephemeral=True)
        return
    await asyncio.to_thread(
        bot.store.log_action, interaction.guild_id, interaction.user.id,
        member.id, "timeout", reason, {"minutes": int(minutes)},
    )
    await interaction.response.send_message(
        f"{member.mention} timed out for {minutes} minute(s).", ephemeral=True
    )


@bot.tree.command(name="mod_cases", description="Show the latest moderation detections")
@app_commands.guild_only()
@moderator_only()
async def cases(interaction: discord.Interaction):
    items = await asyncio.to_thread(bot.store.list_cases, interaction.guild_id, 8)
    if not items:
        await interaction.response.send_message("No moderation cases recorded yet.", ephemeral=True)
        return
    lines = []
    for item in items:
        review = item.get("review")
        status_text = f" • {review['decision']}" if review else " • pending"
        reasons = ", ".join(signal["reason"] for signal in item["signals"][:2]) or "No details"
        lines.append(
            f"• <@{item['user_id']}> — **{item['score']:.2f}** — "
            f"{item['action']}{status_text} — {reasons[:120]}"
        )
    await interaction.response.send_message("\n".join(lines), ephemeral=True)


@bot.tree.command(name="mod_review", description="Record a moderator decision for a case")
@app_commands.guild_only()
@moderator_only()
@app_commands.choices(decision=[
    app_commands.Choice(name="Confirm violation", value="confirmed"),
    app_commands.Choice(name="Dismiss false positive", value="dismissed"),
])
async def review(interaction: discord.Interaction, message_id: str,
                 decision: app_commands.Choice[str], note: str = ""):
    if not message_id.isdigit():
        await interaction.response.send_message("Message ID must be numeric.", ephemeral=True)
        return
    try:
        await asyncio.to_thread(
            bot.store.review_case, interaction.guild_id, int(message_id),
            interaction.user.id, decision.value, note,
        )
    except LookupError:
        await interaction.response.send_message("Moderation case not found.", ephemeral=True)
        return
    await asyncio.to_thread(
        bot.store.log_action, interaction.guild_id, interaction.user.id,
        None, "case_review", note or decision.value,
        {"message_id": int(message_id), "decision": decision.value},
    )
    await interaction.response.send_message(
        f"Case {message_id} marked as **{decision.value}**.", ephemeral=True
    )


@bot.tree.command(name="mod_domain", description="Add or remove a blocked domain")
@app_commands.guild_only()
@moderator_only()
@app_commands.choices(operation=[
    app_commands.Choice(name="Block", value="block"),
    app_commands.Choice(name="Unblock", value="unblock"),
])
async def domain_rule(interaction: discord.Interaction, domain: str,
                      operation: app_commands.Choice[str]):
    import re

    value = domain.strip().casefold().rstrip(".")
    if "://" in value:
        value = value.split("://", 1)[1].split("/", 1)[0]
    try:
        value = value.encode("idna").decode("ascii")
    except UnicodeError:
        await interaction.response.send_message("Invalid domain name.", ephemeral=True)
        return
    if not re.fullmatch(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\.(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?))*", value):
        await interaction.response.send_message("Enter a hostname, not a URL or path.", ephemeral=True)
        return

    policy = await asyncio.to_thread(bot.store.get_policy, interaction.guild_id)
    domains = set(policy.blocked_domains)
    if operation.value == "block":
        domains.add(value)
    else:
        domains.discard(value)
    await asyncio.to_thread(
        bot.store.set_policy, interaction.guild_id,
        replace(policy, blocked_domains=tuple(sorted(domains))),
    )
    await asyncio.to_thread(
        bot.store.log_action, interaction.guild_id, interaction.user.id, None,
        "domain_blocklist", f"{operation.value}: {value}",
    )
    await interaction.response.send_message(
        f"{value} {'added to' if operation.value == 'block' else 'removed from'} the blocklist.",
        ephemeral=True,
    )


@bot.tree.command(name="mod_ignore_channel", description="Exclude or include a channel in moderation")
@app_commands.guild_only()
@moderator_only()
@app_commands.choices(operation=[
    app_commands.Choice(name="Ignore", value="ignore"),
    app_commands.Choice(name="Monitor", value="monitor"),
])
async def ignore_channel(interaction: discord.Interaction, channel: discord.TextChannel,
                         operation: app_commands.Choice[str]):
    policy = await asyncio.to_thread(bot.store.get_policy, interaction.guild_id)
    channels = set(policy.ignored_channels)
    if operation.value == "ignore":
        channels.add(channel.id)
    else:
        channels.discard(channel.id)
    await asyncio.to_thread(
        bot.store.set_policy, interaction.guild_id,
        replace(policy, ignored_channels=tuple(sorted(channels))),
    )
    await interaction.response.send_message(
        f"{channel.mention} is now {'ignored' if operation.value == 'ignore' else 'monitored'}.",
        ephemeral=True,
    )


@bot.tree.command(name="mod_trust_role", description="Exclude or include a role in moderation")
@app_commands.guild_only()
@moderator_only()
@app_commands.choices(operation=[
    app_commands.Choice(name="Trust", value="trust"),
    app_commands.Choice(name="Monitor", value="monitor"),
])
async def trust_role(interaction: discord.Interaction, role: discord.Role,
                     operation: app_commands.Choice[str]):
    policy = await asyncio.to_thread(bot.store.get_policy, interaction.guild_id)
    roles = set(policy.trusted_roles)
    if operation.value == "trust":
        roles.add(role.id)
    else:
        roles.discard(role.id)
    await asyncio.to_thread(
        bot.store.set_policy, interaction.guild_id,
        replace(policy, trusted_roles=tuple(sorted(roles))),
    )
    await interaction.response.send_message(
        f"{role.mention} is now {'trusted' if operation.value == 'trust' else 'monitored'}.",
        ephemeral=True,
    )


@bot.tree.command(name="mod_autodelete", description="Enable or disable high-confidence auto-deletion")
@app_commands.guild_only()
@moderator_only()
async def auto_delete(interaction: discord.Interaction, enabled: bool):
    policy = await asyncio.to_thread(bot.store.get_policy, interaction.guild_id)
    await asyncio.to_thread(
        bot.store.set_policy, interaction.guild_id, replace(policy, auto_delete=enabled)
    )
    await asyncio.to_thread(
        bot.store.log_action, interaction.guild_id, interaction.user.id, None,
        "auto_delete_policy", f"enabled={enabled}",
    )
    if enabled and bot.mode != "enforce":
        detail = "Policy enabled; set MODERATION_MODE=enforce on the host before deletion can occur."
    else:
        detail = f"High-confidence automatic deletion {'enabled' if enabled else 'disabled'}."
    await interaction.response.send_message(detail, ephemeral=True)


def run() -> None:
    settings = get_settings()
    if not settings.discord_token:
        raise RuntimeError("DISCORD_TOKEN is required")
    logging.basicConfig(level=settings.log_level.upper())
    bot.run(settings.discord_token)
