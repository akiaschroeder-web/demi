// Demi's persistent mood (design 02-personality §6-7). A handful of attributes drift with what
// happens and settle back toward her baseline; they colour every expression and idle habit
// instead of switching between fixed presets. Emotions tagged in her replies add a short-lived
// expression on top and nudge the mood. The model lives in shared/mood.json (the brain server
// reads the same file); when the brain is connected its mood is authoritative and this one
// just keeps drifting between its updates.

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

export async function loadMoodModel(url = './shared/mood.json') {
  return (await fetch(url)).json();
}

export class DemiMood {
  constructor(model) {
    this.model = model;
    this.v = {};
    for (const [k, a] of Object.entries(model.attributes)) this.v[k] = a.baseline;
    this.expr = [];          // active expressions: {face, k, t, dur}
    this.idleT = 0;
  }

  // drift back toward baseline; a quiet minute slowly lowers energy and engagement
  step(dt) {
    for (const [k, a] of Object.entries(this.model.attributes)) {
      this.v[k] = a.baseline + (this.v[k] - a.baseline) * Math.pow(0.5, dt / a.half_life);
    }
    this.idleT += dt;
    if (this.idleT >= 60) { this.idleT -= 60; this.event('idle_minute'); }
    for (const e of this.expr) e.t += dt;
    this.expr = this.expr.filter(e => e.t < e.dur);
  }

  nudge(delta, k = 1) {
    for (const [name, d] of Object.entries(delta)) {
      const a = this.model.attributes[name];
      if (a) this.v[name] = clamp(this.v[name] + d * k, a.min, a.max);
    }
  }

  event(name, k = 1) {
    if (name === 'spoken_to') this.idleT = 0;
    const d = this.model.events[name];
    if (d) this.nudge(d, k);
  }

  // an emotion tagged in what she says: nudge the mood, show it for a while
  emote(name, k = 0.7, dur = 4) {
    const e = this.model.emotions[name];
    if (!e) return false;
    this.nudge(e.impulse, k);
    this.expr.push({ face: e.face, k, t: 0, dur });
    return true;
  }

  // the brain's mood replaces ours (it has seen the whole conversation)
  set(values) {
    for (const [k, x] of Object.entries(values || {})) if (k in this.v) this.v[k] = x;
  }

  // colour the behavior layer's targets; S is the current behavior state
  apply(target, S) {
    const m = this.v, pos = Math.max(0, m.valence);
    const face = {
      Mouth_Form: 0.3 * m.valence + 0.15 * m.amusement - 0.3 * m.frustration,
      Eye_Smile: 0.15 * m.amusement * (0.5 + pos),
      Brow_Form: -0.4 * m.frustration,
      Brow_L: 0.25 * (m.curiosity - 0.5), Brow_R: 0.25 * (m.curiosity - 0.5),
      Head_Z: 5 * (m.curiosity - 0.5),
      Head_Y: 7 * Math.max(0, 0.45 - m.energy),
      Body_Y: 0.25 * (m.confidence - 0.5) + 0.2 * (m.energy - 0.5),
      Pupil_Size: 0.15 * (m.engagement - 0.35) + 0.1 * (m.alertness - 0.5),
    };
    // in fixed poses (sleeping, apologizing…) the mood only shades the face lightly
    const k = S && S.dur ? 0.5 : 1;
    for (const [p, d] of Object.entries(face)) if (p in target) target[p] += d * k;
    const lid = clamp(0.7 + 0.3 * (m.energy * 0.6 + m.alertness * 0.6), 0.55, 1.05);
    target.Eye_Open_L *= lid; target.Eye_Open_R *= lid;
    // short expressions from tagged emotions, eased in and out
    for (const e of this.expr) {
      const w = Math.min(1, e.t / 0.25, (e.dur - e.t) / 0.6) * e.k;
      for (const [p, d] of Object.entries(e.face)) if (p in target) target[p] += d * w;
    }
  }

  // habits: how much her gaze wanders, how often she blinks, how fast she breathes
  gazeRoam() { return clamp(1.35 - this.v.focus - 0.4 * this.v.engagement, 0.3, 1.3); }
  blinkScale() { return 1 / clamp(0.55 + this.v.energy * 0.8, 0.5, 1.4); }
  breathRate() { return 0.8 + 0.35 * this.v.energy; }
}
