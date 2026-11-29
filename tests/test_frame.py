"""Framed Django admin pages: the Wagtail-side view and the middleware."""

import pytest
from django.test import override_settings

from wagtail_django_admin.frame import (
    admin_root,
    frame_root,
    is_safe_relative_path,
    to_admin_url,
    to_frame_url,
)

pytestmark = pytest.mark.django_db

TOP_LEVEL = {"HTTP_SEC_FETCH_DEST": "document", "HTTP_SEC_FETCH_MODE": "navigate"}
IN_FRAME = {"HTTP_SEC_FETCH_DEST": "iframe", "HTTP_SEC_FETCH_MODE": "navigate"}


def test_url_mapping():
    assert admin_root() == "/en/django-admin/"
    assert frame_root() == "/en/cms/django/"
    assert to_frame_url("/en/django-admin/product/product/?q=a") == (
        "/en/cms/django/product/product/?q=a"
    )
    assert to_frame_url("/elsewhere/") == "/elsewhere/"
    assert to_admin_url("product/", "a=1") == "/en/django-admin/product/?a=1"


@pytest.mark.parametrize(
    ("path", "safe"),
    [
        ("product/product/", True),
        ("", True),
        ("../secret/", False),
        ("product/../../x", False),
        ("/abs", False),
        ("a//b", False),
        ("a\\b", False),
    ],
)
def test_safe_relative_paths(path, safe):
    assert is_safe_relative_path(path) is safe


def test_frame_view_renders_iframe_with_query(admin_client):
    response = admin_client.get("/en/cms/django/product/product/?available__exact=1&p=2")
    assert response.status_code == 200
    html = response.content.decode()
    assert 'src="/en/django-admin/product/product/?available__exact=1&amp;p=2"' in html
    assert "frame-parent.js" in html
    assert response.context["title"] == "Products"
    assert [b["label"] for b in response.context["breadcrumbs_items"]] == [
        "Product",
        "Products",
    ]


def test_frame_view_breadcrumbs_for_a_change_form(admin_client):
    from product.models import Category

    category = Category.objects.create(name="Phones", slug="phones")
    response = admin_client.get(f"/en/cms/django/product/category/{category.pk}/change/")
    crumbs = response.context["breadcrumbs_items"]
    assert crumbs[-1] == {"url": "/en/cms/django/product/category/", "label": "Categories"}


def test_frame_view_rejects_paths_outside_the_admin(admin_client):
    assert admin_client.get("/en/cms/django/..%2F..%2Fsecret/").status_code == 404


def test_frame_view_requires_wagtail_login(client):
    response = client.get("/en/cms/django/product/product/")
    assert response.status_code == 302
    assert "/cms/login/" in response["Location"]


def test_admin_pages_may_be_framed_by_the_same_origin_only(admin_client):
    response = admin_client.get("/en/django-admin/product/product/", **IN_FRAME)
    assert response.status_code == 200
    assert response["X-Frame-Options"] == "SAMEORIGIN"
    assert response["Content-Security-Policy"] == "frame-ancestors 'self'"
    assert "Sec-Fetch-Dest" in response["Vary"]


def test_wagtail_pages_keep_their_framing_policy(admin_client):
    assert admin_client.get("/en/cms/")["X-Frame-Options"] == "DENY"


def test_existing_csp_gets_frame_ancestors(admin_client):
    from django.http import HttpResponse

    from wagtail_django_admin.middleware import WagtailDjangoAdminFrameMiddleware

    response = HttpResponse()
    response["Content-Security-Policy"] = "default-src 'self'"
    WagtailDjangoAdminFrameMiddleware._allow_same_origin_frame_ancestors(response)
    assert response["Content-Security-Policy"] == (
        "default-src 'self'; frame-ancestors 'self'"
    )


@override_settings(SECURE_CSP={"default-src": ["'self'"]})
def test_django_csp_config_is_extended(admin_client):
    from django.http import HttpResponse

    from wagtail_django_admin.middleware import WagtailDjangoAdminFrameMiddleware

    response = HttpResponse()
    WagtailDjangoAdminFrameMiddleware._allow_same_origin_frame_ancestors(response)
    assert response._csp_config == {
        "frame-ancestors": ["'self'"],
        "default-src": ["'self'"],
    }


@override_settings(WAGTAIL_DJANGO_ADMIN_FRAME_ANCESTORS_CSP=False)
def test_csp_can_be_left_alone(admin_client):
    response = admin_client.get("/en/django-admin/", **IN_FRAME)
    assert "Content-Security-Policy" not in response


def test_top_level_visit_is_redirected_into_wagtail(admin_client):
    response = admin_client.get("/en/django-admin/product/product/?q=x", **TOP_LEVEL)
    assert response.status_code == 302
    assert response["Location"] == "/en/cms/django/product/product/?q=x"


@pytest.mark.parametrize(
    ("url", "headers"),
    [
        ("/en/django-admin/product/product/", IN_FRAME),
        ("/en/django-admin/product/product/", {}),  # no Fetch Metadata
        ("/en/django-admin/product/supplier/?_popup=1", TOP_LEVEL),
        ("/en/django-admin/product/supplier/?_to_field=id", TOP_LEVEL),
        ("/en/django-admin/password_change/", TOP_LEVEL),
        ("/en/django-admin/jsi18n/", TOP_LEVEL),
    ],
)
def test_no_redirect(admin_client, url, headers):
    assert admin_client.get(url, **headers).status_code == 200


def test_no_redirect_for_staff_without_wagtail_access(client, django_user_model):
    from django.contrib.auth.models import Permission

    user = django_user_model.objects.create_user("staff", password="x", is_staff=True)
    user.user_permissions.add(Permission.objects.get(codename="view_product"))
    client.force_login(user)
    response = client.get("/en/django-admin/product/product/", **TOP_LEVEL)
    assert response.status_code == 200


@override_settings(WAGTAIL_DJANGO_ADMIN_REDIRECT_UNFRAMED=False)
def test_redirect_can_be_disabled(admin_client):
    response = admin_client.get("/en/django-admin/product/product/", **TOP_LEVEL)
    assert response.status_code == 200


def test_anonymous_top_level_visit_gets_the_admin_login(client):
    response = client.get("/en/django-admin/product/product/", **TOP_LEVEL)
    assert response.status_code == 302
    assert "/django-admin/login/" in response["Location"]


def test_admin_page_config_for_frame_child(admin_client):
    response = admin_client.get("/en/django-admin/product/product/", **IN_FRAME)
    html = response.content.decode()
    assert 'id="wagtail-django-admin-config"' in html
    assert '"frameRoot": "/en/cms/django/"' in html
    assert '"canUseWagtail": true' in html
    assert "frame-child.js" in html
    assert "admin_skin.css" in html
    assert "dark_mode.css" not in html  # Wagtail's theme replaces Django's


def test_wagtail_pages_get_the_listing_layout_stylesheet(admin_client):
    for url in ("/en/cms/users/", "/en/cms/pages/", "/en/cms/orders/order/"):
        assert "wagtail_django_admin/css/wagtail_admin.css" in admin_client.get(url).content.decode()
