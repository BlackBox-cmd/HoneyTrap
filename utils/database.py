"""
Database utilities for storing honeytrap configuration
Part of Honeytrap bot by Mr_Freak_cmd (https://github.com/BlackBox-cmd)

⚠️ IMPORTANT LIMITATIONS:
- JSON-based storage is NOT suitable for multi-instance deployments
- Thread-safe operations are only guaranteed for single-process use
- Consider migrating to SQLite or PostgreSQL for production use at scale
- This implementation uses threading.Lock for basic race-condition prevention in single-instance mode
"""
import json
import os
import logging
import threading
from typing import Dict, Optional, Any

logger = logging.getLogger(__name__)
CONFIG_FILE = "honeytrap_config.json"


class HoneytrapDatabase:
    """Simple JSON-based database for honeytrap configurations
    
    NOTE: This is a single-instance, thread-safe implementation.
    For multi-instance deployments, migrate to SQLite or PostgreSQL.
    """

    def __init__(self):
        self.config_file = CONFIG_FILE
        self._lock = threading.Lock()  # Thread-safe operations for single instance
        self.data = self._load_data()

    def _load_data(self) -> Dict[int, Dict[str, Any]]:
        """Load configuration from JSON file with error handling"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r") as f:
                    return json.load(f)
            except json.JSONDecodeError as e:
                logger.error(f"❌ Failed to parse honeytrap_config.json: {e}. Starting with empty config.")
                return {}
            except IOError as e:
                logger.error(f"❌ Failed to read honeytrap_config.json: {e}. Starting with empty config.")
                return {}
        return {}

    def _save_data(self) -> None:
        """Save configuration to JSON file with error handling"""
        try:
            with open(self.config_file, "w") as f:
                json.dump(self.data, f, indent=2)
        except IOError as e:
            logger.error(f"❌ Failed to write honeytrap_config.json: {e}. Configuration may not persist.")
        except Exception as e:
            logger.error(f"❌ Unexpected error saving honeytrap_config.json: {e}")

    def set_honeytrap(
        self,
        guild_id: int,
        honeytrap_channel_id: int,
        log_channel_id: Optional[int] = None,
        action_type: str = "timeout",
        custom_message: Optional[str] = None,
        enabled: bool = True,
    ) -> None:
        """Store honeytrap configuration for a guild"""
        guild_id_str = str(guild_id)
        self.data[guild_id_str] = {
            "honeytrap_channel_id": honeytrap_channel_id,
            "log_channel_id": log_channel_id,
            "action_type": action_type,
            "custom_message": custom_message,
            "enabled": enabled,
            "action_count": 0,
        }
        self._save_data()

    def get_honeytrap(self, guild_id: int) -> Optional[Dict[str, Any]]:
        """Get honeytrap configuration for a guild"""
        return self.data.get(str(guild_id))

    def update_honeytrap(self, guild_id: int, **kwargs) -> None:
        """Update specific fields of honeytrap configuration"""
        guild_id_str = str(guild_id)
        if guild_id_str in self.data:
            self.data[guild_id_str].update(kwargs)
            self._save_data()

    def delete_honeytrap(self, guild_id: int) -> None:
        """Delete honeytrap configuration for a guild"""
        guild_id_str = str(guild_id)
        if guild_id_str in self.data:
            del self.data[guild_id_str]
            self._save_data()

    def is_enabled(self, guild_id: int) -> bool:
        """Check if honeytrap is enabled for a guild"""
        config = self.get_honeytrap(guild_id)
        return config.get("enabled", False) if config else False

    def increment_action_count(self, guild_id: int) -> None:
        """Increment the action count for a guild (thread-safe)"""
        with self._lock:
            guild_id_str = str(guild_id)
            if guild_id_str in self.data:
                self.data[guild_id_str]["action_count"] = self.data[guild_id_str].get("action_count", 0) + 1
                self._save_data()
            else:
                logger.warning(f"⚠️ Attempted to increment counter for unconfigured guild {guild_id}")

    def get_action_count(self, guild_id: int) -> int:
        """Get the total action count for a guild"""
        with self._lock:
            config = self.get_honeytrap(guild_id)
            return config.get("action_count", 0) if config else 0

    def reset_action_count(self, guild_id: int) -> None:
        """Reset the action count for a guild (thread-safe)"""
        with self._lock:
            guild_id_str = str(guild_id)
            if guild_id_str in self.data:
                self.data[guild_id_str]["action_count"] = 0
                self._save_data()

    def set_counter_message_id(self, guild_id: int, message_id: int) -> None:
        """Store the counter message ID for a guild"""
        guild_id_str = str(guild_id)
        if guild_id_str in self.data:
            self.data[guild_id_str]["counter_message_id"] = message_id
            self._save_data()

    def get_counter_message_id(self, guild_id: int) -> Optional[int]:
        """Get the counter message ID for a guild"""
        config = self.get_honeytrap(guild_id)
        return config.get("counter_message_id") if config else None
