from django import forms
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from .models import Lead


class LeadForm(forms.Form):
    """Service request sent from the contacts page and the contacts block of every page."""

    full_name = forms.CharField(max_length=100)
    phone_number = forms.CharField(max_length=30)
    address = forms.CharField(max_length=255)
    service_id = forms.IntegerField(min_value=1)
    message = forms.CharField(max_length=2000, required=False)

    def build_lead(self, service_name, **fields):
        """The lead as entered, not saved yet."""
        data = self.cleaned_data
        return Lead(
            full_name=data["full_name"],
            phone_number=data["phone_number"],
            address=data["address"],
            message=data["message"],
            service_id=data["service_id"],
            service_name=service_name,
            **fields,
        )


def back_url(request):
    """The page the form was sent from, so the visitor stays where they were; never another site."""
    url = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return url
    return reverse("contacts")
