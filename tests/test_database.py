"""
Unit tests for HoneytrapDatabase operations
"""
import pytest
import json
import os
from utils.database import HoneytrapDatabase


class TestDatabaseBasicOperations:
    """Tests for basic database CRUD operations"""
    
    def test_set_and_get_honeytrap(self, mock_database):
        """Test setting and retrieving honeytrap configuration"""
        guild_id = 123456789
        mock_database.set_honeytrap(
            guild_id=guild_id,
            honeytrap_channel_id=555555555,
            action_type="timeout",
            enabled=True,
        )
        
        config = mock_database.get_honeytrap(guild_id)
        
        assert config is not None
        assert config["honeytrap_channel_id"] == 555555555
        assert config["action_type"] == "timeout"
        assert config["enabled"] is True
    
    def test_update_honeytrap(self, mock_database):
        """Test updating honeytrap configuration"""
        guild_id = 123456789
        mock_database.set_honeytrap(
            guild_id=guild_id,
            honeytrap_channel_id=555555555,
            action_type="timeout",
        )
        
        mock_database.update_honeytrap(guild_id, action_type="ban")
        config = mock_database.get_honeytrap(guild_id)
        
        assert config["action_type"] == "ban"
        assert config["honeytrap_channel_id"] == 555555555  # Unchanged
    
    def test_delete_honeytrap(self, mock_database):
        """Test deleting honeytrap configuration"""
        guild_id = 123456789
        mock_database.set_honeytrap(
            guild_id=guild_id,
            honeytrap_channel_id=555555555,
        )
        
        mock_database.delete_honeytrap(guild_id)
        config = mock_database.get_honeytrap(guild_id)
        
        assert config is None
    
    def test_get_nonexistent_honeytrap(self, mock_database):
        """Test getting configuration for guild that doesn't exist"""
        config = mock_database.get_honeytrap(999999999)
        
        assert config is None


class TestDatabaseIsEnabled:
    """Tests for honeytrap enabled/disabled status"""
    
    def test_is_enabled_true(self, mock_database):
        """Test checking enabled status when true"""
        guild_id = 123456789
        mock_database.set_honeytrap(
            guild_id=guild_id,
            honeytrap_channel_id=555555555,
            enabled=True,
        )
        
        is_enabled = mock_database.is_enabled(guild_id)
        
        assert is_enabled is True
    
    def test_is_enabled_false(self, mock_database):
        """Test checking enabled status when false"""
        guild_id = 123456789
        mock_database.set_honeytrap(
            guild_id=guild_id,
            honeytrap_channel_id=555555555,
            enabled=False,
        )
        
        is_enabled = mock_database.is_enabled(guild_id)
        
        assert is_enabled is False
    
    def test_is_enabled_nonexistent(self, mock_database):
        """Test checking enabled status for nonexistent guild"""
        is_enabled = mock_database.is_enabled(999999999)
        
        assert is_enabled is False


class TestDatabaseActionCounter:
    """Tests for action counter operations"""
    
    def test_increment_action_count(self, mock_database):
        """Test incrementing action count"""
        guild_id = 123456789
        mock_database.set_honeytrap(
            guild_id=guild_id,
            honeytrap_channel_id=555555555,
        )
        
        mock_database.increment_action_count(guild_id)
        count = mock_database.get_action_count(guild_id)
        
        assert count == 1
    
    def test_increment_multiple_times(self, mock_database):
        """Test incrementing action count multiple times"""
        guild_id = 123456789
        mock_database.set_honeytrap(
            guild_id=guild_id,
            honeytrap_channel_id=555555555,
        )
        
        for _ in range(5):
            mock_database.increment_action_count(guild_id)
        
        count = mock_database.get_action_count(guild_id)
        
        assert count == 5
    
    def test_get_action_count_default(self, mock_database):
        """Test getting action count defaults to 0"""
        guild_id = 123456789
        mock_database.set_honeytrap(
            guild_id=guild_id,
            honeytrap_channel_id=555555555,
        )
        
        count = mock_database.get_action_count(guild_id)
        
        assert count == 0
    
    def test_get_action_count_nonexistent(self, mock_database):
        """Test getting action count for nonexistent guild"""
        count = mock_database.get_action_count(999999999)
        
        assert count == 0
    
    def test_reset_action_count(self, mock_database):
        """Test resetting action count"""
        guild_id = 123456789
        mock_database.set_honeytrap(
            guild_id=guild_id,
            honeytrap_channel_id=555555555,
        )
        
        for _ in range(5):
            mock_database.increment_action_count(guild_id)
        
        mock_database.reset_action_count(guild_id)
        count = mock_database.get_action_count(guild_id)
        
        assert count == 0


class TestDatabaseCounterMessage:
    """Tests for counter message ID operations"""
    
    def test_set_and_get_counter_message_id(self, mock_database):
        """Test setting and getting counter message ID"""
        guild_id = 123456789
        mock_database.set_honeytrap(
            guild_id=guild_id,
            honeytrap_channel_id=555555555,
        )
        
        mock_database.set_counter_message_id(guild_id, 777777777)
        message_id = mock_database.get_counter_message_id(guild_id)
        
        assert message_id == 777777777
    
    def test_get_counter_message_id_default(self, mock_database):
        """Test getting counter message ID defaults to None"""
        guild_id = 123456789
        mock_database.set_honeytrap(
            guild_id=guild_id,
            honeytrap_channel_id=555555555,
        )
        
        message_id = mock_database.get_counter_message_id(guild_id)
        
        assert message_id is None
    
    def test_get_counter_message_id_nonexistent(self, mock_database):
        """Test getting counter message ID for nonexistent guild"""
        message_id = mock_database.get_counter_message_id(999999999)
        
        assert message_id is None


class TestDatabasePersistence:
    """Tests for data persistence to JSON file"""
    
    def test_data_persists_after_reload(self, temp_config_file):
        """Test that data persists after database reload"""
        # Create database and set config
        db1 = HoneytrapDatabase()
        db1.config_file = temp_config_file
        db1.set_honeytrap(
            guild_id=123456789,
            honeytrap_channel_id=555555555,
            action_type="timeout",
        )
        
        # Create new database instance with same config file
        db2 = HoneytrapDatabase()
        db2.config_file = temp_config_file
        db2.data = db2._load_data()
        
        config = db2.get_honeytrap(123456789)
        
        assert config is not None
        assert config["action_type"] == "timeout"


class TestDatabaseThreadSafety:
    """Tests for thread-safe operations"""
    
    def test_counter_lock_exists(self, mock_database):
        """Test that counter operations use thread-safe lock"""
        assert hasattr(mock_database, "_lock")
        
        guild_id = 123456789
        mock_database.set_honeytrap(
            guild_id=guild_id,
            honeytrap_channel_id=555555555,
        )
        
        # Increment should work with lock
        mock_database.increment_action_count(guild_id)
        count = mock_database.get_action_count(guild_id)
        
        assert count == 1
