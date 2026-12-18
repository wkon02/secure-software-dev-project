
"""
Django settings for SecureBank.

Security-focused educational banking prototype.
Production security settings are controlled through environment variables.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured


# ============================================================
# BASE CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# ============================================================
# ENVIRONMENT VARIABLE HELPERS
# ============================================================

def get_bool_env(name, default=False):
    """
    Read a boolean environment variable safely.

    Accepted values: true, false, 1, 0, yes, no.
    Invalid values cause startup to fail.
    """
    value = os.environ.get(name)

    if value is None:
        return default

    normalized = value.strip().lower()

    if normalized in ("true", "1", "yes"):
        return True

    if normalized in ("false", "0", "no"):
        return False

    raise ImproperlyConfigured(
        f"{name} must be true or false."
    )


def get_list_env(name, default=None):
    """Read a comma-separated environment variable."""
    value = os.environ.get(name)

    if value is None:
        return default or []

    return [
        item.strip()
        for item in value.split(",")
        if item.strip()
    ]


def get_int_env(name, default=0):
    """Read an integer environment variable safely."""
    value = os.environ.get(name)

    if value is None:
        return default

    try:
        return int(value.strip())
    except (ValueError, AttributeError):
        raise ImproperlyConfigured(
            f"{name} must be a valid integer."
        )


# ============================================================
# APPLICATION SECURITY
# ============================================================

DEBUG = get_bool_env("DJANGO_DEBUG", False)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")

if not SECRET_KEY:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY is missing. "
        "Set a secure secret key before starting SecureBank."
    )

if len(SECRET_KEY) < 50:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY must contain at least 50 characters."
    )

if SECRET_KEY.lower().startswith("django-insecure-"):
    raise ImproperlyConfigured(
        "An insecure development secret key cannot be used."
    )


# ============================================================
# HOST AND ORIGIN VALIDATION
# ============================================================

ALLOWED_HOSTS = get_list_env(
    "DJANGO_ALLOWED_HOSTS",
    ["localhost", "127.0.0.1", "[::1]"] if DEBUG else []
)

if not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "DJANGO_ALLOWED_HOSTS must be configured "
        "when DEBUG is disabled."
    )

if not DEBUG and "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "Wildcard ALLOWED_HOSTS is forbidden "
        "when DEBUG is disabled."
    )

CSRF_TRUSTED_ORIGINS = get_list_env(
    "DJANGO_CSRF_TRUSTED_ORIGINS"
)


# ============================================================
# HTTPS AND TRANSPORT SECURITY
# ============================================================

SECURE_SSL_REDIRECT = get_bool_env(
    "DJANGO_SECURE_SSL_REDIRECT",
    not DEBUG
)

SECURE_COOKIES = get_bool_env(
    "DJANGO_SECURE_COOKIES",
    not DEBUG
)

SECURE_HSTS_SECONDS = get_int_env(
    "DJANGO_HSTS_SECONDS",
    0
)

if SECURE_HSTS_SECONDS < 0:
    raise ImproperlyConfigured(
        "DJANGO_HSTS_SECONDS cannot be negative."
    )

if SECURE_HSTS_SECONDS > 0 and not SECURE_SSL_REDIRECT:
    raise ImproperlyConfigured(
        "HSTS requires HTTPS enforcement to be enabled."
    )

SECURE_HSTS_INCLUDE_SUBDOMAINS = get_bool_env(
    "DJANGO_HSTS_INCLUDE_SUBDOMAINS",
    False
)

SECURE_HSTS_PRELOAD = get_bool_env(
    "DJANGO_HSTS_PRELOAD",
    False
)

SECURE_CONTENT_TYPE_NOSNIFF = True

SECURE_REFERRER_POLICY = (
    "strict-origin-when-cross-origin"
)

SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"

X_FRAME_OPTIONS = "DENY"


# ============================================================
# SESSION SECURITY
# ============================================================

SESSION_COOKIE_HTTPONLY = True

SESSION_COOKIE_SECURE = SECURE_COOKIES

SESSION_COOKIE_SAMESITE = "Lax"

SESSION_COOKIE_AGE = 1800

SESSION_EXPIRE_AT_BROWSER_CLOSE = True

SESSION_SAVE_EVERY_REQUEST = False


# ============================================================
# CSRF SECURITY
# ============================================================

CSRF_COOKIE_HTTPONLY = True

CSRF_COOKIE_SECURE = SECURE_COOKIES

CSRF_COOKIE_SAMESITE = "Lax"


# ============================================================
# APPLICATIONS
# ============================================================

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_extensions",

    "axes",

    "banking",
]

if DEBUG:
    INSTALLED_APPS += ["django_extensions"]

# ============================================================
# MIDDLEWARE
# ============================================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",

    "django.contrib.sessions.middleware.SessionMiddleware",

    "django.middleware.common.CommonMiddleware",

    "django.middleware.csrf.CsrfViewMiddleware",

    "django.contrib.auth.middleware.AuthenticationMiddleware",

    "django.contrib.messages.middleware.MessageMiddleware",

    "django.middleware.clickjacking.XFrameOptionsMiddleware",

    "axes.middleware.AxesMiddleware",
]


# ============================================================
# URL CONFIGURATION
# ============================================================

ROOT_URLCONF = "config.urls"


# ============================================================
# TEMPLATE CONFIGURATION
# ============================================================

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",

        "DIRS": [BASE_DIR / "templates"],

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


# ============================================================
# WSGI CONFIGURATION
# ============================================================

WSGI_APPLICATION = "config.wsgi.application"


# ============================================================
# DATABASE
# ============================================================

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}


# ============================================================
# PASSWORD VALIDATION
# ============================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


# ============================================================
# INTERNATIONALIZATION
# ============================================================

LANGUAGE_CODE = "pl"

TIME_ZONE = "Europe/Warsaw"

USE_I18N = True

USE_TZ = True

USE_THOUSAND_SEPARATOR = True


# ============================================================
# STATIC FILES
# ============================================================

STATIC_URL = "static/"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]


# ============================================================
# EMAIL
# ============================================================

EMAIL_BACKEND = (
    "django.core.mail.backends.console.EmailBackend"
)


# ============================================================
# AUTHENTICATION
# ============================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "login"

LOGIN_REDIRECT_URL = "dashboard"

LOGOUT_REDIRECT_URL = "login"


# ============================================================
# LOGIN ATTACK PROTECTION
# ============================================================

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

AXES_FAILURE_LIMIT = 5

AXES_COOLOFF_TIME = 1

AXES_RESET_ON_SUCCESS = True
