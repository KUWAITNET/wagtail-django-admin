from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class WagtailDjangoAdminConfig(AppConfig):
    name = "wagtail_django_admin"
    verbose_name = _("Wagtail Django admin")

    def ready(self):
        from . import checks  # noqa: F401 - registers the system checks
