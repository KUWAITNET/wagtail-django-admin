"""Older public helpers kept for projects: utils, models, widgets, tags."""

import datetime

import pytest
from django.contrib import admin
from django.contrib.auth.models import Permission
from django.template import Context, Template
from django.test import RequestFactory

from product.models import Category, Product
from wagtail_django_admin import helpers
from wagtail_django_admin.utils import (
    get_admin_site,
    get_admin_site_name,
    get_app_list,
    get_model_instance_label,
    get_model_queryset,
    get_possible_language_codes,
)
from wagtail_django_admin.widgets import TabularPermissionsWidget

pytestmark = pytest.mark.django_db


def request_for(user, path="/en/django-admin/"):
    request = RequestFactory().get(path)
    request.user = user
    return request


def test_get_app_list_with_and_without_request(admin_user, editor):
    everything = get_app_list({"request": None})
    product = next(app for app in everything if app["app_label"] == "product")
    assert [m["name"] for m in product["models"]] == [
        "Categories",
        "Products",
        "Suppliers",
        "Tags",
    ]
    for_editor = get_app_list({"request": request_for(editor)})
    assert [app["app_label"] for app in for_editor] == ["product"]
    assert for_editor[0]["models"][0]["perms"]["view"] is True


def test_all_allowed_url(admin_user, editor):
    assert "/en/django-admin/product/product/" in admin_user.all_allowed_url()
    # view-only: no add/change, so no changelist URL (as before)
    assert editor.all_allowed_url(request=request_for(editor)) == [
        "/en/django-admin/product/"
    ]


def test_admin_site_helpers(admin_user):
    request = request_for(admin_user, "/en/django-admin/product/")
    assert get_admin_site({"request": request}).name == admin.site.name
    assert get_admin_site_name({"request": request}) == "admin"
    assert get_admin_site({"request": request_for(admin_user, "/nowhere/")}) is admin.site


def test_get_model_queryset_applies_changelist_filters(admin_user):
    category = Category.objects.create(name="C", slug="c")
    for index, available in enumerate([True, False]):
        Product.objects.create(
            category=category,
            name=f"P{index}",
            sku=f"S{index}",
            price=1,
            available=available,
            released_on=datetime.date(2024, 1, 1),
        )
    request = request_for(admin_user, "/en/django-admin/product/product/?available__exact=1")
    queryset = get_model_queryset(admin.site, Product, request)
    assert [p.name for p in queryset] == ["P0"]
    assert get_model_queryset(admin.site, Permission, request) is None


def test_misc_helpers():
    assert get_possible_language_codes() == ["en"]
    assert get_model_instance_label(Category(name="X")) == "X"
    assert helpers.get_perm_name("product", "view") == "view_product"
    assert helpers.dummy_permissions_exclude(Product) is False
    assert str(helpers.custom_permissions_translator("x", "Can x", 1)) == "Can x"
    assert helpers.apps_customization_func({"a": 1}) == {"a": 1}


def test_tabular_permissions_widget_renders():
    widget = TabularPermissionsWidget("permissions", is_stacked=False)
    perm = Permission.objects.get(codename="view_product")
    html = widget.render("permissions", [perm.pk], {"id": "id_permissions"})
    assert 'class="tabular-permissions"' in html
    assert "Product" in html


@pytest.mark.parametrize(
    ("url", "lang", "expected"),
    [("/en/cms/x/", "ar", "/ar/cms/x/"), ("", "ar", ""), ("/cms/", "ar", "/cms/")],
)
def test_correct_i18n_filter(url, lang, expected):
    template = Template("{% load wagtail_admin_tags %}{{ url|correct_i18n:lang }}")
    assert template.render(Context({"url": url, "lang": lang})) == expected


def test_compat_tags():
    template = Template(
        "{% load wagtail_admin_tags %}{% slim_sidebar_enabled %}|{% show_select_all %}"
    )
    assert template.render(Context({})) == "True|False"
