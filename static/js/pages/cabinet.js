/* ===== Quantix · personal cabinet interactions ===== */
(function () {
  'use strict';

  // Hide reveal targets only once the script is actually running. If anything
  // below fails, the fail-safe at the bottom brings all content back.
  document.documentElement.classList.add('cab-js');

  var reduceMotionQuery = window.matchMedia
    ? window.matchMedia('(prefers-reduced-motion: reduce)')
    : null;

  function animationsOff() {
    return (
      (reduceMotionQuery && reduceMotionQuery.matches) ||
      document.documentElement.getAttribute('data-animations-off') === '1'
    );
  }

  function formatNumber(value) {
    var number = Math.round(value);
    return String(number).replace(/\B(?=(\d{3})+(?!\d))/g, '\u202f');
  }

  function init() {
    var root = document.documentElement;
    var tabsNav = document.querySelector('[data-cab-tabs]');
    var ink = document.querySelector('[data-cab-ink]');
    var tabs = tabsNav
      ? Array.prototype.slice.call(tabsNav.querySelectorAll('[data-cab-tab]'))
      : [];
    var panels = Array.prototype.slice.call(
      document.querySelectorAll('[data-cab-panel]')
    );

    initAvatarEasterEgg();

    // -----------------------------------------------------------------
    // Reveal on scroll
    // -----------------------------------------------------------------
    var revealItems = Array.prototype.slice.call(
      document.querySelectorAll('.cab-reveal')
    );
    var revealObserver = null;

    function revealNow(element) {
      element.classList.add('is-in');
    }

    if (animationsOff() || !('IntersectionObserver' in window)) {
      revealItems.forEach(revealNow);
    } else {
      revealObserver = new IntersectionObserver(
        function (entries, observer) {
          entries.forEach(function (entry) {
            if (!entry.isIntersecting) return;
            revealNow(entry.target);
            observer.unobserve(entry.target);
          });
        },
        { threshold: 0.1, rootMargin: '0px 0px -36px 0px' }
      );
      revealItems.forEach(function (element) {
        revealObserver.observe(element);
      });
    }

    // -----------------------------------------------------------------
    // Count-up numbers
    // -----------------------------------------------------------------
    var counters = Array.prototype.slice.call(
      document.querySelectorAll('[data-count]')
    );

    function animateCounter(element) {
      if (element.dataset.countDone === '1') return;
      element.dataset.countDone = '1';

      var target = parseFloat(element.dataset.count || '0');
      if (!isFinite(target)) target = 0;

      if (animationsOff() || target === 0) {
        element.textContent = formatNumber(target);
        return;
      }

      var duration = 1150;
      var started = null;

      function step(timestamp) {
        if (started === null) started = timestamp;
        var progress = Math.min(1, (timestamp - started) / duration);
        var eased = 1 - Math.pow(1 - progress, 3);
        element.textContent = formatNumber(target * eased);
        if (progress < 1) {
          window.requestAnimationFrame(step);
        } else {
          element.textContent = formatNumber(target);
        }
      }

      window.requestAnimationFrame(step);
    }

    if ('IntersectionObserver' in window) {
      var counterObserver = new IntersectionObserver(
        function (entries, observer) {
          entries.forEach(function (entry) {
            if (!entry.isIntersecting) return;
            animateCounter(entry.target);
            observer.unobserve(entry.target);
          });
        },
        { threshold: 0.35 }
      );
      counters.forEach(function (counter) {
        counterObserver.observe(counter);
      });
    } else {
      counters.forEach(animateCounter);
    }

    // -----------------------------------------------------------------
    // Level ring: draw from empty to the server-computed offset
    // -----------------------------------------------------------------
    var ring = document.querySelector('[data-ring]');
    if (ring && !animationsOff()) {
      var computed = window.getComputedStyle(ring);
      var targetOffset = parseFloat(computed.strokeDashoffset);
      if (!isFinite(targetOffset)) {
        targetOffset = parseFloat(ring.style.strokeDashoffset) || 0;
      }
      var circumference = 327;
      ring.style.strokeDashoffset = circumference + 'px';
      // Force the browser to register the starting point before animating.
      void ring.getBoundingClientRect();
      window.requestAnimationFrame(function () {
        window.requestAnimationFrame(function () {
          ring.style.strokeDashoffset = targetOffset + 'px';
        });
      });
    }

    // -----------------------------------------------------------------
    // Card cursor glow
    // -----------------------------------------------------------------
    if (!animationsOff()) {
      Array.prototype.forEach.call(
        document.querySelectorAll('.cab-card'),
        function (card) {
          var frame = 0;
          var nextX = 0;
          var nextY = 0;

          card.addEventListener('pointermove', function (event) {
            if (event.pointerType === 'touch') return;
            var rect = card.getBoundingClientRect();
            nextX = event.clientX - rect.left;
            nextY = event.clientY - rect.top;
            if (frame) return;
            frame = window.requestAnimationFrame(function () {
              card.style.setProperty('--mx', nextX + 'px');
              card.style.setProperty('--my', nextY + 'px');
              frame = 0;
            });
          });

          card.addEventListener('pointerleave', function () {
            if (frame) {
              window.cancelAnimationFrame(frame);
              frame = 0;
            }
            card.style.setProperty('--mx', '50%');
            card.style.setProperty('--my', '50%');
          });
        }
      );
    }

    // -----------------------------------------------------------------
    // Tabs, deep links and the sliding ink
    // -----------------------------------------------------------------
    var tabNames = tabs.map(function (tab) {
      return tab.dataset.cabTab;
    });
    var currentTab = null;

    function panelFor(name) {
      for (var i = 0; i < panels.length; i += 1) {
        if (panels[i].dataset.cabPanel === name) return panels[i];
      }
      return null;
    }

    function moveInk(animate) {
      if (!tabsNav || !ink) return;
      var active = null;
      for (var i = 0; i < tabs.length; i += 1) {
        if (tabs[i].classList.contains('is-active')) {
          active = tabs[i];
          break;
        }
      }
      if (!active) {
        ink.style.width = '0px';
        return;
      }

      if (!animate) ink.style.transition = 'none';
      ink.style.width = active.offsetWidth + 'px';
      ink.style.transform = 'translateX(' + active.offsetLeft + 'px)';
      if (!animate) {
        void ink.offsetWidth;
        ink.style.transition = '';
      }
    }

    function scrollTabIntoView(tab, smooth) {
      if (!tabsNav || tabsNav.scrollWidth <= tabsNav.clientWidth) return;
      var left =
        tab.offsetLeft - (tabsNav.clientWidth - tab.offsetWidth) / 2;
      if (left < 0) left = 0;
      if (tabsNav.scrollTo) {
        tabsNav.scrollTo({
          left: left,
          behavior: smooth && !animationsOff() ? 'smooth' : 'auto',
        });
      } else {
        tabsNav.scrollLeft = left;
      }
    }

    function scrollPanelIntoView(panel) {
      if (!panel) return;
      // The site header is fixed, so a panel scrolled to the very top would
      // hide its heading underneath it.
      var topLimit = 96;
      if (panel.getBoundingClientRect().top < topLimit) {
        if (panel.scrollIntoView) {
          panel.scrollIntoView({
            behavior: animationsOff() ? 'auto' : 'smooth',
            block: 'start',
          });
        }
      }
    }

    function writeHash(name) {
      if (!window.history || !window.history.replaceState) return;
      var next = '#' + name;
      if (window.location.hash === next) return;
      window.history.replaceState(
        null,
        '',
        window.location.pathname + window.location.search + next
      );
    }

    function activateTab(name, options) {
      options = options || {};
      if (!name || tabNames.indexOf(name) === -1) return;
      var alreadyActive = currentTab === name;

      tabs.forEach(function (tab) {
        var active = tab.dataset.cabTab === name;
        tab.classList.toggle('is-active', active);
        tab.setAttribute('aria-selected', active ? 'true' : 'false');
        tab.tabIndex = active ? 0 : -1;
      });

      panels.forEach(function (panel) {
        var active = panel.dataset.cabPanel === name;
        panel.hidden = !active;
        panel.classList.toggle('is-active', active);
      });

      currentTab = name;

      var activeTab = tabs[tabNames.indexOf(name)];
      var panel = panelFor(name);

      window.requestAnimationFrame(function () {
        moveInk(alreadyActive === false);
        scrollTabIntoView(activeTab, !alreadyActive);
      });

      if (options.updateHash !== false) writeHash(name);
      if (options.focus && activeTab) {
        activeTab.focus({ preventScroll: true });
      }
      if (options.scroll && !alreadyActive) {
        scrollPanelIntoView(panel);
      }

      // Panels start as display:none, so their reveal observer callbacks only
      // run after the panel becomes visible. Kick the ones already in view in
      // case the browser batches the intersection update.
      if (panel) {
        window.requestAnimationFrame(function () {
          Array.prototype.forEach.call(
            panel.querySelectorAll('.cab-reveal:not(.is-in)'),
            function (element) {
              var rect = element.getBoundingClientRect();
              if (rect.top < window.innerHeight && rect.bottom > 0) {
                revealNow(element);
              }
            }
          );
        });
      }
    }

    if (tabsNav && tabs.length) {
      tabs.forEach(function (tab, index) {
        tab.addEventListener('click', function () {
          activateTab(tab.dataset.cabTab, { scroll: true });
        });

        tab.addEventListener('keydown', function (event) {
          var nextIndex = null;
          if (event.key === 'ArrowRight' || event.key === 'ArrowDown') {
            nextIndex = (index + 1) % tabs.length;
          } else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') {
            nextIndex = (index - 1 + tabs.length) % tabs.length;
          } else if (event.key === 'Home') {
            nextIndex = 0;
          } else if (event.key === 'End') {
            nextIndex = tabs.length - 1;
          }
          if (nextIndex === null) return;
          event.preventDefault();
          activateTab(tabs[nextIndex].dataset.cabTab, {
            focus: true,
            scroll: true,
          });
        });
      });

      Array.prototype.forEach.call(
        document.querySelectorAll('[data-cab-goto]'),
        function (button) {
          button.addEventListener('click', function () {
            activateTab(button.dataset.cabGoto, {
              focus: true,
              scroll: true,
            });
          });
        }
      );

      var initialName = window.location.hash
        ? decodeURIComponent(window.location.hash.slice(1))
        : '';
      var initialTab = tabNames.indexOf(initialName) !== -1 ? initialName : null;
      var markupActive = tabs.filter(function (tab) {
        return tab.classList.contains('is-active');
      })[0];
      if (!markupActive) {
        var firstPanel = panels.filter(function (panel) {
          return panel.classList.contains('is-active');
        })[0];
        if (firstPanel) initialTab = firstPanel.dataset.cabPanel;
      }

      activateTab(initialTab || (markupActive && markupActive.dataset.cabTab) || tabNames[0], {
        updateHash: false,
        scroll: false,
      });

      window.addEventListener('hashchange', function () {
        var name = decodeURIComponent(window.location.hash.slice(1));
        if (tabNames.indexOf(name) !== -1) {
          activateTab(name, { updateHash: false, scroll: true });
        }
      });

      window.addEventListener('resize', function () {
        moveInk(false);
      });

      if ('ResizeObserver' in window) {
        var inkObserver = new ResizeObserver(function () {
          moveInk(false);
        });
        inkObserver.observe(tabsNav);
        tabs.forEach(function (tab) {
          inkObserver.observe(tab);
        });
      }

      if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(function () {
          moveInk(false);
        });
      }

      window.addEventListener('load', function () {
        moveInk(false);
      });

      // The ink must exist before the first paint of the active state.
      window.requestAnimationFrame(function () {
        moveInk(false);
      });
    }

    // -----------------------------------------------------------------
    // History: kind filter, search and progressive loading
    // -----------------------------------------------------------------
    var historyList = document.querySelector('[data-history-list]');
    if (historyList) {
      var historyItems = Array.prototype.slice.call(
        historyList.querySelectorAll('[data-kind]')
      );
      var historyFilters = Array.prototype.slice.call(
        document.querySelectorAll('[data-history-filter]')
      );
      var historySearch = document.querySelector('[data-history-search]');
      var historyMore = document.querySelector('[data-history-more]');
      var historyEmpty = document.querySelector('[data-history-empty]');
      var historyLimit = parseInt(historyList.dataset.limit || '10', 10);
      if (!isFinite(historyLimit) || historyLimit < 1) historyLimit = 10;
      var historyKind = 'all';
      var historyQuery = '';
      var historyShown = historyLimit;

      function renderHistory(resetLimit) {
        if (resetLimit) historyShown = historyLimit;
        var matched = 0;
        var visible = 0;

        historyItems.forEach(function (item) {
          var kindMatches =
            historyKind === 'all' || item.dataset.kind === historyKind;
          var searchMatches =
            !historyQuery ||
            (item.dataset.search || '').indexOf(historyQuery) !== -1;
          if (!kindMatches || !searchMatches) {
            item.hidden = true;
            return;
          }
          matched += 1;
          if (visible < historyShown) {
            item.hidden = false;
            visible += 1;
          } else {
            item.hidden = true;
          }
        });

        historyList.hidden = matched === 0;
        if (historyEmpty) historyEmpty.hidden = matched !== 0;
        if (historyMore) historyMore.hidden = matched <= historyShown;
      }

      historyFilters.forEach(function (button) {
        button.addEventListener('click', function () {
          historyKind = button.dataset.historyFilter || 'all';
          historyFilters.forEach(function (other) {
            var active = other === button;
            other.classList.toggle('is-active', active);
            other.setAttribute('aria-pressed', active ? 'true' : 'false');
          });
          renderHistory(true);
        });
      });

      if (historySearch) {
        historySearch.addEventListener('input', function () {
          historyQuery = historySearch.value
            .toLowerCase()
            .replace(/\s+/g, ' ')
            .trim();
          renderHistory(true);
        });
      }

      if (historyMore) {
        historyMore.addEventListener('click', function () {
          historyShown += historyLimit;
          renderHistory(false);
        });
      }

      renderHistory(true);
    }

    // -----------------------------------------------------------------
    // Achievements: earned / locked filter
    // -----------------------------------------------------------------
    var achievementGrid = document.querySelector('[data-ach-grid]');
    if (achievementGrid) {
      var achievementCards = Array.prototype.slice.call(
        achievementGrid.querySelectorAll('[data-ach-state]')
      );
      var achievementFilters = Array.prototype.slice.call(
        document.querySelectorAll('[data-ach-filter]')
      );
      var achievementEmpty = document.querySelector('[data-ach-empty]');

      function renderAchievements(state) {
        var visible = 0;
        achievementCards.forEach(function (card) {
          var show = state === 'all' || card.dataset.achState === state;
          card.hidden = !show;
          if (show) visible += 1;
        });
        achievementGrid.hidden = visible === 0;
        if (achievementEmpty) achievementEmpty.hidden = visible !== 0;
      }

      achievementFilters.forEach(function (button) {
        button.addEventListener('click', function () {
          var state = button.dataset.achFilter || 'all';
          achievementFilters.forEach(function (other) {
            var active = other === button;
            other.classList.toggle('is-active', active);
            other.setAttribute('aria-pressed', active ? 'true' : 'false');
          });
          renderAchievements(state);
        });
      });

      renderAchievements('all');
    }

    // -----------------------------------------------------------------
    // Activity calendar tooltip
    // -----------------------------------------------------------------
    var calendarGrid = document.querySelector('.cab-cal__grid');
    if (calendarGrid) {
      var tip = document.createElement('div');
      tip.className = 'cab-cal__tip';
      tip.setAttribute('aria-hidden', 'true');
      tip.innerHTML = '<strong></strong><span></span>';
      document.body.appendChild(tip);

      var tipTitle = tip.querySelector('strong');
      var tipSub = tip.querySelector('span');
      var activeCell = null;

      function hideTip() {
        activeCell = null;
        tip.classList.remove('is-visible');
      }

      function cellFrom(event) {
        var target = event.target;
        if (!target || !target.closest) return null;
        return target.closest('.cab-cal__cell[data-tip-title]');
      }

      function showTip(cell) {
        activeCell = cell;
        tipTitle.textContent = cell.getAttribute('data-tip-title') || '';
        tipSub.textContent = cell.getAttribute('data-tip-sub') || '';

        var rect = cell.getBoundingClientRect();
        tip.classList.add('is-visible');
        var width = tip.offsetWidth;
        var height = tip.offsetHeight;
        var half = width / 2 + 8;
        var cellCenter = rect.left + rect.width / 2;
        var left = Math.max(
          half,
          Math.min(window.innerWidth - half, cellCenter)
        );
        var arrow = Math.max(
          12,
          Math.min(width - 12, cellCenter - (left - width / 2))
        );
        var top = rect.top - 10;

        if (top - height < 8) {
          tip.classList.add('is-below');
          top = rect.bottom + 2;
        } else {
          tip.classList.remove('is-below');
        }

        tip.style.setProperty('--tip-arrow', arrow + 'px');
        tip.style.left = left + 'px';
        tip.style.top = top + 'px';
      }

      calendarGrid.addEventListener('pointerover', function (event) {
        var cell = cellFrom(event);
        if (!cell || cell === activeCell) return;
        showTip(cell);
      });

      calendarGrid.addEventListener('pointerout', function (event) {
        var cell = cellFrom(event);
        if (!cell) return;
        if (event.relatedTarget && cell.contains(event.relatedTarget)) return;
        hideTip();
      });

      calendarGrid.addEventListener('pointerdown', hideTip);
      document.addEventListener('scroll', hideTip, true);
      if (document.body) {
        document.body.addEventListener('scroll', hideTip, { passive: true });
      }
      window.addEventListener('resize', hideTip);
    }
  }

  function initAvatarEasterEgg() {
    var root = document.querySelector('[data-avatar-root]');
    var trigger = root ? root.querySelector('[data-avatar-trigger]') : null;
    if (!trigger) return;

    // Konami-style easter egg: tapping the avatar five times in a row makes
    // it do a full spin and the status dot pulses once. Honest, harmless
    // fun — the upload click is untouched (this only adds a class).
    var taps = 0;
    var lastTap = 0;
    var spinTimer = null;

    trigger.addEventListener('click', function () {
      var now = Date.now();
      if (now - lastTap > 1200) taps = 0;
      lastTap = now;
      taps += 1;
      if (taps >= 5) {
        taps = 0;
        root.classList.remove('is-spin');
        // Restart the transition if the class was already applied.
        void root.offsetWidth;
        root.classList.add('is-spin');
        window.clearTimeout(spinTimer);
        spinTimer = window.setTimeout(function () {
          root.classList.remove('is-spin');
        }, 900);
      }
    });
  }

  function failSafe() {
    Array.prototype.forEach.call(
      document.querySelectorAll('.cab-reveal'),
      function (element) {
        element.classList.add('is-in');
      }
    );
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      try {
        init();
      } catch (error) {
        console.error('Cabinet init failed', error);
        failSafe();
      }
    });
  } else {
    try {
      init();
    } catch (error) {
      console.error('Cabinet init failed', error);
      failSafe();
    }
  }

  // Last-resort safety net: never leave content invisible because of a script
  // error in a browser extension or an unexpected runtime.
  window.setTimeout(function () {
    Array.prototype.forEach.call(
      document.querySelectorAll('.cab-reveal:not(.is-in)'),
      function (element) {
        var rect = element.getBoundingClientRect();
        if (rect.top < window.innerHeight && rect.bottom > 0) {
          element.classList.add('is-in');
        }
      }
    );
  }, 2500);
})();
