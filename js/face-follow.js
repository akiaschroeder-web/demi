// Camera follow: Demi looks at the person in front of the device.
// The front camera is read locally (nothing is uploaded). A face detector (MediaPipe BlazeFace,
// loaded from the CDN, model in assets/models) finds the nearest face; if it cannot load, a
// motion tracker follows whatever moves. The result is a look-at target in -1..1, the same
// as the pointer gives, handed to onLook (null when nobody has been seen for a while).
const MP = 'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.21';
const GAIN_X = 2.0, GAIN_Y = 1.6;   // camera field of view → how far she turns
const LOST_AFTER = 1.5;             // s without a face before she looks away on her own
const SMOOTH = 0.35;                // per detection, toward the new position

export class FaceFollow {
  constructor(onLook, onStatus = () => {}) {
    this.onLook = onLook; this.onStatus = onStatus;
    this.stream = null; this.video = null; this.detector = null; this.mode = null;
    this.pos = null; this.lastSeen = 0; this.timer = 0; this.prev = null;
  }
  get running() { return !!this.stream; }

  async start(modelUrl) {
    if (this.stream) return;
    if (!window.isSecureContext) throw new Error('the camera needs the page on https or localhost');
    if (!navigator.mediaDevices?.getUserMedia) throw new Error('this browser gives no camera access here');
    // an embedding page (such as a preview frame) can forbid the camera; the browser then refuses
    // without asking, which would otherwise read as "permission denied"
    const pp = document.permissionsPolicy || document.featurePolicy;
    if (pp?.allowsFeature && !pp.allowsFeature('camera')) throw new Error('this page is embedded somewhere that blocks the camera; open it on its own');
    this.onStatus('asking for the camera…');
    this.stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: 'user', width: { ideal: 320 }, height: { ideal: 240 } }, audio: false,
    });
    const v = this.video = document.createElement('video');
    v.playsInline = true; v.muted = true; v.srcObject = this.stream;
    await v.play();
    try {
      this.onStatus('loading the face detector…');
      const { FilesetResolver, FaceDetector } = await import(`${MP}/vision_bundle.mjs`);
      const files = await FilesetResolver.forVisionTasks(`${MP}/wasm`);
      this.detector = await FaceDetector.createFromOptions(files, {
        baseOptions: { modelAssetPath: modelUrl }, runningMode: 'VIDEO', minDetectionConfidence: 0.5,
      });
      this.mode = 'face';
    } catch (e) {
      console.warn('face detector unavailable, following motion instead', e);
      this.mode = 'motion';
    }
    if (!this.stream) return;   // stopped while loading
    this.onStatus(this.mode === 'face' ? 'looking for you' : 'following motion');
    this.tick();
  }

  stop() {
    clearTimeout(this.timer);
    this.stream?.getTracks().forEach(t => t.stop());
    this.stream = null; this.video = null; this.pos = null; this.prev = null;
    this.detector?.close?.(); this.detector = null;
    this.onLook(null); this.onStatus('off');
  }

  tick() {
    if (!this.stream) return;
    const v = this.video, now = performance.now() / 1000;
    let hit = null;
    if (v.readyState >= 2 && v.videoWidth) hit = this.mode === 'face' ? this.findFace(v) : this.findMotion(v);
    if (hit) {
      // the camera faces the viewer: their right is the left of its picture
      const t = [Math.max(-1, Math.min(1, -(hit[0] - 0.5) * 2 * GAIN_X)), Math.max(-1, Math.min(1, (hit[1] - 0.5) * 2 * GAIN_Y))];
      this.pos = this.pos ? [this.pos[0] + (t[0] - this.pos[0]) * SMOOTH, this.pos[1] + (t[1] - this.pos[1]) * SMOOTH] : t;
      if (now - this.lastSeen > LOST_AFTER && this.mode === 'face') this.onStatus('following you');
      this.lastSeen = now;
      this.onLook(this.pos);
    } else if (this.pos && now - this.lastSeen > LOST_AFTER) {
      this.pos = null; this.onLook(null);
      if (this.mode === 'face') this.onStatus('looking for you');
    }
    this.timer = setTimeout(() => this.tick(), 66);   // ~15 checks a second is plenty for a gaze
  }

  // the largest face; its eye line (a little above the box centre)
  findFace(v) {
    const r = this.detector.detectForVideo(v, performance.now());
    let best = null;
    for (const d of r.detections || []) { const b = d.boundingBox; if (b && (!best || b.width * b.height > best.width * best.height)) best = b; }
    return best ? [(best.originX + best.width / 2) / v.videoWidth, (best.originY + best.height * 0.4) / v.videoHeight] : null;
  }

  // fallback: centre of the pixels that changed since the last check, on a tiny grey copy
  findMotion(v) {
    const W = 64, H = 48;
    const c = this.cv || (this.cv = Object.assign(document.createElement('canvas'), { width: W, height: H }));
    const g = c.getContext('2d', { willReadFrequently: true });
    g.drawImage(v, 0, 0, W, H);
    const d = g.getImageData(0, 0, W, H).data, cur = new Uint8Array(W * H);
    for (let i = 0; i < W * H; i++) cur[i] = (d[i * 4] * 77 + d[i * 4 + 1] * 150 + d[i * 4 + 2] * 29) >> 8;
    const prev = this.prev; this.prev = cur;
    if (!prev) return null;
    let n = 0, sx = 0, sy = 0;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (Math.abs(cur[y * W + x] - prev[y * W + x]) > 28) { n++; sx += x; sy += y; }
    }
    // ignore sensor noise and whole-picture changes (light switched, camera moved)
    if (n < W * H * 0.01 || n > W * H * 0.6) return null;
    return [(sx / n + 0.5) / W, (sy / n + 0.5) / H];
  }
}
