import re

from django.templatetags.static import static
from django.utils.translation import gettext as _
from django.utils.html import format_html
from django.urls import reverse
from django.utils.translation import activate
from wagtail.users.models import UserProfile
from wagtail_django_admin.middleware import WagtailDjangoAdminLanguageMiddleware
from wagtail.contrib.modeladmin.views import CreateView

try:
    from wagtail.core import hooks
except ModuleNotFoundError:
    from wagtail import hooks


def _create_url(self):
    url = self.url_helper.create_url
    lang_code = self.request.LANGUAGE_CODE
    # Replace the language prefix in the URL with the current language
    return re.sub(r'^/[a-z]{2}/', f'/{lang_code}/', url)


def _index_url(self):
    url = self.url_helper.index_url
    lang_code = self.request.LANGUAGE_CODE
    # Replace the language prefix in the URL with the current language
    return re.sub(r'^/[a-z]{2}/', f'/{lang_code}/', url)


# Override CreateView methods to use correct language URLs
CreateView.create_url = property(_create_url)
CreateView.index_url = property(_index_url)


@hooks.register("insert_global_admin_css", order=100)
def global_admin_css():
    """Add wagtail_django_admin/css/wagtail_custom.css to the admin."""
    return format_html(
        '<link rel="stylesheet" href="{}">',
        static("wagtail_django_admin/css/wagtail_custom.css"),
    )


def custom_get_action_url(self, action, *args, **kwargs):
    request = WagtailDjangoAdminLanguageMiddleware.get_current_request()
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    current_language = user_profile.preferred_language
    activate(current_language)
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
        "url": self.url_helper.get_action_url('create'),
        "label": _("Add %s") % self.verbose_name,
        "classname": cn,
        "title": _("Add a new %s") % self.verbose_name,
    }

def get_index_url(self):
    request = WagtailDjangoAdminLanguageMiddleware.get_current_request()
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    current_language = user_profile.preferred_language
    activate(current_language)
    url = self.url_helper.get_action_url('index')
    return url

class WagtailModelAdminTranslationMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.url_helper_class:
            self.url_helper_class = self.get_url_helper_class()
        self.url_helper_class.get_action_url = custom_get_action_url
        self.button_helper_class.add_button = custom_add_button
        self.edit_view_class.get_success_url = get_index_url
