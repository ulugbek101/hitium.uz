from django.conf import settings
from django.utils import timezone
from django.utils.translation import get_language_info, get_language

from .contacts import CONTACTS, company_details


def global_variables(request):
    language_info = get_language_info(get_language())
    code = language_info['code']
    # Each language is named in itself ("Русский", "O‘zbekcha", "English") whatever the page language
    full_language_name = dict(settings.LANGUAGES).get(code, language_info['name_local'])

    language_flags = {
        "ru": "🇷🇺",
        "uz": "🇺🇿",
        "en": "🇺🇸",
    }

    context = {
        "full_language_name": full_language_name,
        "language_flags": language_flags,
        "current_language_flag": language_flags.get(code),
        # The server clock runs in UTC: the year is taken in TIME_ZONE (Asia/Tashkent)
        "current_year": timezone.localdate().year,
        "contacts": CONTACTS,
        "company": company_details(),
        "analytics": {
            "metrika_id": settings.YANDEX_METRIKA_ID,
            "ga_id": settings.GA_MEASUREMENT_ID,
            "google_verification": settings.GOOGLE_SITE_VERIFICATION,
            "yandex_verification": settings.YANDEX_VERIFICATION,
        },
    }
    return context
