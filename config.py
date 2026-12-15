"""
Configuration module for HoneyTrap bot
Developed by Mr_Freak_cmd (https://github.com/BlackBox-cmd)
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Bot configuration
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
if not DISCORD_TOKEN:
    raise ValueError(
        "❌ DISCORD_TOKEN not found in .env file.\n"
        "Please create a .env file with your Discord bot token.\n"
        "Example: DISCORD_TOKEN=your_token_here\n"
        "See .env.example for a template."
    )
PREFIX = os.getenv("PREFIX", "!")

# Bot version
BOT_VERSION = os.getenv("BOT_VERSION", "1.1.1")

# Uptime Kuma configuration
UPTIME_KUMA_ENABLED = os.getenv("UPTIME_KUMA_ENABLED", "false").lower() == "true"
UPTIME_KUMA_PUSH_URL = os.getenv("UPTIME_KUMA_PUSH_URL", "")
UPTIME_KUMA_INTERVAL = int(os.getenv("UPTIME_KUMA_INTERVAL", "30"))

# Keep channel active configuration
KEEP_CHANNEL_ACTIVE_ENABLED = os.getenv("KEEP_CHANNEL_ACTIVE_ENABLED", "true").lower() == "true"
KEEP_CHANNEL_ACTIVE_INTERVAL = int(os.getenv("KEEP_CHANNEL_ACTIVE_INTERVAL", "86400"))  # 24 hours

# Action types for honeytrap
ACTION_TYPES = {
    "timeout": "timeout",
    "ban": "ban",
    "kick": "kick",
    "warn": "warn",
    "disable": "disable"
}

# Default action
DEFAULT_ACTION = "timeout"
DEFAULT_TIMEOUT_DURATION = 86400  # 24 hours in seconds

# Action names for display
ACTION_DISPLAY_NAMES = {
    "timeout": "timeout",
    "ban": "ban",
    "kick": "kick",
    "warn": "warning",
    "disable": "disabled"
}

# Permissions required
REQUIRED_PERMISSIONS = {
    "timeout": "moderate_members",
    "ban": "ban_members",
    "kick": "kick_members",
    "warn": "send_messages",
}
