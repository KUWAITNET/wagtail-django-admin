from django.db import models
from django.utils.translation import gettext_lazy as _


class Order(models.Model):
    product = models.ForeignKey(
        "product.Product", verbose_name=_("product"), on_delete=models.PROTECT
    )
    customer_name = models.CharField(_("customer name"), max_length=100)
    quantity = models.PositiveIntegerField(_("quantity"), default=1)
    created_at = models.DateTimeField(_("created at"))

    class Meta:
        verbose_name = _("order")
        verbose_name_plural = _("orders")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.customer_name} - {self.product}"
