// Demi's behavior layer: idle life, behavioral states, gestures and lip sync.
// Writes into the parameter object each frame; every continuous parameter is
// smoothed toward its target so states blend instead of snapping (guide §21-22).

import { PARAMS, defaultParams } from './demi-rig.js';
import { approach } from './rig-runtime.js';

const REST_ARMS = { Arm_Rotation_R: 0, Arm_Rotation_L: 0, Elbow_Bend_R: 8, Elbow_Bend_L: 8, Wrist_Rotation_R: 0, Wrist_Rotation_L: 0, Arm_Reach_R: 0, Arm_Reach_L: 0, Arm_Forward_R: 0, Arm_Forward_L: 0,
  Hand_Pose_R: 'resting', Hand_Pose_L: 'resting', Arm_Front_R: 'front', Arm_Front_L: 'front' };
const CLASPED = { Arm_Rotation_R: -6, Arm_Rotation_L: -6, Elbow_Bend_R: 150, Elbow_Bend_L: 150, Arm_Reach_R: 0.75, Arm_Reach_L: 0.75, Hand_Pose_R: 'clasped', Hand_Pose_L: 'clasped' };
// Pose geometry (degrees from hanging straight down, outward positive):
//   upper arm = 6 + Arm_Rotation,  forearm = 29 + Arm_Rotation - Elbow_Bend
// e.g. Elbow_Bend -100 at Arm_Rotation 6 puts the forearm 45° above horizontal.
// open palm, forearm reaching toward the viewer (foreshortened), palm turned up
const PALM_L = { Arm_Rotation_L: 6, Elbow_Bend_L: -100, Arm_Reach_L: 0.3, Hand_Pose_L: 'present', Wrist_Rotation_L: -25 };
const PALM_R = { Arm_Rotation_R: 6, Elbow_Bend_R: -100, Arm_Reach_R: 0.3, Hand_Pose_R: 'present', Wrist_Rotation_R: -25 };
const CHIN_R = { Arm_Rotation_R: -12, Elbow_Bend_R: 168, Arm_Forward_R: 0.42, Wrist_Rotation_R: -8, Hand_Pose_R: 'idea', Arm_Front_R: 'face' };

// target values per state; anything omitted falls back to the idle baseline
export const STATES = {
  idle: { desc: 'Relaxed stance, breathing and blinking', p: { ...REST_ARMS } },
  activated: { desc: 'Looks toward user, straightens and smiles', dur: 2.2, next: 'idle',
    p: { ...REST_ARMS, Mouth_Form: 0.85, Mouth_Open: 0.25, Brow_L: 0.35, Brow_R: 0.35, Body_Y: 0.35, Eye_X: 0, Eye_Y: 0, Pupil_Size: 1.15, Blush: 0.15 }, gaze: 0 },
  listening: { desc: 'Attentive eyes, closed mouth, slight head tilt',
    p: { ...CLASPED, Head_Z: 7, Head_X: 4, Mouth_Form: 0.25, Brow_L: 0.15, Brow_R: 0.15, Pupil_Size: 1.1 }, gaze: 0.15 },
  thinking: { desc: 'Averted gaze, raised eyebrow, hand near chin',
    p: { ...REST_ARMS, ...CHIN_R, Eye_X: 0.65, Eye_Y: -0.7, Brow_R: 0.7, Brow_L: -0.1, Head_Z: -6, Head_X: 8, Head_Y: -4, Mouth_Form: 0, Mouth_Round: 0, Mouth_Pursed: 1 }, gaze: 0.1 },
  processing: { desc: 'Focused expression and subtle idle movement',
    p: { ...REST_ARMS, Brow_Form: -0.35, Brow_L: -0.15, Brow_R: -0.15, Eye_Y: 0.35, Eye_Open_L: 0.85, Eye_Open_R: 0.85, Mouth_Form: 0, Head_Y: 5 }, gaze: 0.3 },
  speaking: { desc: 'Lip synchronization and natural gestures', p: { ...REST_ARMS, Mouth_Form: 0.45, Brow_L: 0.1, Brow_R: 0.1 }, talk: true },
  explaining: { desc: 'Open-palmed hand gestures',
    p: { ...REST_ARMS, ...PALM_L, Arm_Rotation_L: 8, Elbow_Bend_L: -85, Arm_Reach_L: 0.25, Wrist_Rotation_L: 45, Mouth_Form: 0.5, Brow_L: 0.25, Brow_R: 0.25, Head_Z: 3 }, talk: true },
  presenting: { desc: 'Points toward displayed information',
    p: { ...REST_ARMS, Arm_Rotation_R: 12, Elbow_Bend_R: -99, Arm_Reach_R: 0.2, Hand_Pose_R: 'present', Wrist_Rotation_R: -25, Eye_X: -0.55, Head_X: -9, Head_Z: -3, Body_X: -0.2, Mouth_Form: 0.6 } },
  confirming: { desc: 'Nod and gentle smile', dur: 1.6, next: 'idle', gesture: 'nod',
    p: { ...REST_ARMS, Mouth_Form: 0.75, Eye_Smile: 0.35, Brow_L: 0.1, Brow_R: 0.1 } },
  success: { desc: 'Cheerful expression and thumbs up', dur: 2.6, next: 'idle', gesture: 'bounce',
    p: { ...REST_ARMS, Arm_Rotation_R: 4, Elbow_Bend_R: -132, Arm_Reach_R: 0.35, Wrist_Rotation_R: 0, Hand_Pose_R: 'thumbsup', Arm_Front_R: 'front', Eye_Open_L: 0, Eye_Open_R: 0, Eye_Smile: 1,
      Mouth_Open: 0.7, Mouth_Form: 0.9, Blush: 0.35, Brow_L: 0.4, Brow_R: 0.4, Head_Z: 6 } },
  error: { desc: 'Confused or concerned expression',
    p: { ...REST_ARMS, Brow_Form: 0.85, Brow_L: 0.2, Brow_R: 0.35, Mouth_Form: -0.55, Mouth_Open: 0.1, Head_Z: 9, Eye_X: 0.25, Eye_Y: 0.2 } },
  apologizing: { desc: 'Sympathetic face and clasped hands',
    p: { ...CLASPED, Brow_Form: 0.9, Brow_L: 0.15, Brow_R: 0.15, Mouth_Form: -0.25, Eye_Open_L: 0.72, Eye_Open_R: 0.72, Eye_Y: 0.35, Head_Y: 12, Body_Y: -0.25, Blush: 0.2 } },
  surprised: { desc: 'Widened eyes and rounded mouth', dur: 1.8, next: 'idle', gesture: 'jolt',
    p: { ...REST_ARMS, Eye_Open_L: 1, Eye_Open_R: 1, Pupil_Size: 0.7, Brow_L: 1, Brow_R: 1, Mouth_Open: 0.6, Mouth_Round: 1, Head_Y: -6, Body_Y: 0.35,
      Arm_Rotation_R: 8, Arm_Rotation_L: 8, Elbow_Bend_R: 30, Elbow_Bend_L: 30, Hand_Pose_R: 'relaxed', Hand_Pose_L: 'relaxed' }, gaze: 0 },
  unimpressed: { desc: 'Half-lidded eyes and flat expression',
    p: { ...REST_ARMS, Hand_Pose_R: 'back', Hand_Pose_L: 'back', Eye_Open_L: 0.45, Eye_Open_R: 0.45, Eye_Y: 0.1, Brow_L: -0.25, Brow_R: -0.1, Brow_Form: -0.2, Mouth_Form: -0.1, Head_Z: -5, Head_Y: -3 } },
  waiting: { desc: 'Relaxed posture and occasional glance',
    p: { ...REST_ARMS, Hand_Pose_R: 'back', Hand_Pose_L: 'back', Mouth_Form: 0.2, Body_X: 0.15, Head_Z: 3 }, gaze: 0.8 },
  sleepy: { desc: 'Slow blinking and lowered head', blink: 'slow',
    p: { ...CLASPED, Eye_Open_L: 0.4, Eye_Open_R: 0.4, Eye_Y: 0.4, Head_Y: 12, Head_Z: 7, Body_Y: -0.35, Mouth_Form: 0.05, Brow_L: -0.1, Brow_R: -0.1 }, breath: 0.6 },
  sleeping: { desc: 'Closed eyes and gentle breathing', blink: 'off',
    p: { ...CLASPED, Eye_Open_L: 0, Eye_Open_R: 0, Eye_Smile: 0, Head_Y: 20, Head_Z: 11, Body_Y: -0.5, Body_Z: 0.12, Mouth_Open: 0.1, Mouth_Round: 1, Mouth_Form: 0, Blush: 0.1 }, breath: 0.45, gaze: 0 },
  waking: { desc: 'Opens eyes and straightens', dur: 2.4, next: 'idle', gesture: 'stretch',
    p: { ...REST_ARMS, Eye_Open_L: 0.65, Eye_Open_R: 0.55, Body_Y: 0.45, Head_Y: -3, Mouth_Open: 0.45, Mouth_Round: 1, Brow_L: 0.3, Brow_R: 0.3 } },
  farewell: { desc: 'Smile and wave', dur: 3.2, next: 'idle', gesture: 'wave',
    p: { ...REST_ARMS, Arm_Rotation_L: 29, Elbow_Bend_L: -114, Hand_Pose_L: 'wave', Wrist_Rotation_L: 0, Mouth_Form: 0.9, Mouth_Open: 0.35, Eye_Smile: 0.45, Head_Z: -5, Blush: 0.15 } },
};

// smoothing half-lives (seconds)
const HL = { default: 0.16, Mouth_Open: 0.035, Mouth_Round: 0.05, Mouth_Width: 0.05, Eye_Open_L: 0.03, Eye_Open_R: 0.03,
  Eye_X: 0.05, Eye_Y: 0.05, Arm_Rotation_R: 0.2, Arm_Rotation_L: 0.2, Elbow_Bend_R: 0.18, Elbow_Bend_L: 0.18 };

// ---------------------------------------------------------------- lip sync
const VIS = { A: [0.85, 0.62, 0], E: [0.42, 0.85, 0], I: [0.32, 0.72, 0], O: [0.62, 0.3, 1], U: [0.38, 0.2, 1],
  M: [0, 0.48, 0], F: [0.12, 0.6, 0], TH: [0.2, 0.55, 0], C: [0.24, 0.55, 0], _: [0, 0.5, 0] };
export function visemes(text) {
  const out = [];
  const t = text.toLowerCase();
  let time = 0;
  for (let i = 0; i < t.length; i++) {
    const c = t[i];
    let v, d;
    if (t.startsWith('th', i)) { v = 'TH'; d = 0.08; out.push({ i, v, t: time, d }); time += d; i++; continue; }
    if ('a'.includes(c)) { v = 'A'; d = 0.11; } else if ('e'.includes(c)) { v = 'E'; d = 0.1; }
    else if ('iy'.includes(c)) { v = 'I'; d = 0.09; } else if ('o'.includes(c)) { v = 'O'; d = 0.12; }
    else if ('uw'.includes(c)) { v = 'U'; d = 0.1; } else if ('mbp'.includes(c)) { v = 'M'; d = 0.07; }
    else if ('fv'.includes(c)) { v = 'F'; d = 0.07; } else if (/[a-z0-9]/.test(c)) { v = 'C'; d = 0.055; }
    else if (/[.!?]/.test(c)) { v = '_'; d = 0.32; } else if (/[,;:]/.test(c)) { v = '_'; d = 0.18; } else { v = '_'; d = 0.045; }
    out.push({ i, v, t: time, d }); time += d;
  }
  return { list: out, total: time };
}

// ---------------------------------------------------------------- behavior
export class DemiBehavior {
  constructor(params) {
    this.P = params;
    this.cur = defaultParams();
    this.t = 0;
    this.state = 'idle'; this.stateT = 0;
    this.nextBlink = 1.5; this.blinkT = -1; this.blink = 1;
    this.gaze = [0, 0]; this.nextGaze = 1;
    this.posture = 0; this.nextPosture = 8;
    this.speech = null;
    this.idleEnabled = true;
    this.lookAt = null;               // [x, y] in -1..1 from pointer or camera
    this.lookGain = [1, 1];           // how much of lookAt goes to [eyes, head]
    this.manual = new Set();          // params pinned by the UI sliders
    this.onState = null;
    this.hold = false;                // screenshots: keep timed states, no blinking
    this.mood = null;                 // DemiMood: colours expressions and idle habits (demi-mood.js)
    this.tempUntil = 0;               // a gesture state held for a few seconds, then back
  }

  // a gesture from her reply: show that state for a while, then return to talking or idle
  perform(stateName, dur = 3) {
    if (!STATES[stateName]) return;
    this.setState(stateName);
    this.tempUntil = this.t + (STATES[stateName].dur || dur);
  }

  setState(name) {
    if (!STATES[name]) return;
    this.state = name; this.stateT = 0;
    if (this.onState) this.onState(name);
  }

  speak(text, opts = {}) {
    const vis = visemes(text);
    const rate = opts.rate || 1;
    this.speech = { text, vis, rate, t: 0, idx: 0, sync: null, onEnd: opts.onEnd, gestureT: 0, autoGesture: opts.gestures !== false };
    if (!this.tempUntil && !['explaining', 'presenting', 'speaking'].includes(this.state)) this.setState('speaking');
    if (opts.voice !== false && 'speechSynthesis' in window) {
      try {
        speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(text);
        u.rate = rate; u.pitch = 1.15;
        u.onboundary = (e) => { if (this.speech && this.speech.text === text) this.speech.sync = e.charIndex; };
        u.onend = () => { if (this.speech && this.speech.text === text) this.speech.done = true; };
        speechSynthesis.speak(u);
        this.speech.voiced = true;
      } catch (e) { /* no TTS: timeline only */ }
    }
  }

  stopSpeaking() {
    if ('speechSynthesis' in window) speechSynthesis.cancel();
    this.speech = null;
  }

  update(dt) {
    this.t += dt; this.stateT += dt;
    const st = STATES[this.state];
    if (st.dur && !this.hold && this.stateT > st.dur) this.setState(st.next);
    if (this.tempUntil && this.t > this.tempUntil) { this.tempUntil = 0; if (!st.dur) this.setState(this.speech ? 'speaking' : 'idle'); }
    const S = STATES[this.state];
    const target = Object.assign(defaultParams(), S.p);
    // ---- idle life
    const breathRate = (S.breath ?? 1) * (this.mood ? this.mood.breathRate() : 1);
    target.Breathing = 0.5 + 0.5 * Math.sin(this.t * 2 * Math.PI / (4.2 / breathRate));
    if (this.idleEnabled) {
      // gaze: mostly at the user, small saccades; bigger glances when waiting
      const roam = (S.gaze ?? 0.35) * (this.mood ? this.mood.gazeRoam() : 1);
      if (this.t > this.nextGaze) {
        const big = Math.random() < roam * 0.4;
        this.gaze = big ? [(Math.random() * 2 - 1) * 0.8, (Math.random() * 2 - 1) * 0.4] : [(Math.random() * 2 - 1) * 0.15 * (roam + 0.3), (Math.random() * 2 - 1) * 0.1];
        this.nextGaze = this.t + (big ? 1.2 : 0.8 + Math.random() * 2.6);
      }
      if (S.p.Eye_X === undefined) target.Eye_X += this.gaze[0];
      if (S.p.Eye_Y === undefined) target.Eye_Y += this.gaze[1];
      if (S.p.Head_X === undefined) target.Head_X += this.gaze[0] * 6;
      // posture: tiny drift + occasional weight shift
      if (this.t > this.nextPosture) { this.posture = (Math.random() * 2 - 1) * 0.22; this.nextPosture = this.t + 9 + Math.random() * 12; }
      target.Body_X += this.posture + Math.sin(this.t * 0.37) * 0.05;
      target.Head_Z += Math.sin(this.t * 0.51 + 1) * 1.6;
      target.Head_Y += Math.sin(this.t * 0.29) * 1.2;
      target.Hair_Sway += Math.sin(this.t * 0.9) * 0.12;
    }
    if (this.lookAt) {
      const [ge, gh] = this.lookGain;
      target.Eye_X = this.lookAt[0] * ge; target.Eye_Y = this.lookAt[1] * ge;
      target.Head_X = this.lookAt[0] * 18 * gh; target.Head_Y = this.lookAt[1] * 10 * gh;
    }
    // ---- mood: shades every expression and posture
    if (this.mood) { if (!this.hold) this.mood.step(dt); this.mood.apply(target, S); }
    // ---- gestures
    const g = S.gesture, gt = this.stateT;
    if (g === 'nod') target.Head_Y += 9 * Math.sin(Math.min(gt, 1.2) / 1.2 * Math.PI * 2) * (gt < 1.2 ? 1 : 0);
    if (g === 'bounce') { target.Body_Y += 0.3 * Math.abs(Math.sin(gt * 7)) * Math.max(0, 1 - gt / 1.5); }
    if (g === 'jolt') { target.Body_Y += gt < 0.25 ? 0.5 : 0; }
    if (g === 'wave') { target.Wrist_Rotation_L += 22 * Math.sin(gt * 9); target.Elbow_Bend_L += 10 * Math.sin(gt * 9 + 0.6); }
    if (g === 'stretch') { target.Head_Z += 6 * Math.sin(gt * 2); }
    // ---- lip sync
    if (this.speech) this.updateSpeech(dt, target);
    // ---- blinking
    const blinkMode = this.hold ? 'off' : (S.blink || 'normal');
    if (blinkMode !== 'off') {
      if (this.blinkT < 0 && this.t > this.nextBlink) this.blinkT = 0;
      if (this.blinkT >= 0) {
        const dur = blinkMode === 'slow' ? 0.9 : 0.22;
        this.blinkT += dt;
        const u = this.blinkT / dur;
        this.blink = u < 0.4 ? 1 - u / 0.4 : Math.min(1, (u - 0.4) / 0.6);
        if (u >= 1) {
          this.blinkT = -1; this.blink = 1;
          this.nextBlink = this.t + (blinkMode === 'slow' ? 2 + Math.random() * 2 : (Math.random() < 0.15 ? 0.25 : (2 + Math.random() * 4) * (this.mood ? this.mood.blinkScale() : 1)));
        }
      }
    } else this.blink = 1;
    // ---- write out with smoothing (sliders pinned by the user win)
    for (const k of Object.keys(PARAMS)) {
      if (this.manual.has(k)) { this.cur[k] = this.P[k]; continue; }
      const hl = HL[k] ?? HL.default;
      this.cur[k] = approach(this.cur[k], target[k], dt, hl);
      this.P[k] = this.cur[k];
    }
    for (const k of ['Hand_Pose_R', 'Hand_Pose_L', 'Arm_Front_R', 'Arm_Front_L']) if (!this.manual.has(k)) this.P[k] = target[k];
    this.P.Mouth_Pursed = target.Mouth_Pursed || 0;
    if (!this.manual.has('Eye_Open_L')) this.P.Eye_Open_L = this.cur.Eye_Open_L * this.blink;
    if (!this.manual.has('Eye_Open_R')) this.P.Eye_Open_R = this.cur.Eye_Open_R * this.blink;
  }

  updateSpeech(dt, target) {
    const sp = this.speech, list = sp.vis.list;
    if (sp.sync !== null) {             // TTS word boundary: jump the timeline to that character
      const j = list.findIndex(v => v.i >= sp.sync);
      if (j >= 0 && Math.abs(list[j].t - sp.t) > 0.12) sp.t = list[j].t;
      sp.sync = null;
    }
    sp.t += dt * sp.rate;
    while (sp.idx < list.length - 1 && list[sp.idx + 1].t <= sp.t) sp.idx++;
    const cur = list[sp.idx];
    const ended = sp.voiced ? (sp.done || sp.t > sp.vis.total + 4) : sp.t >= sp.vis.total;
    if (!cur || ended || (sp.t >= sp.vis.total && !sp.voiced)) {
      const cb = sp.onEnd; this.speech = null;
      if (['speaking', 'explaining'].includes(this.state)) this.setState('idle');
      if (cb) cb();
      return;
    }
    const v = sp.t >= sp.vis.total ? VIS._ : VIS[cur.v];
    target.Mouth_Open = v[0] * (0.85 + 0.15 * Math.sin(sp.t * 23));
    target.Mouth_Width = v[1]; target.Mouth_Round = v[2];
    target.Mouth_Form = Math.max(target.Mouth_Form, 0.25);
    // emphasis: brow lift on long vowels, small head beats
    if (cur.v === 'A' || cur.v === 'O') { target.Brow_L += 0.18; target.Brow_R += 0.18; }
    target.Head_Y += Math.sin(sp.t * 5.3) * 2; target.Head_Z += Math.sin(sp.t * 2.1) * 1.5;
    // natural gestures while talking: alternate presenting hand every couple of sentences
    if (this.state === 'speaking' && sp.autoGesture) {   // (off when her reply picks its own gestures)
      sp.gestureT += dt;
      const phase = Math.floor(sp.gestureT / 2.6) % 3;
      if (phase === 1) Object.assign(target, PALM_L);
      if (phase === 2) Object.assign(target, PALM_R);
    }
  }
}
