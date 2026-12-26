// Episode 27: the moon is sitting in your bathtub. Each scene: build() -> { scene, cam, draw(t, dur, line) -> look }.
import * as E from './engine.js';
const { THREE, V, C, Person, Moon, pose, mood, mix, mixMood, add, seg, ease, lerp, clamp, back, rng, wob, shot } = E;

const HERO = { top: '#7f6bd6', pants: '#3f93a0', hair: '#2e2036', skin: '#eeb28c', shoes: '#ffd166', size: 1.04, seed: 9 };
const OLD = { top: '#c05a6a', pants: '#54506e', hair: '#e2ddd8', style: 'grey', skin: '#f0bd98', glasses: 1, scarf: '#ffd166', seed: 3 };
const FOLK = [OLD,
  { top: '#4db6a0', pants: '#4a4470', hair: '#8a3f2c', style: 'long', skin: '#e9a67c', seed: 12 },
  { top: '#e8a13c', pants: '#2e4560', hair: '#1f1a24', skin: '#9a6444', size: 1.08, seed: 6 },
  { top: '#e86f9a', pants: '#404a72', hair: '#e2b45c', style: 'long', skin: '#f5c7a5', seed: 5, size: .95 },
  { top: '#6f9fe0', pants: '#5b3f3a', hair: '#3a2a20', style: 'bald', skin: '#c98e68', seed: 14 },
  { top: '#8bc34a', pants: '#33364f', hair: '#2a1d1a', style: 'long', skin: '#8f5a3c', seed: 16 }];

const person = (s, o, x = 0, z = 0, ry = 0) => { const p = new Person(o).at(x, z, ry); s.add(p); return p; };
const moonAt = (s, r, x, y, z) => { const m = new Moon(r); m.position.set(x, y, z); s.add(m); return m; };
const bob = (m, t, y, a = .022) => { m.position.y = y + Math.sin(t * 3.1 + 1) * a; m.rotation.z = Math.sin(t * 2.2) * .05; };
const GRUMPY = { smile: -.75, brow: -.2, tilt: -.45, open: .72 };
const PEEVED = { smile: -.55, brow: -.3, tilt: -.5, open: .5, lookX: .5 };

function towel(r) { // turban on top of the moon
  const g = new THREE.Group(), m = E.mat('#ff8fa8', { roughness: .95 }), w = E.mat('#fff0f3', { roughness: .95 });
  const a = E.mesh(new THREE.TorusGeometry(r * .66, r * .2, 6, 14), m, 0, r * .7, -r * .06, g); a.rotation.x = Math.PI / 2 - .18;
  const d = E.ico(r * .58, 1, m, 0, r * .86, -r * .12, g); d.scale.y = .62;
  const c = E.mesh(new THREE.ConeGeometry(r * .3, r * .6, 7), m, r * .12, r * 1.24, -r * .14, g); c.rotation.z = -.55;
  const b = E.mesh(new THREE.TorusGeometry(r * .665, r * .045, 4, 14), w, 0, r * .73, -r * .06, g); b.rotation.x = Math.PI / 2 - .18; b.scale.setScalar(1.22);
  return g;
}

// ---------- bathroom ----------
function bathroom({ tubX = 0, moonR = .44 } = {}) {
  const s = new THREE.Scene(), cam = E.camera(40), g = new THREE.Group(), r = rng(8); s.background = C('#122b33');
  E.box(5.4, .2, 5.6, '#8fb8ae', 0, -.12, .6, g);
  for (let i = 0; i < 12; i++) for (let j = 0; j < 12; j++) E.box(.43, .05, .43, (i + j) % 2 ? '#f0e2c8' : '#d99a7a', -2.47 + i * .45, -.02, -1.4 + j * .45, g);
  E.box(5.4, 4.4, .1, '#dfeee8', 0, 2.2, -1.42, g); // grout
  for (let i = 0; i < 14; i++) for (let j = 0; j < 12; j++) E.box(.34, .29, .04, C(j < 5 ? '#3f9d98' : '#86cdbd').multiplyScalar(.93 + r() * .14), -2.34 + i * .36, .15 + j * .31, -1.36, g);
  for (const x of [-2.45, 2.45]) E.box(.12, 4.4, 5.6, '#5aaea2', x, 2.2, .6, g);
  E.box(5.4, .09, .06, '#fff2dc', 0, 1.56, -1.32, g);
  // window with an empty night sky
  E.box(.86, 1.0, .06, '#fbeeda', .75, 2.42, -1.32, g); E.box(.72, .86, .04, E.glow('#2b3f86', 1), .75, 2.42, -1.285, g); E.box(.04, .86, .03, '#fbeeda', .75, 2.42, -1.26, g); E.box(.72, .04, .03, '#fbeeda', .75, 2.42, -1.26, g);
  for (const [x, y] of [[.52, 2.7], [.94, 2.58], [.62, 2.2], [1.0, 2.14], [.86, 2.76]]) E.ico(.012, 0, E.glow('#eaf0ff', 2), x, y, -1.255, g);
  // mirror, shelf, towel rail
  const mi = E.cyl(.42, .42, .05, 18, '#e0b060', -.85, 2.35, -1.32, g); mi.rotation.x = Math.PI / 2; const mg = E.cyl(.36, .36, .05, 18, E.mat('#bfe4ee', { roughness: .08, metalness: .3, emissive: '#3f6f80', emissiveIntensity: .3 }), -.85, 2.35, -1.3, g); mg.rotation.x = Math.PI / 2;
  E.box(.8, .05, .2, '#c98d5a', -1.6, 1.82, -1.25, g); ['#ff8a5c', '#ffd166', '#7a6fd0', '#f4f0e6'].forEach((c, i) => { const h = .18 + (i % 3) * .06; E.cyl(.055, .065, h, 8, c, -1.9 + i * .2, 1.85 + h / 2, -1.24, g); E.cyl(.025, .025, .05, 6, '#3a3048', -1.9 + i * .2, 1.87 + h, -1.24, g); });
  E.box(.7, .04, .04, '#cfd6dd', 1.6, 1.42, -1.27, g); E.box(.46, .7, .05, '#ff8fa8', 1.6, 1.08, -1.24, g); E.box(.47, .08, .06, '#fff0f3', 1.6, .86, -1.235, g);
  s.add(E.bake(g, .03));
  const rug = E.cyl(.8, .8, .03, 18, '#f2b05c', tubX, .02, .9, s); rug.scale.z = .55; rug.castShadow = false;
  const tub = E.bathtub(); tub.position.x = tubX; tub.tap.visible = tubX === 0; s.add(tub); // the tap would stand in front of the person
  const moon = moonAt(s, moonR, tubX, .96, .02);
  const drip = E.drips(16, moonR); moon.add(drip);
  const sp = E.splash(70, { radius: .48, up: 2.5 }); sp.position.set(tubX, .62, .05); s.add(sp);
  const bubbles = E.motes(46, [2.2, 2.6, 1.2], { col: '#dff6ff', k: 1.5, size: .022, rise: .28, sway: .18 }); bubbles.position.set(tubX, .5, .1); s.add(bubbles);
  const key = E.sunLight(s, V(-.5, .9, .8), '#ffd9b0', 1.6, { target: V(0, .8, 0), area: 4, res: 1024 });
  const amb = E.ambient(s, '#cfe8ff', '#b98a78', 1.25), rim = E.rimLight(s, V(2.2, 1.6, 2.5), '#bfe0ff', .9);
  const lampP = new THREE.PointLight('#ffb870', 4, 7, 1.5); lampP.position.set(-1.7, 2.6, .2); s.add(lampP);
  return { s, cam, tub, moon, sp, drip, bubbles, dim(k) { key.intensity = 1.6 * k; amb.intensity = 1.25 * (.35 + .65 * k); rim.intensity = .9 * k + .5 * (1 - k); lampP.intensity = 4 * k; }, tick(t) { tub.tick(t); drip.tick(t); bubbles.tick(t); } };
}
const BATH = { fog: '#1d4a50', fogSun: '#ffd9a8', fogD: .012, fogH: 0, sun: V(-.5, .9, .8), bloom: .2, bloomTh: .95, ex: 1.12, sat: 1.14, vig: .34, lift: '#0c1c2a', con: 1.05 };

// ---------- outside ----------
function nightSky(s, { stars = 1.2 } = {}) { const sk = E.sky('#0d1242', '#2e2f7e', '#8a5aa0', { sun: V(.4, .1, -1), sunCol: '#7a6fd0', disc: 1.1, stars, glowK: .35 }); s.add(sk); return sk; }
function lane() {
  const s = new THREE.Scene(), cam = E.camera(46), sk = nightSky(s), g = new THREE.Group(); s.add(E.paving(9, 26, { a: '#7f7aa8', b: '#5f5c8c', gap: '#403c68', seed: 12 }));
  const walls = ['#c99bb0', '#9fa8d8', '#d8b48c', '#8fbfc0', '#b79bd0'];
  [[-3.6, -7.5, 2.7], [-.4, -8.6, 2.3], [2.9, -7.2, 2.9], [-7, -6, 3.2], [6.6, -6.4, 3.0]].forEach(([x, z, h], i) => { const q = E.house({ w: 3, h, d: 2.6, wall: walls[i], roof: ['#4f4a86', '#8a4a66', '#44507e'][i % 3], lit: .75, seed: i + 41, floors: 2 }); q.position.set(x, 0, z); g.add(q); });
  s.add(g); for (const x of [-2.9, 2.9]) { const l = E.lamp(1); l.position.set(x, 0, -2.6); s.add(l); const p = new THREE.PointLight('#ffb45c', 10, 9, 1.7); p.position.set(x * .85, 2.6, -2.3); s.add(p); }
  s.add(E.mountains({ n: 34, col: '#33306a' }));
  E.sunLight(s, V(-.5, .8, .6), '#a9b8ff', 1.7, { target: V(0, 0, -2), area: 9 }); E.ambient(s, '#8f9cf0', '#6a4a70', 1.35); E.rimLight(s, V(1, 1.4, 4), '#ffd9c8', 1.5);
  return { s, cam, sk };
}
const NIGHT = { fog: '#3a3478', fogSun: '#9f7fd0', fogD: .018, fogH: .08, skyFog: .3, sun: V(.4, .4, -1), bloom: .2, bloomTh: .85, ex: 1.2, sat: 1.14, lift: '#0e0c34', vig: .4 };

function roof() {
  const s = new THREE.Scene(), cam = E.camera(42), sk = nightSky(s, { stars: 1.5 }), g = new THREE.Group(), r = rng(19);
  s.add(E.paving(7.4, 9, { a: '#8a82a6', b: '#6b6690', gap: '#453f66', s: .7, seed: 6 }));
  for (const x of [-3.7, 3.7]) { E.box(.24, .5, 9, '#a96a70', x, .25, 0, g); E.box(.34, .08, 9, '#d8b0a0', x, .52, 0, g); }
  E.box(7.6, .5, .24, '#a96a70', 0, .25, -4.5, g); E.box(7.7, .08, .34, '#d8b0a0', 0, .52, -4.5, g);
  for (const [x, z, h] of [[-2.7, -3.4, 1.2], [2.5, -3.8, .9], [3.0, -1.6, .7]]) { E.box(.55, h, .55, '#9a5a5a', x, h / 2, z, g); E.box(.68, .1, .68, '#d8b0a0', x, h + .05, z, g); }
  E.box(1.5, 1.9, 1.2, '#7f6a96', -2.7, .95, -1.6, g); E.box(1.65, .12, 1.35, '#4f4478', -2.7, 1.96, -1.6, g); E.box(.7, 1.45, .06, E.glow('#ffb45c', 1.5), -2.55, .73, -.98, g);
  E.cyl(.02, .02, 1.8, 5, '#3a3458', 1.9, .9, -4.1, g); for (let i = 0; i < 3; i++) E.box(.5 - i * .1, .025, .025, '#3a3458', 1.9, 1.35 + i * .2, -4.1, g);
  // the city below and behind
  for (let i = 0; i < 46; i++) { const x = (r() - .5) * 46, z = -9 - r() * 26, h = 2 + r() * 5, w = 1.6 + r() * 2.2, base = -5; E.box(w, h, 2, C(['#3d3a78', '#4a3f7c', '#35467a'][i % 3]), x, base + h / 2, z, g); for (let k = 0; k < 9; k++) if (r() < .5) E.box(.2, .28, .02, E.glow(r() < .8 ? '#ffc46b' : '#8fd8ff', 1.7), x + (k % 3 - 1) * w * .28, base + h - .45 - Math.floor(k / 3) * .55, z + 1.02, g); }
  s.add(E.bake(g, .05));
  s.add(E.mountains({ n: 34, col: '#2c2a68' }));
  const sun = E.sunLight(s, V(-.6, .8, .55), '#a9b4ff', 1.9, { target: V(0, 0, -1), area: 8 }), amb = E.ambient(s, '#8c98f0', '#5c4468', 1.35), rim = E.rimLight(s, V(1.4, 1.2, 4), '#ffd2c0', 1.25); E.rimLight(s, V(-2, 2, -4), '#8fd0ff', 1.6);
  const mo = E.motes(70, [7, 3.4, 6], { col: '#ffe2a0', k: 2.6, size: .016, rise: .12 }); s.add(mo);
  return { s, cam, sk, mo, sun, amb, rim };
}
// neighbours behind the basin, all facing the camera
const YARD = [[0, .96, -.2, 0], [1, -1.4, -.7, 0], [2, -.75, -2.0, 1], [3, .75, -1.95, 1], [4, -1.75, -1.5, 1], [5, .0, -2.7, 1]];
const yardPeople = (s) => YARD.map(([i, x, z, stand]) => ({ p: person(s, FOLK[i], x, z, -x * .12), x, z, stand, i }));

export const scenes = {
  // 1. The moon is sitting in your bathtub
  hook() {
    const b = bathroom(), { s, cam, moon, sp } = b;
    return { scene: s, cam, draw(t, dur) { b.tick(t); sp.tick(t, .05); bob(moon, t, .96);
      const pop = back(clamp(t / .35)), open = seg(t, .55, .72); moon.scale.setScalar(.86 + .14 * pop); moon.shine(1, 2.6);
      moon.setFace(t < .62 ? { smile: .35, squint: 1, blush: .5 } : mixMood({ open: 1.35, brow: .7, mouth: .55 }, GRUMPY, seg(t, 1.35, 1.7)), t + .9);
      shot(cam, t, [V(.35, 2.15, 4.1), V(0, .95, 0)], [V(.02, 1.62, 2.9), V(0, .92, 0)], clamp(t / dur * 1.15), { hand: .012 });
      return { ...BATH, focus: cam.position.distanceTo(moon.position) - .35, blur: .5, ex: 1.14 }; } };
  },
  // 2. Small, wet and very unhappy
  wet() {
    const b = bathroom(), { s, cam, moon, sp } = b;
    return { scene: s, cam, draw(t, dur) { b.tick(t + 4); sp.tick(t, -.0); bob(moon, t + 2, .97);
      const shake = seg(t, dur * .55, dur * .6) * (1 - seg(t, dur * .85, dur)); moon.rotation.y = Math.sin(t * 30) * .22 * shake; moon.rotation.z += Math.sin(t * 27) * .08 * shake; moon.shine(1, 2.6);
      moon.setFace(mixMood({ ...GRUMPY, open: .55, lookY: -.3 }, { ...GRUMPY, mouth: .35 }, seg(t, dur * .5, dur * .7)), t + .2);
      shot(cam, t, [V(-1.35, 1.5, 2.55), V(0, .96, 0)], [V(-.7, 1.4, 2.35), V(0, .97, 0)], t / dur, { hand: .012 });
      return { ...BATH, focus: 2.45, blur: .7 }; } };
  },
  // 3. You: what the hell are you doing here
  wtf() {
    const b = bathroom({ tubX: .36, moonR: .4 }), { s, cam, moon, sp } = b, h = person(s, HERO, -.6, -.62, .28);
    const brush = new THREE.Group(); E.box(.03, .3, .03, '#4fd0c0', 0, 0, 0, brush); E.box(.06, .07, .05, '#ffffff', 0, .17, .01, brush); h.fR.add(brush); brush.position.set(0, -h.fR.userData.L - .07, .06); brush.rotation.x = 1.2;
    return { scene: s, cam, draw(t, dur, line) { b.tick(t + 9); sp.tick(t, .9); bob(moon, t, .95); moon.shine(1, 2.6);
      const j = back(seg(t, .12, .42)); h.at(-.6 - .08 * j, -.62, .28);
      const gesture = seg(t, 1.25, 1.55);
      h.setPose(mix(mix(pose.idle(t), { zL: 1.5, zR: 1.35, eL: 1.3, eR: 1.3, aL: .5, aR: .5, lean: -.2, hx: .02, y: .02, lL: .2, lR: -.1 }, j), { aL: .9, eL: .7, zL: .55, aR: .5, eR: 1.1, zR: .3, lean: .12, hx: .12, hy: .28 }, gesture));
      h.setFace(mixMood(mixMood(mood.neutral, mood.shock, seg(t, .08, .3)), { brow: .45, tilt: -.25, mouth: .35, open: 1.2, lookX: .7, lookY: -.3 }, gesture), t + 1);
      moon.rotation.y = -.35; moon.setFace({ ...PEEVED, lookX: -.7, lookY: .35 }, t + 1.9);
      shot(cam, t, [V(.15, 1.95, 4.9), V(-.14, 1.08, -.2)], [V(-.05, 1.8, 4.35), V(-.14, 1.12, -.2)], t / dur, { hand: .016 });
      return { ...BATH, focus: 4.6, blur: .3, capY: .76 }; } };
  },
  // 4. Outside the sky is empty and the whole town is shouting
  window() {
    const l = lane(), { s, cam, sk } = l; const ring = E.skyRing(1.9); ring.position.set(0, 11.4, -20); s.add(ring);
    const P = [[0, -.85, .2], [1, .8, .0], [2, .05, -1.5], [3, -1.65, -1.9], [4, 1.7, -2.3]].map(([i, x, z], n) => ({ p: person(s, FOLK[i], x, z, -x * .18), n }));
    return { scene: s, cam, draw(t, dur) { sk.u.time.value = t; ring.rotation.z = t * .12; ring.scale.setScalar(1 + Math.sin(t * 5) * .035);
      for (const { p, n } of P) { const point = { ...pose.idle(t, n), aL: 2.5 + Math.sin(t * 9 + n) * .12, zL: .2, eL: .1, hx: -.25, hy: Math.sin(t * 2 + n) * .25 }; p.setPose(n % 2 ? pose.cheer(t, n * 1.7) : point); p.setFace({ mouth: .7 + Math.abs(Math.sin(t * 9 + n * 2)) * .3, brow: .7, tilt: .35, open: 1.35, smile: -.3 }, t + n * .6); }
      shot(cam, t, [V(.25, 1.25, 5.3), V(0, 2.35, 0)], [V(-.15, 1.2, 4.8), V(0, 2.2, 0)], t / dur, { hand: .03 });
      return { ...NIGHT, focus: 6, blur: .12, capY: .8 }; } };
  },
  // 5. And she grumbles: not going back
  refuse() {
    const b = bathroom(), { s, cam, moon, sp } = b;
    return { scene: s, cam, draw(t, dur, line) { b.tick(t + 14); sp.tick(t, .25); bob(moon, t + 1, .95); moon.shine(.95, 2.4);
      const turn = back(seg(t, .55, 1.0)), no = seg(t, 1.1, 1.3) * (1 - seg(t, dur - .5, dur - .2));
      moon.rotation.y = .5 * turn + Math.sin(t * 13) * .14 * no;
      moon.setFace(mixMood({ ...GRUMPY, mouth: .2 }, { smile: -.85, brow: -.35, tilt: -.55, open: .12, mouth: .12 }, turn * (1 - seg(t, dur - .8, dur - .4))), t + 2.2);
      shot(cam, t, [V(.75, 1.75, 3.0), V(0, .94, 0)], [V(.3, 1.5, 2.55), V(0, .96, 0)], t / dur, { hand: .01 });
      return { ...BATH, focus: 2.55, blur: .65, ex: 1.05 }; } };
  },
  // 6. Nobody looks at her: everybody stares down
  why() {
    const l = lane(), { s, cam, sk } = l; const moon = moonAt(s, .95, 0, 5.1, -6); moon.lamp.distance = 14;
    const P = [[1, -.8, .3], [2, .75, -.2], [0, -.15, -1.7], [3, 1.5, -2.2], [5, -1.6, -2.5]].map(([i, x, z], n) => { const p = person(s, FOLK[i], x, z, 0); const ph = E.phone(); p.add(ph); ph.position.set(0, .8, .42); ph.rotation.x = -.6; const gl = new THREE.PointLight('#8fd0ff', .7, 1.3, 1.6); gl.position.set(0, 1.0, .5); p.add(gl); return { p, x, z, n }; });
    return { scene: s, cam, draw(t, dur, line) { sk.u.time.value = t;
      for (const { p, x, z, n } of P) { const w = pose.walk(t + n * .37, 1.25, .6); p.at(x + Math.sin(n * 2) * t * .03, z + t * .28, (n % 2 ? .25 : -.25)); p.setPose({ ...pose.phone(t), y: w.y, lL: w.lL, lR: w.lR, kL: w.kL, kR: w.kR }); p.setFace({ smile: -.05, open: .6, lookY: -1 }, t + n); }
      moon.position.y = 5.1 + Math.sin(t * 1.4) * .08; moon.shine(lerp(1, .7, seg(t, line(1), dur)), 6); moon.rotation.x = .28;
      moon.setFace(mixMood({ ...mood.sad, lookY: -.8 }, { ...mood.cry, tear: .8, lookY: -.7 }, seg(t, line(1) - .2, line(1) + .5)), t + .4);
      shot(cam, t, [V(.35, 1.45, 6.4), V(0, 2.15, -1)], [V(-.2, 1.4, 5.8), V(0, 2.1, -1)], t / dur, { hand: .022 });
      return { ...NIGHT, focus: 6.5, blur: .12, capY: .47 }; } };
  },
  // 7. She starts to fade
  fade() {
    const b = bathroom({ tubX: .34, moonR: .4 }), { s, cam, moon } = b, h = person(s, HERO, -.58, -.2, .55); E.rimLight(s, V(.8, .6, 3), '#b9d4ff', .9);
    return { scene: s, cam, draw(t, dur, line) { b.tick(t * .5); const k = seg(t, .3, line(1)), sw = seg(t, line(1) - .12, line(1) + .15);
      bob(moon, t * .5, lerp(.96, .87, k), .012); moon.shine(lerp(.95, .12, k) + Math.sin(t * 23) * .05 * k * (1 - seg(t, dur - .8, dur)), 2.6); b.drip.visible = false; b.dim(lerp(1, .42, k));
      moon.rotation.y = -.2; moon.rotation.z = -.14 * k; moon.setFace(mixMood({ ...mood.sad }, { smile: -.45, open: .14, brow: .2, tilt: .6 }, k), t + .1);
      h.setPose(mix(add(pose.kneel(t), { aL: -.2, hx: -.02, hy: .1 }), add(pose.kneel(t), { zL: 2.1, zR: 2.1, eL: 2.3, eR: 2.3, aL: .1, aR: -.2, hx: -.12, lean: -.25 }), sw));
      h.setFace(mixMood({ ...mood.sad, mouth: .2, lookX: .7, lookY: -.2 }, { ...mood.shock, tilt: .55, smile: -.6, lookX: .2 }, sw), t + 1.3);
      shot(cam, t, [V(-.1, 1.75, 4.6), V(-.14, .98, 0)], [V(-.15, 1.5, 3.85), V(-.14, 1.0, 0)], t / dur, { hand: .012 });
      return { ...BATH, focus: 4.0, blur: .45, ex: lerp(1.12, 1.18, k), sat: lerp(1.14, .72, k), vig: lerp(.34, .55, k), capY: .77 }; } };
  },
  // 8. Basin, moon, up to the roof
  carry() {
    const f = roof(), { s, cam, sk, mo } = f, h = person(s, HERO, 0, -2); const bs = E.basin(.33), moon = new Moon(.25); s.add(bs, moon);
    return { scene: s, cam, draw(t, dur) { sk.u.time.value = t; mo.tick(t); const z = -1.7 + t * .8, w = pose.walk(t, 2.1, .85); h.at(0, z, 0);
      h.setPose({ ...pose.carry(t), y: w.y, lL: w.lL, lR: w.lR, kL: w.kL, kR: w.kR, lean: .06, hx: .12, tilt: w.tilt });
      h.setFace({ brow: .35, tilt: .5, mouth: .35 + Math.abs(Math.sin(t * 6)) * .2, smile: -.3, open: 1.05, lookY: -.5 }, t + .8);
      bs.position.set(0, .66 + w.y, z + .46); moon.position.set(0, .8 + w.y + Math.sin(t * 11) * .012, z + .46); moon.rotation.x = -.15; moon.shine(.25, 2.2); moon.setFace({ smile: -.3, open: .35, tilt: .55, brow: .2 }, t + .3);
      shot(cam, t, [V(.55, 2.05, z + 3.9), V(0, .98, z)], [V(-.3, 1.95, z + 3.5), V(0, 1.0, z)], t / dur, { hand: .035 });
      return { ...NIGHT, focus: 3.5, blur: .7, capY: .76 }; } };
  },
  // 9. You sit beside her and just look
  watch() {
    const f = roof(), { s, cam, sk, mo } = f, h = person(s, HERO, -.52, -.1, .38); const bs = E.basin(.38); bs.position.set(.42, .2, .15); s.add(bs); const moon = moonAt(s, .3, .42, .43, .15);
    return { scene: s, cam, draw(t, dur, line) { sk.u.time.value = t; mo.tick(t + 6); const k = seg(t, line(1) + .2, line(1) + 1.4), sm = seg(t, line(1) + .5, line(1) + 1.2);
      h.setPose(add(pose.sit(t), { hx: -.42, lean: -.14, hy: .26 * seg(t, .1, .8), tilt: -.05, aL: -.15 }));
      h.setFace(mixMood({ ...mood.sad, lookX: .6, lookY: -.3 }, { ...mood.tender, lookX: .7, lookY: -.45, blush: .6 }, seg(t, line(1), line(1) + .7)), t + 2);
      moon.shine(lerp(.18, .72, k), 4); moon.rotation.y = lerp(.1, -.55, sm); moon.position.y = .43 + .05 * k;
      moon.setFace(mixMood({ smile: -.4, open: .2, tilt: .55 }, { smile: .45, open: 1.15, brow: .45, lookX: -.7, lookY: .5, blush: .7 }, sm), t + .7);
      shot(cam, t, [V(.35, 1.2, 4.4), V(-.06, .72, 0)], [V(.05, 1.02, 3.55), V(-.06, .74, 0)], t / dur, { hand: .012 });
      return { ...NIGHT, focus: 3.8, blur: .65, capY: .76 }; } };
  },
  // 10. The neighbour comes out, then the whole yard
  yard() {
    const f = roof(), { s, cam, sk, mo } = f, h = person(s, HERO, -.38, .3, .3); const crate = E.box(.55, .34, .55, '#c98d5a', .25, .17, .75, s); void crate; const bs = E.basin(.38); bs.position.set(.25, .45, .75); s.add(bs); const moon = moonAt(s, .3, .25, .7, .75);
    const P = yardPeople(s);
    return { scene: s, cam, draw(t, dur, line) { sk.u.time.value = t; mo.tick(t + 2); const l2 = line(1);
      h.setPose(add(pose.sit(t), { hx: -.5, lean: -.18, hy: .2 })); h.setFace({ ...mood.tender, lookX: .6, lookY: -.2 }, t + 2);
      P.forEach(({ p, x, z, stand, i }, n) => { const a = n === 0 ? .1 : l2 - .15 + (n - 1) * .13, q = seg(t, a, a + .55); p.visible = t > a; const side = x < 0 ? -1 : 1; p.at(x + side * (1 - q) * 1.6, z - (1 - q) * .3, -x * .14);
        const done = stand ? add(pose.idle(t, i), { hx: .16, tilt: side * .04 }) : add(pose.sit(t + i), { hx: -.05, hy: -side * .15 }); p.setPose(mix(pose.walk(t + n, 1.9, .8), done, seg(t, a + .4, a + .75))); p.setFace(mixMood(mood.neutral, { ...mood.tender, lookX: -side * .4, lookY: -.5 }, q), t + i * .8); });
      const k = seg(t, l2, dur); moon.shine(.72 + .2 * k, 4.5); moon.setFace({ smile: .5 + .4 * k, open: 1.2, brow: .6, mouth: .3 * k, blush: .5 + .5 * k, lookY: .2 }, t + 1.4);
      shot(cam, t, [V(-.5, 2.1, 4.4), V(-.15, .8, .2)], [V(.1, 3.0, 6.1), V(0, .85, -.6)], clamp(.5 * seg(t, .1, .9) + .5 * seg(t, l2 - .3, l2 + 1.1)), { hand: .014 });
      return { ...NIGHT, focus: 5.4, blur: .2, capY: .8 }; } };
  },
  // 11. She blushes, puffs up and flies
  rise() {
    const f = roof(), { s, cam, sk, mo, amb, sun } = f, h = person(s, HERO, -.5, .25, .3); E.box(.55, .34, .55, '#c98d5a', .2, .17, .6, s); const bs = E.basin(.38); bs.position.set(.2, .45, .6); s.add(bs); const moon = moonAt(s, .3, .2, .7, .6);
    const P = yardPeople(s); const trail = E.motes(90, [.9, 2.4, .5], { col: '#ffe6a0', k: 4, size: .03, rise: -.9, sway: .1 }); s.add(trail); const burst = E.splash(80, { col: '#ffe08a', size: .03, radius: .15, up: 3.0, out: 1.2 }); s.add(burst);
    return { scene: s, cam, draw(t, dur, line) { sk.u.time.value = t; mo.tick(t + 4); const go = line(1) - 1.15, u = ease(clamp((t - go) / 1.9)), puff = back(seg(t, .45, go + .1)), l2 = line(1);
      const y = lerp(.72, 4.5, u), gr = 1 + .35 * puff + .75 * u; moon.position.set(lerp(.2, 0, u), y + Math.sin(t * 2.6) * .03, lerp(.6, -.4, u)); moon.scale.setScalar(gr); moon.rotation.z = Math.sin(t * 9) * .06 * (1 - u) * puff;
      moon.shine(1, 5 + 14 * u); moon.lamp.distance = 7 + 9 * u; moon.rotation.x = .25 * u; moon.setFace(u < .15 ? { smile: .6, blush: 1.3, squint: 1, mouth: .1 } : { smile: 1, mouth: .55, brow: .5, blush: 1.8, squint: t > l2 ? 1 : 0, lookY: -.5 }, t + .5);
      trail.tick(t); trail.visible = u > .04 && u < .995; trail.position.set(moon.position.x, y - 2.6, moon.position.z - .1); burst.position.set(.2, .75, .6); burst.tick(t, go);
      amb.intensity = 1.35 + .7 * u; sun.intensity = 1.9 + .8 * u;
      h.setPose(mix(add(pose.sit(t), { hx: -.45 - .1 * u, lean: -.18 }), add(pose.cheer(t, 0), { y: -.5, lean: .1, lL: 2.05, lR: 2.05, kL: 2.2, kR: 2.2, zL: -.5, zR: -.5 }), seg(t, l2, l2 + .4) * .6)); h.setFace(mixMood(mood.tender, mood.joy, u), t + 1);
      P.forEach(({ p, x, stand, i }, n) => { const side = x < 0 ? -1 : 1, cheer = seg(t, l2 + n * .07, l2 + .35 + n * .07); const base = stand ? add(pose.idle(t, i), { hx: .1 - .45 * u }) : add(pose.sit(t + i), { hx: -.05 - .4 * u }); p.setPose(mix(base, stand ? add(pose.cheer(t, i), { hx: -.1 }) : { ...pose.sit(t), zL: 2.2, zR: 2.2, aL: .1, aR: .1, eL: .3, eR: .3, hx: -.3 }, cheer)); p.setFace(mixMood({ ...mood.tender, lookY: u }, { ...mood.joy, mouth: .9 }, seg(t, go, l2)), t + i); });
      shot(cam, t, [V(.1, 2.5, 5.6), V(0, 1.0, -.2)], [V(0, 1.7, 7.4), V(0, 2.55, -.4)], seg(t, go - .1, go + 1.6), { hand: .014 });
      return { ...NIGHT, focus: lerp(5.4, 7.6, u), blur: .12, bloom: lerp(.2, .26, u), ex: lerp(1.2, 1.24, u), rays: .55 * u, rayCol: '#ffe0a0', rayPos: moon.position.clone(), capY: .82 }; } };
  },
  // 12. A week later: a knock. It is her, with a towel
  towel() {
    const s = new THREE.Scene(), cam = E.camera(40), g = new THREE.Group(), r = rng(5); s.background = C('#241a3a');
    for (let i = 0; i < 14; i++) E.box(.36, .1, 5, C('#b07a58').multiplyScalar(.85 + r() * .3), -2.4 + i * .37, -.055, .8, g);
    E.box(2.0, 4, .16, '#e6b9a0', -1.45, 2, -.75, g); E.box(1.5, 4, .16, '#e6b9a0', 1.75, 2, -.75, g); E.box(1.45, 1.6, .16, '#e6b9a0', .28, 3.05, -.75, g);
    for (const x of [-.47, 1.03]) E.box(.12, 2.3, .24, '#fbeeda', x, 1.15, -.72, g); E.box(1.62, .14, .24, '#fbeeda', .28, 2.3, -.72, g);
    E.box(5, .2, .08, '#a96a70', -2.0, .1, -.64, g);
    E.box(.5, .66, .05, '#c98d5a', -1.15, 1.9, -.65, g); E.box(.4, .56, .06, '#7fc4c0', -1.15, 1.9, -.645, g); E.ico(.09, 1, '#ffd166', -1.15, 1.98, -.6, g);
    E.box(.06, .06, .14, '#3a3048', -.8, 1.55, -.62, g); E.box(.3, .5, .1, '#4db6a0', -.8, 1.28, -.58, g);
    // landing and night behind the door
    E.box(3, .1, 2.4, '#6f6a98', .28, -.06, -2.0, g); E.box(3.4, 3.6, .1, '#39387a', .28, 1.8, -3.1, g); E.box(.8, 1.0, .05, E.glow('#27408a', 1), .65, 1.75, -3.02, g); E.box(.04, 1.0, .03, '#fbeeda', .65, 1.75, -2.98, g);
    for (const [x, y] of [[.42, 2.1], [.9, 1.95], [.5, 1.45], [.85, 1.55]]) E.ico(.016, 0, E.glow('#eaf0ff', 2), x, y, -2.97, g);
    s.add(E.bake(g, .03));
    const door = new THREE.Group(); door.position.set(-.4, 0, -.7); E.box(1.36, 2.2, .08, '#4f7f86', .68, 1.1, 0, door); for (const y of [.55, 1.55]) E.box(1.0, .7, .04, '#5f96a0', .68, y, .05, door); E.ico(.055, 1, '#ffd166', 1.18, 1.05, .1, door); s.add(door);
    const h = person(s, HERO, -.52, .1, .75), moon = moonAt(s, .36, .4, 1.14, -.3); const tw = towel(.36); moon.add(tw);
    E.sunLight(s, V(-.4, .8, .8), '#ffd9b0', 1.7, { target: V(0, 1, -.3), area: 4, res: 1024 }); E.ambient(s, '#b9c0ff', '#a9746a', 1.25); E.rimLight(s, V(2, 1.5, 3), '#ffe0d0', .8);
    const lp = new THREE.PointLight('#ffb870', 4, 7, 1.5); lp.position.set(-1.4, 2.5, .8); s.add(lp); const mo = E.motes(60, [2.6, 2.6, 1.6], { col: '#ffe6a0', k: 2.6, size: .014 }); mo.position.set(.3, .2, -.3); s.add(mo);
    return { scene: s, cam, draw(t, dur, line) { mo.tick(t); const open = back(seg(t, .55, 1.15)); door.rotation.y = 1.95 * open;
      const bump = Math.max(0, Math.sin(t * 29)) * .012 * (1 - seg(t, .6, .7)); door.position.z = -.7 + bump;
      moon.position.set(.42, 1.14 + Math.sin(t * 3) * .045, lerp(-1.3, -.3, seg(t, .75, 1.55))); moon.shine(.9, 3); moon.rotation.y = -.22;
      moon.setFace(mixMood({ smile: .7, brow: .4, open: 1.2, blush: .6 }, { smile: 1, mouth: .5, brow: .5, blush: 1.2, lookX: -.4 }, seg(t, line(1), line(1) + .4)), t + 1.6);
      const see = seg(t, .8, 1.15), sm = seg(t, line(1) + .3, line(1) + 1.0);
      h.setPose(mix(add(pose.idle(t), { aR: 1.1, eR: .5, zR: .35, hy: -.25 }), add(pose.idle(t), { zL: .35, zR: .35, eL: .7, eR: .7, hy: -.1, lean: -.05 }), see));
      h.setFace(mixMood(mixMood({ open: .5, brow: -.1 }, mood.shock, see), { ...mood.joy, lookX: .5 }, sm), t + 1);
      shot(cam, t, [V(.15, 1.55, 4.7), V(-.1, 1.14, -.2)], [V(0, 1.45, 3.9), V(-.1, 1.18, -.2)], t / dur, { hand: .012 });
      return { ...BATH, fog: '#2c2450', focus: 4.2, blur: .35, capY: .76 }; } };
  },
  // 13. Back in the bath: when did you last look at her
  ask() {
    const b = bathroom({ tubX: .34, moonR: .4 }), { s, cam, moon, sp } = b, h = person(s, HERO, -.66, -.15, .22); moon.add(towel(.4));
    E.cyl(.24, .24, .08, 10, '#c98d5a', -.66, .36, -.2, s); E.cyl(.06, .08, .34, 8, '#a96a50', -.66, .17, -.2, s);
    return { scene: s, cam, draw(t, dur, line) { b.tick(t + 20); b.drip.visible = false; sp.tick(t, .1); bob(moon, t, .95); moon.shine(1, 2.6); moon.rotation.y = -.12;
      h.setPose({ y: -.12, lean: .04, lL: 1.45, lR: 1.45, kL: 1.45, kR: 1.45, aL: .5, aR: .5, eL: .8, eR: .8, zL: .1, zR: .1, hy: lerp(.4, -.12, seg(t, .2, .8)), tilt: -.05, hz: .08 });
      h.setFace(mixMood({ ...mood.tender, lookX: .7 }, { ...mood.happy, blush: .6 }, seg(t, .3, .9)), t + 2.4);
      const wink = t > dur - 1.25 && t < dur - .45; moon.setFace({ smile: .85, brow: .35, open: 1.1, blush: 1.1, mouth: wink ? .35 : 0 }, t + 1);
      if (wink) { const e = moon.face.eyes[1]; e.g.visible = false; e.arc.visible = true; e.arc.position.copy(e.g.position); }
      shot(cam, t, [V(-.1, 1.85, 4.7), V(-.14, 1.04, 0)], [V(-.12, 1.6, 4.0), V(-.14, 1.06, 0)], t / dur, { hand: .012 });
      return { ...BATH, focus: 4.1, blur: .4, capY: .77 }; } };
  },
};
