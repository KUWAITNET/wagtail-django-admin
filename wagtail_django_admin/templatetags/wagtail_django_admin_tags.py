from django import template
from django.urls import reverse
from django.utils.html import json_script

from .. import settings as conf
from ..frame import admin_root, frame_root
from ..middleware import TOP_LEVEL_URL_NAMES

register = template.Library()


def _dashboard_title(context):
    request = context.get("request")
    match = getattr(request, "resolver_match", None)
    if match is None or match.url_name != "index":
        return ""
    if conf.admin_site().name not in match.namespaces:
        return ""
    return str(conf.dashboard_menu()["label"] or "")


@register.simple_tag(takes_context=True)
def wagtail_django_admin_dashboard_title(context):
    """The configured dashboard title on the admin index, else ""."""
    return _dashboard_title(context)


@register.simple_tag(takes_context=True)
def wagtail_django_admin_frame_config(context):
    """JSON config read by frame-child.js on Django admin pages."""
    request = context.get("request")
    user = getattr(request, "user", None)
    can_use_wagtail = bool(
        user is not None
        and user.is_authenticated
        and user.has_perm("wagtailadmin.access_admin")
    )
    match = getattr(request, "resolver_match", None)
    config = {
        "adminRoot": admin_root(),
        "frameRoot": frame_root(),
        "loginUrl": reverse("wagtailadmin_login"),
        "canUseWagtail": can_use_wagtail,
        "redirectUnframed": conf.redirect_unframed(),
        "stayTopLevel": bool(match and match.url_name in TOP_LEVEL_URL_NAMES),
        "title": _dashboard_title(context) or str(context.get("title") or ""),
    }
    return json_script(config, "wagtail-django-admin-config")


# ---------------------------------------------------------------------------
# Result list of the date-filter index view, rendered with this library's own
# templates so other modeladmin pages of the project are not affected.
# ---------------------------------------------------------------------------


def _modeladmin_tags():
    from wagtail_modeladmin.templatetags import modeladmin_tags

    return modeladmin_tags


@register.inclusion_tag(
    "wagtail_django_admin/modeladmin/includes/result_list.html", takes_context=True
)
def wda_result_list(context):
    return _modeladmin_tags().result_list(context)


@register.inclusion_tag(
    "wagtail_django_admin/modeladmin/includes/result_row.html", takes_context=True
)
def wda_result_row_display(context, index):
    return _modeladmin_tags().result_row_display(context, index)


@register.inclusion_tag(
    "wagtail_django_admin/modeladmin/includes/result_row_value.html",
    takes_context=True,
)
def wda_result_row_value_display(context, index):
    return _modeladmin_tags().result_row_value_display(context, index)


@register.inclusion_tag(
    "wagtail_django_admin/modeladmin/includes/search_form.html", takes_context=True
)
def wda_search_form(context):
    return _modeladmin_tags().search_form(context)
