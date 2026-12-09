"""Company contacts for the pages and the structured data: settings.CONTACTS plus the parts that read differently per language."""
import json

from django.conf import settings
from django.utils.translation import get_language, gettext_lazy as _

_lat, _lon = settings.CONTACTS["latitude"], settings.CONTACTS["longitude"]
# Map around the office: about 1.5 km each way
_MAP_SPAN = 0.007

CONTACTS = {
    **settings.CONTACTS,
    # Translated lazily, so each request gets its own language
    "city": _("Ташкент"),
    "district": _("Яшнабадский район"),
    "street": _("ул. Оханграбо, 1"),
    "work_days_display": _("Пн–Сб"),
    "map_url": f"https://yandex.uz/maps/?pt={_lon},{_lat}&z=17&l=map",
    "map_embed_url": (
        "https://www.openstreetmap.org/export/embed.html"
        f"?bbox={_lon - _MAP_SPAN}%2C{_lat - _MAP_SPAN}%2C{_lon + _MAP_SPAN}%2C{_lat + _MAP_SPAN}"
        f"&layer=mapnik&marker={_lat}%2C{_lon}"
    ),
}

# Same escapes as Django's json_script: the JSON goes inside a <script> tag
_SCRIPT_ESCAPES = {ord("<"): "\\u003C", ord(">"): "\\u003E", ord("&"): "\\u0026"}


def company_details():
    """settings.COMPANY for the current language, read per request (so tests can override it)."""
    company = settings.COMPANY
    landmarks = company.get("address_landmark") or {}
    return {
        **{key: value for key, value in company.items() if key != "address_landmark"},
        "address_landmark": landmarks.get((get_language() or "ru")[:2]) or landmarks.get("ru", ""),
        "has_requisites": any(company.get(key) for key in ("legal_name", "inn", "legal_address", "bank_account")),
    }


def business_structured_data():
    """schema.org LocalBusiness of the company in the current language."""
    company = settings.COMPANY
    legal = {key: value for key, value in (("legalName", company["legal_name"]), ("taxID", company["inn"])) if value}
    return {
        "@type": "LocalBusiness",
        # One id for the company everywhere, so other markup (Service.provider) can point at it
        "@id": "https://hitium.uz/#organization",
        "name": "HITIUM",
        "url": "https://hitium.uz",
        "telephone": CONTACTS["phone"],
        "email": CONTACTS["email"],
        "address": {
            "@type": "PostalAddress",
            "streetAddress": str(CONTACTS["street"]),
            "addressLocality": str(CONTACTS["city"]),
            "addressRegion": str(CONTACTS["district"]),
            "addressCountry": "UZ",
        },
        "geo": {"@type": "GeoCoordinates", "latitude": _lat, "longitude": _lon},
        "openingHoursSpecification": [{
            "@type": "OpeningHoursSpecification",
            "dayOfWeek": CONTACTS["work_days"],
            "opens": CONTACTS["opens"],
            "closes": CONTACTS["closes"],
        }],
        "sameAs": [CONTACTS["telegram"], CONTACTS["instagram"]],
        **legal,
    }


def to_script_json(data):
    return json.dumps(data, ensure_ascii=False).translate(_SCRIPT_ESCAPES)
