"""
Honeytrap Cog - Anti-spam/anti-raid mechanism
Catches users posting in a designated honeytrap channel and applies actions

Developed by Mr_Freak_cmd (https://github.com/BlackBox-cmd)
"""
import discord
import logging
from discord.ext import commands
from discord import app_commands
from datetime import timedelta
from typing import Optional
from config import (
    ACTION_TYPES,
    DEFAULT_ACTION,
    DEFAULT_TIMEOUT_DURATION,
    REQUIRED_PERMISSIONS,
    ACTION_DISPLAY_NAMES,
    BOT_VERSION,
)
from utils.database import HoneytrapDatabase
from utils.logger import log_action, log_configuration
from utils.permissions import check_bot_permissions, is_admin, format_permission_names

logger = logging.getLogger(__name__)


class ActionCounterView(discord.ui.View):
    """View with dynamic action counter button"""
    
    def __init__(self, guild_id: int, db: HoneytrapDatabase):
        super().__init__()
        self.guild_id = guild_id
        self.db = db
    
    @discord.ui.button(label="🎯 Catches: 0", style=discord.ButtonStyle.danger, disabled=True)
    async def action_counter(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Display current action count"""
        count = self.db.get_action_count(self.guild_id)
        await interaction.response.defer()


class Honeytrap(commands.Cog):
    """Honeytrap anti-spam/anti-raid system"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = HoneytrapDatabase()

    honeytrap_group = app_commands.Group(name="honeytrap", description="Honeytrap configuration commands")

    @honeytrap_group.command(name="help", description="Get help about the Honeytrap bot")
    async def help_command(self, interaction: discord.Interaction):
        """Display comprehensive help information about the Honeytrap bot"""
        # Main help embed
        embed1 = discord.Embed(
            title="🪤 Honeytrap Bot Help",
            description="An anti-spam/anti-raid mechanism that catches users posting in a designated honeytrap channel.",
            color=discord.Color.orange(),
        )
        
        # Bot Identity
        embed1.add_field(
            name="👤 Bot Information",
            value="**Developed by:** [Mr_Freak_cmd](https://github.com/BlackBox-cmd)\n**GitHub:** [BlackBox-cmd](https://github.com/BlackBox-cmd)\n**Version:** v{}".format(BOT_VERSION),
            inline=False,
        )
        
        # Quick Start
        embed1.add_field(
            name="🚀 Quick Start",
            value=
                "1. Create a honeytrap channel (e.g., #honeytrap)\n"
                "2. Use `/honeytrap configure #honeytrap timeout` to set it up\n"
                "3. Optionally add a log channel to track actions\n"
                "4. Users posting in the honeytrap channel will be actioned",
            inline=False,
        )
        
        # Key Features
        embed1.add_field(
            name="✨ Key Features",
            value=
                "• **Multiple Actions:** Timeout (24h), Ban, Kick, Warn, or Disable\n"
                "• **Admin Immunity:** Server admins can't be caught\n"
                "• **Custom Messages:** Send personalized DMs to caught users\n"
                "• **Action Logging:** Track all catches in a designated log channel\n"
                "• **Smart Permissions:** Bot validates required permissions before acting",
            inline=False,
        )
        
        # Commands Overview
        embed2 = discord.Embed(
            title="📋 Available Commands",
            description="All honeytrap commands use slash commands for easy access.",
            color=discord.Color.blue(),
        )
        
        embed2.add_field(
            name="/honeytrap configure",
            value="Set up honeytrap for your server (requires Manage Server)",
            inline=False,
        )
        embed2.add_field(
            name="/honeytrap message",
            value="Set a custom DM message for caught users",
            inline=False,
        )
        embed2.add_field(
            name="/honeytrap status",
            value="View current honeytrap configuration and statistics",
            inline=False,
        )
        embed2.add_field(
            name="/honeytrap enable",
            value="Enable honeytrap (requires Manage Server)",
            inline=False,
        )
        embed2.add_field(
            name="/honeytrap disable",
            value="Disable honeytrap (requires Manage Server)",
            inline=False,
        )
        embed2.add_field(
            name="/honeytrap reset",
            value="Reset the catch counter (requires Manage Server)",
            inline=False,
        )
        embed2.add_field(
            name="/honeytrap stats",
            value="View global and local honeytrap statistics",
            inline=False,
        )
        
        embed2.set_footer(text="For more info, visit the GitHub repository")
        
        await interaction.response.send_message(embeds=[embed1, embed2])

    @honeytrap_group.command(name="configure", description="Configure the honeytrap system")
    @app_commands.describe(
        channel="The honeytrap channel to monitor",
        action="Action to take (timeout, ban, warn, disable)",
        log_channel="Channel to log actions (optional)",
    )
    @app_commands.choices(
        action=[
            app_commands.Choice(name="Timeout (24h)", value="timeout"),
            app_commands.Choice(name="Kick", value="kick"),
            app_commands.Choice(name="Ban", value="ban"),
            app_commands.Choice(name="Warn", value="warn"),
            app_commands.Choice(name="Disable", value="disable"),
        ]
    )
    async def honeytrap_configure(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        action: str = DEFAULT_ACTION,
        log_channel: Optional[discord.TextChannel] = None,
    ):
        """Configure the honeytrap system for this server"""
        # Check permissions
        if not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message(
                "❌ You need `Manage Server` permission to use this command.",
                ephemeral=True,
            )
            return

        # Validate action type
        if action.lower() not in ACTION_TYPES:
            await interaction.response.send_message(
                f"❌ Invalid action type. Available actions: {', '.join(ACTION_TYPES.keys())}",
                ephemeral=True,
            )
            return

        # Check required permissions for the chosen action
        if action.lower() in REQUIRED_PERMISSIONS:
            required_perm = REQUIRED_PERMISSIONS[action.lower()]
            has_perms, missing = check_bot_permissions(interaction.guild, [required_perm])
            
            if not has_perms:
                await interaction.response.send_message(
                    f"❌ Bot missing required permission(s): {format_permission_names(missing)}",
                    ephemeral=True,
                )
                return

        # Store configuration
        self.db.set_honeytrap(
            guild_id=interaction.guild.id,
            honeytrap_channel_id=channel.id,
            log_channel_id=log_channel.id if log_channel else None,
            action_type=action.lower(),
            enabled=True,
        )

        # Send warning embed to honeytrap channel
        await self._send_honeytrap_warning(channel, action.lower())

        # Log configuration if log_channel provided
        if log_channel:
            config = self.db.get_honeytrap(interaction.guild.id)
            await log_configuration(log_channel, interaction.guild, config, "configured")

        embed = discord.Embed(
            title="✅ Honeytrap Configured",
            description=f"Honeytrap system has been set up for {interaction.guild.name}",
            color=discord.Color.green(),
        )
        embed.add_field(name="Channel", value=channel.mention, inline=True)
        embed.add_field(name="Action", value=action.capitalize(), inline=True)
        
        if log_channel:
            embed.add_field(name="Log Channel", value=log_channel.mention, inline=True)
        
        embed.add_field(
            name="Status",
            value="🟢 Active - Ready to catch spammers",
            inline=False,
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)


    @honeytrap_group.command(name="message", description="Set a custom DM message for caught users")
    @app_commands.describe(message="The message to send to caught users")
    async def set_custom_message(self, interaction: discord.Interaction, message: str):
        """Set a custom DM message for users caught by honeytrap"""
        # Check permissions
        if not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message(
                "❌ You need `Manage Server` permission to use this command.",
                ephemeral=True,
            )
            return

        config = self.db.get_honeytrap(interaction.guild.id)
        
        if not config:
            await interaction.response.send_message(
                "❌ Honeytrap not configured. Use `/honeytrap configure` first.",
                ephemeral=True,
            )
            return

        self.db.update_honeytrap(interaction.guild.id, custom_message=message)

        embed = discord.Embed(
            title="✅ Custom Message Updated",
            description="Caught users will now receive your custom message",
            color=discord.Color.green(),
        )
        embed.add_field(name="Message", value=message, inline=False)
        
        await interaction.response.send_message(embed=embed)

    @honeytrap_group.command(name="status", description="Show the current honeytrap configuration")
    async def honeytrap_status(self, interaction: discord.Interaction):
        """Show the current honeytrap configuration"""
        # Check permissions
        if not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message(
                "❌ You need `Manage Server` permission to use this command.",
                ephemeral=True,
            )
            return

        config = self.db.get_honeytrap(interaction.guild.id)

        if not config:
            await interaction.response.send_message(
                "❌ Honeytrap not configured for this server.",
                ephemeral=True,
            )
            return

        honeytrap_channel = interaction.guild.get_channel(config["honeytrap_channel_id"])
        log_channel = (
            interaction.guild.get_channel(config["log_channel_id"])
            if config.get("log_channel_id")
            else None
        )

        embed = discord.Embed(
            title="🪤 Honeytrap Status",
            description=f"Honeytrap configuration for {interaction.guild.name}",
            color=discord.Color.blue(),
        )
        embed.add_field(
            name="Channel",
            value=honeytrap_channel.mention if honeytrap_channel else "❌ Deleted",
            inline=True,
        )
        embed.add_field(name="Action Type", value=config["action_type"].capitalize(), inline=True)
        embed.add_field(name="Enabled", value="🟢 Yes" if config["enabled"] else "🔴 No", inline=True)
        embed.add_field(
            name="Log Channel",
            value=log_channel.mention if log_channel else "Not set",
            inline=True,
        )
        embed.add_field(
            name="Total Catches",
            value=f"🎯 {self.db.get_action_count(interaction.guild.id)}",
            inline=True,
        )
        
        if config.get("custom_message"):
            embed.add_field(name="Custom Message", value=config["custom_message"], inline=False)

        await interaction.response.send_message(embed=embed)

    @honeytrap_group.command(name="disable", description="Disable honeytrap for this server")
    async def disable_honeytrap(self, interaction: discord.Interaction):
        """Disable honeytrap for this server"""
        # Check permissions
        if not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message(
                "❌ You need `Manage Server` permission to use this command.",
                ephemeral=True,
            )
            return

        config = self.db.get_honeytrap(interaction.guild.id)

        if not config:
            await interaction.response.send_message(
                "❌ Honeytrap not configured for this server.",
                ephemeral=True,
            )
            return

        self.db.update_honeytrap(interaction.guild.id, enabled=False)

        embed = discord.Embed(
            title="🔴 Honeytrap Disabled",
            description="Honeytrap system is now inactive",
            color=discord.Color.red(),
        )
        
        await interaction.response.send_message(embed=embed)

    @honeytrap_group.command(name="enable", description="Enable honeytrap for this server")
    async def enable_honeytrap(self, interaction: discord.Interaction):
        """Enable honeytrap for this server"""
        # Check permissions
        if not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message(
                "❌ You need `Manage Server` permission to use this command.",
                ephemeral=True,
            )
            return

        config = self.db.get_honeytrap(interaction.guild.id)

        if not config:
            await interaction.response.send_message(
                "❌ Honeytrap not configured for this server.",
                ephemeral=True,
            )
            return

        self.db.update_honeytrap(interaction.guild.id, enabled=True)

        embed = discord.Embed(
            title="🟢 Honeytrap Enabled",
            description="Honeytrap system is now active",
            color=discord.Color.green(),
        )
        
        await interaction.response.send_message(embed=embed)

    @honeytrap_group.command(name="reset", description="Reset the action counter")
    async def reset_counter(self, interaction: discord.Interaction):
        """Reset the action counter for this server"""
        # Check permissions
        if not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message(
                "❌ You need `Manage Server` permission to use this command.",
                ephemeral=True,
            )
            return

        config = self.db.get_honeytrap(interaction.guild.id)

        if not config:
            await interaction.response.send_message(
                "❌ Honeytrap not configured for this server.",
                ephemeral=True,
            )
            return

        self.db.reset_action_count(interaction.guild.id)

        embed = discord.Embed(
            title="🔄 Counter Reset",
            description="Action counter has been reset to 0",
            color=discord.Color.blue(),
        )
        
        await interaction.response.send_message(embed=embed)

    @honeytrap_group.command(name="stats", description="View global honeytrap statistics")
    async def bot_stats(self, interaction: discord.Interaction):
        """View global bot statistics"""
        # Calculate global stats
        total_servers = len(self.bot.guilds)
        total_members = sum(guild.member_count or 0 for guild in self.bot.guilds)
        total_catches = sum(self.db.get_action_count(guild.id) for guild in self.bot.guilds)
        
        # Get local server stats
        local_catches = self.db.get_action_count(interaction.guild.id)
        config = self.db.get_honeytrap(interaction.guild.id)
        is_enabled = config.get("enabled", False) if config else False

        embed = discord.Embed(
            title="📊 Honeytrap Bot Statistics",
            description="Global and local statistics",
            color=discord.Color.blurple(),
        )
        
        # Global stats
        embed.add_field(
            name="🌍 Global Statistics",
            value=f"**Servers:** {total_servers}\n**Total Members:** {total_members:,}\n**Total Catches:** {total_catches}",
            inline=False,
        )
        
        # Local stats
        embed.add_field(
            name="📍 This Server",
            value=f"**Local Catches:** {local_catches}\n**Status:** {'🟢 Active' if is_enabled else '🔴 Inactive'}",
            inline=False,
        )
        
        embed.set_footer(text="Honeytrap Bot • Protecting your servers from spam")
        
        await interaction.response.send_message(embed=embed)

    async def _send_honeytrap_warning(self, channel: discord.TextChannel, action: str):
        """Send the honeytrap warning embed to the channel"""
        try:
            embed = discord.Embed(
                title="🪤 DO NOT SEND MESSAGES IN THIS CHANNEL",
                description="This channel is used to catch spam bots and compromised accounts. Any messages sent here will result in a **{}** . Thank you.".format(
                    ACTION_DISPLAY_NAMES.get(action, action)
                ),
                color=discord.Color.dark_orange(),
            )
            embed.set_thumbnail(url="https://cdn-icons-png.flaticon.com/512/3143/3143615.png")
            
            view = ActionCounterView(channel.guild.id, self.db)
            
            message = await channel.send(embed=embed, view=view)
            # Store the message ID so we can update it later
            self.db.set_counter_message_id(channel.guild.id, message.id)
        except discord.DiscordException as e:
            logger.error(f"Failed to send honeytrap warning: {e}")

    async def _update_counter_button(self, channel: discord.TextChannel, guild_id: int):
        """Update the counter button label with the latest catch count"""
        try:
            message_id = self.db.get_counter_message_id(guild_id)
            if not message_id:
                return
            
            # Try to fetch and update the message
            try:
                message = await channel.fetch_message(message_id)
                count = self.db.get_action_count(guild_id)
                
                # Create a new view with updated button label
                view = ActionCounterView(guild_id, self.db)
                # Update the button label
                for item in view.children:
                    if isinstance(item, discord.ui.Button):
                        item.label = f"🎯 Catches: {count}"
                
                # Edit the message with the new view
                await message.edit(view=view)
            except discord.NotFound:
                # Message was deleted, remove the stored ID
                self.db.set_counter_message_id(guild_id, None)
        except Exception as e:
            logger.error(f"Failed to update counter button: {e}")


    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        """
        Listen for messages in honeytrap channel and take action
        Ignores bots, DMs, and server admins
        """
        # Ignore bot messages and DMs
        if message.author.bot or not message.guild:
            return

        # Get honeytrap configuration
        config = self.db.get_honeytrap(message.guild.id)
        
        if not config or not config.get("enabled"):
            return

        # Check if message is in honeytrap channel
        if message.channel.id != config["honeytrap_channel_id"]:
            return

        # Ignore admins
        if is_admin(message.author):
            return

        # Get action type
        action_type = config.get("action_type", DEFAULT_ACTION)

        # Get log channel if configured
        log_channel = None
        if config.get("log_channel_id"):
            log_channel = message.guild.get_channel(config["log_channel_id"])

        # Increment action count
        self.db.increment_action_count(message.guild.id)

        # Execute appropriate action
        if action_type == "timeout":
            await self._apply_timeout(message, config, log_channel)
        elif action_type == "kick":
            await self._apply_kick(message, config, log_channel)
        elif action_type == "ban":
            await self._apply_ban(message, config, log_channel)
        elif action_type == "warn":
            await self._apply_warn(message, config, log_channel)
        elif action_type == "disable":
            await self._disable_honeytrap(message, config, log_channel)
        
        # Update the counter button
        await self._update_counter_button(message.channel, message.guild.id)

        # Delete the offending message
        try:
            await message.delete()
        except discord.DiscordException as e:
            if log_channel:
                await log_action(
                    log_channel,
                    message.author,
                    "delete_message",
                    success=False,
                    error_message=str(e),
                )

    async def _apply_timeout(
        self,
        message: discord.Message,
        config: dict,
        log_channel: Optional[discord.TextChannel],
    ):
        """Apply timeout action"""
        try:
            logger.debug(f"Applying timeout to {message.author} in {message.guild.name}")
            timeout_duration = timedelta(seconds=DEFAULT_TIMEOUT_DURATION)
            await message.author.timeout(timeout_duration, reason="Honeytrap triggered")

            # Send DM to user
            custom_message = config.get("custom_message")
            dm_message = (
                custom_message
                or f"You have been timed out for 24 hours in {message.guild.name} for posting in the honeytrap channel."
            )
            
            try:
                await message.author.send(dm_message)
            except discord.DiscordException:
                pass  # User might have DMs disabled

            # Log action
            if log_channel:
                await log_action(
                    log_channel,
                    message.author,
                    "timeout",
                    reason="Honeytrap triggered",
                    success=True,
                )
            logger.info(f"✅ Timeout applied to {message.author} in {message.guild.name}")

        except discord.DiscordException as e:
            logger.error(f"Failed to apply timeout to {message.author}: {e}")
            if log_channel:
                await log_action(
                    log_channel,
                    message.author,
                    "timeout",
                    success=False,
                    error_message=str(e),
                )

    async def _apply_ban(
        self,
        message: discord.Message,
        config: dict,
        log_channel: Optional[discord.TextChannel],
    ):
        """Apply ban action"""
        try:
            logger.debug(f"Applying ban to {message.author} in {message.guild.name}")
            await message.guild.ban(
                message.author, reason="Honeytrap triggered"
            )

            # Send DM to user
            custom_message = config.get("custom_message")
            dm_message = (
                custom_message
                or f"You have been banned from {message.guild.name} for posting in the honeytrap channel."
            )
            
            try:
                await message.author.send(dm_message)
            except discord.DiscordException:
                pass

            # Log action
            if log_channel:
                await log_action(
                    log_channel,
                    message.author,
                    "ban",
                    reason="Honeytrap triggered",
                    success=True,
                )
            logger.info(f"✅ Ban applied to {message.author} in {message.guild.name}")

        except discord.DiscordException as e:
            logger.error(f"Failed to apply ban to {message.author}: {e}")
            if log_channel:
                await log_action(
                    log_channel,
                    message.author,
                    "ban",
                    success=False,
                    error_message=str(e),
                )

    async def _apply_kick(
        self,
        message: discord.Message,
        config: dict,
        log_channel: Optional[discord.TextChannel],
    ):
        """Apply kick action"""
        try:
            logger.debug(f"Applying kick to {message.author} in {message.guild.name}")
            await message.guild.kick(
                message.author, reason="Honeytrap triggered"
            )

            # Send DM to user
            custom_message = config.get("custom_message")
            dm_message = (
                custom_message
                or f"You have been kicked from {message.guild.name} for posting in the honeytrap channel."
            )
            
            try:
                await message.author.send(dm_message)
            except discord.DiscordException:
                pass  # User might have DMs disabled

            # Log action
            if log_channel:
                await log_action(
                    log_channel,
                    message.author,
                    "kick",
                    reason="Honeytrap triggered",
                    success=True,
                )
            logger.info(f"✅ Kick applied to {message.author} in {message.guild.name}")

        except discord.DiscordException as e:
            logger.error(f"Failed to apply kick to {message.author}: {e}")
            if log_channel:
                await log_action(
                    log_channel,
                    message.author,
                    "kick",
                    success=False,
                    error_message=str(e),
                )

    async def _apply_warn(
        self,
        message: discord.Message,
        config: dict,
        log_channel: Optional[discord.TextChannel],
    ):
        """Apply warn action"""
        try:
            # Send warning message in channel
            warn_msg = await message.channel.send(
                f"⚠️ {message.author.mention} - You have been warned for posting in the honeytrap channel!"
            )
            
            # Delete warning after 10 seconds
            await warn_msg.delete(delay=10)

            # Send DM to user
            custom_message = config.get("custom_message")
            dm_message = (
                custom_message
                or f"You have been warned in {message.guild.name} for posting in the honeytrap channel."
            )
            
            try:
                await message.author.send(dm_message)
            except discord.DiscordException:
                pass

            # Log action
            if log_channel:
                await log_action(
                    log_channel,
                    message.author,
                    "warn",
                    reason="Honeytrap triggered",
                    success=True,
                )

        except discord.DiscordException as e:
            if log_channel:
                await log_action(
                    log_channel,
                    message.author,
                    "warn",
                    success=False,
                    error_message=str(e),
                )

    async def _disable_honeytrap(
        self,
        message: discord.Message,
        config: dict,
        log_channel: Optional[discord.TextChannel],
    ):
        """Disable honeytrap action"""
        try:
            self.db.update_honeytrap(message.guild.id, enabled=False)

            # Send notification
            await message.channel.send(
                "🔴 Honeytrap has been disabled due to unauthorized access."
            )

            # Log action
            if log_channel:
                await log_action(
                    log_channel,
                    message.author,
                    "honeytrap_disabled",
                    reason="Triggered by unauthorized user",
                    success=True,
                )

        except discord.DiscordException as e:
            if log_channel:
                await log_action(
                    log_channel,
                    message.author,
                    "honeytrap_disabled",
                    success=False,
                    error_message=str(e),
                )



async def setup(bot: commands.Bot):
    """Load the Honeytrap cog"""
    await bot.add_cog(Honeytrap(bot))
