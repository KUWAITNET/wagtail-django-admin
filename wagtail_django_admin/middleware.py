from contextvars import ContextVar

from django.conf import settings
from django.http import HttpResponseRedirect
from django.urls import Resolver404, resolve
from django.utils.cache import patch_vary_headers
from django.utils.deprecation import MiddlewareMixin
from django.utils.translation import activate
from wagtail.users.models import UserProfile

from . import settings as conf
from .frame import to_frame_url

_current_request = ContextVar("wagtail_django_admin_request", default=None)


class WagtailDjangoAdminLanguageMiddleware:
    """Use the URL's language in the Wagtail and Django admin areas.

    With a language prefix (``/ar/...``) the language is activated and
    stored as the user's Wagtail ``preferred_language``; without one, the
    default ``LANGUAGE_CODE`` is used.

    The current request is available to helpers through
    ``get_current_request()`` while the request is handled. This is a
    single-call middleware so that, under ASGI, the request is set and reset
    in the same context.
    """

    sync_capable = True
    async_capable = False

    def __init__(self, get_response):
        self.get_response = get_response

    @classmethod
    def get_current_request(cls):
        return _current_request.get()

    def __call__(self, request):
        token = _current_request.set(request)
        try:
            self.process_request(request)
            return self.get_response(request)
        finally:
            _current_request.reset(token)

    def process_request(self, request):
        try:
            resolver_match = resolve(request.path_info)
        except Resolver404:
            return
        view_name = resolver_match.view_name or ""
        if not (
            view_name in ("wagtailadmin_home", "wagtail_django_admin")
            or view_name.startswith(("admin:", "wagtail"))
            or "_modeladmin_" in view_name
        ):
            return
        path_parts = request.path_info.split("/")
        languages = {code for code, _name in settings.LANGUAGES}
        if len(path_parts) > 2 and path_parts[1] in languages:
            lang = path_parts[1]
            activate(lang)
            request.LANGUAGE_CODE = lang
            if request.user.is_authenticated:
                profile = UserProfile.get_for_user(request.user)
                if profile.preferred_language != lang:
                    profile.preferred_language = lang
                    profile.save(update_fields=["preferred_language"])
        else:
            activate(settings.LANGUAGE_CODE)


# Django admin views that must keep working at top level (not inside Wagtail).
TOP_LEVEL_URL_NAMES = {
    "login",
    "logout",
    "password_change",
    "password_change_done",
    "jsi18n",
    "autocomplete",
    "view_on_site",
}


class WagtailDjangoAdminFrameMiddleware(MiddlewareMixin):
    """Let the Django admin be framed by Wagtail, and send visitors there.

    For responses of the Django admin site:

    * allow same-origin framing (``X-Frame-Options: SAMEORIGIN`` and, unless
      ``WAGTAIL_DJANGO_ADMIN_FRAME_ANCESTORS_CSP = False``, CSP
      ``frame-ancestors 'self'``), whatever ``X_FRAME_OPTIONS`` says;
    * redirect top-level page loads (typed URL, bookmark, "open in new tab")
      to the same page inside Wagtail (``/<wagtail admin>/django/...``), for
      users who can access the Wagtail admin. Popups, the login/logout pages
      and non-GET requests are left alone. Disable with
      ``WAGTAIL_DJANGO_ADMIN_REDIRECT_UNFRAMED = False``.

    Place it after ``AuthenticationMiddleware`` (and ``LocaleMiddleware``).
    """

    def process_view(self, request, view_func, view_args, view_kwargs):
        match = request.resolver_match
        if match is None or conf.admin_site().name not in match.namespaces:
            return None
        request._wagtail_django_admin_page = True
        if self._should_redirect(request, match):
            return HttpResponseRedirect(to_frame_url(request.get_full_path()))
        return None

    def _should_redirect(self, request, match):
        if not conf.redirect_unframed() or request.method not in ("GET", "HEAD"):
            return False
        if match.url_name in TOP_LEVEL_URL_NAMES:
            return False
        # Only top-level navigations (Fetch Metadata); requests from an
        # iframe say "iframe", popups opened by the admin carry _popup.
        if request.headers.get("Sec-Fetch-Dest") != "document":
            return False
        if request.headers.get("Sec-Fetch-Mode") != "navigate":
            return False
        if "_popup" in request.GET or "_to_field" in request.GET:
            return False
        user = request.user
        return user.is_authenticated and user.has_perm("wagtailadmin.access_admin")

    def process_response(self, request, response):
        if not getattr(request, "_wagtail_django_admin_page", False):
            return response
        response["X-Frame-Options"] = "SAMEORIGIN"
        patch_vary_headers(response, ("Sec-Fetch-Dest",))
        if conf.set_frame_ancestors_csp():
            self._allow_same_origin_frame_ancestors(response)
        return response

    @staticmethod
    def _allow_same_origin_frame_ancestors(response):
        header = "Content-Security-Policy"
        policy = response.get(header)
        if policy is not None:
            if "frame-ancestors" not in policy:
                response[header] = policy.rstrip("; ") + "; frame-ancestors 'self'"
            return
        csp_config = getattr(response, "_csp_config", None)
        if csp_config is None:
            csp_config = getattr(settings, "SECURE_CSP", None)
        if csp_config:
            # Django's ContentSecurityPolicyMiddleware builds the header later.
            response._csp_config = {"frame-ancestors": ["'self'"], **csp_config}
        else:
            response[header] = "frame-ancestors 'self'"
