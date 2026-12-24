import json
import os
from pathlib import Path

from dotenv import load_dotenv
import requests


def _load_telegram_credentials():
    load_dotenv()
    bot_id = os.environ.get("TELEGRAM_BOT_ID")
    bot_key = os.environ.get("TELEGRAM_BOT_KEY")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if bot_id and bot_key and chat_id:
        return bot_id, bot_key, chat_id

    auth_file = Path(__file__).parent / "telegram_api.json"
    if not auth_file.is_file():
        raise RuntimeError(
            "Telegram credentials missing: set TELEGRAM_BOT_ID/TELEGRAM_BOT_KEY/TELEGRAM_CHAT_ID "
            f"or provide {auth_file}"
        )

    with auth_file.open("r", encoding="utf-8") as f:
        data = json.load(f)

    cfg = data.get("telegram-api", {})
    bot_id = cfg.get("bot_id")
    bot_key = cfg.get("bot_key")
    chat_id = cfg.get("chat_id")
    if not bot_id or not bot_key or not chat_id:
        raise RuntimeError("Sorry, The telegram bot API auth file has problem!")
    return bot_id, bot_key, chat_id


def send_telegram_message(msg, timeout=5):
    bot_id, bot_key, chat_id = _load_telegram_credentials()
    url = f"https://api.telegram.org/bot{bot_id}:{bot_key}/sendMessage"
    response = requests.post(
        url,
        json={"chat_id": chat_id, "text": str(msg)},
        timeout=timeout,
    )
    response.raise_for_status()
    return response
