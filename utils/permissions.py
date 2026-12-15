"""
Permission checking utilities for honeytrap
Part of Honeytrap bot by Mr_Freak_cmd (https://github.com/BlackBox-cmd)
"""
import discord
import logging
from typing import List, Tuple

logger = logging.getLogger(__name__)


def check_bot_permissions(
    guild: discord.Guild, required_permissions: List[str]
) -> Tuple[bool, List[str]]:
    """
    Check if the bot has required permissions in the guild
    
    Returns:
        Tuple of (has_all_permissions, missing_permissions)
    """
    bot_member = guild.me
    if not bot_member:
        logger.warning(f"⚠️ Bot not found as member in guild {guild.id}")
        return False, required_permissions
    
    missing = []
    for permission in required_permissions:
        if not getattr(bot_member.guild_permissions, permission, False):
            missing.append(permission)
    
    if missing:
        logger.debug(f"Missing permissions in {guild.name} (ID: {guild.id}): {missing}")
    
    return len(missing) == 0, missing


def check_user_permissions(member: discord.Member, required_permissions: List[str]) -> bool:
    """Check if a member has required permissions"""
    for permission in required_permissions:
        if not getattr(member.guild_permissions, permission, False):
            return False
    return True


def is_admin(member: discord.Member) -> bool:
    """Check if a member is a server admin (has manage_guild permission)"""
    return member.guild_permissions.manage_guild


def format_permission_names(permissions: List[str]) -> str:
    """Format permission names for display"""
    return ", ".join([p.replace("_", " ").title() for p in permissions])
