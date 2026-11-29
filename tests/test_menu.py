"""Wagtail sidebar items for the Django admin (WAGTAIL_ADMIN_CUSTOM_MENU)."""

import json

import pytest
from django.test import RequestFactory, override_settings
from django.utils import translation

from wagtail_django_admin.menu import DEFAULT_ICON, DEFAULT_ORDER, get_menu_items

pytestmark = pytest.mark.django_db


def menu_for(user, path="/en/cms/"):
    request = RequestFactory().get(path)
    request.user = user
    return get_menu_items(request)


def labels(items):
    """App submenus as {app label: [model labels]} (the dashboard item aside)."""
    return {
        str(item.label): [str(child.label) for child in item.menu.registered_menu_items]
        for item in items
        if hasattr(item, "menu")
    }


@override_settings()
def test_no_setting_shows_every_registered_app(admin_user):
    from django.conf import settings

    del settings.WAGTAIL_ADMIN_CUSTOM_MENU
    menu = labels(menu_for(admin_user))
    # Every app with a Django ModelAdmin, Wagtail's own included.
    assert {"Authentication and Authorization", "Product", "Taggit"} <= set(menu)
    assert menu["Product"] == ["Categories", "Products", "Suppliers", "Tags"]


def test_dict_form_orders_and_icons(admin_user):
    items = menu_for(admin_user)
    product = next(item for item in items if item.name == "django-admin-product")
    assert product.order == 200
    assert product.icon_name == "list-ul"
    children = product.menu.registered_menu_items
    assert [str(c.label) for c in children] == ["Products", "Categories", "Suppliers", "Tags"]
    assert children[0].icon_name == "doc-full"
    assert children[0].url == "/en/cms/django/product/product/"


def test_list_form_matches_model_and_object_names(admin_user):
    items = menu_for(admin_user)
    auth = next(item for item in items if item.name == "django-admin-auth")
    assert auth.order == DEFAULT_ORDER
    assert auth.icon_name == DEFAULT_ICON
    assert [str(c.label) for c in auth.menu.registered_menu_items] == ["Groups", "Users"]


@override_settings(WAGTAIL_ADMIN_CUSTOM_MENU={"product": [], "auth": ["user"]})
def test_empty_list_means_all_models_and_unlisted_apps_are_hidden(admin_user):
    menu = labels(menu_for(admin_user))
    assert menu == {
        "Authentication and Authorization": ["Users"],
        "Product": ["Categories", "Products", "Suppliers", "Tags"],
    }


@override_settings(WAGTAIL_ADMIN_CUSTOM_MENU={"product": {"order": 5}})
def test_dict_without_models_shows_every_model(admin_user):
    assert labels(menu_for(admin_user)) == {
        "Product": ["Categories", "Products", "Suppliers", "Tags"]
    }


def test_only_permitted_models_are_listed(editor):
    assert labels(menu_for(editor)) == {"Product": ["Products"]}


def test_urls_and_labels_follow_the_language(admin_user):
    with translation.override("ar"):
        items = menu_for(admin_user, "/ar/cms/")
    product = next(item for item in items if item.name == "django-admin-product")
    assert product.menu.registered_menu_items[0].url == "/ar/cms/django/product/product/"


def test_sidebar_contains_the_items(admin_client):
    response = admin_client.get("/en/cms/")
    assert response.status_code == 200
    props = response.content.decode()
    start = props.index('id="wagtail-sidebar-props"')
    data = props[props.index(">", start) + 1 : props.index("</script>", start)]
    assert "/en/cms/django/product/product/" in json.dumps(json.loads(data))
    assert "switch-lang" in data


def test_dashboard_item_comes_first(admin_user):
    item = menu_for(admin_user)[0]
    assert item.name == "django-admin-dashboard"
    assert str(item.label) == "Django Dashboard"
    assert item.url == "/en/cms/django/"
    assert item.icon_name == "grid"
    assert item.order == 9990


@override_settings(
    WAGTAIL_DJANGO_ADMIN_DASHBOARD_LABEL="Back office",
    WAGTAIL_DJANGO_ADMIN_DASHBOARD_ICON="cogs",
    WAGTAIL_DJANGO_ADMIN_DASHBOARD_ORDER=50,
)
def test_dashboard_item_is_configurable(admin_client, admin_user):
    item = menu_for(admin_user)[0]
    assert (str(item.label), item.icon_name, item.order) == ("Back office", "cogs", 50)
    # the label is also the dashboard's title, inside the frame and around it
    frame = admin_client.get("/en/cms/django/")
    assert frame.context["title"] == "Back office"
    page = admin_client.get("/en/django-admin/", HTTP_SEC_FETCH_DEST="iframe")
    html = page.content.decode()
    assert "<h1>Back office</h1>" in html
    assert '"title": "Back office"' in html


@override_settings(WAGTAIL_DJANGO_ADMIN_DASHBOARD_LABEL=None)
def test_dashboard_item_can_be_hidden(admin_client, admin_user):
    assert all(item.name != "django-admin-dashboard" for item in menu_for(admin_user))
    html = admin_client.get("/en/django-admin/", HTTP_SEC_FETCH_DEST="iframe").content
    assert b"<h1>Site administration</h1>" in html


def test_dashboard_item_needs_admin_site_access(django_user_model):
    user = django_user_model.objects.create_user("plain", password="x")
    assert menu_for(user) == []


def test_dashboard_label_is_translated(admin_user):
    with translation.override("ar"):
        item = menu_for(admin_user, "/ar/cms/")[0]
        assert str(item.label) == "لوحة تحكم Django"
