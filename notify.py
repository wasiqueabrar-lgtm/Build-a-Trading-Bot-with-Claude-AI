"""notify.py - optional phone alerts through Telegram.

Set TELEGRAM_TOKEN and TELEGRAM_CHAT_ID to turn it on.
If they are missing, send() quietly does nothing.
"""
import os
import urllib.parse
import urllib.request


def send(text):
    token = os.getenv("TELEGRAM_TOKEN")
    chat = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    body = urllib.parse.urlencode(
        {"chat_id": chat, "text": text[:400]}).encode()
    try:
        urllib.request.urlopen(url, body, timeout=10)
        return True
    except Exception:
        return False
