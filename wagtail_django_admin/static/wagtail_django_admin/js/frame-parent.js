/*
 * Wagtail page that frames a Django admin page (frame.html).
 *
 * Listens to frame-child.js (same-origin postMessage only) and keeps the
 * browser URL, title, breadcrumbs and iframe height in step with the page
 * shown in the frame.
 *
 * History: navigations inside an iframe already create browser history
 * entries, so Back/Forward move the frame by themselves. The parent only
 * rewrites its own URL (history.replaceState) after each frame load, so
 * the address bar always shows the Wagtail URL of the frame's page and no
 * duplicate entries are created.
 */
(function () {
  'use strict';

  var SOURCE = 'wagtail-django-admin';
  var root = document.querySelector('[data-wda-frame]');
  if (!root) {
    return;
  }
  var iframe = root.querySelector('iframe');
  var adminRoot = root.dataset.adminRoot;
  var frameRoot = root.dataset.frameRoot;
  var loginUrl = root.dataset.loginUrl;
  var titleSuffix = (function () {
    var index = document.title.lastIndexOf(' - ');
    return index === -1 ? '' : document.title.slice(index);
  })();

  var breadcrumbsContainer = document.querySelector('[data-wda-breadcrumbs]');
  var templateRoot = document.querySelector('[data-wda-breadcrumbs-template]');
  var templateItems = templateRoot ? templateRoot.content.querySelectorAll('ol > li') : [];
  var linkItemTemplate = templateItems[0];
  var currentItemTemplate = templateItems[templateItems.length - 1];

  // Wagtail scrolls its <main> element, not the window.
  function scrollToTop() {
    var scroller = document.getElementById('main');
    if (scroller && scroller.scrollHeight > scroller.clientHeight) {
      scroller.scrollTop = 0;
    }
    window.scrollTo(0, 0);
  }

  function frameUrlFor(path, search, hash) {
    if (path.indexOf(adminRoot) !== 0) {
      return null;
    }
    return frameRoot + path.slice(adminRoot.length) + (search || '') + (hash || '');
  }

  function renderBreadcrumbs(items) {
    if (!breadcrumbsContainer || !linkItemTemplate) {
      return;
    }
    var wrapper = breadcrumbsContainer.querySelector('[data-w-breadcrumbs]');
    var list = breadcrumbsContainer.querySelector('ol');
    if (!wrapper || !list) {
      return;
    }
    list.textContent = '';
    items.forEach(function (item, index) {
      var last = index === items.length - 1;
      var node = (last || !item.url ? currentItemTemplate : linkItemTemplate).cloneNode(true);
      var label = node.querySelector('a, div');
      label.textContent = item.label;
      if (label.tagName === 'A') {
        label.setAttribute('href', item.url);
      }
      if (last) {
        var arrow = node.querySelector('svg');
        if (arrow) {
          arrow.remove();
        }
        node.classList.add('w-font-bold');
      } else {
        node.classList.remove('w-font-bold');
        if (!node.querySelector('svg') && linkItemTemplate.querySelector('svg')) {
          node.appendChild(linkItemTemplate.querySelector('svg').cloneNode(true));
        }
      }
      list.appendChild(node);
    });
    wrapper.hidden = items.length === 0;
  }

  // The sidebar language switch links to the page it was rendered on; the
  // frame may have moved since. Wagtail's sidebar re-renders its links, so
  // set the current page when the link is clicked instead of rewriting it.
  document.addEventListener(
    'click',
    function (event) {
      var link = event.target.closest ? event.target.closest('a[href*="switch-lang/"]') : null;
      if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey) {
        return;
      }
      var target = new URL(link.href, window.location.href);
      target.searchParams.set(
        'next',
        window.location.pathname + window.location.search + window.location.hash,
      );
      // The sidebar (React) navigates on its own click handler: stop the
      // event before it gets there.
      event.preventDefault();
      event.stopPropagation();
      window.location.href = target.pathname + target.search;
    },
    true,
  );

  function onNavigated(data) {
    var url = frameUrlFor(data.path, data.search, data.hash);
    if (url && url !== window.location.pathname + window.location.search + window.location.hash) {
      window.history.replaceState(window.history.state, '', url);
      scrollToTop();
    }
    if (data.title) {
      document.title = data.title + titleSuffix;
      iframe.title = data.title;
      var heading = document.querySelector('[data-wda-title]');
      if (heading) {
        heading.textContent = data.title;
      }
    }
    if (Array.isArray(data.breadcrumbs)) {
      renderBreadcrumbs(data.breadcrumbs);
    }
    root.classList.add('wda-frame--loaded');
  }

  // Tell the framed page how much of the screen it has, so short pages can
  // fill it (e.g. keep a change list's pagination at the bottom). A fixed
  // pixel value, never the frame's own height, so it cannot feed back.
  function sendViewport() {
    if (!iframe.contentWindow) {
      return;
    }
    var scroller = document.getElementById('main') || document.documentElement;
    var frameBox = iframe.getBoundingClientRect();
    var top = frameBox.top - scroller.getBoundingClientRect().top + scroller.scrollTop;
    // Space the page keeps below the frame (Wagtail's bottom padding).
    var content = iframe.closest('.content');
    var below = content ? parseFloat(window.getComputedStyle(content).paddingBottom) || 0 : 0;
    var height = Math.max(0, Math.floor(scroller.clientHeight - top - below));
    // Every framed page is at least as tall as the visible area (room for
    // the admin's date/time pickers on short pages), never more.
    iframe.style.minHeight = height + 'px';
    iframe.contentWindow.postMessage(
      { source: SOURCE, type: 'viewport', height: height },
      window.location.origin,
    );
  }
  window.addEventListener('resize', sendViewport);

  window.addEventListener('message', function (event) {
    if (event.origin !== window.location.origin || event.source !== iframe.contentWindow) {
      return;
    }
    var data = event.data;
    if (!data || typeof data !== 'object' || data.source !== SOURCE) {
      return;
    }
    if (data.type === 'navigated') {
      onNavigated(data);
      sendViewport();
    } else if (data.type === 'resize' && typeof data.height === 'number') {
      iframe.style.height = Math.max(0, Math.ceil(data.height)) + 'px';
    } else if (data.type === 'login') {
      // The session expired: log in again in the whole window and come back.
      var wanted = typeof data.next === 'string' ? data.next.split('?') : [''];
      var next =
        (wanted[0] && frameUrlFor(wanted[0], wanted[1] ? '?' + wanted.slice(1).join('?') : '')) ||
        window.location.pathname + window.location.search + window.location.hash;
      window.location.href = loginUrl + '?next=' + encodeURIComponent(next);
    }
  });
})();
