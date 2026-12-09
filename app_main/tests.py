import asyncio
import hashlib
import html
import importlib
import json
import os
import re
from datetime import date, datetime, timezone as dt_timezone
from types import SimpleNamespace
from unittest import mock

import httpx
from asgiref.sync import async_to_sync
from django.apps import apps as django_apps
from django.conf import settings
from django.core.exceptions import ValidationError
from django.contrib.messages import get_messages
from django.contrib.staticfiles import finders
from django.db import connection
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone, translation

from PROJECT import settings as project_settings

from .checks import analytics_format_check, lead_delivery_check
from .leads_bot import (
    MESSAGE_PREVIEW, PAGE_SIZE, SEPARATOR, IsAdmin, format_lead, format_page, get_page, page_keyboard,
)
from .models import Client, Lead, License, News, Project, ProjectImage, Review, Service, ServiceFAQ
from .notifications import send_to_telegram
from .text import excerpt
from .templatetags.bento import BIG, HERO, bento_spans, featured_bento_spans
from .views import HOME_SECTION_SIZE, server_error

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
        return message.level_tag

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


link_projects_migration = importlib.import_module("app_main.migrations.0008_link_projects_to_services")


class ServiceProjectsTests(PageTestCase):
    def service_url(self, service):
        return reverse("service_detail", kwargs={"slug": service.slug, "id": service.id})

    def test_service_page_shows_only_its_projects(self):
        service, other = create_services(2)
        mine, foreign = create_projects(2)
        mine.services.add(service)
        foreign.services.add(other)

        response = self.client.get(self.service_url(service))
        self.assertContains(response, "Наши проекты по этой услуге")
        self.assertContains(response, reverse("project_detail", kwargs={"slug": mine.slug, "id": mine.id}))
        self.assertNotContains(response, reverse("project_detail", kwargs={"slug": foreign.slug, "id": foreign.id}))

    def test_no_block_without_projects(self):
        self.assertNotContains(self.client.get(self.service_url(create_services(1)[0])), "Наши проекты по этой услуге")

    def test_projects_cost_the_same_queries_however_many(self):
        few, many = create_services(2)
        for service, count in ((few, 1), (many, 6)):
            for project in create_projects(count):
                project.services.add(service)
                ProjectImage.objects.create(project=project, image="project-photos/p.jpg")
            ServiceFAQ.objects.bulk_create(
                ServiceFAQ(service=service, question_ru=f"Q{i}", answer_ru="A", order=i) for i in range(count)
            )

        def queries(service):
            with CaptureQueriesContext(connection) as context:
                self.client.get(self.service_url(service))
            return len(context)

        self.assertEqual(queries(few), queries(many))

    def test_project_page_links_its_services(self):
        service = create_services(1)[0]
        project = create_projects(1)[0]
        project.services.add(service)
        response = self.client.get(reverse("project_detail", kwargs={"slug": project.slug, "id": project.id}))
        self.assertContains(response, "Услуги в этом проекте")
        self.assertContains(response, f'href="{self.service_url(service)}"')

    def test_live_projects_linked_by_slug_and_missing_ones_skipped(self):
        services = {
            slug: Service.objects.create(name_ru=slug, slug_ru=slug, slug=slug, description="Text")
            for slug in ("montazh-oborudovaniya", "izgotovlenie-oborudovaniya")
        }
        projects = {
            slug: Project.objects.create(name_ru=slug, slug_ru=slug, slug=slug, description="Text", finished_date=date(2025, 1, 1))
            for slug in ("coca-cola-namangan", "izgotovlenie-i-ustanovka-tankov-dlya-dinay-v-ahangarane")
        }
        # Twice: running again must neither fail nor duplicate
        for _ in range(2):
            link_projects_migration.link_projects(django_apps, None)

        self.assertEqual(
            set(services["montazh-oborudovaniya"].projects.values_list("slug_ru", flat=True)),
            {"coca-cola-namangan", "izgotovlenie-i-ustanovka-tankov-dlya-dinay-v-ahangarane"},
        )
        self.assertEqual(
            list(services["izgotovlenie-oborudovaniya"].projects.values_list("slug_ru", flat=True)),
            ["izgotovlenie-i-ustanovka-tankov-dlya-dinay-v-ahangarane"],
        )
        self.assertEqual(Project.services.through.objects.count(), 3)


class PageAddressTests(PageTestCase):
    """A /<slug>/<id>/ page has one address: any other is sent there for good, and none ends in a 500."""

    def setUp(self):
        super().setUp()
        self.objects = {
            "service_detail": create_services(2),
            "project_detail": create_projects(2),
            "news_detail": create_news(2),
        }

    def url(self, name, slug, id):
        return reverse(name, kwargs={"slug": slug, "id": id})

    def test_own_address_served(self):
        for name, (obj, _) in self.objects.items():
            with self.subTest(name):
                self.assertEqual(self.client.get(self.url(name, obj.slug, obj.pk)).status_code, 200)

    def test_other_addresses_redirect_permanently_keeping_query(self):
        for name, (obj, other) in self.objects.items():
            own = self.url(name, obj.slug, obj.pk)
            # The live site's 500: the slug of one object with the id of another
            for wrong in (self.url(name, other.slug, obj.pk), self.url(name, "no-such-slug", obj.pk),
                          self.url(name, obj.slug, 999999)):
                with self.subTest(wrong):
                    response = self.client.get(wrong + "?utm_source=test")
                    self.assertRedirects(response, own + "?utm_source=test", status_code=301,
                                         fetch_redirect_response=False)

    def test_unknown_page_is_404(self):
        for name in self.objects:
            with self.subTest(name):
                self.assertEqual(self.client.get(self.url(name, "no-such-slug", 999999)).status_code, 404)

    def test_redirect_reads_only_the_object(self):
        service, other = self.objects["service_detail"]
        with self.assertNumQueries(1):
            self.client.get(self.url("service_detail", other.slug, service.pk))


class QueryCountTests(PageTestCase):
    """Pages read related rows one query per relation, whatever their number: these counts must not grow."""

    def setUp(self):
        super().setUp()
        self.service = create_services(3)[0]
        projects = create_projects(3)
        for project in projects:
            project.services.add(self.service)
            ProjectImage.objects.create(project=project, image="project-photos/p.jpg")
        ServiceFAQ.objects.create(service=self.service, question_ru="Q", answer_ru="A")
        self.project = projects[0]
        self.news = create_news(3)[0]
        create_reviews(2)
        Client.objects.create(name="Client", image="client-photos/client.png")

    def test_query_counts(self):
        pages = {
            # services, reviews, projects + photos, news + media, clients
            reverse("home_page"): 7,
            # service, its projects + their photos, FAQ, photos, services for the form
            reverse("service_detail", kwargs={"slug": self.service.slug, "id": self.service.id}): 6,
            # project, photos, services, services for the form
            reverse("project_detail", kwargs={"slug": self.project.slug, "id": self.project.id}): 4,
            # news, media, related services, services for the form
            reverse("news_detail", kwargs={"slug": self.news.slug, "id": self.news.id}): 4,
        }
        for url, count in pages.items():
            with self.subTest(url), self.assertNumQueries(count):
                self.client.get(url)


service_drafts_migration = importlib.import_module("app_main.migrations.0010_service_drafts")


class ServiceSpecificsTests(PageTestCase):
    def setUp(self):
        super().setUp()
        self.service = create_services(1)[0]
        self.url = reverse("service_detail", kwargs={"slug": self.service.slug, "id": self.service.id})

    def test_empty_blocks_hidden_and_general_promises_shown(self):
        response = self.client.get(self.url)
        for text in ("Оборудование и бренды", "Этапы работ", "Вопросы и ответы", "FAQPage"):
            self.assertNotContains(response, text)
        self.assertContains(response, "Выполняем в срок")
        self.assertContains(response, "Стоимость рассчитывается на этапе подготовки коммерческого предложения.")

    def test_filled_blocks_shown(self):
        Service.objects.filter(pk=self.service.pk).update(
            duration_ru="от 2 недель", price_ru="от 15 000 000 сум",
            equipment_ru="KHS\n\n  Tetra Pak  ", steps_ru="Проект\nМонтаж",
        )
        ServiceFAQ.objects.create(service=self.service, question_ru="Есть гарантия?", answer_ru="Да, 1 год.", order=1)

        response = self.client.get(self.url)
        for text in ("от 2 недель", "от 15 000 000 сум", "Оборудование и бренды", "Этапы работ", "Вопросы и ответы",
                     "Есть гарантия?", "Да, 1 год."):
            self.assertContains(response, text)
        self.assertNotContains(response, "Выполняем в срок")
        self.assertEqual(Service.objects.get(pk=self.service.pk).equipment_list, ["KHS", "Tetra Pak"])

        faq_page = next(doc for doc in map(json.loads, LD_JSON.findall(response.content.decode())) if doc["@type"] == "FAQPage")
        self.assertEqual(faq_page["mainEntity"][0]["name"], "Есть гарантия?")
        self.assertEqual(faq_page["mainEntity"][0]["acceptedAnswer"]["text"], "Да, 1 год.")

    def test_lists_survive_empty_translations(self):
        self.assertEqual((Service(equipment_ru=None).equipment_list, Service(steps_ru=None).steps_list), ([], []))

    def test_drafts_fill_only_empty_fields_and_never_duplicate_faqs(self):
        service = Service.objects.create(
            name_ru="Котельные", slug_ru="montazh-kotelnykh", slug="montazh-kotelnykh", description="Text",
            steps_ru="Свои этапы",
        )
        for _ in range(2):
            service_drafts_migration.fill_drafts(django_apps, None)

        service.refresh_from_db()
        self.assertEqual(service.steps_ru, "Свои этапы")
        self.assertIn("Газовые котлы", service.equipment_ru)
        self.assertIn("Gas boilers", service.equipment_en)
        self.assertEqual(service.equipment, service.equipment_ru)
        faqs = list(service.faqs.order_by("order"))
        self.assertEqual(len(faqs), 2)
        self.assertEqual(faqs[-1].question_ru, "Как узнать стоимость?")
        self.assertEqual(faqs[0].question_uz, "Qanday obyektlar uchun qozonxonalar montaj qilasiz?")


ANALYTICS = {
    "YANDEX_METRIKA_ID": 12345,
    "GA_MEASUREMENT_ID": "G-TEST123",
    "GOOGLE_SITE_VERIFICATION": "google-code",
    "YANDEX_VERIFICATION": "yandex-code",
}


class AnalyticsTests(PageTestCase):
    # Set explicitly: the developer's .env may hold real ids
    @override_settings(YANDEX_METRIKA_ID=None, GA_MEASUREMENT_ID="", GOOGLE_SITE_VERIFICATION="", YANDEX_VERIFICATION="")
    def test_nothing_on_the_page_without_ids(self):
        response = self.client.get(reverse("home_page"))
        for text in ("mc.yandex.ru", "googletagmanager.com", "google-site-verification", "yandex-verification", "reachGoal"):
            self.assertNotContains(response, text)

    @override_settings(**ANALYTICS)
    def test_counters_goals_and_verification_when_set(self):
        response = self.client.get(reverse("home_page"))
        for text in (
            '<meta name="google-site-verification" content="google-code"/>',
            '<meta name="yandex-verification" content="yandex-code"/>',
            'ym(12345, "init"', "webvisor: true", "gtag/js?id=G-TEST123", 'gtag("config", "G-TEST123")',
            'ym(12345, "reachGoal", goal)', 'gtag("event", goal)', "click_phone", "click_email", "click_telegram",
            "click_instagram",
        ):
            self.assertContains(response, text)

    @override_settings(**ANALYTICS)
    def test_admin_has_no_counters(self):
        self.assertNotContains(self.client.get(reverse("admin:login")), "mc.yandex.ru")

    @override_settings(**ANALYTICS)
    def test_only_a_delivered_lead_is_reported_as_goal(self):
        service = create_services(1)[0]
        data = {**LEAD, "service_id": service.pk, "next": reverse("contacts")}
        for delivered in (True, False):
            with self.subTest(delivered=delivered), mock.patch(SEND, new_callable=mock.AsyncMock, return_value=delivered):
                response = self.client.post(reverse("send_email"), data, follow=True)
                (self.assertContains if delivered else self.assertNotContains)(response, 'data-goal="lead_sent"')


class MarkupTests(PageTestCase):
    def test_every_image_has_alt(self):
        service = create_services(1)[0]
        project = create_projects(1)[0]
        ProjectImage.objects.create(project=project, image="project-photos/p.jpg")
        urls = [reverse(name) for name in ("home_page", "our_services", "projects", "news", "reviews", "contacts")] + [
            reverse("service_detail", kwargs={"slug": service.slug, "id": service.id}),
            reverse("project_detail", kwargs={"slug": project.slug, "id": project.id}),
        ]
        for url in urls:
            with self.subTest(url):
                images = re.findall(r"<img\b[^>]*>", self.client.get(url).content.decode())
                self.assertEqual([img for img in images if not re.search(r"\salt=", img)], [])

    def test_service_markup(self):
        service = create_services(1)[0]
        url = reverse("service_detail", kwargs={"slug": service.slug, "id": service.id})
        documents = [json.loads(block) for block in LD_JSON.findall(self.client.get(url).content.decode())]
        markup = next(doc for doc in documents if doc["@type"] == "Service")
        self.assertEqual(markup["url"], f"https://hitium.uz{url}")
        self.assertEqual(markup["serviceType"], service.name)
        self.assertEqual(markup["provider"]["@id"], "https://hitium.uz/#organization")
        self.assertEqual([area["@type"] for area in markup["areaServed"]], ["City", "Country"])

    def test_excerpt_cuts_at_a_word_without_ellipsis(self):
        self.assertEqual(excerpt("Монтаж котельных под ключ в Ташкенте", 20), "Монтаж котельных под")
        self.assertEqual(excerpt("Коротко", 20), "Коротко")
        self.assertEqual(excerpt("Слово, ещё слово", 7), "Слово")
        self.assertEqual(excerpt(None, 10), "")


class SearchTextTests(PageTestCase):
    def setUp(self):
        super().setUp()
        self.service = Service.objects.create(
            name_ru="Монтаж котельных", slug_ru="kotelnye", slug="kotelnye", order=1,
            description_ru="Монтаж котельных — это комплекс работ " + "по установке котлов и обвязке " * 10,
        )
        self.url = reverse("service_detail", kwargs={"slug": "kotelnye", "id": self.service.id})

    def meta(self, html, name):
        return re.search(rf'<meta name="{name}" content="([^"]*)"', html).group(1)

    def test_fallbacks_name_the_city_and_never_cut_mid_word(self):
        html = self.client.get(self.url).content.decode()
        self.assertIn("<title>Монтаж котельных в Ташкенте | HITIUM</title>", html)
        self.assertIn(">Монтаж котельных</h1>", html)
        description = self.meta(html, "description")
        self.assertLessEqual(len(description), 160)
        self.assertFalse(description.endswith(("…", "...")))
        self.assertTrue(self.service.description_ru.startswith(description))
        self.assertEqual(self.service.description_ru[len(description)], " ")

    def test_own_texts_used_when_set(self):
        Service.objects.filter(pk=self.service.pk).update(
            seo_title_ru="Монтаж котельных под ключ в Ташкенте | HITIUM",
            h1_ru="Монтаж котельных под ключ в Ташкенте",
            meta_description_ru="Котельные под ключ в Ташкенте. Звоните.",
        )
        html = self.client.get(self.url).content.decode()
        self.assertIn("<title>Монтаж котельных под ключ в Ташкенте | HITIUM</title>", html)
        self.assertIn(">Монтаж котельных под ключ в Ташкенте</h1>", html)
        self.assertEqual(self.meta(html, "description"), "Котельные под ключ в Ташкенте. Звоните.")
        self.assertEqual(html.count("<h1"), 1)


seo_texts_migration = importlib.import_module("app_main.migrations.0012_service_seo_texts")


class ApprovedSearchTextTests(PageTestCase):
    def test_home_page_names_the_city(self):
        html = self.client.get(reverse("home_page")).content.decode()
        self.assertIn("<title>Монтаж оборудования и инженерных систем в Ташкенте | HITIUM</title>", html)
        self.assertRegex(html, r"<h1[^>]*>Монтаж промышленного оборудования и инженерных систем в Ташкенте</h1>")

    def test_migration_fills_only_empty_fields(self):
        service = Service.objects.create(
            name_ru="Котельные", slug_ru="montazh-kotelnykh", slug="montazh-kotelnykh", description="Text",
            h1_ru="Свой заголовок",
        )
        seo_texts_migration.fill_texts(django_apps, None)
        service.refresh_from_db()
        self.assertEqual(service.h1_ru, "Свой заголовок")
        self.assertEqual(service.seo_title_ru, "Монтаж котельных под ключ в Ташкенте | HITIUM")
        self.assertEqual(service.seo_title, service.seo_title_ru)
        self.assertEqual(service.seo_title_en, "Turnkey Boiler Room Installation in Tashkent | HITIUM")
        self.assertTrue(140 <= len(service.meta_description_uz) <= 160)


COMPANY = {
    "legal_name": "ООО «HITIUM ENGINEERING»", "inn": "301234567", "legal_address": "г. Ташкент, ул. Тестовая, 1",
    "bank_name": "Тест Банк", "bank_mfo": "00123", "bank_account": "20208000900123456001",
    "address_landmark": {"ru": "напротив рынка", "uz": "bozor qarshisida", "en": ""},
}
EMPTY_COMPANY = {key: ({"ru": "", "uz": "", "en": ""} if key == "address_landmark" else "") for key in COMPANY}


class RequisitesTests(PageTestCase):
    @override_settings(COMPANY=EMPTY_COMPANY)
    def test_nothing_shown_while_empty(self):
        contacts = self.client.get(reverse("contacts")).content.decode()
        self.assertNotIn('id="requisites"', contacts)
        self.assertNotIn("Ориентир", contacts)
        self.assertNotIn("ИНН", contacts)
        self.assertNotIn("legalName", contacts)

    @override_settings(COMPANY=COMPANY)
    def test_shown_on_contacts_footer_and_markup(self):
        contacts = self.client.get(reverse("contacts")).content.decode()
        for text in ("Реквизиты", "ООО «HITIUM ENGINEERING»", "301234567", "20208000900123456001", "00123",
                     "Ориентир: напротив рынка"):
            self.assertIn(text, html.unescape(contacts))
        business = next(doc for doc in map(json.loads, LD_JSON.findall(contacts)) if doc.get("@type") == "LocalBusiness")
        self.assertEqual((business["legalName"], business["taxID"]), ("ООО «HITIUM ENGINEERING»", "301234567"))

        footer = html.unescape(self.client.get(reverse("news")).content.decode())
        self.assertIn("ООО «HITIUM ENGINEERING» · ИНН 301234567", footer)

    @override_settings(COMPANY=COMPANY)
    def test_landmark_in_page_language_with_russian_fallback(self):
        with translation.override("uz"):
            self.assertIn("bozor qarshisida", self.client.get(reverse("contacts")).content.decode())
        with translation.override("en"):
            self.assertIn("напротив рынка", self.client.get(reverse("contacts")).content.decode())

    @override_settings(COMPANY=EMPTY_COMPANY)
    def test_licenses_listed_as_pdfs(self):
        License.objects.create(title_ru="Лицензия на монтаж котлов", file="licenses/boilers.pdf")
        contacts = self.client.get(reverse("contacts")).content.decode()
        self.assertIn("Лицензии и разрешения", contacts)
        self.assertIn('href="/media/licenses/boilers.pdf"', contacts)

    def test_only_pdf_accepted(self):
        with self.assertRaises(ValidationError):
            License(title_ru="Скан", title="Скан", file="licenses/scan.jpg").full_clean()


class ReviewTextTests(PageTestCase):
    def test_review_text_author_and_project_shown(self):
        project = create_projects(1)[0]
        Review.objects.create(
            fullname="АО Tenge Bank", video="videos/tenge.mp4", author_name="Иван Иванов",
            author_position_ru="Главный инженер", summary_ru="Котельную сдали в срок.", project=project,
        )
        page = html.unescape(self.client.get(reverse("reviews")).content.decode())
        for text in ("АО Tenge Bank", "Иван Иванов, Главный инженер", "Котельную сдали в срок.",
                     reverse("project_detail", kwargs={"slug": project.slug, "id": project.id})):
            self.assertIn(text, page)
        home = html.unescape(self.client.get(reverse("home_page")).content.decode())
        self.assertIn("Иван Иванов · Главный инженер", home)

    def test_empty_text_fields_left_out(self):
        Review.objects.create(fullname="ООО Family Group", video="videos/family.mp4")
        page = self.client.get(reverse("reviews")).content.decode()
        self.assertNotIn("<blockquote", page)
        self.assertNotIn("Проект:", page)

    def test_reviews_page_queries_do_not_grow_with_reviews(self):
        def queries():
            with CaptureQueriesContext(connection) as context:
                self.client.get(reverse("reviews"))
            return len(context)

        project = create_projects(1)[0]
        Review.objects.create(fullname="A", video="videos/a.mp4", project=project)
        few = queries()
        for i in range(5):
            Review.objects.create(fullname=f"B{i}", video=f"videos/b{i}.mp4", project=project)
        self.assertEqual(queries(), few)


class ArticleTests(PageTestCase):
    def setUp(self):
        super().setUp()
        self.service = create_services(1)[0]
        self.article = News.objects.create(
            title_ru="Как выбрать чиллер", slug_ru="kak-vybrat-chiller", slug="kak-vybrat-chiller", description="Text",
            published_date=date(2026, 12, 1), kind=News.ARTICLE, author="Иван Иванов, главный инженер",
        )
        self.article.services.add(self.service)

    def markup(self, news):
        page = self.client.get(reverse("news_detail", kwargs={"slug": news.slug, "id": news.id})).content.decode()
        return page, next(doc for doc in map(json.loads, LD_JSON.findall(page)) if "Article" in doc["@type"])

    def test_article_has_author_type_and_related_service(self):
        page, markup = self.markup(self.article)
        self.assertEqual(markup["@type"], "Article")
        self.assertEqual(markup["author"], {"@type": "Person", "name": "Иван Иванов, главный инженер"})
        self.assertIn("Связанные услуги", page)
        self.assertIn(reverse("service_detail", kwargs={"slug": self.service.slug, "id": self.service.id}), page)

    def test_news_keeps_news_markup_with_the_company_as_author(self):
        news = create_news(1)[0]
        page, markup = self.markup(news)
        self.assertEqual(markup["@type"], "NewsArticle")
        self.assertEqual(markup["author"]["name"], "HITIUM")
        self.assertNotIn("Связанные услуги", page)

    def test_article_in_sitemap_in_every_language(self):
        content = self.client.get("/sitemap.xml").content.decode()
        url = next(url for url in re.findall(r"<url>(.*?)</url>", content, re.S) if "kak-vybrat-chiller" in url)
        self.assertEqual(set(re.findall(r'hreflang="([^"]+)"', url)), {"ru", "uz", "en", "x-default"})


class AssetVersionTests(PageTestCase):
    def test_styles_carry_a_content_version(self):
        page = self.client.get(reverse("home_page")).content.decode()
        version = re.search(r'href="/static/css/tailwind\.css\?v=([0-9a-f]{10})"', page)
        self.assertIsNotNone(version)
        with open(finders.find("css/tailwind.css"), "rb") as file:
            self.assertEqual(version.group(1), hashlib.md5(file.read()).hexdigest()[:10])
        self.assertRegex(page, r'href="/static/css/index\.css\?v=[0-9a-f]{10}"')


class ErrorPageTests(PageTestCase):
    def test_404_is_site_styled_with_services_and_contacts(self):
        service = create_services(1)[0]
        response = self.client.get("/ru/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Страница не найдена", status_code=404)
        self.assertContains(response, reverse("service_detail", kwargs={"slug": service.slug, "id": service.id}), status_code=404)
        self.assertContains(response, "+998 97 445 88 38", status_code=404)
        self.assertNotContains(response, 'rel="canonical"', status_code=404)

    def test_500_needs_no_database(self):
        with self.assertNumQueries(0):
            response = server_error(RequestFactory().get("/"))
        self.assertEqual(response.status_code, 500)
        self.assertContains(response, "+998 97 445 88 38", status_code=500)
        self.assertContains(response, 'href="tel:+998974458838"', status_code=500)


class SitemapTests(PageTestCase):
    def test_every_url_has_all_languages_and_x_default_on_russian(self):
        create_services(1)
        create_projects(1)
        content = self.client.get("/sitemap.xml").content.decode()
        urls = re.findall(r"<url>(.*?)</url>", content, re.S)
        self.assertTrue(urls)
        for url in urls:
            alternates = dict(re.findall(r'hreflang="([^"]+)" href="([^"]+)"', url))
            self.assertEqual(set(alternates), {"ru", "uz", "en", "x-default"})
            self.assertEqual(alternates["x-default"], alternates["ru"])

    def test_sections_carry_their_last_change(self):
        create_projects(1)
        content = self.client.get("/sitemap.xml").content.decode()
        projects_url = next(url for url in re.findall(r"<url>(.*?)</url>", content, re.S) if "/ru/projects/</loc>" in url)
        self.assertIn(f"<lastmod>{timezone.localdate():%Y-%m-%d}</lastmod>", projects_url)


class AnalyticsSettingsTests(SimpleTestCase):
    def test_empty_or_malformed_values_are_left_out(self):
        cases = {"": "", "G-ABC123": "G-ABC123", " G-ABC123 ": "G-ABC123", 'G-1"><script>': "", "g-abc123": ""}
        for raw, expected in cases.items():
            with self.subTest(raw), mock.patch.dict(os.environ, {"GA_MEASUREMENT_ID": raw}):
                self.assertEqual(project_settings.analytics_env("GA_MEASUREMENT_ID"), expected)

    def test_check_names_malformed_values_only(self):
        values = {"YANDEX_METRIKA_ID": "abc", "GA_MEASUREMENT_ID": "", "GOOGLE_SITE_VERIFICATION": "ok_Code-1",
                  "YANDEX_VERIFICATION": "<bad>"}
        with mock.patch.dict(os.environ, values):
            warnings = analytics_format_check(None)
        self.assertEqual({w.id for w in warnings}, {"app_main.W002"})
        self.assertEqual(sorted(w.msg.split()[0] for w in warnings), ["YANDEX_METRIKA_ID", "YANDEX_VERIFICATION"])


class TimeZoneTests(SimpleTestCase):
    def test_aware_datetimes_shown_in_tashkent(self):
        self.assertTrue(settings.USE_TZ)
        self.assertEqual(settings.TIME_ZONE, "Asia/Tashkent")


def create_leads(count, **fields):
    return Lead.objects.bulk_create(
        Lead(full_name=f"lead {i}", phone_number=f"+99890000000{i}", address="Ташкент", service_name="Монтаж", **fields)
        for i in range(count)
    )


class LeadsBotTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.leads = create_leads(12, is_delivered=True)

    def test_pages_newest_first_with_total_range_and_page(self):
        # Sync test: assertNumQueries can't be entered in an async one; the ORM still runs on this thread's connection
        with self.assertNumQueries(2):
            total, page, pages, leads = async_to_sync(get_page)(2)
        self.assertEqual((total, page, pages), (12, 2, 3))
        self.assertEqual([lead.pk for lead in leads], [lead.pk for lead in reversed(self.leads)][5:10])

        text = format_page(total, page, pages, leads)
        self.assertTrue(text.startswith("📋 <b>Всего заявок: 12</b>\nПоказаны 6–10 · Страница 2 из 3\n\n\n"))
        self.assertEqual(text.count(SEPARATOR), PAGE_SIZE)

    async def test_page_number_kept_within_pages(self):
        for asked, (page, shown) in ((0, (1, 5)), (-3, (1, 5)), (3, (3, 2)), (99, (3, 2))):
            with self.subTest(asked):
                total, got, pages, leads = await get_page(asked)
                self.assertEqual((got, len(leads)), (page, shown))
        self.assertIn("Показаны 11–12 · Страница 3 из 3", format_page(*(await get_page(3))))

    async def test_empty(self):
        await Lead.objects.all().adelete()
        self.assertEqual(format_page(*(await get_page(1))), "📋 Заявок пока нет.")

    async def test_time_shown_in_tashkent(self):
        lead = self.leads[0]
        await Lead.objects.filter(pk=lead.pk).aupdate(created=datetime(2026, 12, 9, 9, 0, tzinfo=dt_timezone.utc))
        lead = await Lead.objects.aget(pk=lead.pk)
        self.assertIn(f"№{lead.pk}</b> · 09.12.2026 14:00", format_lead(lead))

    def test_lead_text_escaped_cut_and_marked_when_not_delivered(self):
        lead = Lead(pk=7, full_name="<b>иван</b>", phone_number="+998", address="A & B", service_name="S",
                    message="x" * (MESSAGE_PREVIEW + 50), is_delivered=False, created=timezone.now())
        text = format_lead(lead)
        self.assertIn("&lt;B&gt;Иван&lt;/B&gt;", text)
        self.assertIn("A &amp; B", text)
        self.assertIn("💬 " + "x" * MESSAGE_PREVIEW + "…", text)
        self.assertIn("⚠️ Не была доставлена в Telegram", text)

    def test_keyboard_shows_only_existing_pages(self):
        def labels(page, pages):
            return [button.text for button in page_keyboard(page, pages).inline_keyboard[0]]

        self.assertEqual(labels(1, 1), ["🔄 1/1"])
        self.assertEqual(labels(1, 3), ["🔄 1/3", "Вперёд ▶"])
        self.assertEqual(labels(2, 3), ["◀ Назад", "🔄 2/3", "Вперёд ▶"])
        self.assertEqual(labels(3, 3), ["◀ Назад", "🔄 3/3"])

    @override_settings(TELEGRAM_CHAT_IDS=[1])
    async def test_only_admins(self):
        self.assertTrue(await IsAdmin()(SimpleNamespace(from_user=SimpleNamespace(id=1))))
        self.assertFalse(await IsAdmin()(SimpleNamespace(from_user=SimpleNamespace(id=2))))
        self.assertFalse(await IsAdmin()(SimpleNamespace(from_user=None)))


class LeadDeliveryCheckTests(SimpleTestCase):
    @override_settings(TELEGRAM_BOT_TOKEN="token", TELEGRAM_CHAT_IDS=[1])
    def test_configured(self):
        self.assertEqual(lead_delivery_check(None), [])

    @override_settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_IDS=[])
    def test_warns_when_not_configured(self):
        [warning] = lead_delivery_check(None)
        self.assertEqual(warning.id, "app_main.W001")
        self.assertIn("TELEGRAM_BOT_TOKEN, ADMINS", warning.msg)
