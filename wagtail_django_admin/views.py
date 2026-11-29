from urllib.parse import urlsplit

from django.conf import settings
from django.http import Http404, HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import Resolver404, get_script_prefix, resolve, reverse
from django.utils import translation
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.text import capfirst
from django.utils.translation import gettext as _
from wagtail.users.models import UserProfile

from . import settings as conf
from .frame import (
    admin_root,
    frame_root,
    is_safe_relative_path,
    to_admin_url,
    to_frame_url,
)
from .utils import replace_language_prefix


def _resolve_admin_url(url):
    """Resolver match for a Django admin URL path, or ``None``."""
    prefix = get_script_prefix()
    path = "/" + url[len(prefix) :] if url.startswith(prefix) else url
    try:
        match = resolve(path)
    except Resolver404:
        return None
    if conf.admin_site().name not in match.namespaces:
        return None
    return match


def initial_page_info(admin_url):
    """Title, breadcrumbs and icon shown before the framed page loads.

    The framed page sends its own title and breadcrumbs once it has loaded;
    this only avoids an empty header on the first paint.
    """
    match = _resolve_admin_url(admin_url.split("?", 1)[0])
    if match is None:
        return {"title": _("Administration"), "breadcrumbs": []}
    dashboard_label = conf.dashboard_menu()["label"]
    if match.url_name == "index" and dashboard_label:
        return {"title": str(dashboard_label), "breadcrumbs": []}
    model_admin = getattr(match.func, "model_admin", None)
    app_label = match.kwargs.get("app_label")
    if model_admin is not None:
        app_label = model_admin.opts.app_label
    breadcrumbs = []
    title = _("Administration")
    if app_label:
        from django.apps import apps

        app_name = capfirst(apps.get_app_config(app_label).verbose_name)
        app_url = reverse(
            f"{conf.admin_site().name}:app_list", kwargs={"app_label": app_label}
        )
        breadcrumbs.append({"url": to_frame_url(app_url), "label": app_name})
        title = app_name
    if model_admin is not None:
        title = capfirst(model_admin.opts.verbose_name_plural)
        if match.url_name.endswith("_changelist"):
            breadcrumbs.append({"url": None, "label": title})
        else:
            info = (conf.admin_site().name, app_label, model_admin.opts.model_name)
            changelist = reverse("%s:%s_%s_changelist" % info)
            breadcrumbs.append({"url": to_frame_url(changelist), "label": title})
    elif breadcrumbs:
        breadcrumbs[-1]["url"] = None
    return {"title": title, "breadcrumbs": breadcrumbs}


def frame_view(request, path=""):
    """Wagtail page showing the Django admin page ``path`` in an iframe."""
    if path and not is_safe_relative_path(path):
        raise Http404
    iframe_src = to_admin_url(path, request.META.get("QUERY_STRING", ""))
    info = initial_page_info(iframe_src)
    return TemplateResponse(
        request,
        "wagtail_django_admin/frame.html",
        {
            "title": info["title"],
            "breadcrumbs_items": info["breadcrumbs"],
            "breadcrumb_template_items": [
                {"url": "#", "label": "link"},
                {"url": None, "label": "current"},
            ],
            "iframe_src": iframe_src,
            "admin_root": admin_root(),
            "frame_root": frame_root(),
            "login_url": reverse("wagtailadmin_login"),
        },
    )


def _other_language(current):
    codes = [code for code, _name in conf.admin_languages()]
    others = [code for code in codes if code != current]
    return others[0] if others else current


def lang_switcher_view(request):
    """Switch the admin language and go back to the page the user was on.

    The page comes from ``?next=`` (the sidebar link sets it), else from the
    Referer header; the target language from ``?lang=``, else the first
    other language in ``WAGTAIL_ADMIN_LANGUAGES``.
    """
    codes = {code for code, _name in conf.admin_languages()}
    lang = request.GET.get("lang")
    if lang not in codes:
        lang = _other_language(translation.get_language())

    url = request.GET.get("next") or request.headers.get("referer") or ""
    if not url_has_allowed_host_and_scheme(
        url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        url = ""
    parts = urlsplit(url)  # a same-host absolute Referer: keep path and query
    url = parts.path + (f"?{parts.query}" if parts.query else "")
    if not url:
        url = reverse("wagtailadmin_home")

    user_profile = UserProfile.get_for_user(request.user)
    user_profile.preferred_language = lang
    user_profile.save(update_fields=["preferred_language"])
    translation.activate(lang)

    response = HttpResponseRedirect(replace_language_prefix(url, lang))
    response.set_cookie(
        settings.LANGUAGE_COOKIE_NAME,
        lang,
        max_age=settings.LANGUAGE_COOKIE_AGE,
        path=settings.LANGUAGE_COOKIE_PATH,
        domain=settings.LANGUAGE_COOKIE_DOMAIN,
        secure=settings.LANGUAGE_COOKIE_SECURE,
        httponly=settings.LANGUAGE_COOKIE_HTTPONLY,
        samesite=settings.LANGUAGE_COOKIE_SAMESITE,
    )
    return response
