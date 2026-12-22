from pathlib import Path

from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent

# The database and the secret key. The app creates both on the first start.
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


def load_secret_key():
    """Return the app's own secret key, made on the first start."""
    key_file = DATA_DIR / "secret_key"
    if not key_file.exists():
        new_file = DATA_DIR / "secret_key.new"
        new_file.touch(mode=0o600)
        new_file.write_text(get_random_secret_key())
        new_file.replace(key_file)
    return key_file.read_text()


SECRET_KEY = load_secret_key()
DEBUG = False

# Only SmallRun's edge can reach the app, on its own address or a custom domain.
# The app never builds a link from the host name.
ALLOWED_HOSTS = ["*"]

# TLS ends at the edge. Django needs the original scheme to check the Origin
# header of a form.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

INSTALLED_APPS = ["events"]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "events.identity.IdentityMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": ["django.template.context_processors.request"],
        },
    }
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA_DIR / "db.sqlite3",
        "OPTIONS": {
            # A transaction takes the write lock when it begins, so two people
            # cannot both take the last place.
            "transaction_mode": "IMMEDIATE",
            "init_command": "PRAGMA journal_mode=WAL",
        },
        # A file, not memory, so that the tests can use several threads.
        "TEST": {"NAME": DATA_DIR / "test.sqlite3"},
    }
}

LANGUAGE_CODE = "en-us"
USE_I18N = False
USE_TZ = True
TIME_ZONE = "UTC"

# Django hides errors when DEBUG is off. Write them to the app's logs.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler", "level": "ERROR"}},
    "root": {"handlers": ["console"]},
}
