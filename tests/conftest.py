import pytest
from django.contrib.auth.models import Group, Permission


@pytest.fixture
def admin_client(client, admin_user):
    client.force_login(admin_user)
    return client


@pytest.fixture
def editor(django_user_model):
    """Staff user with Wagtail access who may only view products."""
    user = django_user_model.objects.create_user("editor", password="x", is_staff=True)
    group = Group.objects.create(name="wda test editors")
    group.permissions.set(
        Permission.objects.filter(codename__in=["access_admin", "view_product"])
    )
    user.groups.add(group)
    return user


def pytest_report_header(config):
    from importlib.metadata import version

    from django.conf import settings

    engine = settings.DATABASES["default"]["ENGINE"].rsplit(".", 1)[-1]
    return (
        f"Django {version('Django')}, wagtail {version('wagtail')}, "
        f"wagtail-modeladmin {version('wagtail-modeladmin')}; database: {engine}"
    )
