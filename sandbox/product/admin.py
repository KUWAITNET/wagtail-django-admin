import csv

from django.contrib import admin, messages
from django.http import HttpResponse
from django.utils.translation import gettext_lazy as _

from .models import Category, Product, ProductNote, Supplier, Tag


class ProductNoteInline(admin.TabularInline):
    model = ProductNote
    extra = 1


class ProductInline(admin.TabularInline):
    model = Product
    fields = ["name", "sku", "price", "stock", "released_on"]
    extra = 0
    show_change_link = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ["name"]}
    inlines = [ProductInline]


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "country", "active"]
    list_filter = ["country", "active"]
    search_fields = ["name", "email"]


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ["name"]


@admin.action(description=_("Export selected products as CSV"))
def export_csv(modeladmin, request, queryset):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="products.csv"'
    writer = csv.writer(response)
    writer.writerow(["SKU", "Name", "Category", "Price", "Stock"])
    for product in queryset.select_related("category"):
        writer.writerow(
            [product.sku, product.name, product.category, product.price, product.stock]
        )
    return response


@admin.action(description=_("Mark selected products as unavailable"))
def mark_unavailable(modeladmin, request, queryset):
    count = queryset.update(available=False)
    modeladmin.message_user(
        request, _("%d products marked as unavailable.") % count, messages.SUCCESS
    )


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "sku",
        "category",
        "supplier",
        "price",
        "stock",
        "available",
        "released_on",
    ]
    list_filter = ["available", "category", "supplier", "released_on"]
    list_editable = ["stock"]
    search_fields = ["name", "sku", "description"]
    date_hierarchy = "released_on"
    raw_id_fields = ["supplier"]
    filter_horizontal = ["tags"]
    readonly_fields = ["updated_at"]
    actions = [export_csv, mark_unavailable]
    inlines = [ProductNoteInline]
    list_per_page = 10
    fieldsets = [
        (None, {"fields": ["name", "sku", "category", "supplier", "tags"]}),
        (_("Stock and price"), {"fields": ["price", "stock", "available"]}),
        (_("Dates"), {"fields": ["released_on", "restock_at", "updated_at"]}),
        (
            _("Details"),
            {"fields": ["description", "datasheet"], "classes": ["collapse"]},
        ),
    ]
