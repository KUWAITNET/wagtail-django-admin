from django.db import models
from django.utils.translation import gettext_lazy as _
from wagtail.admin.panels import FieldPanel
from wagtail.models import Page


class HomePage(Page):
    header_title = models.CharField(_("header title"), max_length=150, blank=True)

    content_panels = [*Page.content_panels, FieldPanel("header_title")]
