from django.urls import path
from django.views.i18n import JavaScriptCatalog

app_name = "wagtail_django_admin"

urlpatterns = [
    path(
        "jsi18n/",
        JavaScriptCatalog.as_view(),
        {"packages": "django.contrib.admin+wagtail_django_admin"},
        name="jsi18n",
    ),
]
