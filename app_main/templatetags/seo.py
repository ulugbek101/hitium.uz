import re

from django import template
from django.conf import settings
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.utils.translation import get_language, gettext

from ..contacts import CONTACTS, business_structured_data, to_script_json

register = template.Library()


@register.simple_tag
def business_ld(root=False):
    """The company as schema.org LocalBusiness JSON: a whole document when root, otherwise a nested object."""
    data = business_structured_data()
    if root:
        data = {"@context": "https://schema.org", **data}
    return mark_safe(to_script_json(data))


def excerpt(text, limit):
    """The start of the text, at most `limit` characters, cut at a word boundary and without an ellipsis."""
    text = " ".join(str(text or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit + 1].rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:—–-")


@register.filter(name="excerpt")
def excerpt_filter(text, limit):
    return excerpt(text, int(limit))


@register.simple_tag
def service_ld(service):
    """schema.org Service of a service page in the current language."""
    url = "https://hitium.uz" + reverse("service_detail", kwargs={"slug": service.slug, "id": service.id})
    data = {
        "@context": "https://schema.org",
        "@type": "Service",
        "@id": f"{url}#service",
        "name": str(service.name),
        "serviceType": str(service.name),
        "description": excerpt(service.description, 300),
        "url": url,
        "provider": business_structured_data(),
        "areaServed": [
            {"@type": "City", "name": str(CONTACTS["city"])},
            {"@type": "Country", "name": gettext("Узбекистан")},
        ],
    }
    if service.header_bg:
        data["image"] = f"https://hitium.uz{service.header_bg.url}"
    return mark_safe(to_script_json(data))


@register.simple_tag
def faq_ld(faqs):
    """schema.org FAQPage JSON of the questions in the current language."""
    return mark_safe(to_script_json({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": str(faq.question), "acceptedAnswer": {"@type": "Answer", "text": str(faq.answer)}}
            for faq in faqs
        ],
    }))

WORD = re.compile(r"\w[\w'ʻ’-]*\w|\w")
STOP_WORDS = {"для", "при", "или", "как", "the", "and", "for", "with", "from", "uchun", "bilan", "hamda"}


@register.simple_tag
def seo_keywords(obj, field):
    """Keywords for a translated field: the full text in every language (current one first),
    then each of its words, without duplicates."""
    current = get_language()[:2]
    codes = sorted((code for code, _ in settings.LANGUAGES), key=lambda code: code != current)
    texts = [text.strip() for text in (getattr(obj, f"{field}_{code}") for code in codes) if text]
    words = [word for text in texts for word in WORD.findall(text) if len(word) > 2]

    keywords, seen = [], set()
    for keyword in texts + words:
        if keyword.lower() not in seen and keyword.lower() not in STOP_WORDS:
            seen.add(keyword.lower())
            keywords.append(keyword)
    return ", ".join(keywords)
