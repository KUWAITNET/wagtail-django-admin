from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


class Category(models.Model):
    name = models.CharField(_("name"), max_length=50)
    slug = models.SlugField(_("slug"), unique=True)
    description = models.TextField(_("description"), blank=True)

    class Meta:
        verbose_name = _("category")
        verbose_name_plural = _("categories")
        ordering = ["name"]

    def __str__(self):
        return self.name


class Supplier(models.Model):
    COUNTRIES = [("kw", _("Kuwait")), ("sa", _("Saudi Arabia")), ("ae", _("UAE"))]

    name = models.CharField(_("name"), max_length=100)
    email = models.EmailField(_("email"), blank=True)
    country = models.CharField(_("country"), max_length=2, choices=COUNTRIES)
    active = models.BooleanField(_("active"), default=True)

    class Meta:
        verbose_name = _("supplier")
        verbose_name_plural = _("suppliers")
        ordering = ["name"]

    def __str__(self):
        return self.name


class Tag(models.Model):
    name = models.CharField(_("name"), max_length=30, unique=True)

    class Meta:
        verbose_name = _("tag")
        verbose_name_plural = _("tags")
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category, verbose_name=_("category"), on_delete=models.PROTECT
    )
    supplier = models.ForeignKey(
        Supplier,
        verbose_name=_("supplier"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    tags = models.ManyToManyField(Tag, verbose_name=_("tags"), blank=True)
    name = models.CharField(_("name"), max_length=100)
    sku = models.CharField(_("SKU"), max_length=20, unique=True)
    price = models.DecimalField(_("price"), max_digits=8, decimal_places=3)
    stock = models.PositiveIntegerField(_("stock"), default=0)
    available = models.BooleanField(_("available"), default=True)
    released_on = models.DateField(_("released on"))
    restock_at = models.DateTimeField(_("restock at"), null=True, blank=True)
    datasheet = models.FileField(_("datasheet"), upload_to="datasheets/", blank=True)
    description = models.TextField(_("description"), blank=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("product")
        verbose_name_plural = _("products")
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("wagtail_serve", args=[""]) + f"?product={self.pk}"


class ProductNote(models.Model):
    product = models.ForeignKey(Product, related_name="notes", on_delete=models.CASCADE)
    note = models.CharField(_("note"), max_length=200)

    class Meta:
        verbose_name = _("note")
        verbose_name_plural = _("notes")

    def __str__(self):
        return self.note
