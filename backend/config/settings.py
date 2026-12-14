"""
Django settings for the Campus Connect backend.

Every secret and environment-specific value is read from environment variables
(see .env.example). Nothing sensitive is hard-coded here.
"""
from datetime import timedelta
from pathlib import Path
import os

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_str(name, default=""):
    """Like os.getenv, but an empty value (e.g. `MEDIA_ROOT=` in .env) means "use the default"."""
    value = os.getenv(name, "").strip()
    return value or default


def env_path(name, default):
    """A folder path from the environment. Relative paths are relative to backend/, never
    to the folder a command happens to be run from."""
    path = Path(env_str(name, str(default))).expanduser()
    return path if path.is_absolute() else (BASE_DIR / path).resolve()


def env_list(name, default=""):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


# --------------------------------------------------------------------------- #
# Core
# --------------------------------------------------------------------------- #
DEBUG = env_bool("DEBUG", False)

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "django-insecure-dev-only-key-change-me"  # local development only
    else:
        raise ImproperlyConfigured("SECRET_KEY environment variable is required when DEBUG is off.")

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
# Render exposes the service hostname automatically.
if os.getenv("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "corsheaders",
    "drf_spectacular",
    # Local apps
    "core",
    "accounts",
    "products",
    "orders",
    "messaging",
    "notifications",
    "ai_features",
]

MIDDLEWARE = [
    # First, so Render's health check works on any host and over plain HTTP.
    "core.middleware.HealthCheckMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# --------------------------------------------------------------------------- #
# Database – PostgreSQL via DATABASE_URL
# --------------------------------------------------------------------------- #
DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=int(os.getenv("DB_CONN_MAX_AGE", "60")),
            conn_health_checks=True,
            ssl_require=env_bool("DB_SSL_REQUIRE", False),
        )
    }
elif DEBUG:
    # Convenience fallback so the project boots without Postgres during early
    # development. PostgreSQL is the supported database – set DATABASE_URL.
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
else:
    raise ImproperlyConfigured("DATABASE_URL environment variable is required in production.")

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --------------------------------------------------------------------------- #
# Authentication
# --------------------------------------------------------------------------- #
AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# College email verification. When enabled, registration only accepts emails on
# academic domains (or the explicit ALLOWED_EMAIL_DOMAINS list, if provided).
REQUIRE_COLLEGE_EMAIL = env_bool("REQUIRE_COLLEGE_EMAIL", True)
COLLEGE_EMAIL_SUFFIXES = env_list("COLLEGE_EMAIL_SUFFIXES", ".ac.in,.edu,.edu.in")
ALLOWED_EMAIL_DOMAINS = env_list("ALLOWED_EMAIL_DOMAINS", "")
# Students must click the link emailed at registration before they can list items,
# place orders or send messages (browsing always works). Without SMTP settings the
# email (and its link) is printed in the server terminal instead of being sent.
# An administrator can also verify a student: python manage.py verify_student <email>
REQUIRE_EMAIL_VERIFICATION = env_bool("REQUIRE_EMAIL_VERIFICATION", True)

# --------------------------------------------------------------------------- #
# Django REST Framework & JWT
# --------------------------------------------------------------------------- #
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ("rest_framework_simplejwt.authentication.JWTAuthentication",),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticatedOrReadOnly",),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StandardPagination",
    "PAGE_SIZE": 12,
    # JSON for normal requests, multipart/form-data for image uploads.
    "DEFAULT_PARSER_CLASSES": (
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.MultiPartParser",
        "rest_framework.parsers.FormParser",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "core.exceptions.api_exception_handler",
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": os.getenv("THROTTLE_ANON", "120/min"),
        "user": os.getenv("THROTTLE_USER", "300/min"),
        "auth": os.getenv("THROTTLE_AUTH", "10/min"),
        "ai": os.getenv("THROTTLE_AI", "10/min"),
        "ai_daily": os.getenv("THROTTLE_AI_DAILY", "100/day"),
        "messages": os.getenv("THROTTLE_MESSAGES", "30/min"),
        "contact": os.getenv("THROTTLE_CONTACT", "5/hour"),
    },
    "TEST_REQUEST_DEFAULT_FORMAT": "json",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=int(os.getenv("JWT_ACCESS_MINUTES", "30"))),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=int(os.getenv("JWT_REFRESH_DAYS", "7"))),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Campus Connect API",
    "DESCRIPTION": "REST API for Campus Connect – a marketplace for students.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "ENUM_NAME_OVERRIDES": {
        "UserRoleEnum": "accounts.models.User.Role",
        "ProductStatusEnum": "products.models.Product.Status",
        "OrderStatusEnum": "orders.models.Order.Status",
    },
}

# --------------------------------------------------------------------------- #
# CORS / CSRF – React dev server and the deployed Vercel frontend
# --------------------------------------------------------------------------- #
CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
# Optional regex, e.g. ^https://campus-connect-.*\.vercel\.app$ for Vercel preview deployments.
CORS_ALLOWED_ORIGIN_REGEXES = env_list("CORS_ALLOWED_ORIGIN_REGEXES", "")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS", "")

# --------------------------------------------------------------------------- #
# Internationalisation
# --------------------------------------------------------------------------- #
LANGUAGE_CODE = "en-us"
TIME_ZONE = os.getenv("TIME_ZONE", "Asia/Kolkata")
USE_I18N = True
USE_TZ = True

# --------------------------------------------------------------------------- #
# Static & media files
# --------------------------------------------------------------------------- #
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = env_str("MEDIA_URL", "/media/")
MEDIA_ROOT = env_path("MEDIA_ROOT", BASE_DIR / "media")

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

# Single-server mode: Django also serves the built React app (frontend/dist).
# `npm start` in the project root builds it and runs Django on one address.
# On Vercel + Render this folder doesn't exist and the setting does nothing.
FRONTEND_DIST = env_path("FRONTEND_DIST", BASE_DIR.parent / "frontend" / "dist")
if (FRONTEND_DIST / "index.html").exists():
    WHITENOISE_ROOT = FRONTEND_DIST  # /assets/*.js, /favicon.svg … served directly

# Uploaded images live in MEDIA_ROOT. On Render, attach a persistent disk and
# point MEDIA_ROOT at its mount path (e.g. /var/data/media) – the normal
# filesystem is wiped on every deploy. SERVE_MEDIA lets Django serve those files.
SERVE_MEDIA = env_bool("SERVE_MEDIA", DEBUG)

# Upload limits
MAX_IMAGE_SIZE_MB = int(os.getenv("MAX_IMAGE_SIZE_MB", "5"))
MAX_IMAGES_PER_PRODUCT = int(os.getenv("MAX_IMAGES_PER_PRODUCT", "5"))
# Real photos for the demo listings, kept with the code (see demo_photos/README.md).
DEMO_PHOTOS_DIR = BASE_DIR / "demo_photos"
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# --------------------------------------------------------------------------- #
# Google Gemini (server-side only)
# --------------------------------------------------------------------------- #
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
# Google retires older models (gemini-2.5-flash is closed to new users).
# `python manage.py check_gemini --list-models` shows what your key can use.
GEMINI_MODEL = env_str("GEMINI_MODEL", "gemini-3.8-flash")
# Tried in order when the main model is overloaded, over quota or unavailable.
# Empty (GEMINI_FALLBACK_MODELS=) = only ever use GEMINI_MODEL.
GEMINI_FALLBACK_MODELS = env_list("GEMINI_FALLBACK_MODELS", "gemini-3.5-flash,gemini-3.1-flash-lite")
# When a model is busy (503) or has a server error, wait and try the same model again:
# after 2 s, then 4 s, 8 s … up to GEMINI_RETRIES times, never longer than GEMINI_MAX_WAIT_SECONDS
# in total (keep it under the 60 s web-server timeout).
GEMINI_RETRIES = int(env_str("GEMINI_RETRIES", "2"))
GEMINI_MAX_WAIT_SECONDS = int(env_str("GEMINI_MAX_WAIT_SECONDS", "45"))
GEMINI_TIMEOUT_SECONDS = int(os.getenv("GEMINI_TIMEOUT_SECONDS", "20"))
# How much the model "thinks" before answering (less = faster, cheaper replies):
# - Gemini 3 and newer use a level: minimal | low | medium | high (empty = model default)
# - Gemini 2.x models use a token budget instead (0 = off, empty = model default)
GEMINI_THINKING_LEVEL = env_str("GEMINI_THINKING_LEVEL", "low")
GEMINI_THINKING_BUDGET = os.getenv("GEMINI_THINKING_BUDGET", "0")

# --------------------------------------------------------------------------- #
# Email (verification links, password reset)
# Fill in EMAIL_HOST / EMAIL_HOST_USER / EMAIL_HOST_PASSWORD and emails are sent
# over SMTP; otherwise they are printed in the server terminal (console backend).
# Check the settings with: python manage.py check_email you@example.com
# --------------------------------------------------------------------------- #
CONSOLE_EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
SMTP_EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = os.getenv("EMAIL_HOST", "").strip()
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "").strip()
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "").replace(" ", "")  # Gmail shows app passwords in groups of 4
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", EMAIL_PORT != 465)
EMAIL_USE_SSL = env_bool("EMAIL_USE_SSL", EMAIL_PORT == 465 and not EMAIL_USE_TLS)
EMAIL_TIMEOUT = int(os.getenv("EMAIL_TIMEOUT", "15"))  # seconds; a slow mail server never hangs registration
EMAIL_BACKEND = env_str("EMAIL_BACKEND", "")
if not EMAIL_BACKEND or (EMAIL_HOST and EMAIL_BACKEND == CONSOLE_EMAIL_BACKEND):
    EMAIL_BACKEND = SMTP_EMAIL_BACKEND if EMAIL_HOST else CONSOLE_EMAIL_BACKEND
DEFAULT_FROM_EMAIL = env_str("DEFAULT_FROM_EMAIL", "")
if (not DEFAULT_FROM_EMAIL or "example.com" in DEFAULT_FROM_EMAIL) and "@" in EMAIL_HOST_USER:
    DEFAULT_FROM_EMAIL = f"Campus Connect <{EMAIL_HOST_USER}>"  # most providers only send "from" your own address
DEFAULT_FROM_EMAIL = DEFAULT_FROM_EMAIL or "Campus Connect <no-reply@campusconnect.local>"
FRONTEND_URL = env_str("FRONTEND_URL", "http://localhost:5173")

# --------------------------------------------------------------------------- #
# Production security
# --------------------------------------------------------------------------- #
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "3600"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"
    SECURE_REFERRER_POLICY = "same-origin"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": os.getenv("LOG_LEVEL", "INFO")},
    # The HTTP client used by google-genai logs every request at INFO – too noisy.
    "loggers": {"httpx": {"level": "WARNING"}, "google_genai": {"level": "WARNING"}},
}
