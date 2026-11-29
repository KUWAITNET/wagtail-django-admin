from urllib.parse import urlencode

from django.urls import path, re_path, reverse
from django.utils.html import format_html
from django.utils.translation import get_language
from wagtail import hooks
from wagtail.admin.menu import MenuItem
from wagtail.admin.staticfiles import versioned_static
from wagtail.admin.ui.sidebar import LinkMenuItem as LinkMenuItemComponent

from . import settings as conf
from .frame import FRAME_URL_NAME
from .menu import get_menu_items, localize_menu_items
from .modeladmin import (  # noqa: F401 - re-exported for backwards compatibility
    WagtailModelAdminTranslationMixin,
    custom_add_button,
    custom_get_action_url,
    get_index_url,
    install_language_urls,
)
from .views import frame_view, lang_switcher_view

install_language_urls()


@hooks.register("register_admin_urls")
def register_urls():
    return [
        re_path(r"^django/(?P<path>.*)$", frame_view, name=FRAME_URL_NAME),
        path("switch-lang/", lang_switcher_view, name="switch_lang"),
    ]


@hooks.register("construct_main_menu")
def add_django_admin_menu_items(request, menu_items):
    localize_menu_items(menu_items, get_language())
    menu_items.extend(get_menu_items(request))


class LanguageSwitchMenuItem(MenuItem):
    """Sidebar link that switches the admin to the other language."""

    def is_shown(self, request):
        return len(conf.admin_languages()) > 1

    def render_component(self, request):
        current = get_language()
        names = dict(conf.admin_languages())
        other = next((code for code in names if code != current), current)
        query = urlencode({"lang": other, "next": request.get_full_path()})
        return LinkMenuItemComponent(
            self.name,
            names.get(other, other),
            f"{reverse('switch_lang')}?{query}",
            icon_name=self.icon_name,
            classname=self.classname,
            attrs={"data-wagtail-django-admin-language": other, "lang": other},
        )


@hooks.register("register_admin_menu_item")
def register_language_switch_menu_item():
    return LanguageSwitchMenuItem(
        "", "", name="wagtail-django-admin-language", icon_name="globe", order=99999
    )


@hooks.register("insert_global_admin_css")
def global_admin_css():
    """Listing layout tweaks for Wagtail's own pages (pagination at the bottom)."""
    return format_html(
        '<link rel="stylesheet" href="{}">',
        versioned_static("wagtail_django_admin/css/wagtail_admin.css"),
    )
