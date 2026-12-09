from django.apps import AppConfig


class AppMainConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'app_main'
    verbose_name = 'Приложения'

    def ready(self):
        from . import checks  # noqa: F401 registers the system checks
