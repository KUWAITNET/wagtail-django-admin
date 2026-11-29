"""Template tags used by the modeladmin date-filter templates.

Kept under this library name so project templates that ``{% load
wagtail_admin_tags %}`` keep working.
"""

from django import template
from django.conf import settings

from ..utils import replace_language_prefix

register = template.Library()


@register.inclusion_tag(
    "modeladmin/wagtail_actions.html", takes_context=True, name="wagtail_admin_actions"
)
def admin_actions(context):
    """Django-admin-style action bar for ``ActionDateFilterAdminMixin``.

    Tracks how many times the action bar was rendered on the page, so the
    submit button knows which form index to send.
    """
    context["action_index"] = context.get("action_index", -1) + 1
    return context


@register.filter
def correct_i18n(url, lang_code):
    """``url`` with its language prefix switched to ``lang_code``."""
    if not settings.USE_I18N or not url:
        return url
    return replace_language_prefix(str(url), lang_code)


@register.simple_tag()
def slim_sidebar_enabled():
    return True


@register.simple_tag(takes_context=True)
def show_select_all(context):
    """Whether the result list shows row checkboxes (actions enabled)."""
    from ..modeladmin import DateFilterIndexViewMixin

    view = context.get("view")
    if isinstance(view, DateFilterIndexViewMixin):
        return True
    template_name = getattr(context, "template_name", None)
    return template_name == "modeladmin/admin/index_date_filter.html"
