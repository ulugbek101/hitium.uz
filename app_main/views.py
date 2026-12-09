from django.conf import settings
from django.contrib import messages
from django.http import Http404, HttpResponseNotAllowed, HttpResponsePermanentRedirect, HttpResponseServerError
from django.shortcuts import render, redirect
from django.template import loader
from django.db.models import Prefetch, prefetch_related_objects
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.formats import date_format
from django.utils.translation import get_language, gettext as _

from .contacts import CONTACTS
from .forms import LeadForm, back_url
from .models import Service, Project, Client, GalleryImage, Review, News, Lead, License
from .notifications import lead_message, send_to_telegram

# Most tiles a home page section shows: 7 to 9 tiles take the same 3 bento rows (6 on mobile), a 10th would start a new one.
# A section with more links to its own page, which shows them all.
HOME_SECTION_SIZE = 9


def home_section(queryset):
    """Tiles of a home page section and whether its own page has more of them."""
    # One item over the limit tells whether there are more than the home page shows
    items = list(queryset[:HOME_SECTION_SIZE + 1])
    return items[:HOME_SECTION_SIZE], len(items) > HOME_SECTION_SIZE


def visible_reviews():
    # The project comes in the same query: each review links to it
    return (
        Review.objects.filter(is_active=True).exclude(video__isnull=True).exclude(video='')
        .select_related("project").order_by('-id')
    )


def latest_projects():
    return Project.objects.prefetch_related("project_images").order_by('-finished_date', '-id')


def get_page_object(request, model, url_name, slug, id):
    """
    (object, redirect) for a /<slug>/<id>/ page. The object is found by id, or by slug when the id is unknown
    (old links). Any URL other than the object's own is sent there permanently, query string (UTM tags) kept:
    so a page has a single address, and a slug of one object with the id of another can't make a 500.
    Only the object row is read here; related rows are fetched by the caller once the page is known to be served.
    """
    obj = model.objects.filter(pk=id).first() or model.objects.filter(slug=slug).first()
    if obj is None:
        raise Http404
    canonical_slug = obj.slug or obj.slug_ru
    if (slug, id) == (canonical_slug, obj.pk):
        return obj, None
    url = reverse(url_name, kwargs={"slug": canonical_slug, "id": obj.pk})
    if request.META.get("QUERY_STRING"):
        url = f"{url}?{request.META['QUERY_STRING']}"
    return obj, HttpResponsePermanentRedirect(url)


def home_page(request):
    # One query serves both the services section and the lead form's list
    services = list(Service.objects.order_by('order'))
    clients = Client.objects.all()
    gallery_images = GalleryImage.objects.all()
    home_services, more_services = home_section(services)
    home_reviews, more_reviews = home_section(visible_reviews())
    home_projects, more_projects = home_section(latest_projects())
    home_news, more_news = home_section(News.objects.prefetch_related("media"))

    context = {
        "home_page": True,
        "services": services,
        "clients": clients,
        "gallery_images": gallery_images,
        "home_services": home_services,
        "more_services": more_services,
        "home_reviews": home_reviews,
        "more_reviews": more_reviews,
        "home_projects": home_projects,
        "more_projects": more_projects,
        "home_news": home_news,
        "more_news": more_news,
    }
    return render(request, "app_main/index2.html", context)


def service_detail(request, slug, id):
    service, redirect_response = get_page_object(request, Service, "service_detail", slug, id)
    if redirect_response:
        return redirect_response
    # Related rows come one query each, however many projects, photos and questions there are
    prefetch_related_objects([service], Prefetch("projects", queryset=latest_projects()), "faqs", "service_images")
    services = Service.objects.order_by('order')

    context = {
        "services": services,
        "service": service,
        "service_detail": True,
    }
    return render(request, "app_main/service_detail.html", context)


def project_detail(request, slug, id):
    project, redirect_response = get_page_object(request, Project, "project_detail", slug, id)
    if redirect_response:
        return redirect_response
    prefetch_related_objects([project], "project_images", "services")
    services = Service.objects.order_by('order')

    context = {
        "project": project,
        "services": services,
    }
    return render(request, "app_main/project_detail.html", context)


def our_services(request):
    services = Service.objects.order_by('order')

    context = {
        "services": services,
    }
    return render(request, "app_main/our_services.html", context)


def reviews(request):
    services = Service.objects.order_by('order')

    context = {
        "services": services,
        "reviews": visible_reviews(),
    }
    return render(request, "app_main/reviews.html", context)


def projects(request):
    services = Service.objects.order_by('order')

    context = {
        "services": services,
        "projects": latest_projects(),
    }
    return render(request, "app_main/projects.html", context)


def news(request):
    services = Service.objects.order_by('order')
    news_list = News.objects.prefetch_related("media")

    context = {
        "services": services,
        "news_list": news_list,
    }
    return render(request, "app_main/news.html", context)


def news_detail(request, slug, id):
    news_item, redirect_response = get_page_object(request, News, "news_detail", slug, id)
    if redirect_response:
        return redirect_response
    prefetch_related_objects([news_item], "media", "services")
    services = Service.objects.order_by('order')

    # Every language version, so the in-page switcher can change the text without a reload
    translations = {}
    for code, name in settings.LANGUAGES:
        with translation.override(code):
            translations[code] = {
                "title": getattr(news_item, f"title_{code}") or news_item.title_ru,
                "description": getattr(news_item, f"description_{code}") or news_item.description_ru,
                "date": date_format(news_item.published_date, "j E Y"),
                "captions": [
                    getattr(media, f"description_{code}") or media.description_ru or ""
                    for media in news_item.media.all()
                ],
            }

    context = {
        "news": news_item,
        "services": services,
        "translations": translations,
    }
    return render(request, "app_main/news_detail.html", context)


def contacts(request):
    services = Service.objects.order_by('order')

    context = {
        "services": services,
        "licenses": License.objects.all(),
    }
    return render(request, "app_main/contacts.html", context)


def page_not_found(request, exception):
    """Site-styled 404 with links to the services and the contacts block, so the visitor has somewhere to go."""
    return render(request, "404.html", {"services": Service.objects.order_by("order")}, status=404)


def server_error(request):
    """500 without the request context or database: whatever broke must not take this page down too."""
    html = loader.get_template("500.html").render({"contacts": CONTACTS, "LANGUAGE_CODE": get_language()})
    return HttpResponseServerError(html)


async def send_email(request):
    """
    Saves a lead, sends it to the admins in Telegram and tells the visitor whether it went through.
    Async so the requests to every admin chat run at once instead of one after another.
    """
    # Not @require_POST: Django 4.2 view decorators don't support async views
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    back = back_url(request)
    form = LeadForm(request.POST)
    if not form.is_valid():
        messages.error(request, _("Проверьте имя, телефон и адрес и отправьте заявку ещё раз."))
        return redirect(back)

    service_name = await (
        Service.objects.filter(pk=form.cleaned_data["service_id"]).values_list("name_ru", flat=True).afirst()
    )
    if service_name is None:
        messages.error(request, _("Выберите услугу из списка и отправьте заявку ещё раз."))
        return redirect(back)

    # Saved first: the lead is kept even if Telegram is down
    lead = form.build_lead(service_name, page=back[:500], language=get_language() or "")
    await lead.asave()

    if await send_to_telegram(lead_message(lead)):
        # update() skips auto_now fields, so `updated` is set here
        await Lead.objects.filter(pk=lead.pk).aupdate(is_delivered=True, updated=timezone.now())
        # The tag is the analytics goal reported on the page the visitor returns to
        messages.success(request, _("Спасибо! Заявка отправлена, мы свяжемся с вами в ближайшее время."), extra_tags="lead_sent")
    else:
        messages.error(request, _("Не удалось отправить заявку. Позвоните нам или напишите в Telegram."))
    return redirect(back)
