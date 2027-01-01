// PearStudio Stories: low-poly 3D engine (three.js + own post-processing). See README.md
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
export { THREE };
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const C = c => new THREE.Color(c);
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const ease = k => { k = clamp(k); return k * k * (3 - 2 * k); };
export const seg = (t, a, b) => ease((t - a) / (b - a));            // smooth 0..1 between times a and b
export const back = k => { k = clamp(k) - 1; return 1 + 2.7 * k * k * k + 1.7 * k * k; }; // overshoot
export const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
export const wob = (t, s = 0) => Math.sin(t * 1.3 + s) * .5 + Math.sin(t * 2.17 + s * 2.3) * .3 + Math.sin(t * .71 + s * 5.1) * .4;

// ---------- materials and primitives ----------
// multisampling can extrapolate far outside thin triangles: keep lit colour within what the surface could reflect
const TAME = '#include <opaque_fragment>\nvec3 tm=diffuseColor.rgb*7.+.25+totalEmissiveRadiance;gl_FragColor.rgb=min(gl_FragColor.rgb,tm);if(!(gl_FragColor.r>=0.&&gl_FragColor.g>=0.&&gl_FragColor.b>=0.))gl_FragColor.rgb=diffuseColor.rgb*.6;';
export const tame = m => { m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', TAME); }; return m; };
export const mat = (color, o = {}) => { const m = new THREE.MeshStandardMaterial({ color, roughness: .82, metalness: 0, ...o }); m.userData.flat = true; return tame(m); };
export const glow = (color, k = 2) => new THREE.MeshBasicMaterial({ color: C(color).multiplyScalar(k) });
const facet = g => { g = g.index ? g.toNonIndexed() : g; const p = g.attributes.position, out = [], a = V(0, 0, 0), b = V(0, 0, 0), c = V(0, 0, 0); for (let i = 0; i < p.count; i += 3) { a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1).sub(a); c.fromBufferAttribute(p, i + 2).sub(a); if (b.cross(c).lengthSq() > 1e-16) for (let j = 0; j < 3; j++) out.push(p.getX(i + j), p.getY(i + j), p.getZ(i + j)); } const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(out, 3)); q.computeVertexNormals(); return q; }; // real flat normals: shader derivatives sparkle on thin triangles
export function mesh(geo, m, x = 0, y = 0, z = 0, p) { m = m.isMaterial ? m : mat(m); const o = new THREE.Mesh(m.userData.flat ? facet(geo) : geo, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; if (p) p.add(o); return o; }
export const box = (w, h, d, m, x, y, z, p) => mesh(new THREE.BoxGeometry(w, h, d), m, x, y, z, p);
export const cyl = (r1, r2, h, n, m, x, y, z, p) => mesh(new THREE.CylinderGeometry(r1, r2, h, n), m, x, y, z, p);
export const ico = (r, d, m, x, y, z, p) => mesh(new THREE.IcosahedronGeometry(r, d), m, x, y, z, p);
export function jitter(geo, a, seed = 1) { // move shared vertices together
  const p = geo.attributes.position, m = new Map(), r = rng(seed);
  for (let i = 0; i < p.count; i++) { const k = [p.getX(i), p.getY(i), p.getZ(i)].map(v => +v.toFixed(3) || 0).join(); if (!m.has(k)) m.set(k, [r() - .5, r() - .5, r() - .5]); const j = m.get(k); p.setXYZ(i, p.getX(i) + j[0] * a, p.getY(i) + j[1] * a, p.getZ(i) + j[2] * a); }
  geo.computeVertexNormals(); return geo;
}
export function bake(group, vary = .06, seed = 3) { // merge plain static meshes into one, with per-face colour variation
  group.updateMatrixWorld(true); const inv = group.matrixWorld.clone().invert(), gs = [], dead = [], r = rng(seed);
  group.traverse(o => { if (o.isMesh && o.material.isMeshStandardMaterial && !o.userData.keep && !o.material.transparent && o.material.emissiveIntensity * (o.material.emissive.r + o.material.emissive.g + o.material.emissive.b) === 0) {
    let g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone(); for (const k of Object.keys(g.attributes)) if (k !== 'position') g.deleteAttribute(k);
    g.applyMatrix4(inv.clone().multiply(o.matrixWorld)); const n = g.attributes.position.count, c = new Float32Array(n * 3), m = o.material.color;
    for (let i = 0; i < n; i += 3) { const k = 1 + (r() - .5) * 2 * vary; for (let j = 0; j < 3; j++) c.set([m.r * k, m.g * k, m.b * k], (i + j) * 3); }
    g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.computeVertexNormals(); gs.push(g); dead.push(o); } });
  dead.forEach(o => o.parent.remove(o)); if (gs.length) mesh(mergeGeometries(gs), tame(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .88 })), 0, 0, 0, group); return group;
}

// ---------- people ----------
const J = ['y', 'lean', 'twist', 'tilt', 'hx', 'hy', 'hz', 'aL', 'zL', 'eL', 'wL', 'aR', 'zR', 'eR', 'wR', 'lL', 'kL', 'lR', 'kR', 'oL', 'oR'];
// a = arm forward, z = arm out to the side, e = elbow, w = forearm sideways, l = thigh forward, k = knee, o = leg outwards, h? = head
export const mix = (a, b, k) => Object.fromEntries(J.map(j => [j, lerp(a[j] || 0, b[j] || 0, k)]));
export const add = (a, b) => Object.fromEntries(J.map(j => [j, (a[j] || 0) + (b[j] || 0)]));
export const mirror = p => { const q = {}; for (const j of J) { const v = p[j] || 0; if (/^[azewlko][LR]$/.test(j)) q[j[0] + (j[1] === 'L' ? 'R' : 'L')] = v; else q[j] = ['twist', 'tilt', 'hy', 'hz'].includes(j) ? -v : v; } return q; };
export const pose = {
  idle: (t, s = 0) => ({ y: Math.sin(t * 2.1 + s) * .008, lean: .02, zL: .16 + Math.sin(t * 2.1 + s) * .02, zR: .16 + Math.sin(t * 2.1 + s) * .02, eL: .2, eR: .2, hx: Math.sin(t * 1.1 + s) * .03, hy: Math.sin(t * .63 + s) * .08 }),
  walk: (t, f = 1.7, a = 1) => { const p = t * f * Math.PI * 2 / 2, s = Math.sin(p), c = Math.cos(p); return { y: Math.abs(c) * .045 * a - .02, lean: .09 * a, twist: s * .12 * a, tilt: c * .03, hx: -.05, hy: -s * .08 * a, aL: -s * .65 * a, aR: s * .65 * a, eL: .45, eR: .45, zL: .12, zR: .12, lL: s * .62 * a, lR: -s * .62 * a, kL: Math.max(0, c) * .95 * a + .06, kR: Math.max(0, -c) * .95 * a + .06 }; },
  wave: (t, amp = 1) => ({ zL: 1.6, eL: 0, wL: .78 + Math.sin(t * 9) * .5 * amp, tilt: -.05, hz: -.1, zR: .18, eR: .25, y: Math.sin(t * 9) * .01 }),
  beckon: t => ({ zL: .5, aL: 1.35, eL: .7 + (Math.sin(t * 5) * .5 + .5) * 1.1, zR: .2, eR: .2, lean: .06, tilt: .05 }),
  shiver: t => ({ aL: .85, aR: .85, zL: -.18, zR: -.18, eL: 1.75, eR: 1.75, wL: -.5, wR: -.5, lean: .17 + Math.sin(t * 34) * .012, tilt: Math.sin(t * 29) * .014, hx: .2, y: -.02, kL: .12, kR: .12, lL: .08, lR: .08 }),
  reach: t => ({ aL: 1.5, aR: 1.35, zL: .15, zR: .15, eL: .15, eR: .25, lean: .3, lL: .35, kL: .3, lR: -.4, kR: .2, hx: -.2 }),
  dance: (t, k = 0) => { const b = t * 7 + k * 1.7, s = Math.sin(b), c = Math.cos(b); return k % 3 === 0 ? { y: Math.abs(s) * .12, zL: 2.2 + s * .4, zR: 2.2 - s * .4, wL: .3, wR: .3, tilt: s * .22, lL: Math.max(0, s) * .9, kL: Math.max(0, s) * 1.3, lR: Math.max(0, -s) * .9, kR: Math.max(0, -s) * 1.3 } : k % 3 === 1 ? { y: -.06 + Math.abs(c) * .1, zL: 1.5 + s * .5, zR: 1.5 - s * .5, wL: 1.2, wR: -1.2 * s, twist: s * .5, tilt: s * .12, oL: .4, oR: .4, kL: .3, kR: .3 } : { y: Math.abs(s) * .2, zL: 2.7, zR: 2.7, oL: .35 + s * .35, oR: .35 + s * .35, hz: s * .3 }; },
  sit: t => ({ y: -.5, lean: .32, lL: 2.05, lR: 2.05, kL: 2.2, kR: 2.2, oL: .08, oR: .08, aL: 1.05, aR: 1.05, zL: .1, zR: .1, eL: .75, eR: .75, wL: -.45, wR: -.45, hx: .25 + Math.sin(t * 1.6) * .02 }),
  kneel: t => ({ y: -.27, lean: .35, lL: 1.55, kL: 1.6, lR: -.05, kR: 1.6, aL: .55, aR: .95, eL: .5, eR: .3, zL: .12, zR: .05, hx: -.18 }),
  hold: t => ({ aR: 1.15, eR: .35, zR: .12, aL: 0, zL: .15, eL: .2 }),            // lantern arm (right)
};
export const mood = { // face presets
  neutral: {}, happy: { smile: 1, brow: .25, open: 1 }, joy: { smile: 1, mouth: .75, brow: .45, squint: 1, blush: 1 }, sad: { smile: -.8, brow: .15, tilt: .55, open: .8, lookY: -.3 },
  scared: { smile: -.35, mouth: .5, brow: .6, tilt: .4, open: 1.3 }, shock: { smile: 0, mouth: 1, brow: .8, open: 1.4 }, cry: { smile: -1, mouth: .2, brow: .2, tilt: .75, open: .75, tear: 1 }, tender: { smile: .7, brow: .2, tilt: .3, open: .95, blush: .8 }, angry: { smile: -.7, brow: -.3, tilt: -.6, open: .85 },
};
export const mixMood = (a, b, k) => { const r = {}; for (const f of ['smile', 'mouth', 'brow', 'tilt', 'lookX', 'lookY', 'squint', 'blush', 'tear']) r[f] = lerp(a[f] || 0, b[f] || 0, k); r.open = lerp(a.open ?? 1, b.open ?? 1, k); return r; };
const HX = .35, HY = .345, HZ = .325;
let SURF = null; // set while a body with another shape (Pear) places its face
const surf = (x, y, off = 0) => SURF ? SURF(x, y, off) : V(x, y, HZ * Math.sqrt(Math.max(.02, 1 - (x / HX) ** 2 - (y / HY) ** 2)) + off);
export class Person extends THREE.Group {
  constructor(o = {}) {
    super(); const { skin = '#f2b48c', top = '#e8604c', pants = '#35406b', shoes = '#f4ede0', hair = '#3b2a2a', style = 'short', size = 1, shadow = null, seed = 1, scarf } = o;
    this.o = o; const M = c => shadow || mat(c), S = M(skin), T = M(top), P = M(pants), H = shadow || mat(hair, { side: THREE.DoubleSide }), D = M(C(top).multiplyScalar(.72)); this.scale.setScalar(size);
    this.body = new THREE.Group(); this.add(this.body); const b = this.body; b.position.y = .52;
    const pel = cyl(.165, .185, .16, 8, P, 0, .02, 0, b); pel.scale.z = .8;
    this.tor = new THREE.Group(); this.tor.position.y = .06; b.add(this.tor); const tr = this.tor;
    const g = new THREE.CylinderGeometry(.15, .225, .46, 9, 3); jitter(g, .018, seed); const tb = mesh(g, T, 0, .22, 0, tr); tb.scale.z = .8;
    const hem = cyl(.222, .222, .06, 9, D, 0, .01, 0, tr); hem.scale.z = .82;
    if (style !== 'dress') { const pk = box(.2, .12, .04, D, 0, .11, .165, tr); pk.rotation.x = -.13; }
    const hood = mesh(new THREE.TorusGeometry(.125, .055, 5, 9), scarf ? M(scarf) : D, 0, .45, -.01, tr); hood.rotation.x = Math.PI / 2 - .22;
    if (scarf) { const e = box(.09, .26, .04, M(scarf), .1, .33, .17, tr); e.rotation.z = .15; }
    else for (const s of [-1, 1]) cyl(.009, .009, .12, 4, M('#fff3e0'), s * .045, .36, .155, tr).rotation.x = -.18;
    const limb = (x, y, par, L1, L2, r, m1, m2, end) => { const a = new THREE.Group(), f = new THREE.Group(); a.rotation.order = 'XYZ'; a.position.set(x, y, 0); par.add(a); ico(r * 1.04, 1, m1, 0, 0, 0, a); cyl(r, r * .92, L1, 7, m1, 0, -L1 / 2, 0, a); f.position.y = -L1; a.add(f); ico(r * .95, 1, m1, 0, 0, 0, f); cyl(r * .92, r * 1.0, L2, 7, m2, 0, -L2 / 2, 0, f); end(f, L2); return [a, f]; };
    const hand = (f, L) => { cyl(.071, .071, .04, 7, D, 0, -L + .01, 0, f); const h = ico(.066, 1, S, 0, -L - .045, 0, f); h.scale.set(.85, 1.1, .95); f.userData.L = L; };
    [this.aL, this.fL] = limb(.185, .385, tr, .205, .19, .062, T, T, hand); [this.aR, this.fR] = limb(-.185, .385, tr, .205, .19, .062, T, T, hand);
    const foot = (f, L) => { const s = mesh(jitter(new THREE.BoxGeometry(.125, .085, .23, 1, 1, 2), .012, 4), M(shoes), 0, -L - .015, .045, f); box(.13, .025, .24, M(C(shoes).multiplyScalar(.6)), 0, -L - .055, .045, f); };
    [this.lL, this.sL] = limb(.088, -.02, b, .22, .2, .08, P, P, foot); [this.lR, this.sR] = limb(-.088, -.02, b, .22, .2, .08, P, P, foot);
    this.head = new THREE.Group(); this.head.position.y = .47; tr.add(this.head); cyl(.07, .075, .1, 7, S, 0, .01, 0, this.head);
    const hd = this.skull = new THREE.Group(); hd.position.y = .335; this.head.add(hd);
    const hg = new THREE.IcosahedronGeometry(1, 3); hg.scale(HX, HY, HZ); mesh(hg, S, 0, 0, 0, hd);
    for (const s of [-1, 1]) { const e = ico(.066, 1, S, s * HX * .98, -.02, -.01, hd); e.scale.x = .55; }
    this.buildHair(hd, H, style, seed); this.face = null; if (!shadow) this.buildFace(hd, skin, hair);
    if (o.glasses && !shadow) for (const s of [-1, 1]) { const r = mesh(new THREE.TorusGeometry(.085, .011, 5, 12), mat('#2b2530'), s * .13, .0, .335, hd); r.rotation.y = s * .28; }
    this.setPose(pose.idle(0));
  }
  buildHair(hd, H, style, seed) {
    if (style === 'bald') return; const r = rng(seed * 7 + 1), long = style === 'long' || style === 'dress', g0 = new THREE.IcosahedronGeometry(1, 3), p = g0.attributes.position, out = [], n = V(0, 0, 0);
    for (let i = 0; i < p.count; i += 3) { n.set(0, 0, 0); for (let j = 0; j < 3; j++) n.add(V(p.getX(i + j), p.getY(i + j), p.getZ(i + j))); n.divideScalar(3); const lim = n.z > .15 ? .46 + .12 * Math.sin(n.x * 5 + seed) : n.z > -.25 ? .02 : long ? -.7 : -.42; if (n.y > lim) for (let j = 0; j < 3; j++) out.push(p.getX(i + j), p.getY(i + j), p.getZ(i + j)); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(out, 3)); g.scale(HX * 1.13, HY * 1.13, HZ * 1.15); jitter(g, .035, seed); const hm = mesh(g, H, 0, .012, -.01, hd); hm.userData.keep = 1;
    const spike = (x, y, z, l, w, rx, rz) => { const s = mesh(new THREE.ConeGeometry(w, l, 5), H, x, y, z, hd); s.rotation.set(rx, 0, rz); s.scale.z = .6; return s; };
    if (style === 'grey' ) return;
    for (let i = 0; i < 7; i++) { const x = (i / 6 - .5) * .52, q = surf(x, .2 - Math.abs(x) * .12, .035); spike(q.x, q.y, q.z, .2 + r() * .05, .078, Math.PI - .25, x * 1.1 + (r() - .5) * .4 + .22); }
    if (!long) for (let i = 0; i < 6; i++) spike((r() - .5) * .3, HY * 1.1, -.05 - r() * .15, .17, .07, -.7 - r() * .5, (r() - .5) * 1.2);
    else for (const s of [-1, 1]) { const a = cyl(.075, .05, .42, 6, H, s * .3, -.2, -.05, hd); a.rotation.z = s * .12; ico(.06, 1, H, s * .33, -.42, -.05, hd); }
  }
  buildFace(hd, skin, hair) {
    const f = this.face = {}, dark = new THREE.MeshStandardMaterial({ color: '#20141c', roughness: .25 }), wh = glow('#ffffff', 1.1), br = mat(C(hair).multiplyScalar(.7));
    f.eyes = [-1, 1].map(s => { const g = new THREE.Group(); hd.add(g); const e = mesh(new THREE.SphereGeometry(1, 18, 14), dark, 0, 0, 0, g); e.scale.set(.052, .078, .022); e.castShadow = false; const a = mesh(new THREE.SphereGeometry(1, 8, 6), wh, .016, .03, .02, g); a.scale.set(.019, .023, .008); const c = mesh(new THREE.SphereGeometry(1, 8, 6), wh, -.016, -.034, .017, g); c.scale.set(.009, .011, .006); [a, c].forEach(q => q.castShadow = false);
      const arc = mesh(new THREE.TorusGeometry(.05, .013, 5, 10, Math.PI), dark, 0, 0, 0, hd); arc.castShadow = false; return { g, arc, s }; });
    f.brows = [-1, 1].map(s => { const m = mesh(new THREE.CapsuleGeometry(.0135, .085, 3, 6), br, 0, 0, 0, hd); m.castShadow = false; return { m, s }; });
    const n = mesh(new THREE.ConeGeometry(.03, .06, 5), mat(C(skin).lerp(C('#e06a50'), .22)), 0, -.055, HZ + .012, hd); n.rotation.x = Math.PI / 2 - .5;
    f.cheeks = [-1, 1].map(s => { const c = new THREE.Mesh(new THREE.CircleGeometry(.055, 14), new THREE.MeshBasicMaterial({ color: '#ff5a5a', transparent: true, opacity: 0, depthWrite: false })); const q = surf(s * .2, -.1, .008); c.position.copy(q); c.lookAt(q.clone().multiplyScalar(2)); c.scale.y = .7; hd.add(c); return c; });
    f.tears = [-1, 1].map(s => { const c = mesh(new THREE.SphereGeometry(1, 8, 8), new THREE.MeshStandardMaterial({ color: '#bfe8ff', roughness: .05, emissive: '#6fc4ff', emissiveIntensity: .5 }), 0, 0, 0, hd); c.scale.set(.017, .028, .012); c.castShadow = false; return { c, s }; });
    const N = 13; f.N = N; f.mg = new THREE.BufferGeometry(); f.mg.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(N * 2 * 3), 3)); const ix = []; for (let i = 0; i < N - 1; i++) ix.push(i, i + N, i + 1, i + 1, i + N, i + N + 1); f.mg.setIndex(ix);
    f.mo = new THREE.Mesh(f.mg, new THREE.MeshBasicMaterial({ color: '#4a1420', side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -60 })); f.mo.frustumCulled = false; hd.add(f.mo);
    f.tg = f.mg.clone(); f.to = new THREE.Mesh(f.tg, new THREE.MeshBasicMaterial({ color: '#e0566a', side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -8, polygonOffsetUnits: -120 })); f.to.frustumCulled = false; hd.add(f.to); this.setFace({}, 0);
  }
  setFace(m, t = 0, talk = 0) { // t drives blinking
    const f = this.face; if (!f) return this; const { smile = .15, mouth = 0, brow = 0, tilt = 0, open = 1, lookX = 0, lookY = 0, squint = 0, blush = 0, tear = 0 } = m;
    const sd = (this.o.seed || 1) * 1.37, bt = (t + sd) % 3.1, bl = bt < .16 ? Math.abs(bt / .08 - 1) : 1, op = Math.max(.07, open * bl);
    for (const { g, arc, s } of f.eyes) { const x = s * .13 + lookX * .03, y = -.005 + lookY * .025, q = surf(x, y, -.002); g.position.copy(q); g.rotation.set(-y * 1.5, x * 2.4, 0); g.scale.set(1 + (1 - bl) * .15, op, 1); g.visible = squint < .5; arc.visible = squint >= .5; arc.position.copy(surf(x, y - .015, .006)); arc.rotation.y = x * 2.4; }
    for (const { m: b, s } of f.brows) { const q = surf(s * .135, .125 + brow * .05 + (open - 1) * .03, .022); b.position.copy(q); b.rotation.set(0, s * .35, Math.PI / 2 - s * (tilt * .55) - s * .08); }
    f.cheeks.forEach(c => { c.material.opacity = .12 + blush * .32; });
    for (const { c, s } of f.tears) { const k = (t * .55 + (s > 0 ? .45 : 0)) % 1; c.visible = tear > .05; c.position.copy(surf(s * (.15 + k * .03), -.07 - k * .16, .012)); c.scale.setScalar(1).multiply(V(.017, .028, .012)).multiplyScalar(tear * Math.min(1, k * 5) * (1 - Math.max(0, k - .85) * 6)); }
    const mo = Math.max(mouth, talk), w = .085 + Math.max(0, smile) * .03 - mo * .02, P = f.mg.attributes.position, T = f.tg.attributes.position, N = f.N;
    for (let i = 0; i < N; i++) { const u = i / (N - 1) * 2 - 1, a = Math.sqrt(1 - u * u), x = u * w, cv = -.155 + smile * .045 * (u * u - .45), top = cv + a * (.008 + mo * .022 * (1 - Math.max(0, smile))), bot = cv - a * (.008 + mo * (.075 + Math.max(0, smile) * .02)); let q = surf(x, top, .012); P.setXYZ(i, q.x, q.y, q.z); q = surf(x, bot, .012); P.setXYZ(i + N, q.x, q.y, q.z);
      const tt = lerp(top, bot, .62 + (u * u) * .38); q = surf(x * .8, tt, .009); T.setXYZ(i, q.x, q.y, q.z); q = surf(x * .8, lerp(top, bot, .96), .009); T.setXYZ(i + N, q.x, q.y, q.z); }
    f.to.visible = mo > .25; P.needsUpdate = T.needsUpdate = true; return this;
  }
  setPose(p) { const g = j => p[j] || 0;
    this.body.position.y = .52 + g('y'); this.tor.rotation.set(g('lean'), g('twist'), g('tilt')); this.head.rotation.set(g('hx'), g('hy'), g('hz'));
    this.aL.rotation.set(-g('aL'), 0, g('zL')); this.aR.rotation.set(-g('aR'), 0, -g('zR')); this.fL.rotation.set(-g('eL'), 0, g('wL')); this.fR.rotation.set(-g('eR'), 0, -g('wR'));
    this.lL.rotation.set(-g('lL'), 0, g('oL')); this.lR.rotation.set(-g('lR'), 0, -g('oR')); this.sL.rotation.x = g('kL'); this.sR.rotation.x = g('kR'); return this; }
  at(x, z, ry = 0) { this.position.set(x, this.position.y, z); this.rotation.y = ry; return this; }
  noCast() { this.traverse(o => { o.castShadow = false; }); return this; }
}

// ---------- living shadows: a second puppet, flattened on the ground (rise 0) or standing up (rise 1) ----------
export class Shade extends THREE.Group {
  constructor(o = {}, { alpha = .78, color = '#0d0a24', rim = '#7a5cff' } = {}) {
    super(); this.u = { col: { value: C(color) }, rim: { value: C(rim) }, a: { value: alpha }, rise: { value: 0 }, time: { value: 0 }, diss: { value: 0 } };
    const m = new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, side: THREE.DoubleSide, stencilWrite: true, stencilRef: 1, stencilFunc: THREE.NotEqualStencilFunc, stencilZPass: THREE.ReplaceStencilOp,
      vertexShader: 'uniform float time,rise;varying vec3 n,v,w;void main(){vec4 q=modelMatrix*vec4(position,1.);q.x+=sin(q.z*7.+time*3.+q.y*5.)*.012;w=q.xyz;vec4 p=viewMatrix*q;v=-p.xyz;n=normalMatrix*normal;gl_Position=projectionMatrix*p;}',
      fragmentShader: 'uniform vec3 col,rim;uniform float a,rise,time,diss;varying vec3 n,v,w;float h(vec3 p){return fract(sin(dot(floor(p*26.),vec3(12.9,78.2,37.7)))*43758.5);}void main(){if(h(w)<diss)discard;vec3 N=normalize(n);float f=pow(max(0.,1.-abs(dot(N,normalize(v)))),3.)*rise*smoothstep(-.35,.7,N.y+.35*N.x);if(!(f>=0.&&f<=1.))f=0.;float foot=mix(1.,smoothstep(-.02,.35,w.y),rise*.8);gl_FragColor=vec4(col+rim*f*1.3,mix(a,1.,step(.3,rise)));}' });
    m.userData.flat = true; this.m = m; this.p = new Person({ ...o, shadow: m }); this.p.noCast(); this.p.traverse(q => { q.receiveShadow = false; q.renderOrder = 5; q.frustumCulled = false; }); this.add(this.p); this.matrixAutoUpdate = false; this.set({});
  }
  set({ dir = [0, 1], len = 1.6, rise = 0, t = 0, diss }) { const k = len * (1 - rise), l = Math.hypot(...dir) || 1; this.u.rise.value = rise; this.u.time.value = t; if (diss !== undefined) this.u.diss.value = diss; const up = rise > .3, m = this.m; if (m.depthWrite !== up) { m.depthWrite = up; m.stencilWrite = !up; m.side = up ? THREE.FrontSide : THREE.DoubleSide; m.transparent = !up; m.polygonOffset = !up; m.needsUpdate = true; }
    this.matrix.set(1, dir[0] / l * k, 0, 0, 0, Math.max(rise, .0004), 0, .022, 0, dir[1] / l * k, 1, 0, 0, 0, 0, 1); this.matrixWorldNeedsUpdate = true; return this; }
}

// ---------- world pieces ----------
export function sky(top, mid, low, { sun = V(0, .2, -1), sunCol = '#ffd9a0', disc = .9993, stars = 0, glowK = 1 } = {}) {
  const u = { top: { value: C(top) }, mid: { value: C(mid) }, low: { value: C(low) }, sun: { value: sun.clone().normalize() }, sc: { value: C(sunCol) }, disc: { value: disc }, st: { value: stars }, gk: { value: glowK }, time: { value: 0 } };
  const m = new THREE.Mesh(new THREE.SphereGeometry(400, 32, 20), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: u, vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `uniform vec3 top,mid,low,sun,sc;uniform float disc,st,time,gk;varying vec3 d;float h(vec3 p){return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453);}
    void main(){vec3 n=normalize(d);float y=n.y;vec3 c=mix(low,mid,smoothstep(-.02,.22,y));c=mix(c,top,smoothstep(.15,.75,y));float s=max(dot(n,sun),0.);c+=sc*gk*(pow(s,900.)*1.2+pow(s,60.)*.35+pow(s,8.)*.18);c+=sc*4.*smoothstep(disc,disc+.00025,s);
    if(st>0.){vec3 q=n*95.,f=floor(q);float r=h(f);vec3 o=vec3(h(f+1.),h(f+2.),h(f+3.))*.6+.2;float z=length(fract(q)-o);c+=st*step(.93,r)*smoothstep(.13,.0,z)*(.6+.4*sin(time*3.+r*400.))*smoothstep(.0,.25,y)*vec3(1.6,1.7,2.2);}gl_FragColor=vec4(c,1.);}` }));
  m.renderOrder = -10; m.frustumCulled = false; m.u = u; return m;
}
export function house(o = {}) { // front faces +z
  const { w = 3, h = 3, d = 3, wall = '#e8b48a', roof = '#a8483f', lit = 0, seed = 1, floors = 2, glowCol = '#ffb84d' } = o, g = new THREE.Group(), r = rng(seed), tr = C(wall).multiplyScalar(.62);
  box(w, h, d, wall, 0, h / 2, 0, g); box(w + .12, .22, d + .12, C(wall).multiplyScalar(.55), 0, .11, 0, g); box(w + .1, .1, d + .1, tr, 0, h - .05, 0, g);
  const rh = w * .42, s = new THREE.Shape([new THREE.Vector2(-w / 2 - .28, 0), new THREE.Vector2(w / 2 + .28, 0), new THREE.Vector2(0, rh)]), rg = new THREE.ExtrudeGeometry(s, { depth: d + .5, bevelEnabled: false }); mesh(rg, roof, 0, h, -d / 2 - .25, g);
  for (const k of [-1, 1]) for (let i = 0; i < 4; i++) { const b = box(.09, .05, d + .56, C(roof).multiplyScalar(.78), k * (w / 2 + .28) * (1 - (i + .3) / 4), h + rh * (i + .3) / 4 + .03, 0, g); b.rotation.z = -k * Math.atan(rh / (w / 2 + .28)); }
  box(.34, .9, .34, C(roof).multiplyScalar(.7), w * .25, h + rh * .75, -d * .2, g); box(.42, .1, .42, tr, w * .25, h + rh * .75 + .45, -d * .2, g);
  const win = (x, y, z, ry) => { const q = new THREE.Group(); q.position.set(x, y, z); q.rotation.y = ry; g.add(q); box(.74, .92, .08, '#fbeeda', 0, 0, 0, q); const on = r() < lit; const gl = box(.58, .76, .06, on ? glow(glowCol, 2.1) : mat('#33456e', { roughness: .25 }), 0, 0, .03, q); if (on) gl.castShadow = false; box(.05, .76, .05, '#fbeeda', 0, 0, .06, q); box(.58, .05, .05, '#fbeeda', 0, .06, .06, q); box(.84, .08, .18, tr, 0, -.5, .06, q); if (r() < .5) for (let i = 0; i < 4; i++) ico(.08 + r() * .04, 0, ['#ff6b6b', '#ffd166', '#7bd389', '#f78fb3'][i], -.27 + i * .18, -.4, .12, q); };
  for (let f = 0; f < floors; f++) { const y = h * (f + .56) / floors; const n = Math.max(1, Math.round(w / 1.35)); for (let i = 0; i < n; i++) { const x = (i - (n - 1) / 2) * w / n; if (!(f === 0 && i === Math.floor(n / 2))) win(x, y, d / 2 + .02, 0); } win(w / 2 + .02, y, 0, Math.PI / 2); win(-w / 2 - .02, y, 0, -Math.PI / 2); }
  const n = Math.max(1, Math.round(w / 1.35)), dx = (Math.floor(n / 2) - (n - 1) / 2) * w / n; box(.86, 1.42, .1, '#fbeeda', dx, .71, d / 2 + .02, g); box(.7, 1.3, .1, o.door || '#4f7f86', dx, .65, d / 2 + .05, g); ico(.045, 1, '#ffd166', dx + .24, .66, d / 2 + .13, g); box(1.1, .12, .5, '#b9a08c', dx, .06, d / 2 + .3, g); g.userData.dx = dx;
  return bake(g, .05, seed);
}
export function tree(seed = 1, { h = 3, leaf = '#e98a3c', trunk = '#6b4433', kind = 'round' } = {}) {
  const g = new THREE.Group(), r = rng(seed); const tk = mesh(jitter(new THREE.CylinderGeometry(h * .035, h * .065, h * .55, 6, 3), .06, seed), trunk, 0, h * .27, 0, g); void tk;
  if (kind === 'pine') for (let i = 0; i < 4; i++) { const c = mesh(jitter(new THREE.ConeGeometry(h * (.3 - i * .055), h * .34, 8, 1), .08, seed + i), C(leaf).multiplyScalar(.85 + i * .09), 0, h * (.38 + i * .18), 0, g); c.rotation.y = r() * 3; }
  else if (kind !== 'bare') for (let i = 0; i < 6; i++) { const a = r() * 6.3, q = i ? h * .17 : 0, s = h * (i ? .15 + r() * .07 : .25); mesh(jitter(new THREE.IcosahedronGeometry(s, 1), s * .28, seed * 9 + i), C(leaf).offsetHSL((r() - .5) * .04, 0, (r() - .5) * .08), Math.cos(a) * q, h * .72 + (r() - .4) * h * .2, Math.sin(a) * q, g); }
  else for (let i = 0; i < 7; i++) { const a = r() * 6.3, b = cyl(h * .008, h * .02, h * .4, 4, trunk, Math.cos(a) * h * .1, h * (.5 + r() * .22), Math.sin(a) * h * .1, g); b.rotation.set(Math.sin(a) * .8, 0, -Math.cos(a) * .8); }
  return bake(g, .07, seed);
}
export function lamp(on = 1, col = '#ffc46b') { const g = new THREE.Group(), m = '#2c2f45'; cyl(.05, .09, 2.5, 6, m, 0, 1.25, 0, g); cyl(.14, .18, .16, 6, m, 0, .08, 0, g); cyl(.2, .12, .06, 6, m, 0, 2.5, 0, g); cyl(.06, .24, .16, 6, m, 0, 2.94, 0, g); bake(g); const b = cyl(.15, .1, .34, 6, on ? glow(col, 3.5) : mat('#5d6480', { roughness: .3 }), 0, 2.7, 0, g); b.castShadow = !on; g.bulb = b; return g; }
export function lantern(col = '#ffb347') { const g = new THREE.Group(), m = mat('#3a2f3f', { roughness: .4, metalness: .4 }); cyl(.085, .1, .035, 6, m, 0, -.13, 0, g); cyl(.03, .095, .07, 6, m, 0, .13, 0, g); for (let i = 0; i < 6; i++) { const a = i / 6 * 6.283; cyl(.006, .006, .24, 4, m, Math.cos(a) * .08, 0, Math.sin(a) * .08, g); } mesh(new THREE.TorusGeometry(.06, .009, 4, 10), m, 0, .2, 0, g); const f = ico(.052, 1, glow(col, 6), 0, -.02, 0, g); f.scale.y = 1.5; g.traverse(o => { o.castShadow = false; });
  const l = new THREE.PointLight(col, 6, 14, 1.7); l.castShadow = true; l.shadow.mapSize.set(512, 512); l.shadow.bias = -.004; l.shadow.normalBias = .03; l.shadow.radius = 3; l.position.y = .02; g.add(l); g.light = l; g.flame = f; g.flick = (t, k = 1) => { const q = 1 + Math.sin(t * 13) * .05 + Math.sin(t * 23.7) * .04; l.intensity = (g.power || 6) * k * q; f.scale.set(q * Math.min(1, k + .1), 1.5 * q * Math.min(1, k + .1), q * Math.min(1, k + .1)); }; return g; }
export function paving(w, d, { seed = 2, a = '#c9a184', b = '#a77f70', gap = '#7d5c56', s = .62 } = {}) { // flat ground y=0 with stones
  const g = new THREE.Group(), r = rng(seed); box(w, .2, d, gap, 0, -.112, 0, g); const gs = [], col = [], c = new THREE.Color();
  for (let z = -d / 2, j = 0; z < d / 2; z += s, j++) for (let x = -w / 2 - (j % 2) * s * .5; x < w / 2; x += s * 1.25) { const q = new THREE.BoxGeometry(s * 1.17, .05, s * .92).toNonIndexed(); q.deleteAttribute('uv'); q.translate(x + s * .6, -.027 + r() * .012, z + s / 2); c.set(a).lerp(C(b), r()).multiplyScalar(.93 + r() * .14); for (let i = 0; i < 36; i++) col.push(c.r, c.g, c.b); gs.push(q); }
  const m = mergeGeometries(gs); m.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); const o = mesh(m, tame(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .75 })), 0, 0, 0, g); o.castShadow = false; return g;
}
export function terrain(size, n, fn, colA, colB, seed = 1) { const g = new THREE.PlaneGeometry(size, size, n, n).toNonIndexed(); g.rotateX(-Math.PI / 2); const p = g.attributes.position, c = [], r = rng(seed), q = new THREE.Color(), mem = new Map(); for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), k = x.toFixed(2) + z.toFixed(2); if (!mem.has(k)) mem.set(k, [(r() - .5) * size / n * .5, (r() - .5) * size / n * .5]); const j = mem.get(k); p.setXYZ(i, x + j[0], fn(x + j[0], z + j[1]), z + j[1]); } for (let i = 0; i < p.count; i += 3) { q.set(colA).lerp(C(colB), r()); for (let j = 0; j < 3; j++) c.push(q.r, q.g, q.b); } g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); g.computeVertexNormals(); return mesh(g, tame(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .95 }))); }
export function grass(n, fn, colA, colB, seed = 1) { // blades swaying in a vertex shader; fn(r) -> [x,y,z,scale] or null
  let g = new THREE.ConeGeometry(.035, .34, 3, 2); g.translate(0, .17, 0); g = facet(g); const u = { value: 0 }, m = mat('#ffffff', { side: THREE.DoubleSide }); m.customProgramCacheKey = () => 'grass'; m.onBeforeCompile = s => { s.uniforms.uT = u; s.vertexShader = 'uniform float uT;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvec3 ip=instanceMatrix[3].xyz;transformed.x+=sin(uT*2.2+ip.x*.9+ip.z*.6)*.35*position.y*position.y*3.;'); };
  const o = new THREE.InstancedMesh(g, m, n), r = rng(seed), M = new THREE.Matrix4(), q = new THREE.Quaternion(), c = new THREE.Color(); let k = 0; for (let i = 0; i < n * 3 && k < n; i++) { const f = fn(r); if (!f) continue; q.setFromEuler(new THREE.Euler((r() - .5) * .6, r() * 6, (r() - .5) * .6)); M.compose(V(f[0], f[1], f[2]), q, V(1, f[3] || 1, 1)); o.setMatrixAt(k, M); o.setColorAt(k++, c.set(colA).lerp(C(colB), r())); } o.count = k; o.receiveShadow = true; o.frustumCulled = false; o.time = u; return o; }
export function clouds(n, { r0 = 120, y0 = 28, col = '#ffd2b0', seed = 5, arc = 6.28, from = 0 } = {}) { const g = new THREE.Group(), r = rng(seed); for (let i = 0; i < n; i++) { const c = new THREE.Group(), a = from + r() * arc; c.position.set(Math.sin(a) * r0, y0 + r() * 34, -Math.cos(a) * r0); for (let j = 0; j < 6; j++) { const s = 4 + r() * 5; const q = mesh(jitter(new THREE.IcosahedronGeometry(s, 1), s * .25, i * 7 + j), mat(col, { emissive: col, emissiveIntensity: .25 }), (j - 2.5) * 5, (r() - .3) * 4, (r() - .5) * 6, c); q.scale.y = .6; q.castShadow = q.receiveShadow = false; } c.lookAt(0, c.position.y, 0); g.add(c); } g.drift = t => { g.rotation.y = t * .004; }; return g; }
export function mountains({ r0 = 90, n = 22, h = 22, col = '#8a6fa8', seed = 4 } = {}) { const g = new THREE.Group(), r = rng(seed); for (let i = 0; i < n; i++) { const a = i / n * 6.283, k = h * (.55 + r() * .7); const m = mesh(jitter(new THREE.ConeGeometry(k * 1.05, k, 6, 3), k * .14, i + seed), C(col).offsetHSL(0, 0, (r() - .5) * .05), Math.sin(a) * r0, k / 2 - 2, -Math.cos(a) * r0, g); m.castShadow = false; } bake(g, .1); const o = g.children[0]; o.material = new THREE.MeshBasicMaterial({ vertexColors: true, color: '#b8b0c8' }); o.castShadow = o.receiveShadow = false; return g; }
export function motes(n, boxSize, { col = '#ffe2a8', k = 3, size = .02, seed = 3, rise = .15, sway = .4 } = {}) { const o = new THREE.InstancedMesh(new THREE.OctahedronGeometry(size, 0), glow(col, k), n), r = rng(seed), d = [...Array(n)].map(() => [r(), r(), r(), r()]), M = new THREE.Matrix4(); o.frustumCulled = false; o.tick = t => { d.forEach(([a, b, c, e], i) => { const y = ((b + t * rise * (.4 + e) / boxSize[1]) % 1 + 1) % 1, s = (.5 + e) * Math.sin(Math.PI * y) * (.65 + .35 * Math.sin(t * 3 + e * 40)); M.makeScale(s, s, s).setPosition((a - .5) * boxSize[0] + wob(t * .6, e * 30) * sway, y * boxSize[1], (c - .5) * boxSize[2] + wob(t * .5, e * 70) * sway); o.setMatrixAt(i, M); }); o.instanceMatrix.needsUpdate = true; }; o.tick(0); return o; }
export function leaves(n, b, cols = ['#ff8a3c', '#ffb347', '#d9503c'], seed = 8) { const g = new THREE.CircleGeometry(.05, 4), o = new THREE.InstancedMesh(g, mat('#fff', { side: THREE.DoubleSide }), n), r = rng(seed), d = [...Array(n)].map(() => [r(), r(), r(), r()]), M = new THREE.Matrix4(), q = new THREE.Quaternion(); d.forEach((e, i) => o.setColorAt(i, C(cols[i % cols.length]))); o.frustumCulled = false; o.castShadow = true; o.tick = t => { d.forEach(([a, h, c, e], i) => { const y = 1 - (h + t * (.12 + e * .1)) % 1; q.setFromEuler(new THREE.Euler(t * 2 + e * 9, t * 1.4 + a * 9, t * 1.1)); M.compose(V(((a + t * .06 + Math.sin(t * 1.5 + e * 9) * .02) % 1 - .5) * b[0], y * b[1], (c - .5) * b[2]), q, V(1, 1, 1)); o.setMatrixAt(i, M); }); o.instanceMatrix.needsUpdate = true; }; o.tick(0); return o; }
export function beam(w, h, len, col, k = .25) { const m = new THREE.Mesh(new THREE.CylinderGeometry(w, h, len, 4, 1, true), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { c: { value: C(col) }, k: { value: k } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform vec3 c;uniform float k;varying vec2 u;void main(){gl_FragColor=vec4(c*k*pow(u.y,1.3),1.);}' })); return m; }
export function sunLight(scene, dir, col, k, { area = 12, target = V(0, 0, 0), res = 2048 } = {}) { const l = new THREE.DirectionalLight(col, k); l.position.copy(target).addScaledVector(dir.clone().normalize(), 40); l.target.position.copy(target); l.castShadow = true; const s = l.shadow; s.mapSize.set(res, res); Object.assign(s.camera, { left: -area, right: area, top: area, bottom: -area, near: 1, far: 90 }); s.bias = -.0006; s.normalBias = .035; s.radius = 2.5; scene.add(l, l.target); return l; }
export const rimLight = (scene, dir, col, k) => { const l = new THREE.DirectionalLight(col, k); l.position.copy(dir); scene.add(l, l.target); return l; };
export const ambient = (scene, top, bottom, k) => { const l = new THREE.HemisphereLight(top, bottom, k); scene.add(l); return l; };

// ---------- renderer and post-processing: AO, fog with light scattering, depth of field, god rays, bloom, grading ----------
const VS = 'varying vec2 uv_;void main(){uv_=uv;gl_Position=vec4(position.xy,0.,1.);}';
export class Studio {
  constructor(canvas, W = 1080, H = 1920) {
    this.W = W; this.H = H; const r = this.r = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); r.setPixelRatio(1); r.setSize(W, H, false); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.autoClear = true;
    const hf = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }, R = (k, o = {}) => new THREE.WebGLRenderTarget(Math.ceil(W / k), Math.ceil(H / k), { ...hf, ...o });
    this.main = R(1, { depthBuffer: true, stencilBuffer: true, samples: 4 }); this.main.depthTexture = new THREE.DepthTexture(W, H, THREE.UnsignedInt248Type); this.main.depthTexture.format = THREE.DepthStencilFormat;
    this.ao = R(2); this.ao2 = R(2); this.a = R(1); this.b = R(1); this.ray = R(4); this.ray2 = R(4); this.dn = [2, 4, 8, 16, 32].map(k => R(k)); this.up = [2, 4, 8, 16].map(k => R(k));
    this.q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.q.frustumCulled = false; this.qs = new THREE.Scene(); this.qs.add(this.q); this.qc = new THREE.Camera();
    const M = (fs, u) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: 'varying vec2 uv_;' + fs, uniforms: Object.fromEntries(Object.entries(u).map(([k, v]) => [k, { value: v }])), depthTest: false, depthWrite: false });
    const pos = 'uniform sampler2D tD;uniform mat4 iP;vec3 P(vec2 u){float d=texture2D(tD,u).x;vec4 p=iP*vec4(u*2.-1.,d*2.-1.,1.);return p.xyz/p.w;}float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}';
    const iP = new THREE.Matrix4(), px = new THREE.Vector2(1 / W, 1 / H);
    this.m = {
      ao: M(pos + `uniform vec2 px;uniform float rad,asp,f;void main(){vec2 U=uv_+px*.5;if(texture2D(tD,U).x>.99999){gl_FragColor=vec4(1.);return;}vec3 p=P(U);vec3 r=P(U+vec2(px.x,0.)),l=P(U-vec2(px.x,0.)),t=P(U+vec2(0.,px.y)),b=P(U-vec2(0.,px.y));vec3 dx=abs(r.z-p.z)<abs(l.z-p.z)?r-p:p-l,dy=abs(t.z-p.z)<abs(b.z-p.z)?t-p:p-b;vec3 n=cross(dx,dy);n=n/max(length(n),1e-12);float o=0.,a0=(mod(floor(gl_FragCoord.x),4.)*4.+mod(floor(gl_FragCoord.y)*1.+floor(gl_FragCoord.x)*2.,4.)+.5)/16.*6.283;float sr=clamp(rad*f/-p.z,.004,.11);for(int i=0;i<14;i++){float k=(float(i)+.5)/14.,an=a0+float(i)*2.39996;vec2 q=vec2(cos(an)/asp,sin(an))*sr*sqrt(k);vec3 v=P((floor((U+q)/px)+.5)*px)-p;float d=length(v);o+=max(0.,dot(n,v)/(d+1e-4)-.12)*smoothstep(rad*2.2,rad*.3,d);}float q=1.-o/14.*2.1;gl_FragColor=vec4(q>=0.&&q<=1.?q:(q<0.?0.:1.));}`, { tD: null, iP, px, rad: .45, asp: W / H, f: 1 }),
      blur: M('uniform sampler2D t,tD;uniform vec2 d;uniform float nf;float L(vec2 u){return 1./(1.0001-texture2D(tD,u).x);}void main(){vec2 h=vec2(.5/1080.,.5/1920.);float z=L(uv_+h),w=1e-3,s=texture2D(t,uv_).r*w;for(int i=-4;i<4;i++){vec2 u=uv_+d*(float(i)+.5);float k=exp(-abs(L(u+h)-z)/z*18.);s+=texture2D(t,u).r*k;w+=k;}gl_FragColor=vec4(s/w);}', { t: null, tD: null, d: new THREE.Vector2(), nf: 1 }),
      fog: M(pos + `uniform sampler2D t,tA;uniform mat4 cw;uniform vec3 cp,fc,fs,sun;uniform float fd,fh,aoK,sk;uniform vec3 aoC;bool bad(vec3 c){return !(c.r>=0.&&c.g>=0.&&c.b>=0.&&c.r<1e4&&c.g<1e4&&c.b<1e4);}void main(){vec3 c=texture2D(t,uv_).rgb;for(int i=1;i<5;i++)if(bad(c))c=texture2D(t,uv_+vec2(0.,-3.*float(i)/1920.)).rgb;if(bad(c))c=vec3(0.);float d=texture2D(tD,uv_).x;vec3 p=P(uv_);vec3 w=(cw*vec4(p,1.)).xyz;vec3 v=normalize(w-cp);bool s=d>.99999;if(!s){c*=mix(aoC,vec3(1.),mix(1.,texture2D(tA,uv_).r,aoK));float D=length(w-cp);float h=mix(1.,exp(-max(0.,.5*(w.y+cp.y))*fh),step(.0001,fh));float a=1.-exp(-pow(D*fd,1.35)*h);c=min(c,vec3(7.));vec3 g=mix(fc,fs,pow(max(dot(v,sun),0.),6.));c=mix(c,g,clamp(a,0.,1.));}else{float a=exp(-max(0.,v.y)*9.)*sk;c=mix(c,mix(fc,fs,pow(max(dot(v,sun),0.),6.)),a);}if(bad(c))c=texture2D(t,uv_).rgb;gl_FragColor=vec4(min(c,vec3(40.)),1.);}`, { t: null, tA: null, tD: null, iP, cw: new THREE.Matrix4(), cp: V(0, 0, 0), fc: C('#caa'), fs: C('#fca'), sun: V(0, 0, 1), fd: .02, fh: .1, aoK: 1, sk: .5, aoC: C('#1b1038') }),
      dof: M(pos + `uniform sampler2D t;uniform float fo,ap,asp;uniform vec2 px;float coc(vec2 u){float z=-P(u).z;return clamp(abs(1./fo-1./min(z,200.))*ap,0.,.016);}void main(){float c0=coc(uv_);float z0=-P(uv_).z;vec3 s=texture2D(t,uv_).rgb;float w=1.;float a0=ign(gl_FragCoord.xy)*6.283;for(int i=0;i<36;i++){float k=sqrt((float(i)+.5)/36.),an=a0*.35+float(i)*2.39996;float R=.016*k;vec2 u=uv_+vec2(cos(an),sin(an)*asp)*R;float c=coc(u);float z=-P(u).z;if(z>z0)c=min(c,c0);float g=smoothstep(R-.0015,R+.0005,c);vec3 q=min(texture2D(t,u).rgb,vec3(9.));s+=q*g;w+=g;}gl_FragColor=vec4(s/w,1.);}`, { t: null, tD: null, iP, fo: 5, ap: .0, asp: W / H, px }),
      dn: M('uniform sampler2D t;uniform vec2 d;uniform float th;void main(){vec3 s=vec3(0.);for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){vec3 q=min(texture2D(t,uv_+vec2(x,y)*d).rgb,vec3(8.));float k=(x==0?2.:1.)*(y==0?2.:1.);s+=q*k;}s/=16.;float l=max(s.r,max(s.g,s.b));if(th>0.)s*=smoothstep(th,th*2.2,l);gl_FragColor=vec4(s,1.);}', { t: null, d: new THREE.Vector2(), th: 0 }),
      up: M('uniform sampler2D t,l;uniform vec2 d;void main(){vec3 s=vec3(0.);for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)s+=texture2D(l,uv_+vec2(x,y)*d).rgb*(x==0?2.:1.)*(y==0?2.:1.);gl_FragColor=vec4(texture2D(t,uv_).rgb*.8+s/16.,1.);}', { t: null, l: null, d: new THREE.Vector2() }),
      mask: M('uniform sampler2D t,tD;void main(){float d=texture2D(tD,uv_).x;vec3 c=min(texture2D(t,uv_).rgb,vec3(5.));gl_FragColor=vec4(d>.99999?c*smoothstep(.5,1.5,max(c.r,max(c.g,c.b))):vec3(0.),1.);}', { t: null, tD: null }),
      ray: M('uniform sampler2D t;uniform vec2 s;float ign(vec2 p){return fract(52.98*fract(dot(p,vec2(.0671,.00584))));}void main(){vec2 d=(s-uv_)/40.*.9,u=uv_+d*ign(gl_FragCoord.xy);vec3 c=vec3(0.);float k=1.;for(int i=0;i<40;i++){c+=texture2D(t,u).rgb*k;u+=d;k*=.965;}gl_FragColor=vec4(c/40.,1.);}', { t: null, s: new THREE.Vector2() }),
      fin: M(`uniform sampler2D t,b,r;uniform float bk,rk,ex,sat,con,vig,gr,time,fade,ca,flash;uniform vec3 tint,lift,rc;float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}vec3 aces(vec3 x){const mat3 a=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777),b=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);x=a*x;x=(x*(x+.0245786)-.000090537)/(x*(.983729*x+.432951)+.238081);return clamp(b*x,0.,1.);}
      void main(){vec2 q=uv_-.5;vec2 o=q*dot(q,q)*ca;vec3 c=vec3(texture2D(t,uv_+o).r,texture2D(t,uv_).g,texture2D(t,uv_-o).b);c+=texture2D(b,uv_).rgb*bk+texture2D(r,uv_).rgb*rk*rc;c*=ex*tint;c*=1.-vig*smoothstep(.25,.85,length(q*vec2(.85,1.)));c=aces(c);float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,sat);c=c+lift*(1.-l)*.5;c=mix(vec3(.5),c,con);c=mix(c,vec3(1.,.96,.9),flash);c*=fade;c=pow(max(c,0.),vec3(1./2.2));c+=(h(gl_FragCoord.xy+fract(time)*91.)-.5)*gr;gl_FragColor=vec4(c,1.);}`, { t: null, b: null, r: null, bk: .12, rk: .5, ex: 1, sat: 1.08, con: 1.04, vig: .4, gr: .03, time: 0, fade: 1, ca: .012, flash: 0, tint: C('#ffffff'), lift: C('#000000'), rc: C('#ffffff') }),
    };
  }
  pass(m, u, to) { this.q.material = m; for (const k in u) { const v = m.uniforms[k]; if (v.value && v.value.isColor) v.value.set(u[k]); else if (v.value && v.value.copy && !u[k].isTexture) v.value.copy(u[k]); else v.value = u[k]; } this.r.setRenderTarget(to); this.r.render(this.qs, this.qc); }
  render(scene, cam, k = {}, time = 0) { // k: look of the shot
    const L = { fog: '#d9a08a', fogSun: '#ffc890', sun: V(0, .2, -1), fogD: .02, fogH: .06, skyFog: .5, aoK: 1, focus: 5, blur: 0, bloom: .16, bloomTh: 1, rays: 0, rayPos: null, rayCol: '#ffd9a0', ex: 1, sat: 1.08, con: 1.04, vig: .4, grain: .028, fade: 1, flash: 0, ca: .012, tint: '#ffffff', lift: '#000000', ...k }, r = this.r, m = this.m, D = this.main.depthTexture, W = this.W, H = this.H;
    cam.aspect = W / H; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); m.ao.uniforms.iP.value = m.fog.uniforms.iP.value = m.dof.uniforms.iP.value = cam.projectionMatrixInverse;
    r.setRenderTarget(this.main); r.clear(); r.render(scene, cam); const px = (n) => new THREE.Vector2(n / W, n / H);
    this.pass(m.ao, { tD: D, f: .5 / Math.tan(cam.fov * Math.PI / 360) }, this.ao); this.pass(m.blur, { t: this.ao.texture, tD: D, d: new THREE.Vector2(2 / W, 0) }, this.ao2); this.pass(m.blur, { t: this.ao2.texture, d: new THREE.Vector2(0, 2 / H) }, this.ao);
    const sd = L.sun.clone().normalize(); this.pass(m.fog, { t: this.main.texture, tA: this.ao.texture, tD: D, cw: cam.matrixWorld, cp: cam.position, fc: L.fog, fs: L.fogSun, sun: sd, fd: L.fogD, fh: L.fogH, aoK: L.aoK, sk: L.skyFog }, this.a);
    let cur = this.a; if (L.blur > 0) { this.pass(m.dof, { t: cur.texture, tD: D, fo: L.focus, ap: L.blur * .05 }, this.b); cur = this.b; }
    let src = cur.texture, s = 1; this.dn.forEach((d, i) => { this.pass(m.dn, { t: src, d: px(s), th: i ? 0 : L.bloomTh }, d); src = d.texture; s *= 2; }); for (let i = 3; i >= 0; i--) { this.pass(m.up, { t: this.dn[i].texture, l: src, d: px(2 ** (i + 2)) }, this.up[i]); src = this.up[i].texture; }
    let rk = L.rays; if (rk > 0) { const p = (L.rayPos || cam.position.clone().addScaledVector(sd, 200)).clone().project(cam), vis = p.z < 1 ? clamp(1.6 - Math.max(Math.abs(p.x), Math.abs(p.y)) * .8) : 0; rk *= vis; if (rk > 0) { this.pass(m.mask, { t: this.main.texture, tD: D }, this.ray); this.pass(m.ray, { t: this.ray.texture, s: new THREE.Vector2(p.x * .5 + .5, p.y * .5 + .5) }, this.ray2); } }
    this.pass(m.fin, { t: cur.texture, b: src, r: this.ray2.texture, bk: L.bloom, rk, rc: L.rayCol, ex: L.ex, sat: L.sat, con: L.con, vig: L.vig, gr: L.grain, time, fade: L.fade, flash: L.flash, ca: L.ca, tint: L.tint, lift: L.lift }, null);
  }
}
export const camera = (fov = 38) => new THREE.PerspectiveCamera(fov, 9 / 16, .2, 700);
export function shot(cam, t, from, to, k, { hand = .02, roll = 0, fov } = {}) { // from/to: [posVec, targetVec]; handheld motion added
  const e = ease(k), p = from[0].clone().lerp(to[0], e), q = from[1].clone().lerp(to[1], e); p.add(V(wob(t * .7, 1) * hand, wob(t * .8, 4) * hand, 0)); q.add(V(wob(t * .6, 7) * hand, wob(t * .75, 9) * hand, 0)); cam.position.copy(p); cam.lookAt(q); if (roll) cam.rotateZ(roll); if (fov) cam.fov = fov; }
export function holdLantern(person, lan, scene) { person.updateMatrixWorld(true); const p = person.fR.localToWorld(V(0, -person.fR.userData.L - .28, .02)); lan.position.copy(scene ? scene.worldToLocal(p) : p); lan.rotation.y = person.rotation.y; }

// ---------- episode 27: a talking moon and her bath ----------
pose.phone = t => ({ aL: .62, aR: .62, zL: -.12, zR: -.12, eL: 1.45, eR: 1.45, wL: -.3, wR: -.3, hx: .42, lean: .12 });
pose.carry = t => ({ aL: .72, aR: .72, zL: .12, zR: .12, eL: .75, eR: .75, wL: -.18, wR: -.18 });
pose.cheer = (t, s = 0) => ({ zL: 2.45 + Math.sin(t * 8 + s) * .25, zR: 2.45 - Math.sin(t * 8 + s) * .25, eL: .35, eR: .35, y: Math.abs(Math.sin(t * 6 + s)) * .06, hx: -.25 });

export class Moon extends THREE.Group { // same face rig as Person, radius r
  constructor(r = .42, seed = 3) {
    super(); this.o = { seed }; this.r = r; const k = this.core = new THREE.Group(); this.add(k); k.scale.setScalar(r / .34);
    this.skin = mat('#ffedbc', { emissive: '#ffcf6e', emissiveIntensity: .42 }); this.pit = mat('#e6c98e', { emissive: '#e0a850', emissiveIntensity: .34 });
    const g = new THREE.IcosahedronGeometry(1, 3); g.scale(HX, HY, HZ); mesh(g, this.skin, 0, 0, 0, k).castShadow = false;
    for (const [x, y, z, s] of [[-.21, .22, 1, .055], [.24, .18, 1, .038], [.28, -.15, 1, .032], [-.27, -.13, 1, .045], [.07, .28, 1, .032], [.1, .05, -1, .09], [-.15, -.1, -1, .06], [-.1, .2, -1, .07]]) { const q = surf(x, y); q.z *= z; const c = ico(s, 1, this.pit, q.x, q.y, q.z, k); c.lookAt(q.clone().multiplyScalar(2)); c.scale.z = .22; c.castShadow = false; }
    this.face = null; this.buildFace(k, '#f6d59a', '#b0793a'); k.traverse(o => { o.castShadow = false; });
    this.lamp = new THREE.PointLight('#ffd58a', 3, 7, 1.5); this.add(this.lamp);
  }
  shine(k, light = 3) { const dull = C('#8f93ad'), a = clamp(k); this.skin.color.copy(dull).lerp(C('#ffedbc'), a); this.pit.color.copy(C('#6f7290')).lerp(C('#e6c98e'), a); this.skin.emissive.set('#ffcf6e'); this.pit.emissive.set('#e0a850'); this.skin.emissiveIntensity = .03 + .39 * k; this.pit.emissiveIntensity = .02 + .32 * k; this.lamp.intensity = light * k; return this; }
}
Moon.prototype.buildFace = Person.prototype.buildFace; Moon.prototype.setFace = Person.prototype.setFace;

const rrect = (w, d, r, path = new THREE.Shape()) => { const x = w / 2, y = d / 2; path.moveTo(-x + r, -y); path.lineTo(x - r, -y); path.quadraticCurveTo(x, -y, x, -y + r); path.lineTo(x, y - r); path.quadraticCurveTo(x, y, x - r, y); path.lineTo(-x + r, y); path.quadraticCurveTo(-x, y, -x, y - r); path.lineTo(-x, -y + r); path.quadraticCurveTo(-x, -y, -x + r, -y); return path; };
function ring(w, d, r, t, h, m, y, p) { const s = rrect(w, d, r); s.holes.push(rrect(w - t * 2, d - t * 2, Math.max(.04, r - t), new THREE.Path())); const g = new THREE.ExtrudeGeometry(s, { depth: h, bevelEnabled: false, curveSegments: 6 }); g.rotateX(-Math.PI / 2); return mesh(g, m, 0, y, 0, p); }
export function bathtub({ w = 1.7, d = 1.0 } = {}) { // water level .5; tick(t) moves foam and duck
  const g = new THREE.Group(), white = mat('#f7f1e8', { roughness: .35 }), r = rng(31);
  ring(w, d, .34, .09, .5, white, .13, g); ring(w + .1, d + .1, .38, .17, .06, mat('#ffffff', { roughness: .25 }), .62, g); box(w - .16, .05, d - .16, white, 0, .16, 0, g);
  for (const x of [-1, 1]) for (const z of [-1, 1]) ico(.09, 1, mat('#d9a441', { roughness: .35, metalness: .5 }), x * (w / 2 - .2), .08, z * (d / 2 - .16), g);
  const wg = new THREE.ShapeGeometry(rrect(w - .17, d - .17, .26), 6); wg.rotateX(-Math.PI / 2); const water = mesh(wg, mat('#69c7d8', { roughness: .12, transparent: true, opacity: .82, emissive: '#1d6b7c', emissiveIntensity: .25 }), 0, .53, 0, g); water.castShadow = false;
  const foam = mat('#ffffff', { roughness: .5, emissive: '#a9cfe0', emissiveIntensity: .18 }), F = [];
  for (let i = 0; i < 64; i++) { const a = r() * 6.283, x = Math.cos(a) * (w / 2 - .17) * (.82 + r() * .18), z = Math.sin(a) * (d / 2 - .16) * (.8 + r() * .2); const s = .03 + r() * .055; const q = ico(s, 1, foam, x, .545 + r() * .03, z, g); q.castShadow = false; F.push([q, q.position.y, r() * 6]); }
  const duck = new THREE.Group(), ym = mat('#ffd23f', { roughness: .4 }); const bd = ico(.11, 1, ym, 0, 0, 0, duck); bd.scale.set(1, .75, 1.25); ico(.072, 1, ym, 0, .12, .07, duck); const bk = mesh(new THREE.ConeGeometry(.032, .07, 6), '#ff8a3c', 0, .11, .155, duck); bk.rotation.x = Math.PI / 2; for (const s of [-1, 1]) ico(.012, 1, '#1d1420', s * .035, .14, .128, duck); duck.position.set(w / 2 - .28, .6, .14); duck.rotation.y = -.5; g.add(duck);
  const tap = mat('#cfd6dd', { roughness: .25, metalness: .7 }); const tg = g.tap = new THREE.Group(); g.add(tg); cyl(.035, .045, .42, 8, tap, -w / 2 - .02, .86, -.1, tg); const sp = cyl(.03, .03, .2, 8, tap, -w / 2 + .07, 1.06, -.1, tg); sp.rotation.z = Math.PI / 2; ico(.055, 1, tap, -w / 2 - .02, 1.1, -.1, tg);
  g.duck = duck; g.tick = t => { F.forEach(([q, y, p]) => { q.position.y = y + Math.sin(t * 2.6 + p) * .012; }); duck.position.y = .59 + Math.sin(t * 3.1) * .022; duck.rotation.z = Math.sin(t * 2.3) * .12; }; g.tick(0); return g;
}
export function splash(n = 60, { col = '#bfefff', size = .024, radius = .42, up = 2.2, out = .9, seed = 17 } = {}) { // tick(t, t0): one burst starting at t0
  const o = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(size, 0), mat(col, { emissive: col, emissiveIntensity: .45, roughness: .15 }), n), r = rng(seed), d = [...Array(n)].map(() => [r(), r(), r(), r()]), M = new THREE.Matrix4(); o.frustumCulled = false;
  o.tick = (t, t0 = 0) => { d.forEach(([a, b, c, e], i) => { const u = t - t0 - e * .12, an = a * 6.283, v = out * (.35 + b); const y = up * (.45 + c * .75) * u - 4.2 * u * u; const s = u > 0 && y > -.25 ? (.5 + e) : 0; M.makeScale(s, s * 1.4, s).setPosition(Math.cos(an) * (radius + v * Math.max(0, u)), y, Math.sin(an) * (radius * .6 + v * .5 * Math.max(0, u))); o.setMatrixAt(i, M); }); o.instanceMatrix.needsUpdate = true; };
  o.tick(-9); return o;
}
export function drips(n = 14, r0 = .42, seed = 23) { // water falling off a ball of radius r0 centred at the origin
  const o = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(.018, 0), mat('#c8f1ff', { emissive: '#7fd4ff', emissiveIntensity: .5 }), n), r = rng(seed), d = [...Array(n)].map(() => [r(), r(), r()]), M = new THREE.Matrix4(); o.frustumCulled = false;
  o.tick = t => { d.forEach(([a, b, c], i) => { const u = (t * (.8 + b * .5) + c) % 1, side = i % 2 ? 1 : -1, x = side * r0 * (.55 + a * .45), y = r0 * .1 - u * u * .75, s = Math.sin(Math.PI * Math.min(1, u * 1.4)); M.makeScale(s, s * 1.8, s).setPosition(x, y, Math.sqrt(Math.max(0, r0 * r0 - x * x)) * .75); o.setMatrixAt(i, M); }); o.instanceMatrix.needsUpdate = true; };
  o.tick(0); return o;
}
export function basin(r = .36) { const g = new THREE.Group(), m = mat('#e8604c', { roughness: .4, side: THREE.DoubleSide }); mesh(new THREE.CylinderGeometry(r, r * .76, r * .55, 14, 1, true), m, 0, 0, 0, g); mesh(new THREE.TorusGeometry(r, r * .07, 6, 16), m, 0, r * .275, 0, g).rotation.x = Math.PI / 2; cyl(r * .76, r * .76, .02, 14, m, 0, -r * .27, 0, g); const w = cyl(r * .9, r * .84, .02, 14, mat('#69c7d8', { emissive: '#1d6b7c', emissiveIntensity: .3 }), 0, r * .15, 0, g); w.castShadow = false; return g; }
export function phone() { const g = new THREE.Group(); box(.11, .19, .018, '#241d33', 0, 0, 0, g); const s = box(.095, .17, .006, glow('#9fd8ff', 1.5), 0, 0, -.012, g); s.castShadow = false; return g; }
export function skyRing(r = 3, col = '#c9d6ff') { const g = new THREE.Group(), m = new THREE.MeshBasicMaterial({ color: C(col).multiplyScalar(1.25), fog: false }); for (let i = 0; i < 22; i++) { const a = i / 22 * 6.283, q = new THREE.Mesh(new THREE.BoxGeometry(r * .15, r * .035, r * .02), m); q.position.set(Math.cos(a) * r, Math.sin(a) * r, 0); q.rotation.z = a + Math.PI / 2; g.add(q); } return g; }

// ---------- episode 28: a runaway sofa ----------
export class Sofa extends THREE.Group { // front faces +z, seat top y≈.84; riders go into .body
  constructor({ col = '#e8743a', seed = 11 } = {}) {
    super(); this.o = { seed }; const stand = new THREE.Group(); stand.position.y = .17; this.add(stand); const b = this.body = new THREE.Group(); stand.add(b); // body.position.y stays 0 at rest
    const m = mat(col, { roughness: .95 }), d = mat(C(col).multiplyScalar(.72), { roughness: .95 }), l = mat(C(col).lerp(C('#ffd9a0'), .28), { roughness: .95 }), wood = mat('#c98d5a'), toe = mat('#f2c27a');
    box(2.0, .44, .92, m, 0, .48, 0, b);
    this.cush = [-1, 1].map(s => box(.9, .15, .7, l, s * .46, .77, .1, b));
    const back = box(2.0, .72, .24, d, 0, 1.02, -.36, b); back.rotation.x = -.08;
    for (const s of [-1, 1]) { const c = box(.88, .5, .16, m, s * .46, 1.1, -.22, b); c.rotation.x = -.14; }
    for (const s of [-1, 1]) { box(.22, .62, .94, d, s * 1.07, .62, 0, b); const r = cyl(.15, .15, .98, 9, m, s * 1.09, .95, 0, b); r.rotation.x = Math.PI / 2; ico(.085, 1, l, s * 1.09, .95, .5, b); }
    const patch = box(.24, .22, .02, '#4fb8a8', -.7, .42, .465, b); patch.rotation.z = .2;
    this.legs = [[-.85, .3], [.85, .3], [-.85, -.3], [.85, -.3]].map(([x, z]) => { const g = new THREE.Group(); g.position.set(x, .49, z); this.add(g); cyl(.1, .065, .44, 7, wood, 0, -.22, 0, g); ico(.13, 1, toe, 0, -.43, .05, g).scale.set(1.05, .6, 1.45); return g; });
    const hd = this.head = new THREE.Group(); hd.position.set(.37, .52, .39); hd.scale.set(1.55, 1.55, .4); b.add(hd);
    this.face = null; this.buildFace(hd, col, '#4a2418'); hd.children.forEach(o => { if (Math.abs(o.position.z - HZ - .012) < 1e-4) o.visible = false; }); hd.traverse(o => { o.castShadow = false; });
  }
  gait(t, k = 1, f = 8.6) { // k: 0 standing .. 1 gallop
    const p = t * f; this.legs.forEach((g, i) => { const ph = i < 2 ? 0 : Math.PI * .8; g.rotation.x = Math.sin(p + ph + (i % 2) * .7) * 1.0 * k; g.position.y = .49 + Math.max(0, Math.cos(p + ph + (i % 2) * .7)) * .1 * k; });
    this.body.position.y = Math.abs(Math.sin(p)) * .1 * k; this.body.rotation.x = Math.sin(p + .6) * .055 * k; this.body.rotation.z = Math.sin(p * .5) * .03 * k; return this; }
}
Sofa.prototype.buildFace = Person.prototype.buildFace; Sofa.prototype.setFace = Person.prototype.setFace;

export function rain(n, size, { col = '#bfe0ff', speed = 7, seed = 41 } = {}) { // falling streaks in a box [w, h, d] standing on y=0
  const o = new THREE.InstancedMesh(new THREE.BoxGeometry(.006, .17, .006), new THREE.MeshBasicMaterial({ color: C(col).multiplyScalar(.95), transparent: true, opacity: .42, depthWrite: false }), n), r = rng(seed), d = [...Array(n)].map(() => [r(), r(), r(), r()]), M = new THREE.Matrix4(); o.frustumCulled = false;
  o.tick = t => { d.forEach(([a, b, c, e], i) => { const y = (((b - t * speed * (.8 + e * .4) / size[1]) % 1) + 1) % 1; M.makeTranslation((a - .5) * size[0], y * size[1], (c - .5) * size[2]); o.setMatrixAt(i, M); }); o.instanceMatrix.needsUpdate = true; };
  o.tick(0); return o;
}
export function mug(col = '#f4f0e6') { const g = new THREE.Group(); cyl(.085, .075, .16, 10, col, 0, 0, 0, g); cyl(.072, .072, .012, 10, '#5a3424', 0, .08, 0, g); mesh(new THREE.TorusGeometry(.05, .014, 5, 10), mat(col), .095, 0, 0, g); return g; }

// ---------- episode 29: red eyes, a talking fridge, a cat with bills ----------
export function redEyes(p) { // big eyes with whites, veins and heavy lids. Use p.stone(face, t, { lid: 0 open .. 1 shut, red: 0..1 }) instead of setFace
  const lidM = mat(C(p.o.skin || '#f2b48c').multiplyScalar(.94), { emissive: C(p.o.skin || '#f2b48c'), emissiveIntensity: .1 }), W = C('#fffaf2'), R = C('#ffb9ae'), parts = [];
  for (const { g, s } of p.face.eyes) {
    const pu = new THREE.Group(); [...g.children].forEach(o => pu.add(o)); pu.scale.set(.86, .74, 1); pu.position.z = .008; g.add(pu);
    const wm = new THREE.MeshStandardMaterial({ color: W, roughness: .3, emissive: '#ffd8d0', emissiveIntensity: .22 }), w = mesh(new THREE.SphereGeometry(1, 20, 14), wm, 0, 0, 0, g); w.scale.set(.096, .1, .02); w.castShadow = false;
    const vm = new THREE.MeshBasicMaterial({ color: '#c8102a' }), vs = new THREE.Group(); g.add(vs);
    for (let i = 0; i < 13; i++) { const a = i / 13 * 6.283 + .3, r0 = .072, v = new THREE.Mesh(new THREE.BoxGeometry(.04 + (i % 3) * .01, .0085, .003), vm); v.position.set(Math.cos(a) * r0, Math.sin(a) * r0 * 1.04, .0155); v.rotation.z = a + (i % 2 ? .35 : -.3); vs.add(v); }
    const bag = mesh(new THREE.TorusGeometry(.099, .014, 6, 24), new THREE.MeshStandardMaterial({ color: '#d8142e', roughness: .5, emissive: '#d8142e', emissiveIntensity: .35 }), 0, 0, .001, g); bag.castShadow = false;
    const lid = mesh(new THREE.SphereGeometry(1, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2), lidM, 0, 0, 0, g); lid.castShadow = false;
    const lash = mesh(new THREE.TorusGeometry(.098, .0105, 5, 14, Math.PI * .86), new THREE.MeshStandardMaterial({ color: '#2a1620', roughness: .6 }), 0, 0, .012, g); lash.rotation.z = Math.PI * 1.07; lash.scale.y = .42; lash.castShadow = false; parts.push({ g, s, pu, wm, vs, lid, bag, w, lash });
  }
  p.stone = (m, t, { lid: lid0 = .5, red = 1, pupil = 1 } = {}) => { // lid and pupil: a number or [his right eye, his left eye]
    let lid = 0; p.setFace({ ...m, lookX: 0, lookY: 0 }, 1.5 - (p.o.seed || 1) * 1.37); const bt = ((t + 1.6) % 3.3) - .1; const blk = bt < .1 && bt > -.1 ? 1 - Math.abs(bt / .1) : 0; for (const [i, { pu, wm, vs, lid: l, bag, w, lash }] of parts.entries()) { lid = lerp(Array.isArray(lid0) ? lid0[i] : lid0, .97, blk); const ps = Array.isArray(pupil) ? pupil[i] : pupil; pu.scale.set(.86 * ps, .74 * ps, 1); const shut = lid > .86; pu.visible = w.visible = !shut; lash.visible = shut; bag.visible = red > .25 && !shut; pu.position.x = clamp(m.lookX || 0, -1, 1) * .036; pu.position.y = clamp(m.lookY || 0, -1, 1) * .034 - .01; wm.color.copy(W).lerp(R, red); vs.visible = red > .25 && !shut; const y = .1 - .2 * clamp(lid, 0, .97); l.position.y = y; const lw = red > .25 ? .118 : .104; l.scale.set(lw, Math.max(.004, lw + .008 - y), red > .25 ? .046 : .036); l.visible = lid > .04; if (shut) { l.position.y = -.03; l.scale.set(lw * .98, lw + .03, .03); lash.position.y = -.02; } } return p; };
  return p;
}
export class Fridge extends THREE.Group { // front faces +z, 1.04 wide, 2.2 high; door(k) opens the lower door to the right
  constructor({ col = '#7fe0c4', seed = 5 } = {}) {
    super(); this.o = { seed }; const b = this.body = new THREE.Group(); this.add(b); const m = mat(col, { roughness: .42 }), d = mat(C(col).multiplyScalar(.7), { roughness: .5 }), ch = mat('#e9eef2', { roughness: .25, metalness: .6 }), inn = mat('#f2ffff', { emissive: '#cfeeff', emissiveIntensity: .55 });
    for (const x of [-1, 1]) { box(.07, 2.1, .8, m, x * .485, 1.15, 0, b); box(.16, .1, .16, '#3a3048', x * .36, .05, .2, b); } box(1.04, 2.1, .06, d, 0, 1.15, -.38, b); box(1.04, .07, .8, m, 0, 2.18, 0, b); box(1.04, .07, .8, m, 0, .13, 0, b); box(.94, .86, .7, m, 0, 1.75, 0, b);
    box(.88, 1.12, .02, inn, 0, .74, -.33, b); for (const x of [-1, 1]) box(.02, 1.12, .64, inn, x * .44, .74, -.02, b); for (const y of [.52, .92]) box(.88, .025, .6, mat('#bfe8f5', { roughness: .2 }), 0, y, -.03, b);
    const food = new THREE.Group(); b.add(food); cyl(.09, .1, .26, 8, '#ff6b5e', -.27, .66, 0, food); cyl(.05, .05, .07, 8, '#fff6ea', -.27, .82, 0, food); box(.17, .27, .15, '#fffaf0', .02, .67, .02, food); box(.172, .1, .152, '#5d8df0', .02, .66, .02, food); ico(.1, 1, '#ffb13c', .27, .62, .05, food); ico(.08, 1, '#8bd34a', -.28, 1.01, .05, food); const cz = mesh(new THREE.CylinderGeometry(.17, .17, .12, 3), '#ffd23f', .12, .99, .02, food); cz.rotation.y = .5; ico(.11, 1, '#5fae5a', -.2, .27, .05, food); cyl(.1, .13, .16, 9, '#c98d5a', .2, .26, .05, food);
    const up = this.up = new THREE.Group(); b.add(up); box(1.0, .88, .1, m, 0, 1.75, .41, up); box(.05, .34, .06, ch, -.42, 1.62, .49, up);
    const dr = this.dr = new THREE.Group(); dr.position.set(.5, .74, .37); b.add(dr); box(1.0, 1.1, .1, m, -.5, 0, .04, dr); box(.86, .96, .03, inn, -.5, 0, -.02, dr); box(.05, .42, .06, ch, -.92, .2, .12, dr); for (const [x, y, c] of [[-.3, .3, '#ff5d73'], [-.52, .12, '#ffd23f'], [-.24, -.05, '#5d8df0']]) box(.11, .11, .03, c, x, y, .1, dr).rotation.z = x * 2;
    const l = this.lamp = new THREE.PointLight('#d8f4ff', 0, 5, 1.4); l.position.set(-.1, .95, .5); b.add(l);
    const hd = this.head = new THREE.Group(); hd.position.set(.04, 1.8, .4); hd.scale.set(1.3, 1.3, .32); b.add(hd); this.face = null; this.buildFace(hd, col, '#25504a'); hd.children.forEach(o => { if (Math.abs(o.position.z - HZ - .012) < 1e-4) o.visible = false; }); hd.traverse(o => { o.castShadow = false; });
  }
  door(k) { this.dr.rotation.y = k * 1.9; this.lamp.intensity = 5 * clamp(k * 2); return this; }
}
Fridge.prototype.buildFace = Person.prototype.buildFace; Fridge.prototype.setFace = Person.prototype.setFace;
export class Cat extends THREE.Group { // sits facing +z, about .95 high
  constructor({ col = '#8b8fb0', seed = 8 } = {}) {
    super(); this.o = { seed }; const m = mat(col), w = mat('#fbf3ea'), dk = mat(C(col).multiplyScalar(.68)); const b = ico(.27, 2, m, 0, .27, -.03, this); b.scale.set(.95, 1.1, .85); const ch = ico(.18, 2, w, 0, .3, .1, this); ch.scale.set(.85, 1.15, .7);
    for (const s of [-1, 1]) { const f = ico(.085, 1, w, s * .15, .06, .2, this); f.scale.z = 1.5; }
    this.arms = [-1, 1].map(s => { const g = new THREE.Group(); g.position.set(s * .19, .42, .06); this.add(g); cyl(.05, .055, .22, 7, m, 0, -.11, 0, g); ico(.065, 1, w, 0, -.24, 0, g); return g; });
    const tl = this.tail = new THREE.Group(); tl.position.set(.2, .12, -.15); this.add(tl); let p = tl; this.tl = []; for (let i = 0; i < 5; i++) { const g = new THREE.Group(); if (i) g.position.y = .13; p.add(g); cyl(.045, .05, .15, 7, i % 2 ? dk : m, 0, .07, 0, g); this.tl.push(g); p = g; }
    const hd = this.head = new THREE.Group(); hd.position.set(0, .74, .04); this.add(hd); const sk = new THREE.Group(); sk.scale.setScalar(.88); hd.add(sk); const hg = new THREE.IcosahedronGeometry(1, 3); hg.scale(HX, HY * .92, HZ); mesh(hg, m, 0, 0, 0, sk);
    for (const s of [-1, 1]) { const e = mesh(new THREE.ConeGeometry(.13, .24, 4), m, s * .2, .33, -.02, sk); e.rotation.z = -s * .25; const q = mesh(new THREE.ConeGeometry(.075, .15, 4), '#ff9fb0', s * .2, .32, .045, sk); q.rotation.z = -s * .25; const mz = ico(.085, 1, w, s * .055, -.105, HZ - .035, sk); mz.scale.set(1, .75, .5); for (let i = 0; i < 3; i++) { const h = box(.2, .006, .006, '#fff6ea', s * .27, -.08 - i * .035, .26, sk); h.rotation.set(0, -s * .5, s * (.12 - i * .13)); } const st = box(.03, .1, .02, dk, s * .07, .27, .2, sk); st.rotation.x = -.6; }
    const st = box(.03, .12, .02, dk, 0, .28, .2, sk); st.rotation.x = -.6;
    this.face = null; this.buildFace(sk, '#ff8fa0', '#3a3a58'); this.face.mo.position.z = .035; this.face.to.position.z = .035; sk.children.forEach(o => { if (Math.abs(o.position.z - HZ - .012) < 1e-4) { o.position.z += .03; o.scale.setScalar(.8); } });
    for (const s of [-1, 1]) { const r = mesh(new THREE.TorusGeometry(.1, .014, 5, 14), mat('#d8543f'), s * .13, 0, .345, sk); r.rotation.y = s * .28; } box(.06, .018, .015, '#d8543f', 0, .015, .372, sk);
    const kn = box(.07, .06, .05, '#d8543f', 0, .47, .235, this); void kn; const ti = box(.085, .22, .025, '#d8543f', 0, .33, .245, this); ti.rotation.x = -.05;
  }
  wag(t) { this.tl.forEach((g, i) => { g.rotation.z = -.3 + Math.sin(t * 2.4 - i * .6) * .22 + (i === 0 ? -.5 : 0); }); return this; }
}
Cat.prototype.buildFace = Person.prototype.buildFace; Cat.prototype.setFace = Person.prototype.setFace;
export function tumbler(r = .5, h = 1.2, level = .72) { // big glass of water, bottom at y=0; g.top = water height
  const g = new THREE.Group(), gm = new THREE.MeshStandardMaterial({ color: '#dff6ff', roughness: .08, transparent: true, opacity: .2, side: THREE.DoubleSide, depthWrite: false, emissive: '#8fd0ff', emissiveIntensity: .25 });
  const w = mesh(new THREE.CylinderGeometry(r * .93, r * .8, h * level - .08, 24), new THREE.MeshStandardMaterial({ color: '#4fc0ea', roughness: .1, transparent: true, opacity: .42, depthWrite: false, emissive: '#1a78b0', emissiveIntensity: .35 }), 0, h * level / 2 + .04, 0, g); const o = mesh(new THREE.CylinderGeometry(r, r * .84, h, 24, 1, true), gm, 0, h / 2, 0, g); const rm = mesh(new THREE.TorusGeometry(r, .018, 6, 28), new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: .1, emissive: '#bfe8ff', emissiveIntensity: .5 }), 0, h, 0, g); rm.rotation.x = Math.PI / 2; const bt = cyl(r * .84, r * .8, .08, 24, new THREE.MeshStandardMaterial({ color: '#e8faff', roughness: .1, transparent: true, opacity: .55 }), 0, .04, 0, g); [w, o, rm, bt].forEach(q => { q.castShadow = false; }); w.renderOrder = 6; o.renderOrder = 7; g.top = h * level; return g;
}

// ---------- Pear9, the PearMind mascot: used on the avatar and in the PearMind spot of every episode ----------
const PEAR_LINE = [[0, .8], [.108, .78], [.2, .72], [.242, .614], [.27, .48], [.304, .332], [.36, .18], [.481, .044], [.6, -.1], [.663, -.274], [.677, -.42], [.64, -.58], [.559, -.733], [.42, -.86], [.246, -.926], [0, -.95]]; // outline from the app itself
const pearR = y => { for (let i = 1; i < PEAR_LINE.length; i++) if (y >= PEAR_LINE[i][1]) { const [x0, y0] = PEAR_LINE[i - 1], [x1, y1] = PEAR_LINE[i]; return lerp(x1, x0, clamp((y - y1) / (y0 - y1))); } return 0; };
export class Pear extends THREE.Group { // feet at y=0, height about 1 at size 1, looks at +z; stone(face, t, { lid, red, pupil }) sets the face
  constructor({ col = '#2fe35f', leaf = '#d2ff52', seed = 9, sides = 15, size = 1, eyes = 1 } = {}) {
    super(); this.o = { seed, skin: col }; this.scale.setScalar(size); const b = this.body = new THREE.Group(); b.position.y = .06; this.add(b); const k = this.core = new THREE.Group(); k.scale.setScalar(.48); k.position.y = .46; b.add(k); // k keeps the app's units
    const m = this.skin = mat(col, { roughness: .62 }), pts = PEAR_LINE.map(([x, y]) => new THREE.Vector2(x, y)).reverse(); const g = new THREE.LatheGeometry(pts, sides); jitter(g, .03, seed); g.rotateY(Math.PI / sides); mesh(g, m, 0, 0, 0, k);
    const st = this.stem = new THREE.Group(); st.position.set(0, .74, 0); k.add(st); const s1 = cyl(.045, .06, .2, 6, '#8a5530', .01, .08, 0, st); s1.rotation.z = -.12; const s2 = cyl(.05, .045, .16, 6, '#8a5530', .05, .22, 0, st); s2.rotation.z = -.45;
    const lf = this.leaf = new THREE.Group(); lf.position.set(.06, .24, 0); st.add(lf); const L = [], put = (...p) => L.push(...p), top = [[0, 0, 0], [.16, .15, .05], [.36, .2, .06], [.52, .14, .03], [.64, .02, -.02]], mid = [[0, 0, 0], [.16, .03, -.02], [.36, .05, -.03], [.52, .03, -.03], [.64, .02, -.02]], low = [[0, 0, 0], [.16, -.1, .05], [.36, -.11, .06], [.52, -.06, .03], [.64, .02, -.02]];
    for (let i = 0; i < 4; i++) for (const [e, f] of [[top, mid], [mid, low]]) put(...e[i], ...f[i], ...e[i + 1], ...e[i + 1], ...f[i], ...f[i + 1]); const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(L, 3)); lg.computeVertexNormals(); this.leafMat = mat(leaf, { side: THREE.DoubleSide, roughness: .5 }); mesh(lg, this.leafMat, 0, 0, 0, lf); lf.rotation.z = .5;
    this.feet = [-1, 1].map(s => { const f = ico(.13, 1, '#1d3a1c', s * .27, -.93, .08, k); f.scale.set(1.15, .62, 1.4); return f; });
    const F = 1.86 * eyes, FY = -.27, hd = this.head = new THREE.Group(); hd.position.set(0, FY, 0); hd.scale.set(F, F, F); k.add(hd); this.sf = (x, y, off) => { const X = x * F, R = pearR(y * F + FY); return V(x, y, Math.sqrt(Math.max(.01, R * R - X * X)) / F + off); };
    this.face = null; this.wrap(() => Person.prototype.buildFace.call(this, hd, col, '#1b5a30')); hd.children.forEach(o => { if (o.geometry?.type === 'ConeGeometry' || Math.abs(o.position.y + .055) < 1e-6) o.visible = false; }); hd.traverse(o => { o.castShadow = false; });
    this.face.cheeks.forEach(c => { c.material.color.set('#ff5f9a'); }); const f = this.face; f.teg = f.mg.clone(); f.te = new THREE.Mesh(f.teg, new THREE.MeshBasicMaterial({ color: '#fff8ea', side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -10, polygonOffsetUnits: -160 })); f.te.frustumCulled = false; hd.add(f.te);
    redEyes(this); this.stone({ smile: .8 }, 0, { lid: .1, red: 0 });
  }
  wrap(fn) { const old = SURF; SURF = this.sf; try { return fn(); } finally { SURF = old; } }
  setFace(m, t = 0, talk = 0) { this.wrap(() => Person.prototype.setFace.call(this, m, t, talk)); const f = this.face; if (!f?.te) return this; f.cheeks.forEach(c => { c.material.opacity = .15 + (m.blush || 0) * .5; }); // upper teeth follow the mouth
    const P = f.mg.attributes.position, T = f.teg.attributes.position, N = f.N, mo = Math.max(m.mouth || 0, talk); f.te.visible = mo > .2; for (let i = 0; i < N; i++) { const u = Math.min(1, Math.max(0, (Math.abs(i / (N - 1) * 2 - 1) - .86) / .14)); for (const [d, e] of [[i, .02], [i + N, lerp(.36, .02, u)]]) { const x = lerp(P.getX(i), P.getX(i + N), e), y = lerp(P.getY(i), P.getY(i + N), e), q = this.sf(x, y, .016); T.setXYZ(d, q.x, q.y, q.z); } } T.needsUpdate = true; return this; }
  hop(t, k = 1, f = 7) { const s = Math.abs(Math.sin(t * f)); this.body.position.y = .06 + s * .12 * k; this.core.scale.set(.48 * (1 + (.5 - s) * .1 * k), .48 * (1 - (.5 - s) * .12 * k), .48 * (1 + (.5 - s) * .1 * k)); this.feet.forEach((o, i) => { o.position.y = -.93 - s * .06 * k; o.rotation.x = Math.sin(t * f * 2 + i * 3) * .3 * k; }); this.leaf.rotation.z = .5 + Math.sin(t * f * 2 - .6) * .22 * k; return this; }
}

// ---------- PearMind spot: app windows, a monitor, an open window with snow ----------
export function appWindow(w = .8, h = .55, col = '#5db0ff') { const g = new THREE.Group(); box(w, h, .03, '#f4f1fb', 0, 0, 0, g); box(w, h * .17, .034, col, 0, h * .415, .002, g); for (const [i, c] of ['#ff5d73', '#ffd23f', '#7be08a'].entries()) ico(h * .035, 0, c, w * (.44 - i * .075), h * .415, .024, g).scale.z = .4; box(w * .3, h * .5, .01, col, -w * .3, -h * .1, .018, g); for (let i = 0; i < 4; i++) box(w * (.5 - (i * 7 % 3) * .09), h * .055, .01, '#a9a4c4', w * .16, h * (.12 - i * .13), .018, g); g.traverse(o => { o.castShadow = false; }); return g; }
export class WindowStorm extends THREE.Group { // n open app windows hanging in the air; close(k) shuts them one after another while k goes 0..1
  constructor({ n = 40, w = 2.6, h = 2.6, d = 1.1, seed = 5 } = {}) { super(); const r = rng(seed), cols = ['#5db0ff', '#ff8a5c', '#7b6cf0', '#29c7a0', '#ff6fa8', '#f2b52e']; this.items = [...Array(n)].map((_, i) => { const s = .42 + r() * .4, a = appWindow(s, s * .68, cols[i % 6]); a.position.set((r() - .5) * w, (r() - .5) * h, (r() - .5) * d + i * .004); a.userData = { x: a.position.x, y: a.position.y, r: (r() - .5) * .3, p: r() * 6 }; this.add(a); return a; }); }
  close(k, t = 0) { const n = this.items.length; this.items.forEach((a, i) => { const u = clamp((k * (n + 5) - (n - i)) / 5), q = a.userData, s = u <= 0 ? 1 : Math.max(0, 1 + .25 * Math.sin(u * Math.PI * .7) - u * u * 1.25); a.visible = s > .02; a.scale.setScalar(Math.max(.02, s)); a.position.y = q.y + Math.sin(t * 1.7 + q.p) * .035; a.rotation.set(Math.sin(t * 1.3 + q.p) * .07, q.r + Math.sin(t + q.p) * .08, Math.sin(t * .9 + q.p) * .05 + u * .5); }); return this; }
}
export function monitor(w = 2.3, h = 1.35, screen = '#12382b') { const g = new THREE.Group(); box(w + .12, h + .12, .1, '#1d1a2c', 0, 0, 0, g); box(w, h, .02, glow(screen, 1), 0, 0, .055, g).castShadow = false; box(.24, .5, .08, '#2a2640', 0, -h / 2 - .25, -.06, g); box(.9, .05, .42, '#2a2640', 0, -h / 2 - .5, .02, g); return g; }
export function gust(n = 90, from = V(-.75, 2.1, -1.5), to = V(.7, 1.1, 3), { spread = .9, col = '#ffffff', size = .02, speed = .55, seed = 6 } = {}) { const o = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(size, 0), glow(col, 1.25), n), r = rng(seed), d = [...Array(n)].map(() => [r(), r() - .5, r() - .5, r() - .5, r()]), M = new THREE.Matrix4(), q = V(0, 0, 0); o.frustumCulled = false; o.tick = (t, k = 1) => { d.forEach(([a, x, y, z, e], i) => { const u = (a + t * speed * (.7 + e * .6)) % 1, s = (.5 + e) * k * Math.min(1, u * 8) * Math.min(1, (1 - u) * 3.5) * (1 - u * .45); q.copy(from).lerp(to, u); q.x += x * spread * (.6 + u) + Math.sin(t * 3 + e * 20) * .05; q.y += y * spread * (.6 + u) + Math.sin(t * 4 + e * 9) * .05 - u * u * .3; q.z += z * spread * .5; M.makeScale(s, s, s).setPosition(q.x, q.y, q.z); o.setMatrixAt(i, M); }); o.instanceMatrix.needsUpdate = true; }; o.tick(0); return o; }
export function shout(n = 7, r0 = .5, col = '#fff4d0') { const g = new THREE.Group(); g.rays = [...Array(n)].map((_, i) => { const a = (i / (n - 1) - .5) * 4.4 + Math.PI / 2, p = new THREE.Group(); p.rotation.z = a; g.add(p); const m = box(.26, .05, .02, glow(col, 1.6), r0 + .2, 0, 0, p); m.castShadow = false; return m; }); g.tick = (t, k) => { g.visible = k > .04; g.rays.forEach((m, i) => { const s = clamp(k * 1.3) * (.6 + .5 * Math.abs(Math.sin(t * 23 + i * 2))); m.scale.set(Math.max(.01, s), Math.max(.01, s), 1); m.position.x = r0 + .12 + .16 * s; }); }; g.tick(0, 0); return g; }
export function sign(text, { w = 1, h = .6, ink = '#fff6e0', bg = '#7a4a2e', size = .72 } = {}) { const c = document.createElement('canvas'); c.width = 512; c.height = Math.round(512 * h / w); const x = c.getContext('2d'); x.fillStyle = bg; x.fillRect(0, 0, 512, c.height); x.fillStyle = ink; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `900 ${Math.round(c.height * size)}px Cap`; const k = Math.min(1, 470 / x.measureText(text).width); x.translate(256, c.height * .54); x.scale(k, k); x.fillText(text, 0, 0); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, roughness: .8 })); m.receiveShadow = true; return m; }

// ---------- episode 30: an angry gaming chair, a mouse that quits, sheep nobody counts ----------
const faceOn = (o, hd, skin, hair, depth = 1) => { o.face = null; Person.prototype.buildFace.call(o, hd, skin, hair); hd.children.forEach(q => { if (q.geometry?.type === 'ConeGeometry' || Math.abs(q.position.y + .055) < 1e-6) q.visible = false; }); hd.scale.z *= depth; hd.traverse(q => { q.castShadow = false; }); redEyes(o); return o; };
export class GameChair extends THREE.Group { // the sitter goes into .seat at y=-.33; the face is on the headrest, about 2.4 high
  constructor({ col = '#2be0bd', dark = '#3a3264', led = '#ff4fa0', seed = 7 } = {}) {
    super(); this.o = { seed, skin: col }; const m = mat(col, { roughness: .6 }), d = mat(dark, { roughness: .6 }), ch = mat('#8b93a8', { roughness: .3, metalness: .5 });
    for (let i = 0; i < 5; i++) { const a = i / 5 * 6.283 + .3, l = box(.09, .07, .52, d, Math.sin(a) * .26, .12, Math.cos(a) * .26, this); l.rotation.y = a; ico(.075, 1, ch, Math.sin(a) * .52, .07, Math.cos(a) * .52, this); } cyl(.05, .06, .36, 8, ch, 0, .3, 0, this);
    const s = this.seat = new THREE.Group(); s.position.y = .52; this.add(s); box(.9, .16, .84, d, 0, 0, 0, s); box(.58, .05, .8, m, 0, .09, .03, s); for (const k of [-1, 1]) { const q = box(.17, .2, .8, m, k * .4, .06, .02, s); q.rotation.z = k * -.25; }
    const b = this.back = new THREE.Group(); b.position.set(0, .06, -.36); s.add(b); box(.8, 1.36, .16, d, 0, .7, 0, b); box(.42, 1.24, .05, m, 0, .7, .09, b); for (const k of [-1, 1]) { const q = box(.17, 1.15, .2, m, k * .44, .74, .06, b); q.rotation.y = -k * .35; box(.03, 1.05, .03, glow(led, 2.2), k * .53, .74, .13, b).castShadow = false; }
    this.arms = [-1, 1].map(k => { const a = new THREE.Group(); a.position.set(k * .56, 1.02, .05); a.rotation.order = 'ZXY'; b.add(a); ico(.1, 1, d, 0, 0, 0, a); cyl(.055, .06, .42, 7, d, 0, -.21, 0, a); const f = new THREE.Group(); f.position.y = -.42; a.add(f); ico(.075, 1, d, 0, 0, 0, f); cyl(.06, .055, .3, 7, d, 0, -.15, 0, f); const h = mesh(jitter(new THREE.BoxGeometry(.2, .26, .13, 1, 2, 1), .02, 5), m, 0, -.38, 0, f); void h; a.elbow = f; return a; });
    const h = this.head = new THREE.Group(); h.position.set(0, 1.45, .02); b.add(h); for (const k of [-1, 1]) cyl(.035, .035, .34, 6, ch, k * .16, -.02, 0, h);
    const sh = rrect(1.2, .92, .3), g = new THREE.ExtrudeGeometry(sh, { depth: .2, bevelEnabled: true, bevelSize: .07, bevelThickness: .07, bevelSegments: 1, curveSegments: 3 }); g.translate(0, 0, -.1); mesh(g, m, 0, .56, 0, h); for (const k of [-1, 1]) { const q = box(.12, .5, .26, d, k * .7, .56, 0, h); q.rotation.z = -k * .06; box(.02, .34, .1, glow(led, 2.2), k * .77, .56, 0, h).castShadow = false; }
    const hd = new THREE.Group(); hd.position.set(0, .68, .045); hd.scale.set(1.7, 1.7, .42); h.add(hd); faceOn(this, hd, col, '#0c4238'); this.rest();
  }
  arm(i, fwd = 0, out = 0, elbow = 0) { const a = this.arms[i], k = i ? 1 : -1; a.rotation.set(-fwd, 0, k * out); a.elbow.rotation.x = -elbow; return this; }
  rest(t = 0) { this.arm(0, .25, .06, 1.25 + Math.sin(t * 2) * .02).arm(1, .25, .06, 1.25 - Math.sin(t * 2) * .02); return this; }
}
export class DeskMouse extends THREE.Group { // a computer mouse on four feet, about .55 high, looks at +z
  constructor({ col = '#eef0fa', seed = 5 } = {}) {
    super(); this.o = { seed, skin: col }; const b = this.body = new THREE.Group(); this.add(b); const k = new THREE.Group(); k.position.y = .3; k.scale.set(1.0, .78, 1.45); b.add(k); const m = mat(col, { roughness: .35 }); const g = new THREE.IcosahedronGeometry(1, 3); g.scale(HX, HY, HZ); mesh(g, m, 0, 0, 0, k);
    const ln = mesh(new THREE.TorusGeometry(.335, .012, 4, 14, 1.0), '#8f8aa8', 0, 0, 0, k); ln.rotation.y = -Math.PI / 2; ln.rotation.order = 'YXZ'; ln.rotation.z = .85; const wh = cyl(.06, .06, .07, 10, glow('#ff4fa0', 1.8), 0, .27, .17, k); wh.rotation.z = Math.PI / 2; wh.castShadow = false;
    faceOn(this, k, col, '#6a6488'); this.feet = [[-.2, .28], [.2, .28], [-.2, -.24], [.2, -.24]].map(([x, z]) => { const f = ico(.07, 1, '#4a4468', x, .05, z, this); f.scale.set(1, .7, 1.4); return f; });
    const c = new THREE.CatmullRomCurve3([V(0, .3, -.42), V(.05, .42, -.75), V(-.18, .2, -1.0), V(-.1, .06, -1.35), V(.2, .05, -1.55)]); mesh(new THREE.TubeGeometry(c, 18, .024, 5), '#4a4468', 0, 0, 0, b); box(.1, .07, .15, '#4a4468', .27, .05, -1.6, b).rotation.y = -1; box(.075, .035, .09, '#cfd6dd', .36, .05, -1.65, b).rotation.y = -1;
    const cape = this.cape = new THREE.Group(); b.add(cape); const cols = ['#ff7a59', '#ffd23f', '#38b8a0', '#7b6cf0', '#ff7a59', '#ffd23f']; for (let i = 0; i < 6; i++) { const r = .375 - Math.max(0, i - 3) * .012, h = mesh(jitter(new THREE.CylinderGeometry(r, r + .02, .16, 9, 1, true, -Math.PI * .56, Math.PI * 1.12), .012, i + 3), mat(cols[i], { side: THREE.DoubleSide, roughness: .95 }), 0, .29 - i * .012, .06 - i * .15, cape); h.rotation.x = Math.PI / 2; h.rotation.z = 0; h.scale.set(1.04, 1, .92); h.rotation.set(Math.PI / 2, Math.PI, 0); }
    const cap = this.cap = new THREE.Group(); cap.position.set(0, .56, -.02); cap.rotation.set(-.35, 0, .25); b.add(cap); mesh(new THREE.TorusGeometry(.17, .045, 6, 12), '#fff6ea', 0, 0, 0, cap).rotation.x = Math.PI / 2; const cn = mesh(new THREE.ConeGeometry(.17, .42, 8), '#5a7bf0', .03, .2, 0, cap); cn.rotation.z = -.2; ico(.065, 1, '#fff6ea', .1, .41, 0, cap);
  }
  step(t, k = 1, f = 11) { this.body.position.y = Math.abs(Math.sin(t * f)) * .035 * k; this.body.rotation.z = Math.sin(t * f) * .05 * k; this.feet.forEach((o, i) => { const p = t * f + (i % 3 ? Math.PI : 0); o.position.y = .05 + Math.max(0, Math.sin(p)) * .07 * k; }); return this; }
}
export class Sheep extends THREE.Group { // four: false stands like a person (about 1.6 high), true runs on four legs; looks at +z
  constructor({ wool = '#fff3e2', face = '#6a4f74', seed = 3, size = 1, four = false } = {}) {
    super(); this.o = { seed, skin: face }; this.scale.setScalar(size); const r = rng(seed), W = mat(wool, { roughness: .95 }), F = mat(face), H = mat('#3a2a40'), b = this.body = new THREE.Group(); this.add(b); b.position.y = four ? .66 : .78; this.four = four;
    const E3 = four ? [.36, .33, .5] : [.38, .46, .33], core = ico(1, 1, W, 0, 0, 0, b); core.scale.set(...E3); const n = 30; for (let i = 0; i < n; i++) { const y = 1 - (i + .5) / n * 2, q = Math.sqrt(1 - y * y), a = i * 2.39996, v = [Math.cos(a) * q, y, Math.sin(a) * q]; const c = mesh(jitter(new THREE.IcosahedronGeometry(.15 + r() * .05, 1), .03, seed + i), W, v[0] * E3[0] * .93, v[1] * E3[1] * .93, v[2] * E3[2] * .93, b); void c; }
    const hd = this.head = new THREE.Group(); hd.position.set(0, four ? .34 : .62, four ? .5 : .12); b.add(hd); const k = new THREE.Group(); k.scale.setScalar(.92); hd.add(k); const g = new THREE.IcosahedronGeometry(1, 3); g.scale(HX * .94, HY * 1.08, HZ); mesh(g, F, 0, 0, 0, k); const mz = ico(1, 2, C(face).lerp(C('#ffd9d0'), .3), 0, -.17, .12, k); mz.scale.set(.2, .13, .215);
    for (const s of [-1, 1]) { const e = ico(1, 1, F, s * .42, .06, -.02, k); e.scale.set(.16, .075, .09); e.rotation.z = -s * .35; const i2 = ico(1, 1, '#ffb0b8', s * .43, .055, .03, k); i2.scale.set(.1, .04, .06); i2.rotation.z = -s * .35; ico(.017, 0, H, s * .045, -.1, .325, k); } for (const [x, y, z, q] of [[0, .36, .04, .17], [-.17, .32, 0, .13], [.17, .32, 0, .13], [0, .3, -.17, .18], [-.09, .35, .15, .1], [.1, .35, .14, .1], [-.22, .16, -.16, .14], [.22, .16, -.16, .14]]) mesh(jitter(new THREE.IcosahedronGeometry(q, 1), .03, seed + 9), W, x, y, z, k);
    faceOn(this, k, face, '#fff0dc'); this.face.mo.position.z = this.face.to.position.z = .03; this.face.brows.forEach(q => q.m.scale.set(1.5, 1.15, 1.3));
    const limb = (x, y, z, L, p) => { const a = new THREE.Group(); a.position.set(x, y, z); p.add(a); cyl(.062, .055, L, 7, F, 0, -L / 2, 0, a); const h = cyl(.07, .08, .1, 7, H, 0, -L - .03, 0, a); void h; a.L = L; return a; };
    this.arms = four ? [] : [-1, 1].map(s => limb(s * .36, .2, .1, .42, b)); this.legs = four ? [[-.2, .3], [.2, .3], [-.2, -.3], [.2, -.3]].map(([x, z]) => limb(x, .4, z, .34, this)) : [-1, 1].map(s => limb(s * .17, .42, 0, .34, this));
  }
  arm(i, fwd = 0, out = 0) { const a = this.arms[i]; if (a) a.rotation.set(-fwd, 0, (i ? 1 : -1) * out); return this; }
  run(t, k = 1, f = 9) { this.legs.forEach((g, i) => { g.rotation.x = Math.sin(t * f + (i < 2 ? 0 : 2.4)) * .8 * k; }); this.body.rotation.x = Math.sin(t * f + .5) * .08 * k; return this; }
}
GameChair.prototype.setFace = DeskMouse.prototype.setFace = Sheep.prototype.setFace = Person.prototype.setFace;

// ---------- episode 31: a snowman who came to warm up. The head is a separate group so it can fall off ----------
export class Snowman extends THREE.Group { // feet at y=0, about 2.05 high at size 1, looks at +z; neck is where .head rests
  constructor({ snow = '#eef6ff', seed = 12, size = 1 } = {}) {
    super(); this.o = { seed, skin: snow }; this.scale.setScalar(size); const W = mat(snow, { roughness: .85, emissive: '#8fb4e8', emissiveIntensity: .1 }), coal = mat('#2a2238'), wood = mat('#8a5a38');
    const b = this.body = new THREE.Group(); this.add(b);
    mesh(jitter(new THREE.IcosahedronGeometry(.56, 2), .035, seed), W, 0, .5, 0, b); mesh(jitter(new THREE.IcosahedronGeometry(.4, 2), .03, seed + 1), W, 0, 1.18, 0, b);
    for (const y of [1.34, 1.18, 1.02]) ico(.045, 0, coal, 0, y, Math.sqrt(Math.max(.01, .4 * .4 - (y - 1.18) ** 2)) + .005, b);
    this.arms = [-1, 1].map(s => { const g = new THREE.Group(); g.position.set(s * .34, 1.3, 0); b.add(g); cyl(.028, .038, .56, 5, wood, s * .28, 0, 0, g).rotation.z = Math.PI / 2; for (const k of [-1, 1]) { const f = cyl(.016, .022, .2, 4, wood, s * .6, k * .06, 0, g); f.rotation.z = Math.PI / 2 - s * k * .7; } return g; });
    this.neck = V(0, 1.8, 0); const h = this.head = new THREE.Group(); h.position.copy(this.neck); this.add(h); const k = this.core = new THREE.Group(); k.scale.setScalar(1.12); h.add(k);
    const hg = new THREE.IcosahedronGeometry(1, 3); hg.scale(HX, HY, HZ); jitter(hg, .014, seed + 3); mesh(hg, W, 0, 0, 0, k);
    const fc = new THREE.Group(); k.add(fc); faceOn(this, fc, snow, '#4a3a5a');
    const nose = this.nose = new THREE.Group(); nose.position.set(0, -.06, HZ - .01); nose.rotation.set(.12, .5, 0); k.add(nose); const c = mesh(new THREE.ConeGeometry(.052, .27, 8), '#ff8a2a', 0, 0, .135, nose); c.rotation.x = Math.PI / 2;
    const hat = this.hat = new THREE.Group(); hat.position.set(.03, HY - .02, -.03); hat.rotation.z = -.16; k.add(hat); cyl(.17, .22, .25, 10, '#e8503c', 0, .12, 0, hat); cyl(.235, .235, .035, 10, '#b8323a', 0, 0, 0, hat);
  }
  arm(i, up = 0, fwd = 0) { const k = i ? 1 : -1; this.arms[i].rotation.set(0, -k * fwd, k * up); return this; }
  melt(k) { this.body.scale.set(1 + .28 * k, 1 - .3 * k, 1 + .28 * k); this.head.position.y = this.neck.y * (1 - .3 * k); return this; }
}
Snowman.prototype.setFace = Person.prototype.setFace;

// ---------- episode 32: a bowl of olivier and a dressed herring, both alive and armed with spoons ----------
export function spoon() { const g = new THREE.Group(), m = mat('#dfe6f0', { roughness: .22, metalness: .55, emissive: '#5a6478', emissiveIntensity: .25 }); cyl(.028, .022, .46, 7, m, 0, .17, 0, g); const s = ico(1, 2, m, 0, .47, 0, g); s.scale.set(.115, .15, .045); return g; }
function noodleArms(o, par, col, px, py, pz) { // two stretchy arms; o.hand(i, point in o's space, spoonTilt)
  const m = mat(col, { roughness: .6 }); o.hands = [-1, 1].map(k => { const from = V(k * px, py, pz), a = cyl(.04, .05, 1, 7, m, 0, 0, 0, par), h = ico(.085, 1, m, 0, 0, 0, par), sp = spoon(); par.add(sp); return { from, a, h, sp }; });
  o.hand = (i, p, tilt = 0, withSpoon = true) => { const q = o.hands[i], d = p.clone().sub(q.from), L = Math.max(.01, d.length()); q.a.position.copy(q.from).addScaledVector(d, .5); q.a.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); q.a.scale.y = L; q.h.position.copy(p); q.sp.position.copy(p); q.sp.rotation.set(0, 0, tilt); q.sp.visible = withSpoon; return o; };
  [0, 1].forEach(i => o.hand(i, V((i ? 1 : -1) * (px + .3), py + .25, pz), (i ? -1 : 1) * .3));
}
export class Salad extends THREE.Group { // a basin of olivier with a face; feet y=0, about 1.2 high at size 1
  constructor({ size = 1, seed = 61 } = {}) {
    super(); this.o = { seed, skin: '#fbeec2' }; this.scale.setScalar(size); const r = rng(seed), b = this.body = new THREE.Group(); this.add(b);
    const enamel = mat('#2f7fd8', { roughness: .25, side: THREE.DoubleSide, emissive: '#123a70', emissiveIntensity: .25 });
    mesh(new THREE.LatheGeometry([[0, 0], [.4, .0], [.56, .1], [.66, .36]].map(([x, y]) => new THREE.Vector2(x, y)), 18), enamel, 0, 0, 0, b); mesh(new THREE.TorusGeometry(.66, .032, 6, 24), '#ffffff', 0, .36, 0, b).rotation.x = Math.PI / 2; for (let i = 0; i < 7; i++) { const a = -1.2 + i * .4; ico(.035, 0, '#ffffff', Math.sin(a) * .57, .17, Math.cos(a) * .57, b); }
    const hd = this.head = new THREE.Group(); hd.position.y = .68; b.add(hd); const k = this.core = new THREE.Group(); k.scale.set(1.7, 1.5, 1.4); hd.add(k);
    const hg = new THREE.IcosahedronGeometry(1, 3); hg.scale(HX, HY, HZ); mesh(hg, mat('#fbeec2', { emissive: '#c8a860', emissiveIntensity: .12 }), 0, 0, 0, k);
    const cols = ['#6fc23a', '#ff8a2a', '#ffd866', '#ff7f98', '#5a8a2c', '#fff4cc'];
    for (let i = 0; i < 190; i++) { const y = r() * 1.55 - .55, a = r() * 6.283, q = Math.sqrt(Math.max(0, 1 - y * y)), n = [Math.sin(a) * q, y, Math.cos(a) * q]; if (n[2] > .25 && n[1] < .62) continue; const c = i % 6, p = [n[0] * HX * 1.02, n[1] * HY * 1.02, n[2] * HZ * 1.02]; const o = c === 0 ? ico(.033, 1, cols[c], ...p, k) : box(.056, .056, .056, cols[c], ...p, k); o.rotation.set(r() * 3, r() * 3, r() * 3); }
    for (let i = 0; i < 7; i++) { const c = mesh(new THREE.ConeGeometry(.02, .19, 4), '#3f9a3a', (r() - .5) * .18, HY + .06, (r() - .5) * .12, k); c.rotation.z = (r() - .5) * 1.6; c.rotation.x = (r() - .5) * .8; }
    const fc = new THREE.Group(); k.add(fc); faceOn(this, fc, '#fbeec2', '#8a5a1a'); noodleArms(this, b, '#ff8a2a', .62, .34, .12);
  }
}
export class Shuba extends THREE.Group { // herring under a fur coat: a wide beet-pink lady on an oval dish, about 1.2 high at size 1
  constructor({ size = 1, seed = 67 } = {}) {
    super(); this.o = { seed, skin: '#cc2f74' }; this.scale.setScalar(size); const r = rng(seed), b = this.body = new THREE.Group(); this.add(b);
    const dish = cyl(.82, .72, .07, 24, mat('#f4f0ea', { roughness: .25 }), 0, .035, 0, b); dish.scale.z = .72; for (const [y, c, s] of [[.1, '#9aa6b8', .74], [.17, '#fbeec2', .72], [.24, '#ff8a2a', .7]]) { const q = cyl(s, s, .07, 22, c, 0, y, 0, b); q.scale.z = .68; }
    const hd = this.head = new THREE.Group(); hd.position.y = .66; b.add(hd); const k = this.core = new THREE.Group(); k.scale.set(2.0, 1.55, 1.45); hd.add(k);
    const hg = new THREE.IcosahedronGeometry(1, 3); hg.scale(HX, HY, HZ); mesh(hg, mat('#cc2f74', { roughness: .7, emissive: '#7a0f3e', emissiveIntensity: .22 }), 0, 0, 0, k);
    for (let i = 0; i < 170; i++) { const y = r() * 1.5 - .5, a = r() * 6.283, q = Math.sqrt(Math.max(0, 1 - y * y)), n = [Math.sin(a) * q, y, Math.cos(a) * q]; if (n[2] > .3 && n[1] < .6) continue; const o = box(.075, .016, .016, ['#a3155a', '#e24a90', '#8a0f48'][i % 3], n[0] * HX * 1.01, n[1] * HY * 1.01, n[2] * HZ * 1.01, k); o.rotation.set(r() * 3, r() * 3, r() * 3); }
    for (let i = 0; i < 13; i++) { const c = mesh(new THREE.ConeGeometry(.022, .22, 4), '#3f9a3a', (i / 12 - .5) * .34, HY + .03 - Math.abs(i / 12 - .5) * .12, (r() - .5) * .1, k); c.rotation.z = -(i / 12 - .5) * 2.4; }
    const bow = new THREE.Group(); bow.position.set(.19, HY - .01, .12); bow.rotation.z = -.4; k.add(bow); for (const s of [-1, 1]) { const c = mesh(new THREE.ConeGeometry(.06, .13, 6), '#ffd23f', s * .065, 0, 0, bow); c.rotation.z = s * Math.PI / 2; } ico(.035, 1, '#ffb13c', 0, 0, .02, bow);
    const fc = new THREE.Group(); k.add(fc); faceOn(this, fc, '#cc2f74', '#3a0a22'); this.face.cheeks.forEach(c => { c.material.color.set('#ff9ac0'); }); noodleArms(this, b, '#e24a90', .72, .36, .1);
  }
}
Salad.prototype.setFace = Shuba.prototype.setFace = Person.prototype.setFace;
export function heart(col = '#ff4f7a', s = 1) { const g = new THREE.Group(), m = glow(col, 1.5); for (const k of [-1, 1]) ico(.075, 2, m, k * .052, .035, 0, g); const c = mesh(new THREE.ConeGeometry(.118, .15, 12), m, 0, -.055, 0, g); c.rotation.x = Math.PI; g.scale.setScalar(s); g.traverse(o => { o.castShadow = false; }); return g; }
export function note(col = '#7dffea') { const g = new THREE.Group(), m = glow(col, 1.6); ico(.07, 1, m, 0, 0, 0, g).scale.set(1.25, .85, .6); box(.022, .26, .02, m, .07, .13, 0, g); const f = box(.12, .035, .02, m, .12, .24, 0, g); f.rotation.z = -.5; g.traverse(o => { o.castShadow = false; }); return g; }

// ---------- episode 33: eyebrows that quit. A fuzzy arc with a face, stubby legs and arms; about 1 wide at size 1, feet y=0 ----------
export class Brow extends THREE.Group {
  constructor({ col = '#a2552c', seed = 71, size = 1, side = 1 } = {}) {
    super(); this.o = { seed, skin: col }; this.scale.setScalar(size); const r = rng(seed), b = this.body = new THREE.Group(); this.add(b);
    const m = mat(col, { roughness: .9, emissive: col, emissiveIntensity: .12 }), d = mat(C(col).multiplyScalar(.6));
    const fur = this.fur = new THREE.Group(); b.add(fur);
    for (let i = 0; i < 11; i++) { const u = i / 10 * 2 - 1, x = u * .42, y = .24 + .13 * (1 - u * u) - .04 * u * side, q = .17 - .09 * Math.abs(u) ** 2; mesh(jitter(new THREE.IcosahedronGeometry(q, 1), .045, seed + i), m, x, y, 0, fur);
      for (let k = 0; k < 2; k++) { const h = mesh(new THREE.ConeGeometry(.03, .14, 4), k ? d : m, x + (r() - .5) * .08, y + q * .85, (r() - .5) * .12, fur); h.rotation.z = -u * .9 - side * .25 + (r() - .5) * .4; } }
    const hd = this.head = new THREE.Group(); hd.position.set(0, .34, -.01); hd.scale.set(.95, .95, .75); b.add(hd); faceOn(this, hd, col, '#3a1a10'); this.face.brows.forEach(q => { q.m.visible = false; }); this.face.cheeks.forEach(c => { c.visible = false; });
    this.face.mo.position.z = this.face.to.position.z = .03;
    this.legs = [-1, 1].map(s => { const g = new THREE.Group(); g.position.set(s * .17, .2, 0); this.add(g); cyl(.028, .028, .17, 5, d, 0, -.07, 0, g); ico(.065, 1, '#2a1620', 0, -.16, .03, g).scale.set(1, .6, 1.4); return g; });
    this.arms = [-1, 1].map(s => { const g = new THREE.Group(); g.position.set(s * .36, .28, .06); b.add(g); cyl(.024, .024, .22, 5, d, 0, -.1, 0, g); ico(.05, 1, '#fff1dc', 0, -.22, 0, g); return g; });
    this.traverse(o => { o.castShadow = false; });
  }
  arm(i, fwd = 0, out = .5) { this.arms[i].rotation.set(-fwd, 0, (i ? 1 : -1) * out); return this; }
  step(t, k = 1, f = 10) { this.body.position.y = Math.abs(Math.sin(t * f)) * .09 * k; this.body.rotation.z = Math.sin(t * f) * .1 * k; this.legs.forEach((g, i) => { g.rotation.x = Math.sin(t * f + i * Math.PI) * .8 * k; }); return this; }
  bare(on = true) { this.head.visible = !on; this.legs.forEach(g => { g.visible = !on; }); this.arms.forEach(g => { g.visible = !on; }); return this; } // a plain eyebrow sitting on someone's face
}
Brow.prototype.setFace = Person.prototype.setFace;

// ---------- episode 35: pelmeni who think you are their mother. About .8 wide at size 1, feet y=0; ravioli(true) gives them a square edge and a moustache ----------
export class Pelmen extends THREE.Group {
  constructor({ dough = '#ffe4bc', seed = 81, size = 1 } = {}) {
    super(); this.o = { seed, skin: dough }; this.scale.setScalar(size); const b = this.body = new THREE.Group(); this.add(b);
    const m = mat(dough, { roughness: .6, emissive: '#b0764a', emissiveIntensity: .12 }), d = mat(C(dough).multiplyScalar(.9), { roughness: .6, emissive: '#b0764a', emissiveIntensity: .12 });
    const hd = this.head = new THREE.Group(); hd.position.y = HY * .95; b.add(hd);
    const g = new THREE.IcosahedronGeometry(1, 3); g.scale(HX, HY, HZ); mesh(g, m, 0, 0, 0, hd);
    const round = this.round = new THREE.Group(), square = this.square = new THREE.Group(); hd.add(round, square);
    for (let i = 0; i < 13; i++) { const a = -.22 * Math.PI + i / 12 * 1.44 * Math.PI, q = ico(.085, 1, d, Math.cos(a) * HX * 1.08, Math.sin(a) * HY * 1.06, -.05, round); q.scale.z = .55; }
    ico(.09, 1, d, 0, HY * 1.14, -.05, round).scale.set(.8, 1.2, .6);
    for (let i = 0; i < 9; i++) { const u = (i / 8 - .5) * 2; for (const [x, y] of [[u * .42, .37], [u * .42, -.33], [-.42, u * .35], [.42, u * .35]]) { const c = mesh(new THREE.ConeGeometry(.055, .1, 4), '#ffd27a', x, y, -.07, square); c.rotation.z = Math.atan2(y, x) - Math.PI / 2; } }
    box(.82, .7, .1, d, 0, .02, -.12, square);
    const fc = new THREE.Group(); hd.add(fc); faceOn(this, fc, dough, '#8a5a30');
    const st = this.tache = new THREE.Group(); st.position.set(0, -.088, HZ + .012); hd.add(st); for (const k of [-1, 1]) { const c = mesh(new THREE.ConeGeometry(.038, .19, 6), '#3a2016', k * .09, .004, -.012, st); c.rotation.z = -k * (Math.PI / 2 - .3); c.rotation.y = k * .25; }
    this.traverse(o => { o.castShadow = false; }); this.ravioli(false);
  }
  ravioli(on) { this.round.visible = !on; this.square.visible = on; this.tache.visible = on; return this; }
  hop(t, k = 1, f = 8) { const s = Math.abs(Math.sin(t * f)); this.body.position.y = s * .16 * k; this.body.scale.set(1 + (.5 - s) * .12 * k, 1 - (.5 - s) * .14 * k, 1); this.body.rotation.z = Math.sin(t * f * .5) * .1 * k; return this; }
}
Pelmen.prototype.setFace = Person.prototype.setFace;

// ---------- episode 36: the last sheet of a tear-off calendar. About .86 wide, 1.2 high at size 1, origin at the bottom, looks at +z ----------
export class CalendarPad extends THREE.Group {
  constructor({ day = '31', month = 'ДЕКАБРЬ', paper = '#fff6e4', head = '#e2453c', seed = 91, size = 1 } = {}) {
    super(); this.o = { seed, skin: paper }; this.scale.setScalar(size); const b = this.body = new THREE.Group(); this.add(b);
    const wood = mat('#8a4f30'), pm = mat(paper, { roughness: .9, emissive: paper, emissiveIntensity: .14 }), red = mat(head, { roughness: .6, emissive: head, emissiveIntensity: .12 });
    box(.92, 1.22, .06, wood, 0, .61, -.08, b); box(.86, .24, .12, red, 0, 1.08, 0, b);
    const mn = sign(month, { w: .72, h: .17, bg: head, ink: '#fff6e0', size: .8 }); mn.position.set(0, 1.075, .064); b.add(mn);
    for (const x of [-.26, .26]) mesh(new THREE.TorusGeometry(.06, .016, 6, 14), mat('#dfe6f0', { metalness: .6, roughness: .25 }), x, 1.2, .02, b).rotation.y = Math.PI / 2;
    for (let i = 0; i < 3; i++) box(.82 - i * .012, .012, .05, C(paper).multiplyScalar(.8), 0, .03 + i * .016, -.02, b); // the edges of the sheets underneath
    const v = this.hole = new THREE.Group(); v.position.set(0, .51, -.045); b.add(v); box(.8, .9, .012, new THREE.MeshBasicMaterial({ color: '#0a0620' }), 0, 0, 0, v);
    this.swirl = new THREE.Group(); this.swirl.position.z = .012; v.add(this.swirl); const r = rng(seed); for (let i = 0; i < 46; i++) { const u = i / 46, a = u * 14 + r() * .5, q = .03 + u * .34; const s = ico(.008 + r() * .012, 0, glow(['#8a7bff', '#5de0ff', '#ffffff'][i % 3], 1.7), Math.cos(a) * q, Math.sin(a) * q, 0, this.swirl); s.castShadow = false; }
    const pg = this.page = new THREE.Group(); pg.position.set(0, .96, 0); b.add(pg); const sh = this.sheet = new THREE.Group(); sh.position.y = -.45; pg.add(sh);
    box(.82, .9, .025, pm, 0, 0, 0, sh).userData.keep = 1;
    const num = sign(day, { w: .42, h: .26, bg: paper, ink: head, size: .98 }); num.material.emissive = C('#ffffff'); num.material.emissiveIntensity = .14; num.material.emissiveMap = num.material.map; num.position.set(0, .29, .015); sh.add(num);
    const hd = this.head = new THREE.Group(); hd.position.set(0, -.1, .012); hd.scale.set(1.08, 1.02, .22); sh.add(hd); faceOn(this, hd, paper, '#6a3a26'); this.face.cheeks.forEach(c => { c.material.color.set('#ff5f7a'); });
    this.arms = [-1, 1].map(s => { const g = new THREE.Group(); g.position.set(s * .41, -.12, .02); sh.add(g); cyl(.022, .022, .26, 5, C(paper).multiplyScalar(.82), 0, -.12, 0, g); ico(.058, 1, '#fff1dc', 0, -.26, 0, g); return g; });
    const w = this.maw = new THREE.Group(); w.position.set(0, -.262, .075); sh.add(w); const oval = (rx, ry, col, z) => { const m = new THREE.Mesh(new THREE.CircleGeometry(1, 26), new THREE.MeshBasicMaterial({ color: col })); m.scale.set(rx, ry, 1); m.position.z = z; w.add(m); return m; };
    oval(.2, .14, '#7a1f2e', 0); oval(.165, .11, '#3a0a18', .002); oval(.11, .045, '#e0566a', .004).position.y = -.065;
    for (let i = 0; i < 5; i++) { const x = (i - 2) * .064, y = .112 * Math.sqrt(1 - (x / .19) ** 2); for (const k of [1, -1]) { const c = mesh(new THREE.ConeGeometry(.031, .065, 4), glow('#fff8ea', 1.05), x, k * y, .07, w); c.rotation.z = k > 0 ? Math.PI : 0; c.scale.z = .5; } }
    this.traverse(o => { o.castShadow = false; }); this.lift(0); this.bite(0);
  }
  lift(k) { this.page.position.set(k * .52, .96 + k * .2, k * .12); this.page.rotation.z = -k * .42; this.page.scale.setScalar(1 - k * .42); this.hole.visible = k > .02; return this; } // the sheet tears off and hangs aside, showing what is behind
  bite(k) { this.maw.visible = k > .02; this.maw.scale.set(1, Math.max(.05, k), 1); this.face.mo.visible = !this.maw.visible; if (this.maw.visible) this.face.to.visible = false; return this; } // a big chomping mouth with teeth; call after stone()
  arm(i, fwd = 0, out = .6) { this.arms[i].rotation.set(-fwd, 0, (i ? 1 : -1) * out); return this; }
  hop(t, k = 1, f = 8) { const s = Math.abs(Math.sin(t * f)); this.body.position.y = s * .07 * k; this.body.scale.set(1 + (.5 - s) * .07 * k, 1 - (.5 - s) * .08 * k, 1); this.body.rotation.z = Math.sin(t * f * .5) * .07 * k; return this; }
}
CalendarPad.prototype.setFace = Person.prototype.setFace;

// ---------- episode 38: a mandarin without its jacket. About .8 wide at size 1, feet y=0; wear('sock'|'jacket'|null) dresses it ----------
export class Mandarin extends THREE.Group {
  constructor({ flesh = '#ffa52e', seed = 101, size = 1 } = {}) {
    super(); this.o = { seed, skin: flesh }; this.scale.setScalar(size); const b = this.body = new THREE.Group(); this.add(b);
    const m = mat(flesh, { roughness: .45, emissive: '#c85a00', emissiveIntensity: .16 }), pith = mat('#ffe2b0', { roughness: .8, emissive: '#c89050', emissiveIntensity: .2 });
    const hd = this.head = new THREE.Group(); hd.position.y = HY + .14; b.add(hd);
    const g = new THREE.IcosahedronGeometry(1, 3); g.scale(HX, HY, HZ); mesh(g, m, 0, 0, 0, hd);
    for (let i = 0; i < 9; i++) { const a = .62 * Math.PI + i / 8 * .76 * Math.PI, t = mesh(new THREE.TorusGeometry(1, .02, 4, 24, Math.PI), pith, 0, 0, 0, hd); t.rotation.set(0, a, -Math.PI / 2, 'YXZ'); t.scale.set(HY * 1.005, HX * 1.005, .4); }
    for (const [x, a] of [[-.14, .5], [.12, -.6], [.02, .1]]) { const s = cyl(.005, .005, .15, 4, pith, x, HY * .9, .1 - Math.abs(x) * .3, hd); s.rotation.set(.75, 0, a); }
    ico(.05, 0, '#e8d88a', 0, HY + .005, 0, hd).scale.y = .45; const lf = this.leaf = new THREE.Group(); lf.position.set(.02, HY + .03, 0); hd.add(lf); const l = ico(.085, 0, '#4fbf4a', .09, .02, 0, lf); l.scale.set(1.35, .22, .7); l.rotation.z = .3;
    const fc = new THREE.Group(); hd.add(fc); faceOn(this, fc, flesh, '#8a3a10');
    const limb = (par, x, y, L, r) => { const a = new THREE.Group(); a.position.set(x, y, 0); par.add(a); cyl(r, r * .85, L, 6, m, 0, -L / 2, 0, a); ico(r * 1.7, 1, pith, 0, -L - r, 0, a); return a; };
    this.arms = [-1, 1].map(s => limb(b, s * HX * .93, HY + .08, .24, .03)); this.legs = [-1, 1].map(s => limb(b, s * .13, .19, .13, .038));
    const sock = this.sock = new THREE.Group(); hd.add(sock); const cols = ['#e8403c', '#f4f0e8', '#e8403c', '#f4f0e8', '#3fae6a']; cols.forEach((c, i) => { const y0 = -.17 - i * .052, q = Math.sqrt(Math.max(.05, 1 - (y0 / HY) ** 2)), q1 = Math.sqrt(Math.max(.05, 1 - ((y0 - .052) / HY) ** 2)); const r = mesh(new THREE.CylinderGeometry(HX * q * 1.06, HX * q1 * 1.06, .054, 16, 1, true), mat(c, { side: THREE.DoubleSide }), 0, y0 - .026, 0, sock); r.scale.z = HZ / HX; }); const toe = ico(.11, 1, '#3fae6a', .3, -.34, .06, sock); toe.scale.set(1.5, .8, 1);
    const jk = this.jacket = new THREE.Group(); hd.add(jk); jk.position.y = -.055; jk.scale.y = .9; const blue = mat('#2f6fe0', { side: THREE.DoubleSide, emissive: '#1a3a90', emissiveIntensity: .2 }); const back = mesh(new THREE.CylinderGeometry(HX * 1.1, HX * 1.25, .34, 18, 1, true), blue, 0, -.3, 0, jk); back.scale.z = HZ / HX * 1.04; for (const [y, r] of [[-.15, 1.08], [-.29, 1.18], [-.44, 1.24]]) { const t = mesh(new THREE.TorusGeometry(HX * r, .035, 6, 24), blue, 0, y, 0, jk); t.rotation.x = Math.PI / 2; t.scale.y = HZ / HX * 1.05; } box(.022, .3, .02, '#ffd23f', 0, -.31, HZ * 1.19, jk);
    this.traverse(o => { o.castShadow = false; }); this.wear(null); this.arm(0).arm(1);
  }
  wear(k) { this.sock.visible = k === 'sock'; this.jacket.visible = k === 'jacket'; return this; }
  arm(i, fwd = 0, out = .7) { this.arms[i].rotation.set(-fwd, 0, (i ? 1 : -1) * out); return this; }
  hop(t, k = 1, f = 8) { const s = Math.abs(Math.sin(t * f)); this.body.position.y = s * .1 * k; this.body.scale.set(1 + (.5 - s) * .1 * k, 1 - (.5 - s) * .12 * k, 1); this.body.rotation.z = Math.sin(t * f * .5) * .08 * k; this.leaf.rotation.z = Math.sin(t * f - .5) * .35 * k; return this; }
  shiver(t, k = 1) { this.body.position.x = Math.sin(t * 47) * .014 * k; this.body.rotation.z = Math.sin(t * 39) * .035 * k; return this; }
}
Mandarin.prototype.setFace = Person.prototype.setFace;

// ---------- episode 40: a living puddle. Feet y=0, about 1 high at size 1; rise(k) 0 flat on the floor .. 1 standing ----------
export class Puddle extends THREE.Group {
  constructor({ col = '#4cc4f0', size = 1, seed = 111, hat = false, dad = false } = {}) {
    super(); this.o = { seed, skin: col }; this.scale.setScalar(size); const r = rng(seed);
    const m = mat(col, { roughness: .16, emissive: C(col).multiplyScalar(.55), emissiveIntensity: .3 }), hi = glow('#e8fbff', 1.15);
    const pool = this.pool = new THREE.Group(); this.add(pool); const disc = (x, z, q) => { const d = cyl(q, q * 1.08, .022, 20, m, x, .014, z, pool); d.castShadow = false; };
    disc(0, 0, .44); for (let i = 0; i < 7; i++) { const a = i / 7 * 6.283 + r(); disc(Math.cos(a) * (.4 + r() * .12), Math.sin(a) * (.3 + r() * .1), .08 + r() * .08); }
    const b = this.body = new THREE.Group(); this.add(b);
    mesh(new THREE.LatheGeometry([[.4, 0], [.33, .1], [.27, .24], [.25, .36]].map(([x, y]) => new THREE.Vector2(x, y)), 20), m, 0, 0, 0, b);
    const hd = this.head = new THREE.Group(); hd.position.y = .6; b.add(hd); const k = this.core = new THREE.Group(); k.scale.set(1.18, 1.08, 1.05); hd.add(k);
    const hg = new THREE.IcosahedronGeometry(1, 3); hg.scale(HX, HY, HZ); mesh(hg, m, 0, 0, 0, k);
    const tip = mesh(new THREE.ConeGeometry(.1, .24, 10), m, .02, HY + .07, -.04, k); tip.rotation.z = -.35; this.tip = tip;
    for (const [x, y, s] of [[-.22, .17, .045], [-.27, .07, .022]]) { const q = ico(s, 1, hi, x, y, HZ * .78, k); q.scale.set(.7, 1.2, .4); q.castShadow = false; }
    const fc = new THREE.Group(); k.add(fc); faceOn(this, fc, col, '#0d4a78');
    this.arms = [-1, 1].map(s => { const a = new THREE.Group(); a.position.set(s * .33, .46, .02); b.add(a); cyl(.05, .065, .24, 8, m, 0, -.12, 0, a); ico(.082, 1, m, 0, -.27, 0, a); return a; });
    if (hat) { const h = new THREE.Group(); h.position.set(-.14, HY * .94, .02); h.rotation.z = .38; k.add(h); mesh(new THREE.ConeGeometry(.13, .3, 10), '#ff4f7a', 0, .13, 0, h); mesh(new THREE.TorusGeometry(.08, .016, 5, 14), '#ffd23f', 0, .09, 0, h).rotation.x = Math.PI / 2; ico(.05, 1, '#ffd23f', 0, .29, 0, h); }
    if (dad) { for (const s of [-1, 1]) { const q = mesh(new THREE.ConeGeometry(.045, .2, 7), '#e8e4ee', s * .085, -.1, HZ + .04, k); q.rotation.z = -s * (Math.PI / 2 - .35); q.castShadow = false; } for (const s of [-1, 1]) { const t = mesh(new THREE.TorusGeometry(.092, .012, 5, 14), '#2b2530', s * .13, 0, HZ + .025, k); t.rotation.y = s * .25; t.castShadow = false; } }
    const v = this.veil = new THREE.Group(); v.position.set(0, HY * .82, -.04); k.add(v); const vm = new THREE.MeshStandardMaterial({ color: '#ffffff', transparent: true, opacity: .6, side: THREE.DoubleSide, roughness: .6, emissive: '#b8c8e8', emissiveIntensity: .35, depthWrite: false });
    const net = new THREE.Mesh(new THREE.CylinderGeometry(.2, .52, .56, 18, 1, true, Math.PI * .5, Math.PI), vm); net.position.set(0, -.2, -.06); v.add(net); for (let i = 0; i < 9; i++) { const a = -1.15 + i * .29; ico(.035, 1, i % 2 ? '#fff6ea' : '#ff9ac0', Math.sin(a) * .23, .07 - Math.abs(a) * .06, Math.cos(a) * .17, v).castShadow = false; } v.visible = false;
    this.traverse(o => { o.castShadow = false; }); this.arm(0).arm(1);
  }
  arm(i, fwd = 0, out = .75) { this.arms[i].rotation.set(-fwd, 0, (i ? 1 : -1) * out); return this; }
  rise(k, t = 0, jump = 0) { const u = clamp(k, 0, 1.25), w = Math.sin(t * 7 + this.o.seed) * .035; this.body.visible = u > .03; this.body.scale.set(1 + (1 - Math.min(1, u)) * .35 - w, Math.max(.03, u) * (1 + w), 1); this.body.position.y = jump; this.body.rotation.z = Math.sin(t * 3.4 + this.o.seed) * .05 * u; this.tip.rotation.z = -.35 + Math.sin(t * 6) * .25; this.pool.scale.set(1 + .06 * Math.sin(t * 5), 1, 1 + .06 * Math.cos(t * 4)); return this; }
}
Puddle.prototype.setFace = Person.prototype.setFace;
