from django.contrib.auth import get_user_model


def all_allowed_url(instance, request=None):
    """Admin URLs the user may open (deprecated, kept for compatibility).

    The Wagtail sidebar now checks permissions itself; nothing in this
    library calls this any more.
    """
    from .utils import get_app_list

    app_list = get_app_list(context={"request": request})
    allowed = []
    for app in app_list:
        if app.get("has_module_perms"):
            allowed.append(app["app_url"])
        for model in app["models"]:
            perms = model.get("perms", {})
            if "admin_url" in model and perms.get("add"):
                allowed.append(model["add_url"])
            if any(perms.get(p) for p in ("add", "change", "delete", "view")):
                if "admin_url" in model:
                    allowed.append(model["admin_url"])
    return allowed


get_user_model().all_allowed_url = all_allowed_url
