// Demi's puppet: node hierarchy, parameter set and parameter → transform drivers.
// Units are Sheet-2 pixels ("body units"). The head subtree is authored in
// Sheet-1 pixels and scaled by HEAD_SCALE at the head node.
// _R / _L are Demi's anatomical sides: _R is on the viewer's left.

import { Spring } from './rig-runtime.js';

export const HEAD_SCALE = 0.64;
const FACE = 0.5;                // eyes / brows scale inside the head frame
const MOUTH = 0.42;
const ARM = 0.62;                // arm bone scale (sleeve thickness)
const UP_STRETCH = 2.0, FORE_STRETCH = 2.25, ARM_THIN = 0.88;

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
  Arm_Rotation_R: [-30, 160, 0], Arm_Rotation_L: [-30, 160, 0],
  Elbow_Bend_R: [-150, 150, 8], Elbow_Bend_L: [-150, 150, 8],   // negative = forearm swings outward/up
  Wrist_Rotation_R: [-60, 60, 0], Wrist_Rotation_L: [-60, 60, 0],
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

// ------------------------------------------------------------ hand pose library (guide §14)
// sprite pixel `anchor` = wrist (hidden under the cuff), `dir` = wrist→fingers angle in the
// sprite (deg, y down). `mirror` uses the flipped copy for the other hand.
const H = (sprite, anchor, dir, scale = 1.05) => ({ sprite, anchor, dir, scale });
const HAND_ART = {
  hand_resting_R: H('hand_resting_R', [33, 10], 92), hand_resting_L: H('hand_resting_L', [32, 10], 88),
  hand_relaxed_R: H('hand_relaxed_R', [80, 12], 115), hand_relaxed_L: H('hand_relaxed_L', [30, 12], 68),
  hand_back_R: H('hand_back_R', [32, 10], 90), hand_back_L: H('hand_back_L', [31, 10], 90),
  hand_fist_R: H('hand_fist_R', [35, 10], 90), hand_fist_L: H('hand_fist_L', [36, 10], 90),
  hand_present_R: H('hand_present_R', [62, 44], 195), hand_present_L: H('hand_present_L', [10, 44], -15),
  hand_wave_R: H('hand_wave_R', [32, 128], -90, 0.95), hand_wave_L: H('hand_wave_L', [30, 128], -90, 0.95),
  hand_palm_R: H('hand_palm_R', [24, 134], -90, 0.95), hand_palm_L: H('hand_palm_L', [27, 128], -90, 0.95),
  hand_grip_R: H('hand_grip_R', [14, 76], -50), hand_grip_L: H('hand_grip_L', [56, 76], -130),
  hand_point: H('hand_point', [54, 10], 112), hand_loose: H('hand_loose', [45, 10], 95),
  hand_ok: H('hand_ok', [52, 116], -90), hand_thumbsup: H('hand_thumbsup', [28, 94], -95, 1.25),
  hand_peace: H('hand_peace', [38, 118], -90), hand_idea: H('hand_idea', [30, 108], -90),
  hand_fist_raised: H('hand_fist_raised', [34, 102], -90), hand_resting_alt: H('hand_resting_alt', [32, 10], 90),
};
const SINGLE = ['hand_point', 'hand_loose', 'hand_ok', 'hand_thumbsup', 'hand_peace', 'hand_idea', 'hand_fist_raised', 'hand_resting_alt'];
export const HAND_POSES = ['resting', 'relaxed', 'back', 'fist', 'present', 'wave', 'palm', 'grip',
  'point', 'loose', 'ok', 'thumbsup', 'peace', 'idea', 'fist_raised', 'clasped', 'hidden'];

function handArt(pose, side, images) {
  const sided = HAND_ART[`hand_${pose}_${side}`];
  if (sided) return sided;
  const base = HAND_ART[`hand_${pose}`];
  if (!base) return HAND_ART[`hand_resting_${side}`];
  if (side === 'R') return base;
  const w = images[base.sprite + '_mirror']?.width ?? 60;
  return { sprite: base.sprite + '_mirror', anchor: [w - base.anchor[0], base.anchor[1]], dir: 180 - base.dir, scale: base.scale };
}

// ------------------------------------------------------------ eyes (guide §5-6)
// Each eye draws into its own offscreen canvas: sclera, then iris/pupil/highlights
// clipped to the sclera ('source-atop'), then the eyelid cut ('destination-out')
// follows the real lash curve as it descends.
const eyeCache = {};
function eyeData(side, images) {
  if (eyeCache[side]) return eyeCache[side];
  const sc = images['eye_white_' + side], lash = images['upper_lash_' + side];
  const W = sc.width, Hh = sc.height;
  const c = document.createElement('canvas'); c.width = W; c.height = Hh;
  const g = c.getContext('2d', { willReadFrequently: true });
  const top = new Array(W).fill(null), bot = new Array(W).fill(null), lashBot = new Array(W).fill(null);
  try {
    g.drawImage(sc, 0, 0);
    let d = g.getImageData(0, 0, W, Hh).data;
    for (let x = 0; x < W; x++) for (let y = 0; y < Hh; y++) if (d[(y * W + x) * 4 + 3] > 100) { if (top[x] === null) top[x] = y; bot[x] = y; }
    g.clearRect(0, 0, W, Hh); g.drawImage(lash, 0, 0);
    d = g.getImageData(0, 0, W, Hh).data;
    for (let x = 0; x < W; x++) for (let y = 0; y < Hh; y++) if (d[(y * W + x) * 4 + 3] > 100) lashBot[x] = y;
  } catch (e) { /* tainted canvas (file://): fall back to an elliptical estimate */
    for (let x = 0; x < W; x++) { const u = (x / W) * 2 - 1, h = Math.sqrt(Math.max(0, 1 - u * u)); top[x] = Hh * (0.5 - 0.42 * h); bot[x] = Hh * (0.5 + 0.42 * h); }
  }
  let y0 = Hh, y1 = 0, x0 = W, x1 = 0;
  for (let x = 0; x < W; x++) if (top[x] !== null) { y0 = Math.min(y0, top[x]); y1 = Math.max(y1, bot[x]); x0 = Math.min(x0, x); x1 = Math.max(x1, x); }
  for (let x = 0; x < W; x++) { if (lashBot[x] === null) lashBot[x] = top[x] ?? y0; }
  const off = document.createElement('canvas'); off.width = W; off.height = Hh;
  return (eyeCache[side] = { W, H: Hh, top, bot, lashBot, y0, y1, x0, x1, cx: (x0 + x1) / 2, cy: y0 + (y1 - y0) * 0.55, off, octx: off.getContext('2d') });
}

function drawEye(ctx, node, rig) {
  const side = node.meta.side, im = rig.images, e = eyeData(side, im), s = node.meta.state;
  const { W, H: Hh } = e;
  ctx.translate(-W / 2, -Hh / 2);
  const open = Math.max(0, Math.min(1, s.open));
  if (open < 0.12) {                                   // fully shut: dedicated closed-eye art
    const cl = im['eye_closed_' + side];
    ctx.save();
    ctx.translate(W / 2, e.cy + 6);
    if (s.smile > 0.5) ctx.scale(0.92, -1);             // happy ^ ^ eyes
    ctx.drawImage(cl, -cl.width / 2, -cl.height / 2);
    ctx.restore();
    return;
  }
  const o = e.octx;
  o.globalCompositeOperation = 'source-over';
  o.clearRect(0, 0, W, Hh);
  o.drawImage(im['eye_white_' + side], 0, 0);
  o.globalCompositeOperation = 'source-atop';
  const iris = im['iris_' + side], IS = 0.9;
  const ix = e.cx + s.gx * W * 0.2, iy = e.cy + s.gy * Hh * 0.13;
  o.drawImage(iris, ix - iris.width * IS / 2, iy - iris.height * IS / 2, iris.width * IS, iris.height * IS);
  const pu = im['pupil_' + side], ps = 0.62 * s.pupil;
  o.drawImage(pu, ix - pu.width * ps / 2 + s.gx * 2, iy - pu.height * ps / 2 + 2, pu.width * ps, pu.height * ps);
  const hl = im['eye_highlight_main_' + side], hs = im['eye_highlight_small_' + side];
  const hx = e.cx + s.gx * W * 0.14, hy = e.cy + s.gy * Hh * 0.09;
  o.drawImage(hl, hx - iris.width * 0.27 - hl.width * 0.32, hy - iris.height * 0.3, hl.width * 0.62, hl.height * 0.62);
  o.drawImage(hs, hx + iris.width * 0.12, hy + iris.height * 0.1, hs.width * 0.8, hs.height * 0.8);
  // eyelids
  const span = e.y1 - e.y0;
  const d = (1 - open) * span * 0.95;
  const lift = s.smile * span * 0.32 + (1 - open) * span * 0.08;    // lower lid rises a little
  o.globalCompositeOperation = 'destination-out';
  o.beginPath(); o.moveTo(0, 0);
  for (let x = 0; x < W; x++) o.lineTo(x, e.lashBot[x] - 1 + d);
  o.lineTo(W, 0); o.closePath(); o.fill();
  if (lift > 0.5) {
    o.beginPath(); o.moveTo(0, Hh);
    for (let x = 0; x < W; x++) o.lineTo(x, (e.bot[x] ?? e.y1) - lift * Math.sin(Math.PI * Math.max(0, Math.min(1, (x - e.x0) / (e.x1 - e.x0)))));
    o.lineTo(W, Hh); o.closePath(); o.fill();
  }
  o.globalCompositeOperation = 'source-over';
  ctx.drawImage(e.off, 0, 0);
  ctx.save();
  ctx.translate(0, d);
  ctx.translate(W / 2, e.y0); ctx.scale(1, 1 - 0.35 * (1 - open)); ctx.translate(-W / 2, -e.y0);
  ctx.drawImage(im['upper_lash_' + side], 0, 0);
  ctx.restore();
}

// ------------------------------------------------------------ mouth (guide §8-9)
export function chooseMouth(open, form, width, round, pursed) {
  if (pursed > 0.5) return 'mouth_pursed';
  if (open < 0.07) {
    if (form > 0.55) return 'mouth_closed_smile';
    if (form > 0.15) return 'mouth_smile_line';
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
    ctx.scale(kx, 1);
    ctx.drawImage(m, -m.width / 2, -m.height * 0.35);
    return;
  }
  // layered mouth: cavity + teeth + tongue clipped to a parametric lip shape
  const W = 70 * (0.65 + 0.6 * s.width) * (1 - 0.35 * s.round);
  const open = s.open, f = s.form;
  const Hm = 58 * open * (1 + 0.3 * s.round);
  const cy = -f * 7;                                      // corners rise when smiling
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  if (open < 0.05) {
    ctx.strokeStyle = '#6b2f33'; ctx.lineWidth = 3;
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
  ctx.strokeStyle = '#4a1f25'; ctx.lineWidth = 2.6; ctx.stroke(path);
}

// Paired-hand sprites (clasped hands) replace both hands. The sprite is fitted
// each frame to the two wrist positions: its cuff anchors land on the wrists.
const PAIRS = { clasped: { sprite: 'hands_clasped', a: [16, 102], b: [126, 96] } };
function drawPairedHands(ctx, node, rig) {
  const pr = PAIRS[node.meta.pair || 'clasped'], im = rig.images[pr.sprite];
  if (!im) return;
  const [x1, y1] = rig.nodes.wrist_R.world.apply(0, 0), [x2, y2] = rig.nodes.wrist_L.world.apply(0, 0);
  const dx = pr.b[0] - pr.a[0], dy = pr.b[1] - pr.a[1];
  const sa = Math.atan2(dy, dx), wa = Math.atan2(y2 - y1, x2 - x1);
  const ref = Math.hypot(rig.nodes.torso.world.a, rig.nodes.torso.world.b) * 0.78;   // nominal scale
  const k = Math.max(0.85 * ref, Math.min(1.15 * ref, Math.hypot(x2 - x1, y2 - y1) / Math.hypot(dx, dy)));
  const r = wa - sa, c = Math.cos(r) * k, s = Math.sin(r) * k;
  const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, ax = (pr.a[0] + pr.b[0]) / 2, ay = (pr.a[1] + pr.b[1]) / 2;
  ctx.setTransform(c, s, -s, c, mx - (c * ax - s * ay), my - (s * ax + c * ay));
  ctx.drawImage(im, 0, 0);
}

// ------------------------------------------------------------ node hierarchy (guide §18-19)
// z values follow the guide's global rendering order (back → front).
const T = { crotch: 188, knee: 304, ankle: 418, hipR: 42, hipL: 117 };
const JACKET_WAIST = [151, 262];
const HEAD_PIVOT = [106, 236];

export function buildNodes() {
  const n = [];
  const add = (d) => { n.push(d); return d; };
  add({ id: 'root' });
  add({ id: 'body', parent: 'root' });
  // ---- lower body (pelvis + per-leg chains, trousers frame)
  add({ id: 'pelvis', parent: 'body', sprite: 'pelvis', pivot: [79, 20], z: 6 });
  for (const [side, hx] of [['R', T.hipR], ['L', T.hipL]]) {
    add({ id: `thigh_${side}`, parent: 'pelvis', sprite: `thigh_${side}`, pivot: [hx, 178], at: [hx - 79, 158], z: 5.5 });
    add({ id: `shin_${side}`, parent: `thigh_${side}`, sprite: `shin_${side}`, pivot: [hx, T.knee], at: [0, T.knee - 178], z: 5 });
    const boot = side === 'R' ? 'boot_front_R' : 'boot_front_L';
    add({ id: `boot_${side}`, parent: `shin_${side}`, sprite: boot, pivot: side === 'R' ? [39, 52] : [37, 50], at: [side === 'R' ? -2 : 1, T.ankle - T.knee], z: 4 });
  }
  // ---- torso (jacket, sleeves removed)
  add({ id: 'torso', parent: 'body', at: [0, 8] });
  add({ id: 'jacket', parent: 'torso', sprite: 'jacket_front', pivot: JACKET_WAIST, z: 8 });
  add({ id: 'ribbon', parent: 'torso', sprite: 'ribbon_baked', pivot: [22, 2], at: [150 - 151, 40 - 262], z: 11 });
  add({ id: 'neck', parent: 'torso', sprite: 'neck', pivot: [58, 98], at: [0, 34 - 262], sx: HEAD_SCALE, sy: HEAD_SCALE, z: 7 });
  // ---- arms
  for (const side of ['R', 'L']) {
    const m = side === 'R' ? 1 : -1;
    const sh = side === 'R' ? [62, 70] : [240, 70];
    const j = side === 'R' ? { el: 129, cuff: 194, len: 248 } : { el: 116, cuff: 202, len: 255 };
    add({ id: `shoulder_${side}`, parent: 'torso', at: [sh[0] - 151, sh[1] - 262] });
    add({ id: `upper_arm_${side}`, parent: `shoulder_${side}`, rot: side === 'R' ? 97 : 83, sx: ARM, sy: ARM * m });
    add({ id: `upper_arm_${side}_img`, parent: `upper_arm_${side}`, sprite: `upper_arm_${side}`, pivot: [14, 41], sx: UP_STRETCH, sy: ARM_THIN, z: 10.2 });
    add({ id: `forearm_${side}`, parent: `upper_arm_${side}`, at: [(j.el - 14) * UP_STRETCH, 0] });
    add({ id: `forearm_${side}_img`, parent: `forearm_${side}`, sprite: `forearm_${side}`, pivot: [j.el, 41], sx: FORE_STRETCH, sy: ARM_THIN, z: 10.1 });
    add({ id: `cuff_${side}`, parent: `forearm_${side}`, sprite: `cuff_${side}`, pivot: [j.cuff, 41], at: [(j.cuff - j.el) * FORE_STRETCH - 4, 0], sy: ARM_THIN, z: 10.4 });
    add({ id: `wrist_${side}`, parent: `forearm_${side}`, at: [(j.cuff - j.el) * FORE_STRETCH + 22, 0], sy: m });
    add({ id: `hand_${side}`, parent: `wrist_${side}`, sprite: `hand_resting_${side}`, z: 10.3 });
  }
  add({ id: 'hands_pair', parent: 'torso', draw: drawPairedHands, z: 10.5, visible: false });
  // ---- head (Sheet-1 units below this node)
  add({ id: 'head', parent: 'torso', pivot: HEAD_PIVOT, at: [0, 30 - 262], sx: HEAD_SCALE, sy: HEAD_SCALE });
  const hp = (x, y) => [x - HEAD_PIVOT[0], y - HEAD_PIVOT[1]];
  add({ id: 'hair_rear_gathered', parent: 'head', sprite: 'hair_rear_gathered', pivot: [110, 110], at: hp(178, 70), scale: 0.62, rot: 18, z: 0.5, meta: { depth: -0.9, sway: 0.4 } });
  add({ id: 'hair_back', parent: 'head', sprite: 'hair_back', pivot: [133, 60], at: hp(106, 22), scale: 0.98, z: 1, meta: { depth: -0.5, sway: 0.25 } });
  add({ id: 'ear_R', parent: 'head', sprite: 'ear_R', pivot: [50, 40], at: hp(26, 150), scale: 0.95, z: 12.0, meta: { depth: -0.7 } });
  add({ id: 'ear_L', parent: 'head', sprite: 'ear_L', pivot: [13, 40], at: hp(186, 150), scale: 0.95, z: 12.0, meta: { depth: -0.7 } });
  add({ id: 'head_base', parent: 'head', sprite: 'head_base', pivot: HEAD_PIVOT, z: 12.1 });
  add({ id: 'face', parent: 'head' });
  const F = (d) => add(Object.assign({ parent: 'face' }, d));
  F({ id: 'blush_R', sprite: 'blush_R', pivot: [30, 13], at: hp(50, 186), scale: 0.95, z: 13.0, alpha: 0, meta: { depth: 0.8 } });
  F({ id: 'blush_L', sprite: 'blush_L', pivot: [30, 13], at: hp(162, 186), scale: 0.95, z: 13.0, alpha: 0, meta: { depth: 0.8 } });
  F({ id: 'nose', sprite: 'nose', pivot: [17, 24], at: hp(106, 186), scale: 0.28, z: 13.1, meta: { depth: 1.4 } });
  F({ id: 'eye_R', draw: drawEye, at: hp(58, 150), scale: FACE, z: 14, meta: { side: 'R', depth: 1, state: {} } });
  F({ id: 'eye_L', draw: drawEye, at: hp(154, 150), scale: FACE, z: 14, meta: { side: 'L', depth: 1, state: {} } });
  F({ id: 'brow_R', sprite: 'eyebrow_neutral_R', pivot: [55, 16], at: hp(58, 108), scale: FACE, z: 14.2, meta: { depth: 1 } });
  F({ id: 'brow_L', sprite: 'eyebrow_neutral_L', pivot: [54, 16], at: hp(154, 108), scale: FACE, z: 14.2, meta: { depth: 1 } });
  F({ id: 'mouth', draw: drawMouth, at: hp(106, 214), scale: MOUTH, z: 15, meta: { depth: 1.15, state: {} } });
  add({ id: 'hair_side_R', parent: 'head', sprite: 'hair_side_R', pivot: [112, 20], at: hp(30, 76), scale: 0.72, z: 16.1, meta: { depth: 0.7, sway: 1 } });
  add({ id: 'hair_side_L', parent: 'head', sprite: 'hair_side_L', pivot: [30, 20], at: hp(184, 76), scale: 0.72, z: 16.1, meta: { depth: 0.7, sway: 1 } });
  add({ id: 'hair_bangs_main', parent: 'head', sprite: 'hair_bangs_main', pivot: [150, 40], at: hp(112, -44), scale: 0.74, z: 16.3, meta: { depth: 1.05, sway: 0.5 } });
  add({ id: 'hat', parent: 'head', sprite: 'hat', pivot: [165, 110], at: hp(130, -14), scale: 0.6, rot: -6, z: 17, meta: { depth: 0.55 } });
  return n;
}

// sprites the rig can show (preloaded)
export function spriteList() {
  const s = new Set();
  for (const d of buildNodes()) if (d.sprite) s.add(d.sprite);
  for (const side of ['R', 'L']) {
    for (const k of ['eye_white', 'upper_lash', 'iris', 'pupil', 'eye_highlight_main', 'eye_highlight_small', 'eye_closed',
      'eyebrow_neutral', 'eyebrow_raised', 'eyebrow_lowered']) s.add(`${k}_${side}`);
  }
  for (const v of Object.values(HAND_ART)) { s.add(v.sprite); if (SINGLE.includes(v.sprite)) s.add(v.sprite + '_mirror'); }
  ['mouth_neutral', 'mouth_closed_smile', 'mouth_smile_line', 'mouth_small_open', 'mouth_wide_small', 'mouth_wide_medium',
    'mouth_wide_large', 'mouth_round_small', 'mouth_round_medium', 'mouth_round_large', 'mouth_pursed', 'mouth_smile_open',
    'mouth_grin', 'mouth_laugh', 'mouth_surprise', 'mouth_frown', 'mouth_cavity', 'teeth_upper', 'teeth_lower', 'tongue',
    'hands_clasped', 'hands_open_pair'].forEach(x => s.add(x));
  return [...s];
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
    // body
    N.root.at = [0, P.Body_Y * -10];
    N.body.rot = P.Body_Z * 3;
    N.torso.rot = P.Body_X * 5;
    N.torso.at = [P.Body_X * 4, 8 + P.Breathing * -1.2];
    N.torso.sy = 1 + P.Breathing * 0.012;
    N.torso.sx = 1 - P.Breathing * 0.004;
    // head turn: rotate/tilt + 2.5D parallax of the face layers
    N.head.rot = P.Head_Z * 0.7 - P.Body_X * 3;
    N.head.at[1] += P.Head_Y * 0.18;
    N.head.sx = HEAD_SCALE * (1 - Math.abs(P.Head_X) * 0.0025);
    for (const node of rig.order) {
      const dep = node.meta.depth;
      if (dep === undefined) continue;
      node.at = [node.base.at[0] + P.Head_X * dep * 0.85, node.base.at[1] + P.Head_Y * dep * 0.55];
    }
    // turning away narrows the far side
    const turn = P.Head_X / 30;
    N.eye_L.sx = FACE * (1 - Math.max(0, turn) * 0.25); N.eye_R.sx = FACE * (1 - Math.max(0, -turn) * 0.25);
    N.brow_L.sx = FACE * (1 - Math.max(0, turn) * 0.25); N.brow_R.sx = FACE * (1 - Math.max(0, -turn) * 0.25);
    N.ear_R.sx = 0.95 * (1 + turn * 0.25); N.ear_L.sx = 0.95 * (1 - turn * 0.25);
    N.ear_L.z = turn > 0.5 ? 0.9 : 12; N.ear_R.z = turn < -0.5 ? 0.9 : 12;
    // eyes
    const ey = (side) => Object.assign(N['eye_' + side].meta.state, {
      open: P['Eye_Open_' + side], gx: P.Eye_X, gy: P.Eye_Y, pupil: P.Pupil_Size, smile: P.Eye_Smile,
    });
    ey('R'); ey('L');
    // brows: height, angle (Brow_Form: -1 angry … +1 worried) and art variant
    for (const side of ['R', 'L']) {
      const b = P['Brow_' + side], n = N['brow_' + side], inner = side === 'R' ? 1 : -1;
      n.at[1] += -b * 9 + Math.max(0, -P.Brow_Form) * 4;
      n.rot = inner * P.Brow_Form * -10 + inner * b * -2;
      n.sprite = b > 0.55 ? `eyebrow_raised_${side}` : (P.Brow_Form < -0.5 ? `eyebrow_lowered_${side}` : `eyebrow_neutral_${side}`);
    }
    // mouth
    Object.assign(N.mouth.meta.state, {
      mode: P.Mouth_Mode, open: P.Mouth_Open, form: P.Mouth_Form, width: P.Mouth_Width, round: P.Mouth_Round,
      tongue: P.Tongue_Position, teeth: P.Teeth_Show,
      sprite: chooseMouth(P.Mouth_Open, P.Mouth_Form, P.Mouth_Width, P.Mouth_Round, P.Mouth_Pursed || 0),
    });
    N.blush_R.alpha = N.blush_L.alpha = P.Blush;
    // hair + ribbon follow-through
    const hv = [(P.Head_X - this.prevHead[0]) / Math.max(dt, 1e-3), (P.Head_Z - this.prevHead[1]) / Math.max(dt, 1e-3)];
    this.prevHead = [P.Head_X, P.Head_Z];
    const hairTarget = P.Hair_Sway * 6 - hv[1] * 0.06 - hv[0] * 0.03 + P.Body_X * -3;
    const hs = this.hair.step(Math.max(-14, Math.min(14, hairTarget)), Math.min(dt, 0.05));
    for (const node of rig.order) if (node.meta.sway) node.rot = node.base.rot + hs * node.meta.sway;
    const rb = this.ribbon.step(P.Ribbon_Sway * 8 - P.Body_X * 6 - P.Body_Z * 4, Math.min(dt, 0.05));
    if (N.ribbon) N.ribbon.rot = rb;
    // arms
    for (const side of ['R', 'L']) {
      const m = side === 'R' ? 1 : -1;
      N[`upper_arm_${side}`].rot += m * P['Arm_Rotation_' + side] + P.Breathing * m * 0.6;
      N[`forearm_${side}`].rot = -P['Elbow_Bend_' + side];
      N[`wrist_${side}`].rot = P['Wrist_Rotation_' + side];
      const pose = P['Hand_Pose_' + side];
      const hand = N[`hand_${side}`];
      if (pose === 'hidden' || pose === 'clasped') hand.visible = false;
      else {
        const a = handArt(pose, side, rig.images);
        hand.sprite = a.sprite; hand.pivot = a.anchor; hand.rot = -a.dir; hand.sx = hand.sy = a.scale;
      }
      const front = P['Arm_Front_' + side];
      const zb = front === 'face' ? 18 : front === 'back' ? 3 : 10;
      for (const id of [`upper_arm_${side}_img`, `forearm_${side}_img`, `cuff_${side}`, `hand_${side}`])
        N[id].z = zb + (N[id].base.z - 10);
      if (front === 'face') N[`upper_arm_${side}_img`].z = 10.2;   // shoulder still sits under the face
    }
    N.hands_pair.visible = P.Hand_Pose_R === 'clasped' && P.Hand_Pose_L === 'clasped';
    if (N.hands_pair.visible) { N.cuff_R.visible = N.cuff_L.visible = false; }
    // legs
    for (const side of ['R', 'L']) {
      const m = side === 'R' ? 1 : -1;
      N[`thigh_${side}`].rot = m * P['Hip_Rotation_' + side];
      N[`shin_${side}`].rot = -m * P['Knee_Bend_' + side];
      N[`boot_${side}`].rot = m * P['Ankle_Rotation_' + side];
    }
  }
}
