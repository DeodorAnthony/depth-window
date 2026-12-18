// A small cloth simulation for the hero's cloak and headband.
//
// Each chain of bones (top to tip) becomes a chain of particles moved with Verlet integration:
// they keep their speed, feel gravity and air drag, and are pulled back to their rest spacing.
// Links between neighbouring chains keep the cloak spread out like fabric. Every frame the bones
// are turned to point along the simulated chain, which bends the skinned cloak mesh with them.
//
// Lengths are measured in "hero units" (the hero is about 1 unit tall), so the cloth behaves the
// same whatever size the hero is drawn at.
import * as THREE from 'three';

const _v = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3();
const _q = new THREE.Quaternion(), _pq = new THREE.Quaternion();
const _inv = new THREE.Matrix4(), _m = new THREE.Matrix4();
const _down = new THREE.Vector3(), _back = new THREE.Vector3(), _wq = new THREE.Quaternion();
const _c = new THREE.Vector3(), _d = new THREE.Vector3(), _ab = new THREE.Vector3();

export class Cloth {
  // root: the hero's outer object (its local frame is x right, y forward, z up, in hero units).
  // chains: arrays of bone names, top to tip. links: pairs of chain indices tied side by side.
  // collide(p): optional; nudges a point given in the root's local frame, returns true if it moved it.
  // capsules: body parts the cloth can't pass through, each { from, to, r }: two bone names (or a
  // bone name and a point in that bone's own frame, as [name, x, y, z]) and a radius in hero units.
  // Cloth that ends up inside one is pushed out behind it (toward the root's -y, his back).
  // Gravity pulls along the root's own -z, so a hero drawn leaning still has his cloak hang
  // down his body.
  constructor(root, chains, { links = [], gravity = 6, drag = 0.9, wind = 0, collide = null, capsules = [], iterations = 4 } = {}) {
    Object.assign(this, { root, links, gravity, drag, wind, collide, iterations });
    const point = ref => {
      const [name, ...xyz] = [].concat(ref);
      return { bone: root.getObjectByName(name), at: new THREE.Vector3(...(xyz.length ? xyz : [0, 0, 0])) };
    };
    this.capsules = capsules.map(c => ({ a: point(c.from), b: point(c.to), r: c.r, wa: new THREE.Vector3(), wb: new THREE.Vector3() }))
      .filter(c => c.a.bone && c.b.bone);
    this.chains = chains.map(names => {
      const bones = names.map(n => root.getObjectByName(n)).filter(Boolean);
      return { bones, rest: bones.map(b => b.quaternion.clone()), p: [], prev: [], len: [] };
    }).filter(c => c.bones.length > 1);
    this.ready = false;
    this.time = 0;
  }

  scale() { return this.root.getWorldScale(_v).x; }

  restPose() {
    for (const ch of this.chains) ch.bones.forEach((b, i) => b.quaternion.copy(ch.rest[i]));
    this.root.updateMatrixWorld(true);
  }

  // Start the particles where the bones are in their rest pose.
  reset() {
    this.restPose();
    const s = this.scale();
    for (const ch of this.chains) {
      ch.p = ch.bones.map(b => b.getWorldPosition(new THREE.Vector3()));
      ch.prev = ch.p.map(v => v.clone());
      ch.len = ch.p.slice(1).map((v, i) => v.distanceTo(ch.p[i]) / s);
    }
    this.linkLen = this.links.map(([a, b]) =>
      this.chains[a].p.map((v, i) => v.distanceTo(this.chains[b].p[i]) / s));
    this.ready = true;
  }

  // The hero was moved somewhere else in one go (a jump between heights): carry the cloth along
  // with him, keeping its motion, instead of letting it whip across the gap.
  carry(oldMatrixWorld) {
    if (!this.ready) return;
    this.root.updateMatrixWorld(true);
    _m.copy(this.root.matrixWorld).multiply(_inv.copy(oldMatrixWorld).invert());
    for (const ch of this.chains) for (let i = 0; i < ch.p.length; i++) {
      ch.p[i].applyMatrix4(_m);
      ch.prev[i].applyMatrix4(_m);
    }
  }

  step(dt) {
    if (!this.chains.length) return;
    if (!this.ready) this.reset();
    dt = Math.min(dt, 1 / 30);
    this.time += dt;
    const s = this.scale();
    const keep = Math.pow(this.drag, dt * 60);       // air drag, frame-rate independent
    const fall = this.gravity * s * dt * dt;
    const gust = this.wind * s * dt * dt * (0.6 + 0.4 * Math.sin(this.time * 1.7));

    // Bones back to rest, so each chain's top follows the body as the animation moved it.
    this.restPose();
    _inv.copy(this.root.matrixWorld).invert();
    this.root.getWorldQuaternion(_wq);
    _down.set(0, 0, -1).applyQuaternion(_wq);
    _back.set(0, -1, 0).applyQuaternion(_wq);
    for (const c of this.capsules) {
      c.wa.copy(c.a.at).applyMatrix4(c.a.bone.matrixWorld);
      c.wb.copy(c.b.at).applyMatrix4(c.b.bone.matrixWorld);
    }

    for (const ch of this.chains) {
      ch.bones[0].getWorldPosition(ch.p[0]);
      ch.prev[0].copy(ch.p[0]);
      for (let i = 1; i < ch.p.length; i++) {
        const p = ch.p[i], q = ch.prev[i];
        _v.subVectors(p, q).multiplyScalar(keep);
        q.copy(p);
        p.add(_v);
        p.addScaledVector(_down, fall);
        p.x += gust;
      }
    }

    for (let it = 0; it < this.iterations; it++) {
      for (const ch of this.chains) {
        for (let i = 1; i < ch.p.length; i++) this.keepApart(ch.p[i - 1], ch.p[i], ch.len[i - 1] * s, i === 1);
      }
      this.links.forEach(([a, b], k) => {
        const A = this.chains[a].p, B = this.chains[b].p;
        for (let i = 1; i < Math.min(A.length, B.length); i++) this.keepApart(A[i], B[i], this.linkLen[k][i] * s, false, 0.5);
      });
      if (this.collide) {
        for (const ch of this.chains) for (let i = 1; i < ch.p.length; i++) {
          _a.copy(ch.p[i]).applyMatrix4(_inv);
          if (this.collide(_a)) ch.p[i].copy(_a.applyMatrix4(this.root.matrixWorld));
        }
      }
      for (const c of this.capsules) {
        const R = c.r * s;
        for (const ch of this.chains) for (let i = 1; i < ch.p.length; i++) this.pushOut(ch.p[i], c.wa, c.wb, R);
      }
    }

    // Turn each bone so it points at the next particle down its chain.
    for (const ch of this.chains) {
      for (let i = 0; i < ch.bones.length - 1; i++) {
        const bone = ch.bones[i], child = ch.bones[i + 1];
        bone.updateWorldMatrix(true, true);
        child.getWorldPosition(_a).sub(bone.getWorldPosition(_b));
        const want = _v.subVectors(ch.p[i + 1], ch.p[i]);
        if (want.lengthSq() < 1e-16 || _a.lengthSq() < 1e-16) continue;
        _q.setFromUnitVectors(_a.normalize(), want.normalize());
        bone.parent.getWorldQuaternion(_pq);
        // new local = parent⁻¹ · correction · parent · local, i.e. the world rotation gains the correction
        bone.quaternion.premultiply(_pq.clone().invert().multiply(_q).multiply(_pq));
      }
      ch.bones[0].updateWorldMatrix(false, true);
    }
  }

  // Push a particle out of the capsule a-b (radius R), always out the back: cloth caught in front of
  // a leg or arm is put behind it, never through to the front of the body.
  pushOut(p, a, b, R) {
    _ab.subVectors(b, a);
    const t = Math.max(0, Math.min(1, _d.subVectors(p, a).dot(_ab) / Math.max(_ab.lengthSq(), 1e-16)));
    _c.copy(a).addScaledVector(_ab, t);
    _d.subVectors(p, _c);
    if (_d.lengthSq() >= R * R) return;
    const front = _d.dot(_back);
    if (front < 0) _d.addScaledVector(_back, -2 * front);      // in front of the bone: flip it behind
    if (_d.lengthSq() < 1e-16) _d.copy(_back);
    p.copy(_c).addScaledVector(_d.normalize(), R);
  }

  // Pull two particles back to `len` apart. A pinned first point (the chain's top) doesn't move.
  keepApart(a, b, len, aPinned, strength = 1) {
    _v.subVectors(b, a);
    const d = _v.length();
    if (d < 1e-12) return;
    const k = ((d - len) / d) * strength;
    if (aPinned) b.addScaledVector(_v, -k);
    else { a.addScaledVector(_v, k * 0.5); b.addScaledVector(_v, -k * 0.5); }
  }
}
