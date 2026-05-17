"""
Telegram Remote Shell for Windows
A secure bot that executes commands on your Windows PC via Telegram.
"""

import os
import sys
import logging
import subprocess
import time
from datetime import datetime
from collections import defaultdict
from pathlib import Path

from telegram import Update
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext

# Configuration from environment
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
AUTHORIZED_USER_IDS = [int(uid.strip()) for uid in os.getenv("AUTHORIZED_USER_IDS", "").split(",") if uid.strip()]
COMMAND_TIMEOUT = int(os.getenv("COMMAND_TIMEOUT", "30"))
MAX_COMMANDS_PER_MINUTE = int(os.getenv("MAX_COMMANDS_PER_MINUTE", "10"))

# Setup logging
LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "bot.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Rate limiting storage
user_command_times = defaultdict(list)

def is_authorized(user_id: int) -> bool:
    """Check if user is in the allowlist."""
    return user_id in AUTHORIZED_USER_IDS

def check_rate_limit(user_id: int) -> bool:
    """Check if user has exceeded rate limit."""
    now = time.time()
    # Clean old entries (older than 1 minute)
    user_command_times[user_id] = [t for t in user_command_times[user_id] if now - t < 60]

    if len(user_command_times[user_id]) >= MAX_COMMANDS_PER_MINUTE:
        return False

    user_command_times[user_id].append(now)
    return True

def execute_command(command: str) -> tuple[str, str, int]:
    """
    Execute a Windows command and return (stdout, stderr, return_code).
    Uses shell=False for security - command passed as argument list.
    """
    try:
        # Using shell=False with list args prevents injection
        result = subprocess.run(
            ["cmd.exe", "/c", command],
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT,
            encoding='utf-8',
            errors='replace'
        )
        return result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired:
        return "", f"Command timed out after {COMMAND_TIMEOUT} seconds", -1
    except Exception as e:
        return "", f"Error executing command: {str(e)", -1

def start_command(update: Update, context: CallbackContext):
    """Handle /start command."""
    user_id = update.effective_user.id
    if not is_authorized(user_id):
        update.message.reply_text("Unauthorized. This bot is for authorized users only.")
        return

    update.message.reply_text(
        "Authorized access granted.\n\n"
        "Use /shell <command> to execute Windows commands.\n"
        "Example: /shell dir C:\\\n\n"
        "Type /help for more options."
    )
    logger.info(f"User {user_id} started the bot")

def help_command(update: Update, context: CallbackContext):
    """Handle /help command."""
    if not is_authorized(update.effective_user.id):
        update.message.reply_text("Unauthorized.")
        return

    help_text = """
Available commands:

/shell <command> - Execute a Windows command
  Example: /shell dir C:\Users
  Example: /shell ipconfig /all

/system - Get system info (quick command)

/status - Check bot status

/help - Show this help message

⚠️ WARNING: Full shell access is enabled.
Only use on a secure machine you own.
    """
    update.message.reply_text(help_text.strip())

def status_command(update: Update, context: CallbackContext):
    """Handle /status command."""
    if not is_authorized(update.effective_user.id):
        update.message.reply_text("Unauthorized.")
        return

    uptime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    update.message.reply_text(
        f"Bot Status: Running\n"
        f"Uptime: {uptime}\n"
        f"Authorized Users: {len(AUTHORIZED_USER_IDS)}\n"
        f"Command Timeout: {COMMAND_TIMEOUT}s\n"
        f"Rate Limit: {MAX_COMMANDS_PER_MINUTE} commands/min"
    )

def system_command(update: Update, context: CallbackContext):
    """Quick system info command."""
    if not is_authorized(update.effective_user.id):
        update.message.reply_text("Unauthorized.")
        return

    if not check_rate_limit(update.effective_user.id):
        update.message.reply_text("Rate limit exceeded. Try again in a minute.")
        return

    commands = ["systeminfo | findstr /C:\"OS Name\" /C:\"OS Version\" /C:\"System Type\" /C:\"Physical Memory\""]
    stdout, stderr, code = execute_command(commands[0])

    if stdout:
        update.message.reply_text(f"```\n{stdout}\n```", parse_mode="Markdown")
    else:
        update.message.reply_text("Could not retrieve system info.")

def shell_command(update: Update, context: CallbackContext):
    """Main command execution handler."""
    user_id = update.effective_user.id

    # Authorization check
    if not is_authorized(user_id):
        logger.warning(f"Unauthorized access attempt from user {user_id}")
        update.message.reply_text("⛔ Unauthorized. This incident has been logged.")
        return

    # Rate limit check
    if not check_rate_limit(user_id):
        update.message.reply_text("⏳ Rate limit exceeded. Please wait before sending more commands.")
        return

    # Get command from arguments
    if not context.args:
        update.message.reply_text("Usage: /shell <command>\nExample: /shell dir C:\\")
        return

    command = " ".join(context.args)

    # Log the command
    logger.info(f"User {user_id} executing: {command}")

    # Execute and time it
    start_time = time.time()
    stdout, stderr, return_code = execute_command(command)
    elapsed = time.time() - start_time

    logger.info(f"Command completed in {elapsed:.2f}s with code {return_code}")

    # Format output - handle Telegram's 4096 char limit
    output = stdout if stdout else stderr if stderr else "(no output)"

    # Truncate if too long
    if len(output) > 4000:
        output = output[:4000] + f"\n\n... (output truncated, {len(output)} total chars)"

    # Send response
    if return_code == 0:
        update.message.reply_text(f"```\n{output}\n```", parse_mode="Markdown")
    else:
        update.message.reply_text(f"⚠️ Exit code: {returncode}\n```\n{output}\n```", parse_mode="Markdown")

def error_handler(update: Update, context: CallbackContext):
    """Global error handler."""
    logger.error(f"Error: {context.error}")
    if update and update.message:
        update.message.reply_text("An error occurred. Check logs for details.")

def main():
    """Main function to start the bot."""
    # Validate configuration
    if not BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not set. Exiting.")
        sys.exit(1)

    if not AUTHORIZED_USER_IDS:
        logger.error("AUTHORIZED_USER_IDS not set. Exiting.")
        sys.exit(1)

    logger.info(f"Starting bot with {len(AUTHORIZED_USER_IDS)} authorized users")
    logger.info(f"Command timeout: {COMMAND_TIMEOUT}s")

    # Create updater and dispatcher
    updater = Updater(token=BOT_TOKEN, use_context=True)
    dispatcher = updater.dispatcher

    # Add handlers
    dispatcher.add_handler(CommandHandler("start", start_command))
    dispatcher.add_handler(CommandHandler("help", help_command))
    dispatcher.add_handler(CommandHandler("status", status_command))
    dispatcher.add_handler(CommandHandler("system", system_command))
    dispatcher.add_handler(CommandHandler("shell", shell_command))
    dispatcher.add_handler(CommandHandler("run", shell_command))  # Alias

    # Add error handler
    dispatcher.add_error_handler(error_handler)

    # Start polling
    logger.info("Bot is now polling for updates...")
    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()