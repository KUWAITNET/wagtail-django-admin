"""A Wagtail modeladmin using the library's ActionDateFilterAdminMixin."""

from django.contrib import admin
from wagtail_modeladmin.options import ModelAdmin, modeladmin_register

from wagtail_django_admin.utils import ActionDateFilterAdminMixin

from .models import Order


@modeladmin_register
class OrderAdmin(ActionDateFilterAdminMixin, ModelAdmin):
    model = Order
    menu_icon = "list-ul"
    menu_order = 300
    list_display = ["customer_name", "product", "quantity", "created_at"]
    search_fields = ["customer_name"]
    date_hierarchy = "created_at"
    admin_site = admin.site
    actions = ["delete_selected"]
