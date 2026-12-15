"""
Honeytrap Discord Bot
Anti-spam/anti-raid mechanism that catches users posting in a designated honeytrap channel

Developed by Mr_Freak_cmd (https://github.com/BlackBox-cmd)
Discord: https://discord.com/users/1032253377159118889
"""
import discord
from discord.ext import commands, tasks
import asyncio
import logging
import urllib.request
import urllib.error
import sys

# Setup logging FIRST before importing config
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import config (may raise ValueError if token is missing)
try:
    from config import (
        DISCORD_TOKEN, PREFIX, UPTIME_KUMA_ENABLED, UPTIME_KUMA_PUSH_URL,
        UPTIME_KUMA_INTERVAL, REQUIRED_PERMISSIONS,
        KEEP_CHANNEL_ACTIVE_ENABLED, KEEP_CHANNEL_ACTIVE_INTERVAL,
    )
except ValueError as e:
    logger.error(str(e))
    sys.exit(1)

# Define intents
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

# Create bot with slash commands
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)
# Module-level variable for activity rotation
current_activity_index = 0

def get_global_stats():
    """Get global bot statistics"""
    from utils.database import HoneytrapDatabase
    db = HoneytrapDatabase()
    
    total_servers = len(bot.guilds)
    total_members = sum(guild.member_count or 0 for guild in bot.guilds)
    total_catches = sum(db.get_action_count(guild.id) for guild in bot.guilds)
    
    return total_servers, total_members, total_catches


@tasks.loop(seconds=10)
async def rotate_status():
    """Rotate bot status every 10 seconds"""
    global current_activity_index
    total_servers, total_members, total_catches = get_global_stats()
    
    # Define rotating activities
    activities = [
        discord.Activity(type=discord.ActivityType.watching, name=f"🛡️ {total_servers} Server{'s' if total_servers != 1 else ''}"),
        discord.Activity(type=discord.ActivityType.watching, name=f"👥 {total_members:,} Members"),
        discord.Activity(type=discord.ActivityType.watching, name=f"🎯 Catches {total_catches} 🐝 "),
    ]
    
    # Update bot status
    if bot.is_ready():
        await bot.change_presence(activity=activities[current_activity_index])
    
    # Increment for next rotation
    current_activity_index = (current_activity_index + 1) % len(activities)


@tasks.loop(seconds=UPTIME_KUMA_INTERVAL)
async def uptime_kuma_heartbeat():
    """Send heartbeat to Uptime Kuma"""
    if not UPTIME_KUMA_ENABLED or not UPTIME_KUMA_PUSH_URL:
        return
    
    try:
        # Create a ping parameter with current timestamp
        ping = int((asyncio.get_event_loop().time() * 1000) % 1000)
        url = f"{UPTIME_KUMA_PUSH_URL}&ping={ping}"
        
        # Send the request
        urllib.request.urlopen(url, timeout=10)
        logger.debug(f"✅ Uptime Kuma heartbeat sent")
    except urllib.error.URLError as e:
        logger.error(f"❌ Failed to send Uptime Kuma heartbeat: {e}")
    except Exception as e:
        logger.error(f"❌ Unexpected error in Uptime Kuma heartbeat: {e}")


@tasks.loop(seconds=KEEP_CHANNEL_ACTIVE_INTERVAL)
async def keep_channel_active():
    """Send a keep-alive message to each configured honeytrap channel every 24 hours."""
    if not KEEP_CHANNEL_ACTIVE_ENABLED:
        return

    from utils.database import HoneytrapDatabase
    db = HoneytrapDatabase()

    for guild in bot.guilds:
        config = db.get_honeytrap(guild.id)
        if not config or not config.get("enabled"):
            continue

        channel_id = config.get("honeytrap_channel_id")
        if not channel_id:
            continue

        channel = guild.get_channel(channel_id)
        if channel is None:
            logger.warning(
                f"⚠️ {guild.name}: Cannot send keep-alive message, honeytrap channel "
                f"(ID: {channel_id}) not found or inaccessible"
            )
            continue

        try:
            msg = await channel.send("Keeping the HoneyTrap channel active!")
            await asyncio.sleep(2)
            await msg.delete()
            logger.debug(
                f"✅ Keep-alive message sent and deleted in {guild.name} (#{channel.name})"
            )
        except discord.DiscordException as e:
            logger.error(
                f"❌ Failed to send/delete keep-alive message in {guild.name}: {e}"
            )


@bot.event
async def on_ready():
    """Called when the bot is ready"""
    logger.info(f"✅ Bot logged in as {bot.user}")
    logger.info(f"Bot ID: {bot.user.id}")
    logger.info(f"Serving {len(bot.guilds)} guild(s)")
    
    # Sync slash commands
    try:
        synced = await bot.tree.sync()
        logger.info(f"✅ Synced {len(synced)} slash command(s)")
    except Exception as e:
        logger.error(f"❌ Failed to sync slash commands: {e}")
    
    # Startup diagnostics: validate honeytrap configurations
    from utils.database import HoneytrapDatabase
    db = HoneytrapDatabase()
    
    for guild in bot.guilds:
        config = db.get_honeytrap(guild.id)
        if config:
            honeytrap_channel = guild.get_channel(config.get("honeytrap_channel_id"))
            log_channel = guild.get_channel(config.get("log_channel_id")) if config.get("log_channel_id") else None
            
            if not honeytrap_channel:
                logger.warning(f"⚠️ {guild.name}: Honeytrap channel deleted or inaccessible (ID: {config.get('honeytrap_channel_id')})")
            else:
                logger.debug(f"✅ {guild.name}: Honeytrap channel configured ({honeytrap_channel.mention})")
            
            # Check bot permissions for configured action
            action_type = config.get("action_type", "timeout")
            if action_type in REQUIRED_PERMISSIONS:
                from utils.permissions import check_bot_permissions, format_permission_names
                required_perm = REQUIRED_PERMISSIONS[action_type]
                has_perms, missing = check_bot_permissions(guild, [required_perm])
                if not has_perms:
                    logger.warning(f"⚠️ {guild.name}: Bot missing permission '{format_permission_names(missing)}' for action '{action_type}'")
    
    # Start rotating status if not already running
    if not rotate_status.is_running():
        rotate_status.start()
        logger.info(f"✅ Status rotation started (updates every 10 seconds)")
    
    # Start Uptime Kuma heartbeat if enabled
    if UPTIME_KUMA_ENABLED and UPTIME_KUMA_PUSH_URL:
        if not uptime_kuma_heartbeat.is_running():
            uptime_kuma_heartbeat.start()
            logger.info(f"✅ Uptime Kuma heartbeat started (interval: {UPTIME_KUMA_INTERVAL}s)")
    elif UPTIME_KUMA_ENABLED and not UPTIME_KUMA_PUSH_URL:
        logger.warning(f"⚠️ Uptime Kuma enabled but UPTIME_KUMA_PUSH_URL not configured")

    # Start keep-alive task if enabled
    if KEEP_CHANNEL_ACTIVE_ENABLED:
        if not keep_channel_active.is_running():
            keep_channel_active.start()
            logger.info(
                f"✅ Keep-alive task started (interval: {KEEP_CHANNEL_ACTIVE_INTERVAL}s / "
                f"{KEEP_CHANNEL_ACTIVE_INTERVAL // 3600} hours)"
            )


@bot.event
async def on_guild_join(guild: discord.Guild):
    """Called when bot joins a guild"""
    logger.info(f"Bot joined guild: {guild.name} (ID: {guild.id})")
    # Status will update automatically in the next rotation
    
    # Send welcome message to first available text channel
    for channel in guild.text_channels:
        if channel.permissions_for(guild.me).send_messages:
            embed = discord.Embed(
                title="🪤 Honeytrap Bot Joined",
                description="Thanks for adding me to your server!",
                color=discord.Color.blue(),
            )
            embed.add_field(
                name="Setup Instructions",
                value="1. Create a #honeytrap channel (or use an existing one)\n"
                      "2. Run: `/honeytrap configure #honeytrap timeout #logs`\n"
                      "3. Users who post there will be caught!",
                inline=False,
            )
            embed.add_field(
                name="Commands",
                value="`/honeytrap configure` - Configure honeytrap\n"
                      "`/honeytrap status` - View configuration\n"
                      "`/honeytrap message` - Set custom DM\n"
                      "`/honeytrap enable` - Activate honeytrap\n"
                      "`/honeytrap disable` - Deactivate honeytrap\n"
                      "`/honeytrap reset` - Reset counter",
                inline=False,
            )
            
            try:
                await channel.send(embed=embed)
                break
            except discord.DiscordException:
                continue


@bot.event
async def on_guild_remove(guild: discord.Guild):
    """Called when bot leaves a guild"""
    logger.info(f"Bot left guild: {guild.name} (ID: {guild.id})")
    # Status will update automatically in the next rotation


@bot.event
async def on_command_error(ctx: commands.Context, error: commands.CommandError):
    """Global error handler"""
    if isinstance(error, commands.CommandNotFound):
        await ctx.send("❌ Command not found. Use `!help` for available commands.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ Missing required argument: {error.param}")
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission to use this command.")
    else:
        logger.error(f"Command error: {error}")
        await ctx.send(f"❌ An error occurred: {error}")


async def load_cogs():
    """Load all cogs from the cogs directory"""
    cogs = ["cogs.honeytrap"]
    
    for cog in cogs:
        try:
            await bot.load_extension(cog)
            logger.info(f"✅ Loaded cog: {cog}")
        except Exception as e:
            logger.error(f"❌ Failed to load cog {cog}: {e}")


async def main():
    """Main function to run the bot"""
    if not DISCORD_TOKEN:
        logger.error("❌ DISCORD_TOKEN not found in .env file")
        return

    async with bot:
        # Load cogs
        await load_cogs()
        
        # Start the bot
        try:
            await bot.start(DISCORD_TOKEN)
        except discord.LoginFailure:
            logger.error("❌ Invalid Discord token")
        except Exception as e:
            logger.error(f"❌ Failed to start bot: {e}")


if __name__ == "__main__":
    asyncio.run(main())
