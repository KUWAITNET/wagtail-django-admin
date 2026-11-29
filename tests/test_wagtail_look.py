"""Django admin markup in the Wagtail look: labels, icons, popups."""

import datetime

import pytest
from django.template import Context, Template

from product.models import Category, Product

pytestmark = pytest.mark.django_db

IN_FRAME = {"HTTP_SEC_FETCH_DEST": "iframe", "HTTP_SEC_FETCH_MODE": "navigate"}


@pytest.fixture
def product():
    category = Category.objects.create(name="C", slug="c")
    return Product.objects.create(
        category=category, name="P", sku="S", price=1, released_on=datetime.date(2024, 1, 1)
    )


@pytest.mark.parametrize("language", ["en", "ar"])
def test_field_labels_have_no_suffix(admin_client, product, language):
    html = admin_client.get(
        f"/{language}/django-admin/product/product/{product.pk}/change/", **IN_FRAME
    ).content.decode()
    assert '<label class="required" for="id_name">' in html
    assert ":</label>" not in html.split('id="product_form"')[1].split("</form>")[0]
    assert ":</legend>" not in html


def test_split_datetime_and_action_labels(admin_client, product):
    change = admin_client.get(
        f"/en/django-admin/product/product/{product.pk}/change/", **IN_FRAME
    ).content.decode()
    assert ">Date</label>" in change and ">Time</label>" in change
    changelist = admin_client.get("/en/django-admin/product/product/", **IN_FRAME)
    assert "<label>Action <select" in changelist.content.decode()


@pytest.mark.parametrize(
    ("value", "expected"),
    [("Date:", "Date"), ("التاريخ:", "التاريخ"), ("Heure :", "Heure"), ("日付：", "日付"), ("x", "x")],
)
def test_strip_label_suffix(value, expected):
    template = Template("{% load wagtail_django_admin_tags %}{{ v|wda_strip_label_suffix }}")
    assert template.render(Context({"v": value})) == expected


def test_admin_pages_load_the_icon_script_and_sprite(admin_client):
    html = admin_client.get("/en/django-admin/product/product/", **IN_FRAME).content.decode()
    assert "wagtail_django_admin/js/admin-icons.js" in html
    assert "data-icon-url=" in html


def test_popup_response_bridges_to_the_dialog_host(admin_client):
    response = admin_client.post(
        "/en/django-admin/product/category/add/?_to_field=id&_popup=1",
        {
            "name": "N",
            "slug": "n",
            "description": "",
            "_popup": "1",
            "_to_field": "id",
            "product_set-TOTAL_FORMS": "0",
            "product_set-INITIAL_FORMS": "0",
        },
    )
    html = response.content.decode()
    assert response.status_code == 200
    assert "wagtailDjangoAdminPopups" in html
    assert html.index("wagtailDjangoAdminPopups") < html.index("popup_response.js")


def test_frame_page_has_the_dialog_close_label(admin_client):
    html = admin_client.get("/en/cms/django/product/product/").content.decode()
    assert 'data-close-label="Close"' in html
