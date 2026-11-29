from django.conf import settings
from django.core.checks import Tags, Warning, register

FRAME_MIDDLEWARE = "wagtail_django_admin.middleware.WagtailDjangoAdminFrameMiddleware"


@register(Tags.compatibility)
def check_frame_middleware(app_configs, **kwargs):
    if FRAME_MIDDLEWARE in settings.MIDDLEWARE:
        return []
    return [
        Warning(
            "WagtailDjangoAdminFrameMiddleware is not in MIDDLEWARE.",
            hint=(
                f"Add {FRAME_MIDDLEWARE!r} after AuthenticationMiddleware; without "
                "it the Django admin cannot be shown inside Wagtail when "
                "X-Frame-Options is DENY, and Django admin URLs are not "
                "redirected to their Wagtail pages."
            ),
            id="wagtail_django_admin.W001",
        )
    ]
