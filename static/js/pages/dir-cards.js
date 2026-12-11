/* Direction cards: each SVG is rebuilt on every animation frame.
   Every point comes from the same formula that draws the curve.
   So curves, tangents, integrals and projections stay exact.
   No data is stored between frames. */
(function () {
  'use strict';

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  function motionOff() {
    return document.documentElement.getAttribute('data-animations-off') === '1' || reduced.matches;
  }

  var SVGNS = 'http://www.w3.org/2000/svg';
  function el(name, attrs, parent) {
    var node = document.createElementNS(SVGNS, name);
    for (var k in attrs) node.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(node);
    return node;
  }
  function text(parent, x, y, body, cls, anchor) {
    var t = el('text', { x: x, y: y, 'class': cls || '', 'text-anchor': anchor || 'middle' }, parent);
    t.textContent = body;
    return t;
  }
  function pathFrom(parent, points, attrs) {
    if (!points.length) return null;
    var d = 'M' + points[0][0].toFixed(2) + ' ' + points[0][1].toFixed(2);
    for (var i = 1; i < points.length; i++) d += 'L' + points[i][0].toFixed(2) + ' ' + points[i][1].toFixed(2);
    return el('path', Object.assign({ d: d, fill: 'none' }, attrs || {}), parent);
  }

  /* Per-card colour. Undefined vars fall back to the site accents. */
  function tone(card, fallback) {
    var v = getComputedStyle(card).getPropertyValue('--dir-accent').trim();
    return v || fallback;
  }

  /* ---------- 01 Matrices: A(θ) · unit square ---------- */
  /* A = [[cosθ, −sinθ], [a·sinθ, a·cosθ]] with a = 1.6.
     det A = a = 1.6 exactly: cos²+sin² terms cancel.
     Area scales by 1.6 at every angle. Images of e1, e2 are columns of A. */
  function drawMatrix(g, t, c) {
    var ox = 150, oy = 112;
    function pt(x, y) {
      var th = t * 0.45;
      var co = Math.cos(th), si = Math.sin(th), a = 1.6;
      var X = co * x - si * y, Y = a * si * x + a * co * y;
      return [ox + 52 * X, oy - 52 * Y];
    }
    var i, e1 = pt(1, 0), e2 = pt(0, 1), e11 = pt(1, 1);
    /* grid domain [−1.6, 1.6]² mapped under A; clipped by the viewBox */
    for (i = -16; i <= 16; i += 4) {
      var u = i / 10, pts = [];
      for (var v = -16; v <= 16; v += 2) pts.push(pt(u, v / 10));
      pathFrom(g, pts, { stroke: c, 'stroke-width': 1, opacity: 0.22 });
      pts = [];
      for (v = -16; v <= 16; v += 2) pts.push(pt(v / 10, u));
      pathFrom(g, pts, { stroke: c, 'stroke-width': 1, opacity: 0.22 });
    }
    /* images of e1 and e2: exact columns */
    el('line', { x1: ox, y1: oy, x2: e1[0], y2: e1[1], stroke: c, 'stroke-width': 2.2 }, g);
    el('line', { x1: ox, y1: oy, x2: e2[0], y2: e2[1], stroke: c, 'stroke-width': 2.2 }, g);
    el('circle', { cx: e1[0], cy: e1[1], r: 3.4, fill: c }, g);
    el('circle', { cx: e2[0], cy: e2[1], r: 3.4, fill: c }, g);
    /* A · unit square */
    pathFrom(g, [[ox, oy], e1, e11, e2, [ox, oy]], { stroke: c, 'stroke-width': 2.6, 'stroke-linejoin': 'round' });
    /* axes: straight, undistorted */
    el('line', { x1: 26, y1: oy, x2: 330, y2: oy, stroke: c, 'stroke-width': 1, opacity: 0.5 }, g);
    el('line', { x1: ox, y1: 16, x2: ox, y2: 210, stroke: c, 'stroke-width': 1, opacity: 0.5 }, g);
    text(g, ox, oy - 14, 'A', 'dir-math');
    text(g, (e1[0] + ox) / 2 + 4, (e1[1] + oy) / 2 - 8, 'Ae₁', 'dir-math');
    text(g, (e2[0] + ox) / 2 - 12, (e2[1] + oy) / 2, 'Ae₂', 'dir-math');
    text(g, 318, oy - 8, 'det A = 1.6', 'dir-math-sm', 'end');
  }

  /* ---------- 02 Calculus: f(x)=sin(x), tangent, integral ---------- */
  /* f = sin, f′ = cos. Tangent at (x0, sin x0): y = sin x0 + cos x0·(x−x0).
     Integral fill from 0 to x0 is the true ∫0^x0 sin = 1−cos x0. */
  function drawCalculus(g, t, c) {
    var ox = 40, oy = 128, sc = 40;
    function X(x) { return ox + sc * x; }
    function Y(y) { return oy - sc * y; }
    var i, pts = [];
    for (i = 0; i <= 140; i++) {
      var x = i / 20 - 0.1;
      pts.push([X(x), Y(Math.sin(x))]);
    }
    pathFrom(g, pts, { stroke: c, 'stroke-width': 2.4, 'stroke-linejoin': 'round' });
    var x0 = ((t * 0.35) % 5.8) + 0.2;
    var y0 = Math.sin(x0), dy = Math.cos(x0);
    /* tangent drawn only where it crosses the frame top/bottom edges */
    var t1 = x0 - 3, t2 = x0 + 3;
    var yy1 = y0 + dy * (t1 - x0), yy2 = y0 + dy * (t2 - x0);
    var lo = -2.2, hi = 2.2;
    if (dy > 0.001) { t1 = Math.max(t1, x0 + (lo - y0) / dy); t2 = Math.min(t2, x0 + (hi - y0) / dy); }
    if (dy < -0.001) { t1 = Math.max(t1, x0 + (hi - y0) / dy); t2 = Math.min(t2, x0 + (lo - y0) / dy); }
    if (t2 > t1) pathFrom(g, [[X(t1), Y(y0 + dy * (t1 - x0))], [X(t2), Y(y0 + dy * (t2 - x0))]], { stroke: c, 'stroke-width': 1.4, 'stroke-dasharray': '5 4', opacity: 0.85 });
    /* integral area 0..x0 as a polygon under the curve */
    var area = 'M' + X(0).toFixed(2) + ' ' + Y(0).toFixed(2);
    for (i = 0; i <= 40; i++) {
      var xa = x0 * i / 40;
      area += 'L' + X(xa).toFixed(2) + ' ' + Y(Math.sin(xa)).toFixed(2);
    }
    area += 'L' + X(x0).toFixed(2) + ' ' + Y(0).toFixed(2) + 'Z';
    el('path', { d: area, fill: c, opacity: 0.16 }, g);
    el('circle', { cx: X(x0), cy: Y(y0), r: 4, fill: c }, g);
    el('line', { x1: 14, y1: oy, x2: 332, y2: oy, stroke: c, 'stroke-width': 1, opacity: 0.55 }, g);
    text(g, X(x0), Y(0) + 18, '∫₀^x₀ sin t dt', 'dir-math-sm');
    text(g, x0 > 3.4 ? X(x0) - 34 : X(x0) + 34, Y(y0) - 12, 'f′(x₀)=cos x₀', 'dir-math-sm');
    text(g, 22, oy + 4, '0', 'dir-math-sm');
  }

  /* ---------- 03 Regression: OLS line, residuals ---------- */
  /* Fixed data. Line is the exact least-squares fit: b = Sxy/Sxx,
     a = ȳ − b·x̄. Residuals are vertical segments data−line. */
  function drawRegression(g, t, c) {
    var data = [[0.4, 1.1], [1.2, 1.8], [2.0, 2.9], [2.8, 3.4], [3.6, 4.6], [4.4, 5.3], [5.2, 6.1], [6.0, 7.2]];
    var n = data.length, mx = 0, my = 0, i;
    data.forEach(function (p) { mx += p[0]; my += p[1]; });
    mx /= n; my /= n;
    var sxx = 0, sxy = 0;
    data.forEach(function (p) { sxx += (p[0] - mx) * (p[0] - mx); sxy += (p[0] - mx) * (p[1] - my); });
    var b = sxy / sxx, a = my - b * mx;
    var phase = 0.5 + 0.5 * Math.sin(t * 0.7);
    function X(x) { return 44 + 42 * x; }
    function Y(y) { return 196 - 24 * y; }
    data.forEach(function (p, idx) {
      var yhat = a + b * p[0];
      var op = 0.25 + 0.75 * phase * (idx % 2 ? 1 : 0.6);
      el('line', { x1: X(p[0]), y1: Y(yhat), x2: X(p[0]), y2: Y(p[1]), stroke: c, 'stroke-width': 1.4, opacity: op.toFixed(2) }, g);
      el('circle', { cx: X(p[0]), cy: Y(p[1]), r: 4, fill: c }, g);
      el('circle', { cx: X(p[0]), cy: Y(yhat), r: 2, fill: 'none', stroke: c, 'stroke-width': 1.2 }, g);
    });
    pathFrom(g, [[X(-0.4), Y(a + b * -0.4)], [X(6.8), Y(a + b * 6.8)]], { stroke: c, 'stroke-width': 2.4 });
    var sst = 0, sse = 0;
    data.forEach(function (p) { sst += (p[1] - my) * (p[1] - my); var r = p[1] - (a + b * p[0]); sse += r * r; });
    var r2 = 1 - sse / sst;
    text(g, 318, 30, 'ŷ = a + bx', 'dir-math', 'end');
    text(g, 318, 204, 'R² = ' + r2.toFixed(3), 'dir-math-sm', 'end');
    text(g, 318, 188, 'eᵢ = yᵢ − ŷᵢ', 'dir-math-sm', 'end');
  }

  /* ---------- 04 Geometry: circle, inscribed angle ---------- */
  /* Points on a circle of radius R. Inscribed angle ∠ACB = ½∠AOB (central)
     for the chord AB — drawn from the same centre and the same points. */
  function drawGeometry(g, t, c) {
    var cx = 178, cy = 120, R = 84;
    el('circle', { cx: cx, cy: cy, r: R, fill: 'none', stroke: c, 'stroke-width': 2 }, g);
    el('circle', { cx: cx, cy: cy, r: 2.6, fill: c }, g);
    var aA = -2.35, aB = -0.79; /* radians, fixed chord endpoints */
    var th = -3.6 + 1.15 * (0.5 + 0.5 * Math.sin(t * 0.6));
    function P(a) { return [cx + R * Math.cos(a), cy + R * Math.sin(a)]; }
    var A = P(aA), B = P(aB), C = P(th);
    el('line', { x1: A[0], y1: A[1], x2: B[0], y2: B[1], stroke: c, 'stroke-width': 1.2, opacity: 0.7 }, g);
    el('line', { x1: A[0], y1: A[1], x2: C[0], y2: C[1], stroke: c, 'stroke-width': 2 }, g);
    el('line', { x1: B[0], y1: B[1], x2: C[0], y2: C[1], stroke: c, 'stroke-width': 2 }, g);
    el('line', { x1: cx, y1: cy, x2: A[0], y2: A[1], stroke: c, 'stroke-width': 1.2, 'stroke-dasharray': '4 4', opacity: 0.8 }, g);
    el('line', { x1: cx, y1: cy, x2: B[0], y2: B[1], stroke: c, 'stroke-width': 1.2, 'stroke-dasharray': '4 4', opacity: 0.8 }, g);
    [A, B, C].forEach(function (p) { el('circle', { cx: p[0], cy: p[1], r: 3.6, fill: c }, g); });
    text(g, A[0] - 12, A[1] - 8, 'A', 'dir-math-sm');
    text(g, B[0] + 12, B[1] - 8, 'B', 'dir-math-sm');
    text(g, C[0], C[1] - 12, 'C', 'dir-math-sm');
    text(g, cx + 14, cy + 16, 'O', 'dir-math-sm');
    text(g, 330, 206, '∠ACB = ½∠AOB', 'dir-math-sm', 'end');
    /* right-angle mark between OA and OB radii is not claimed: chord shown dashed only */
  }

  /* ---------- 05 Probability: normal density, axis moves ---------- */
  /* φ(x) = (1/(μ√(2π)))·exp(−(x−μ)²/(2σ²)), σ = 1.
     Curve is μ + the standard shape. Mean line at μ, ±σ lines at μ±1.
     The shaded part is the true area between x and μ (trapezoid sum). */
  function drawProbability(g, t, c) {
    var mu = 1.1 * Math.sin(t * 0.55);
    /* z is the standardised axis: the mean is z = 0, +/-sigma are z = -/+1.
       One X() maps z to px for the curve, the lines, the shade and the
       labels, so every part moves together and nothing lags behind. */
    function X(z) { return 176 + 34 * (z + mu); }
    function Y(y) { return 196 - 150 * y; }
    function phi(z) { return Math.exp(-z * z / 2) / Math.sqrt(2 * Math.PI); }
    var i, pts = [];
    for (i = 0; i <= 160; i++) {
      var z = -3.4 + i * 6.8 / 160;
      pts.push([X(z), Y(phi(z))]);
    }
    pathFrom(g, pts, { stroke: c, 'stroke-width': 2.4, 'stroke-linejoin': 'round' });
    function vline(zv, op, w, dash) {
      var a = { x1: X(zv), y1: Y(0), x2: X(zv), y2: Y(phi(zv)), stroke: c, 'stroke-width': w || 1.4, opacity: op };
      if (dash) a['stroke-dasharray'] = dash;
      el('line', a, g);
    }
    vline(0, 0.95, 2);
    vline(-1, 0.55, 1.2, '4 4');
    vline(1, 0.55, 1.2, '4 4');
    /* P(X <= mu): shade left of the mean, sampled from phi */
    var d = 'M' + X(-3.4).toFixed(2) + ' ' + Y(0).toFixed(2);
    for (i = 0; i <= 80; i++) {
      var zs = -3.4 + i * 3.4 / 80;
      d += 'L' + X(zs).toFixed(2) + ' ' + Y(phi(zs)).toFixed(2);
    }
    d += 'L' + X(0).toFixed(2) + ' ' + Y(0).toFixed(2) + 'Z';
    el('path', { d: d, fill: c, opacity: 0.18 }, g);
    el('line', { x1: 26, y1: Y(0), x2: 332, y2: Y(0), stroke: c, 'stroke-width': 1, opacity: 0.55 }, g);
    text(g, X(0), Y(0) + 18, '\u03bc', 'dir-math-sm');
    text(g, X(-1), Y(0) + 18, '\u03bc\u2212\u03c3', 'dir-math-sm');
    text(g, X(1), Y(0) + 18, '\u03bc+\u03c3', 'dir-math-sm');
    text(g, 318, 34, '\u03c6(x; \u03bc, \u03c3)', 'dir-math', 'end');
  }
  /* ---------- 06 Numerical: Newton on f(x)=x²−2 ---------- */
  /* Iteration x ← x − f(x)/f′(x), f = x²−2, f′ = 2x.
     Each step is exact from the previous point. Tangent segments are the
     true tangents; iterates converge to √2 ≈ 1.41421. Labels show numbers. */
  function drawNumerical(g, t, c) {
    function X(x) { return 40 + 44 * x; }
    function Y(y) { return 128 - 30 * y; }
    function f(x) { return x * x - 2; }
    var i, pts = [];
    for (i = 0; i <= 120; i++) {
      var x = -1.2 + i * 4.4 / 120;
      var y = f(x);
      if (y < -3.4) y = -3.4;
      if (y > 3.4) y = 3.4;
      pts.push([X(x), Y(y)]);
    }
    pathFrom(g, pts, { stroke: c, 'stroke-width': 2.4, 'stroke-linejoin': 'round' });
    el('line', { x1: 14, y1: Y(0), x2: 338, y2: Y(0), stroke: c, 'stroke-width': 1, opacity: 0.55 }, g);
    /* root marker at the true √2 */
    el('line', { x1: X(Math.SQRT2), y1: 30, x2: X(Math.SQRT2), y2: Y(0), stroke: c, 'stroke-width': 1.2, 'stroke-dasharray': '4 4', opacity: 0.8 }, g);
    text(g, X(Math.SQRT2), 24, '√2', 'dir-math-sm');
    /* Newton steps from x0 = 2, showing up to 5 iterates */
    var cycle = (t * 1.1) % 6;
    var showSteps = Math.min(5, Math.floor(cycle) + 1);
    var x = 2, k;
    var seen = [x];
    for (k = 0; k < 5; k++) { x = x - f(x) / (2 * x); seen.push(x); }
    for (k = 0; k < showSteps; k++) {
      var xk = seen[k], xn = seen[k + 1];
      if (Math.abs(2 * xk) < 0.05) continue;
      pathFrom(g, [[X(xk), Y(f(xk))], [X(xn), Y(0)]], { stroke: c, 'stroke-width': 1.6, opacity: 0.9 });
      el('circle', { cx: X(xk), cy: Y(f(xk)), r: 3.4, fill: c }, g);
    }
    el('circle', { cx: X(seen[showSteps]), cy: Y(0), r: 3.4, fill: c }, g);
    text(g, 330, 206, 'x ← x − f(x)/f′(x)', 'dir-math-sm', 'end');
    text(g, X(2) + 4, Y(f(2)) - 10, 'x₀=2', 'dir-math-sm');
    text(g, 330, 34, 'f(x)=x²−2', 'dir-math', 'end');
  }

  var DRAW = {
    matrix: drawMatrix, calculus: drawCalculus, regression: drawRegression,
    geometry: drawGeometry, probability: drawProbability, numerical: drawNumerical
  };

  function buildCard(media) {
    var kind = media.getAttribute('data-dir-kind');
    if (!DRAW[kind]) return null;
    var svg = el('svg', {
      'class': 'dir-svg', viewBox: '0 0 356 224', preserveAspectRatio: 'xMidYMid meet',
      role: 'img', 'aria-hidden': 'true', focusable: 'false'
    });
    var defs = el('defs', {}, svg);
    var gid = 'dbg' + kind;
    var grad = el('linearGradient', { id: gid, x1: 0, y1: 0, x2: 1, y2: 1 }, defs);
    el('stop', { offset: '0%', 'stop-color': 'var(--dir-accent)', 'stop-opacity': 0.20 }, grad);
    el('stop', { offset: '100%', 'stop-color': 'var(--dir-accent)', 'stop-opacity': 0.02 }, grad);
    el('rect', { x: 0, y: 0, width: 356, height: 224, fill: 'url(#' + gid + ')' }, svg);
    var g = el('g', {}, svg);
    media.insertBefore(svg, media.firstChild);
    return { svg: svg, g: g, kind: kind, media: media };
  }

  function frame_cards(cards, t) {
    cards.forEach(function (card) {
      while (card.g.firstChild) card.g.removeChild(card.g.firstChild);
      var c = tone(card.media, 'var(--accent)');
      DRAW[card.kind](card.g, t, c);
    });
  }

  function init() {
    var medias = document.querySelectorAll('.dir-card__media[data-dir-kind]');
    if (!medias.length) return;
    var cards = [];
    medias.forEach(function (m) { var c = buildCard(m); if (c) cards.push(c); });
    if (!cards.length) return;

    if (motionOff()) { frame_cards(cards, 1.3); return; }

    var running = true, visible = true, raf = null, start = null;
    function tick(now) {
      raf = null;
      if (!running || !visible || document.visibilityState === 'hidden') return;
      if (start === null) start = now;
      frame_cards(cards, (now - start) / 1000);
      raf = requestAnimationFrame(tick);
    }
    function ensure() {
      if (raf === null && running && visible && document.visibilityState === 'visible' && !motionOff()) {
        raf = requestAnimationFrame(tick);
      }
    }
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        visible = entries[0].isIntersecting;
        if (visible) ensure();
      }, { threshold: 0.05 }).observe(document.querySelector('#directions') || medias[0]);
    }
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible') ensure();
    });
    reduced.addEventListener && reduced.addEventListener('change', function () {
      cancelAnimationFrame(raf); raf = null;
      if (motionOff()) frame_cards(cards, 1.3); else ensure();
    });
    ensure();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
