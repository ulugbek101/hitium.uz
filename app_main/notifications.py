import asyncio
import logging

import httpx
from django.conf import settings

logger = logging.getLogger(__name__)

TELEGRAM_SEND_URL = "https://api.telegram.org/bot{token}/sendMessage"
# A lead waits on Telegram before the visitor sees the result, so a slow API must not hold the page for long
TELEGRAM_TIMEOUT = httpx.Timeout(5.0, connect=3.0)


async def send_to_telegram(text, *, transport=None):
    """
    Sends an HTML message to every lead chat at once.
    Returns True when at least one chat got it, so a lead is lost only when nobody received it.
    """
    token = settings.TELEGRAM_BOT_TOKEN
    chat_ids = settings.TELEGRAM_CHAT_IDS
    if not token or not chat_ids:
        logger.error("Lead not sent: TELEGRAM_BOT_TOKEN or ADMINS is not set")
        return False

    url = TELEGRAM_SEND_URL.format(token=token)
    async with httpx.AsyncClient(timeout=TELEGRAM_TIMEOUT, transport=transport) as client:
        responses = await asyncio.gather(
            *(
                client.post(url, json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"})
                for chat_id in chat_ids
            ),
            return_exceptions=True,
        )

    delivered = 0
    for chat_id, response in zip(chat_ids, responses):
        if isinstance(response, Exception):
            # Only the type: httpx error messages may include the request URL, and with it the token
            logger.error("Lead not delivered to chat %s: %s", chat_id, type(response).__name__)
        elif response.is_error:
            logger.error("Lead not delivered to chat %s: HTTP %s %s", chat_id, response.status_code, response.text[:200])
        else:
            delivered += 1
    return delivered > 0
