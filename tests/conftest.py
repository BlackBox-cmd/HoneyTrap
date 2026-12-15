"""
Pytest fixtures and mock Discord objects for testing
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import discord


@pytest.fixture
def mock_guild():
    """Create a mock Discord guild"""
    guild = MagicMock(spec=discord.Guild)
    guild.id = 123456789
    guild.name = "Test Guild"
    guild.member_count = 100
    guild.me = MagicMock(spec=discord.Member)
    guild.me.guild_permissions = MagicMock()
    guild.me.guild_permissions.manage_guild = True
    guild.me.guild_permissions.moderate_members = True
    guild.me.guild_permissions.ban_members = True
    guild.me.guild_permissions.kick_members = True
    guild.get_channel = MagicMock(return_value=None)
    return guild


@pytest.fixture
def mock_member():
    """Create a mock Discord member"""
    member = MagicMock(spec=discord.Member)
    member.id = 987654321
    member.name = "Test User"
    member.bot = False
    member.guild_permissions = MagicMock()
    member.guild_permissions.manage_guild = False
    member.guild_permissions.administrator = False
    return member


@pytest.fixture
def mock_admin_member():
    """Create a mock Discord admin member"""
    member = MagicMock(spec=discord.Member)
    member.id = 111111111
    member.name = "Admin User"
    member.bot = False
    member.guild_permissions = MagicMock()
    member.guild_permissions.manage_guild = True
    member.guild_permissions.administrator = True
    return member


@pytest.fixture
def mock_bot_member():
    """Create a mock Discord bot member"""
    member = MagicMock(spec=discord.Member)
    member.id = 222222222
    member.name = "Bot User"
    member.bot = True
    return member


@pytest.fixture
def mock_channel():
    """Create a mock Discord text channel"""
    channel = MagicMock(spec=discord.TextChannel)
    channel.id = 555555555
    channel.name = "test-channel"
    channel.guild = MagicMock()
    channel.send = AsyncMock()
    channel.fetch_message = AsyncMock()
    return channel


@pytest.fixture
def mock_message():
    """Create a mock Discord message"""
    message = MagicMock(spec=discord.Message)
    message.id = 333333333
    message.content = "test message"
    message.author = MagicMock(spec=discord.Member)
    message.author.id = 987654321
    message.author.name = "Test User"
    message.author.bot = False
    message.author.guild_permissions = MagicMock()
    message.author.guild_permissions.manage_guild = False
    message.guild = MagicMock()
    message.guild.id = 123456789
    message.channel = MagicMock()
    message.channel.id = 555555555
    message.delete = AsyncMock()
    message.author.send = AsyncMock()
    message.author.timeout = AsyncMock()
    return message


@pytest.fixture
def temp_config_file(tmp_path):
    """Create a temporary config file for testing"""
    config_file = tmp_path / "honeytrap_config.json"
    return str(config_file)


@pytest.fixture
def mock_database(temp_config_file, monkeypatch):
    """Create a HoneytrapDatabase instance with temporary config file"""
    monkeypatch.setattr("utils.database.CONFIG_FILE", temp_config_file)
    from utils.database import HoneytrapDatabase
    return HoneytrapDatabase()
