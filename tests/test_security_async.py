"""Security and ASGI behaviour of the framed admin."""

import datetime

import pytest
from django.test import AsyncClient, Client

from product.models import Category, Product

pytestmark = pytest.mark.django_db

IN_FRAME = {"HTTP_SEC_FETCH_DEST": "iframe", "HTTP_SEC_FETCH_MODE": "navigate"}


def test_frame_url_query_and_path_are_escaped(admin_client):
    response = admin_client.get('/en/cms/django/product/product/?q="><script>alert(1)</script>')
    html = response.content.decode()
    assert response.status_code == 200
    assert "<script>alert(1)</script>" not in html
    response = admin_client.get("/en/cms/django/product/<script>x</script>/")
    assert "<script>x</script>" not in response.content.decode()


def test_object_names_are_escaped_in_framed_pages(admin_client):
    category = Category.objects.create(name="<img src=x onerror=alert(1)>", slug="x")
    Product.objects.create(
        category=category,
        name="<script>alert(2)</script>",
        sku="X",
        price=1,
        released_on=datetime.date(2024, 1, 1),
    )
    for url in (
        f"/en/django-admin/product/category/{category.pk}/change/",
        "/en/django-admin/product/product/",
    ):
        html = admin_client.get(url, **IN_FRAME).content.decode()
        assert "<script>alert(2)</script>" not in html
        assert "<img src=x onerror" not in html


def test_csrf_is_enforced_inside_the_frame(admin_user):
    client = Client(enforce_csrf_checks=True)
    client.force_login(admin_user)
    response = client.post("/en/django-admin/product/category/add/", {"name": "x"})
    assert response.status_code == 403


def test_xfo_is_sameorigin_even_with_an_explicit_deny_setting(admin_client, settings):
    settings.X_FRAME_OPTIONS = "DENY"
    response = admin_client.get("/en/django-admin/", **IN_FRAME)
    assert response["X-Frame-Options"] == "SAMEORIGIN"


def test_post_is_never_redirected(admin_client):
    response = admin_client.post(
        "/en/django-admin/product/category/add/",
        {},
        HTTP_SEC_FETCH_DEST="document",
        HTTP_SEC_FETCH_MODE="navigate",
    )
    assert response.status_code == 200  # form with errors, not a redirect


def test_frame_and_admin_pages_under_asgi(admin_user):
    from asgiref.sync import async_to_sync

    async_to_sync(_asgi_requests)(admin_user)


async def _asgi_requests(admin_user):
    from asgiref.sync import sync_to_async

    client = AsyncClient()
    await sync_to_async(client.force_login)(admin_user)
    frame = await client.get("/en/cms/django/product/product/?q=a")
    assert frame.status_code == 200
    assert b'src="/en/django-admin/product/product/?q=a"' in frame.content
    admin = await client.get(
        "/en/django-admin/product/product/",
        headers={"sec-fetch-dest": "iframe", "sec-fetch-mode": "navigate"},
    )
    assert admin.status_code == 200
    assert admin["X-Frame-Options"] == "SAMEORIGIN"
    redirect = await client.get(
        "/en/django-admin/product/product/",
        headers={"sec-fetch-dest": "document", "sec-fetch-mode": "navigate"},
    )
    assert redirect.status_code == 302
    assert redirect["Location"] == "/en/cms/django/product/product/"

    from wagtail_django_admin.middleware import WagtailDjangoAdminLanguageMiddleware

    assert WagtailDjangoAdminLanguageMiddleware.get_current_request() is None


def test_current_request_is_visible_during_the_request(rf, admin_user):
    from django.http import HttpResponse

    from wagtail_django_admin.middleware import WagtailDjangoAdminLanguageMiddleware

    seen = []

    def view(request):
        seen.append(WagtailDjangoAdminLanguageMiddleware.get_current_request())
        return HttpResponse()

    request = rf.get("/en/cms/")
    request.user = admin_user
    WagtailDjangoAdminLanguageMiddleware(view)(request)
    assert seen == [request]
    assert WagtailDjangoAdminLanguageMiddleware.get_current_request() is None


def test_modeladmin_pages_under_asgi(admin_user):
    from asgiref.sync import async_to_sync, sync_to_async

    async def requests():
        client = AsyncClient()
        await sync_to_async(client.force_login)(admin_user)
        for url in ("/en/cms/orders/order/", "/ar/cms/orders/order/create/", "/en/cms/"):
            response = await client.get(url)
            assert response.status_code == 200, url

    async_to_sync(requests)()
