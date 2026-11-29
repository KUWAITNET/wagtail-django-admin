"""Every Django admin page renders in the Wagtail skin, in both languages,
and the admin's own behaviour (actions, saving, validation) is unchanged."""

import datetime

import pytest
from django.contrib import admin
from django.urls import reverse

from product.models import Category, Product, Supplier, Tag

pytestmark = pytest.mark.django_db

IN_FRAME = {"HTTP_SEC_FETCH_DEST": "iframe", "HTTP_SEC_FETCH_MODE": "navigate"}


@pytest.fixture
def data():
    category = Category.objects.create(name="Phones", slug="phones")
    supplier = Supplier.objects.create(name="شركة", country="kw")
    tag = Tag.objects.create(name="sale")
    product = Product.objects.create(
        category=category,
        supplier=supplier,
        name="Phone <b>X</b>",
        sku="P-1",
        price=10,
        released_on=datetime.date(2024, 5, 1),
    )
    product.tags.add(tag)
    return {"category": category, "supplier": supplier, "tag": tag, "product": product}


def admin_urls(data):
    yield reverse("admin:index")
    for model in admin.site._registry:
        opts = model._meta
        info = (opts.app_label, opts.model_name)
        yield reverse("admin:app_list", args=[opts.app_label])
        yield reverse("admin:%s_%s_changelist" % info)
        yield reverse("admin:%s_%s_add" % info)
        instance = model.objects.first()
        if instance is not None:
            for view in ("change", "history", "delete"):
                yield reverse("admin:%s_%s_%s" % (*info, view), args=[instance.pk])


@pytest.mark.parametrize("language", ["en", "ar"])
def test_every_admin_page_renders(admin_client, admin_user, data, language):
    from django.utils import translation

    with translation.override(language):
        urls = sorted(set(admin_urls(data)))
    assert len(urls) > 20
    for url in urls:
        response = admin_client.get(url, **IN_FRAME)
        assert response.status_code == 200, url
        html = response.content.decode()
        assert "admin_skin.css" in html, url
        if language == "ar":
            assert 'dir="rtl"' in html, url


def test_changelist_with_filters_search_and_paging(admin_client, data):
    url = "/en/django-admin/product/product/"
    query = "?available__exact=1&category__id__exact={}&q=Phone&o=2&released_on__year=2024"
    response = admin_client.get(url + query.format(data["category"].pk), **IN_FRAME)
    assert response.status_code == 200
    assert response.context["cl"].result_count == 1


def test_user_data_is_escaped(admin_client, data):
    response = admin_client.get("/en/django-admin/product/product/", **IN_FRAME)
    html = response.content.decode()
    assert "Phone &lt;b&gt;X&lt;/b&gt;" in html
    assert "Phone <b>X</b>" not in html


def test_export_action_still_downloads(admin_client, data):
    response = admin_client.post(
        "/en/django-admin/product/product/",
        {"action": "export_csv", "_selected_action": [data["product"].pk]},
    )
    assert response.status_code == 200
    assert response["Content-Disposition"] == 'attachment; filename="products.csv"'
    assert b"P-1" in response.content


def test_saving_shows_a_wagtail_style_message(admin_client, data):
    url = f"/en/django-admin/product/category/{data['category'].pk}/change/"
    response = admin_client.post(
        url,
        {
            "name": "Mobiles",
            "slug": "phones",
            "description": "",
            "product_set-TOTAL_FORMS": "0",
            "product_set-INITIAL_FORMS": "0",
            "product_set-MIN_NUM_FORMS": "0",
            "product_set-MAX_NUM_FORMS": "1000",
        },
        follow=True,
        **IN_FRAME,
    )
    assert response.status_code == 200
    data["category"].refresh_from_db()
    assert data["category"].name == "Mobiles"
    html = response.content.decode()
    assert '<div class="messages" role="status">' in html
    assert "icon-success" in html


def test_validation_errors_are_shown(admin_client):
    response = admin_client.post(
        "/en/django-admin/product/category/add/",
        {
            "name": "",
            "slug": "",
            "product_set-TOTAL_FORMS": "0",
            "product_set-INITIAL_FORMS": "0",
        },
        **IN_FRAME,
    )
    assert response.status_code == 200
    assert response.context["adminform"].form.errors


def test_permissions_are_enforced(client, editor, data):
    client.force_login(editor)
    assert client.get("/en/django-admin/product/product/", **IN_FRAME).status_code == 200
    assert client.get("/en/django-admin/product/category/", **IN_FRAME).status_code == 403
    product = data["product"]
    response = client.post(
        f"/en/django-admin/product/product/{product.pk}/change/", {"name": "hacked"}
    )
    assert response.status_code == 403


def test_popup_page_renders(admin_client, data):
    response = admin_client.get(
        "/en/django-admin/product/supplier/?_to_field=id&_popup=1", **IN_FRAME
    )
    assert response.status_code == 200
    assert "popup" in response.content.decode()


def test_login_page_renders(client):
    response = client.get("/en/django-admin/login/")
    assert response.status_code == 200
    assert "admin_skin.css" in response.content.decode()
