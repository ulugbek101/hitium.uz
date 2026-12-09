from django.conf import settings
from django.contrib import messages
from django.http import HttpResponseNotAllowed
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Prefetch, Q
from django.utils import timezone, translation
from django.utils.formats import date_format
from django.utils.translation import get_language, gettext as _

from .forms import LeadForm, back_url
from .models import Service, Project, Client, GalleryImage, Review, News, Lead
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
    return Review.objects.filter(is_active=True).exclude(video__isnull=True).exclude(video='').order_by('-id')


def latest_projects():
    return Project.objects.prefetch_related("project_images").order_by('-finished_date', '-id')


def home_page(request):
    services = Service.objects.order_by('order')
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
    services = Service.objects.order_by('order')
    # The service's projects with their photos come in two queries, however many projects there are
    service = get_object_or_404(
        Service.objects.prefetch_related(Prefetch("projects", queryset=latest_projects()), "faqs"),
        Q(slug=slug) | Q(id=id),
    )

    context = {
        "services": services,
        "service": service,
        "service_detail": True,
    }
    return render(request, "app_main/service_detail.html", context)


def project_detail(request, slug, id):
    project = get_object_or_404(
        Project.objects.prefetch_related("project_images", "services"),
        Q(slug=slug) | Q(id=id)
    )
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
    news_item = get_object_or_404(News.objects.prefetch_related("media"), id=id)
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
    }
    return render(request, "app_main/contacts.html", context)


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
