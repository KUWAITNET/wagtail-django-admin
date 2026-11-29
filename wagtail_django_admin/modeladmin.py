"""Helpers for ``wagtail_modeladmin`` ModelAdmins.

Importing this module imports ``wagtail_modeladmin``; do it from admin or
wagtail_hooks modules (after the app registry is ready), not from models.
"""

import calendar
from datetime import datetime

from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin.models import DELETION, LogEntry
from django.contrib.admin.views.main import ERROR_FLAG
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db import models
from django.forms import forms
from django.http.response import (
    HttpResponseBase,
    HttpResponseNotAllowed,
    HttpResponseRedirect,
)
from django.template.response import SimpleTemplateResponse
from django.urls import reverse
from django.utils.text import capfirst
from django.utils.translation import activate, get_language, ngettext
from django.utils.translation import gettext as _
from wagtail.search.backends import get_search_backend
from wagtail.users.models import UserProfile
from wagtail_modeladmin.views import CreateView, IndexView

from .middleware import WagtailDjangoAdminLanguageMiddleware
from .utils import replace_language_prefix

# ---------------------------------------------------------------------------
# Language-correct create/index URLs on modeladmin create views
# ---------------------------------------------------------------------------
# ``url_helper.create_url`` / ``index_url`` are cached per ModelAdmin for the
# whole process, so they keep the language prefix of the first request that
# used them. The create view swaps that prefix for the current language.


def _create_url(self):
    return replace_language_prefix(self.url_helper.create_url, get_language())


def _index_url(self):
    return replace_language_prefix(self.url_helper.index_url, get_language())


def install_language_urls():
    CreateView.create_url = property(_create_url)
    CreateView.index_url = property(_index_url)


# ---------------------------------------------------------------------------
# WagtailModelAdminTranslationMixin
# ---------------------------------------------------------------------------


def _activate_preferred_language():
    request = WagtailDjangoAdminLanguageMiddleware.get_current_request()
    if request is None or not request.user.is_authenticated:
        return
    language = UserProfile.get_for_user(request.user).preferred_language
    if language:
        activate(language)


def custom_get_action_url(self, action, *args, **kwargs):
    _activate_preferred_language()
    if action in ("create", "choose_parent", "index"):
        return reverse(self.get_action_url_name(action))
    url_name = self.get_action_url_name(action)
    return reverse(url_name, args=args, kwargs=kwargs)


def custom_add_button(self, classnames_add=None, classnames_exclude=None):
    if classnames_add is None:
        classnames_add = []
    if classnames_exclude is None:
        classnames_exclude = []
    classnames = self.add_button_classnames + classnames_add
    cn = self.finalise_classname(classnames, classnames_exclude)
    return {
        "url": self.url_helper.get_action_url("create"),
        "label": _("Add %s") % self.verbose_name,
        "classname": cn,
        "title": _("Add a new %s") % self.verbose_name,
        "icon": "plus",
    }


def get_index_url(self):
    _activate_preferred_language()
    return self.url_helper.get_action_url("index")


class WagtailModelAdminTranslationMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.url_helper_class:
            self.url_helper_class = self.get_url_helper_class()
        self.url_helper_class.get_action_url = custom_get_action_url
        self.button_helper_class.add_button = custom_add_button
        self.edit_view_class.get_success_url = get_index_url


# ---------------------------------------------------------------------------
# Date filter index view and Django-admin-style actions
# ---------------------------------------------------------------------------

class DateFilterIndexViewMixin(IndexView):
    """
    This View is ordered to create links to years for the years.
    """

    def get_template_names(self):
        return ["modeladmin/admin/index_date_filter.html"]

    def get_context_data(self, **kwargs):
        data = super().get_context_data(**kwargs)
        field_name = (
            self.model_admin.date_hierarchy
            if hasattr(self.model_admin, "date_hierarchy")
            and self.model_admin.date_hierarchy
            else None
        )
        if field_name:
            data["field"] = field_name

            year = self.request.GET.get(f"{field_name}__year", None)
            if not year:
                year = self.request.GET.get(field_name, None)
            month = self.request.GET.get(f"{field_name}__month", None)
            month = int(month) if month else month
            day = self.request.GET.get(f"{field_name}__day", None)

            if month:
                data["month_select"] = calendar.month_name[month]

            search_backend = get_search_backend()

            if isinstance(self.get_queryset(), type(search_backend)):
                results = self.get_queryset().results()

                # if provided field is not a date
                if results and not isinstance(
                    getattr(results[0], field_name), datetime
                ):
                    return data

                if month:
                    data["days"] = list(
                        {getattr(result, field_name).day for result in results}
                    )
                elif year:
                    data["months"] = list(
                        {
                                (
                                    getattr(result, field_name).month,
                                    getattr(result, field_name).strftime("%B"),
                                )
                                for result in results
                        }
                    )
                else:
                    data["years"] = list(
                        {getattr(result, field_name).year for result in results}
                    )

            else:

                # if provided field is not a date
                if field_name == "year":
                    data["years"] = list(
                        set(self.get_queryset().values_list("year", flat=True))
                    )
                else:
                    try:
                        self.get_queryset().dates(field_name, "year")
                    except AssertionError:
                        return data

                    if month:
                        keywords_args = {
                            f"{field_name}__year": year,
                            f"{field_name}__month": month,
                        }
                        data["days"] = [
                            date.day
                            for date in self.get_queryset()
                            .filter(**keywords_args)
                            .dates(field_name, "day")
                        ]
                    elif year:
                        keywords_args = {
                            f"{field_name}__year": year,
                        }
                        data["months"] = [
                            (date.month, date.strftime("%B"))
                            for date in self.get_queryset()
                            .filter(**keywords_args)
                            .dates(field_name, "month")
                        ]
                    else:
                        data["years"] = [
                            date.year
                            for date in self.get_queryset().dates(field_name, "year")
                        ]

            [  # sorting all the things in descending order
                data[field].sort(key=lambda x: -x)
                if not data[field] or not isinstance(data[field][0], tuple)
                else data[field].sort(key=lambda x: -x[0])
                for field in data
                if field in ["days", "months", "years"]
            ]
            data["current_year"] = year
            data["current_month"] = month
            data["current_day"] = day

        opts = self.model._meta
        data["opts"] = opts
        return data


class ActionDateFilterAdminMixin:
    index_view_class = DateFilterIndexViewMixin

    actions = []
    action_form = admin.helpers.ActionForm
    actions_selection_counter = True
    delete_selected_confirmation_template = (
        "modeladmin/delete_selected_confirmation.html"
    )
    media = None
    # Read by django.contrib.admin.actions.delete_selected (Django >= 6.0).
    delete_confirmation_max_display = None

    # the methods below is copied from django/contrib/admin/options.py
    def get_action_choices(self, request, default_choices=models.BLANK_CHOICE_DASH):
        """
        Return a list of choices for use in a form object.  Each choice is a
        tuple (name, description).
        """
        choices = [] + default_choices
        for func, name, description in self.get_actions(request).values():
            choice = (name, description % admin.utils.model_format_dict(self.opts))
            choices.append(choice)
        return choices

    def get_action(self, action):
        """
        Return a given action from a parameter, which can either be a callable,
        or the name of a method on the ModelAdmin.  Return is a tuple of
        (callable, name, description).
        """
        # If the action is a callable, just use it.
        if callable(action):
            func = action
            action = action.__name__

        # Next, look for a method. Grab it off self.__class__ to get an unbound
        # method instead of a bound one; this ensures that the calling
        # conventions are the same for functions and methods.
        elif hasattr(self.__class__, action):
            func = getattr(self.__class__, action)

        # Finally, look for a named method on the admin site
        else:
            try:
                func = self.admin_site.get_action(action)
            except KeyError:
                return None

        if hasattr(func, "short_description"):
            description = func.short_description
        else:
            description = capfirst(action.replace("_", " "))
        return func, action, description

    def log_deletion(self, request, object, object_repr):
        """
        Log that an object will be deleted. Note that this method must be
        called before the deletion.

        The default implementation creates an admin LogEntry object.
        """
        return LogEntry.objects.log_action(
            user_id=request.user.pk,
            content_type_id=admin.options.get_content_type_for_model(object).pk,
            object_id=object.pk,
            object_repr=object_repr,
            action_flag=DELETION,
        )

    def log_deletions(self, request, queryset):
        """Log that objects will be deleted (Django >= 5.1 "delete selected")."""
        return LogEntry.objects.log_actions(
            user_id=request.user.pk,
            queryset=queryset,
            action_flag=DELETION,
        )

    def delete_queryset(self, request, queryset):
        """Given a queryset, delete it from the database."""
        queryset.delete()

    def message_user(
        self, request, message, level=messages.INFO, extra_tags="", fail_silently=False
    ):
        """
        Send a message to the user. The default implementation
        posts a message using the django.contrib.messages backend.

        Exposes almost the same API as messages.add_message(), but accepts the
        positional arguments in a different order to maintain backwards
        compatibility. For convenience, it accepts the `level` argument as
        a string rather than the usual level number.
        """
        if not isinstance(level, int):
            # attempt to get the level if passed a string
            try:
                level = getattr(messages.constants, level.upper())
            except AttributeError:
                levels = messages.constants.DEFAULT_TAGS.values()
                levels_repr = ", ".join("`%s`" % level for level in levels)
                raise ValueError(
                    "Bad message level string: `%s`. Possible values are: %s"
                    % (level, levels_repr)
                )

        messages.add_message(
            request, level, message, extra_tags=extra_tags, fail_silently=fail_silently
        )

    def _get_base_actions(self):
        """Return the list of actions, prior to any request-based filtering."""
        actions = []
        base_actions = (self.get_action(action) for action in self.actions or [])
        # get_action might have returned None, so filter any of those out.
        base_actions = [action for action in base_actions if action]
        base_action_names = {name for _, name, _ in base_actions}

        # Gather actions from the admin site first
        for (name, func) in self.admin_site.actions:
            if name in base_action_names:
                continue
            description = getattr(func, "short_description", name.replace("_", " "))
            actions.append((func, name, description))
        # Add actions from this ModelAdmin.
        actions.extend(base_actions)
        return actions

    def get_actions(self, request):
        """
        Return a dictionary mapping the names of all actions for this
        ModelAdmin to a tuple of (callable, name, description) for each action.
        """
        # If self.actions is set to None that means actions are disabled on
        # this page.
        if self.actions is None or "_popup" in request.GET:

            return {}

        actions = self._get_base_actions()
        return {name: (func, name, desc) for func, name, desc in actions}

    def get_deleted_objects(self, objs, request):
        """
        Hook for customizing the delete process for the delete view and the
        "delete selected" action.
        """
        return admin.utils.get_deleted_objects(objs, request, self.admin_site)

    def response_action(self, request, queryset):
        """
        Handle an admin action. This is called if a request is POSTed to the
        changelist; it returns an HttpResponse if the action was handled, and
        None otherwise.
        """

        # There can be multiple action forms on the page (at the top
        # and bottom of the change list, for example). Get the action
        # whose button was pushed.
        try:
            action_index = int(request.POST.get("index", 0))
        except ValueError:
            action_index = 0

        # Construct the action form.
        data = request.POST.copy()
        data.pop(admin.helpers.ACTION_CHECKBOX_NAME, None)
        data.pop("index", None)

        # Use the action whose button was pushed
        try:
            data.update({"action": data.getlist("action")[action_index]})
        except IndexError:
            # If we didn't get an action from the chosen form that's invalid
            # POST data, so by deleting action it'll fail the validation check
            # below. So no need to do anything here
            pass

        action_form = self.action_form(data, auto_id=None)
        action_form.fields["action"].choices = self.get_action_choices(request)

        # If the form's valid we can handle the action.
        if action_form.is_valid():
            action = action_form.cleaned_data["action"]
            select_across = action_form.cleaned_data["select_across"]
            func = self.get_actions(request)[action][0]

            # Get the list of selected PKs. If nothing's selected, we can't
            # perform an action on it, so bail. Except we want to perform
            # the action explicitly on all objects.
            selected = request.POST.getlist(admin.helpers.ACTION_CHECKBOX_NAME)

            if not selected and not select_across:
                # Reminder that something needs to be selected or nothing will happen
                msg = _(
                    "Items must be selected in order to perform "
                    "actions on them. No items have been changed."
                )
                messages.warning(request, msg)
                return None

            if not select_across:
                # Perform the action only on the selected objects
                queryset = queryset.filter(pk__in=selected)

            response = func(self, request, queryset)

            # Actions may return an HttpResponse-like object, which will be
            # used as the response from the POST. If not, we'll be a good
            # little HTTP citizen and redirect back to the changelist page.

            if isinstance(response, HttpResponseBase):
                return response
            else:

                return HttpResponseRedirect(request.get_full_path())
        else:
            msg = _("No action selected.")
            messages.success(request, msg)
            # self.message_user(request, msg, messages.WARNING)
            return None

    # changelist_view in options.py
    def index_view(self, request):
        response = super().index_view(request)
        opts = self.model._meta

        # if not self.has_view_or_change_permission(request):
        #     raise PermissionDenied

        try:
            cl = self
        except admin.options.IncorrectLookupParameters:
            # Wacky lookup parameters were given, so redirect to the main
            # changelist page, without parameters, and pass an 'invalid=1'
            # parameter via the query string. If wacky parameters were given
            # and the 'invalid=1' parameter was already in the query string,
            # something is screwed up with the database, so display an error
            # page.
            if ERROR_FLAG in request.GET:
                # needs to be reviwed
                return SimpleTemplateResponse(
                    "admin/invalid_setup.html", {"title": _("Database error")}
                )
            return HttpResponseRedirect(request.path + "?" + ERROR_FLAG + "=1")

        # If the request was POSTed, this might be a bulk action or a bulk
        # edit. Try to look up an action or confirmation first, but if this
        # isn't an action the POST will fall through to the bulk edit check,
        # below.

        action_failed = False
        selected = request.POST.getlist(admin.helpers.ACTION_CHECKBOX_NAME)
        actions = self.get_actions(request)

        # Actions with no confirmation
        if (
            actions
            and request.method == "POST"
            and "index" in request.POST
            and "_save" not in request.POST
        ):
            if selected:
                response = self.response_action(
                    request, queryset=cl.get_queryset(request)
                )
                if response:
                    return response
                else:
                    action_failed = True
            else:
                msg = _(
                    "Items must be selected in order to perform "
                    "actions on them. No items have been changed."
                )
                messages.success(request, msg)
                action_failed = True
        # Actions with confirmation
        if (
            actions
            and request.method == "POST"
            and admin.helpers.ACTION_CHECKBOX_NAME in request.POST
            and "index" not in request.POST
            and "_save" not in request.POST
        ):
            if selected:
                response = self.response_action(
                    request, queryset=cl.get_queryset(request)
                )
                if response:
                    return response

                else:
                    action_failed = True

        if action_failed:
            # Redirect back to the changelist page to avoid resubmitting the
            # form if the user refreshes the browser or uses the "No, take
            # me back" button on the action confirmation page.
            return HttpResponseRedirect(request.get_full_path())
        # If we're allowing changelist editing, we need to construct a formset
        # for the changelist given all the fields to be edited. Then we'll
        # use the formset to validate/process POSTed data.
        # formset = cl.formset = None

        # needs to be reviewed
        if isinstance(response, HttpResponseNotAllowed):
            response.context_data = {}

        extra = "" if settings.DEBUG else ".min"
        response.context_data["media"] = forms.Media(
            js=[
                "admin/js/vendor/jquery/jquery%s.js" % extra,
                "admin/js/jquery.init.js",
                "admin/js/core.js",
                "admin/js/admin/RelatedObjectLookups.js",
                "admin/js/actions.js",
                "admin/js/urlify.js",
                "admin/js/prepopulate.js",
                "admin/js/vendor/xregexp/xregexp%s.js" % extra,
            ],
            css={"all": ["wagtail_django_admin/css/date_filter.css"]},
        )
        self.media = response.context_data["media"]

        # Build the action form and populate it with available actions.
        if actions:

            action_form = self.action_form(auto_id=None)
            action_form.fields["action"].choices = self.get_action_choices(request)

            response.context_data["media"] = (
                response.context_data["media"] + action_form.media
            )
            # media += action_form.media
        else:
            action_form = None

        # calculate result_count and result_list

        try:
            self.page_num = int(request.GET.get("p", 0))
        except ValueError:
            self.page_num = 0

        paginator = Paginator(self.get_queryset(request), self.list_per_page)
        result_count = paginator.count

        try:
            result_list = paginator.page(self.page_num + 1).object_list
        except PageNotAnInteger:
            # If page is not an integer, deliver first page.
            result_list = paginator.page(1).object_list
        except EmptyPage:
            # If page is out of range (e.g. 9999), deliver last page of results.
            result_list = paginator.page(self.page_num + 1).object_list

        # cl = {"result_count": result_count, "result_list": result_list}

        cl = {"result_count": result_count, "result_list": result_list}

        selection_note_all = ngettext(
            "%(total_count)s selected",
            "All %(total_count)s selected",
            cl["result_count"],
        )

        response.context_data["module_name"] = str(opts.verbose_name_plural)
        response.context_data["selection_note"] = _(
            "0 of {cnt} selected".format(cnt=len(cl["result_list"])),
        )
        response.context_data["selection_note_all"] = _(
            selection_note_all % {"total_count": cl["result_count"]},
        )
        response.context_data["cl"] = cl
        response.context_data["opts"] = opts
        response.context_data["action_form"] = action_form
        response.context_data[
            "actions_selection_counter"
        ] = self.actions_selection_counter

        return response
