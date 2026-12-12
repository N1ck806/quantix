/* ===== Quantix — Home: clean, detailed, JS-driven motion ===== */
(function () {
  'use strict';
  const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
  const animationsOff = () => document.documentElement.getAttribute('data-animations-off') === '1' || motionQuery.matches;

  /* ---------- Animated flowing grid (canvas, no blobs) ---------- */
  function initGrid() {
    const root = document.documentElement;
    const canvas = document.createElement('canvas');
    canvas.className = 'home-grid-canvas';
    canvas.setAttribute('aria-hidden', 'true');
    document.body.prepend(canvas);
    const ctx = canvas.getContext('2d');
    let W = 0, H = 0, t = 0, raf = null;

    const cssVar = (name, fallback) => {
      const value = getComputedStyle(root).getPropertyValue(name).trim();
      return value || fallback;
    };

    // The landing canvas is the home page's version of the mesh background.
    // Grid/plain modes are handled by the shared background system, so the
    // canvas must step aside instead of painting over the chosen style.
    const showCanvas = () => (root.getAttribute('data-bg-style') || 'mesh') === 'mesh';

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      W = window.innerWidth;
      H = window.innerHeight;
      canvas.width = Math.round(W * dpr);
      canvas.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function draw() {
      if (!W || !H) return;
      ctx.clearRect(0, 0, W, H);
      if (!showCanvas()) return;

      const spacing = 60;
      const accent = cssVar('--accent', '#3de0c8');
      const accent2 = cssVar('--accent-2', '#8b7cff');
      const intensityRaw = parseFloat(cssVar('--bg-intensity', '1'));
      const intensity = Number.isFinite(intensityRaw) ? Math.max(0, Math.min(1.5, intensityRaw)) : 1;
      if (intensity === 0) return;

      const cols = Math.ceil(W / spacing) + 2;
      const rows = Math.ceil(H / spacing) + 2;
      ctx.lineWidth = 1;

      // vertical lines with wave displacement
      ctx.strokeStyle = accent;
      ctx.globalAlpha = 0.06 * intensity;
      for (let c = 0; c < cols; c++) {
        const x0 = c * spacing;
        ctx.beginPath();
        for (let r = 0; r <= rows; r++) {
          const y = r * spacing;
          const disp = Math.sin((y + t * 0.5) * 0.01 + c * 0.3) * 6;
          if (r === 0) ctx.moveTo(x0 + disp, y);
          else ctx.lineTo(x0 + disp, y);
        }
        ctx.stroke();
      }

      // horizontal lines
      ctx.strokeStyle = accent2;
      ctx.globalAlpha = 0.05 * intensity;
      for (let r = 0; r < rows; r++) {
        const y0 = r * spacing;
        ctx.beginPath();
        for (let c = 0; c <= cols; c++) {
          const x = c * spacing;
          const disp = Math.cos((x + t * 0.4) * 0.01 + r * 0.3) * 6;
          if (c === 0) ctx.moveTo(x, y0 + disp);
          else ctx.lineTo(x, y0 + disp);
        }
        ctx.stroke();
      }

      // moving dots at intersections
      ctx.fillStyle = accent;
      ctx.globalAlpha = 0.25 * intensity;
      for (let c = 0; c < cols; c += 2) {
        for (let r = 0; r < rows; r += 2) {
          const x = c * spacing + Math.sin((r * spacing + t) * 0.008) * 4;
          const y = r * spacing + Math.cos((c * spacing + t) * 0.008) * 4;
          ctx.beginPath();
          ctx.arc(x, y, 1.2, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      ctx.globalAlpha = 1;
    }

    function frame() {
      raf = null;
      if (!showCanvas()) {
        canvas.style.display = 'none';
        return;
      }
      draw();
      t += 1;
      if (!animationsOff()) raf = requestAnimationFrame(frame);
    }

    function restart() {
      if (raf !== null) {
        cancelAnimationFrame(raf);
        raf = null;
      }
      if (!showCanvas()) {
        canvas.style.display = 'none';
        return;
      }
      canvas.style.display = 'block';
      resize();
      frame();
    }

    window.addEventListener('resize', () => {
      resize();
      if (raf === null) frame();
    });
    if (motionQuery.addEventListener) motionQuery.addEventListener('change', restart);

    // Keep the canvas in sync with the appearance settings without a reload.
    new MutationObserver(restart).observe(root, {
      attributes: true,
      attributeFilter: ['data-bg', 'data-bg-style', 'data-animations-off', 'data-theme', 'style'],
    });

    restart();
  }

  /* ---------- Scroll reveal with stagger ---------- */
  function initReveal() {
    const els = document.querySelectorAll('.reveal-on-scroll');
    if (animationsOff() || !('IntersectionObserver' in window)) {
      els.forEach((e) => e.classList.add('is-visible'));
      return;
    }
    // Background/hidden tabs do not deliver intersection callbacks, so the
    // page would stay at opacity 0 until it is focused. Reveal at once there.
    if (document.visibilityState === 'hidden') {
      els.forEach((e) => e.classList.add('is-visible'));
      return;
    }
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (en.isIntersecting) {
          const delay = parseInt(en.target.dataset.delay || '0', 10);
          setTimeout(() => en.target.classList.add('is-visible'), delay);
          io.unobserve(en.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
    els.forEach((e, i) => {
      if (!e.dataset.delay) e.dataset.delay = String((i % 4) * 80);
      io.observe(e);
    });
  }

  /* ---------- SVG path draw-on-scroll ---------- */
  function initDrawOnScroll() {
    if (animationsOff()) return;
    const paths = document.querySelectorAll('.draw-on-scroll');
    if (!paths.length) return;
    paths.forEach((p) => {
      try {
        const len = p.getTotalLength();
        p.style.strokeDasharray = len;
        p.style.strokeDashoffset = len;
      } catch (e) {}
    });
    function update() {
      const vh = window.innerHeight;
      paths.forEach((p) => {
        const r = p.getBoundingClientRect();
        const progress = Math.min(1, Math.max(0, (vh - r.top) / (vh * 0.6)));
        p.style.strokeDashoffset = (parseFloat(p.style.strokeDasharray) * (1 - progress)).toFixed(1);
      });
    }
    window.addEventListener('scroll', update, { passive: true });
    update();
  }

  /* ---------- 3D tilt: the card turns a little toward the pointer ---------- */
  /* The card follows the pointer with a small angle, lifts slightly and
     settles back smoothly when the pointer leaves. Touch and reduced
     motion never tilt. */
  function initTilt() {
    if (animationsOff()) return;
    if (!window.matchMedia('(pointer: fine)').matches) return;
    // Each card gets a slightly different tilt, so the row never looks
    // stamped out. The list cycles; every card also gets a personal
    // idle-float delay and sway angle (initCardFloat).
    const tiltAngles = [5, 9, 6, 8, 4.5, 7.5, 5.5, 8.5];
    const specs = [
      ['.qx-mod', tiltAngles],
      ['.qx-dir', tiltAngles],
      ['.qx-aud__card', tiltAngles],
      ['.tool-chip', [10, 14, 11, 13, 12]],
      ['.qx-console', 3],
      ['.qx-quick__card', 2.5],
      ['.qx-libstrip__card', 2.5],
      ['.qx-finale__card', 1.8]
    ];
    specs.forEach(function (spec) {
      const selector = spec[0];
      document.querySelectorAll(selector).forEach(function (card, cardIndex) {
        const maxDeg = Array.isArray(spec[1]) ? spec[1][cardIndex % spec[1].length] : spec[1];
        let hovering = false, pressed = false;
        let raf = null, timer = null, lastAt = 0;
        let curX = 0, curY = 0, curL = 0, curS = 1;
        let tgtX = 0, tgtY = 0, tgtL = 0, tgtS = 1;
        function stopLoops() {
          if (raf !== null) { cancelAnimationFrame(raf); raf = null; }
          if (timer !== null) { clearTimeout(timer); timer = null; }
        }
        function render() {
          const now = performance.now() || 0;
          const dt = lastAt ? Math.min(0.05, Math.max(0.001, (now - lastAt) / 1000)) : 0.016;
          lastAt = now;
          const ease = 1 - Math.pow(0.0015, dt);
          curX += (tgtX - curX) * ease;
          curY += (tgtY - curY) * ease;
          curL += (tgtL - curL) * ease;
          curS += (tgtS - curS) * ease;
          const settled = Math.abs(tgtX - curX) < 0.02 && Math.abs(tgtY - curY) < 0.02 &&
            Math.abs(tgtL - curL) < 0.05 && Math.abs(tgtS - curS) < 0.001;
          if (settled && !hovering) {
            card.style.transform = '';
            card.classList.remove('is-tilting');
            stopLoops();
            lastAt = 0;
            curX = 0; curY = 0; curL = 0; curS = 1;
            return;
          }
          card.style.transform = 'perspective(950px) rotateX(' + curX.toFixed(2) + 'deg) rotateY(' +
            curY.toFixed(2) + 'deg) translateY(' + curL.toFixed(2) + 'px) scale(' + curS.toFixed(3) + ')';
          if (settled) { stopLoops(); lastAt = 0; return; }
          raf = requestAnimationFrame(step);
          timer = setTimeout(step, 50);
        }
        function step() {
          if (raf !== null) { cancelAnimationFrame(raf); raf = null; }
          if (timer !== null) { clearTimeout(timer); timer = null; }
          render();
        }
        function kick() {
          lastAt = 0;
          if (raf === null && timer === null) {
            raf = requestAnimationFrame(step);
            timer = setTimeout(step, 50);
          }
        }
        card.addEventListener('pointermove', function (e) {
          if (e.pointerType !== 'mouse' && e.pointerType !== 'pen') return;
          if (animationsOff()) return;
          const r = card.getBoundingClientRect();
          if (!r.width || !r.height) return;
          const nx = (e.clientX - r.left) / r.width - 0.5;
          const ny = (e.clientY - r.top) / r.height - 0.5;
          hovering = true;
          tgtX = -ny * maxDeg * 2;
          tgtY = nx * maxDeg * 2;
          tgtL = -5;
          tgtS = pressed ? 0.99 : 1.015;
          card.classList.add('is-tilting');
          card.style.setProperty('--px', (nx * 2).toFixed(2));
          card.style.setProperty('--py', (ny * 2).toFixed(2));
          card.style.setProperty('--mx', ((nx + 0.5) * 100).toFixed(1) + '%');
          card.style.setProperty('--my', ((ny + 0.5) * 100).toFixed(1) + '%');
          kick();
        });
        card.addEventListener('pointerdown', function (e) {
          if (e.pointerType !== 'mouse' && e.pointerType !== 'pen') return;
          pressed = true;
          if (hovering) { tgtS = 0.99; kick(); }
        });
        card.addEventListener('pointerup', function () {
          pressed = false;
          if (hovering) { tgtS = 1.015; kick(); }
        });
        card.addEventListener('pointerleave', function () {
          hovering = false;
          pressed = false;
          tgtX = 0; tgtY = 0; tgtL = 0; tgtS = 1;
          kick();
        });
      });
    });
  }

  /* ---------- Hero parallax on mouse ---------- */
  function initHeroParallax() {
    if (animationsOff()) return;
    const hero = document.querySelector('.hero-visual');
    if (!hero) return;
    const img = hero.querySelector('img');
    if (!img) return;
    hero.addEventListener('mousemove', (e) => {
      const r = hero.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5;
      const y = (e.clientY - r.top) / r.height - 0.5;
      img.style.transform = `translate(${x * 8}px, ${y * 8}px)`;
    });
    hero.addEventListener('mouseleave', () => { img.style.transform = ''; });
  }

  /* ---------- Smooth scroll ---------- */
  function initSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach((a) => {
      a.addEventListener('click', (e) => {
        const target = document.querySelector(a.getAttribute('href'));
        if (target) {
          e.preventDefault();
          target.scrollIntoView({ behavior: animationsOff() ? 'auto' : 'smooth', block: 'start' });
        }
      });
    });
  }

  /* ---------- Counter animation for stats ---------- */
  function initCounters() {
    if (animationsOff()) return;
    const nums = document.querySelectorAll('.hero-stat-num, .metric__num');
    nums.forEach((el) => {
      const raw = (el.dataset.target != null ? el.dataset.target : el.textContent.trim());
      const m = raw.match(/^(\d+)/);
      if (!m) return;
      if (document.visibilityState === 'hidden') {
        el.textContent = raw;
        return;
      }
      const target = parseInt(m[1], 10);
      const suffix = el.dataset.target != null ? '' : raw.replace(m[1], '');
      let cur = 0;
      const dur = 1200;
      const start = performance.now();
      function step(now) {
        const p = Math.min(1, (now - start) / dur);
        const eased = 1 - Math.pow(1 - p, 3);
        el.textContent = Math.round(target * eased) + suffix;
        if (p < 1) requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    });
  }

  /* ---------- Scroll progress bar ---------- */
  function initProgress() {
    const fill = document.querySelector('.qx-progress i');
    if (!fill) return;
    function update() {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      const p = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
      fill.style.transform = 'scaleX(' + p.toFixed(4) + ')';
    }
    window.addEventListener('scroll', update, { passive: true });
    update();
  }

  /* ---------- Idle float: every card bobs a little, each in its own way ---------- */
  function initCardFloat() {
    if (animationsOff()) return;
    const cards = document.querySelectorAll('.qx-mod, .qx-dir, .qx-aud__card, .tool-chip, .qx-console, .qx-quick__card, .qx-finale__card, .qx-libstrip__card');
    const tilts = [-1.2, 0.9, -0.7, 1.1, -0.5, 0.8, -1, 0.6];
    cards.forEach(function (card, index) {
      card.style.setProperty('--qx-card-tilt', tilts[index % tilts.length] + 'deg');
      card.style.setProperty('--qx-float-delay', (-(index % 8) * 0.7) + 's');
      card.classList.add('is-float');
    });
  }

  /* ---------- Marquee: repeat the set until seamless on any screen ---------- */
  function initMarquee() {
    const track = document.querySelector('.qx-marquee');
    if (!track || animationsOff()) return;
    // One printed set is duplicated in the HTML. Keep adding copies until
    // the track is at least twice the viewport wide, then let CSS move it
    // by exactly -50%: the loop never shows a gap or a jump.
    const base = track.innerHTML;
    const measure = () => track.scrollWidth;
    let guard = 0;
    while (measure() < window.innerWidth * 2 && guard < 6) {
      track.innerHTML += base;
      guard += 1;
    }
    track.classList.add('is-animated');
  }

  /* ---------- Updates ticker: seamless infinite scroll, pauses on hover/focus/off-screen ---------- */
  function initUpdatesTicker() {
    if (animationsOff()) return;
    const viewport = document.querySelector('.qx-hero__updates-viewport');
    if (!viewport) return;
    const list = viewport.querySelector('.qx-hero__updates-list');
    if (!list || list.dataset.ticker) return;
    list.dataset.ticker = '1';
    const original = Array.from(list.children);
    if (original.length < 2) return;
    original.forEach((li) => {
      const clone = li.cloneNode(true);
      clone.setAttribute('aria-hidden', 'true');
      list.appendChild(clone);
    });
    viewport.classList.add('is-ticker');
    const oneSet = Math.max(1, Math.round(list.scrollHeight / 2));
    const seconds = Math.min(70, Math.max(16, oneSet / 30));
    list.style.animationDuration = seconds.toFixed(1) + 's';
    // Pause when scrolled off-screen or the tab is hidden (no wasted work).
    if ('IntersectionObserver' in window) {
      new IntersectionObserver((entries) => {
        entries.forEach((en) => viewport.classList.toggle('is-paused', !en.isIntersecting));
      }, { threshold: 0.05 }).observe(viewport);
    }
    document.addEventListener('visibilitychange', () => {
      viewport.classList.toggle('is-paused', document.hidden);
    });
    // Respect a live toggle of the animations setting.
    new MutationObserver(() => viewport.classList.toggle('is-paused', animationsOff()))
      .observe(document.documentElement, { attributes: true, attributeFilter: ['data-animations-off'] });
  }

  /* ---------- Updates scroller: arrows, drag thumb, wheel capture ----------
     The ticker clones list items, so the full loop is twice one set.
     Position p lives in [0, oneSet); wrapping keeps up/down endless.
     While the user controls the board the auto ticker is paused. */
  function initUpdatesScroller() {
    const card = document.querySelector('.qx-hero__updates-card');
    const viewport = card && card.querySelector('.qx-hero__updates-viewport');
    const list = viewport && viewport.querySelector('.qx-hero__updates-list');
    const track = card && card.querySelector('.qx-hero__updates-track');
    const thumb = card && card.querySelector('.qx-hero__updates-thumb');
    if (!viewport || !list || !track || !thumb) return;
    const arrows = card.querySelectorAll('.qx-hero__updates-arrow[data-dir]');
    const reduced = () => animationsOff();
    let oneSet = 0, dragging = false, resumeTimer = null;
    let manualT = null; // kept transform while user controls; null = ticker runs

    function measure() {
      // pause the loop so scrollHeight is the natural height, not mid-shift
      const wasAnim = list.style.animation;
      list.style.animation = 'none';
      const total = list.scrollHeight;
      list.style.animation = wasAnim;
      oneSet = Math.max(0, Math.round(total / 2));
      return oneSet;
    }
    measure();
    window.addEventListener('resize', measure);

    function progress() {
      const m = list.getBoundingClientRect();
      return oneSet ? Math.min(1, Math.max(0, -m.top / oneSet)) : 0;
    }
    function placeThumb(frac) {
      const span = Math.max(0, track.clientHeight - thumb.offsetHeight - 4);
      thumb.style.transform = 'translate(-50%, ' + (2 + frac * span).toFixed(1) + 'px)';
    }
    function setTransform(y) {
      list.style.transform = 'translateY(' + (-y).toFixed(1) + 'px)';
    }
    function currentY() {
      if (manualT !== null) return manualT;
      // read the ticker's own shift from the matrix
      const m = new DOMMatrixReadOnly(getComputedStyle(list).transform);
      return Math.min(Math.max(-m.f, 0), oneSet);
    }
    function wrap(y) {
      if (!oneSet) return 0;
      y = y % oneSet;
      return y < 0 ? y + oneSet : y;
    }
    function goManual(y) {
      manualT = wrap(y);
      setTransform(manualT);
      card.classList.add('is-manual'); // CSS pauses the animation
      // hand control back to the ticker after a quiet pause
      clearTimeout(resumeTimer);
      resumeTimer = setTimeout(function () { resumeTicker(); }, 5000);
    }
    function resumeTicker() {
      clearTimeout(resumeTimer);
      manualT = null;
      card.classList.remove('is-manual');
      list.style.transform = '';
    }
    function userPos() { return manualT !== null ? manualT : currentY(); }

    // thumb follows the loop while the ticker runs
    let rafId = null;
    function loopTick() {
      if (!dragging && manualT === null) {
        placeThumb(progress());
      }
      rafId = requestAnimationFrame(loopTick);
    }
    if (!reduced() && 'requestAnimationFrame' in window) loopTick();

    // arrows: one step = one update item feel (~72px)
    arrows.forEach(function (btn) {
      btn.addEventListener('click', function () {
        const dir = parseInt(btn.dataset.dir, 10) || 1;
        goManual(wrap(userPos() + dir * 72));
        placeThumb(oneSet ? userPos() / oneSet : 0);
      });
    });

    // wheel over the board: scroll the list, not the page
    card.addEventListener('wheel', function (e) {
      if (reduced()) return; // let the native scroller handle it
      e.preventDefault();
      const delta = Math.abs(e.deltaY) >= Math.abs(e.deltaX) ? e.deltaY : e.deltaX;
      goManual(wrap(userPos() + delta * 1.2));
      placeThumb(oneSet ? userPos() / oneSet : 0);
    }, { passive: false });

    // drag the track/thumb both ways; click on track jumps there
    let dragId = null, dragStartY = 0, dragStartPos = 0;
    function posFromPointer(clientY) {
      const r = track.getBoundingClientRect();
      const span = Math.max(1, r.height - thumb.offsetHeight - 4);
      const f = Math.min(1, Math.max(0, (clientY - r.top - 2) / span));
      return f * oneSet;
    }
    thumb.addEventListener('pointerdown', function (e) {
      if (e.button !== undefined && e.button !== 0) return;
      dragging = true; dragId = e.pointerId;
      dragStartY = e.clientY; dragStartPos = userPos();
      track.classList.add('is-dragging');
      try { thumb.setPointerCapture(e.pointerId); } catch (err) {}
      e.preventDefault();
    });
    thumb.addEventListener('pointermove', function (e) {
      if (!dragging || e.pointerId !== dragId) return;
      const r = track.getBoundingClientRect();
      const perPx = oneSet / Math.max(1, r.height - thumb.offsetHeight - 4);
      const y = wrap(dragStartPos + (e.clientY - dragStartY) * perPx);
      manualT = wrap(y); setTransform(manualT);
      card.classList.add('is-manual');
      placeThumb(oneSet ? manualT / oneSet : 0);
    });
    function endDrag(e) {
      if (!dragging || (e.pointerId !== undefined && e.pointerId !== dragId)) return;
      dragging = false; dragId = null;
      track.classList.remove('is-dragging');
      try { thumb.releasePointerCapture(e.pointerId); } catch (err) {}
      clearTimeout(resumeTimer);
      resumeTimer = setTimeout(resumeTicker, 5000);
    }
    thumb.addEventListener('pointerup', endDrag);
    thumb.addEventListener('pointercancel', endDrag);
    track.addEventListener('pointerdown', function (e) {
      if (e.target === thumb) return;
      goManual(wrap(posFromPointer(e.clientY)));
      placeThumb(oneSet ? userPos() / oneSet : 0);
    });

    // resume the ticker when the user leaves the board for a while
    card.addEventListener('pointerleave', function () {
      if (manualT !== null && !dragging) {
        clearTimeout(resumeTimer);
        resumeTimer = setTimeout(resumeTicker, 2500);
      }
    });

    // non-ticker fallback (animations off / reduced): native scroll drives thumb
    if (reduced()) {
      viewport.addEventListener('scroll', function () {
        const max = viewport.scrollHeight - viewport.clientHeight;
        placeThumb(max > 0 ? viewport.scrollTop / max : 0);
      }, { passive: true });
      arrows.forEach(function (btn) {
        btn.addEventListener('click', function () {
          const dir = parseInt(btn.dataset.dir, 10) || 1;
          viewport.scrollBy({ top: dir * 72, behavior: 'auto' });
        });
      });
    }
  }

  /* ---------- Spotlight: light follows the pointer on cards ---------- */
  function initSpotlight() {
    if (animationsOff()) return;
    const cards = document.querySelectorAll('.qx-mod, .qx-aud__card, .qx-dir, .qx-console, .qx-quick__card, .qx-finale__card, .qx-libstrip__card');
    cards.forEach((card) => {
      card.addEventListener('pointermove', (e) => {
        const r = card.getBoundingClientRect();
        card.style.setProperty('--mx', (((e.clientX - r.left) / r.width) * 100).toFixed(1) + '%');
        card.style.setProperty('--my', (((e.clientY - r.top) / r.height) * 100).toFixed(1) + '%');
      });
    });
  }

  function init() {
    initGrid();
    initReveal();
    initTilt();
    initCardFloat();
    initHeroParallax();
    initSmoothScroll();
    initCounters();
    initProgress();
    initMarquee();
    initSpotlight();
    initUpdatesTicker();
    initUpdatesScroller();
    initDrawOnScroll();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();