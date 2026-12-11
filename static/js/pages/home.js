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

  /* ---------- 3D tilt on cards (subtle) ---------- */
  function initTilt() {
    if (animationsOff()) return;
    const cards = document.querySelectorAll('.dir-card, .mini-card, .cta-card, .feature-card, .audience-card');
    cards.forEach((card) => {
      card.addEventListener('mousemove', (e) => {
        const r = card.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width - 0.5;
        const y = (e.clientY - r.top) / r.height - 0.5;
        card.style.transform = `perspective(1000px) rotateX(${-y * 4}deg) rotateY(${x * 4}deg)`;
      });
      card.addEventListener('mouseleave', () => { card.style.transform = ''; });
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

  /* ---------- Marquee: duplicate content, CSS moves the track ---------- */
  function initMarquee() {
    const track = document.querySelector('.qx-marquee');
    if (!track || animationsOff()) return;
    track.innerHTML += track.innerHTML;
    track.classList.add('is-animated');
  }

  /* ---------- Spotlight: light follows the pointer on cards ---------- */
  function initSpotlight() {
    if (animationsOff()) return;
    const cards = document.querySelectorAll('.qx-mod, .qx-aud__card, .qx-dir, .qx-console, .qx-quick__card, .qx-finale__card');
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
    initHeroParallax();
    initSmoothScroll();
    initCounters();
    initProgress();
    initMarquee();
    initSpotlight();
    initDrawOnScroll();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();