# 🪤 Honeytrap Bot

**Developed by [Mr_Freak_cmd](https://github.com/BlackBox-cmd)**

A sophisticated Discord bot that implements an anti-spam/anti-raid mechanism using a honeypot strategy. The bot catches users posting in a designated "honeytrap" channel and automatically applies configurable actions.

## Features

- **Honeypot Channel Detection**: Monitors a designated channel and catches any users who post there
- **Multiple Action Types**: 
  - **Timeout**: 24-hour timeout (default)
  - **Ban**: Permanently ban the user
  - **Warn**: Send a warning message (auto-deletes after 10 seconds)
  - **Disable**: Turns off honeytrap when triggered
- **Smart Admin Immunity**: Server admins are automatically immune to honeytrap actions
- **Custom DM Messages**: Send personalized messages to caught users
- **Logging System**: All actions logged to a designated log channel
- **Permission Checks**: Bot validates required permissions before actions
- **Error Handling**: Graceful handling of permission issues and edge cases

## Requirements

- Python 3.8+
- discord.py 2.3.2+
- Discord Bot Token

## Installation

1. **Clone or download this project**

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Create a `.env` file** (copy from `.env.example`):
```bash
DISCORD_TOKEN=your_bot_token_here
PREFIX=!
```

4. **Get your Discord Bot Token**:
   - Go to [Discord Developer Portal](https://discord.com/developers/applications)
   - Create a new application
   - Go to "Bot" section and click "Add Bot"
   - Copy the token and paste it in `.env`

5. **Set Bot Permissions**:
   - In Developer Portal, go to OAuth2 → URL Generator
   - Select scopes: `bot`
   - Select permissions:
     - Moderate Members (timeout)
     - Ban Members
     - Manage Messages (delete)
     - Send Messages
     - Read Message History
   - Copy the generated URL and invite your bot

## Usage

### Initial Setup

1. **Create a honeytrap channel** (or use an existing one):
```
#honeytrap - The decoy channel where users get caught
```

2. **Configure honeytrap** using slash commands:
```
/honeytrap configure #honeytrap timeout #log-channel
```

This command:
- Sets `#honeytrap` as the monitored channel
- Sets `timeout` as the action (options: timeout, ban, warn, disable)
- Sets `#log-channel` as where actions are logged

### Commands

#### Configuration Commands

| Command | Description | Permissions |
|---------|-------------|-------------|
| `/honeytrap configure` | Configure honeytrap system | Manage Server |
| `/honeytrap message` | Set custom DM message for caught users | Manage Server |
| `/honeytrap status` | View current honeytrap configuration | Manage Server |
| `/honeytrap enable` | Enable honeytrap | Manage Server |
| `/honeytrap disable` | Disable honeytrap | Manage Server |
| `/honeytrap reset` | Reset the catch counter | Manage Server |

#### Examples

```
# Basic setup with timeout action
/honeytrap configure #honeytrap timeout

# Setup with specific action and logging
/honeytrap configure #honeytrap ban #logs

# Set a custom message
/honeytrap message You fell for it! You're not welcome here.

# Check current status
/honeytrap status

# Turn it off temporarily
/honeytrap disable

# Turn it back on
/honeytrap enable

# Reset the counter
/honeytrap reset
```

## How It Works

### Detection Flow
```
User posts in monitored channel
    ↓
Is the user a bot? → Yes → Ignore
    ↓ No
Is the user a server admin? → Yes → Ignore
    ↓ No
Is honeytrap enabled? → No → Ignore
    ↓ Yes
Execute configured action
    ↓
Delete the message
    ↓
Log the action
```

### Action Execution

**Timeout (Default)**
- Applies 24-hour timeout
- Sends DM to user
- Deletes message
- Logs action

**Ban**
- Bans user from server
- Sends DM to user
- Deletes message
- Logs action

**Warn**
- Posts warning message in channel (auto-deletes after 10 seconds)
- Sends DM to user
- Deletes message
- Logs action

**Disable**
- Disables honeytrap system
- Notifies channel
- Logs the incident

## Configuration Storage

Honeytrap configurations are stored in a SQLite database (`honeytrap.db`):

```json
{
  "guild_id": {
    "honeytrap_channel_id": 123456789,
    "log_channel_id": 987654321,
    "action_type": "timeout",
    "custom_message": "Optional custom message",
    "enabled": true,
    "action_count": 1,
    "counter_message_id": 1537647022700625931
  }
}
```

The database layer is thread-safe and suitable for single-instance deployments.

## Project Structure

```
honeytrap-bot/
├── main.py                 # Bot entry point
├── config.py               # Configuration settings
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variables template
├── honeytrap_config.json  # Honeytrap configurations (legacy, auto-generated)
├── honeytrap.db           # SQLite database (auto-generated)
├── cogs/
│   └── honeytrap.py       # Honeytrap cog (commands & listeners)
└── utils/
    ├── database.py        # Configuration storage
    ├── logger.py          # Action logging
    └── permissions.py     # Permission validation
```

## Permissions Required

The bot needs the following permissions:

| Permission | Used For |
|-----------|----------|
| Moderate Members | Applying timeouts |
| Ban Members | Banning users |
| Send Messages | Sending DMs and logging |
| Manage Messages | Deleting messages |
| Read Message History | Processing message content |

## Known Limitations

⚠️ **IMPORTANT**: This bot uses SQLite file-based storage and is optimized for **single-instance deployments**.

### Current Constraints

1. **SQLite Storage** (`honeytrap.db`)
   - Not suitable for production deployments at scale with multiple concurrent writers
   - No built-in backup/recovery mechanism
   - Configuration data persists only locally

2. **Single-Instance Only**
   - The database layer includes thread-safety (threading.Lock) for single-process use
   - Running multiple bot instances against the same SQLite file may cause database locking issues
   - No distributed locking mechanism

3. **No Persistence Between Restarts**
   - Configurations are preserved in SQLite
   - In-memory state (like active tasks) is lost on restart

### Migration Path

For production deployment at scale, consider migrating to:
- **PostgreSQL** (recommended for multi-instance, production use)

This requires:
1. Creating a new database schema
2. Replacing `HoneytrapDatabase` with a PostgreSQL adapter
3. Implementing proper connection pooling
4. Adding transaction support for thread-safe operations

## Development

### Running Tests

Unit tests are included for critical functionality:

```bash
# Install test dependencies
pip install pytest pytest-asyncio

# Run all tests
pytest

# Run specific test file
pytest tests/test_permissions.py

# Run with verbose output
pytest -v
```

**Test Coverage**:
- Permission validation (`test_permissions.py`)
- Database operations (`test_database.py`)
- Configuration validation (`test_config.py`)

### Code Structure

- **`main.py`**: Bot initialization, event handlers, startup diagnostics
- **`config.py`**: Configuration loading with validation
- **`cogs/honeytrap.py`**: Honeytrap commands and message listener
- **`utils/database.py`**: JSON-based configuration storage (thread-safe for single instance)
- **`utils/logger.py`**: Discord embed logging for actions
- **`utils/permissions.py`**: Permission checking utilities
- **`tests/`**: Unit test suite with mocked Discord objects

### Logging

All operations are logged using Python's standard `logging` module:

```bash
# Example log output
2026-08-14 12:00:00,123 - main - INFO - ✅ Bot logged in as HoneytrapBot#1234
2026-08-14 12:00:01,456 - main - INFO - ✅ Synced 7 slash command(s)
2026-08-14 12:00:02,789 - honeytrap - INFO - ✅ Timeout applied to User in My Server
```

**Log Levels Used**:
- `DEBUG`: Detailed diagnostic info (permission checks, action details)
- `INFO`: General operational info (bot startup, actions executed)
- `WARNING`: Warning conditions (missing permissions, unconfigured channels)
- `ERROR`: Error conditions (failed operations, I/O errors)

### Adding Features

When adding new features:

1. **Add configuration support** in `utils/database.py`
2. **Create commands** in `cogs/honeytrap.py`
3. **Add logging** using the logger instance
4. **Write tests** in `tests/test_*.py`
5. **Update this README** with new commands/features

### Production Checklist

Before deploying to production:

- [ ] Validate all environment variables are set (`.env` file)
- [ ] Run unit tests: `pytest`
- [ ] Test honeytrap actions in a test server
- [ ] Review bot permissions are correct
- [ ] Set up external logging/monitoring (e.g., Uptime Kuma)
- [ ] Plan migration to SQLite/PostgreSQL if scaling beyond single instance

**Permission Check**: The bot automatically validates it has required permissions for the configured action and warns admins if they're missing.

## Running the Bot

```bash
python main.py
```

The bot will:
1. Log in and display ready status
2. Set activity to "watching for spammers 🪤"
3. Load the honeytrap cog
4. Start listening for messages
5. (Optional) Send heartbeats to Uptime Kuma if configured

## Uptime Monitoring (Uptime Kuma)

Optionally, monitor your bot's uptime using [Uptime Kuma](https://uptime.kuma.pet/).

### Setup

1. **Create a Push Monitor in Uptime Kuma**:
   - Go to your Uptime Kuma instance
   - Create a new "Push" monitor
   - Copy the push URL

2. **Configure `.env`**:
   ```
   UPTIME_KUMA_ENABLED=true
   UPTIME_KUMA_PUSH_URL=https://your-instance.com/api/push/YOUR_TOKEN?status=up&msg=OK&ping=
   UPTIME_KUMA_INTERVAL=30
   ```

3. **Restart the bot** - it will automatically start sending heartbeats

### Configuration Options

| Variable | Description | Default |
|----------|-------------|----------|
| `UPTIME_KUMA_ENABLED` | Enable/disable uptime monitoring | `false` |
| `UPTIME_KUMA_PUSH_URL` | Uptime Kuma push URL | Empty |
| `UPTIME_KUMA_INTERVAL` | Heartbeat interval in seconds | `30` |

### Features

- ✅ Automatic heartbeat every N seconds
- ✅ Response time tracking (ping)
- ✅ Error handling and logging
- ✅ Optional - doesn't affect bot functionality if disabled

### Example Status Page

Once configured, you can monitor your bot's uptime on your Uptime Kuma status page:

```
Honeytrap Bot Status: UP ✅
Uptime: 99.9%
Response Time: 45ms
Last Check: 30 seconds ago
```

## Keeping Channel Active

The bot can automatically keep each configured honeytrap channel active by sending a message every 24 hours and deleting it after 2 seconds. This prevents Discord from marking the channel as inactive.

### Configuration Options

| Variable | Description | Default |
|----------|-------------|---------|
| `KEEP_CHANNEL_ACTIVE_ENABLED` | Enable/disable keep-alive messages | `true` |
| `KEEP_CHANNEL_ACTIVE_INTERVAL` | Interval between keep-alive messages (seconds) | `86400` (24 hours) |

To disable, set `KEEP_CHANNEL_ACTIVE_ENABLED=false` in your `.env` file.

## Logging

All honeytrap actions are logged with:
- User information (name, ID, avatar)
- Action type and status
- Timestamp
- Error messages (if any)

Logs are sent to the configured log channel with embeds for easy reading.

## Error Handling

The bot gracefully handles:
- Missing permissions (notifies admin)
- Deleted channels (skips logging)
- Users with DMs disabled (continues without error)
- Invalid configurations (provides helpful error messages)
- Network errors (logged with details)

## Troubleshooting

### Bot doesn't respond to commands
- Check bot has "Send Messages" permission
- Verify DISCORD_TOKEN is correct in `.env`
- Ensure PREFIX matches your command usage

### Timeout/Ban not working
- Check bot has "Moderate Members" or "Ban Members" permission
- Verify bot role is higher than user's role
- Check honeytrap is enabled: `!honeytrap-status`

### Messages not being caught
- Verify channel is correctly set: `!honeytrap-status`
- Check honeytrap is enabled
- Ensure you're posting in the correct channel

### Logging not working
- Verify log channel exists and bot can access it
- Check bot has "Send Messages" permission in log channel
- Reconfigure with correct log channel: `!honeytrap #honeytrap timeout #logs`

## Safety Notes

- **Admin Immunity**: Users with "Manage Guild" permission are immune
- **Permission Validation**: Bot checks it has required permissions before actions
- **Message Backup**: All action details are logged before deletion
- **Reversible**: Configurations can be changed or disabled anytime

## License

MIT License

## Support

For issues or questions, please refer to the command help:
```
!help honeytrap
!help honeytrap-message
```

---

**🪤 Honeytrap Bot** | Developed by [Mr_Freak_cmd](https://github.com/BlackBox-cmd) | [Discord Profile](https://discord.com/users/1032253377159118889)
