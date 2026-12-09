from django.contrib.sitemaps import Sitemap
from django.db.models import Max
from django.urls import reverse
from django.utils.functional import cached_property

from .models import News, Project, Review, Service

# x-default is the Russian version, as in the pages' own hreflang links.
# Not Django's x_default: it builds the URL from LANGUAGE_CODE "ru-RU", and there are no /ru-ru/ pages.
X_DEFAULT_LANGUAGE = "ru"


class I18nSitemap(Sitemap):
    """Lists every URL in all site languages with hreflang alternates, x-default included."""
    i18n = True
    alternates = True
    protocol = "https"

    def images(self, obj):
        """Photos of the item, listed in the image sitemap."""
        return []

    def get_urls(self, page=1, site=None, protocol=None):
        urls = super().get_urls(page, site, protocol)
        for url in urls:
            obj, _lang = url["item"]
            origin = "/".join(url["location"].split("/")[:3])
            url["images"] = [origin + image.url for image in self.images(obj)]
            default = next(alt for alt in url["alternates"] if alt["lang_code"] == X_DEFAULT_LANGUAGE)
            url["alternates"].append({"lang_code": "x-default", "location": default["location"]})
        return urls


class StaticPagesSitemap(I18nSitemap):
    changefreq = "weekly"

    def items(self):
        return ["home_page", "our_services", "reviews", "projects", "news", "contacts"]

    @cached_property
    def latest_changes(self):
        """When the content of each section last changed: one query per section, read once per sitemap."""
        latest = {
            "our_services": Service.objects.aggregate(at=Max("updated"))["at"],
            "projects": Project.objects.aggregate(at=Max("updated"))["at"],
            "news": News.objects.aggregate(at=Max("updated"))["at"],
            "reviews": Review.objects.filter(is_active=True).aggregate(at=Max("updated"))["at"],
        }
        # The home page shows all of them
        latest["home_page"] = max(filter(None, latest.values()), default=None)
        return latest

    def lastmod(self, item):
        return self.latest_changes.get(item)

    def location(self, item):
        return reverse(item)


class ServiceSitemap(I18nSitemap):
    changefreq = "monthly"

    def items(self):
        return Service.objects.prefetch_related("service_images").order_by("order")

    def location(self, obj):
        return reverse("service_detail", kwargs={"slug": obj.slug, "id": obj.id})

    def lastmod(self, obj):
        return obj.updated

    def images(self, obj):
        header = [obj.header_bg] if obj.header_bg else []
        return header + [img.image for img in obj.service_images.all()]


class ProjectSitemap(I18nSitemap):
    changefreq = "monthly"

    def items(self):
        return Project.objects.prefetch_related("project_images").order_by("-finished_date")

    def location(self, obj):
        return reverse("project_detail", kwargs={"slug": obj.slug, "id": obj.id})

    def lastmod(self, obj):
        return obj.updated

    def images(self, obj):
        return [img.image for img in obj.project_images.all()]


class NewsSitemap(I18nSitemap):
    changefreq = "weekly"

    def items(self):
        return News.objects.prefetch_related("media")

    def location(self, obj):
        return reverse("news_detail", kwargs={"slug": obj.slug, "id": obj.id})

    def lastmod(self, obj):
        return obj.updated

    def images(self, obj):
        return [media.file for media in obj.media.all() if not media.is_video]


SITEMAPS = {
    "pages": StaticPagesSitemap,
    "services": ServiceSitemap,
    "projects": ProjectSitemap,
    "news": NewsSitemap,
}
