from django import forms
from django.urls import reverse
from django.utils.html import escape
from django.utils.http import url_has_allowed_host_and_scheme


class LeadForm(forms.Form):
    """Service request sent from the contacts page and the contacts block of every page."""

    full_name = forms.CharField(max_length=100)
    phone_number = forms.CharField(max_length=30)
    address = forms.CharField(max_length=255)
    service_id = forms.IntegerField(min_value=1)
    message = forms.CharField(max_length=2000, required=False)

    def telegram_text(self, service_name):
        data = self.cleaned_data
        return (
            f"<b>НОВЫЙ ЗАКАЗ | Hitium.uz</b>\n\n"
            f"ФИО: <b>{escape(data['full_name'].title())}</b>\n"
            f"Номер телефона: <b><code>{escape(data['phone_number'])}</code></b>\n"
            f"Сообщение: <i>{escape(data['message'])}</i>\n\n"
            f"Адрес: <b>{escape(data['address'])}</b>\n"
            f"Тип услуги: <b>{escape(service_name)}</b>"
        )


def back_url(request):
    """The page the form was sent from, so the visitor stays where they were; never another site."""
    url = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return url
    return reverse("contacts")
