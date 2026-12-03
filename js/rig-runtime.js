// Generic 2D skeletal sprite-puppet runtime (Canvas 2D, no dependencies).
//
// A rig is a tree of nodes. Each node has a local transform
//   T(at) · R(rot) · S(sx, sy)
// relative to its parent's origin. A node can draw a sprite (offset by
// -pivot, i.e. `pivot` is the sprite pixel that sits on the node origin)
// or call a custom draw(ctx, node, rig) in its local space. Everything
// below a node inherits its movement. Drawables are sorted by `z` each
// frame, so render order can change per pose.

export class Mat {
  constructor(a = 1, b = 0, c = 0, d = 1, e = 0, f = 0) { this.a = a; this.b = b; this.c = c; this.d = d; this.e = e; this.f = f; }
  mul(m) {
    return new Mat(
      this.a * m.a + this.c * m.b, this.b * m.a + this.d * m.b,
      this.a * m.c + this.c * m.d, this.b * m.c + this.d * m.d,
      this.a * m.e + this.c * m.f + this.e, this.b * m.e + this.d * m.f + this.f);
  }
  static local(x, y, rotDeg, sx, sy) {
    const r = rotDeg * Math.PI / 180, cs = Math.cos(r), sn = Math.sin(r);
    return new Mat(cs * sx, sn * sx, -sn * sy, cs * sy, x, y);
  }
  apply(x, y) { return [this.a * x + this.c * y + this.e, this.b * x + this.d * y + this.f]; }
}

export function loadImages(names, base) {
  const out = {};
  return Promise.all(names.map(n => new Promise((res) => {
    const im = new Image();
    im.onload = () => { out[n] = im; res(); };
    im.onerror = () => { console.warn('missing sprite', n); res(); };
    im.src = `${base}/${n}.png`;
  }))).then(() => out);
}

const BASE_KEYS = ['at', 'rot', 'sx', 'sy', 'z', 'alpha', 'visible', 'sprite', 'pivot'];

export class Rig {
  constructor(nodeDefs, images) {
    this.images = images;
    this.nodes = {};
    this.order = [];
    for (const d of nodeDefs) {
      const n = {
        id: d.id, parent: d.parent || null, at: d.at || [0, 0], rot: d.rot || 0,
        sx: d.sx ?? d.scale ?? 1, sy: d.sy ?? d.scale ?? 1, z: d.z ?? 0, alpha: d.alpha ?? 1,
        visible: d.visible ?? true, sprite: d.sprite || null, pivot: d.pivot || [0, 0],
        draw: d.draw || null, children: [], meta: d.meta || {},
      };
      n.base = {};
      for (const k of BASE_KEYS) n.base[k] = Array.isArray(n[k]) ? [...n[k]] : n[k];
      this.nodes[n.id] = n;
      this.order.push(n);
    }
    for (const n of this.order) if (n.parent) this.nodes[n.parent].children.push(n);
    this.roots = this.order.filter(n => !n.parent);
  }

  reset() {
    for (const n of this.order) for (const k of BASE_KEYS) {
      const v = n.base[k];
      n[k] = Array.isArray(v) ? [...v] : v;
    }
  }

  // world transforms (+ inherited alpha / visibility)
  solve(rootMat) {
    const walk = (n, parentMat, parentAlpha, parentVis) => {
      n.world = parentMat.mul(Mat.local(n.at[0], n.at[1], n.rot, n.sx, n.sy));
      n.worldAlpha = parentAlpha * n.alpha;
      n.worldVisible = parentVis && n.visible;
      for (const c of n.children) walk(c, n.world, n.worldAlpha, n.worldVisible);
    };
    for (const r of this.roots) walk(r, rootMat, 1, true);
  }

  render(ctx, rootMat, opts = {}) {
    this.solve(rootMat);
    const list = this.order.filter(n => n.worldVisible && n.worldAlpha > 0.001 && (n.sprite || n.draw));
    list.sort((p, q) => p.z - q.z);
    for (const n of list) {
      const m = n.world;
      ctx.setTransform(m.a, m.b, m.c, m.d, m.e, m.f);
      ctx.globalAlpha = n.worldAlpha;
      if (n.draw) n.draw(ctx, n, this);
      else {
        const im = this.images[n.sprite];
        if (im) ctx.drawImage(im, -n.pivot[0], -n.pivot[1]);
      }
    }
    ctx.globalAlpha = 1;
    if (opts.debug) this.drawDebug(ctx);
  }

  drawDebug(ctx) {
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.lineWidth = 1;
    for (const n of this.order) {
      if (!n.worldVisible) continue;
      const [x, y] = n.world.apply(0, 0);
      if (n.parent) {
        const [px, py] = this.nodes[n.parent].world.apply(0, 0);
        ctx.strokeStyle = 'rgba(0,255,200,.55)';
        ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(x, y); ctx.stroke();
      }
      ctx.fillStyle = '#ffd400';
      ctx.beginPath(); ctx.arc(x, y, 2.5, 0, Math.PI * 2); ctx.fill();
    }
  }
}

// Critically-damped smoothing toward a target (frame-rate independent).
export function approach(cur, target, dt, halfLife) {
  if (halfLife <= 0) return target;
  return target + (cur - target) * Math.pow(0.5, dt / halfLife);
}

// Simple damped spring for secondary motion (hair, ribbon).
export class Spring {
  constructor(k = 120, damping = 12) { this.k = k; this.c = damping; this.x = 0; this.v = 0; }
  step(target, dt) {
    const a = this.k * (target - this.x) - this.c * this.v;
    this.v += a * dt; this.x += this.v * dt;
    return this.x;
  }
}
