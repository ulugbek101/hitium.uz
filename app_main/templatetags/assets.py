import hashlib
from functools import lru_cache

from django import template
from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()


@register.simple_tag
def versioned_static(path):
    """
    Static URL with the file's content hash: the address changes whenever the file does,
    so browsers fetch the new file instead of reusing one cached before a release.
    """
    digest = _file_digest(path) if not settings.DEBUG else _file_digest.__wrapped__(path)
    return f"{static(path)}?v={digest}" if digest else static(path)


@lru_cache(maxsize=None)
def _file_digest(path):
    """Read once per process in production: files change only with a release, which restarts it."""
    found = finders.find(path)
    if not found:
        return ""
    with open(found, "rb") as file:
        return hashlib.md5(file.read(), usedforsecurity=False).hexdigest()[:10]
