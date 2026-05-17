# Telegram Remote Shell for Windows

A secure Telegram bot that lets you execute Windows commands remotely from your phone.

## ⚠️ Security Warning

This bot provides **full shell access** to your Windows PC. Only use on machines you own and trust. If your bot token leaks, attackers can execute any command on your system.

## Prerequisites

- Python 3.8+
- Telegram account
- A Telegram bot (from @BotFather)

## Setup

### 1. Get Your Telegram Bot Token

1. Open Telegram and chat with @BotFather
2. Send `/newbot` to create a new bot
3. Follow the prompts to name your bot
4. Copy the bot token (something like `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

### 2. Get Your Telegram User ID

1. Chat with @userinfobot
2. It will reply with your user ID (a number like `123456789`)

### 3. Configure the Bot

Copy `.env.example` to `.env` and fill in your values:

```bash
TELEGRAM_BOT_TOKEN=your_bot_token_here
AUTHORIZED_USER_IDS=123456789
COMMAND_TIMEOUT=30
MAX_COMMANDS_PER_MINUTE=10
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the Bot

```bash
python bot.py
```

## Usage

Once the bot is running, send commands from your Telegram:

| Command | Description |
|---------|-------------|
| `/start` | Start the bot |
| `/help` | Show help |
| `/shell <cmd>` | Execute Windows command |
| `/run <cmd>` | Alias for /shell |
| `/system` | Quick system info |
| `/status` | Check bot status |

### Examples

```
/shell dir C:\
/shell ipconfig /all
/shell powershell "Get-Process | Select-Object -First 5"
/shell tasklist
```

## Auto-Start on Windows

To run the bot automatically when Windows starts:

### Option 1: Task Scheduler

1. Open Task Scheduler (taskschd.msc)
2. Create Basic Task
3. Set trigger: "At logon"
4. Set action: "Start a program" → `python C:\path\to\telegram-shell\bot.py`
5. Configure to run whether logged on or not (may need your password)

### Option 2: NSSM (Non-Sucking Service Manager)

```bash
# Download NSSM, then:
nssm install TelegramShell python.exe "C:\path\to\telegram-shell\bot.py"
nssm start TelegramShell
```

## Security Features

- ✅ User ID allowlist - only your Telegram ID can send commands
- ✅ Rate limiting - prevents command spam
- ✅ Command timeout - stops runaway processes
- ✅ Secure subprocess - uses `shell=False` to prevent injection
- ✅ Logging - all commands logged to `logs/bot.log`
- ✅ Environment variables - no hardcoded secrets

## Troubleshooting

**Bot not responding?**
- Check that your user ID is in `AUTHORIZED_USER_IDS`
- Verify the bot token is correct in `.env`
- Check `logs/bot.log` for errors

**Commands timing out?**
- Increase `COMMAND_TIMEOUT` in `.env`
- The command may be hanging - check manually

**Rate limit hit?**
- Wait 1 minute or increase `MAX_COMMANDS_PER_MINUTE`

## Files

```
telegram-shell/
├── bot.py           # Main bot script
├── requirements.txt # Python dependencies
├── .env             # Your configuration (NOT in git)
├── .env.example     # Template for .env
├── .gitignore       # Git ignore rules
├── logs/            # Log files (auto-created)
└── README.md        # This file
```

## License

MIT - Use at your own risk.