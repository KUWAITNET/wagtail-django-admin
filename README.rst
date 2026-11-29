wagtail-django-admin
====================

Show the Django admin inside the Wagtail admin. Django admin apps and models
appear in the Wagtail sidebar; opening one shows the Django admin page inside
Wagtail's layout (Wagtail sidebar and header stay, the content area is the
Django admin page in an iframe), styled like Wagtail and following the user's
Wagtail theme, density, contrast and language (including Arabic / RTL).

Supported stack (branch ``feature/python_django_wagtail_upgrade``):
Python 3.13 / 3.14, Django 6.1, Wagtail 7.4 LTS and 8.x, PostgreSQL and
MySQL 8.4. Projects on older stacks stay on ``main``.

Installation
------------

.. code:: sh

   pip install "wagtail-django-admin @ git+https://github.com/KuwaitNET/wagtail-django-admin.git@feature/python_django_wagtail_upgrade"

Usage
-----

1. ``INSTALLED_APPS``: add ``wagtail_django_admin`` **before**
   ``wagtail.admin`` and ``django.contrib.admin``, plus ``wagtail_modeladmin``:

   .. code:: python

      INSTALLED_APPS = [
          ...
          "wagtail_django_admin",
          "wagtail.admin",
          "wagtail",
          "wagtail_modeladmin",
          "django.contrib.admin",
          ...
      ]

2. ``MIDDLEWARE``: add both middlewares after ``AuthenticationMiddleware``
   (and ``LocaleMiddleware``):

   .. code:: python

      MIDDLEWARE = [
          ...
          "django.contrib.auth.middleware.AuthenticationMiddleware",
          "django.contrib.messages.middleware.MessageMiddleware",
          "django.middleware.clickjacking.XFrameOptionsMiddleware",
          "wagtail_django_admin.middleware.WagtailDjangoAdminLanguageMiddleware",
          "wagtail_django_admin.middleware.WagtailDjangoAdminFrameMiddleware",
      ]

3. ``urls.py``: the Django admin and the Wagtail admin as usual, plus the
   library's JavaScript catalogue:

   .. code:: python

      path("wagtail-django-admin/", include("wagtail_django_admin.urls", "wagtail_django_admin")),
      path("django-admin/", admin.site.urls),
      path("cms/", include(wagtailadmin_urls)),

   Both admins may live under ``i18n_patterns``; language prefixes are kept.

Sidebar: ``WAGTAIL_ADMIN_CUSTOM_MENU``
--------------------------------------

Without the setting, every app and model registered with the Django admin is
listed. With it, only the listed apps:

.. code:: python

   WAGTAIL_ADMIN_CUSTOM_MENU = {
       "auth": ["user", "Group"],  # these models (model_name or object_name)
       "dbmail": [],               # every model of the app
       "product": {                # order and icon for the app and per model
           "order": 200,
           "icon_name": "list-ul",
           "models": {
               "product": {"order": 1, "icon_name": "doc-full"},
               "category": {},
           },
       },
   }

Only models the user has permission for (view, change or add) are shown.
Icons are Wagtail icon names; the default is ``folder-inverse``.

A **Django Dashboard** item (the Django admin index, as a full-width grid of
apps plus recent actions) is added above the apps. Its label, which is also
the dashboard's page title, its icon and order are configurable:

.. code:: python

   WAGTAIL_DJANGO_ADMIN_DASHBOARD_LABEL = _("Back office")  # None hides it
   WAGTAIL_DJANGO_ADMIN_DASHBOARD_ICON = "grid"
   WAGTAIL_DJANGO_ADMIN_DASHBOARD_ORDER = 9990

URLs, history and links
-----------------------

Every Django admin page ``/django-admin/<path>?<query>`` has a Wagtail URL
``/<wagtail admin>/django/<path>?<query>``, e.g. ``/en/cms/django/product/product/?q=x``.
The browser URL and title follow the page shown in the frame, so refresh,
bookmarks, copied links, "open in new tab" and Back/Forward all work.
Visiting a ``/django-admin/...`` URL directly redirects to its Wagtail URL
for users who can access Wagtail (popups, login and logout excepted).

Links to another app or model open as a new Wagtail page; links to Wagtail
pages, the site, files and "View on site" leave the frame. An expired
session sends the whole window to the Wagtail login.

Settings
--------

``WAGTAIL_ADMIN_CUSTOM_MENU``
    Sidebar items, see above.
``WAGTAIL_DJANGO_ADMIN_DASHBOARD_LABEL`` (default: "Django Dashboard")
    Sidebar label and page title of the dashboard; ``None`` or ``""`` hides
    the item. ``..._DASHBOARD_ICON`` (``"grid"``) and ``..._DASHBOARD_ORDER``
    (``9990``) place it.
``WAGTAIL_ADMIN_LANGUAGES`` (default: ``LANGUAGES``)
    Languages of the sidebar language switch (shown with two or more).
``WAGTAIL_DJANGO_ADMIN_SITE`` (default: ``"django.contrib.admin.site"``)
    The ``AdminSite`` shown inside Wagtail (dotted path or instance).
``WAGTAIL_DJANGO_ADMIN_REDIRECT_UNFRAMED`` (default: ``True``)
    Redirect top-level visits of Django admin pages into Wagtail.
``WAGTAIL_DJANGO_ADMIN_FRAME_ANCESTORS_CSP`` (default: ``True``)
    Add ``frame-ancestors 'self'`` to the CSP of Django admin responses.

Look and feel
-------------

The library overrides ``admin/base.html`` and extends Django's own: Django's
admin markup, JavaScript and behaviour are unchanged, and its CSS variables
are mapped to Wagtail's colour tokens (``admin_skin.css``). A project
template extending ``admin/base.html`` keeps working.

Inside Wagtail everything uses Wagtail's look: Wagtail's SVG icons replace
Django's (``admin-icons.js``), labels have no ":" suffix and required
fields get Wagtail's red "*", help text sits below the input, and
related-object popups ("+", edit, delete, lookup) open as Wagtail dialogs
instead of browser windows. The popups keep Django's own protocol
(``window.opener`` / ``dismiss...Popup``), so ModelAdmin code is unaffected.
For this the library also overrides ``admin/includes/fieldset.html``,
``admin/widgets/split_datetime.html``, ``admin/popup_response.html`` and
the ``actions-form`` block of ``admin/actions.html``; projects that override
those templates should compare them with the library's versions.

modeladmin helpers
------------------

``wagtail_django_admin.utils.ActionDateFilterAdminMixin`` adds Django-admin
style bulk actions and date drill-down links (``date_hierarchy``) to a
``wagtail_modeladmin`` ``ModelAdmin``. Import it from admin or wagtail_hooks
modules, not from ``models.py``.

Upgrading a project to this branch
----------------------------------

1. Upgrade the project to Python 3.13+, Django 6.1 and Wagtail 7.4+ first,
   and install ``wagtail-modeladmin`` (``wagtail.contrib.modeladmin`` no
   longer exists: replace it with ``wagtail_modeladmin`` in
   ``INSTALLED_APPS`` and imports).
2. Point the requirement at this branch (see Installation).
3. Add ``WagtailDjangoAdminFrameMiddleware`` (see Usage). Without it Django
   admin pages cannot be framed when ``X_FRAME_OPTIONS = "DENY"`` (the Django
   default); ``manage.py check`` warns (``wagtail_django_admin.W001``).
4. Remove ``django-jet`` leftovers: the library no longer ships jet's static
   files, templates or ``jet_tags``. Remove ``{% load jet_tags %}`` from
   project templates.
5. Templates the library no longer overrides (Django's defaults are used):
   ``wagtailadmin/base.html``, ``admin/actions.html``,
   ``admin/popup_response.html``, ``admin/edit_inline/compact.html``,
   ``rangefilter/date_filter.html``, ``modeladmin/includes/*`` and the copies
   of Django's admin CSS/JS under ``static/admin/``. Projects that extended
   those templates expecting jet markup must adapt.
6. Template tags removed from ``wagtail_admin_tags``:
   ``sidebar_props_respect_lang``, ``sidebar_props`` and ``old_wagtail_menu``
   (Wagtail's own sidebar is used; menu URLs get the current language
   prefix automatically).
7. ``WAGTAIL_ADMIN_DEFAULT_MENU_LANG`` is no longer used: sidebar labels
   follow the user's language.
8. Sidebar changes staff may notice: view-only models are now listed (the
   Django admin index lists them too), and models the user may not open are
   no longer listed.
9. Run ``manage.py check`` and click through the Django admin inside Wagtail.

Development
-----------

.. code:: sh

   make install   # .venv from uv.lock
   make sandbox   # http://127.0.0.1:8002/en/cms/  (admin / admin, editor / editor)
   make check     # lint, bandit, pip-audit, tests with coverage floor
   make tox       # Python 3.13/3.14 x Wagtail 7.4/8 matrix

Set ``WAGTAIL_DJANGO_ADMIN_TEST_DATABASE_URL`` to run the tests on
PostgreSQL or MySQL.
