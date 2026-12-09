import re
from pathlib import Path
from environs import Env


env = Env()
env.read_env()

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = env.str("SECRET_KEY")
DEBUG = env.bool("DEBUG", default=False)
TELEGRAM_BOT_TOKEN = env.str("TELEGRAM_BOT_TOKEN", default="")
# Telegram ids of the admins who get every lead sent from the site forms, set per environment in .env.
# Not Django's own ADMINS setting: that one holds (name, email) pairs for error mails.
TELEGRAM_CHAT_IDS = env.list("ADMINS", subcast=int, default=[])

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=['127.0.0.1', 'localhost'])

# Analytics counters and search engine verification: each one is put on the pages only when set in .env.
# A value of the wrong format is left out (and reported by `manage.py check`), so it never reaches the page
# scripts and a typo in an optional counter can't keep the site from starting.
ANALYTICS_FORMATS = {
    "YANDEX_METRIKA_ID": r"\d+",
    "GA_MEASUREMENT_ID": r"G-[A-Z0-9]+",
    "GOOGLE_SITE_VERIFICATION": r"[\w-]+",
    "YANDEX_VERIFICATION": r"[\w-]+",
}


def analytics_env(name):
    value = env.str(name, default="").strip()
    return value if re.fullmatch(ANALYTICS_FORMATS[name], value) else ""


YANDEX_METRIKA_ID = int(analytics_env("YANDEX_METRIKA_ID") or 0) or None
GA_MEASUREMENT_ID = analytics_env("GA_MEASUREMENT_ID")
GOOGLE_SITE_VERIFICATION = analytics_env("GOOGLE_SITE_VERIFICATION")
YANDEX_VERIFICATION = analytics_env("YANDEX_VERIFICATION")

# Company requisites for the contacts page, the footer and the structured data (audit item 06).
# TODO(owner): fill in. Each value is shown only when set, so nothing appears on the site while it's empty.
COMPANY = {
    "legal_name": "",      # full legal entity name, e.g. ООО «...»
    "inn": "",             # ИНН, tax ID
    "legal_address": "",   # юридический адрес
    "bank_name": "",
    "bank_mfo": "",        # МФО, bank code
    "bank_account": "",    # расчётный счёт
    # A landmark next to the office address, per site language
    "address_landmark": {"ru": "", "uz": "", "en": ""},
}

# Company contacts: the one place for the site pages and the structured data.
# The address and working days are translated in app_main/context_processors.py.
CONTACTS = {
    "phone": "+998974458838",
    "phone_display": "+998 97 445 88 38",
    "email": "hitium@mail.ru",
    "telegram": "https://t.me/hitium",
    "instagram": "https://www.instagram.com/hitiumuz/",
    "latitude": 41.248617,
    "longitude": 69.329485,
    "opens": "09:00",
    "closes": "18:00",
    "work_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
}

DATA_UPLOAD_MAX_MEMORY_SIZE = 52428800  # form form data
FILE_UPLOAD_MAX_MEMORY_SIZE = 52428800  # for file data (like images)

UNFOLD = {
    "SITE_TITLE": "Административный панель Hitium.uz",
    "SITE_HEADER": "Добро пожаловать в админ панель Hitium.uz",
}

# Application definition
INSTALLED_APPS = [
    'modeltranslation',

    'unfold',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',

    'app_main',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',  # For multilinguality
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'app_main.middleware.NoIndexAdminMiddleware',
]

ROOT_URLCONF = 'PROJECT.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            BASE_DIR / 'templates',
        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.i18n',
                'app_main.context_processors.global_variables',
            ],
        },
    },
]

WSGI_APPLICATION = 'PROJECT.wsgi.application'

if env.str('POSTGRES_HOST', default=''):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': env.str('POSTGRES_DB'),
            'HOST': env.str('POSTGRES_HOST'),
            'PORT': env.str('POSTGRES_PORT', default='5432'),
            'USER': env.str('POSTGRES_USER'),
            'PASSWORD': env.str('POSTGRES_PASSWORD'),
            'CONN_MAX_AGE': 600,
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }


AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


def gettext(lang): return lang


LANGUAGE_CODE = "ru-RU"
LANGUAGES = (
    ("ru", "Русский"),
    ("uz", "O‘zbekcha"),
    ("en", "English"),
)

LOCALE_PATHS = (
    BASE_DIR / 'locale',
)

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': env.str('REDIS_URL', default='redis://127.0.0.1:6379/1'),
        'OPTIONS': {
            'password': env.str('REDIS_PASSWORD', default=None),
        }
    }
}

# SECURE_SSL_REDIRECT = env.bool(
#     "SECURE_SSL_REDIRECT", default=True)  # Redirect HTTP to HTTPS
# SESSION_COOKIE_SECURE = True  # Secure session cookies
# CSRF_COOKIE_SECURE = True  # Secure CSRF cookies
# Enable HTTP Strict Transport Security (1 year)
# SECURE_HSTS_SECONDS = 31536000
# SECURE_HSTS_INCLUDE_SUBDOMAINS = True
# SECURE_HSTS_PRELOAD = True


TIME_ZONE = 'Asia/Tashkent'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'static'

STATICFILES_DIRS = [
    BASE_DIR / 'staticfiles',
]

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
    },
    "loggers": {
        "app_main": {"handlers": ["console"], "level": "INFO"},
        # Polling start/stop and handler errors of the leads bot
        "aiogram": {"handlers": ["console"], "level": "INFO"},
        # httpx logs every request URL at INFO, and Telegram URLs carry the bot token
        "httpx": {"level": "WARNING"},
    },
}

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_USE_SSL = False
