"""Create the sandbox users and sample data (idempotent).

Users: ``admin`` / ``admin`` (superuser) and ``editor`` / ``editor`` (Wagtail
access, may view products and edit suppliers only).
"""

import datetime
import random

from django.contrib.auth.models import Group, Permission
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from wagtail.models import Page, Site

from home.models import HomePage
from orders.models import Order
from product.models import Category, Product, ProductNote, Supplier, Tag


class Command(BaseCommand):
    help = "Create sandbox users and sample data."

    def handle(self, *args, **options):
        self._users()
        self._site()
        self._data()
        self.stdout.write(self.style.SUCCESS("Sandbox ready: admin/admin, editor/editor"))

    def _users(self):
        User = get_user_model()
        admin, _ = User.objects.get_or_create(
            username="admin", defaults={"email": "admin@example.com"}
        )
        admin.is_staff = admin.is_superuser = True
        admin.set_password("admin")
        admin.save()

        group, _ = Group.objects.get_or_create(name="Sandbox editors")
        group.permissions.set(
            Permission.objects.filter(
                codename__in=[
                    "access_admin",
                    "view_product",
                    "view_supplier",
                    "change_supplier",
                ]
            )
        )
        editor, _ = User.objects.get_or_create(
            username="editor", defaults={"email": "editor@example.com"}
        )
        editor.is_staff = True
        editor.is_superuser = False
        editor.set_password("editor")
        editor.save()
        editor.groups.set([group])

    def _site(self):
        if HomePage.objects.exists():
            return
        root = Page.get_first_root_node()
        home = root.add_child(instance=HomePage(title="Home", slug="home-sandbox"))
        Site.objects.update_or_create(
            is_default_site=True,
            defaults={"hostname": "localhost", "root_page": home, "site_name": "Sandbox"},
        )
        Page.objects.filter(depth=2).exclude(pk=home.pk).delete()

    def _data(self):
        if Product.objects.exists():
            return
        rng = random.Random(42)  # noqa: S311 - sample data
        categories = [
            Category.objects.create(name=name, slug=slug)
            for name, slug in [
                ("Laptops", "laptops"),
                ("Phones", "phones"),
                ("أجهزة منزلية", "home-appliances"),
            ]
        ]
        suppliers = [
            Supplier.objects.create(name=name, country=country, email=email)
            for name, country, email in [
                ("Gulf Trading", "kw", "sales@gulf.example"),
                ("شركة الخليج", "sa", "info@khaleej.example"),
                ("Desert Imports", "ae", ""),
            ]
        ]
        tags = [Tag.objects.create(name=name) for name in ["new", "sale", "عرض"]]
        start = datetime.date(2023, 1, 1)
        for index in range(1, 36):
            product = Product.objects.create(
                category=categories[index % 3],
                supplier=suppliers[index % 3],
                name=f"Product {index:02d}" if index % 4 else f"منتج {index:02d}",
                sku=f"SKU-{index:04d}",
                price=rng.randint(5, 900),
                stock=rng.randint(0, 100),
                available=index % 5 != 0,
                released_on=start + datetime.timedelta(days=index * 23),
                description="Sample product." if index % 2 else "منتج تجريبي.",
            )
            product.tags.set(tags[: index % 4])
            if index % 6 == 0:
                product.datasheet.save(
                    f"datasheet-{index}.txt", ContentFile(b"Sample datasheet\n")
                )
            ProductNote.objects.create(product=product, note=f"Note for {product.name}")
        products = list(Product.objects.all())
        for index in range(1, 41):
            Order.objects.create(
                product=products[index % len(products)],
                customer_name=f"Customer {index}" if index % 3 else f"عميل {index}",
                quantity=rng.randint(1, 5),
                created_at=timezone.make_aware(
                    datetime.datetime(2024, 1, 1) + datetime.timedelta(days=index * 9)
                ),
            )
