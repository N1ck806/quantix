(function () {
  'use strict';

  const BG = '#0a0e1a';
  const TILE_FILL = '#0b101a';
  const BASE_EDGE = 'rgba(255,255,255,0.05)';
  const HOVER_EDGE = '#22d3ee';

  function wallpaperWanted() {
    try {
      if (window.__QX_WALLPAPER__ && window.__QX_WALLPAPER__ !== 'none') return true;
      if (document.documentElement.getAttribute('data-wallpaper-on') !== '1') return false;
      return document.documentElement.getAttribute('data-wallpaper') === 'hexgrid';
    } catch (e) { return false; }
  }

  function isReduced() {
    try {
      if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return true;
      if (document.documentElement.getAttribute('data-animations-off') === '1') return true;
      if (document.documentElement.getAttribute('data-reduced-motion') === '1') return true;
      if (localStorage.getItem('qx:reducedMotion') === '1') return true;
      if (localStorage.getItem('qx:animations') === '0') return true;
    } catch (e) {}
    return false;
  }

  function hexPath(ctx, cx, cy, r) {
    ctx.beginPath();
    for (let i = 0; i < 6; i++) {
      const a = (Math.PI / 180) * (30 + i * 60);
      const x = cx + r * Math.cos(a);
      const y = cy + r * Math.sin(a);
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.closePath();
  }

  class HexGrid {
    constructor(canvas, opts) {
      this.canvas = canvas;
      this.ctx = canvas.getContext('2d');
      this.opts = opts || {};
      this.W = 0;
      this.H = 0;
      this.dpr = 1;
      this.r = 36;
      this.hexW = 0;
      this.rowPitch = 0;
      this.tiles = [];
      this.reduced = isReduced();
      this.mouse = null;
      this.raf = null;
      this.moveScheduled = false;
      this.lastMoveEvent = null;

      this.onResize = this.onResize.bind(this);
      this.onMove = this.onMove.bind(this);
      this.tick = this.tick.bind(this);

      this.resize();
      window.addEventListener('resize', this.onResize);
      if (!this.reduced) {
        window.addEventListener('mousemove', this.onMove, { passive: true });
        window.addEventListener('mouseleave', () => { this.clearHover(); }, { passive: true });
      }
      if (window.matchMedia) {
        const mq = window.matchMedia('(prefers-reduced-motion: reduce)');
        const cb = () => {
          const wasReduced = this.reduced;
          this.reduced = isReduced();
          if (this.reduced !== wasReduced) {
            if (this.reduced) {
              if (this.raf) { cancelAnimationFrame(this.raf); this.raf = null; }
              this.clearHover();
              this.drawStatic();
            } else {
              this.start();
            }
          }
        };
        if (mq.addEventListener) mq.addEventListener('change', cb);
        else if (mq.addListener) mq.addListener(cb);
      }
      if (this.reduced) this.drawStatic();
      else this.start();
    }

    buildGrid() {
      const w = this.W;
      const h = this.H;
      this.r = Math.max(22, Math.min(52, Math.round(Math.min(w, h) / 26)));
      this.hexW = Math.sqrt(3) * this.r;
      this.rowPitch = 1.5 * this.r;
      const cols = Math.ceil(w / this.hexW) + 4;
      const rows = Math.ceil(h / this.rowPitch) + 4;
      const tiles = [];
      for (let row = -2; row < rows; row++) {
        for (let col = -2; col < cols; col++) {
          const x = col * this.hexW + ((row % 2 === 0) ? 0 : this.hexW / 2);
          const y = row * this.rowPitch;
          tiles.push({ x: x, y: y, row: row, col: col, lift: 0, target: 0 });
        }
      }
      this.tiles = tiles;
    }

    resize() {
      this.dpr = Math.min(window.devicePixelRatio || 1, 2);
      this.W = window.innerWidth;
      this.H = window.innerHeight;
      this.canvas.width = Math.round(this.W * this.dpr);
      this.canvas.height = Math.round(this.H * this.dpr);
      this.canvas.style.width = this.W + 'px';
      this.canvas.style.height = this.H + 'px';
      this.ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
      this.buildGrid();
      if (this.mouse) this.applyHover(this.mouse.x, this.mouse.y);
      if (this.reduced) this.drawStatic();
    }

    onResize() {
      this.resize();
    }

    onMove(e) {
      this.lastMoveEvent = e;
      if (this.moveScheduled) return;
      this.moveScheduled = true;
      requestAnimationFrame(() => {
        this.moveScheduled = false;
        const ev = this.lastMoveEvent;
        if (!ev) return;
        this.lastMoveEvent = null;
        this.mouse = { x: ev.clientX, y: ev.clientY };
        if (!this.reduced) this.applyHover(this.mouse.x, this.mouse.y);
      });
    }

    clearHover() {
      this.mouse = null;
      for (let i = 0; i < this.tiles.length; i++) {
        this.tiles[i].target = 0;
      }
    }

    applyHover(mx, my) {
      // reset targets
      for (let i = 0; i < this.tiles.length; i++) this.tiles[i].target = 0;

      // find nearest tile
      let best = null;
      let bestD = Infinity;
      for (let i = 0; i < this.tiles.length; i++) {
        const t = this.tiles[i];
        const dx = t.x - mx;
        const dy = t.y - my;
        const d = dx * dx + dy * dy;
        if (d < bestD) { bestD = d; best = t; }
      }
      if (!best) return;
      const dist = Math.sqrt(bestD);
      if (dist > this.r * 1.25) return;

      best.target = 1;
      const reach = this.r * 4.6;
      for (let i = 0; i < this.tiles.length; i++) {
        const t = this.tiles[i];
        if (t === best) continue;
        const d = Math.hypot(t.x - best.x, t.y - best.y);
        if (d <= reach) {
          const inf = 1 - d / reach;
          const val = inf * inf * 0.42;
          if (val > t.target) t.target = val;
        }
      }
    }

    tick() {
      let dirty = false;
      for (let i = 0; i < this.tiles.length; i++) {
        const t = this.tiles[i];
        const prev = t.lift;
        t.lift += (t.target - t.lift) * 0.2;
        if (Math.abs(t.lift - prev) > 0.0005) dirty = true;
      }
      this.draw();
      if (!this.reduced) this.raf = requestAnimationFrame(this.tick);
    }

    start() {
      if (this.raf) cancelAnimationFrame(this.raf);
      this.raf = requestAnimationFrame(this.tick);
    }

    drawStatic() {
      // draw base grid only
      this.ctx.clearRect(0, 0, this.W, this.H);
      this.ctx.fillStyle = BG;
      this.ctx.fillRect(0, 0, this.W, this.H);
      this.ctx.lineWidth = 1;
      for (let i = 0; i < this.tiles.length; i++) {
        const t = this.tiles[i];
        this.ctx.save();
        this.ctx.translate(t.x, t.y);
        hexPath(this.ctx, 0, 0, this.r);
        this.ctx.fillStyle = TILE_FILL;
        this.ctx.fill();
        this.ctx.strokeStyle = BASE_EDGE;
        this.ctx.stroke();
        this.ctx.restore();
      }
    }

    draw() {
      this.ctx.clearRect(0, 0, this.W, this.H);
      this.ctx.fillStyle = BG;
      this.ctx.fillRect(0, 0, this.W, this.H);

      // base tiles first
      this.ctx.lineWidth = 1;
      for (let i = 0; i < this.tiles.length; i++) {
        const t = this.tiles[i];
        if (t.lift > 0.015) continue;
        this.ctx.save();
        this.ctx.translate(t.x, t.y);
        hexPath(this.ctx, 0, 0, this.r);
        this.ctx.fillStyle = TILE_FILL;
        this.ctx.fill();
        this.ctx.strokeStyle = BASE_EDGE;
        this.ctx.stroke();
        this.ctx.restore();
      }

      // lifted tiles on top
      for (let i = 0; i < this.tiles.length; i++) {
        const t = this.tiles[i];
        if (t.lift <= 0.015) continue;
        const liftPx = t.lift * 5;
        const scale = 1 + t.lift * 0.05;
        this.ctx.save();
        this.ctx.translate(t.x, t.y - liftPx);
        this.ctx.scale(scale, scale);
        hexPath(this.ctx, 0, 0, this.r);
        this.ctx.fillStyle = TILE_FILL;
        this.ctx.fill();

        const alpha = 0.2 + t.lift * 0.75;
        this.ctx.strokeStyle = 'rgba(34,211,238,' + alpha.toFixed(3) + ')';
        this.ctx.lineWidth = 1.2;
        this.ctx.shadowColor = 'rgba(34,211,238,' + (t.lift * 0.9).toFixed(3) + ')';
        this.ctx.shadowBlur = t.lift * 16;
        this.ctx.stroke();
        this.ctx.shadowBlur = 0;
        this.ctx.restore();
      }
    }

    destroy() {
      if (this.raf) cancelAnimationFrame(this.raf);
      this.raf = null;
      window.removeEventListener('resize', this.onResize);
      window.removeEventListener('mousemove', this.onMove);
    }
  }

  function init() {
    if (!wallpaperWanted()) return;
    if (document.querySelector('.hex-grid-canvas')) return;
    const canvas = document.createElement('canvas');
    canvas.className = 'hex-grid-canvas';
    canvas.setAttribute('aria-hidden', 'true');
    const anchor = document.querySelector('.qx-bg');
    if (anchor && anchor.parentNode) {
      if (anchor.nextSibling) anchor.parentNode.insertBefore(canvas, anchor.nextSibling);
      else anchor.parentNode.appendChild(canvas);
    } else {
      document.body.insertBefore(canvas, document.body.firstChild);
    }
    const instance = new HexGrid(canvas);
    window.HexGrid = HexGrid;
    window.__hexGrid = instance;
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
