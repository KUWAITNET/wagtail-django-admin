from django.apps.registry import apps
from django.conf import settings
from django.contrib import admin
from django.urls import NoReverseMatch, get_script_prefix, resolve, reverse
from django.utils import translation
from django.utils.encoding import smart_str
from django.utils.text import capfirst
from django.utils.translation import get_language

# ActionDateFilterAdminMixin and DateFilterIndexViewMixin live in
# ``wagtail_django_admin.modeladmin``; they are importable from here too, but
# loaded lazily so importing this module never imports wagtail_modeladmin
# (which needs the app registry to be ready).
_MODELADMIN_NAMES = {
    "ActionDateFilterAdminMixin",
    "DateFilterIndexViewMixin",
    "WagtailModelAdminTranslationMixin",
}


def __getattr__(name):
    if name in _MODELADMIN_NAMES:
        from . import modeladmin

        return getattr(modeladmin, name)
    if name == "have_index_view":
        return True
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _language_codes():
    return {code for code, _name in settings.LANGUAGES}


def _split_script_prefix(url):
    prefix = get_script_prefix().rstrip("/")
    if prefix and (url == prefix or url.startswith(prefix + "/")):
        return prefix, url[len(prefix) :]
    return "", url


def url_no_i18n(url, *args, **kwargs):
    """``url`` without its language prefix (``/ar/x/`` -> ``/x/``)."""
    if not settings.USE_I18N:
        return url
    prefix, path = _split_script_prefix(url)
    parts = path.split("/", 2)
    if len(parts) > 2 and parts[1] in _language_codes():
        return prefix + "/" + parts[2]
    return url


def replace_language_prefix(url, lang):
    """``url`` with its language prefix switched to ``lang``.

    URLs without a language prefix (not under ``i18n_patterns``) are
    returned unchanged.
    """
    prefix, path = _split_script_prefix(url)
    parts = path.split("/", 2)
    if len(parts) > 2 and parts[1] in _language_codes():
        return f"{prefix}/{lang}/{parts[2]}"
    return url


def get_app_list(context, order=True):
    """Apps and models of the admin site, with English names.

    ``context["request"]`` may be ``None`` (every permission granted).
    """
    admin_site = get_admin_site(context)
    request = context["request"]
    app_dict = {}
    with translation.override("en"):
        for model, model_admin in admin_site._registry.items():
            app_label = model._meta.app_label
            if request:
                has_module_perms = model_admin.has_module_permission(request)
            else:
                has_module_perms = True
            if not has_module_perms:
                continue
            if request:
                perms = model_admin.get_model_perms(request)
            else:
                perms = {"add": True, "change": True, "delete": True, "view": True}

            # Check whether user has any perm for this module.
            if True not in perms.values():
                continue
            info = (app_label, model._meta.model_name)
            model_dict = {
                "name": str(capfirst(model._meta.verbose_name_plural)),
                "object_name": model._meta.object_name,
                "perms": perms,
                "model_name": model._meta.model_name,
            }
            if perms.get("change", False) or perms.get("add", False):
                try:
                    model_dict["admin_url"] = reverse(
                        "admin:%s_%s_changelist" % info, current_app=admin_site.name
                    )
                except NoReverseMatch:
                    pass
            if perms.get("add", False):
                try:
                    model_dict["add_url"] = reverse(
                        "admin:%s_%s_add" % info, current_app=admin_site.name
                    )
                except NoReverseMatch:
                    pass
            if app_label in app_dict:
                app_dict[app_label]["models"].append(model_dict)
            else:
                app_dict[app_label] = {
                    "name": str(apps.get_app_config(app_label).verbose_name),
                    "app_label": app_label,
                    "app_url": reverse(
                        "admin:app_list",
                        kwargs={"app_label": app_label},
                        current_app=admin_site.name,
                    ),
                    "has_module_perms": has_module_perms,
                    "models": [model_dict],
                }

    app_list = list(app_dict.values())
    if order:
        # Sort the apps and their models alphabetically.
        app_list.sort(key=lambda x: x["name"].lower())
        for app in app_list:
            app["models"].sort(key=lambda x: x["name"])
    return app_list


def get_admin_site(context):
    request = context.get("request") if context else None
    if request is not None:
        try:
            current_resolver = resolve(request.path_info)
            index_resolver = resolve(
                reverse("%s:index" % current_resolver.namespaces[0])
            )
            if hasattr(index_resolver.func, "admin_site"):
                return index_resolver.func.admin_site
            for func_closure in index_resolver.func.__closure__ or ():
                if isinstance(func_closure.cell_contents, admin.AdminSite):
                    return func_closure.cell_contents
        except Exception:  # noqa: BLE001, S110 - fall back to the default site
            pass
    return admin.site


def get_model_instance_label(instance):
    if getattr(instance, "related_label", None):
        return instance.related_label()
    return smart_str(instance)


def get_admin_site_name(context):
    return get_admin_site(context).name


def get_possible_language_codes():
    language_code = get_language()

    language_code = language_code.replace("_", "-").lower()
    language_codes = []

    # making dialect part uppercase
    split = language_code.split("-", 2)
    if len(split) == 2:
        language_code = (
            "{}-{}".format(split[0].lower(), split[1].upper())
            if split[0] != split[1]
            else split[0]
        )

    language_codes.append(language_code)

    # adding language code without dialect part
    if len(split) == 2:
        language_codes.append(split[0].lower())

    return language_codes


def get_model_queryset(admin_site, model, request, preserved_filters=None):
    model_admin = admin_site._registry.get(model)

    if model_admin is None:
        return

    try:
        changelist_url = reverse(
            "%s:%s_%s_changelist"
            % (admin_site.name, model._meta.app_label, model._meta.model_name)
        )
    except NoReverseMatch:
        return

    changelist_filters = None

    if preserved_filters:
        changelist_filters = preserved_filters.get("_changelist_filters")

    if changelist_filters:
        changelist_url += "?" + changelist_filters

    if model_admin:
        queryset = model_admin.get_queryset(request)
    else:
        queryset = model.objects

    list_display = model_admin.get_list_display(request)
    list_display_links = model_admin.get_list_display_links(request, list_display)
    list_filter = model_admin.get_list_filter(request)
    search_fields = (
        model_admin.get_search_fields(request)
        if hasattr(model_admin, "get_search_fields")
        else model_admin.search_fields
    )
    list_select_related = (
        model_admin.get_list_select_related(request)
        if hasattr(model_admin, "get_list_select_related")
        else model_admin.list_select_related
    )

    actions = model_admin.get_actions(request)
    if actions:
        list_display = ["action_checkbox"] + list(list_display)

    ChangeList = model_admin.get_changelist(request)

    change_list_args = [
        request,
        model,
        list_display,
        list_display_links,
        list_filter,
        model_admin.date_hierarchy,
        search_fields,
        list_select_related,
        model_admin.list_per_page,
        model_admin.list_max_show_all,
        model_admin.list_editable,
        model_admin,
        model_admin.get_sortable_by(request),
        model_admin.search_help_text,
    ]

    try:
        cl = ChangeList(*change_list_args)
        queryset = cl.get_queryset(request)
    except admin.options.IncorrectLookupParameters:
        pass

    return queryset
