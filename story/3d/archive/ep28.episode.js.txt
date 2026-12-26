// Episode 28: your sofa runs away. Each scene: build() -> { scene, cam, draw(t, dur, line) -> look }.
import * as E from './engine.js';
const { THREE, V, C, Person, Sofa, pose, mood, mix, mixMood, add, seg, ease, lerp, clamp, back, rng, wob, shot } = E;

const HERO = { top: '#3fae8f', pants: '#5566a8', hair: '#b8562a', skin: '#efb591', shoes: '#ff5d73', size: 1.04, seed: 21 };
const KID = { top: '#ffd166', pants: '#4f8fc0', hair: '#c4622d', skin: '#f3bd9a', shoes: '#ff5d73', size: .66, seed: 21 };
const SOFA = '#d95c3c';

const person = (s, o, x = 0, z = 0, ry = 0) => { const p = new Person(o).at(x, z, ry); s.add(p); return p; };
// striped socks instead of shoes
function socks(p) { for (const sh of [p.sL, p.sR]) { sh.children.forEach(o => { if (o.isMesh && o.position.y < -.2) o.visible = false; }); for (let i = 0; i < 4; i++) E.cyl(.088, .088, .036, 9, i % 2 ? '#ff5d73' : '#fff6ea', 0, -.09 - i * .036, 0, sh); E.ico(.085, 1, '#ff5d73', 0, -.228, .015, sh); const toe = E.ico(.078, 1, '#fff6ea', 0, -.233, .085, sh); toe.scale.set(1, .85, 1.25); E.ico(.052, 1, '#ff5d73', 0, -.233, .165, sh); } return p; }
function sofa(s, x = 0, y = 0, z = 0, ry = 0) { const f = new Sofa({ col: SOFA }); f.position.set(x, y, z); f.rotation.y = ry; s.add(f); return f; }
function rider(f, x = -.55, z = .3) { const h = socks(new Person(HERO)); h.position.set(x, .39, z); f.body.add(h); return h; }
const RIDE = { lL: 1.5, lR: 1.5, kL: 1.15, kR: 1.15, oL: .22, oR: .22, lean: -.08 };
const DETERMINED = { smile: -.35, brow: -.25, tilt: -.55, open: 1.05, mouth: .5 };
const HURT = { smile: -.8, brow: .1, tilt: .65, open: .7, lookX: -.6, lookY: .3 };

// ---------- the night avenue ----------
function street({ top = '#06182e', mid = '#135a6e', low = '#e0707c', fog = '#2b5a70', warm = 1, seed = 4 } = {}) {
  const s = new THREE.Scene(), cam = E.camera(50), r = rng(seed);
  const sk = E.sky(top, mid, low, { sun: V(-.3, .12, -1), sunCol: '#ffb08a', disc: 1.1, stars: 1.1, glowK: .5 }); s.add(sk);
  const g = new THREE.Group(); E.box(5.6, .2, 120, '#3d4262', 0, -.11, -40, g); for (const x of [-4.3, 4.3]) { E.box(3, .26, 120, '#8b7f9e', x, -.09, -40, g); E.box(.14, .3, 120, '#cfc0c8', x > 0 ? 2.82 : -2.82, -.07, -40, g); } s.add(E.bake(g, .02));
  const L = 56, Z0 = -46, items = [], put = (o, x, z) => { o.position.set(x, o.position.y, z); s.add(o); items.push({ o, z }); };
  for (let i = 0; i < 18; i++) { const d = new THREE.Group(); const b = E.box(.12, .02, 1.3, E.glow('#ffe6a8', .9), 0, .012, 0, d); b.castShadow = false; put(d, 0, Z0 + i * L / 18); }
  const walls = ['#c98ea6', '#7fa9c4', '#d9a878', '#87b7a4', '#a78fc8', '#c4807a'];
  for (const k of [-1, 1]) for (let i = 0; i < 8; i++) { const q = E.house({ w: 4 + r(), h: 2.6 + r() * 2, d: 2.4, wall: walls[(i * 2 + (k > 0 ? 1 : 0)) % 6], roof: ['#4f4a86', '#8a4a66', '#34607a'][i % 3], lit: .7, seed: i * 2 + k + seed, floors: 2 }); q.rotation.y = -k * Math.PI / 2; put(q, k * (5.6 + r() * .5), Z0 + i * L / 8 + (k > 0 ? 2.5 : 0)); }
  for (let i = 0; i < 8; i++) { const k = i % 2 ? 1 : -1, l = E.lamp(1); if (i < 6) { const p = new THREE.PointLight('#ffb45c', 9, 8, 1.6); p.position.set(-k * .35, 2.6, .3); l.add(p); } put(l, k * 2.65, Z0 + 20 + i * 4.6); }
  E.sunLight(s, V(-.55, .8, .6), '#b9c6ff', 1.9, { target: V(0, 0, 0), area: 8 }); E.ambient(s, '#8fb6f0', '#8a5a70', 1.3); E.rimLight(s, V(.8, 1.0, 4), '#ffd6bc', 1.35 * warm); E.rimLight(s, V(-2, 2, -4), '#ff8fb0', 1.6);
  const wind = E.rain(60, [7, 4, 8], { col: '#d8f0ff', speed: 0 }); wind.rotation.x = Math.PI / 2; s.add(wind);
  const tick = (t, dist) => { sk.u.time.value = t; for (const { o, z } of items) o.position.z = (((z - dist - Z0) % L) + L) % L + Z0; wind.position.set(0, 4 - ((t * 9) % 2), 1.6); };
  return { s, cam, tick };
}
const STREET = { fog: '#2b5a70', fogSun: '#ff9a8a', fogD: .022, fogH: .03, skyFog: .35, sun: V(-.3, .25, -1), bloom: .22, bloomTh: .85, ex: 1.18, sat: 1.15, lift: '#08182c', vig: .4 };

// ---------- home ----------
function room({ wall = '#f6cf8e', floor = '#b9774f', night = false } = {}) {
  const s = new THREE.Scene(), cam = E.camera(44), g = new THREE.Group(), r = rng(3); s.background = C(night ? '#1b1b42' : '#7a5a50');
  for (let i = 0; i < 18; i++) E.box(.38, .1, 6, C(floor).multiplyScalar(.85 + r() * .3), -3.2 + i * .39, -.055, 1, g);
  E.box(7, 4.6, .12, wall, 0, 2.3, -1.35, g); for (let i = 0; i < 16; i++) E.box(.08, 4.6, .02, C(wall).multiplyScalar(.9), -3 + i * .4, 2.3, -1.28, g);
  E.box(7, .22, .1, '#fbeeda', 0, .11, -1.26, g);
  // window
  E.box(1.15, 1.25, .08, '#fbeeda', .65, 2.45, -1.27, g); E.box(1.0, 1.1, .05, E.glow(night ? '#2c468f' : '#aee6ff', night ? 1 : 1.25), .65, 2.45, -1.23, g); E.box(.05, 1.1, .04, '#fbeeda', .65, 2.45, -1.19, g); E.box(1.0, .05, .04, '#fbeeda', .65, 2.45, -1.19, g);
  for (const x of [-.05, 1.35]) E.box(.3, 1.5, .1, '#4f9a94', x, 2.4, -1.18, g);
  // picture, shelf, plant
  E.box(.7, .55, .06, '#7a4a3a', -.85, 2.5, -1.25, g); E.box(.56, .42, .07, '#7fc4c0', -.85, 2.5, -1.245, g); E.ico(.08, 1, '#ffd166', -.95, 2.58, -1.2, g);
  E.cyl(.2, .15, .36, 8, '#d9735a', -1.75, .18, -.8, g); for (let i = 0; i < 7; i++) E.ico(.17, 0, i % 2 ? '#5fa86a' : '#3f8a5c', -1.75 + Math.sin(i * 2.4) * .18, .55 + i * .09, -.8 + Math.cos(i * 2.4) * .14, g);
  s.add(E.bake(g, .03));
  const rug = E.cyl(1.6, 1.6, .02, 24, night ? '#5a4a8a' : '#e8a34c', 0, .01, .1, s); rug.scale.z = .55; rug.castShadow = false;
  const lp = new THREE.PointLight('#ffb870', night ? 6 : 3, 7, 1.5); lp.position.set(-1.6, 2.3, .4); s.add(lp);
  E.sunLight(s, V(night ? -.3 : .6, .8, .7), night ? '#b4c2ff' : '#ffdcae', night ? 1.3 : 1.9, { target: V(0, .8, 0), area: 4, res: 1024 }); E.ambient(s, night ? '#8f9cf0' : '#fff0dc', '#a86a5a', night ? 1.15 : 1.15); E.rimLight(s, V(.6, 1.2, 4), night ? '#ffd0b0' : '#fff2e0', .9);
  const mo = E.motes(50, [3.4, 3, 1.6], { col: '#ffe6a0', k: 2.2, size: .012, rise: .06 }); mo.position.set(0, .2, .2); s.add(mo);
  return { s, cam, mo };
}
const HOME = { fog: '#8a6a60', fogSun: '#ffe0b0', fogD: .006, fogH: 0, sun: V(.6, .8, .7), bloom: .2, bloomTh: .95, ex: 1.1, sat: 1.14, lift: '#1c1020', vig: .34 };

// ---------- the dump in the rain ----------
function dump({ far = false } = {}) {
  const s = new THREE.Scene(), cam = E.camera(46), sk = E.sky('#1c1b4a', '#6a4a80', '#f0935c', { sun: V(.35, .1, -1), sunCol: '#ffb070', disc: 1.1, stars: .5, glowK: .7 }); s.add(sk);
  const g = new THREE.Group(), r = rng(27); E.box(90, .2, 90, '#6a5560', 0, -.12, -30, g);
  const cols = ['#4f7f8a', '#9a5a55', '#c9a15c', '#5d5a86', '#7a8a6a', '#b0b4bd'];
  const heap = (x, z, n, rad, h) => { for (let i = 0; i < n; i++) { const u = r(), a = r() * 6.3, q = rad * Math.sqrt(r()), y = h * (1 - q / rad) * u; const k = r(), c = cols[(r() * cols.length) | 0]; let o; if (k < .5) o = E.box(.25 + r() * .6, .18 + r() * .4, .25 + r() * .5, c, x + Math.cos(a) * q, y + .12, z + Math.sin(a) * q * .6, g); else if (k < .68) o = E.mesh(new THREE.TorusGeometry(.2 + r() * .1, .08, 6, 10), '#2e2a3c', x + Math.cos(a) * q, y + .2, z + Math.sin(a) * q * .6, g); else if (k < .85) o = E.cyl(.02, .02, .7 + r() * .7, 5, '#8a7a70', x + Math.cos(a) * q, y + .3, z + Math.sin(a) * q * .6, g); else o = E.ico(.18 + r() * .2, 0, c, x + Math.cos(a) * q, y + .1, z + Math.sin(a) * q * .6, g); o.rotation.set(r() * .8 - .4, r() * 3, r() * .8 - .4); } };
  heap(-3.3, -3.2, 80, 2.2, 1.9); heap(3.2, -3.8, 90, 2.4, 2.3); heap(.4, -8, 90, 3.2, 2.4); heap(-6, -9, 60, 3, 3); heap(7, -10, 60, 3, 3.2); heap(-2.6, .2, 14, .8, .4); heap(2.7, -.4, 16, .9, .5);
  E.box(.75, 1.6, .65, '#e6e2d8', 2.05, .8, -2.3, g).rotation.z = .12; E.box(.04, .5, .06, '#6a6670', 1.82, 1.0, -1.95, g); E.box(.7, .55, .6, '#7a6a5a', -2.1, .95, -2.4, g); E.box(.5, .38, .03, '#2a3450', -2.12, .97, -2.09, g);
  s.add(E.bake(g, .08));
  if (far) { const c = new THREE.Group(); for (let i = 0; i < 70; i++) { const x = (r() - .5) * 60, z = -14 - r() * 40, h = 1 + r() * 3.4, w = 1.4 + r() * 2; E.box(w, h, 1.6, ['#3d3a70', '#4a3f70', '#35466a'][i % 3], x, h / 2, z, c); for (let k = 0; k < 6; k++) if (r() < .65) E.box(.22, .3, .02, E.glow(r() < .8 ? '#ffc46b' : '#8fd8ff', 1.9), x + (k % 3 - 1) * w * .28, h - .4 - Math.floor(k / 3) * .55, z + .82, c); } for (let i = 0; i < 260; i++) E.box(.14, .05, .14, E.glow(r() < .7 ? '#ffc46b' : '#ff8fb0', 2.2), (r() - .5) * 50, .03, -4 - r() * 34, c); s.add(c); }
  const lamp = E.lamp(1); lamp.position.set(-1.9, 0, -1.3); s.add(lamp); const p = new THREE.PointLight('#ffb45c', 12, 9, 1.6); p.position.set(-1.5, 2.7, -.8); s.add(p);
  const sun = E.sunLight(s, V(-.4, .8, .7), '#ffcfb0', 1.8, { target: V(0, 0, 0), area: 7 }), amb = E.ambient(s, '#a8a8f8', '#8a5a60', 1.35); E.rimLight(s, V(.7, 1.1, 4), '#ffdcc8', 1.3); E.rimLight(s, V(2, 1.6, -4), '#ff9a6a', 1.8);
  const rn = E.rain(420, [9, 6, 9]); rn.position.set(0, 0, -1); s.add(rn);
  return { s, cam, sk, rn, sun, amb };
}
const DUMP = { fog: '#6a4a72', fogSun: '#ffa070', fogD: .022, fogH: .03, skyFog: .35, sun: V(.35, .2, -1), bloom: .2, bloomTh: .9, ex: 1.18, sat: 1.1, lift: '#160e2c', vig: .42 };

export const scenes = {
  // 1. Your sofa gallops down the avenue
  run() {
    const w = street(), { s, cam } = w, f = sofa(s), h = rider(f);
    return { scene: s, cam, draw(t, dur) { w.tick(t, t * 7.5); f.gait(t, 1, 11); f.rotation.y = Math.sin(t * 2.3) * .09; f.position.x = Math.sin(t * 1.7) * .12;
      h.setPose({ ...RIDE, y: Math.abs(Math.sin(t * 11 + .7)) * .08, zL: 1.7 + Math.sin(t * 13) * .5, zR: 1.6 - Math.sin(t * 13) * .5, eL: .5, eR: .5, lean: -.2 + Math.sin(t * 11) * .08, hy: Math.sin(t * 3) * .15 });
      h.setFace({ mouth: .85, brow: .75, tilt: .4, open: 1.4, smile: -.2 }, t + 1); f.setFace({ ...DETERMINED, mouth: .55 + Math.sin(t * 11) * .2 }, t + .9);
      shot(cam, t, [V(.9, 1.0, 5.5), V(.02, 1.1, 0)], [V(-.55, 1.6, 6.2), V(0, 1.15, 0)], t / dur, { hand: .05, roll: Math.sin(t * 5) * .015 });
      return { ...STREET, focus: cam.position.distanceTo(f.position) - .2, blur: .3, capY: .17 }; } };
  },
  // 2. And you are on it in just your socks
  socks() {
    const w = street(), { s, cam } = w, f = sofa(s), h = rider(f, -.4, .3); E.rimLight(s, V(-1, .6, 3), '#ffe8d8', .7);
    return { scene: s, cam, draw(t, dur) { w.tick(t + 3, t * 7.5 + 11); f.gait(t + .4, .7, 10);
      const k = seg(t, .1, .7), wig = Math.sin(t * 12) * .16;
      h.setPose({ ...RIDE, lL: 1.75 + wig * k, lR: 1.75 - wig * k, kL: .55, kR: .55, oL: .3, oR: .3, zL: .9, zR: .9, eL: .9, eR: .9, lean: -.3, hx: .3, tilt: Math.sin(t * 5) * .06 });
      h.setFace(mixMood({ ...mood.shock, lookY: -.9 }, { mouth: .3, smile: -.45, tilt: .5, brow: .4, open: 1.1 }, seg(t, dur * .55, dur * .75)), t + 2); f.setFace(DETERMINED, t + .2);
      shot(cam, t, [V(-.6, 1.5, 4.1), V(-.2, 1.22, .4)], [V(-.1, 1.65, 4.6), V(-.08, 1.25, .3)], t / dur, { hand: .03 });
      return { ...STREET, focus: 3.9, blur: .25, capY: .8 }; } };
  },
  // 3. You yell: stop, you are furniture
  yell() {
    const w = street(), { s, cam } = w, f = sofa(s), h = rider(f, -.55, .3);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 6, t * 7.5 + 23); f.gait(t + .2, 1, 11);
      const sh = Math.abs(Math.sin(t * 9));
      h.setPose({ ...RIDE, lean: .22 + sh * .1, hx: .1, aR: 1.0 + sh * .7, zR: .5, eR: .9, zL: 1.3, aL: .2, eL: .8, y: Math.abs(Math.sin(t * 11)) * .05 });
      h.setFace({ mouth: .35 + sh * .65, brow: -.15, tilt: -.45, open: 1.2, smile: -.45, lookY: -.3 }, t + 1.4); f.setFace({ ...DETERMINED, squint: seg(t, .4, .6) * (1 - seg(t, dur - .5, dur - .3)) }, t + 1.1);
      shot(cam, t, [V(.55, 2.0, 5.3), V(-.02, 1.22, .1)], [V(0, 1.8, 4.7), V(-.12, 1.26, .2)], t / dur, { hand: .06, roll: Math.sin(t * 6) * .02 });
      return { ...STREET, focus: 4.6, blur: .3, capY: .8 }; } };
  },
  // 4. It brakes and sniffs, hurt
  brake() {
    const w = street(), { s, cam } = w, f = sofa(s), h = rider(f);
    const dust = E.splash(90, { col: '#8a7aa0', size: .055, radius: .9, up: 1.0, out: 1.3 }); dust.position.set(0, .05, .2); s.add(dust);
    const puff = E.motes(26, [1.2, .5, .25], { col: '#f4f4ff', k: 1.3, size: .028, rise: .9, sway: .05 }); puff.position.set(.3, .55, .66); s.add(puff);
    return { scene: s, cam, draw(t, dur, line) { const stop = .5, d = t < stop ? 7.5 * (t - t * t / (2 * stop)) : 7.5 * stop / 2; w.tick(t + 9, d + 31); const k = 1 - seg(t, .15, stop);
      f.gait(t, k, 9); const tip = seg(t, .1, .4) * (1 - seg(t, .45, .9)); f.body.rotation.x += .2 * tip; const sniff = Math.max(0, Math.sin((t - .9) * 8)) * seg(t, .9, 1.1); f.body.scale.y = 1 + sniff * .035; dust.tick(t, .15);
      puff.tick(t); puff.visible = false;
      h.setPose(mix(mix({ ...RIDE, zL: 1.6, zR: 1.6 }, { ...RIDE, lean: .5, aL: 1.4, aR: 1.4, eL: .2, eR: .2, hx: -.3 }, tip), { ...RIDE, aL: .5, aR: .5, eL: .9, eR: .9, lean: .2, hx: .42, hy: .42 }, seg(t, .8, 1.3)));
      h.setFace(mixMood(mood.shock, { ...mood.sad, mouth: .15, lookX: .8, lookY: -.5 }, seg(t, .7, 1.2)), t + 1);
      f.setFace(mixMood({ ...DETERMINED, mouth: .1 }, HURT, seg(t, .55, 1.0)), t + 2.1);
      shot(cam, t, [V(-.6, 1.6, 6.0), V(0, 1.15, 0)], [V(.35, 1.3, 4.9), V(-.02, 1.08, 0)], seg(t, .1, dur * .85), { hand: .012 });
      return { ...STREET, focus: cam.position.distanceTo(f.position) - .35, blur: .4, sat: lerp(1.15, 1.0, seg(t, .8, 1.6)), capY: .17 }; } };
  },
  // 5. In the morning you ordered a new one, right in front of him
  order() {
    const w = room(), { s, cam, mo } = w, f = sofa(s, .35, 0, -.45), h = socks(person(s, HERO, -.72, .45, .35));
    const ph = E.phone(); h.fR.add(ph); ph.position.set(0, -h.fR.userData.L - .1, .05); ph.rotation.set(1.3, Math.PI, 0);
    const fresh = new Sofa({ col: '#eef2f6' }); fresh.head.visible = false; fresh.scale.setScalar(.27); s.add(fresh);
    const spark = E.motes(30, [.8, .6, .4], { col: '#ffffff', k: 3.5, size: .018, rise: .4, sway: .06 }); s.add(spark);
    return { scene: s, cam, draw(t, dur, line) { mo.tick(t); const l2 = line(1), pop = back(seg(t, .5, .95)), near = seg(t, l2 - .1, l2 + .4);
      h.setPose(add(pose.idle(t), { aR: 1.0, eR: 1.25, zR: .05, hx: .2 - .3 * pop, hy: .1, zL: .5 * pop, eL: 1.2 * pop }));
      h.setFace(mixMood({ smile: .5, lookY: -.8, open: .9 }, mood.joy, seg(t, .6, 1.0)), t + 2);
      fresh.visible = spark.visible = t > .5; fresh.position.set(-.45, 2.05 + Math.sin(t * 3) * .04, .2); fresh.rotation.y = t * 1.4; fresh.scale.setScalar(.27 * Math.max(.01, pop)); spark.position.set(-.45, 1.9, .3); spark.tick(t);
      f.setFace(mixMood(mixMood({ smile: .8, open: 1, brow: .2 }, { ...mood.shock, mouth: .35, lookX: -.8, lookY: .7 }, seg(t, .9, 1.3)), { ...HURT, lookX: -.8, lookY: .6, open: .9 }, near), t + 1.6);
      f.body.position.y = -.03 * seg(t, l2, l2 + .5);
      shot(cam, t, [V(.05, 1.85, 5.7), V(-.05, 1.28, -.1)], [V(.2, 1.7, 5.0), V(.0, 1.22, -.1)], t / dur, { hand: .012 });
      return { ...HOME, focus: 5.0, blur: .2, capY: .8 }; } };
  },
  // 6. He heard everything
  heard() {
    const w = room(), { s, cam, mo } = w, f = sofa(s, .35, 0, -.45), h = socks(person(s, HERO, -.72, .45, .35));
    return { scene: s, cam, draw(t, dur, line) { mo.tick(t + 2); const pan = seg(t, .85, 1.45);
      h.setPose(add(pose.idle(t), { zL: .9 * seg(t, .05, .3), zR: .9 * seg(t, .05, .3), eL: 1.9, eR: 1.9, hx: -.08, hy: .1 + .25 * seg(t, .5, .9) }));
      h.setFace({ ...mood.shock, lookX: .6 * seg(t, .5, .8), lookY: -.3 * seg(t, .5, .8) }, t + 2);
      f.setFace(mixMood({ ...HURT, lookX: -.4, lookY: .5 }, { ...mood.cry, tear: 1, open: .55, lookY: -.4 }, seg(t, 1.4, 2.1)), t + .9); f.body.position.y = -.035 * seg(t, 1.4, 2.0); f.body.rotation.z = Math.sin(t * 17) * .006 * seg(t, 1.6, 2.0);
      shot(cam, t, [V(-.45, 1.78, 3.1), V(-.7, 1.66, .45)], [V(.76, 1.12, 2.6), V(.72, .83, 0)], pan, { hand: .008 });
      return { ...HOME, focus: lerp(2.65, 2.4, pan), blur: .55, sat: lerp(1.14, .95, pan), capY: .8 }; } };
  },
  // 7. And now he walks to the dump by himself
  dump() {
    const w = dump(), { s, cam, sk, rn } = w, f = sofa(s);
    return { scene: s, cam, draw(t, dur) { sk.u.time.value = t; rn.tick(t); f.gait(t, .38, 4.2); f.position.set(lerp(-.45, .2, t / dur), 0, .1); f.rotation.y = .28; f.body.rotation.x += .07;
      f.setFace({ smile: -.75, tilt: .65, brow: .15, open: .28, lookY: -.8 }, t + .4);
      shot(cam, t, [V(.6, 2.1, 6.2), V(0, 1.1, -.2)], [V(.1, 1.45, 4.7), V(.02, .98, 0)], t / dur, { hand: .016 });
      return { ...DUMP, focus: cam.position.distanceTo(f.position) - .3, blur: .3, sat: .98, capY: .2 }; } };
  },
  // 8. Something rustles under the cushion
  rustle() {
    const w = dump(), { s, cam, sk, rn } = w, f = sofa(s), h = rider(f, .5, .2);
    const c = f.cush[0], card = new THREE.Group(); E.box(.34, .4, .015, E.glow('#fff4d8', 1.05), 0, 0, 0, card); E.box(.27, .26, .005, '#e8a860', 0, .04, .012, card); E.ico(.05, 1, '#ffd166', -.04, .07, .02, card); E.box(.14, .08, .006, SOFA, .02, -.04, .018, card); f.body.add(card);
    const gl = new THREE.PointLight('#ffd27a', 0, 3, 1.4); gl.position.set(-.45, 1.05, .25); f.body.add(gl); const mo = E.motes(46, [.8, 1.1, .5], { col: '#ffe2a0', k: 3.2, size: .016, rise: .25, sway: .08 }); mo.position.set(-.45, .85, .15); f.body.add(mo);
    return { scene: s, cam, draw(t, dur, line) { sk.u.time.value = t; rn.tick(t + 3); mo.tick(t);
      const jig = seg(t, .2, .4) * (1 - seg(t, .95, 1.1)), up = back(seg(t, 1.0, 1.45)), out = back(seg(t, 1.3, 1.95));
      c.position.set(-.46 - .06 * up, .77 + Math.abs(Math.sin(t * 24)) * .03 * jig + .16 * up, .1); c.rotation.z = Math.sin(t * 31) * .05 * jig + .55 * up;
      gl.intensity = 5 * up; mo.visible = t > 1.05; card.visible = t > 1.3; card.position.set(-.45, .82 + .5 * out + Math.sin(t * 3) * .015, .33); card.rotation.set(-.15, .15, Math.sin(t * 2) * .06 - .08); card.scale.setScalar(Math.max(.05, out * 1.45));
      h.setPose(mix({ lL: 1.6, lR: 1.6, kL: 2.5, kR: 2.5, oL: .25, oR: .25, aL: .4, aR: .4, eL: .8, eR: .8, hx: .2, hy: -.2 }, { lL: 1.6, lR: 1.6, kL: 2.5, kR: 2.5, oL: .25, oR: .25, lean: .2, tilt: .22, aR: 1.0, zR: .9, eR: .5, aL: .4, eL: .8, hx: .2, hy: -.5 }, seg(t, .6, 1.3)));
      h.setFace(mixMood({ ...mood.sad, lookX: -.7, lookY: -.5 }, { brow: .7, open: 1.35, mouth: .45, lookX: -.8, lookY: -.2 }, seg(t, .3, .7)), t + 1);
      f.setFace({ smile: -.3, open: .45, tilt: .5, lookX: -.8, lookY: .7 }, t + 2.4);
      shot(cam, t, [V(.25, 2.0, 5.4), V(-.02, 1.22, 0)], [V(-.25, 2.05, 4.6), V(-.08, 1.28, .05)], t / dur, { hand: .012 });
      return { ...DUMP, focus: cam.position.distanceTo(V(-.2, 1.3, .3)), blur: .4, capY: .17 }; } };
  },
  // 9. An old photo: you are little and build a fort out of him
  photo() {
    const w = room({ wall: '#ffd9a0', floor: '#c98a58' }), { s, cam, mo } = w, f = sofa(s, 0, 0, -.35), k = person(s, KID, -.38, 0, .12); k.position.set(-.45, .83, -.1);
    for (const [x, y, rz, w2] of [[-.93, 1.22, .24, .46], [-.02, 1.16, -.05, .34]]) { const c = E.box(w2, .46, .17, '#ffb46b', x, y, -.3, s); c.rotation.z = rz; E.ico(.04, 1, '#fff6ea', 0, 0, .1, c); }
    const tent = E.mesh(new THREE.ConeGeometry(.66, .86, 4, 1, true), E.mat('#4fb8a8', { side: THREE.DoubleSide }), .55, 1.46, -.45, s); tent.rotation.y = Math.PI / 4; tent.scale.z = .7;
    const door = E.mesh(new THREE.CircleGeometry(.26, 3), E.glow('#ffd58a', .8), .55, 1.24, -.1, s); door.rotation.z = Math.PI / 2; door.scale.set(1.2, .8, 1);
    E.cyl(.014, .014, .42, 5, '#8a6a50', .55, 2.05, -.45, s); const flag = E.box(.3, .18, .02, '#ff5d73', .7, 2.16, -.45, s);
    const frame = new THREE.Group(), pm = new THREE.MeshBasicMaterial({ color: '#f6ecd8', fog: false, depthTest: false }); for (const [bw, bh, x, y] of [[1, .045, 0, .478], [1, .17, 0, -.43], [.045, 1, -.482, 0], [.045, 1, .482, 0]]) { const q = new THREE.Mesh(new THREE.PlaneGeometry(bw, bh), pm); q.position.set(x, y, 0); q.renderOrder = 50; frame.add(q); } s.add(frame);
    return { scene: s, cam, draw(t, dur, line) { mo.tick(t + 5); const jump = Math.abs(Math.sin(t * 5.5));
      k.position.y = .83 + jump * .09; flag.rotation.y = Math.sin(t * 7) * .35; k.setPose({ aR: .5, zR: 1.4 + jump * .5, eR: .9, zL: 1.6 + Math.sin(t * 9) * .4, eL: .4, lL: .2 * jump, lR: -.1, kL: .4 * jump, hz: Math.sin(t * 2.7) * .1, y: 0 });
      k.setFace(mood.joy, t + 1); f.setFace({ smile: 1, mouth: .45, brow: .4, blush: 1, squint: t > 2.2 ? 1 : 0, lookX: -.6, lookY: .6 }, t + .5);
      shot(cam, t, [V(.4, 1.9, 5.3), V(.0, 1.22, -.3)], [V(-.2, 1.65, 4.6), V(-.02, 1.22, -.3)], t / dur, { hand: .008 });
      cam.updateMatrixWorld(); const d = .6, hh = d * Math.tan(cam.fov * Math.PI / 360); frame.position.copy(cam.position).add(V(0, 0, -d).applyQuaternion(cam.quaternion)); frame.quaternion.copy(cam.quaternion); frame.scale.set(hh * 2 * .5625, hh * 2, 1);
      return { ...HOME, focus: 4.6, blur: 0, tint: '#ffe9cc', sat: .94, ex: 1.14, vig: .42, ca: 0, capY: .2 }; } };
  },
  // 10. You hug the armrest: you fool, let's go home
  hug() {
    const w = dump(), { s, cam, sk, rn } = w, f = sofa(s), h = rider(f, -.7, .28);
    const hearts = E.motes(40, [1.6, 1.4, .5], { col: '#ffb4a0', k: 2.6, size: .022, rise: .22, sway: .08 }); hearts.position.set(-.2, .9, .5); s.add(hearts);
    return { scene: s, cam, draw(t, dur, line) { sk.u.time.value = t; rn.tick(t + 7); hearts.tick(t); const k = seg(t, .15, .8), sm = seg(t, dur * .6, dur * .85);
      h.setPose(mix({ ...RIDE, hx: .3 }, { ...RIDE, tilt: .34, lean: .06, aR: .6, zR: 1.15, eR: 1.0, aL: 1.15, zL: -.55, eL: .9, hz: .2, hx: .08 }, k));
      h.setFace(mixMood({ ...mood.sad, lookY: -.5 }, { smile: .65, brow: .25, tilt: .55, squint: 1, blush: 1, tear: .7 }, k), t + .6);
      f.setFace(mixMood({ ...mood.cry, tear: .8, lookX: -.7, open: .6 }, { smile: .85, brow: .5, tilt: .35, open: 1.15, lookX: -.7, lookY: .7, blush: 1.1, tear: .4 }, sm), t + 1.4); hearts.visible = sm > .2; f.body.position.y = .05 * back(sm);
      shot(cam, t, [V(.3, 1.75, 6.2), V(-.14, 1.24, 0)], [V(-.3, 1.7, 5.6), V(-.17, 1.28, .1)], t / dur, { hand: .012 });
      return { ...DUMP, fogSun: '#ffc890', focus: cam.position.distanceTo(f.position) - .35, blur: .45, ex: lerp(1.18, 1.25, sm), capY: .17 }; } };
  },
  // 11. He jumps and you are flying
  fly() {
    const w = dump({ far: true }), { s, cam, sk, rn, sun, amb } = w, f = sofa(s), h = rider(f, -.5, .3);
    const trail = E.motes(110, [1.6, 3.4, .7], { col: '#ffe6a0', k: 4, size: .032, rise: -.9, sway: .1 }); s.add(trail); const burst = E.splash(110, { col: '#b07a68', size: .018, radius: .9, up: 2.2, out: 1.6 }); burst.position.set(0, .1, 0); s.add(burst);
    return { scene: s, cam, draw(t, dur, line) { sk.u.time.value = t; const go = Math.max(.8, line(1) - .45), u = ease(clamp((t - go) / 1.7)), crouch = seg(t, .25, go - .15) * (1 - seg(t, go - .05, go + .12));
      const y = 7.5 * u + Math.sin(t * 3) * .12 * u; f.position.set(Math.sin(t * 1.6) * .15 * u, y, 0); f.gait(t, seg(t, go, go + .2), 9); f.body.scale.y = 1 - .2 * crouch; f.body.position.y -= .12 * crouch; f.rotation.z = Math.sin(t * 2.2) * .07 * u; f.rotation.x = -.12 * seg(t, go, go + .3) * (1 - seg(t, go + 1.1, go + 1.8));
      rn.tick(t); rn.visible = u < .25; burst.tick(t, go); trail.tick(t); trail.visible = u > .12; trail.position.set(f.position.x, y - 3.2, -.2); sun.intensity = 1.8 + .5 * u; sun.position.y = 40 * .6 + y; sun.target.position.y = y; amb.intensity = 1.35 + .35 * u;
      h.setPose(mix({ ...RIDE, aL: .5, aR: .5, eL: 1.2, eR: 1.2, lean: .15 }, { ...RIDE, zL: 2.45 + Math.sin(t * 8) * .25, zR: 2.45 - Math.sin(t * 8) * .25, eL: .3, eR: .3, lL: 1.55, lR: 1.55, kL: .8 + Math.sin(t * 7) * .3, kR: .8 - Math.sin(t * 7) * .3, hx: -.15 }, seg(t, go, go + .4)));
      h.setFace(mixMood({ brow: .7, open: 1.35, mouth: .2, lookY: -.4 }, { ...mood.joy, mouth: .95 }, seg(t, go, go + .3)), t + 1);
      f.setFace(mixMood({ smile: .5, brow: -.3, tilt: -.45, open: .9 }, { smile: 1, mouth: .8, brow: .6, blush: 1, open: 1.25 }, seg(t, go, go + .25)), t + .8);
      shot(cam, t, [V(.3, 1.7, 5.9), V(0, 1.18, 0)], [V(-.35, y + 2.6, 6.3), V(0, y + 1.0, 0)], seg(t, go - .05, go + .5), { hand: .02, roll: Math.sin(t * 1.8) * .05 * u });
      return { ...DUMP, fogD: lerp(.022, .008, u), focus: 6, blur: .12, ex: 1.22, sat: 1.18, bloom: lerp(.2, .26, u), capY: .17 }; } };
  },
  // 12. You cancelled the new one; this one gives you a ride every night
  nights() {
    const w = street({ top: '#0c1440', mid: '#3a3f8a', low: '#ffa070', fog: '#4a4a86', warm: 1.15, seed: 13 }), { s, cam } = w, f = sofa(s), h = rider(f, -.55, .3);
    const cup = E.mug('#ffd166'); h.fR.add(cup); cup.position.set(0, -h.fR.userData.L - .07, .09); const steam = E.motes(24, [.14, .5, .1], { col: '#c8c8e0', k: .9, size: .01, rise: .3, sway: .03 }); s.add(steam); const p = V(0, 0, 0);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 12, t * 3.2 + 5); f.gait(t, .42, 6); const sip = seg(t, .5, 1.0) * (1 - seg(t, 1.7, 2.2));
      h.setPose({ ...RIDE, lean: -.22, lL: 1.45, lR: 1.45, aR: .35 + .65 * sip, eR: 1.3 + .7 * sip, zR: .05 - .15 * sip, zL: 1.1, aL: -.2, eL: .7, hx: -.08, tilt: Math.sin(t * 3) * .03, hy: .18 * seg(t, 2.0, 2.6) });
      h.setFace(mixMood({ ...mood.tender, squint: 1 }, { ...mood.joy, mouth: .5 }, seg(t, line(1), line(1) + .5)), t + 2); f.setFace({ smile: .9, mouth: .2 + .15 * Math.sin(t * 6), brow: .4, open: 1.1, blush: .9, lookX: -.5 * seg(t, 2, 2.6), lookY: .5 * seg(t, 2, 2.6) }, t + 1);
      h.updateMatrixWorld(true); cup.getWorldPosition(p); steam.visible = false;
      shot(cam, t, [V(-.6, 1.8, 6.0), V(0, 1.22, 0)], [V(.5, 1.5, 5.2), V(0, 1.2, 0)], t / dur, { hand: .012 });
      return { ...STREET, fog: '#4a4a86', focus: cam.position.distanceTo(f.position) - .25, blur: .35, ex: 1.2, capY: .17 }; } };
  },
  // 13. What could you never throw away?
  ask() {
    const w = room({ wall: '#6a6ab8', floor: '#8a5a58', night: true }), { s, cam, mo } = w, f = sofa(s, .05, 0, -.3), h = rider(f, -.5, .28);
    return { scene: s, cam, draw(t, dur, line) { mo.tick(t + 9); const look = seg(t, .3, 1.0), br = Math.sin(t * 2.2);
      f.body.scale.y = 1 + br * .012; h.setPose({ ...RIDE, lean: -.2, zR: 1.0, aR: .2, eR: .5, aL: .7, eL: 1.1, tilt: .16 - .08 * look, hy: .25 * (1 - look), hx: -.05 });
      h.setFace(mixMood({ ...mood.tender, squint: 1 }, { ...mood.tender, open: 1.1 }, look), t + 2.4);
      const wink = t > dur - 1.15 && t < dur - .35; f.setFace(mixMood({ smile: .6, squint: 1, blush: .6 }, { smile: .85, brow: .35, open: 1.1, blush: .9 }, seg(t, dur - 1.7, dur - 1.45)), t + 1);
      if (wink) { const e = f.face.eyes[1]; e.g.visible = false; e.arc.visible = true; e.arc.position.copy(e.g.position); }
      shot(cam, t, [V(.35, 1.95, 5.5), V(-.05, 1.28, -.2)], [V(-.1, 1.65, 4.7), V(-.08, 1.24, -.2)], t / dur, { hand: .01 });
      return { ...HOME, fog: '#2c2c60', sun: V(-.3, .8, .7), lift: '#141040', focus: 4.4, blur: .3, ex: 1.14, capY: .2 }; } };
  },
};
