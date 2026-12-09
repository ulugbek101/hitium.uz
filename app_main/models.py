from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils.translation import gettext

from .text import META_DESCRIPTION_LENGTH, excerpt
from .validators import NEWS_VIDEO_MAX_MB, VIDEO_EXTENSIONS, validate_news_media, validate_video_size


class BaseModel(models.Model):
    created = models.DateTimeField(auto_now_add=True, verbose_name="Создано")
    updated = models.DateTimeField(auto_now=True, verbose_name="Обновлено")

    class Meta:
        abstract = True


class Service(BaseModel):
    name = models.CharField(max_length=200, verbose_name="Название")
    slug = models.SlugField(max_length=250, verbose_name="Слаг")
    description = models.TextField(verbose_name="Описание")
    header_bg = models.ImageField(null=True, blank=True, verbose_name="Задний фон для шапки")
    description_bg = models.ImageField(null=True, blank=True, verbose_name="Задний фон для описания")
    order = models.IntegerField(default=1, verbose_name="Порядок", help_text="Порядок показа услуги в списке услуг")
    # Specifics for the service page; an empty one isn't shown
    duration = models.CharField(
        max_length=100, blank=True, verbose_name="Сроки", help_text="Например: от 2 недель. Пусто — не показывается",
    )
    price = models.CharField(
        max_length=150, blank=True, verbose_name="Стоимость",
        help_text="Например: от 15 000 000 сум за объект. Пусто — «рассчитывается в коммерческом предложении»",
    )
    equipment = models.TextField(
        blank=True, verbose_name="Оборудование и бренды", help_text="По одному пункту в строке",
    )
    steps = models.TextField(blank=True, verbose_name="Этапы работ", help_text="По одному этапу в строке, по порядку")
    # Search engine texts; empty ones are built from the name and description
    seo_title = models.CharField(
        max_length=70, blank=True, verbose_name="SEO-заголовок (title)",
        help_text="До 60 знаков, с городом. Например: Монтаж котельных под ключ в Ташкенте | HITIUM. "
                  "Пусто — «<название> в Ташкенте | HITIUM»",
    )
    h1 = models.CharField(
        max_length=150, blank=True, verbose_name="Заголовок страницы (H1)",
        help_text="Название услуги с уточнением и городом. Пусто — название услуги",
    )
    meta_description = models.CharField(
        max_length=170, blank=True, verbose_name="Описание для поиска (meta description)",
        help_text="140–160 знаков: услуга, довод (проекты), Ташкент, призыв. Пусто — начало описания",
    )

    @property
    def page_title(self):
        return self.seo_title or gettext("%(service)s в Ташкенте") % {"service": self.name} + " | HITIUM"

    @property
    def heading(self):
        return self.h1 or self.name

    @property
    def page_description(self):
        return self.meta_description or excerpt(self.description, META_DESCRIPTION_LENGTH)

    # Translated fields may hold NULL, hence the `or ""`
    @property
    def equipment_list(self):
        return [line.strip() for line in (self.equipment or "").splitlines() if line.strip()]

    @property
    def steps_list(self):
        return [line.strip() for line in (self.steps or "").splitlines() if line.strip()]

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Сервис"
        verbose_name_plural = "Сервисы"
        ordering = ['order']


class ServiceFAQ(BaseModel):
    service = models.ForeignKey(to=Service, on_delete=models.CASCADE, related_name="faqs", verbose_name="Услуга")
    question = models.CharField(max_length=255, verbose_name="Вопрос")
    answer = models.TextField(verbose_name="Ответ")
    order = models.PositiveIntegerField(default=1, verbose_name="Порядок")

    def __str__(self):
        return self.question

    class Meta:
        verbose_name = "Вопрос и ответ"
        verbose_name_plural = "Вопросы и ответы"
        ordering = ["order", "id"]


class ServiceImage(BaseModel):
    service = models.ForeignKey(to=Service, on_delete=models.CASCADE, related_name="service_images")
    image = models.ImageField(upload_to='services/', verbose_name='Изображение выполненных работ')

    def __str__(self):
        return f'{self.service.name} - {self.image.name}'

    class Meta:
        verbose_name = 'Изображение выполненных работ'
        verbose_name_plural = 'Изображения'


class Project(BaseModel):
    name = models.CharField(max_length=255, verbose_name="Название проекта")
    slug = models.SlugField(max_length=250, verbose_name="Слаг")
    description = models.TextField(verbose_name="Описание (что было сделано)")
    finished_date = models.DateField(verbose_name="Когда это было сделано")
    services = models.ManyToManyField(
        to=Service,
        related_name="projects",
        blank=True,
        verbose_name="Услуги",
        help_text="Проект показывается на страницах этих услуг",
    )

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Проект"
        verbose_name_plural = "Проекты"


class ProjectImage(BaseModel):
    project = models.ForeignKey(to=Project, on_delete=models.CASCADE, verbose_name="Проект", related_name="project_images")
    image = models.ImageField(upload_to="project-photos/", verbose_name="Фото")
    description = models.TextField(verbose_name="Описание", null=True, blank=True)

    def __str__(self):
        return self.project.name

    class Meta:
        verbose_name = "Фото проект"
        verbose_name_plural = "Фото проектов"


class Client(BaseModel):
    name = models.CharField(max_length=255, verbose_name="Название организации")
    link = models.URLField(verbose_name="Ссылка на сайт организации", null=True, blank=True, help_text="Введите адрес сайта организации (Не обязательно)")
    image = models.ImageField(upload_to="client-photos/", verbose_name="Фото")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Клиент"
        verbose_name_plural = "Клиенты"


class GalleryImage(BaseModel):
    image = models.ImageField(upload_to="gallery-photos/", verbose_name="Фото")
    description = models.TextField(verbose_name="Описание", null=True, blank=True)

    def __str__(self):
        return self.image.name

    class Meta:
        verbose_name = "Фото галлереи"
        verbose_name_plural = "Фото галлереи"


class Review(BaseModel):
    fullname = models.CharField(max_length=100, verbose_name="Название организации")
    video = models.FileField(
        verbose_name="Видео",
        help_text="Видео отзыв клиента (не больше 20 MB)",
        upload_to="videos/",
        null=True,
        validators=[validate_video_size],
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Показывать отзыв ?",
        help_text="Если отключить, то отзыв не будет показываться. Вместо удаления можно просто отключить видимость",
    )
    # Text next to the video, so search engines and visitors without sound get the review too (audit item 05)
    author_name = models.CharField(max_length=150, blank=True, verbose_name="Автор", help_text="Имя и фамилия")
    author_position = models.CharField(max_length=150, blank=True, verbose_name="Должность автора")
    summary = models.TextField(
        blank=True, verbose_name="Текст отзыва", help_text="Расшифровка или краткое содержание видео",
    )
    project = models.ForeignKey(
        to="Project", on_delete=models.SET_NULL, null=True, blank=True, related_name="reviews",
        verbose_name="Проект", help_text="Проект, выполненный для этого клиента",
    )

    def __str__(self):
        return f"{self.fullname} - {self.created.strftime('%d.%m.%Y %H:%M')}"

    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"


class News(BaseModel):
    title = models.CharField(max_length=255, verbose_name="Заголовок")
    slug = models.SlugField(max_length=250, verbose_name="Слаг")
    description = models.TextField(verbose_name="Текст новости", help_text="Абзацы разделяйте пустой строкой")
    published_date = models.DateField(verbose_name="Дата публикации")
    priority = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Приоритет",
        help_text="Чем меньше число, тем выше новость в списке (1 — большая карточка вверху). "
                  "Без приоритета новости сортируются по дате публикации",
    )
    # Expert articles live in the same section as news (audit item 07)
    NEWS, ARTICLE = "news", "article"
    kind = models.CharField(
        max_length=10, choices=[(NEWS, "Новость"), (ARTICLE, "Статья")], default=NEWS, verbose_name="Тип",
        help_text="Статья — экспертный материал (например, «как выбрать чиллер»), новость — событие компании",
    )
    author = models.CharField(max_length=150, blank=True, verbose_name="Автор", help_text="Имя и должность автора статьи")
    services = models.ManyToManyField(
        to="Service", related_name="news_items", blank=True, verbose_name="Связанные услуги",
        help_text="Ссылки на эти услуги появятся под текстом",
    )

    @property
    def is_article(self):
        return self.kind == self.ARTICLE

    @property
    def cover(self):
        """First photo of the news, used as the hero background."""
        return next((media for media in self.media.all() if not media.is_video), None)

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Новость"
        verbose_name_plural = "Новости"
        ordering = [models.F('priority').asc(nulls_last=True), '-published_date', '-created']


class NewsMedia(BaseModel):
    news = models.ForeignKey(to=News, on_delete=models.CASCADE, verbose_name="Новость", related_name="media")
    file = models.FileField(
        upload_to="news/",
        verbose_name="Фото или видео",
        help_text=f"Фото: JPG, PNG, WebP. Видео: MP4, WebM, MOV — не больше {NEWS_VIDEO_MAX_MB} MB",
        validators=[validate_news_media],
    )
    description = models.TextField(verbose_name="Описание", null=True, blank=True)

    @property
    def is_video(self):
        return self.file.name.lower().endswith(VIDEO_EXTENSIONS)

    def __str__(self):
        return self.file.name

    class Meta:
        verbose_name = "Медиафайл новости"
        verbose_name_plural = "Фото и видео"
        ordering = ['id']


class License(BaseModel):
    """A licence or permit shown as a PDF on the contacts page (audit item 06)."""

    title = models.CharField(max_length=255, verbose_name="Название", help_text="Например: Лицензия на монтаж котельного оборудования")
    file = models.FileField(
        upload_to="licenses/", verbose_name="Файл PDF", validators=[FileExtensionValidator(["pdf"])],
    )
    order = models.PositiveIntegerField(default=1, verbose_name="Порядок")

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = "Лицензия или разрешение"
        verbose_name_plural = "Лицензии и разрешения"
        ordering = ["order", "id"]


class Lead(BaseModel):
    """
    Service request from the site forms. Saved before it is sent to Telegram,
    so a lead is kept even when Telegram is down. `created` is stored in UTC and shown in TIME_ZONE.
    """

    full_name = models.CharField(max_length=100, verbose_name="Имя")
    phone_number = models.CharField(max_length=30, verbose_name="Телефон")
    address = models.CharField(max_length=255, verbose_name="Адрес")
    service = models.ForeignKey(
        to=Service, on_delete=models.SET_NULL, null=True, blank=True, related_name="leads", verbose_name="Услуга",
    )
    # The name as it was when the lead came in: services get renamed or deleted
    service_name = models.CharField(max_length=200, verbose_name="Название услуги")
    message = models.TextField(blank=True, verbose_name="Сообщение")
    page = models.CharField(max_length=500, blank=True, verbose_name="Страница", help_text="С какой страницы отправлена заявка")
    language = models.CharField(max_length=5, blank=True, verbose_name="Язык сайта")
    is_delivered = models.BooleanField(default=False, verbose_name="Доставлена в Telegram")

    def __str__(self):
        return f"№{self.pk} {self.full_name}"

    class Meta:
        verbose_name = "Заявка"
        verbose_name_plural = "Заявки"
        # Newest first; the primary key index serves this order
        ordering = ["-id"]
