/*
 * Runs on every Django admin page (loaded by admin/base.html).
 *
 * Inside the Wagtail frame it tells the parent page (postMessage, same
 * origin only) where the frame is, its title, breadcrumbs and height, and
 * sends links that leave the current model to the top-level window.
 * Outside the frame it moves the page into Wagtail when the server could
 * not (browsers without Fetch Metadata headers).
 */
(function () {
  'use strict';

  var configElement = document.getElementById('wagtail-django-admin-config');
  if (!configElement) {
    return;
  }
  var config = JSON.parse(configElement.textContent);
  var SOURCE = 'wagtail-django-admin';
  var framed = window.top !== window.self;
  var params = new URLSearchParams(window.location.search);
  var isPopup = params.has('_popup') || params.has('_to_field');

  function relativeAdminPath(url) {
    return url.pathname.indexOf(config.adminRoot) === 0
      ? url.pathname.slice(config.adminRoot.length)
      : null;
  }

  function toFrameUrl(url) {
    var relative = relativeAdminPath(url);
    if (relative === null) {
      return url.href;
    }
    return config.frameRoot + relative + url.search + url.hash;
  }

  // Pages that belong together in one frame: same app and model
  // (``<app>/<model>/...``). Anything else is a new Wagtail page.
  function scopeOf(relative) {
    return relative.split('/').slice(0, 2).join('/');
  }

  function isLoginPage() {
    return document.body.classList.contains('login');
  }

  if (!framed) {
    var relative = relativeAdminPath(window.location);
    if (
      config.canUseWagtail &&
      config.redirectUnframed &&
      !config.stayTopLevel &&
      !isPopup &&
      !window.opener &&
      relative !== null
    ) {
      window.location.replace(toFrameUrl(new URL(window.location.href)));
    }
    return;
  }

  var parentWindow = window.parent;
  var sameOrigin;
  try {
    sameOrigin = parentWindow.location.origin === window.location.origin;
  } catch (error) {
    sameOrigin = false;
  }
  if (!sameOrigin) {
    return;
  }

  // Related-object popups as Wagtail dialogs (frame-parent.js). Django opens
  // them with window.open() and talks to them through window.opener /
  // win.close(); the dialog host provides both, so Django's code is
  // unchanged. Without the host, popups stay browser windows.
  var popupHost = null;
  try {
    popupHost = window.top.wagtailDjangoAdminPopups || null;
  } catch (error) {
    popupHost = null;
  }
  if (popupHost) {
    var nativeOpen = window.open;
    window.open = function (url, name, features) {
      var target = url ? new URL(String(url), window.location.href) : null;
      var isAdminPopup =
        target &&
        target.origin === window.location.origin &&
        (target.searchParams.has('_popup') || /height=/.test(String(features || '')));
      if (!isAdminPopup) {
        return nativeOpen.apply(window, arguments);
      }
      return popupHost.open(target.href, name || '', window);
    };
    if (popupHost.openerOf(window)) {
      // This page is shown in a popup dialog.
      window.opener = popupHost.openerOf(window);
      window.close = function () {
        popupHost.close(window);
      };
      document.documentElement.classList.add('wda-popup');
      return; // no frame syncing for popup pages
    }
  }
  if (isPopup) {
    return;
  }

  function post(message) {
    message.source = SOURCE;
    parentWindow.postMessage(message, window.location.origin);
  }

  function breadcrumbs() {
    var items = [];
    var nodes = Array.prototype.slice.call(document.querySelectorAll('ol.breadcrumbs > li'));
    nodes.forEach(function (node, index) {
      var link = node.querySelector('a[href]');
      var label = node.textContent.replace(/\s+/g, ' ').trim();
      if (!label) {
        return;
      }
      if (index === 0 && link && relativeAdminPath(new URL(link.href)) === '') {
        return; // Django admin "Home": Wagtail has its own dashboard
      }
      items.push({
        label: label,
        url: link && index < nodes.length - 1 ? toFrameUrl(new URL(link.href)) : null,
      });
    });
    if (!items.length && (config.title || document.title)) {
      items.push({ label: config.title || document.title, url: null });
    }
    return items;
  }

  function contentHeight() {
    var body = document.body;
    var style = window.getComputedStyle(body);
    return Math.ceil(
      body.getBoundingClientRect().height +
        parseFloat(style.marginTop) +
        parseFloat(style.marginBottom),
    );
  }

  // Short change lists: push the footer (pagination, list-edit Save) to the
  // bottom of the visible area, like a Wagtail listing. The space is added
  // above the footer only when the page is shorter than the screen.
  var viewportHeight = 0;
  var footerGap = 0;
  function fillViewport() {
    var footer = document.querySelector('#changelist .changelist-footer, #changelist .paginator');
    if (!footer || !viewportHeight) {
      return;
    }
    var natural = contentHeight() - footerGap;
    var gap = Math.max(0, Math.floor(viewportHeight - natural));
    if (gap !== footerGap) {
      footerGap = gap;
      footer.style.marginTop = gap ? gap + 'px' : '';
    }
  }

  var lastHeight = 0;
  var growth = [];
  function reportHeight() {
    fillViewport();
    var height = contentHeight();
    if (height > lastHeight && lastHeight) {
      // An element sized in viewport units (vh) grows with the frame, which
      // grows with the page: stop following it instead of growing forever.
      var now = Date.now();
      growth = growth.filter(function (time) { return now - time < 2000; });
      growth.push(now);
      if (growth.length > 30) {
        if (window.console) {
          window.console.warn('wagtail-django-admin: frame height keeps growing; stopped resizing.');
        }
        return;
      }
    }
    if (height !== lastHeight) {
      lastHeight = height;
      post({ type: 'resize', height: height });
    }
  }

  function reportLocation() {
    if (isLoginPage()) {
      // The session expired: the admin's login page carries the page the
      // user was going to in ?next=.
      post({ type: 'login', next: params.get('next') || '' });
      return;
    }
    post({
      type: 'navigated',
      path: window.location.pathname,
      search: window.location.search,
      hash: window.location.hash,
      title: config.title || document.title,
      breadcrumbs: breadcrumbs(),
    });
  }

  function leaveFrame(url) {
    window.top.location.href = url;
  }

  // Links: stay in the frame for the same app/model, otherwise navigate the
  // whole window (to the Wagtail URL for other admin pages). Runs after the
  // admin's own handlers (popups, actions) and respects preventDefault().
  window.addEventListener('click', function (event) {
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return;
    }
    var link = event.target.closest ? event.target.closest('a[href]') : null;
    if (!link || link.hasAttribute('download')) {
      return;
    }
    var target = (link.getAttribute('target') || '').toLowerCase();
    if (target && target !== '_self') {
      return;
    }
    var href = link.getAttribute('href');
    if (!href || href.charAt(0) === '#' || /^(javascript|mailto|tel):/i.test(href)) {
      return;
    }
    var url = new URL(link.href, window.location.href);
    var targetPath = url.origin === window.location.origin ? relativeAdminPath(url) : null;
    if (targetPath === null || /^r\//.test(targetPath) || link.classList.contains('viewsitelink')) {
      // Another site, a Wagtail page, a media file or "View on site".
      event.preventDefault();
      leaveFrame(url.href);
      return;
    }
    var currentPath = relativeAdminPath(window.location);
    if (scopeOf(targetPath) !== scopeOf(currentPath)) {
      event.preventDefault();
      leaveFrame(toFrameUrl(url));
    }
  });

  // The parent says how much of the screen the frame has (see frame-parent.js).
  window.addEventListener('message', function (event) {
    var data = event.data;
    if (
      event.origin !== window.location.origin ||
      event.source !== parentWindow ||
      !data ||
      data.source !== SOURCE ||
      data.type !== 'viewport' ||
      typeof data.height !== 'number'
    ) {
      return;
    }
    viewportHeight = data.height;
    fillViewport();
  });

  // Django's logout form submits to the admin; log out of the whole window.
  document.addEventListener('submit', function (event) {
    var form = event.target;
    if (form && form.id === 'logout-form') {
      form.target = '_top';
    }
  });

  function start() {
    reportLocation();
    reportHeight();
    if (window.ResizeObserver) {
      new ResizeObserver(reportHeight).observe(document.body);
    } else {
      window.setInterval(reportHeight, 500);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
  // Back/forward cache: the page is shown again without a new load.
  window.addEventListener('pageshow', function (event) {
    if (event.persisted) {
      lastHeight = 0;
      reportLocation();
      reportHeight();
    }
  });
})();
