import asyncio

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Runs the Telegram bot in which the admins look through the leads from the site"

    def handle(self, *args, **options):
        if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_IDS:
            raise CommandError("TELEGRAM_BOT_TOKEN and ADMINS must be set in .env")

        from app_main.leads_bot import run  # aiogram is loaded only for the bot process

        asyncio.run(run())
