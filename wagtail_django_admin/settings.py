"""Library settings.

Settings read by the Django admin integration are exposed as functions so
they are looked up at request time (``override_settings`` works and nothing
is frozen at import).
"""

from django.conf import settings
from django.utils.module_loading import import_string

# ---------------------------------------------------------------------------
# Django admin inside Wagtail
# ---------------------------------------------------------------------------

_MISSING = object()


def custom_menu():
    """``WAGTAIL_ADMIN_CUSTOM_MENU``, or ``None`` when the setting is absent.

    ``None`` means every app and model registered with the Django admin site
    is shown in the Wagtail sidebar.
    """
    value = getattr(settings, "WAGTAIL_ADMIN_CUSTOM_MENU", _MISSING)
    return None if value is _MISSING else value


def admin_site():
    """The Django ``AdminSite`` shown inside Wagtail.

    ``WAGTAIL_DJANGO_ADMIN_SITE`` may be a dotted path or an ``AdminSite``
    instance; defaults to ``django.contrib.admin.site``.
    """
    site = getattr(settings, "WAGTAIL_DJANGO_ADMIN_SITE", "django.contrib.admin.site")
    if isinstance(site, str):
        site = import_string(site)
    return site


def dashboard_menu():
    """Label, icon and order of the "Django Dashboard" sidebar item.

    ``WAGTAIL_DJANGO_ADMIN_DASHBOARD_LABEL`` (default "Django Dashboard") is
    also the dashboard's page title; set it to ``None`` or ``""`` to hide
    the item. ``WAGTAIL_DJANGO_ADMIN_DASHBOARD_ICON`` (default "grid") and
    ``WAGTAIL_DJANGO_ADMIN_DASHBOARD_ORDER`` (default 9990, just before the
    app items) place it.
    """
    from django.utils.translation import gettext_lazy

    label = getattr(settings, "WAGTAIL_DJANGO_ADMIN_DASHBOARD_LABEL", _MISSING)
    if label is _MISSING:
        label = gettext_lazy("Django Dashboard")
    return {
        "label": label,
        "icon_name": getattr(settings, "WAGTAIL_DJANGO_ADMIN_DASHBOARD_ICON", "grid"),
        "order": getattr(settings, "WAGTAIL_DJANGO_ADMIN_DASHBOARD_ORDER", 9990),
    }


def redirect_unframed():
    """Send top-level visits of Django admin pages to their Wagtail URL."""
    return getattr(settings, "WAGTAIL_DJANGO_ADMIN_REDIRECT_UNFRAMED", True)


def set_frame_ancestors_csp():
    """Add ``frame-ancestors 'self'`` to the CSP of Django admin responses."""
    return getattr(settings, "WAGTAIL_DJANGO_ADMIN_FRAME_ANCESTORS_CSP", True)


def admin_languages():
    return getattr(settings, "WAGTAIL_ADMIN_LANGUAGES", settings.LANGUAGES)


# Kept for backwards compatibility (read once at import, as before).
WAGTAIL_ADMIN_LANGUAGES = getattr(
    settings, "WAGTAIL_ADMIN_LANGUAGES", settings.LANGUAGES
)

# ---------------------------------------------------------------------------
# TabularPermissionsWidget (django-tabular-permissions compatible)
# ---------------------------------------------------------------------------

TABULAR_PERMISSIONS_CONFIG = {
    "template": "tabular_permissions/admin/tabular_permissions.html",
    "exclude": {
        "override": False,
        "apps": [],
        "models": [],
        "function": "wagtail_django_admin.helpers.dummy_permissions_exclude",
    },
    "auto_implement": True,
    "use_for_concrete": True,
    "custom_permission_translation": "wagtail_django_admin.helpers.custom_permissions_translator",
    "apps_customization_func": "wagtail_django_admin.helpers.apps_customization_func",
}
user_conf = getattr(settings, "TABULAR_PERMISSIONS_CONFIG", False)

if user_conf:
    # we update the exclude dict first
    TABULAR_PERMISSIONS_CONFIG["exclude"].update(user_conf.get("exclude", {}))
    user_conf["exclude"] = TABULAR_PERMISSIONS_CONFIG["exclude"]
    # update the rest if the configuration
    TABULAR_PERMISSIONS_CONFIG.update(user_conf)

AUTO_IMPLEMENT = TABULAR_PERMISSIONS_CONFIG["auto_implement"]
TEMPLATE = TABULAR_PERMISSIONS_CONFIG["template"]

_base_exclude_apps = ["sessions", "contenttypes", "admin"]
user_exclude = TABULAR_PERMISSIONS_CONFIG["exclude"]
if not user_exclude.get("override", False):
    EXCLUDE_APPS = _base_exclude_apps + user_exclude.get("apps", [])
else:
    EXCLUDE_APPS = user_exclude.get("apps", [])
EXCLUDE_APPS = [x.lower() for x in EXCLUDE_APPS]

EXCLUDE_MODELS = user_exclude.get("models", [])
EXCLUDE_MODELS = [x.lower() for x in EXCLUDE_MODELS]

model_exclude_func = user_exclude.get("function")
EXCLUDE_FUNCTION = import_string(model_exclude_func)

USE_FOR_CONCRETE = TABULAR_PERMISSIONS_CONFIG["use_for_concrete"]
TRANSLATION_FUNC = import_string(
    TABULAR_PERMISSIONS_CONFIG["custom_permission_translation"]
)

APPS_CUSTOMIZATION_FUNC = import_string(
    TABULAR_PERMISSIONS_CONFIG["apps_customization_func"]
)
