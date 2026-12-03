// Demi's puppet, built from layers cut out of her A-pose reference (assets/ref).
//
// Units are reference-frame pixels (1024 x 1536). Every layer keeps the frame
// coordinates it was cut from (assets/ref/layers.json), so pivots below are the
// joints' positions in the original drawing and the rest pose reproduces it exactly.
// Expressions and gestures the drawing doesn't contain (open mouths, hand poses,
// clasped hands) come from the asset sheets in assets/.
// _R / _L are Demi's anatomical sides: _R is on the viewer's left.

import { Spring, drawWarped } from './rig-runtime.js';

const HAND_K = 1.1;        // sheet hand art → reference scale
const MOUTH_K = 0.36;      // sheet mouth art → reference scale
const ARM_REST = 15;       // the drawing's arms are raised this far above "arms down"

// ------------------------------------------------------------ parameters (guide §20)
export const PARAMS = {
  Head_X: [-30, 30, 0], Head_Y: [-30, 30, 0], Head_Z: [-30, 30, 0],
  Eye_X: [-1, 1, 0], Eye_Y: [-1, 1, 0],
  Eye_Open_L: [0, 1, 1], Eye_Open_R: [0, 1, 1], Eye_Smile: [0, 1, 0], Pupil_Size: [0.5, 1.5, 1],
  Brow_L: [-1, 1, 0], Brow_R: [-1, 1, 0], Brow_Form: [-1, 1, 0],
  Mouth_Open: [0, 1, 0], Mouth_Form: [-1, 1, 0.3], Mouth_Width: [0, 1, 0.5], Mouth_Round: [0, 1, 0],
  Tongue_Position: [-1, 1, 0], Teeth_Show: [0, 1, 1],
  Blush: [0, 1, 0],
  Body_X: [-1, 1, 0], Body_Y: [-1, 1, 0], Body_Z: [-1, 1, 0], Breathing: [0, 1, 0],
  Hair_Sway: [-1, 1, 0], Ribbon_Sway: [-1, 1, 0],
  Arm_Rotation_R: [-60, 160, 0], Arm_Rotation_L: [-60, 160, 0],
  Elbow_Bend_R: [-150, 170, 8], Elbow_Bend_L: [-150, 170, 8],   // negative = forearm swings outward/up
  Wrist_Rotation_R: [-60, 60, 0], Wrist_Rotation_L: [-60, 60, 0],
  Arm_Reach_R: [0, 1, 0], Arm_Reach_L: [0, 1, 0],   // forearm pointing toward the viewer (foreshortened)
  Arm_Forward_R: [0, 1, 0], Arm_Forward_L: [0, 1, 0],   // upper arm toward the viewer: elbow raised forward (foreshortened)
  Hip_Rotation_R: [-25, 45, 0], Hip_Rotation_L: [-25, 45, 0],
  Knee_Bend_R: [0, 90, 0], Knee_Bend_L: [0, 90, 0],
  Ankle_Rotation_R: [-30, 30, 0], Ankle_Rotation_L: [-30, 30, 0],
};
export const DISCRETE = {
  Hand_Pose_R: 'resting', Hand_Pose_L: 'resting',
  Mouth_Mode: 'sprite',          // 'sprite' = premade mouth shapes, 'modular' = cavity/teeth/tongue
  Arm_Front_R: 'front', Arm_Front_L: 'front',   // 'front' | 'face' (in front of face) | 'back'
};
export function defaultParams() {
  const p = {};
  for (const [k, v] of Object.entries(PARAMS)) p[k] = v[2];
  return Object.assign(p, DISCRETE);
}

export async function loadLayout(base = './assets') {
  const layout = await (await fetch(`${base}/ref/layers.json`)).json();
  layout.hands = await (await fetch(`${base}/hands/hands.json`)).json();
  return layout;
}

// ------------------------------------------------------------ hand pose library (guide §14)
// `resting` is her own glove from the reference. The others come from the body sheet, re-cut
// by tools/build_hands.py: each has a glove wrist that runs on into the sleeve, and fitting
// data (assets/hands/hands.json): `mouth` = the point on the wrist axis that sits at the cuff
// mouth, `dir` = wrist→fingers angle in the sprite, `scale` = sheet px → reference px (makes
// the wrist the width of her own). Each arm gets the drawing whose thumb and fingers suit it;
// `_m` is the mirrored drawing.
const HAND_SET = {
  relaxed: { R: 'relaxed_r', L: 'relaxed_r_m' }, hang: { R: 'resting_r', L: 'resting_l' },
  back: { R: 'back_r', L: 'back_l' }, fist: { R: 'fist_r', L: 'fist_l' },
  present: { R: 'present_l', L: 'present_r' },           // palm up, fingers pointing outward
  wave: { R: 'wave', L: 'wave_m' }, palm: { R: 'palm', L: 'palm_m' },
  point: { R: 'point', L: 'point_m' }, loose: { R: 'loose', L: 'loose_m' },
  ok: { R: 'ok', L: 'ok_m' }, thumbsup: { R: 'thumbsup', L: 'thumbsup_m' },
  peace: { R: 'peace', L: 'peace_m' }, idea: { R: 'idea', L: 'idea_m' },
  fist_raised: { R: 'fist_raised', L: 'fist_raised_m' }, resting_alt: { R: 'resting_alt', L: 'resting_alt_m' },
};
export const HAND_POSES = ['resting', ...Object.keys(HAND_SET), 'clasped', 'hidden'];
function handArt(pose, side) {
  const name = HAND_SET[pose]?.[side], f = name && LAYOUT.hands[name];
  return f ? { sprite: 'hands/' + name, ...f } : null;
}
// A sheet hand, pivoting at the cuff mouth. When the forearm points toward the viewer the
// hand is in front of the cuff; then only the part past the mouth is drawn (the rest of the
// wrist is meant to be inside the sleeve).
function drawHand(ctx, node, rig) {
  const im = rig.images[node.meta.sprite], f = node.meta.fit;
  if (!im) return;
  ctx.save();
  if (node.meta.front) {
    const r = f.dir * Math.PI / 180, dx = Math.cos(r), dy = Math.sin(r), px = -dy, py = dx, B = 600, b = -2;
    ctx.beginPath();
    ctx.moveTo(dx * b + px * B, dy * b + py * B); ctx.lineTo(dx * b - px * B, dy * b - py * B);
    ctx.lineTo(dx * B - px * B, dy * B - py * B); ctx.lineTo(dx * B + px * B, dy * B + py * B);
    ctx.closePath(); ctx.clip();
  }
  const bend = node.meta.bend || 0;
  if (Math.abs(bend) < 0.5) ctx.drawImage(im, -f.mouth[0], -f.mouth[1]);
  else drawWarped(ctx, im, f.mouth, wristBend(f, bend), 14);
  ctx.restore();
}
// Wrist joint inside the hand sprite: the glove's wrist (from the cuff to the joint) stays in line
// with the sleeve, the hand turns about the joint, blended over a short band so the glove bends
// round. Without this the whole glove pivots at the cuff and its wrist swings out of the sleeve.
function wristBend(f, deg) {
  const r = f.dir * Math.PI / 180, ux = Math.cos(r), uy = Math.sin(r);
  const tj = 9 / f.scale, B = 7 / f.scale, a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
  const jx = ux * tj, jy = uy * tj;
  return (x, y) => {
    const t = x * ux + y * uy;
    let w = (t - (tj - B)) / (2 * B); w = Math.max(0, Math.min(1, w)); w = w * w * (3 - 2 * w);
    if (w <= 0) return [x, y];
    const ca = 1 + (c - 1) * w, sa = s * w, n = Math.hypot(ca, sa), qx = x - jx, qy = y - jy;
    const cw = ca / n, sw = sa / n;
    return [jx + cw * qx - sw * qy, jy + sw * qx + cw * qy];
  };
}
// the opening of the cuff, seen when the forearm points toward the viewer
function drawCuffHole(ctx, node) {
  const k = node.meta.open || 0;
  if (k <= 0.01) return;
  const rx = 23, ry = Math.max(2, 23 * k);
  ctx.save();
  ctx.rotate((node.meta.axis || 0) * Math.PI / 180);
  ctx.beginPath(); ctx.ellipse(0, 0, ry, rx, 0, 0, Math.PI * 2);
  const g = ctx.createRadialGradient(0, 0, 2, 0, 0, rx);
  // the inside of a white cuff: lining in soft shadow, darker toward the arm, a thin rim line
  g.addColorStop(0, '#4a504c'); g.addColorStop(0.6, '#7d8480'); g.addColorStop(1, '#c9cdca');
  ctx.fillStyle = g; ctx.fill();
  ctx.lineWidth = 1.1; ctx.strokeStyle = 'rgba(60,52,52,0.8)'; ctx.stroke();
  ctx.restore();
}

// ------------------------------------------------------------ helpers
let LAYOUT = null;
const lay = (name) => LAYOUT.layers[name];
// draw a reference layer at its own frame position, relative to a node at frame point `pos`
function drawLayer(ctx, im, name, pos, dx = 0, dy = 0) {
  const L = lay(name);
  if (im) ctx.drawImage(im, L.x - pos[0] + dx, L.y - pos[1] + dy);
}

// ------------------------------------------------------------ eyes (guide §5-6)
// Her own eye pieces: the sclera doubles as the clip mask, the iris (with its own
// pupil and highlights) is drawn 'source-atop', and the eyelid erases from the top
// along the real lash curve while the lash layer moves down with it.
const eyeCache = {};
function eyeData(side, images) {
  if (eyeCache[side]) return eyeCache[side];
  const S = lay('eye_white_' + side), Lh = lay('upper_lash_' + side);
  const ox = Math.min(S.x, Lh.x) - 2, oy = Math.min(S.y, Lh.y) - 2;
  const W = Math.max(S.x + S.w, Lh.x + Lh.w) - ox + 2, Hh = Math.max(S.y + S.h, Lh.y + Lh.h) - oy + 2;
  const c = document.createElement('canvas'); c.width = W; c.height = Hh;
  const g = c.getContext('2d', { willReadFrequently: true });
  const top = new Array(W).fill(null), bot = new Array(W).fill(null), lashBot = new Array(W).fill(null);
  try {
    g.drawImage(images['ref/eye_white_' + side], S.x - ox, S.y - oy);
    let d = g.getImageData(0, 0, W, Hh).data;
    for (let x = 0; x < W; x++) for (let y = 0; y < Hh; y++) if (d[(y * W + x) * 4 + 3] > 100) { if (top[x] === null) top[x] = y; bot[x] = y; }
    g.clearRect(0, 0, W, Hh); g.drawImage(images['ref/upper_lash_' + side], Lh.x - ox, Lh.y - oy);
    d = g.getImageData(0, 0, W, Hh).data;
    for (let x = 0; x < W; x++) for (let y = 0; y < Hh; y++) if (d[(y * W + x) * 4 + 3] > 100 && (top[x] === null || y < top[x] + 4)) lashBot[x] = y;
  } catch (e) { /* tainted canvas (file://): elliptical estimate */
    for (let x = 0; x < W; x++) { const u = (x / W) * 2 - 1, h = Math.sqrt(Math.max(0, 1 - u * u)); top[x] = Hh * (0.5 - 0.42 * h); bot[x] = Hh * (0.5 + 0.42 * h); }
  }
  let y0 = Hh, y1 = 0, x0 = W, x1 = 0;
  for (let x = 0; x < W; x++) if (top[x] !== null) { y0 = Math.min(y0, top[x]); y1 = Math.max(y1, bot[x]); x0 = Math.min(x0, x); x1 = Math.max(x1, x); }
  for (let x = 0; x < W; x++) { if (lashBot[x] === null) lashBot[x] = top[x] ?? y0; }
  const off = document.createElement('canvas'); off.width = W; off.height = Hh;
  const full = document.createElement('canvas'); full.width = W; full.height = Hh; full.dynamic = true;
  return (eyeCache[side] = { W, H: Hh, ox, oy, top, bot, lashBot, y0, y1, x0, x1, off, octx: off.getContext('2d'), full, fctx: full.getContext('2d') });
}

function drawEye(ctx, node, rig) {
  const side = node.meta.side, im = rig.images, e = eyeData(side, im), s = node.meta.state, pos = node.meta.pos;
  const open = Math.max(0, Math.min(1, s.open));
  if (open < 0.12) {                                   // fully shut: closed-eye art
    const C = lay('eye_closed_' + side), cl = im['ref/eye_closed_' + side];
    ctx.save();
    ctx.translate(C.x + C.w / 2 - pos[0], C.y + C.h / 2 - pos[1] + 1);
    if (s.smile > 0.5) ctx.scale(0.95, -1.15);          // happy ^ ^ eyes
    const st = node.meta.st || [1, 1];
    ctx.scale(st[0], st[1]);
    ctx.drawImage(cl, -C.w / 2, -C.h / 2);
    ctx.restore();
    return;
  }
  const { W, H: Hh, ox, oy } = e, o = e.octx;
  o.globalCompositeOperation = 'source-over';
  o.clearRect(0, 0, W, Hh);
  drawLayer(o, im['ref/eye_white_' + side], 'eye_white_' + side, [ox, oy]);
  o.globalCompositeOperation = 'source-atop';
  const info = LAYOUT.meta.eyes[side], [rx, ry] = info.iris_r;
  const gx = s.gx * rx * 0.75, gy = s.gy * ry * 0.4;
  drawLayer(o, im['ref/iris_' + side], 'iris_' + side, [ox, oy], gx, gy);
  if (s.pupil > 1.02) {                                // dilation over the drawn pupil
    o.fillStyle = 'rgba(22,24,14,0.92)';
    o.beginPath();
    o.ellipse(info.iris_c[0] - ox + gx, info.iris_c[1] - oy + gy - 1, rx * 0.22 * s.pupil * 1.25, ry * 0.36 * s.pupil, 0, 0, Math.PI * 2);
    o.fill();
  }
  // eyelids
  const span = e.y1 - e.y0;
  const d = (1 - open) * span * 0.95;
  const lift = s.smile * span * 0.32 + (1 - open) * span * 0.08;    // lower lid rises a little
  o.globalCompositeOperation = 'destination-out';
  o.beginPath(); o.moveTo(0, 0);
  for (let x = 0; x < W; x++) o.lineTo(x, e.lashBot[x] - 1 + d);
  o.lineTo(W, 0); o.closePath(); o.fill();
  if (lift > 0.4) {
    o.beginPath(); o.moveTo(0, Hh);
    for (let x = 0; x < W; x++) o.lineTo(x, (e.bot[x] ?? e.y1) + 1 - lift * Math.sin(Math.PI * Math.max(0, Math.min(1, (x - e.x0) / (e.x1 - e.x0)))));
    o.lineTo(W, Hh); o.closePath(); o.fill();
  }
  o.globalCompositeOperation = 'source-over';
  // lash over the eye, then the whole eye goes onto the face (through the face warp when turned)
  const f = e.fctx;
  f.clearRect(0, 0, W, Hh);
  f.drawImage(e.off, 0, 0);
  f.save();
  f.translate(0, d);
  f.translate(W / 2, e.y0); f.scale(1, 1 - 0.3 * (1 - open)); f.translate(-W / 2, -e.y0);
  drawLayer(f, im['ref/upper_lash_' + side], 'upper_lash_' + side, [ox, oy]);
  f.restore();
  if (node.meta.warp) drawWarped(ctx, e.full, [pos[0] - ox, pos[1] - oy], node.meta.warp, 8);
  else ctx.drawImage(e.full, ox - pos[0], oy - pos[1]);
}

// ------------------------------------------------------------ mouth (guide §8-9)
export function chooseMouth(open, form, width, round, pursed) {
  if (pursed > 0.5) return 'mouth_pursed';
  if (open < 0.07) {
    if (form > 0.15) return 'ref/mouth_smile';
    if (form < -0.3) return 'mouth_frown';
    return 'mouth_neutral';
  }
  if (round > 0.5) return open < 0.4 ? 'mouth_round_small' : open < 0.75 ? 'mouth_round_medium' : 'mouth_surprise';
  if (open < 0.3) return width > 0.62 ? 'mouth_wide_small' : 'mouth_small_open';
  if (open < 0.6) return form > 0.5 ? 'mouth_smile_open' : 'mouth_wide_medium';
  if (form > 0.75) return 'mouth_laugh';
  if (form > 0.45) return 'mouth_grin';
  return width < 0.35 ? 'mouth_round_large' : 'mouth_wide_large';
}

function drawMouth(ctx, node, rig) {
  const s = node.meta.state, im = rig.images;
  if (s.mode !== 'modular') {
    const m = im[s.sprite];
    if (!m) return;
    const kx = 0.85 + 0.3 * s.width;
    if (s.sprite === 'ref/mouth_smile') {               // her own smile, a touch deeper with Mouth_Form
      ctx.scale(kx, 0.8 + 0.5 * Math.max(0, s.form));
      ctx.drawImage(m, -m.width / 2, -m.height / 2);
      return;
    }
    ctx.scale(MOUTH_K * kx, MOUTH_K);
    ctx.drawImage(m, -m.width / 2, -m.height * 0.35);
    return;
  }
  // layered mouth: cavity + teeth + tongue clipped to a parametric lip shape
  ctx.scale(MOUTH_K, MOUTH_K);
  const W = 70 * (0.65 + 0.6 * s.width) * (1 - 0.35 * s.round);
  const open = s.open, f = s.form;
  const Hm = 58 * open * (1 + 0.3 * s.round);
  const cy = -f * 7;
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  if (open < 0.05) {
    ctx.strokeStyle = '#7a3a3a'; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(-W / 2, cy); ctx.quadraticCurveTo(0, f * 9, W / 2, cy); ctx.stroke();
    return;
  }
  const upY = -Hm * 0.12 + f * 5, loY = Hm * (1.05 + 0.2 * f);
  const path = new Path2D();
  path.moveTo(-W / 2, cy);
  path.bezierCurveTo(-W * 0.25, upY - 2, W * 0.25, upY - 2, W / 2, cy);
  path.bezierCurveTo(W * 0.3, loY, -W * 0.3, loY, -W / 2, cy);
  path.closePath();
  ctx.save();
  ctx.clip(path);
  const top = Math.min(upY, cy) - 4, bottom = loY;
  ctx.drawImage(im.mouth_cavity, -W / 2 - 2, top, W + 4, bottom - top + 6);
  const tongue = im.tongue, tw = W * 0.72, th = tw * tongue.height / tongue.width;
  ctx.drawImage(tongue, -tw / 2 + s.tongue * W * 0.08, bottom * 0.72 - th * 0.35 - s.tongue * Hm * 0.25, tw, th);
  if (s.teeth > 0.3) {
    const tu = im.teeth_upper, tuw = W * 0.86;
    ctx.drawImage(tu, -tuw / 2, upY - 6, tuw, tuw * tu.height / tu.width * 0.8);
    if (open > 0.45 && f > 0.2) {
      const tl = im.teeth_lower, tlw = W * 0.7;
      ctx.drawImage(tl, -tlw / 2, bottom * 0.78 - 8, tlw, tlw * tl.height / tl.width * 0.7);
    }
  }
  ctx.restore();
  ctx.strokeStyle = '#4a1f25'; ctx.lineWidth = 3.5; ctx.stroke(path);
}

function drawBlush(ctx, node) {
  const a = node.meta.state.a || 0;
  if (a < 0.01) return;
  ctx.save();
  ctx.scale(1, 0.45);
  const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 16);
  g.addColorStop(0, `rgba(240,110,120,${0.55 * a})`); g.addColorStop(1, 'rgba(240,110,120,0)');
  ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, 16, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

// Paired-hand sprite (clasped hands) replaces both hands, fitted to the two wrists.
// drawn with the forearms rising from below; flipped so they hang clasped from arms coming down,
// and mirrored. a/b sit ~10 px up the glove wrists from their ends, so the ends go into the cuffs
const PAIRS = { clasped: { sprite: 'hands_clasped', a: [23, 93], b: [119, 87], flipY: true, flipX: true } };
function drawPairedHands(ctx, node, rig) {
  const pr = PAIRS[node.meta.pair || 'clasped'], im = rig.images[pr.sprite];
  if (!im) return;
  const [x1, y1] = rig.nodes.wrist_R.world.apply(0, 0), [x2, y2] = rig.nodes.wrist_L.world.apply(0, 0);
  const fy = (p) => [pr.flipX ? im.width - p[0] : p[0], pr.flipY ? im.height - p[1] : p[1]];
  const A = fy(pr.flipX ? pr.b : pr.a), B = fy(pr.flipX ? pr.a : pr.b);   // A: the wrist on screen-left
  const dx = B[0] - A[0], dy = B[1] - A[1];
  const sa = Math.atan2(dy, dx), wa = Math.atan2(y2 - y1, x2 - x1);
  const ref = Math.hypot(rig.nodes.torso.world.a, rig.nodes.torso.world.b) * HAND_K;
  const k = Math.max(0.85 * ref, Math.min(1.2 * ref, Math.hypot(x2 - x1, y2 - y1) / Math.hypot(dx, dy)));
  const r = wa - sa, c = Math.cos(r) * k, s = Math.sin(r) * k;
  const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, ax = (A[0] + B[0]) / 2, ay = (A[1] + B[1]) / 2;
  ctx.setTransform(c, s, -s, c, mx - (c * ax - s * ay), my - (s * ax + c * ay));
  if (pr.flipX) { ctx.translate(im.width, 0); ctx.scale(-1, 1); }
  if (pr.flipY) { ctx.translate(0, im.height); ctx.scale(1, -1); }
  ctx.drawImage(im, 0, 0);
}

// ------------------------------------------------------------ node hierarchy (guide §18-19)
// Each node is placed at its joint's frame position `pos`; `at` is derived from the parent.
let ARMDIR = { R: 121, L: 59 };

export function buildNodes(layout) {
  LAYOUT = layout;
  const M = layout.meta, n = [], P = {};
  ARMDIR = { R: M.arms.R.dir, L: M.arms.L.dir };
  const add = (d) => {
    const pos = d.pos || P[d.parent] || [0, 0];
    P[d.id] = pos;
    const pp = d.parent ? P[d.parent] : [0, 0];
    const out = Object.assign({}, d, { at: d.at || [pos[0] - pp[0], pos[1] - pp[1]] });
    out.meta = Object.assign({ pos }, d.meta || {});
    if (d.layer) { const L = layout.layers[d.layer]; out.sprite = 'ref/' + d.layer; out.pivot = [pos[0] - L.x, pos[1] - L.y]; }
    delete out.pos; delete out.layer;
    n.push(out); return out;
  };
  const cx = M.frame[0] / 2;
  add({ id: 'root', pos: [0, 0], at: [-cx, -770] });
  add({ id: 'body', parent: 'root', pos: [512, 640] });
  // ---- lower body
  add({ id: 'pelvis', parent: 'body', layer: 'pelvis', pos: [512, 640], z: 6 });
  const LEG = { R: { hip: [446, 692], knee: [454, 1046], ankle: [466, 1350] }, L: { hip: [578, 692], knee: [570, 1046], ankle: [558, 1350] } };
  for (const side of ['R', 'L']) {
    const j = LEG[side];
    add({ id: `thigh_${side}`, parent: 'pelvis', layer: `thigh_${side}`, pos: j.hip, z: 5.5 });
    add({ id: `shin_${side}`, parent: `thigh_${side}`, layer: `shin_${side}`, pos: j.knee, z: 5 });
    add({ id: `boot_${side}`, parent: `shin_${side}`, layer: `boot_${side}`, pos: j.ankle, z: 4.8 });
  }
  // ---- torso
  add({ id: 'torso', parent: 'body', layer: 'torso', pos: [512, 600], z: 8 });
  add({ id: 'ribbon', parent: 'torso', layer: 'ribbon', pos: [514, 290], z: 11 });
  add({ id: 'neck', parent: 'torso', layer: 'neck', pos: [512, 600], z: 7.9 });   // behind the collar
  // ---- arms (shoulder → elbow → wrist, all at the drawing's joints)
  for (const side of ['R', 'L']) {
    const A = M.arms[side], dr = A.dir * Math.PI / 180;
    const wrist = [A.W[0] - Math.cos(dr) * 3, A.W[1] - Math.sin(dr) * 3];     // the cuff mouth
    add({ id: `shoulder_${side}`, parent: 'torso', pos: A.P });
    add({ id: `upper_arm_${side}`, parent: `shoulder_${side}`, layer: `upper_arm_${side}`, pos: A.P, z: 10.2 });
    add({ id: `forearm_${side}`, parent: `shoulder_${side}`, layer: `forearm_${side}`, pos: A.E, z: 10.1 });
    add({ id: `wrist_${side}`, parent: `forearm_${side}`, pos: wrist });
    add({ id: `hand_${side}`, parent: `wrist_${side}`, layer: `hand_${side}`, pos: wrist, z: 10.0, meta: {} });
    add({ id: `cuffhole_${side}`, parent: `forearm_${side}`, pos: wrist, draw: drawCuffHole, z: 10.11, meta: {} });
  }
  add({ id: 'hands_pair', parent: 'torso', draw: drawPairedHands, z: 10.05, visible: false });   // under the cuffs: the glove wrists go into the sleeves
  // ---- head (pivot at the neck)
  add({ id: 'head', parent: 'torso', pos: [515, 256] });
  add({ id: 'hair_back', parent: 'head', layer: 'hair_back', pos: [515, 256], z: 1, meta: { root: 110, sway: 0.7 } });
  add({ id: 'hair_bun', parent: 'head', layer: 'hair_bun', pos: [515, 256], z: 0.9, meta: { root: 110 } });   // behind the whole head
  add({ id: 'hair_under', parent: 'head', layer: 'hair_under', pos: [515, 256], z: 7.85 });   // behind the neck
  add({ id: 'face_base', parent: 'head', layer: 'face_base', pos: [515, 256], z: 12 });
  add({ id: 'eye_corner', parent: 'head', layer: 'eye_corner', pos: [515, 256], z: 14.1 });   // lash tails: ride the face
  add({ id: 'face', parent: 'head', pos: [515, 256] });
  const F = (d) => add(Object.assign({ parent: 'face' }, d));
  F({ id: 'blush_R', pos: [480, 210], draw: drawBlush, z: 13, meta: { state: {} } });
  F({ id: 'blush_L', pos: [566, 210], draw: drawBlush, z: 13, meta: { state: {} } });
  const E = M.eyes;
  F({ id: 'eye_R', pos: E.R.iris_c, draw: drawEye, z: 14, meta: { side: 'R', state: {} } });
  F({ id: 'eye_L', pos: E.L.iris_c, draw: drawEye, z: 14, meta: { side: 'L', state: {} } });
  const bR = layout.layers.brow_R, bL = layout.layers.brow_L;
  F({ id: 'brow_R', layer: 'brow_R', pos: [bR.x + bR.w / 2, bR.y + bR.h / 2], z: 14.2 });
  F({ id: 'brow_L', layer: 'brow_L', pos: [bL.x + bL.w / 2, bL.y + bL.h / 2], z: 14.2 });
  const ms = layout.layers.mouth_smile;
  F({ id: 'mouth', pos: [ms.x + ms.w / 2, ms.y + ms.h / 2], draw: drawMouth, z: 15, meta: { state: {} } });
  add({ id: 'hair_front', parent: 'head', layer: 'hair_front', pos: [515, 256], z: 16, meta: { root: 120, sway: 1 } });
  add({ id: 'hat', parent: 'head', layer: 'hat', pos: [515, 256], z: 17 });
  return n;
}

// sprites the rig can show (preloaded); 'ref/…' names come from assets/ref
export function spriteList(layout) {
  const s = new Set(Object.keys(layout.layers).map(k => 'ref/' + k));
  for (const k of Object.keys(layout.hands || {})) s.add('hands/' + k);
  ['mouth_neutral', 'mouth_small_open', 'mouth_wide_small', 'mouth_wide_medium',
    'mouth_wide_large', 'mouth_round_small', 'mouth_round_medium', 'mouth_round_large', 'mouth_pursed', 'mouth_smile_open',
    'mouth_grin', 'mouth_laugh', 'mouth_surprise', 'mouth_frown', 'mouth_cavity', 'teeth_upper', 'teeth_lower', 'tongue',
    'hands_clasped'].forEach(x => s.add(x));
  return [...s];
}

// ------------------------------------------------------------ warp deformers (3D turns)
// Head turns are done the way Live2D rigs do them: every head layer is deformed over a
// curved surface instead of being slid flat. A point at horizontal offset dx from the
// head's axis sits at angle asin(dx/r) on the surface; turning adds yaw·cos(angle), so
// the silhouette stays put while the interior slides around the curve: the side turning
// toward the viewer widens and the far side compresses. Layers in front (bangs) use a
// larger radius than the face and so travel further: that difference is the parallax.
// Pitch works the same way vertically.
const HEAD_C = [8, -84];
const BRIM_Y = -150;                      // head-local y of the hat brim                 // head-local centre of the skull (≈ between the eyes)
function surf(d, r, a) {                 // move offset d on a curve of radius r by angle a
  if (Math.abs(d) >= r || r <= 0) return d;
  const ph = Math.asin(d / r);
  return r * Math.sin(ph + a * Math.cos(ph));
}
function sphereWarp(C, Rx, Ry, yaw, pitch, minK = 0.35) {
  return (x, y) => {
    const dx = x - C[0], dy = y - C[1];
    const kx = Math.sqrt(Math.max(minK * minK, 1 - (dy / Ry) ** 2));
    const ky = Math.sqrt(Math.max(minK * minK, 1 - (dx / Rx) ** 2));
    return [C[0] + surf(dx, Rx * kx, yaw), C[1] + surf(dy, Ry * ky, pitch)];
  };
}
// ------------------------------------------------------------ 3D head turn
// The head is treated as a solid: every head layer gets a depth map (how far each pixel sits in
// front of, or behind, the neck's vertical axis) and is turned about that axis. A point at
// horizontal offset dx and depth z sits at angle th = atan2(dx, z) on a circle of radius
// hypot(dx, z); a turn by `a` moves it to th + a*|cos th|. So:
//   - the front of the face (large z) travels furthest and wraps round toward the far side, where
//     it compresses (the far eye narrows, the nose and chin swing over);
//   - points on the outline (z = 0) stay put, so the head's silhouette holds;
//   - the back of the head (z < 0: back hair, the bun) moves the OTHER way, which is what makes a
//     flat drawing read as a turning solid.
// Nodding (pitch) is the same about a horizontal axis.
const FACE_AXIS = (y) => 8 - 4 * Math.max(0, Math.min(1, (y + 42) / 48));   // face centre line (art leans a little)
// half-width of the face's outline per head-local row (measured from the art; the ears and the skin
// under the side hair are left out so the cheek-to-jaw line is one smooth curve), Catmull-Rom between
const FACE_W = [[-230, 40], [-200, 56], [-170, 67], [-130, 76], [-100, 79], [-75, 78], [-55, 72], [-38, 60], [-22, 47], [-8, 31], [3, 13], [12, 2], [24, 1]];
function faceHalfW(y) {
  const P = FACE_W, n = P.length;
  if (y <= P[0][0]) return P[0][1];
  if (y >= P[n - 1][0]) return P[n - 1][1];
  let i = 1; while (P[i][0] < y) i++;
  const p0 = P[Math.max(0, i - 2)][1], p1 = P[i - 1][1], p2 = P[i][1], p3 = P[Math.min(n - 1, i + 1)][1];
  const t = (y - P[i - 1][0]) / (P[i][0] - P[i - 1][0]), t2 = t * t, t3 = t2 * t;
  return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3);
}
const sm01 = (t) => { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); };
const NOSE = [8, -58], CHIN_Z = 6, NOSE_Z = 16;
// depth of the head: ONE smooth surface for the face and the hair in front of it. A flat-fronted dome
// across the head (0 at the hair's outline, HEAD_R from the centre line, the same on every row), the chin
// coming forward toward the bottom, and the nose. Depth that changed from row to row (following the
// measured outline of the face) bent straight lines into waves on a turn, and face and hair, with depths
// of their own, slid against each other; one low-frequency field moves the head as a solid.
const HEAD_R = 108, HEAD_Z = 66, HEAD_P = 2, CHIN_W = 72;
function domeZ(x, y) {
  const u = Math.abs(x - FACE_AXIS(y)) / HEAD_R;
  return u >= 1 ? 0 : HEAD_Z * (1 - Math.pow(u, HEAD_P));
}
function faceZ(x, y) {
  const dx = x - FACE_AXIS(y);
  const chin = CHIN_Z * Math.pow(sm01((y + 42) / 51), 1.2) * Math.max(0, 1 - (dx / CHIN_W) ** 2);
  const nose = NOSE_Z * Math.exp(-(((x - NOSE[0]) / 9) ** 2) - (((y - NOSE[1]) / 15) ** 2));
  return domeZ(x, y) + chin + nose;
}
// hair in front: the same surface, a few px proud of it; the bun, beside the head above its centre, behind
function hairFrontZ(x, y) {
  const dx = Math.abs(x - FACE_AXIS(y));
  const bun = -20 * sm01((SK.c[1] - y) / 70) * sm01((dx - 84) / 26);
  // hair puffed out past the skull's side sits BEHIND the outline, so on a turn away it tucks in behind
  // the head instead of staying pinned there as a wide lump (the art's left side has ~30 px of it)
  const t = dx - SIDE_X, side = -SIDE_K * t * sm01(t / 16);
  return faceZ(x, y) - NOSE_Z * Math.exp(-(((x - NOSE[0]) / 9) ** 2) - (((y - NOSE[1]) / 15) ** 2)) + 6 * domeZ(x, y) / HEAD_Z + bun + side;
}
const SIDE_X = 92, SIDE_K = 1.2;
// the skull, for the back hair: an ellipsoid round the face
const SK = { c: [8, -84], A: 108, B: 150, D: 96 };
function skullZ(x, y) {
  const dx = (x - SK.c[0]) / SK.A, dy = (y - SK.c[1]) / SK.B, e = dx * dx + dy * dy;
  return e < 1 ? SK.D * Math.sqrt(1 - e) : 0;
}
// back hair: the back of the skull, moving the other way (kept shallow: it only shows at the edges)
// the back hair is a flat dark fill that only plugs gaps between the front hair and the face, so it
// follows the front hair's outline exactly; turned as the back of the skull it slid out past the front
// hair on the side turning toward the viewer (hidden by the bun on right turns, a bare slab on left turns)
function hairBackZ(x, y) { return hairFrontZ(x, y) - 4; }
// Perspective: once turned, whatever has come toward the viewer is drawn a little larger and what has
// gone away a little smaller ("narrower at the back, wider at the front", the Live2D rule for every
// part of an X/Y turn). Scaled relative to the rest pose, so the front view is unchanged.
const PERSP_D = 1100;
// The head turns about the neck, which is behind the middle of the skull: so as well as the face wrapping
// round it, the whole head (hair, outline and all) travels HEAD_SHIFT*sin(turn) toward the turn. Without it
// the hair's outline stood still and only the face moved inside it.
const HEAD_SHIFT = 26;
const MIRROR_LEFT = true;   // left turns = mirrored right turns (see the driver)
let MIRROR_HAIR = true;     // with MIRROR_LEFT: mirror the hair, bun and hat too (false: the face only)
export function setMirrorHair(v) { MIRROR_HAIR = v; }
// the bun: the turn (deg) at which it has swung out to where the art draws it, and how far from the axis
// it sits when mirrored to the picture's right (her right side is ~44 px slimmer, so it would float off)
const BUN_FULL = 21.6, BUN_R_OFF = 118, BUN_L_OUT = 1.15;   // BUN_L_OUT: past the art's position, x the art's offset
// how far the top of the neck follows the chin sideways. The head turns ON the neck (its pivot is at the
// back of the skull, over the middle of the neck), so the chin swings across the neck rather than dragging
// it along; following it more pulled the neck out of the collar at strong turns.
const NECK_FOLLOW = 0.25;
const MIRROR_ZONE = 16;     // Head_X past which a turn flips the head to that side (inside: keep the last side)
// how much of the head turns as a solid. A point turns fully unless it is close to the outline, where
// the turn fades out so the outline stays put. Fading it over the whole head (as before) made the side
// turning toward the viewer stretch ~1.4x and the near eye grow ~28% (a real head: ~8%), so the face
// looked puffed up; now only the outer rim (where cos of the surface angle < TURN_RIM) takes the stretch.
const TURN_RIM = 0.6;
function rimW(c) { const t = Math.min(1, c / TURN_RIM); return t * (2 - t); }
function turn3(x, y, z, a, b) {
  const cx = 8, cy = -84, dx = x - cx;
  let r = Math.hypot(dx, z), th = Math.atan2(dx, z);
  th += a * rimW(Math.abs(Math.cos(th)));
  const X = r * Math.sin(th) + HEAD_SHIFT * Math.sin(a), Z = r * Math.cos(th), dy = y - cy;
  r = Math.hypot(dy, Z); let ps = Math.atan2(dy, Z);
  ps += b * rimW(Math.abs(Math.cos(ps)));
  const Y = r * Math.sin(ps) + HEAD_SHIFT * 0.5 * Math.sin(b), Z2 = r * Math.cos(ps);
  const k = (PERSP_D - z) / (PERSP_D - Z2);
  return [cx + X * k, cy + Y * k];
}
// a plain rigid turn about the neck (for what sits behind the outline)
function rigid3(x, y, z, a, b) {
  const cx = 8, cy = -84, dx = x - cx, dy = y - cy;
  const X = dx * Math.cos(a) + z * Math.sin(a) + HEAD_SHIFT * Math.sin(a), Z = -dx * Math.sin(a) + z * Math.cos(a);
  const Y = dy * Math.cos(b) + Z * Math.sin(b) + HEAD_SHIFT * 0.5 * Math.sin(b), Z2 = -dy * Math.sin(b) + Z * Math.cos(b);
  const k = (PERSP_D - z) / (PERSP_D - Z2);
  return [cx + X * k, cy + Y * k];
}
// the bun's split line (head-local; the same line as BUN_LINE in tools/build_ref_layers.py)
const BUN_A = [-70, -156], BUN_B = [-123, -41], BUN_Z = -85;
function bunLeft(x, y) {
  const dx = BUN_B[0] - BUN_A[0], dy = BUN_B[1] - BUN_A[1];
  return -((x - BUN_A[0]) * dy - (y - BUN_A[1]) * dx) / Math.hypot(dx, dy);
}
const BRIM_X = 98;
function headModel(a, b) {
  const FW = (x, y) => turn3(x, y, faceZ(x, y), a, b);
  // the hat is a band seated on the hairline: its depth is the hair's at the brim, whatever the height,
  // and the hair tucked under the brim takes the same depth so nothing opens up between them
  const hatZ = (x) => hairFrontZ(Math.max(SK.c[0] - BRIM_X, Math.min(SK.c[0] + BRIM_X, x)), BRIM_Y);
  const HW = (x, y) => {
    const t = sm01((BRIM_Y + 16 - y) / 28);
    return turn3(x, y, hairFrontZ(x, y) * (1 - t) + hatZ(x) * t, a, b);
  };
  const BW = (x, y) => {                                            // under the hat it rides with the hat
    const t = sm01((BRIM_Y + 30 - y) / 40);
    return turn3(x, y, hairBackZ(x, y) * (1 - t) + hatZ(x) * t, a, b);
  };
  const CW = (x, y) => turn3(x, y, hatZ(x), a, b);
  const UW = (x, y) => turn3(x, y, -14, a, b);                       // strands behind the neck
  // the bun: at the back of the head, so it turns as a solid round the neck (not pinned to the outline):
  // out and into view on one side, in and behind the head on the other. Its depth runs from the hair's at
  // the split line (so the two join) to well behind the skull at its far edge
  const NW = (x, y) => {
    const d = bunLeft(x, y), t = sm01(d / 45), z = hairFrontZ(x, y) * (1 - t) + BUN_Z * t;
    const p = turn3(x, y, z, a, b), q = rigid3(x, y, z, a, b);
    return [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
  };
  return { FW, HW, BW, CW, UW, NW };
}
// move a warp defined in a parent space into a child node's local space
// limb warp in the limb node's space (origin at joint J0): squash along J0→J1 by k (past t0 of the
// length) and widen across it by w, growing toward the far end
function foreshorten(J0, J1, k, w, t0 = 0) {
  const ux = J1[0] - J0[0], uy = J1[1] - J0[1], L = Math.hypot(ux, uy), u0 = ux / L, u1 = uy / L;
  return (x, y) => {
    const t = x * u0 + y * u1, s = -x * u1 + y * u0, f = Math.max(0, Math.min(1, t / L));
    const tt = t > t0 * L ? t0 * L + (t - t0 * L) * k : t, ss = s * (1 + (w - 1) * Math.min(1, f * 1.5));
    return [tt * u0 - ss * u1, tt * u1 + ss * u0];
  };
}
// Skinned arm (Live2D-style: one mesh bent at the elbow instead of two rigid cut-outs).
// Works in shoulder space (origin at the shoulder pivot P, frame axes). Points blend from the
// upper-arm transform to the forearm transform across a band around the elbow, so the sleeve
// bends round instead of breaking. The forearm part is also foreshortened along its axis
// (reach toward the viewer) and the upper arm thickens as it is raised.
function armSkin(A, frDeg, reach, lift, fwd = 0) {
  const [Px, Py] = A.P, ex = A.E[0] - Px, ey = A.E[1] - Py, Lu = Math.hypot(ex, ey), u0 = ex / Lu, u1 = ey / Lu;
  const vx = A.W[0] - A.E[0], vy = A.W[1] - A.E[1], Lf = Math.hypot(vx, vy), v0 = vx / Lf, v1 = vy / Lf;
  const r = frDeg * Math.PI / 180, c = Math.cos(r), s = Math.sin(r);
  const k = 1 - 0.5 * reach, wide = 1 + 0.14 * reach, thick = 1 + 0.12 * lift + 0.15 * fwd;
  // fwd: the upper arm swings toward the viewer (elbow raised forward), so it foreshortens and the elbow,
  // and everything below it, rises toward the shoulder
  const ku = 1 - 0.5 * fwd, Ex = ex * ku, Ey = ey * ku;
  const B = 16 + 10 * Math.min(1, Math.abs(frDeg) / 90);      // blend half-width (px), wider for sharper bends
  return (x, y) => {
    const ta = x * u0 + y * u1, sa = -x * u1 + y * u0;
    const sa2 = sa * (1 + (thick - 1) * Math.max(0, Math.min(1, ta / Lu * 1.5)));
    const pux = ta * ku * u0 - sa2 * u1, puy = ta * ku * u1 + sa2 * u0;
    const qx = x - ex, qy = y - ey, tf = qx * v0 + qy * v1, sf = -qx * v1 + qy * v0;
    const tf2 = tf > 0 ? tf * k : tf, sf2 = sf * (1 + (wide - 1) * Math.max(0, Math.min(1, tf / Lf * 1.5)));
    const fx = tf2 * v0 - sf2 * v1, fy = tf2 * v1 + sf2 * v0;
    const pfx = Ex + c * fx - s * fy, pfy = Ey + s * fx + c * fy;
    let w = (ta - (Lu - B)) / (2 * B); w = Math.max(0, Math.min(1, w)); w = w * w * (3 - 2 * w);
    return [pux + (pfx - pux) * w, puy + (pfy - puy) * w];
  };
}
const inNode = (W, at) => (x, y) => { const p = W(x + at[0], y + at[1]); return [p[0] - at[0], p[1] - at[1]]; };
// local stretch of a warp at a point (how much a small feature there widens / narrows)
function stretch(W, p) {
  const a = W(p[0] - 1, p[1]), b = W(p[0] + 1, p[1]), c = W(p[0], p[1] - 1), d = W(p[0], p[1] + 1);
  return [Math.hypot(b[0] - a[0], b[1] - a[1]) / 2, Math.hypot(d[0] - c[0], d[1] - c[1]) / 2];
}

// ------------------------------------------------------------ drivers
export class DemiDriver {
  constructor(rig) {
    this.rig = rig;
    this.hair = new Spring(90, 9);
    this.ribbon = new Spring(70, 6);
    this.prevHead = [0, 0];
    this.t = 0;
  }

  apply(P, dt) {
    const rig = this.rig, N = rig.nodes;
    this.t += dt;
    rig.reset();
    // body: lean + a cylindrical turn of the torso (Body_X) with the hips following at half strength
    N.root.at = [N.root.base.at[0], N.root.base.at[1] + P.Body_Y * -14];
    N.body.rot = P.Body_Z * 3;
    // the shoulders follow a head turn a little (a person never turns only the neck)
    const bodyX = P.Body_X + P.Head_X / 30 * 0.25;
    N.torso.rot = bodyX * 1.5;
    N.torso.at = [N.torso.base.at[0] + bodyX * 3, N.torso.base.at[1] + P.Breathing * -1.5];
    N.torso.sy = 1 + P.Breathing * 0.008;
    N.torso.sx = 1 - P.Breathing * 0.003;
    const by = bodyX * 12 * Math.PI / 180;
    // a cylinder a little wider than the jacket: the front panel travels with the turn and the far
    // side's trim keeps some width instead of piling up against a fixed outline
    const TW = sphereWarp([0, -170], 165, 900, by, 0, 0.8);        // torso-local cylinder (axis at x = 512)
    const PW = sphereWarp([0, 40], 150, 900, by * 0.5, 0, 0.8);    // pelvis-local
    N.pelvis.warp = PW;
    for (const id of ['head', 'ribbon', 'shoulder_R', 'shoulder_L']) N[id].at = TW(...N[id].at);
    N.ribbon.sx = stretch(TW, N.ribbon.base.at)[0];
    for (const id of ['thigh_R', 'thigh_L']) N[id].at = PW(...N[id].at);
    // head: tilt (rotation) + turn (spherical warp on every head layer)
    // diagonals: looking up or down while turned, the head also rolls a little toward the turn
    // (Live2D rigs rotate the head at the four corner keys, or the face looks shrunk and stiff there)
    N.head.rot = P.Head_Z * 0.7 - bodyX * 3 + (P.Head_X / 30) * (P.Head_Y / 30) * 6;
    N.head.at = [N.head.at[0], N.head.at[1] + P.Head_Y * 0.12];
    // the art is not drawn straight on (it is already turned ~8 deg toward the viewer's right: her
    // image-left eye is 46 px wide, the other 38) and its hair is one-sided (bun, ear), so a left turn
    // can never look like a right one by warping it the other way: it only undoes the built-in turn and
    // the face slides sideways like cardboard. A left turn is therefore the right turn, mirrored: the
    // whole head (face, hair, bun, hat) is warped for +|Head_X| and flipped about the face's centre line.
    // A mid zone: the flip only changes once the head passes MIRROR_ZONE either way. Inside it the head keeps
    // the side it was last on (bangs and bun stay put) and is warped for the actual small turn, so looking
    // mostly forward never flips her back and forth.
    if (!MIRROR_LEFT || P.Head_X > MIRROR_ZONE) this.mir = false; else if (P.Head_X < -MIRROR_ZONE) this.mir = true;
    const mir = !!this.mir, sg = mir ? -1 : 1;
    const hx = sg * P.Head_X * 0.72;
    const yaw = (hx + sg * bodyX * 5) * Math.PI / 180, pitch = P.Head_Y * 0.5 * Math.PI / 180;
    if (mir) {
      const hr = N.head.rot * Math.PI / 180;
      N.head.sx = -1;                                                    // flip about head-local x = 8
      N.head.at = [N.head.at[0] + 16 * Math.cos(hr), N.head.at[1] + 16 * Math.sin(hr)];
    }
    const { FW, HW, BW, CW, UW, NW } = headModel(yaw, pitch);
    N.hair_under.warp = UW;
    // neck: its own layer, so it stays under the chin: the top follows the chin (turn, tilt, nod)
    // and the twist fades toward the collar, like a cylinder twisting between skull and shoulders
    {
      const H = N.head, hr = H.rot * Math.PI / 180, cs = Math.cos(hr), sn = Math.sin(hr);
      const CH = [4, 9], q = FW(...CH);                                    // chin, head-local
      if (mir) q[0] = -q[0];
      const tx = H.at[0] + cs * q[0] - sn * q[1], ty = H.at[1] + sn * q[0] + cs * q[1];
      const C0 = [H.base.at[0] + CH[0], H.base.at[1] + CH[1]], o = TW(...C0);
      // the chin swings over the neck (which twists only part of the way), uncovering its near side
      const dX = (tx - o[0]) * NECK_FOLLOW, dY = ty - o[1], NX = H.base.at[0];   // torso-local
      const sm = (t) => { t = Math.max(0, Math.min(1, t)); return t * t * (3 - 2 * t); };
      N.torso.warp = TW;
      // the neck layer sits behind the collar: its top follows the chin, the bottom stays in the collar.
      // The dark V of the collar opening is painted on the neck just under the chin, so everything from
      // the chin line down is pinned to the collar (it used to ride up with the chin and float out of the
      // collar on a nod or turn); only the neck above it, hidden under the jaw at rest, stretches
      N.neck.warp = (x, y) => {
        const p = TW(x, y), w = sm((C0[1] - 3 - y) / 34), wx = w, wy = w;
        return [p[0] + dX * wx, p[1] + dY * wy];
      };
    }
    this.headWarps = { FW, HW, BW, CW };
    N.face_base.warp = FW; N.hat.warp = CW; N.eye_corner.warp = FW; N.eye_corner.grid = 8;
    N.face_base.grid = 18; N.hair_front.grid = 20; N.hair_back.grid = 16; N.hat.grid = 12;
    // small parts ride the face surface and take its local stretch
    for (const id of ['mouth', 'blush_R', 'blush_L']) {
      const n = N[id], st = stretch(FW, n.base.at);
      n.at = FW(...n.base.at); n.sx = st[0]; n.sy = st[1];
    }
    // eyes and brows are wide enough that one stretch value is not enough on the far side (the outer
    // corner would poke past the cheek): they are drawn through the face warp itself
    for (const id of ['eye_R', 'eye_L', 'brow_R', 'brow_L']) {
      const n = N[id], b = n.base.at, c = FW(...b);
      n.at = c; n.meta.st = stretch(FW, b);
      n.warp = n.meta.warp = (x, y) => { const p = FW(b[0] + x, b[1] + y); return [p[0] - c[0], p[1] - c[1]]; };
      n.grid = 8;
    }
    // eyes
    const ey = (side) => Object.assign(N['eye_' + side].meta.state, {
      open: P['Eye_Open_' + side], gx: P.Eye_X, gy: P.Eye_Y, pupil: P.Pupil_Size, smile: P.Eye_Smile,
    });
    ey('R'); ey('L');
    // brows: height and angle (Brow_Form: -1 angry … +1 worried)
    for (const side of ['R', 'L']) {
      const b = P['Brow_' + side], n = N['brow_' + side], inner = side === 'R' ? 1 : -1;
      n.at[1] += -b * 4 + Math.max(0, -P.Brow_Form) * 1.5;
      n.rot = inner * P.Brow_Form * -12 + inner * b * -3;
      n.sy *= 1 + Math.max(0, b) * 0.15;
    }
    // mouth
    Object.assign(N.mouth.meta.state, {
      mode: P.Mouth_Mode, open: P.Mouth_Open, form: P.Mouth_Form, width: P.Mouth_Width, round: P.Mouth_Round,
      tongue: P.Tongue_Position, teeth: P.Teeth_Show,
      sprite: chooseMouth(P.Mouth_Open, P.Mouth_Form, P.Mouth_Width, P.Mouth_Round, P.Mouth_Pursed || 0),
    });
    N.blush_R.meta.state.a = N.blush_L.meta.state.a = P.Blush;
    // hair + ribbon follow-through
    const hv = [(P.Head_X - this.prevHead[0]) / Math.max(dt, 1e-3), (P.Head_Z - this.prevHead[1]) / Math.max(dt, 1e-3)];
    this.prevHead = [P.Head_X, P.Head_Z];
    const hairTarget = P.Hair_Sway * 6 - hv[1] * 0.06 - hv[0] * 0.03 + P.Body_X * -3;
    const hs = this.hair.step(Math.max(-14, Math.min(14, hairTarget)), Math.min(dt, 0.05));
    // hair: sway shear (crown fixed, tips move most) inside the head turn, like a physics warp nested in the XY warp
    const HP = N.head.meta.pos;
    const sway = (W, node, amt) => {
      const L = LAYOUT.layers[node.sprite.slice(4)], y0 = node.meta.root - HP[1], y1 = L.y + L.h - HP[1];
      return (x, y) => { const t = Math.max(0, Math.min(1, (y - y0) / (y1 - y0))); return W(x + amt * t * t, y); };
    };
    N.hair_front.warp = sway(HW, N.hair_front, hs * 0.9);
    N.hair_back.warp = sway(BW, N.hair_back, hs * 0.6);
    N.hair_bun.warp = sway(NW, N.hair_bun, hs * 0.5); N.hair_bun.grid = 12;
    // MIRROR_HAIR off: only the face is mirrored on a left turn; the hair, bun and hat are flipped back
    // (a second flip about the same line) and warped for the real, unmirrored left turn
    if (mir && !MIRROR_HAIR) {
      const H2 = headModel((P.Head_X * 0.72 + bodyX * 5) * Math.PI / 180, pitch);
      for (const id of ['hair_front', 'hair_back', 'hair_bun', 'hair_under', 'hat']) { N[id].sx = -1; N[id].at = [N[id].at[0] + 16, N[id].at[1]]; }
      N.hair_front.warp = sway(H2.HW, N.hair_front, hs * 0.9);
      N.hair_back.warp = sway(H2.BW, N.hair_back, hs * 0.6);
      N.hair_bun.warp = sway(H2.NW, N.hair_bun, hs * 0.5);
      N.hair_under.warp = H2.UW; N.hat.warp = H2.CW;
    }
    // the bun sits at the back of the head: straight on it is hidden right behind it, and it swings out to
    // the side away from the turn (the left of the picture on a right turn, where the art has it at a full
    // turn; mirrored to the right on a left turn). It goes by the real turn, not the face's mirror flag,
    // so passing straight ahead it changes sides while hidden behind the head.
    {
      const L = LAYOUT.layers.hair_bun, bx = L.x + L.w / 2 - HP[0], ax = 8;
      const ya = (P.Head_X * 0.72 + bodyX * 5) * Math.PI / 180;
      const sv = Math.min(1, Math.abs(Math.sin(ya)) / Math.sin(BUN_FULL * Math.PI / 180));
      const out = Math.sin(sv * Math.PI / 2);                            // eases out: quick to clear the head
      const left = ya >= 0, tx = ax + (left ? (bx - ax) * BUN_L_OUT : BUN_R_OFF) * out, sh = HEAD_SHIFT * Math.sin(ya), bs = hs * 0.5;
      const mirB = !left;
      N.hair_bun.warp = (x, y) => {
        const xx = mirB ? 2 * bx - x : x;                                // mirrored about its own centre
        return [xx + (tx - bx) + sh + bs * 0.3, y];
      };
      // the bun goes by the real turn, so when the whole head is mirrored it is flipped back first
      if (mir && MIRROR_HAIR) { N.hair_bun.sx = -1; N.hair_bun.at = [N.hair_bun.at[0] + 16, N.hair_bun.at[1]]; }
    }
    const rb = this.ribbon.step(P.Ribbon_Sway * 8 - P.Body_X * 6 - P.Body_Z * 4, Math.min(dt, 0.05));
    N.ribbon.rot = rb * 0.8;
    // arms
    for (const side of ['R', 'L']) {
      const m = side === 'R' ? 1 : -1;
      N[`shoulder_${side}`].rot = m * (P['Arm_Rotation_' + side] - ARM_REST) + P.Breathing * m * 0.5;
      // elbow: the forearm turns about the elbow inside a skinned arm mesh (see armSkin)
      const fr = -m * P['Elbow_Bend_' + side] + m * 8;            // the drawing's elbow is bent ~8°
      const A = LAYOUT.meta.arms[side], reach = P['Arm_Reach_' + side] || 0;
      const lift = Math.max(0, Math.min(1, (P['Arm_Rotation_' + side] - 25) / 60));
      const SK = armSkin(A, fr, reach, lift, P['Arm_Forward_' + side] || 0), E0 = [A.E[0] - A.P[0], A.E[1] - A.P[1]];
      const fa = N[`forearm_${side}`], ua = N[`upper_arm_${side}`], wr = N[`wrist_${side}`];
      fa.rot = 0; ua.warp = SK; ua.grid = 16; fa.grid = 16;
      fa.warp = (x, y) => { const q = SK(x + E0[0], y + E0[1]); return [q[0] - E0[0], q[1] - E0[1]]; };
      const wq = SK(wr.base.at[0] + E0[0], wr.base.at[1] + E0[1]);
      wr.at = [wq[0] - E0[0], wq[1] - E0[1]];
      wr.rot = fr;
      const bend = m * P['Wrist_Rotation_' + side];
      const pose = P['Hand_Pose_' + side];
      const hand = N[`hand_${side}`], hole = N[`cuffhole_${side}`];
      hole.at = wr.at; hole.rot = fr; hole.meta.axis = ARMDIR[side];
      const front = P['Arm_Front_' + side];
      const zb = front === 'face' ? 18 : front === 'back' ? 3 : 10;
      for (const id of [`upper_arm_${side}`, `forearm_${side}`, `hand_${side}`]) N[id].z = zb + (N[id].base.z - 10);
      if (front === 'face') N[`upper_arm_${side}`].z = 10.2;   // shoulder still sits under the face
      if (P['Elbow_Bend_' + side] > 150 || reach > 0.3) fa.z = Math.max(fa.z, ua.z + 0.05);   // folded: forearm comes toward the viewer
      // the hand comes out in front of the cuff when the forearm points toward the viewer
      const handFront = reach > 0.2;
      hand.draw = null; hand.meta.front = false; hand.meta.bend = 0; hole.meta.open = 0;
      hand.rot = bend;                                               // ref sprite: turns at the cuff
      if (pose === 'hidden' || pose === 'clasped') hand.visible = false;
      else {
        const a = pose === 'resting' ? null : handArt(pose, side);
        if (a) {
          hand.draw = drawHand; hand.meta.sprite = a.sprite; hand.meta.fit = a;
          hand.sx = hand.sy = a.scale * (1 + 0.12 * reach);
          hand.rot = ARMDIR[side] - a.dir; hand.meta.bend = bend;      // bends at its own wrist joint
          hand.meta.front = handFront;
          if (handFront) { hole.meta.open = Math.min(1, (reach - 0.15) * 1.6); hole.z = fa.z + 0.01; hand.z = fa.z + 0.02; }
        }
      }
    }
    N.hands_pair.visible = P.Hand_Pose_R === 'clasped' && P.Hand_Pose_L === 'clasped';
    // legs
    for (const side of ['R', 'L']) {
      const m = side === 'R' ? 1 : -1;
      N[`thigh_${side}`].rot = m * P['Hip_Rotation_' + side];
      N[`shin_${side}`].rot = -m * P['Knee_Bend_' + side];
      N[`boot_${side}`].rot = m * P['Ankle_Rotation_' + side];
    }
  }
}
