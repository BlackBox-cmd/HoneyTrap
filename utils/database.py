"""
Database utilities for storing honeytrap configuration
Part of Honeytrap bot by Mr_Freak_cmd (https://github.com/BlackBox-cmd)

Uses SQLite for persistent, thread-safe configuration storage.
Suitable for single-instance and multi-instance deployments.
"""
import sqlite3
import logging
import threading
from typing import Dict, Optional, Any

logger = logging.getLogger(__name__)
DB_FILE = "honeytrap.db"


class HoneytrapDatabase:
    """SQLite-based database for honeytrap configurations.

    Provides the same public API as the previous JSON-based implementation
    but with persistent SQLite storage and proper thread safety.
    """

    def __init__(self, db_file: Optional[str] = None):
        self.db_file = db_file or DB_FILE
        self._lock = threading.Lock()
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        """Create a new SQLite connection with row factory enabled."""
        conn = sqlite3.connect(self.db_file, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self) -> None:
        """Initialize the database schema."""
        with self._lock:
            conn = self._get_connection()
            try:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS honeytrap_config (
                        guild_id INTEGER PRIMARY KEY,
                        honeytrap_channel_id INTEGER NOT NULL,
                        log_channel_id INTEGER,
                        action_type TEXT DEFAULT 'timeout',
                        custom_message TEXT,
                        enabled INTEGER DEFAULT 1,
                        action_count INTEGER DEFAULT 0,
                        counter_message_id INTEGER
                    )
                    """
                )
                conn.commit()
            finally:
                conn.close()

    def _row_to_dict(self, row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
        """Convert a SQLite Row to a plain dictionary."""
        if row is None:
            return None
        data = {key: row[key] for key in row.keys()}
        # SQLite has no native boolean type; convert stored integers back to bool
        if "enabled" in data:
            data["enabled"] = bool(data["enabled"])
        return data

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
        with self._lock:
            conn = self._get_connection()
            try:
                conn.execute(
                    """
                    INSERT INTO honeytrap_config
                        (guild_id, honeytrap_channel_id, log_channel_id, action_type,
                         custom_message, enabled, action_count, counter_message_id)
                    VALUES (?, ?, ?, ?, ?, ?, 0, NULL)
                    ON CONFLICT(guild_id) DO UPDATE SET
                        honeytrap_channel_id = excluded.honeytrap_channel_id,
                        log_channel_id = excluded.log_channel_id,
                        action_type = excluded.action_type,
                        custom_message = excluded.custom_message,
                        enabled = excluded.enabled
                    """,
                    (
                        guild_id,
                        honeytrap_channel_id,
                        log_channel_id,
                        action_type,
                        custom_message,
                        1 if enabled else 0,
                    ),
                )
                conn.commit()
            finally:
                conn.close()

    def get_honeytrap(self, guild_id: int) -> Optional[Dict[str, Any]]:
        """Get honeytrap configuration for a guild"""
        with self._lock:
            conn = self._get_connection()
            try:
                row = conn.execute(
                    "SELECT * FROM honeytrap_config WHERE guild_id = ?",
                    (guild_id,),
                ).fetchone()
                return self._row_to_dict(row)
            finally:
                conn.close()

    def update_honeytrap(self, guild_id: int, **kwargs) -> None:
        """Update specific fields of honeytrap configuration"""
        if not kwargs:
            return

        allowed_fields = {
            "honeytrap_channel_id",
            "log_channel_id",
            "action_type",
            "custom_message",
            "enabled",
            "action_count",
            "counter_message_id",
        }

        updates = []
        values = []
        for key, value in kwargs.items():
            if key not in allowed_fields:
                logger.warning(f"⚠️ Ignoring unknown field '{key}' in update_honeytrap")
                continue
            if key == "enabled":
                value = 1 if value else 0
            updates.append(f"{key} = ?")
            values.append(value)

        if not updates:
            return

        values.append(guild_id)
        with self._lock:
            conn = self._get_connection()
            try:
                conn.execute(
                    f"UPDATE honeytrap_config SET {', '.join(updates)} WHERE guild_id = ?",
                    tuple(values),
                )
                conn.commit()
            finally:
                conn.close()

    def delete_honeytrap(self, guild_id: int) -> None:
        """Delete honeytrap configuration for a guild"""
        with self._lock:
            conn = self._get_connection()
            try:
                conn.execute(
                    "DELETE FROM honeytrap_config WHERE guild_id = ?",
                    (guild_id,),
                )
                conn.commit()
            finally:
                conn.close()

    def is_enabled(self, guild_id: int) -> bool:
        """Check if honeytrap is enabled for a guild"""
        config = self.get_honeytrap(guild_id)
        return bool(config.get("enabled", False)) if config else False

    def increment_action_count(self, guild_id: int) -> None:
        """Increment the action count for a guild (thread-safe)"""
        with self._lock:
            conn = self._get_connection()
            try:
                row = conn.execute(
                    "SELECT action_count FROM honeytrap_config WHERE guild_id = ?",
                    (guild_id,),
                ).fetchone()
                if row is None:
                    logger.warning(
                        f"⚠️ Attempted to increment counter for unconfigured guild {guild_id}"
                    )
                    return
                new_count = row["action_count"] + 1
                conn.execute(
                    "UPDATE honeytrap_config SET action_count = ? WHERE guild_id = ?",
                    (new_count, guild_id),
                )
                conn.commit()
            finally:
                conn.close()

    def get_action_count(self, guild_id: int) -> int:
        """Get the total action count for a guild"""
        config = self.get_honeytrap(guild_id)
        return config.get("action_count", 0) if config else 0

    def reset_action_count(self, guild_id: int) -> None:
        """Reset the action count for a guild (thread-safe)"""
        with self._lock:
            conn = self._get_connection()
            try:
                row = conn.execute(
                    "SELECT guild_id FROM honeytrap_config WHERE guild_id = ?",
                    (guild_id,),
                ).fetchone()
                if row is None:
                    return
                conn.execute(
                    "UPDATE honeytrap_config SET action_count = 0 WHERE guild_id = ?",
                    (guild_id,),
                )
                conn.commit()
            finally:
                conn.close()

    def set_counter_message_id(self, guild_id: int, message_id: int) -> None:
        """Store the counter message ID for a guild"""
        with self._lock:
            conn = self._get_connection()
            try:
                row = conn.execute(
                    "SELECT guild_id FROM honeytrap_config WHERE guild_id = ?",
                    (guild_id,),
                ).fetchone()
                if row is None:
                    return
                conn.execute(
                    "UPDATE honeytrap_config SET counter_message_id = ? WHERE guild_id = ?",
                    (message_id, guild_id),
                )
                conn.commit()
            finally:
                conn.close()

    def get_counter_message_id(self, guild_id: int) -> Optional[int]:
        """Get the counter message ID for a guild"""
        config = self.get_honeytrap(guild_id)
        return config.get("counter_message_id") if config else None
