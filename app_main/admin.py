from django.contrib import admin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.contrib.auth.models import Group, User
from django.contrib.auth.admin import UserAdmin

from unfold.admin import ModelAdmin, StackedInline, TabularInline

from .models import (
    Service, ServiceImage, ServiceFAQ, Project, ProjectImage, Client, GalleryImage, Review, News, NewsMedia, Lead,
    License,
)

admin.site.unregister(Group)
admin.site.unregister(User)


UNFOLD_INPUT_CLASSES = (
    "border border-base-200 bg-white font-medium min-w-20 placeholder-base-400 rounded-default shadow-xs "
    "text-font-default-light text-sm focus:outline-2 focus:-outline-offset-2 focus:outline-primary-600 "
    "group-[.errors]:border-red-600 focus:group-[.errors]:outline-red-600 dark:bg-base-900 dark:border-base-700 "
    "dark:text-font-default-dark dark:group-[.errors]:border-red-500 dark:focus:group-[.errors]:outline-red-500 "
    "dark:scheme-dark group-[.primary]:border-transparent disabled:!bg-base-50 dark:disabled:!bg-base-800 px-3 "
    "py-2 w-full max-w-2xl "
)


# User change form
class CustomUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User


# User creation form
class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({"class": UNFOLD_INPUT_CLASSES})


@admin.register(User)
class CustomUserAdmin(UserAdmin, ModelAdmin):
    form = CustomUserChangeForm
    add_form = CustomUserCreationForm


class ServiceImageInline(TabularInline):
    model = ServiceImage
    extra = 1


class ServiceFAQInline(StackedInline):
    model = ServiceFAQ
    extra = 0
    # Only the per-language fields: the base ones mirror the current language
    exclude = ("question", "answer")


@admin.register(Service)
class ServiceAdmin(ModelAdmin):
    list_display = ("name",)
    inlines = [ServiceImageInline, ServiceFAQInline]
    # Only the per-language fields: the base ones mirror the current language
    exclude = ("duration", "price", "equipment", "steps", "seo_title", "h1", "meta_description")
    prepopulated_fields = {
        'name': ['name_ru'],
        'slug': ['name_ru'],
        'slug_uz': ['name_uz'],
        'slug_ru': ['name_ru'],
        'slug_en': ['name_en'],
        'description': ['description_ru'],
    }


class ProjectImageInline(TabularInline):
    model = ProjectImage
    extra = 1
    prepopulated_fields = {
        'description': ['description_ru']
    }


@admin.register(Project)
class ProjectAdmin(ModelAdmin):
    inlines = [ProjectImageInline]
    list_display = ("name", "finished_date")
    list_filter = ("services",)
    filter_horizontal = ("services",)
    prepopulated_fields = {
        'name': ['name_ru'],
        'slug': ['name_ru'],
        'slug_uz': ['name_uz'],
        'slug_ru': ['name_ru'],
        'slug_en': ['name_en'],
        'description': ['description_ru'],
    }


@admin.register(Client)
class ClientAdmin(ModelAdmin):
    ...


@admin.register(GalleryImage)
class GalleryImageAdmin(ModelAdmin):
    prepopulated_fields = {
        'description': ['description_ru']
    }


@admin.register(Review)
class ReviewAdmin(ModelAdmin):
    list_display = ("fullname", "author_name", "project", "is_active")
    list_editable = ("is_active",)
    list_select_related = ("project",)
    # Only the per-language fields: the base ones mirror the current language
    exclude = ("author_position", "summary")


class NewsMediaInline(TabularInline):
    model = NewsMedia
    extra = 1
    prepopulated_fields = {
        'description': ['description_ru']
    }


@admin.register(News)
class NewsAdmin(ModelAdmin):
    list_display = ("title", "kind", "published_date", "priority")
    list_editable = ("priority",)
    list_filter = ("kind", "services")
    filter_horizontal = ("services",)
    inlines = [NewsMediaInline]
    prepopulated_fields = {
        'title': ['title_ru'],
        'slug': ['title_ru'],
        'slug_uz': ['title_uz'],
        'slug_ru': ['title_ru'],
        'slug_en': ['title_en'],
        'description': ['description_ru'],
    }


@admin.register(License)
class LicenseAdmin(ModelAdmin):
    list_display = ("title", "order")
    list_editable = ("order",)
    # Only the per-language fields: the base one mirrors the current language
    exclude = ("title",)


@admin.register(Lead)
class LeadAdmin(ModelAdmin):
    """Leads are only looked at: they come from the site forms and are never edited by hand."""

    list_display = ("id", "created", "full_name", "phone_number", "service_name", "is_delivered")
    list_display_links = ("id", "full_name")
    list_filter = ("is_delivered", "service", "language", "created")
    search_fields = ("full_name", "phone_number", "address", "message")
    date_hierarchy = "created"
    list_per_page = 50
    # Filtered lists skip the second COUNT(*) over the whole table
    show_full_result_count = False

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.site_header = "Административный панель Hitium.uz"
admin.site.site_title = "Добро пожаловать в админ панель Hitium.uz"
admin.site.index_title = "Добро пожаловать в админ панель !"
