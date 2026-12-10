/* ===== Quantix — profile page interactions & wow effects ===== */
document.addEventListener('DOMContentLoaded', () => {
  const t = (key, fallback) => (window.QuantixI18n ? window.QuantixI18n.t(key, fallback) : fallback || key);
  const animationsOff = document.documentElement.getAttribute('data-animations-off') === '1';

  // ---- Click ripple on profile pill button ----
  const pill = document.querySelector('.profile-pill');
  if (pill) {
    pill.addEventListener('click', (e) => {
      const rect = pill.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const size = Math.max(rect.width, rect.height) * 2;
      const ripple = document.createElement('span');
      ripple.className = 'profile-pill__ripple';
      ripple.style.left = `${x}px`;
      ripple.style.top = `${y}px`;
      ripple.style.width = `${size}px`;
      ripple.style.height = `${size}px`;
      pill.appendChild(ripple);
      window.setTimeout(() => ripple.remove(), 600);
    });

    const avatar = pill.querySelector('.profile-pill__avatar');
    if (avatar) avatar.classList.add('pulse');
  }

  // ---- JS-driven dropdown menu animation (staggered links, glow, avatar ring) ----
  const dropdowns = document.querySelectorAll('.profile-dropdown');
  dropdowns.forEach((drop) => {
    const btn = drop.querySelector('.profile-pill');
    const menu = drop.querySelector('.profile-menu');
    const links = menu ? menu.querySelectorAll('.profile-menu__link') : [];
    const avatarWrap = menu ? menu.querySelector('.profile-menu__avatar-wrap') : null;
    const ring = menu ? menu.querySelector('.avatar-ring') : null;

    if (!btn || !menu) return;

    // Toggle is-open on click (existing inline handler also toggles; we coordinate via class)
    const setOpen = (open) => {
      if (open) drop.classList.add('is-open'); else drop.classList.remove('is-open');
    };

    // Staggered reveal of links when menu opens
    const revealLinks = () => {
      if (animationsOff) {
        links.forEach((l) => { l.style.opacity = '1'; l.style.transform = 'none'; l.style.transition = 'none'; });
        return;
      }
      links.forEach((link, i) => {
        link.style.opacity = '0';
        link.style.transform = 'translateY(10px)';
        link.style.transition = `opacity 0.35s cubic-bezier(0.2, 0.7, 0.2, 1), transform 0.35s cubic-bezier(0.2, 0.7, 0.2, 1)`;
        link.style.transitionDelay = `${60 + i * 70}ms`;
        window.requestAnimationFrame(() => {
          link.style.opacity = '1';
          link.style.transform = 'translateY(0)';
        });
      });
    };

    const hideLinks = () => {
      links.forEach((link) => {
        link.style.opacity = '0';
        link.style.transform = 'translateY(10px)';
        link.style.transition = 'opacity 0.15s ease, transform 0.15s ease';
      });
    };

    btn.addEventListener('click', (e) => {
      // small delay so the is-open class toggles before we read it
      window.requestAnimationFrame(() => {
        const isOpen = drop.classList.contains('is-open');
        if (isOpen) { revealLinks(); if (ring) ring.classList.add('ring-pulse'); }
        else { hideLinks(); if (ring) ring.classList.remove('ring-pulse'); }
      });
    });

    // Close on outside click -> hide links
    document.addEventListener('click', (ev) => {
      if (!drop.contains(ev.target)) {
        if (drop.classList.contains('is-open')) { hideLinks(); if (ring) ring.classList.remove('ring-pulse'); }
      }
    });

    // ---- Interactive glow following mouse inside menu ----
    menu.addEventListener('mousemove', (ev) => {
      if (animationsOff) return;
      const r = menu.getBoundingClientRect();
      const x = ((ev.clientX - r.left) / r.width) * 100;
      const y = ((ev.clientY - r.top) / r.height) * 100;
      menu.style.setProperty('--mx', `${x}%`);
      menu.style.setProperty('--my', `${y}%`);
    });

    // ---- Avatar ring pulse loop ----
    if (ring && !animationsOff) {
      let t = 0;
      const animate = () => {
        t += 0.015;
        const scale = 1 + Math.sin(t) * 0.06;
        const opacity = 0.35 + Math.sin(t * 1.3) * 0.15;
        ring.style.transform = `scale(${scale})`;
        ring.style.opacity = opacity;
        window.requestAnimationFrame(animate);
      };
      window.requestAnimationFrame(animate);
    }
  });

  // ---- Staggered reveal animations for profile sections ----
  if (!animationsOff) {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.1, rootMargin: '0px 0px -80px 0px' });

    document.querySelectorAll('.profile-reveal').forEach((el, i) => {
      el.style.transitionDelay = `${100 + i * 120}ms`;
      observer.observe(el);
    });
  } else {
    document.querySelectorAll('.profile-reveal').forEach((el) => {
      el.style.opacity = '1';
      el.style.transform = 'none';
    });
  }

  // ---- Number counter animation for stats ----
  const statValues = document.querySelectorAll('.account-stat__value[data-member-days]');
  statValues.forEach((el) => {
    const target = Number.parseInt(el.dataset.memberDays || '0', 10) || 0;
    if (target <= 0 || animationsOff) { el.textContent = target; return; }
    let current = 0;
    const step = Math.max(1, Math.floor(target / 60));
    const timer = window.setInterval(() => {
      current += step;
      if (current >= target) { current = target; window.clearInterval(timer); }
      el.textContent = current;
    }, 16);
  });

  // ---- Badge click micro-interaction ----
  document.querySelectorAll('.account-badge').forEach((badge) => {
    badge.addEventListener('click', (e) => {
      badge.style.transform = 'scale(0.92)';
      window.setTimeout(() => { badge.style.transform = ''; }, 150);
    });
  });

  // ---- Language change re-render ----
  document.addEventListener('quantix:language', () => {
    document.querySelectorAll('.account-stat__value[data-member-days]').forEach((el) => {
      const target = Number.parseInt(el.dataset.memberDays || '0', 10) || 0;
      el.textContent = target;
    });
  });

  // ---- Gradient outline draw effect on nav buttons ----
  (function () {
    const svgNS = 'http://www.w3.org/2000/svg';
    document.querySelectorAll('.site-header nav .nav-item').forEach((item) => {
      if (getComputedStyle(item).position === 'static') item.style.position = 'relative';
      item.style.overflow = 'hidden';

      const svg = document.createElementNS(svgNS, 'svg');
      svg.setAttribute('class', 'nav-glow-outline');
      svg.style.position = 'absolute';
      svg.style.top = '0';
      svg.style.left = '0';
      svg.style.width = '100%';
      svg.style.height = '100%';
      svg.style.pointerEvents = 'none';
      svg.style.zIndex = '0';
      svg.style.overflow = 'visible';

      const gradId = 'navGrad' + Math.random().toString(36).slice(2);
      const defs = document.createElementNS(svgNS, 'defs');
      const grad = document.createElementNS(svgNS, 'linearGradient');
      grad.setAttribute('id', gradId);
      grad.setAttribute('x1', '0%'); grad.setAttribute('y1', '0%');
      grad.setAttribute('x2', '100%'); grad.setAttribute('y2', '100%');
      [['0%', 'var(--accent)', '1'], ['50%', 'var(--accent-2)', '1'], ['100%', 'var(--accent-3)', '1']].forEach(([off, color, op]) => {
        const s = document.createElementNS(svgNS, 'stop');
        s.setAttribute('offset', off); s.setAttribute('stop-color', color); s.setAttribute('stop-opacity', op);
        grad.appendChild(s);
      });
      defs.appendChild(grad);
      svg.appendChild(defs);

      const rect = document.createElementNS(svgNS, 'rect');
      rect.setAttribute('x', '0.5'); rect.setAttribute('y', '0.5');
      rect.setAttribute('rx', '12'); rect.setAttribute('ry', '12');
      rect.setAttribute('fill', 'none');
      rect.setAttribute('stroke', `url(#${gradId})`);
      rect.setAttribute('stroke-width', '2');
      rect.setAttribute('stroke-dasharray', '0');
      rect.setAttribute('stroke-dashoffset', '0');
      rect.style.transition = 'none';
      svg.appendChild(rect);
      item.insertBefore(svg, item.firstChild);

      let perimeter = 0;
      const update = () => {
        const r = item.getBoundingClientRect();
        // The mobile drawer is display:none until opened; an SVG in a hidden
        // subtree has no geometry, and getTotalLength() throws on it.
        if (!r.width || !r.height) return;
        const cs = getComputedStyle(item);
        const rx = Math.min(cs.borderRadius ? parseFloat(cs.borderRadius) : 12, r.width / 2, r.height / 2);
        svg.style.width = `${r.width}px`; svg.style.height = `${r.height}px`;
        rect.setAttribute('width', `${Math.max(1, r.width - 1)}px`);
        rect.setAttribute('height', `${Math.max(1, r.height - 1)}px`);
        rect.setAttribute('rx', rx); rect.setAttribute('ry', rx);
        perimeter = rect.getTotalLength();
        rect.setAttribute('stroke-dasharray', perimeter);
        rect.setAttribute('stroke-dashoffset', perimeter);
      };
      update();
      window.addEventListener('resize', update);

      item.addEventListener('mouseenter', () => {
        rect.style.transition = 'stroke-dashoffset 0.55s var(--ease)';
        rect.setAttribute('stroke-dashoffset', '0');
      });
      item.addEventListener('mouseleave', () => {
        rect.style.transition = 'stroke-dashoffset 0.4s ease';
        rect.setAttribute('stroke-dashoffset', perimeter);
      });
    });
  })();
});
