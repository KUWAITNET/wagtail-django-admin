"""Mapping between Django admin URLs and their Wagtail-side (framed) URLs.

Every Django admin page ``<admin root><path>?<query>`` has a Wagtail URL
``<wagtail admin>/django/<path>?<query>`` that renders the Wagtail layout
with the Django admin page in an iframe. Both roots are reversed in the
active language, so language prefixes (``/ar/``) are kept.
"""

from django.urls import reverse

from . import settings as conf

FRAME_URL_NAME = "wagtail_django_admin_frame"


def admin_root():
    """URL path of the Django admin index, e.g. ``/en/django-admin/``."""
    return reverse(f"{conf.admin_site().name}:index")


def frame_root():
    """URL path of the framed admin index, e.g. ``/en/cms/django/``."""
    return reverse(FRAME_URL_NAME, kwargs={"path": ""})


def is_safe_relative_path(path):
    """True if ``path`` stays below the admin root once a browser resolves it."""
    if path.startswith("/") or "\\" in path or "//" in path:
        return False
    return not any(segment in {".", ".."} for segment in path.split("/"))


def to_frame_url(url):
    """Wagtail URL for a Django admin URL (path, optionally with a query).

    URLs outside the admin root are returned unchanged.
    """
    root = admin_root()
    if not url.startswith(root):
        return url
    return frame_root() + url[len(root) :]


def to_admin_url(relative_path, query_string=""):
    """Django admin URL for a path relative to the admin root.

    Callers must check ``is_safe_relative_path(relative_path)`` first.
    """
    url = admin_root() + relative_path
    if query_string:
        url = f"{url}?{query_string}"
    return url
