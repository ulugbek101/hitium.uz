import html
import json
import re
from collections import Counter
from urllib.parse import urlparse

from django.conf import settings
from django.core.management.base import BaseCommand
from django.test import Client

LD_JSON = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
SCRIPTS = re.compile(r"<script\b.*?</script>", re.S)


class Command(BaseCommand):
    help = "Crawls every sitemap URL like an SEO audit: status, title, H1, description, contacts, alt, JSON-LD, counters"

    def handle(self, *args, **options):
        client = Client(HTTP_HOST=settings.ALLOWED_HOSTS[0] if settings.ALLOWED_HOSTS else "localhost")
        sitemap = client.get("/sitemap.xml").content.decode()
        paths = [urlparse(loc).path for loc in re.findall(r"<loc>([^<]+)</loc>", sitemap)]
        titles, problems = Counter(), []

        for path in paths:
            response = client.get(path)
            page = response.content.decode()
            found = []
            if response.status_code != 200:
                problems.append(f"{path}: status {response.status_code}")
                continue
            title = html.unescape(re.search(r"<title>(.*?)</title>", page, re.S).group(1).strip())
            titles[title] += 1
            h1_count = len(re.findall(r"<h1\b", page))
            description = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', page).group(1))
            visible = SCRIPTS.sub("", page)

            if h1_count != 1:
                found.append(f"{h1_count} H1")
            if len(title) > 70:
                found.append(f"title {len(title)} chars")
            if "/services/" in path and not re.search(r"Ташкент|Toshkent|Tashkent", title):
                found.append("service title without the city")
            if description.endswith(("…", "...")) or len(description) > 160:
                found.append(f"description {len(description)} chars / ellipsis")
            if "+998 97 445 88 38" not in visible:
                found.append("phone not visible as text")
            if [img for img in re.findall(r"<img\b[^>]*>", page) if " alt=" not in img]:
                found.append("image without alt")
            for block in LD_JSON.findall(page):
                try:
                    json.loads(block)
                except ValueError:
                    found.append("invalid JSON-LD")
            if settings.YANDEX_METRIKA_ID and "mc.yandex.ru" not in page:
                found.append("no Metrika")
            if settings.GA_MEASUREMENT_ID and "googletagmanager.com" not in page:
                found.append("no GA4")
            if found:
                problems.append(f"{path}: {', '.join(found)}")

        problems += [f"duplicate title ({count}x): {title}" for title, count in titles.items() if count > 1]
        self.stdout.write(f"Checked {len(paths)} URLs")
        self.stdout.write("\n".join(problems) if problems else "No problems found")
