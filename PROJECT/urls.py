from urllib.parse import urlparse

from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse
from django.templatetags.static import static as static_url
from django.views.generic import RedirectView
from django.urls import path, include
from django.conf.urls.i18n import i18n_patterns

from app_main.sitemaps import SITEMAPS

from django.conf.urls.static import static
from django.conf import settings

from django.shortcuts import redirect
from django.utils.translation import activate


def switch_language(request):
    lang_code = request.POST.get('language', settings.LANGUAGE_CODE)

    valid_codes = [code for code, _ in settings.LANGUAGES]
    if lang_code not in valid_codes:
        lang_code = settings.LANGUAGE_CODE

    activate(lang_code)

    next_url = request.POST.get('next', '/')

    # Prevent open redirect — reject any URL with a scheme or host
    parsed = urlparse(next_url)
    if parsed.scheme or parsed.netloc:
        next_url = '/'

    # Swap the language prefix in the path
    if not next_url.startswith(f'/{lang_code}/'):
        parts = next_url.lstrip('/').split('/', 1)
        remainder = parts[1] if len(parts) > 1 else ''
        next_url = f'/{lang_code}/{remainder}'

    response = redirect(next_url)
    response.set_cookie(settings.LANGUAGE_COOKIE_NAME, lang_code)
    return response


ROBOTS_TXT = "\n".join([
    "User-agent: *",
    "Allow: /",
    # Service URLs: language switch and the lead form endpoint
    "Disallow: /switch-language/",
    "Disallow: /i18n/",
    "Disallow: /*/send-email/",
    # Yandex: links with UTM tags are the same page
    "Clean-param: utm_source&utm_medium&utm_campaign&utm_content&utm_term",
    # The admin is not listed on purpose: crawlers must reach it to see its X-Robots-Tag noindex,
    # and the file is public, so it would only point at the admin
    "",
    "Sitemap: https://hitium.uz/sitemap.xml",
    "",
])


def robots_txt(request):
    return HttpResponse(ROBOTS_TXT, content_type="text/plain")


urlpatterns = [
    # Browsers and Yandex ask for it at the root; on prod nginx serves the file before Django
    path('favicon.ico', RedirectView.as_view(url=static_url('images/favicon.ico'), permanent=True)),
    path('admin/', admin.site.urls),
    path('switch-language/', switch_language, name='switch_language'),
    path('i18n/', include('django.conf.urls.i18n')),
    path('sitemap.xml', sitemap, {'sitemaps': SITEMAPS}, name='django.contrib.sitemaps.views.sitemap'),
    path('robots.txt', robots_txt),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

urlpatterns += i18n_patterns(
    path('', include('app_main.urls')),
)

handler404 = "app_main.views.page_not_found"
handler500 = "app_main.views.server_error"
