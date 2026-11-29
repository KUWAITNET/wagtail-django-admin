/*
 * Django admin icons -> Wagtail icons.
 *
 * Django draws its icons as <img> files and CSS background images. This
 * replaces each one with the matching icon from Wagtail's SVG sprite
 * (loaded by admin/base.html), so icons look like Wagtail's and follow the
 * theme colours. Runs on load and on DOM changes (new inline rows, the
 * date/time pickers, filter_horizontal widgets built by JavaScript).
 */
(function () {
  'use strict';

  var SVG_NS = 'http://www.w3.org/2000/svg';
  var rtl = document.documentElement.dir === 'rtl';

  function icon(name, extraClass) {
    var svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('class', 'icon icon-' + name + ' wda-icon' + (extraClass ? ' ' + extraClass : ''));
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('focusable', 'false');
    var use = document.createElementNS(SVG_NS, 'use');
    use.setAttribute('href', '#icon-' + name);
    svg.appendChild(use);
    return svg;
  }

  // Elements whose Django icon is a CSS background image: the Wagtail icon
  // is added in front of the content and the background is removed
  // (.wda-iconized in admin_skin.css).
  var BACKGROUND_ICONS = [
    ['.object-tools a.addlink', 'plus'],
    ['.object-tools a.historylink', 'history'],
    ['.object-tools a.viewsitelink', 'link-external'],
    ['a.addlink', 'plus'],
    ['a.changelink, a.inlinechangelink', 'edit'],
    ['a.viewlink, a.inlineviewlink', 'view'],
    ['a.hidelink', 'no-view'],
    ['ul.actionlist li.addlink', 'plus'],
    ['ul.actionlist li.changelink', 'edit'],
    ['ul.actionlist li.deletelink', 'bin'],
    ['a.related-lookup', 'search'],
    ['.datetimeshortcuts .date-icon', 'calendar'],
    ['.datetimeshortcuts .clock-icon', 'time'],
    ['.selector .search-label-icon', 'search'],
    ['.selector .help-icon', 'help'],
    ['a.inline-deletelink', 'bin'],
    ['.sortoptions a.sortremove', 'cross'],
    ['.sortoptions a.toggle.ascending', 'arrow-up'],
    ['.sortoptions a.toggle.descending', 'arrow-down'],
  ];

  // Icon-only controls whose text is hidden by Django (text-indent).
  var ICON_ONLY = [
    ['.selector-add', function (el) {
      return el.closest('.stacked') ? 'arrow-down' : rtl ? 'arrow-left' : 'arrow-right';
    }],
    ['.selector-remove', function (el) {
      return el.closest('.stacked') ? 'arrow-up' : rtl ? 'arrow-right' : 'arrow-left';
    }],
    ['.calendarnav-previous', function () { return rtl ? 'arrow-right' : 'arrow-left'; }],
    ['.calendarnav-next', function () { return rtl ? 'arrow-left' : 'arrow-right'; }],
  ];

  // <img> icons, by file name.
  var IMAGE_ICONS = [
    ['icon-changelink.svg', 'edit'],
    ['icon-addlink.svg', 'plus'],
    ['icon-deletelink.svg', 'bin'],
    ['icon-viewlink.svg', 'view'],
    ['icon-hidelink.svg', 'no-view'],
    ['icon-yes.svg', 'success', 'wda-icon--positive'],
    ['icon-no.svg', 'error', 'wda-icon--critical'],
    ['icon-unknown.svg', 'help', 'wda-icon--meta'],
    ['icon-alert.svg', 'warning', 'wda-icon--warning'],
    ['search.svg', 'search'],
    ['icon-calendar.svg', 'calendar'],
    ['icon-clock.svg', 'time'],
  ];

  // "a, b" -> "a:not(.wda-iconized), b:not(.wda-iconized)"
  function notDone(selector) {
    return selector
      .split(',')
      .map(function (part) {
        return part.trim() + ':not(.wda-iconized)';
      })
      .join(', ');
  }

  function iconize(root) {
    BACKGROUND_ICONS.forEach(function (rule) {
      root.querySelectorAll(notDone(rule[0])).forEach(function (el) {
        if (el.closest('.submit-row')) {
          return; // the Delete button of the save bar has no icon in Wagtail
        }
        el.classList.add('wda-iconized');
        el.insertBefore(icon(rule[1]), el.firstChild);
      });
    });

    ICON_ONLY.forEach(function (rule) {
      root.querySelectorAll(notDone(rule[0])).forEach(function (el) {
        el.classList.add('wda-iconized', 'wda-icon-only');
        if (!el.getAttribute('aria-label') && !el.getAttribute('title')) {
          el.setAttribute('aria-label', el.textContent.trim());
        }
        el.appendChild(icon(rule[1](el)));
      });
    });

    root.querySelectorAll('img[src*="/admin/img/"]:not(.wda-replaced)').forEach(function (img) {
      var src = img.getAttribute('src') || '';
      for (var i = 0; i < IMAGE_ICONS.length; i += 1) {
        var file = IMAGE_ICONS[i][0];
        if (src.slice(-file.length - 1) === '/' + file) {
          var svg = icon(IMAGE_ICONS[i][1], IMAGE_ICONS[i][2]);
          var label = img.getAttribute('alt');
          if (label) {
            svg.removeAttribute('aria-hidden');
            svg.setAttribute('role', 'img');
            svg.setAttribute('aria-label', label);
          }
          img.classList.add('wda-replaced');
          img.replaceWith(svg);
          break;
        }
      }
    });

    // "Clear all filters" uses a ✖ character.
    root.querySelectorAll('#changelist-filter-clear a > span:not(.wda-iconized)').forEach(function (span) {
      if (span.textContent.trim() === '✖') {
        span.classList.add('wda-iconized');
        span.textContent = '';
        span.appendChild(icon('cross'));
      }
    });

    // Labels printed by templates that bypass the admin field template
    // (e.g. password change forms): drop the trailing ":" like Wagtail.
    root.querySelectorAll('form label:not(.wda-label-done), form legend:not(.wda-label-done)').forEach(function (label) {
      label.classList.add('wda-label-done');
      var last = label.lastChild;
      if (last && last.nodeType === 3 && /[:\uff1a]\s*$/.test(last.nodeValue)) {
        last.nodeValue = last.nodeValue.replace(/\s*[:\uff1a]\s*$/, '');
      }
    });

    // Errors get Wagtail's warning icon.
    root.querySelectorAll(notDone('ul.errorlist > li, p.errornote')).forEach(function (el) {
      el.classList.add('wda-iconized');
      el.insertBefore(icon('warning', 'wda-icon--critical'), el.firstChild);
    });
  }

  var pending = false;
  function schedule() {
    if (pending) {
      return;
    }
    pending = true;
    window.setTimeout(function () {
      pending = false;
      iconize(document);
    }, 0);
  }

  function start() {
    iconize(document);
    new MutationObserver(function (mutations) {
      for (var i = 0; i < mutations.length; i += 1) {
        if (mutations[i].addedNodes.length) {
          schedule();
          return;
        }
      }
    }).observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
