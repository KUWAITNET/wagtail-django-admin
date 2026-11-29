"""Wagtail sidebar items for the Django admin apps and models.

The items are built for each request (``construct_main_menu`` hook), so
labels follow the user's language, URLs carry the current language prefix
and only models the user has permission for are listed.

``WAGTAIL_ADMIN_CUSTOM_MENU`` selects and orders them::

    # absent: every app and model registered with the admin site
    WAGTAIL_ADMIN_CUSTOM_MENU = {
        "auth": ["user", "Group"],  # these models (model_name or object_name)
        "dbmail": [],  # every model of the app
        "product": {  # with order / icon for the app and per model
            "order": 200,
            "icon_name": "list-ul",
            "models": {
                "product": {"order": 1, "icon_name": "doc-full"},
                "category": {},
            },
        },
    }

Apps not listed in the setting are not shown.
"""

import copy

from django.apps import apps
from django.urls import NoReverseMatch, reverse
from django.utils.text import capfirst
from wagtail.admin.menu import Menu, MenuItem, SubmenuMenuItem

from . import settings as conf
from .frame import frame_root, to_frame_url
from .utils import replace_language_prefix

DEFAULT_ORDER = 10000
DEFAULT_ICON = "folder-inverse"


class DjangoAdminMenuItem(MenuItem):
    """A Django admin model in the Wagtail sidebar."""


class DjangoAdminAppMenuItem(SubmenuMenuItem):
    """A Django admin app (submenu of its models) in the Wagtail sidebar."""


def _find(spec, model):
    """Return ``(found, value)`` for ``model`` in a list or dict ``spec``.

    Models are matched by ``model_name`` ("category") or ``object_name``
    ("Category"), ignoring case.
    """
    names = {model._meta.model_name, model._meta.object_name.lower()}
    for key in spec:
        if str(key).lower() in names:
            return True, spec[key] if isinstance(spec, dict) else None
    return False, None


def app_options(config, app_label):
    """``(app_options, models_spec)`` for an app, or ``None`` if hidden."""
    if config is None:
        return {}, None
    if not isinstance(config, dict) or app_label not in config:
        return None
    value = config[app_label]
    if isinstance(value, dict):
        return value, value.get("models")
    return {}, value


def model_options(models_spec, model):
    """Options dict for a model, or ``None`` if the model is hidden.

    An empty or missing model list means every model of the app.
    """
    if not models_spec:
        return {}
    found, value = _find(models_spec, model)
    if not found:
        return None
    return value if isinstance(value, dict) else {}


def _model_url(site, model, perms):
    info = (site.name, model._meta.app_label, model._meta.model_name)
    names = []
    if perms.get("view") or perms.get("change"):
        names.append("%s:%s_%s_changelist" % info)
    if perms.get("add"):
        names.append("%s:%s_%s_add" % info)
    for name in names:
        try:
            return reverse(name, current_app=site.name)
        except NoReverseMatch:
            continue
    return None


def get_dashboard_menu_item(request):
    """The "Django Dashboard" item (the Django admin index), or ``None``."""
    options = conf.dashboard_menu()
    if not options["label"] or not conf.admin_site().has_permission(request):
        return None
    return DjangoAdminMenuItem(
        options["label"],
        frame_root(),
        name="django-admin-dashboard",
        icon_name=options["icon_name"],
        order=options["order"],
    )


def get_menu_items(request):
    """The dashboard item and one submenu per app, for the current user."""
    site = conf.admin_site()
    config = conf.custom_menu()
    app_entries = {}

    for model, model_admin in site._registry.items():
        app_label = model._meta.app_label
        options = app_options(config, app_label)
        if options is None:
            continue
        app_opts, models_spec = options
        opts = model_options(models_spec, model)
        if opts is None:
            continue
        if not model_admin.has_module_permission(request):
            continue
        perms = model_admin.get_model_perms(request)
        if not any(perms.values()):
            continue
        url = _model_url(site, model, perms)
        if url is None:
            continue
        entry = app_entries.setdefault(app_label, {"options": app_opts, "models": []})
        entry["models"].append(
            DjangoAdminMenuItem(
                capfirst(model._meta.verbose_name_plural),
                to_frame_url(url),
                name=f"django-admin-{app_label}-{model._meta.model_name}",
                icon_name=opts.get("icon_name", DEFAULT_ICON),
                order=opts.get("order", DEFAULT_ORDER),
            )
        )

    items = []
    for app_label, entry in app_entries.items():
        entry["models"].sort(key=lambda item: (item.order, str(item.label).lower()))
        options = entry["options"]
        items.append(
            DjangoAdminAppMenuItem(
                capfirst(apps.get_app_config(app_label).verbose_name),
                Menu(items=entry["models"]),
                name=f"django-admin-{app_label}",
                icon_name=options.get("icon_name", DEFAULT_ICON),
                order=options.get("order", DEFAULT_ORDER),
            )
        )
    items.sort(key=lambda item: (item.order, str(item.label).lower()))
    dashboard = get_dashboard_menu_item(request)
    if dashboard is not None:
        items.insert(0, dashboard)
    return items


def localize_menu_items(menu_items, language):
    """Give every sidebar URL the current language prefix, in place.

    Some menu items (e.g. wagtail_modeladmin's) reverse their URL once and
    keep it for the whole process, so they point to the language of the
    first request. Items whose URL needs another prefix are replaced by
    copies; the shared registered instances are never modified.
    """
    for index, item in enumerate(menu_items):
        if isinstance(item, SubmenuMenuItem):
            children = list(item.menu.registered_menu_items)
            before = [child.url for child in children]
            localize_menu_items(children, language)
            if [child.url for child in children] != before:
                item = copy.copy(item)
                item.menu = Menu(
                    items=children, construct_hook_name=item.menu.construct_hook_name
                )
                menu_items[index] = item
        elif isinstance(item.url, str):
            url = replace_language_prefix(item.url, language)
            if url != item.url:
                item = copy.copy(item)
                item.url = url
                menu_items[index] = item
