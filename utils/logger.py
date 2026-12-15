"""
Logging utilities for honeytrap actions
Part of Honeytrap bot by Mr_Freak_cmd (https://github.com/BlackBox-cmd)
"""
import discord
import logging
from datetime import datetime
from typing import Optional, Dict, Any

# Setup logger for non-action events
logger = logging.getLogger(__name__)


async def log_action(
    log_channel: discord.TextChannel,
    user: discord.User,
    action: str,
    reason: str = "",
    success: bool = True,
    error_message: Optional[str] = None,
) -> None:
    """Log an action taken by the honeytrap system"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    embed = discord.Embed(
        title=f"🪤 Honeytrap Action: {action.upper()}",
        description=f"User: {user.mention} ({user.id})",
        color=discord.Color.red() if not success else discord.Color.green(),
        timestamp=datetime.now(),
    )
    
    embed.add_field(name="User", value=f"{user} ({user.id})", inline=False)
    embed.add_field(name="Action", value=action.capitalize(), inline=True)
    embed.add_field(name="Status", value="✅ Success" if success else "❌ Failed", inline=True)
    
    if reason:
        embed.add_field(name="Reason", value=reason, inline=False)
    
    if error_message:
        embed.add_field(name="Error", value=error_message, inline=False)
    
    embed.set_thumbnail(url=user.display_avatar.url)
    embed.set_footer(text=f"Honeytrap by Mr_Freak_cmd | Logged at {timestamp}")
    
    try:
        await log_channel.send(embed=embed)
    except discord.DiscordException as e:
        logger.error(f"Failed to log action: {e}")


async def log_configuration(
    log_channel: discord.TextChannel,
    guild: discord.Guild,
    config: Dict[str, Any],
    action: str = "configured",
) -> None:
    """Log honeytrap configuration changes"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    embed = discord.Embed(
        title=f"🪤 Honeytrap {action.capitalize()}",
        description=f"Guild: {guild.name}",
        color=discord.Color.blue(),
        timestamp=datetime.now(),
    )
    
    honeytrap_channel = guild.get_channel(config.get("honeytrap_channel_id"))
    log_channel_ref = guild.get_channel(config.get("log_channel_id"))
    
    embed.add_field(
        name="Honeytrap Channel",
        value=honeytrap_channel.mention if honeytrap_channel else "Unknown",
        inline=True,
    )
    embed.add_field(name="Action Type", value=config.get("action_type", "N/A"), inline=True)
    embed.add_field(name="Enabled", value="✅ Yes" if config.get("enabled") else "❌ No", inline=True)
    
    if config.get("custom_message"):
        embed.add_field(name="Custom Message", value=config["custom_message"], inline=False)
    
    embed.set_footer(text=f"Honeytrap by Mr_Freak_cmd | Configured at {timestamp}")
    
    try:
        await log_channel.send(embed=embed)
    except discord.DiscordException as e:
        logger.error(f"Failed to log configuration: {e}")
