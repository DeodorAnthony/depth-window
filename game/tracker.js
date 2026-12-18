// Head tracking for Sightline: the same approach as the depth window demo.
// MediaPipe Face Landmarker finds your pupils in the front camera; their spacing gives distance
// and their position gives direction. Everything runs on the phone.

const M_PER_PT = 0.0254 / (460 / 3);   // iPhone 15 Pro Max: one CSS pixel = 0.166 mm
const CAM_BELOW_TOP = 0.0049;          // front camera: below the top edge of the display
const CAM_RIGHT = 0.0074;              // ...and right of the centre line
const IPD = 0.063;                     // average distance between pupils
const STATUS_BAR_PT = 54;              // Safari's page starts below the status bar

const MP = 'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.21';
const MODEL = 'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task';

export const metersPerPoint = M_PER_PT;

// One Euro filter: heavy smoothing when still, responsive when moving.
class OneEuro {
  constructor(minCutoff, beta, dCutoff = 1) { Object.assign(this, { minCutoff, beta, dCutoff }); this.reset(); }
  reset() { this.x = null; this.dx = null; this.t = 0; }
  static alpha(cutoff, dt) { const tau = 1 / (2 * Math.PI * cutoff); return 1 / (1 + tau / dt); }
  filter(v, t) {
    if (!this.x || t <= this.t) { this.x = v.slice(); this.dx = v.map(() => 0); this.t = t; return v.slice(); }
    const dt = t - this.t, ad = OneEuro.alpha(this.dCutoff, dt);
    this.dx = this.dx.map((d, i) => d + ad * ((v[i] - this.x[i]) / dt - d));
    const a = OneEuro.alpha(this.minCutoff + this.beta * Math.hypot(...this.dx), dt);
    this.x = this.x.map((c, i) => c + a * (v[i] - c));
    this.t = t;
    return this.x.slice();
  }
}

export class HeadTracker {
  // settings: an object with live `fov` (degrees) and `flip` (boolean) fields.
  constructor(video, settings, onStatus) {
    Object.assign(this, { video, settings, onStatus });
    this.eye = { x: 0, y: 0, z: 0.32 };
    this.hasFace = false;
    this.lastFaceAt = 0;
    this.landmarker = null;
    this.lastVideoTime = -1;
    this.errors = 0;
    this.onCPU = false;
    this.smoothXY = new OneEuro(1.2, 15);
    this.smoothZ = new OneEuro(0.6, 4);
  }

  // Resolves true when tracking is running, or rejects with a message to show the player.
  async start() {
    this.onStatus('Starting camera…');
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw new Error('unavailable');
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 }, frameRate: { ideal: 30 } },
      });
      this.video.muted = true;
      this.video.srcObject = stream;
      await this.video.play();
    } catch (err) {
      const framed = (() => { try { return self !== top; } catch { return true; } })();
      throw new Error(framed
        ? 'The camera can\'t be used inside this viewer. Open the page in Safari for head tracking.'
        : err?.name === 'NotAllowedError'
          ? 'Camera access was blocked. Allow it in Safari (aA → Website Settings → Camera) and reload.'
          : 'The camera isn\'t available here. Open this page in Safari over https.');
    }

    this.onStatus('Loading face tracking (about 10 MB, first time only)…');
    try {
      const { FaceLandmarker, FilesetResolver } = await import(`${MP}/vision_bundle.mjs`);
      const files = await FilesetResolver.forVisionTasks(`${MP}/wasm`);
      this.make = delegate => FaceLandmarker.createFromOptions(files, {
        baseOptions: { modelAssetPath: MODEL, delegate },
        runningMode: 'VIDEO', numFaces: 1,
        outputFaceBlendshapes: false, outputFacialTransformationMatrixes: false,
      });
      try { this.landmarker = await this.make('GPU'); } catch { this.landmarker = await this.make('CPU'); this.onCPU = true; }
    } catch {
      throw new Error('Face tracking couldn\'t load. Check your connection and reload.');
    }
    this.lastFaceAt = performance.now();
    return true;
  }

  // Call once per animation frame. Updates this.eye and this.hasFace.
  update(now) {
    const v = this.video;
    if (!this.landmarker || v.readyState < 2 || v.currentTime === this.lastVideoTime) return;
    this.lastVideoTime = v.currentTime;
    let result;
    try {
      result = this.landmarker.detectForVideo(v, now);
      this.errors = 0;
    } catch {
      if (++this.errors > 5 && !this.onCPU) {   // the GPU path keeps failing: switch to the CPU once
        this.onCPU = true;
        const old = this.landmarker;
        this.landmarker = null;
        this.make('CPU').then(l => { this.landmarker = l; old.close?.(); });
      }
      return;
    }
    const lm = result?.faceLandmarks?.[0];
    if (!lm) { this.hasFace = now - this.lastFaceAt < 600; return; }
    this.lastFaceAt = now;
    this.hasFace = true;

    const vw = v.videoWidth, vh = v.videoHeight;
    const mid = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, z: (a.z + b.z) / 2 });
    const L = lm.length > 473 ? lm[468] : mid(lm[33], lm[133]);
    const R = lm.length > 473 ? lm[473] : mid(lm[362], lm[263]);
    const ipdPx = Math.hypot((L.x - R.x) * vw, (L.y - R.y) * vh, (L.z - R.z) * vw);
    if (ipdPx < 4) return;
    const focalPx = (Math.max(vw, vh) / 2) / Math.tan(this.settings.fov * Math.PI / 360);
    const mPerPx = IPD / ipdPx;
    const u = ((L.x + R.x) / 2 - 0.5) * vw, w = ((L.y + R.y) / 2 - 0.5) * vh;

    // The front camera's picture isn't mirrored: moving to your right moves you left in the image.
    const right = -u * mPerPx * (this.settings.flip ? -1 : 1), up = -w * mPerPx;
    const fullScreen = innerHeight >= screen.height - 1 || navigator.standalone;
    const centreBelowCam = ((fullScreen ? 0 : STATUS_BAR_PT) + innerHeight / 2) * M_PER_PT - CAM_BELOW_TOP;

    const t = now / 1000;
    const [x, y] = this.smoothXY.filter([CAM_RIGHT + right, centreBelowCam + up], t);
    const [z] = this.smoothZ.filter([Math.max(focalPx * mPerPx, 0.12)], t);
    this.eye = { x, y, z };
  }
}
