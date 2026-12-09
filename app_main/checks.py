import os
import re

from django.conf import settings
from django.core.checks import Warning, register


@register()
def analytics_format_check(app_configs, **kwargs):
    """Analytics values of the wrong format are left out of the pages; say which, so they get fixed."""
    return [
        Warning(f"{name} in .env has a wrong format and is ignored: the counter or tag is off.", id="app_main.W002")
        for name, pattern in settings.ANALYTICS_FORMATS.items()
        if (value := os.environ.get(name, "").strip()) and not re.fullmatch(pattern, value)
    ]


@register()
def lead_delivery_check(app_configs, **kwargs):
    """Leads from the site forms are lost without these, so deploys should say so loudly."""
    missing = [
        name for name, value in (
            ("TELEGRAM_BOT_TOKEN", settings.TELEGRAM_BOT_TOKEN),
            ("ADMINS", settings.TELEGRAM_CHAT_IDS),
        ) if not value
    ]
    if not missing:
        return []
    return [
        Warning(
            f"{', '.join(missing)} not set in .env: leads from the site forms will not be delivered.",
            id="app_main.W001",
        )
    ]
