"""Language switch, language middleware and URL language helpers."""

import pytest
from django.test import override_settings
from wagtail.users.models import UserProfile

from wagtail_django_admin.utils import replace_language_prefix, url_no_i18n

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("/en/cms/x/", "/ar/cms/x/"),
        ("/ar/cms/", "/ar/cms/"),
        ("/cms/x/", "/cms/x/"),
        ("/de/cms/", "/de/cms/"),  # not a configured language
        ("/", "/"),
    ],
)
def test_replace_language_prefix(url, expected):
    assert replace_language_prefix(url, "ar") == expected


def test_url_no_i18n():
    assert url_no_i18n("/ar/cms/x/") == "/cms/x/"
    assert url_no_i18n("/cms/x/") == "/cms/x/"
    assert url_no_i18n("/") == "/"


def test_switch_uses_next_and_stores_the_language(admin_client, admin_user):
    response = admin_client.get(
        "/en/cms/switch-lang/?lang=ar&next=/en/cms/django/product/product/%3Fq%3Da"
    )
    assert response.status_code == 302
    assert response["Location"] == "/ar/cms/django/product/product/?q=a"
    assert response.cookies["django_language"].value == "ar"
    assert UserProfile.get_for_user(admin_user).preferred_language == "ar"


def test_switch_defaults_to_the_other_language_and_the_referer(admin_client):
    response = admin_client.get(
        "/en/cms/switch-lang/", HTTP_REFERER="http://testserver/en/cms/pages/"
    )
    assert response["Location"] == "/ar/cms/pages/"


def test_switch_ignores_other_hosts(admin_client):
    response = admin_client.get("/en/cms/switch-lang/?next=https://evil.example/x")
    assert response["Location"] == "/ar/cms/"


def test_language_middleware_remembers_the_prefix_language(admin_client, admin_user):
    admin_client.get("/ar/cms/")
    assert UserProfile.get_for_user(admin_user).preferred_language == "ar"


@override_settings(WAGTAIL_ADMIN_LANGUAGES=[("en", "English")])
def test_switch_menu_item_hidden_with_one_language(admin_client):
    assert "switch-lang" not in admin_client.get("/en/cms/").content.decode()


def test_current_request_is_cleared_after_the_response(admin_client):
    from wagtail_django_admin.middleware import WagtailDjangoAdminLanguageMiddleware

    admin_client.get("/en/cms/")
    assert WagtailDjangoAdminLanguageMiddleware.get_current_request() is None


def test_unknown_urls_do_not_crash_the_middleware(admin_client):
    assert admin_client.get("/en/no-such-page/").status_code == 404
