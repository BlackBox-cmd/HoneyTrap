"""
Unit tests for permission checking utilities
"""
import pytest
from unittest.mock import MagicMock
from utils.permissions import (
    check_bot_permissions,
    check_user_permissions,
    is_admin,
    format_permission_names,
)


class TestCheckBotPermissions:
    """Tests for check_bot_permissions function"""
    
    def test_bot_has_all_permissions(self, mock_guild):
        """Test when bot has all required permissions"""
        mock_guild.me.guild_permissions.moderate_members = True
        mock_guild.me.guild_permissions.ban_members = True
        
        has_perms, missing = check_bot_permissions(mock_guild, ["moderate_members", "ban_members"])
        
        assert has_perms is True
        assert missing == []
    
    def test_bot_missing_permissions(self, mock_guild):
        """Test when bot is missing permissions"""
        mock_guild.me.guild_permissions.moderate_members = True
        mock_guild.me.guild_permissions.ban_members = False
        
        has_perms, missing = check_bot_permissions(mock_guild, ["moderate_members", "ban_members"])
        
        assert has_perms is False
        assert "ban_members" in missing
        assert "moderate_members" not in missing
    
    def test_bot_member_not_found(self, mock_guild):
        """Test when bot is not found as guild member"""
        mock_guild.me = None
        
        has_perms, missing = check_bot_permissions(mock_guild, ["moderate_members"])
        
        assert has_perms is False
        assert "moderate_members" in missing
    
    def test_empty_permissions_list(self, mock_guild):
        """Test with empty permissions list"""
        has_perms, missing = check_bot_permissions(mock_guild, [])
        
        assert has_perms is True
        assert missing == []


class TestCheckUserPermissions:
    """Tests for check_user_permissions function"""
    
    def test_user_has_all_permissions(self, mock_admin_member):
        """Test when user has all required permissions"""
        has_perms = check_user_permissions(mock_admin_member, ["manage_guild", "administrator"])
        
        assert has_perms is True
    
    def test_user_missing_permissions(self, mock_member):
        """Test when user is missing permissions"""
        has_perms = check_user_permissions(mock_member, ["manage_guild"])
        
        assert has_perms is False
    
    def test_empty_permissions_list(self, mock_member):
        """Test with empty permissions list"""
        has_perms = check_user_permissions(mock_member, [])
        
        assert has_perms is True


class TestIsAdmin:
    """Tests for is_admin function"""
    
    def test_admin_user(self, mock_admin_member):
        """Test identifying an admin user"""
        admin = is_admin(mock_admin_member)
        
        assert admin is True
    
    def test_non_admin_user(self, mock_member):
        """Test identifying a non-admin user"""
        admin = is_admin(mock_member)
        
        assert admin is False


class TestFormatPermissionNames:
    """Tests for format_permission_names function"""
    
    def test_single_permission(self):
        """Test formatting a single permission"""
        formatted = format_permission_names(["moderate_members"])
        
        assert formatted == "Moderate Members"
    
    def test_multiple_permissions(self):
        """Test formatting multiple permissions"""
        formatted = format_permission_names(["moderate_members", "ban_members"])
        
        assert "Moderate Members" in formatted
        assert "Ban Members" in formatted
        assert ", " in formatted
    
    def test_empty_list(self):
        """Test formatting an empty list"""
        formatted = format_permission_names([])
        
        assert formatted == ""
