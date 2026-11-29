"""modeladmin helpers: ActionDateFilterAdminMixin (sandbox orders app)."""

import datetime

import pytest
from django.utils import timezone

from orders.models import Order
from product.models import Category, Product

pytestmark = pytest.mark.django_db

INDEX = "/en/cms/orders/order/"


@pytest.fixture
def orders():
    category = Category.objects.create(name="C", slug="c")
    product = Product.objects.create(
        category=category, name="P", sku="S", price=1, released_on=datetime.date(2024, 1, 1)
    )
    created = []
    for year, month, day in [(2023, 5, 1), (2024, 2, 3), (2024, 2, 9), (2024, 7, 1)]:
        created.append(
            Order.objects.create(
                product=product,
                customer_name=f"Customer {year}-{month}",
                created_at=timezone.make_aware(datetime.datetime(year, month, day, 12)),
            )
        )
    return created


def test_index_lists_years(admin_client, orders):
    response = admin_client.get(INDEX)
    assert response.status_code == 200
    assert response.context["years"] == [2024, 2023]
    html = response.content.decode()
    assert 'id="action-toggle"' in html
    assert html.count('class="action-select"') == len(orders)  # one per row
    assert "icon-arrow-down-after" not in html  # no removed icon-font classes
    assert "icon-arrow-up-after" not in html
    assert "data-actions-icnt" in html
    assert "date_filter.css" in html


def test_drill_down_to_months_and_days(admin_client, orders):
    months = admin_client.get(INDEX + "?created_at__year=2024").context["months"]
    assert [m[0] for m in months] == [7, 2]
    days = admin_client.get(
        INDEX + "?created_at__year=2024&created_at__month=2"
    ).context["days"]
    assert days == [9, 3]


def test_search(admin_client, orders):
    response = admin_client.get(INDEX + "?q=2023")
    assert response.status_code == 200
    assert "Customer 2023-5" in response.content.decode()


def test_delete_selected_confirmation_and_delete(admin_client, orders):
    pks = [orders[0].pk, orders[1].pk]
    response = admin_client.post(
        INDEX, {"action": "delete_selected", "_selected_action": pks, "index": "0"}
    )
    assert response.status_code == 200
    assert "Yes, I’m sure" in response.content.decode()
    response = admin_client.post(
        INDEX,
        {"action": "delete_selected", "_selected_action": pks, "post": "yes"},
    )
    assert response.status_code == 302
    assert not Order.objects.filter(pk__in=pks).exists()


def test_create_view_urls_follow_the_language(admin_client, orders):
    admin_client.get("/en/cms/orders/order/create/")  # caches the helper URLs in en
    response = admin_client.get("/ar/cms/orders/order/create/")
    assert response.status_code == 200
    html = response.content.decode()
    assert 'action="/ar/cms/orders/order/create/"' in html
    assert "/en/cms/orders/" not in html


def test_other_modeladmin_pages_keep_modeladmin_templates(admin_client):
    from wagtail_modeladmin.templatetags import modeladmin_tags  # noqa: F401
    from django.template.loader import get_template

    template = get_template("modeladmin/includes/result_list.html")
    assert "wagtail_modeladmin" in template.origin.name


def test_backwards_compatible_imports():
    from wagtail_django_admin.utils import (  # noqa: F401
        ActionDateFilterAdminMixin,
        DateFilterIndexViewMixin,
        WagtailModelAdminTranslationMixin,
    )
    from wagtail_django_admin.wagtail_hooks import (  # noqa: F401
        WagtailModelAdminTranslationMixin as FromHooks,
    )
