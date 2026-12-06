"""Django settings for the Intelligent Learning Platform.

Safe defaults: synthetic-data mode, no external services, external AI disabled
and refused at startup if switched on. Secrets come from environment variables
only (see .env.example); nothing secret is committed.
"""
import os
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "engine"))  # vendored ilp_core v0.1.3


def env(name, default=None):
    return os.environ.get(name, default)


def env_bool(name, default=False):
    return env(name, str(default)).lower() in ("1", "true", "yes", "on")


APP_ENV = env("APP_ENV", "development")
DEBUG = env_bool("DEBUG", APP_ENV == "development")
SECRET_KEY = env("SECRET_KEY") or ("dev-only-insecure-key-change-me" if DEBUG else None)
if not SECRET_KEY:
    raise ImproperlyConfigured("SECRET_KEY must be set when DEBUG is off")
ALLOWED_HOSTS = [h.strip() for h in env("ALLOWED_HOSTS", "localhost,127.0.0.1,.replit.dev,.repl.co").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in env("CSRF_TRUSTED_ORIGINS", "https://*.replit.dev,https://*.repl.co").split(",") if o.strip()]

# Charter §17 / ADR-06-006: no external AI. Refuse to start if someone enables it.
EXTERNAL_AI_ENABLED = env_bool("EXTERNAL_AI_ENABLED", False)
if EXTERNAL_AI_ENABLED:
    raise ImproperlyConfigured("External AI is not permitted in this build (Charter §17).")
# Until privacy/security clearance, only synthetic profiles may be created.
SYNTHETIC_ONLY = env_bool("SYNTHETIC_ONLY", True)

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "learning",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "accounts.middleware.SecurityHeadersMiddleware",
    "accounts.middleware.LoginThrottleMiddleware",
    "accounts.middleware.ParentIdleTimeoutMiddleware",
]
try:  # whitenoise is optional in development
    import whitenoise  # noqa: F401
except ImportError:
    MIDDLEWARE.remove("whitenoise.middleware.WhiteNoiseMiddleware")

ROOT_URLCONF = "ilp_site.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "accounts.context.learner_context",
    ]},
}]
WSGI_APPLICATION = "ilp_site.wsgi.application"

# SQLite for the synthetic demo. PostgreSQL only when ILP_DATABASE_URL=postgres://... is set explicitly.
# (Hosts such as Replit inject a generic DATABASE_URL automatically; it is deliberately ignored so the demo
# never starts using, or paying for, a hosted database by accident.)
DATABASE_URL = env("ILP_DATABASE_URL", "")
if DATABASE_URL.startswith(("postgres://", "postgresql://")):
    from urllib.parse import urlparse
    u = urlparse(DATABASE_URL)
    DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql", "NAME": u.path.lstrip("/"), "USER": u.username,
                             "PASSWORD": u.password, "HOST": u.hostname, "PORT": u.port or 5432,
                             "OPTIONS": {"sslmode": env("DB_SSLMODE", "prefer")}}}
else:
    (BASE_DIR / "data").mkdir(mode=0o700, exist_ok=True)
    try:
        os.chmod(BASE_DIR / "data", 0o700)  # owner-only: the records of the children live here
    except OSError:
        pass
    # WAL: readers never block the writer and a crash cannot leave a half-written page file.
    # IMMEDIATE transactions take the write lock up front, so two simultaneous submissions queue
    # (up to the busy timeout) instead of failing with "database is locked" half-way through.
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": env("SQLITE_PATH", str(BASE_DIR / "data" / "ilp.sqlite3")),
                             "OPTIONS": {"timeout": 20, "transaction_mode": "IMMEDIATE",
                                         "init_command": "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; "
                                                         "PRAGMA busy_timeout=20000; PRAGMA foreign_keys=ON;"}}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "family"
LOGOUT_REDIRECT_URL = "login"

LANGUAGE_CODE = "en"
TIME_ZONE = env("APP_TIMEZONE", "Asia/Amman")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STATIC_ROOT.mkdir(exist_ok=True)

# Sessions and cookies
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * 8
PARENT_IDLE_SECONDS = int(env("PARENT_IDLE_SECONDS", "900"))  # parent area signs out after this much inactivity
# Failed-password lockout (login, unlock, export/delete confirmation, password change): uses the Django cache.
LOGIN_MAX_FAILURES = int(env("LOGIN_MAX_FAILURES", "5"))
LOGIN_LOCK_SECONDS = int(env("LOGIN_LOCK_SECONDS", str(15 * 60)))
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "ilp-default"}}
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
CSRF_COOKIE_HTTPONLY = False  # forms use the hidden token; JS reads the cookie for fetch
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"
# Home-network mode (scripts/run_lan.sh): DEBUG off, served over plain HTTP to devices on the same
# private Wi-Fi only. HTTPS-only cookies would never be sent over HTTP, so they are relaxed here.
LOCAL_NETWORK = env_bool("LOCAL_NETWORK", False)
if not DEBUG and not LOCAL_NETWORK:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SECURE_HSTS_SECONDS = int(env("SECURE_HSTS_SECONDS", "3600"))  # raise (e.g. 31536000) once HTTPS is proven

DATA_UPLOAD_MAX_MEMORY_SIZE = 64 * 1024  # bounded request bodies
REAUTH_SECONDS = 600

# Logging: operational events only; never raw child answers, writing or names (audited in docs/SECURITY_PRIVACY.md).
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"ilp.security": {"handlers": ["console"], "level": "WARNING", "propagate": False}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "WARNING")},
}
