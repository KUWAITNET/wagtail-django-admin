"""Settings for the test suite: the sandbox settings, never sandbox/.env.

Database: ``WAGTAIL_DJANGO_ADMIN_TEST_DATABASE_URL`` (PostgreSQL or MySQL),
otherwise in-memory SQLite.
"""

import os

os.environ["DJANGO_READ_DOT_ENV_FILE"] = "False"
os.environ.pop("DATABASE_URL", None)

import environ  # noqa: E402

from settings import *  # noqa: E402, F403  (sandbox/settings.py)

_test_db_url = os.environ.get("WAGTAIL_DJANGO_ADMIN_TEST_DATABASE_URL")
if _test_db_url:
    DATABASES = {"default": environ.Env.db_url_config(_test_db_url)}
    _suffix = os.environ.get("TOX_ENV_NAME", "local").replace("-", "_")
    DATABASES["default"]["TEST"] = {"NAME": f"test_wagtail_django_admin_{_suffix}"}
    if "mysql" in DATABASES["default"]["ENGINE"]:
        DATABASES["default"].setdefault("OPTIONS", {})["charset"] = "utf8mb4"
        DATABASES["default"]["TEST"]["CHARSET"] = "utf8mb4"
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}

if "postgresql" in DATABASES["default"]["ENGINE"]:
    # Django 6.1 (postgres.E005) requires it for Wagtail's search index.
    INSTALLED_APPS = [*INSTALLED_APPS, "django.contrib.postgres"]  # noqa: F405
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
ALLOWED_HOSTS = ["testserver", "localhost"]
DEBUG = False
# Stand-in templates for optional packages (tabular permissions widget).
TEMPLATES[0]["DIRS"] = [*TEMPLATES[0]["DIRS"], BASE_DIR.parent / "tests" / "templates"]  # noqa: F405
