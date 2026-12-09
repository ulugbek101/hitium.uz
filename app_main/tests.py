import asyncio
import json
import re
from datetime import date
from unittest import mock

import httpx
from django.contrib.messages import get_messages
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import translation

from .checks import lead_delivery_check
from .models import Client, Lead, News, Project, Review, Service
from .notifications import send_to_telegram
from .templatetags.bento import BIG, HERO, bento_spans, featured_bento_spans
from .views import HOME_SECTION_SIZE

# Home page sections that are left out while they have nothing to show
SECTIONS = ("services", "reviews", "projects", "clients", "news")


def tile_size(span, desktop):
    """(columns, rows) a tile takes on mobile or, with the lg: classes applied, on desktop."""
    size = {"col": 1, "row": 1}
    for cls in sorted(span.split(), key=lambda cls: cls.startswith("lg:")):
        if cls.startswith("lg:") and not desktop:
            continue
        axis, _, count = cls.removeprefix("lg:").rpartition("-span-")
        size[axis] = int(count)
    return size["col"], size["row"]


def area(row, col, width, height):
    return {(row + dr, col + dc) for dr in range(height) for dc in range(width)}


def place(spans, columns, desktop):
    """Cells taken by the tiles when CSS grid auto-places them row by row, as the browser does."""
    taken = set()
    row = col = 0
    for span in spans:
        width, height = tile_size(span, desktop)
        while col + width > columns or area(row, col, width, height) & taken:
            col += 1
            if col + width > columns:
                row, col = row + 1, 0
        taken |= area(row, col, width, height)
        col += width
    return taken


class BentoLayoutTests(SimpleTestCase):
    def assert_no_holes(self, spans):
        for columns, desktop in ((2, False), (4, True)):
            taken = place(spans, columns, desktop)
            rows = max((r for r, _ in taken), default=-1) + 1
            self.assertEqual(taken, {(r, c) for r in range(rows) for c in range(columns)},
                             f"{len(spans)} tiles leave holes in the {columns}-column grid")

    def test_featured_fills_whole_rows_for_any_count(self):
        for count in range(41):
            spans = featured_bento_spans(count)
            self.assertEqual(len(spans), count)
            self.assert_no_holes(spans)

    def test_featured_first_tile_is_big(self):
        for count in range(1, 41):
            self.assertIn(featured_bento_spans(count)[0], (BIG, HERO))

    def test_bento_fills_whole_rows_from_five(self):
        for count in range(5, 41):
            self.assert_no_holes(bento_spans(count))


def create_services(count):
    return [Service.objects.create(name=f"Service {i}", slug=f"service-{i}", description="Text", order=i) for i in range(count)]


def create_reviews(count):
    return [Review.objects.create(fullname=f"Reviewer {i}", video=f"videos/review-{i}.mp4") for i in range(count)]


def create_projects(count):
    return [
        Project.objects.create(name=f"Project {i}", slug=f"project-{i}", description="Text", finished_date=date(2026, 1, i + 1))
        for i in range(count)
    ]


def create_news(count):
    return [
        News.objects.create(title=f"News {i}", slug=f"news-{i}", description="Text", published_date=date(2026, 1, i + 1))
        for i in range(count)
    ]


# Home page sections with a page of their own:
# (page, "see all" button, factory, what a tile links to, which of the factory's items the home page leaves out first)
SECTION_PAGES = {
    "services": ("our_services", "Смотреть все услуги", create_services,
                 lambda s: reverse("service_detail", kwargs={"slug": s.slug, "id": s.id}), -1),
    "reviews": ("reviews", "Смотреть все отзывы", create_reviews, lambda r: r.video.url, 0),
    "projects": ("projects", "Смотреть все проекты", create_projects,
                 lambda p: reverse("project_detail", kwargs={"slug": p.slug, "id": p.id}), 0),
    "news": ("news", "Смотреть все новости", create_news,
             lambda n: reverse("news_detail", kwargs={"slug": n.slug, "id": n.id}), 0),
}


class PageTestCase(TestCase):
    def setUp(self):
        # URLs are reversed with the default "ru-RU" otherwise, and there are no pages under /ru-RU/
        translation.activate("ru")
        self.addCleanup(translation.deactivate)


class HomePageTests(PageTestCase):
    def test_empty_sections_hidden(self):
        response = self.client.get(reverse("home_page"))
        for section in SECTIONS:
            self.assertNotContains(response, f'id="{section}"')

    def test_sections_with_content_shown(self):
        for _, _, create, _, _ in SECTION_PAGES.values():
            create(1)
        Client.objects.create(name="Client", image="client-photos/client.png")
        response = self.client.get(reverse("home_page"))
        for section in SECTIONS:
            self.assertContains(response, f'id="{section}"')

    def test_sections_up_to_limit_show_all_without_button(self):
        for section, (_, label, create, target, _) in SECTION_PAGES.items():
            with self.subTest(section):
                items = create(HOME_SECTION_SIZE)
                response = self.client.get(reverse("home_page"))
                for item in items:
                    self.assertContains(response, target(item))
                self.assertNotContains(response, label)

    def test_sections_over_limit_show_button(self):
        for section, (_, label, create, target, left_out) in SECTION_PAGES.items():
            with self.subTest(section):
                items = create(HOME_SECTION_SIZE + 1)
                response = self.client.get(reverse("home_page"))
                self.assertEqual(len(response.context[f"home_{section}"]), HOME_SECTION_SIZE)
                self.assertNotContains(response, target(items[left_out]))
                self.assertContains(response, label)


class SectionPageTests(PageTestCase):
    def test_pages_show_all_items(self):
        for section, (page, _, create, target, _) in SECTION_PAGES.items():
            with self.subTest(section):
                items = create(HOME_SECTION_SIZE + 3)
                response = self.client.get(reverse(page))
                for item in items:
                    self.assertContains(response, target(item))

    def test_empty_pages_say_so(self):
        for page, text in (("our_services", "Услуги пока не добавлены"), ("reviews", "Отзывов пока нет"),
                           ("projects", "Проекты пока не добавлены"), ("news", "Новостей пока нет")):
            with self.subTest(page):
                self.assertContains(self.client.get(reverse(page)), text)


LEAD = {
    "full_name": "иван петров",
    "phone_number": "+998 90 123 45 67",
    "address": "Ташкент",
    "message": "<b>Нужен монтаж</b>",
}
SEND = "app_main.views.send_to_telegram"


class LeadFormTests(PageTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.service = Service.objects.create(name_ru="Монтаж котельных", slug="montazh", description="Text", order=1)

    def post(self, **fields):
        data = {**LEAD, "service_id": self.service.pk, "next": reverse("our_services"), **fields}
        return self.client.post(reverse("send_email"), data)

    def last_message(self, response):
        message = list(get_messages(response.wsgi_request))[-1]
        return message.tags

    @mock.patch(SEND, new_callable=mock.AsyncMock, return_value=True)
    def test_lead_saved_sent_and_visitor_stays_on_page(self, send):
        response = self.post()
        self.assertRedirects(response, reverse("our_services"), fetch_redirect_response=False)
        self.assertEqual(self.last_message(response), "success")

        lead = Lead.objects.get()
        self.assertTrue(lead.is_delivered)
        self.assertEqual(
            (lead.full_name, lead.service_id, lead.service_name, lead.page, lead.language),
            ("иван петров", self.service.pk, "Монтаж котельных", reverse("our_services"), "ru"),
        )

        text = send.await_args.args[0]
        self.assertIn(f"№{lead.pk}", text)
        self.assertIn("Иван Петров", text)
        self.assertIn("Монтаж котельных", text)
        # Visitor input must not turn into Telegram markup
        self.assertIn("&lt;b&gt;Нужен монтаж&lt;/b&gt;", text)

    @mock.patch(SEND, new_callable=mock.AsyncMock, return_value=False)
    def test_lead_kept_when_delivery_fails(self, send):
        self.assertEqual(self.last_message(self.post()), "error")
        self.assertFalse(Lead.objects.get().is_delivered)

    @mock.patch(SEND, new_callable=mock.AsyncMock, return_value=True)
    def test_invalid_lead_neither_saved_nor_sent(self, send):
        for fields in ({"phone_number": ""}, {"address": ""}, {"service_id": "abc"}, {"service_id": 999999},
                       {"full_name": "x" * 101}, {"message": "x" * 2001}):
            with self.subTest(fields):
                self.assertEqual(self.last_message(self.post(**fields)), "error")
        send.assert_not_awaited()
        self.assertFalse(Lead.objects.exists())

    @mock.patch(SEND, new_callable=mock.AsyncMock, return_value=True)
    def test_never_redirects_to_another_site(self, send):
        for url in ("https://evil.example/", "//evil.example/", ""):
            with self.subTest(url):
                self.assertRedirects(self.post(next=url), reverse("contacts"), fetch_redirect_response=False)

    def test_only_post_allowed(self):
        self.assertEqual(self.client.get(reverse("send_email")).status_code, 405)


def telegram_handler(failing=(), raising=()):
    """Mock Telegram API: records which chats were asked and the most requests in flight at the same time."""
    state = {"chats": [], "in_flight": 0, "max_in_flight": 0}

    async def handler(request):
        chat_id = json.loads(request.content)["chat_id"]
        state["chats"].append(chat_id)
        state["in_flight"] += 1
        state["max_in_flight"] = max(state["max_in_flight"], state["in_flight"])
        await asyncio.sleep(0.01)
        state["in_flight"] -= 1
        if chat_id in raising:
            raise httpx.ConnectTimeout("timed out", request=request)
        if chat_id in failing:
            return httpx.Response(403, json={"ok": False, "description": "Forbidden: bot was blocked by the user"})
        return httpx.Response(200, json={"ok": True})

    return httpx.MockTransport(handler), state


@override_settings(TELEGRAM_BOT_TOKEN="secret-token", TELEGRAM_CHAT_IDS=[1, 2, 3])
class TelegramTests(SimpleTestCase):
    async def test_sends_to_every_chat_at_once(self):
        transport, state = telegram_handler()
        self.assertTrue(await send_to_telegram("text", transport=transport))
        self.assertCountEqual(state["chats"], [1, 2, 3])
        self.assertEqual(state["max_in_flight"], 3)

    async def test_one_chat_getting_it_is_enough_and_failures_are_logged_without_token(self):
        transport, _ = telegram_handler(failing={2}, raising={3})
        with self.assertLogs("app_main.notifications", "ERROR") as logs:
            self.assertTrue(await send_to_telegram("text", transport=transport))
        self.assertEqual(len(logs.records), 2)
        self.assertNotIn("secret-token", "\n".join(logs.output))

    async def test_lost_when_nobody_got_it(self):
        transport, _ = telegram_handler(failing={1, 2, 3})
        with self.assertLogs("app_main.notifications", "ERROR"):
            self.assertFalse(await send_to_telegram("text", transport=transport))

    @override_settings(TELEGRAM_BOT_TOKEN="")
    async def test_not_sent_without_token(self):
        transport, state = telegram_handler()
        with self.assertLogs("app_main.notifications", "ERROR"):
            self.assertFalse(await send_to_telegram("text", transport=transport))
        self.assertEqual(state["chats"], [])


LD_JSON = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


class ContactsTests(PageTestCase):
    def test_contacts_shown_as_text_on_every_page(self):
        service = create_services(1)[0]
        pages = ("contacts", "home_page", "our_services", "projects", "news", "reviews")
        urls = [reverse(page) for page in pages] + [reverse("service_detail", kwargs={"slug": service.slug, "id": service.id})]
        for url in urls:
            with self.subTest(url):
                response = self.client.get(url)
                for text in ("+998 97 445 88 38", 'href="tel:+998974458838"', 'href="mailto:hitium@mail.ru"',
                             "hitium@mail.ru", "Ташкент, Яшнабадский район, ул. Оханграбо, 1", "Пн–Сб, 09:00–18:00"):
                    self.assertContains(response, text)

    def test_contacts_page_is_the_contacts_block(self):
        response = self.client.get(reverse("contacts"))
        self.assertContains(response, '<h1 class="font-display', count=1)
        # The footer's copy of the block is left out, so the page has a single form
        self.assertContains(response, f'action="{reverse("send_email")}"', count=1)

    def test_structured_data_is_valid_json_with_contacts(self):
        service = create_services(1)[0]
        for url in (reverse("home_page"), reverse("service_detail", kwargs={"slug": service.slug, "id": service.id})):
            with self.subTest(url):
                documents = [json.loads(block) for block in LD_JSON.findall(self.client.get(url).content.decode())]
                business = next(
                    doc.get("provider", doc) for doc in documents if "LocalBusiness" in json.dumps(doc)
                )
                self.assertEqual(business["telephone"], "+998974458838")
                self.assertEqual(business["email"], "hitium@mail.ru")
                self.assertEqual(business["address"]["streetAddress"], "ул. Оханграбо, 1")
                self.assertIsInstance(business["geo"]["latitude"], float)


class LeadDeliveryCheckTests(SimpleTestCase):
    @override_settings(TELEGRAM_BOT_TOKEN="token", TELEGRAM_CHAT_IDS=[1])
    def test_configured(self):
        self.assertEqual(lead_delivery_check(None), [])

    @override_settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_IDS=[])
    def test_warns_when_not_configured(self):
        [warning] = lead_delivery_check(None)
        self.assertEqual(warning.id, "app_main.W001")
        self.assertIn("TELEGRAM_BOT_TOKEN, ADMINS", warning.msg)
