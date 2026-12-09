from modeltranslation.translator import register, TranslationOptions
from .models import Service, ServiceFAQ, Project, ProjectImage, GalleryImage, News, NewsMedia, License, Review


@register(Review)
class ReviewTranslationOptions(TranslationOptions):
    fields = ('author_position', 'summary')


@register(License)
class LicenseTranslationOptions(TranslationOptions):
    fields = ('title',)


@register(Service)
class ServiceTranslationOptions(TranslationOptions):
    fields = (
        'name', 'description', 'slug', 'duration', 'price', 'equipment', 'steps', 'seo_title', 'h1', 'meta_description',
    )


@register(ServiceFAQ)
class ServiceFAQTranslationOptions(TranslationOptions):
    fields = ('question', 'answer')


@register(Project)
class ProjectTranslationOptions(TranslationOptions):
    fields = ('name', 'description', 'slug')


@register(ProjectImage)
class ProjectImageTranslationOptions(TranslationOptions):
    fields = ('description',)


@register(GalleryImage)
class GalleryImageTranslationOptions(TranslationOptions):
    fields = ('description',)


@register(News)
class NewsTranslationOptions(TranslationOptions):
    fields = ('title', 'description', 'slug')


@register(NewsMedia)
class NewsMediaTranslationOptions(TranslationOptions):
    fields = ('description',)
