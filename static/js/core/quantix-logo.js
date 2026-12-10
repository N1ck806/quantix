const QuantixLogo = (() => {
  const ns = 'http://www.w3.org/2000/svg';
  const W = 64, H = 64;
  const root = document.documentElement;
  const css = (name, fallback) => (getComputedStyle(root).getPropertyValue(name).trim() || fallback);
  const navy   = css('--bg-base', '#0b0e17');
  const indigo = css('--accent-2', '#8b7cff');
  const cyan   = css('--accent', '#3de0c8');
  const white  = css('--text-1', '#f0f4ff');

  function build() {
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('class', 'quantix-logo');
    svg.style.overflow = 'visible';
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
    svg.setAttribute('aria-label', 'Quantix');
    svg.style.display = 'block';
    svg.style.width = '100%';
    svg.style.height = '100%';

    const defs = document.createElementNS(ns, 'defs');
    const grad = document.createElementNS(ns, 'linearGradient');
    grad.setAttribute('id', 'qx-grad');
    grad.setAttribute('x1', '0%'); grad.setAttribute('y1', '0%');
    grad.setAttribute('x2', '100%'); grad.setAttribute('y2', '100%');
    for (const [o, c] of [['0%', indigo], ['60%', navy], ['100%', cyan]]) {
      const s = document.createElementNS(ns, 'stop');
      s.setAttribute('offset', o); s.setAttribute('stop-color', c);
      grad.appendChild(s);
    }
    defs.appendChild(grad);
    svg.appendChild(defs);

    // mark group
    const mark = document.createElementNS(ns, 'g');
    mark.setAttribute('class', 'quantix-mark');
    mark.setAttribute('transform', 'translate(32,32)');

    // outer ring outline (Q silhouette via negative space)
    const ring = document.createElementNS(ns, 'circle');
    ring.setAttribute('class', 'quantix-mark-outline');
    ring.setAttribute('r', '26');
    ring.setAttribute('fill', 'none');
    ring.setAttribute('stroke', 'url(#qx-grad)');
    ring.setAttribute('stroke-width', '3.5');
    ring.setAttribute('stroke-linecap', 'round');
    ring.setAttribute('stroke-dasharray', Math.PI * 52);
    ring.setAttribute('stroke-dashoffset', Math.PI * 52);
    ring.style.opacity = '0';
    mark.appendChild(ring);

    // inner core (positive Q center)
    const core = document.createElementNS(ns, 'circle');
    core.setAttribute('class', 'quantix-core');
    core.setAttribute('r', '10');
    core.setAttribute('fill', white);
    core.style.filter = 'drop-shadow(0 0 6px ' + cyan + ')';
    core.style.opacity = '0';
    mark.appendChild(core);

    // tail segment (completes Q negative space)
    const tail = document.createElementNS(ns, 'path');
    tail.setAttribute('class', 'quantix-accent');
    tail.setAttribute('d', 'M16 16 A10 10 0 0 1 22 22 L26 26');
    tail.setAttribute('fill', 'none');
    tail.setAttribute('stroke', cyan);
    tail.setAttribute('stroke-width', '3');
    tail.setAttribute('stroke-linecap', 'round');
    tail.setAttribute('stroke-dasharray', '16');
    tail.setAttribute('stroke-dashoffset', '16');
    tail.style.opacity = '0';
    mark.appendChild(tail);

    // computational node
    const node = document.createElementNS(ns, 'circle');
    node.setAttribute('class', 'quantix-node');
    node.setAttribute('r', '3');
    node.setAttribute('fill', cyan);
    node.style.filter = 'drop-shadow(0 0 4px ' + cyan + ')';
    node.setAttribute('cx', '24');
    node.setAttribute('cy', '-20');
    node.style.opacity = '0';
    mark.appendChild(node);

    svg.appendChild(mark);
    return { svg, ring, core, tail, node };
  }

  function animate({ ring, core, tail, node }) {
    const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReduced) {
      ring.style.opacity = '1'; ring.style.strokeDashoffset = '0';
      core.style.opacity = '1';
      tail.style.opacity = '1'; tail.style.strokeDashoffset = '0';
      node.style.opacity = '0';
      return;
    }
    ring.style.transition = 'stroke-dashoffset 700ms cubic-bezier(.22,1,.36,1), opacity 400ms';
    ring.style.opacity = '1';
    ring.style.strokeDashoffset = '0';
    setTimeout(() => { core.style.transition = 'opacity 350ms cubic-bezier(.22,1,.36,1)'; core.style.opacity = '1'; }, 220);
    setTimeout(() => { tail.style.transition = 'stroke-dashoffset 450ms cubic-bezier(.22,1,.36,1), opacity 300ms'; tail.style.opacity = '1'; tail.style.strokeDashoffset = '0'; }, 420);
    setTimeout(() => { node.style.transition = 'opacity 350ms cubic-bezier(.22,1,.36,1), transform 350ms cubic-bezier(.22,1,.36,1)'; node.style.opacity = '1'; node.setAttribute('transform', 'translate(0,0)'); node.style.transform = 'translate(0,0)'; }, 700);
  }

  function setupHover(logoEl, { ring, core, tail, node }) {
    const onEnter = () => {
      ring.setAttribute('stroke', cyan);
      tail.setAttribute('stroke', cyan);
      ring.style.filter = 'drop-shadow(0 0 8px ' + cyan + ')';
      node.setAttribute('r', '3.6');
    };
    const onLeave = () => {
      ring.setAttribute('stroke', 'url(#qx-grad)');
      tail.setAttribute('stroke', cyan);
      ring.style.filter = 'none';
      node.setAttribute('r', '3');
    };
    logoEl.addEventListener('mouseenter', onEnter);
    logoEl.addEventListener('mouseleave', onLeave);
    return () => { logoEl.removeEventListener('mouseenter', onEnter); logoEl.removeEventListener('mouseleave', onLeave); };
  }

  function init() {
    const container = document.getElementById('brandLogo');
    if (!container) return;
    if (container.dataset.qxInitialized === '1') return;
    container.dataset.qxInitialized = '1';
    const { svg, ring, core, tail, node } = build();
    container.appendChild(svg);
    animate({ ring, core, tail, node });
    setupHover(container, { ring, core, tail, node });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  return { init };
})();
