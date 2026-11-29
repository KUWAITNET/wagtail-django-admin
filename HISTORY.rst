.. :changelog:

History
-------

2.0.0 (unreleased, branch feature/python_django_wagtail_upgrade)
******************************************************************

New stack: Python 3.13 / 3.14, Django 6.1, Wagtail 7.4 LTS and 8.x,
wagtail-modeladmin 2.5+. Older stacks stay on ``main``.

* Django admin pages are shown inside the Wagtail layout through an iframe,
  at Wagtail URLs (``/<wagtail admin>/django/<admin path>``) that follow the
  framed page: refresh, bookmarks, new tabs, Back/Forward, query strings and
  language prefixes work; links to other models, Wagtail pages and the site
  open at top level; an expired session goes to the Wagtail login.
* New ``WagtailDjangoAdminFrameMiddleware``: same-origin framing
  (``X-Frame-Options: SAMEORIGIN``, CSP ``frame-ancestors 'self'``) for
  Django admin responses and redirects of direct ``/django-admin/`` visits
  into Wagtail. System check ``wagtail_django_admin.W001`` if missing.
* Django admin restyled in the Wagtail look by mapping Django's CSS
  variables to Wagtail's tokens: Wagtail theme (light/dark/system), density,
  contrast, RTL, Wagtail-style messages. Replaces the django-jet skin
  (removed with its static files and ``jet_tags``).
* Sidebar built per request: labels in the user's language, current language
  prefix, only models the user may open, Wagtail highlights the active item.
  ``WAGTAIL_ADMIN_CUSTOM_MENU`` keeps its format. Also gives modeladmin and
  other cached sidebar URLs the current language prefix.
* "Django Dashboard" sidebar item for the Django admin index, with a
  configurable label (also the dashboard title), icon and order
  (``WAGTAIL_DJANGO_ADMIN_DASHBOARD_LABEL`` / ``_ICON`` / ``_ORDER``). The
  dashboard uses the full width: a grid of app cards and a recent-actions
  panel.
* Change list filters styled like Wagtail's listing filters (collapsible
  sections, radio-style choices, Wagtail buttons); date drill-down links as
  Wagtail pills.
* Everything inside the frame in Wagtail's style: Wagtail SVG icons replace
  Django's icons (related-object links, add/change/delete/view links,
  booleans, date/time shortcuts, filter_horizontal, sorting, inline
  delete); field labels without the ":" suffix and with Wagtail's red "*";
  help text below the input; related-object popups open as Wagtail dialogs
  (Django's opener/dismiss protocol is kept); date/time pickers without a
  dimmed backdrop. Overrides ``admin/includes/fieldset.html``,
  ``admin/widgets/split_datetime.html``, ``admin/actions.html`` (block
  only) and ``admin/popup_response.html``.
* Arabic translations for the library's own strings.
* Language switch is a sidebar item (was an injected image); it keeps the
  page the user is on and works without a Referer. Fixed a crash on Django
  4.0+ (``LANGUAGE_SESSION_KEY`` was removed).
* No more global overrides of Wagtail's ``wagtailadmin/base.html``, Django's
  admin templates/static files, django-admin-rangefilter's template or
  modeladmin's ``includes``: the library's modeladmin templates are used only
  by its own index views.
* ``ActionDateFilterAdminMixin``: works with Django 6 "delete selected"
  (``log_deletions``, ``delete_confirmation_max_display``), loads existing
  admin JS files, accessible confirmation dialog, Wagtail-themed date links.
  ``wagtail_django_admin.utils`` no longer imports wagtail_modeladmin at
  import time (crashed Wagtail 8 start-up from ``models.py``).
* ``WagtailDjangoAdminLanguageMiddleware`` no longer crashes on unknown URLs,
  stores the request in a context variable (ASGI-safe) and saves the user's
  preferred language only when it changes.
* Removed ``mark_safe`` from ``TabularPermissionsWidget``.
* Packaging: ``pyproject.toml`` (PEP 621), ``uv.lock``, Makefile gates (ruff,
  bandit, pip-audit, coverage floor), tox matrix, pytest suite and a runnable
  sandbox project.

0.1.0 (2021-06-15)
******************

* First release on PyPI.
