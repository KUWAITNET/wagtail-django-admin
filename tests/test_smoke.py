"""Logged-in GET crawl over every URL without path parameters, plus checks."""

import re

import pytest
from django.core.checks import run_checks
from django.test import override_settings
from django.urls import URLResolver, get_resolver

pytestmark = pytest.mark.django_db

SKIP = re.compile(r"logout|failwhale|switch-lang")


def iter_patterns(resolver, prefix=""):
    for pattern in resolver.url_patterns:
        route = prefix + str(pattern.pattern)
        if isinstance(pattern, URLResolver):
            yield from iter_patterns(pattern, route)
        else:
            yield route


def static_urls():
    urls = set()
    for route in iter_patterns(get_resolver()):
        route = route.replace("en/", "", 1) if route.startswith("en/") else route
        if re.search(r"[<(\[]", route.replace("^django/(?P<path>.*)$", "django/")):
            continue
        url = "/en/" + route.lstrip("^").replace("$", "").replace("\\", "")
        url = url.replace("^django/(?P<path>.*)", "django/")
        if not SKIP.search(url):
            urls.add(url.replace("/en/wagtail-django-admin/", "/wagtail-django-admin/"))
    return sorted(urls)


def test_static_urls_do_not_error(client, admin_user):
    client.force_login(admin_user)
    client.raise_request_exception = False
    urls = static_urls()
    assert len(urls) > 50, "URL discovery looks broken"
    errors = {}
    for url in urls:
        status = client.get(url).status_code
        if status >= 500:
            errors[url] = status
    assert errors == {}


def test_no_system_check_warnings():
    assert [m for m in run_checks() if m.id and m.id.startswith("wagtail_django_admin")] == []


def test_warning_without_frame_middleware():
    from django.conf import settings

    middleware = [m for m in settings.MIDDLEWARE if "FrameMiddleware" not in m]
    with override_settings(MIDDLEWARE=middleware):
        ids = [m.id for m in run_checks()]
    assert "wagtail_django_admin.W001" in ids
