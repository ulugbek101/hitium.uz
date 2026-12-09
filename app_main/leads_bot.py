"""
Telegram bot in which the admins look through the leads from the site, newest first, PAGE_SIZE at a time.
Read only. Run with `python manage.py leads_bot`.
"""
import html
import math

from aiogram import Bot, Dispatcher, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import BaseFilter, Command
from aiogram.filters.callback_data import CallbackData
from aiogram.types import BotCommand, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import close_old_connections
from django.utils import timezone

from .models import Lead

PAGE_SIZE = 5
# A long message is cut in the list, so a page of leads stays within Telegram's 4096 characters
MESSAGE_PREVIEW = 300
# Two empty lines between leads
SEPARATOR = "\n\n\n"
LIST_FIELDS = ("created", "full_name", "phone_number", "address", "service_name", "message", "is_delivered")

NO_ACCESS = "Этот бот только для администраторов HITIUM."
HINT = "Чтобы посмотреть заявки с сайта, отправьте /leads"


class LeadsPage(CallbackData, prefix="leads"):
    page: int


class IsAdmin(BaseFilter):
    """Only the admins from ADMINS, the same people who get the leads."""

    async def __call__(self, event: Message | CallbackQuery) -> bool:
        return event.from_user is not None and event.from_user.id in settings.TELEGRAM_CHAT_IDS


async def get_page(page):
    """(total, page, pages, leads) with the page number kept within the existing pages."""
    total = await Lead.objects.acount()
    pages = max(1, math.ceil(total / PAGE_SIZE))
    page = min(max(page, 1), pages)
    start = (page - 1) * PAGE_SIZE
    leads = [lead async for lead in Lead.objects.only(*LIST_FIELDS).order_by("-id")[start:start + PAGE_SIZE]]
    return total, page, pages, leads


def format_lead(lead):
    # Stored in UTC, shown in TIME_ZONE (Asia/Tashkent)
    lines = [
        f"<b>№{lead.pk}</b> · {timezone.localtime(lead.created):%d.%m.%Y %H:%M}",
        f"👤 {html.escape(lead.full_name.title())}",
        f"📞 <code>{html.escape(lead.phone_number)}</code>",
        f"📍 {html.escape(lead.address)}",
        f"🛠 {html.escape(lead.service_name)}",
    ]
    if lead.message:
        text = lead.message if len(lead.message) <= MESSAGE_PREVIEW else lead.message[:MESSAGE_PREVIEW].rstrip() + "…"
        lines.append(f"💬 {html.escape(text)}")
    if not lead.is_delivered:
        lines.append("⚠️ Не была доставлена в Telegram")
    return "\n".join(lines)


def format_page(total, page, pages, leads):
    if not total:
        return "📋 Заявок пока нет."
    first = (page - 1) * PAGE_SIZE + 1
    last = first + len(leads) - 1
    header = f"📋 <b>Всего заявок: {total}</b>\nПоказаны {first}–{last} · Страница {page} из {pages}"
    return SEPARATOR.join([header, *map(format_lead, leads)])


def page_keyboard(page, pages):
    buttons = []
    if page > 1:
        buttons.append(InlineKeyboardButton(text="◀ Назад", callback_data=LeadsPage(page=page - 1).pack()))
    # The middle button reloads the page, so new leads show up without sending /leads again
    buttons.append(InlineKeyboardButton(text=f"🔄 {page}/{pages}", callback_data=LeadsPage(page=page).pack()))
    if page < pages:
        buttons.append(InlineKeyboardButton(text="Вперёд ▶", callback_data=LeadsPage(page=page + 1).pack()))
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


async def render(page):
    total, page, pages, leads = await get_page(page)
    return format_page(total, page, pages, leads), page_keyboard(page, pages)


router = Router(name="leads")


@router.message(Command("start", "leads"), IsAdmin())
async def show_leads(message: Message):
    text, keyboard = await render(1)
    await message.answer(text, reply_markup=keyboard)


@router.callback_query(LeadsPage.filter(), IsAdmin())
async def turn_page(callback: CallbackQuery, callback_data: LeadsPage):
    text, keyboard = await render(callback_data.page)
    try:
        await callback.message.edit_text(text, reply_markup=keyboard)
    except TelegramBadRequest as error:
        # Reloading a page with nothing new: Telegram refuses an edit to the same text
        if "message is not modified" not in error.message:
            raise
    await callback.answer()


@router.callback_query()
async def callback_without_access(callback: CallbackQuery):
    await callback.answer(NO_ACCESS, show_alert=True)


@router.message()
async def other_message(message: Message):
    await message.answer(HINT if await IsAdmin()(message) else NO_ACCESS)


async def close_db_connections(handler, event, data):
    """The bot runs for days: drop database connections that went stale, as Django does around each request."""
    await sync_to_async(close_old_connections)()
    try:
        return await handler(event, data)
    finally:
        await sync_to_async(close_old_connections)()


async def run():
    bot = Bot(settings.TELEGRAM_BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dispatcher = Dispatcher()
    dispatcher.update.outer_middleware(close_db_connections)
    dispatcher.include_router(router)
    await bot.set_my_commands([BotCommand(command="leads", description="Заявки с сайта")])
    await dispatcher.start_polling(bot, allowed_updates=dispatcher.resolve_used_update_types())
