// Episode 31: a snowman you invited to warm up is in your bed. His head keeps landing in your lap.
import * as E from './engine.js';
const { THREE, V, C, Person, Pear, Snowman, pose, mood, mix, mixMood, add, seg, ease, lerp, clamp, back, rng, wob, shot } = E;

const HERO = { top: '#5a8fd8', pants: '#6a5ab8', hair: '#8a3a26', skin: '#f2b896', shoes: '#f2b896', size: 1.04, seed: 57 };
const hero = (s, x = 0, z = 0, ry = 0, o = {}) => { const p = E.redEyes(new Person({ ...HERO, ...o })).at(x, z, ry); s.add(p); return p; };
const snowman = (s, x, y, z, size = 1, ry = 0) => { const q = new Snowman({ size }); q.position.set(x, y, z); q.rotation.y = ry; s.add(q); return q; };
const headTo = (q, w) => { q.updateMatrixWorld(true); q.head.position.copy(q.worldToLocal(w.clone())); };   // head at a world point
const INBED = { y: 0, lL: 1.55, lR: 1.55, kL: .06, kR: .06, oL: .1, oR: .1 };
const GRUMP = { smile: -.7, brow: -.3, tilt: -.7, open: 1.05 };
const bang = (t, a, k = 17) => t > a ? Math.exp(-(t - a) * 5) * Math.sin((t - a) * k) : 0;
const zed = (s) => [0, 1, 2].map(() => { const z = new THREE.Group(), m = E.glow('#ffffff', 1.3); E.box(.2, .04, .03, m, 0, .09, 0, z); E.box(.2, .04, .03, m, 0, -.09, 0, z); E.box(.24, .04, .03, m, 0, 0, 0, z).rotation.z = .75; z.traverse(o => { o.castShadow = false; }); s.add(z); return z; });
const scarfRing = (col = '#ff4f6d') => { const g = new THREE.Group(), m = E.mat(col, { roughness: .95 }); E.mesh(new THREE.TorusGeometry(.25, .075, 7, 16), m, 0, 0, 0, g).rotation.x = Math.PI / 2; const e = E.box(.13, .42, .06, m, .12, -.2, .27, g); e.rotation.z = .14; for (let i = 0; i < 3; i++) E.box(.025, .09, .03, '#fff1dc', .06 + i * .045, -.43, .27, g); return g; };

// ---------- the bedroom: a bright snowy morning ----------
function bedroom() {
  const s = new THREE.Scene(), cam = E.camera(42), g = new THREE.Group(), r = rng(31); s.background = C('#153a52');
  for (let i = 0; i < 18; i++) E.box(.5, .1, 8, C('#c98a58').multiplyScalar(.88 + r() * .24), -4.2 + i * .5, -.05, .8, g);
  E.box(10, 5, .14, '#2f9aa0', 0, 2.5, -1.75, g); for (let i = 0; i < 22; i++) E.box(.09, 5, .02, '#3fb0b0', -4.6 + i * .44, 2.5, -1.67, g);
  // headboard, frame, mattress, pillows
  E.box(2.35, 1.15, .14, '#a8603c', 0, .72, -1.18, g); for (const k of [-1, 1]) E.ico(.1, 1, '#d9965c', k * 1.14, 1.34, -1.18, g); E.box(2.35, .3, 2.7, '#a8603c', 0, .28, .22, g); E.box(2.25, .2, 2.62, '#fff6ea', 0, .5, .22, g);
  for (const x of [-.55, .55]) E.mesh(E.jitter(new THREE.BoxGeometry(.85, .28, .42, 3, 2, 2), .05, x * 10 + 9), '#fffaf2', x, .74, -.9, g);
  // window: a frosty pane with a white roof behind it
  E.box(1.05, 1.15, .06, '#fff1dc', -1.05, 2.55, -1.66, g); E.box(.92, 1.02, .04, E.glow('#bfe4ff', 1.05), -1.05, 2.55, -1.62, g); E.box(.92, .2, .02, E.glow('#ffffff', 1.1), -1.05, 2.13, -1.59, g); for (const [x, h] of [[-1.3, .34], [-.98, .48], [-.72, .28]]) { const c = E.mesh(new THREE.ConeGeometry(.14, h, 6), '#2f7a72', x, 2.2 + h / 2, -1.57, g); c.scale.z = .2; } E.box(.05, 1.02, .03, '#fff1dc', -1.05, 2.55, -1.56, g); E.box(.92, .05, .03, '#fff1dc', -1.05, 2.55, -1.56, g);
  for (const k of [-1, 1]) for (let i = 0; i < 3; i++) E.box(.1, 1.45, .07, i % 2 ? '#ffb347' : '#ff9a3c', -1.05 + k * (.6 + i * .09), 2.5, -1.56 + i % 2 * .04, g);
  E.box(.74, .92, .05, '#fff1dc', 1.05, 2.45, -1.65, g); E.box(.64, .82, .03, '#ff7a8a', 1.05, 2.45, -1.61, g); const pt = E.mesh(new THREE.ConeGeometry(.22, .44, 6), '#2f8a5a', 1.05, 2.42, -1.57, g); pt.scale.z = .15; E.ico(.05, 0, '#ffd23f', 1.05, 2.68, -1.56, g);
  E.box(.5, .6, .5, '#8a4a34', 1.6, .3, -1.1, g); E.cyl(.09, .11, .22, 9, '#ffd23f', 1.55, .71, -1.1, g);
  s.add(E.bake(g, .04));
  // the blanket and its folds cover the legs
  const bl = new THREE.Group(); s.add(bl); E.mesh(E.jitter(new THREE.BoxGeometry(2.34, .2, 1.45, 9, 1, 6), .045, 8), '#ff6f61', 0, .69, .86, bl); E.mesh(E.jitter(new THREE.BoxGeometry(2.36, .09, .24, 9, 1, 1), .03, 9), '#fff1dc', 0, .79, .17, bl); for (const k of [-1, 1]) E.box(.08, .42, 1.45, '#e85a50', k * 1.17, .47, .86, bl);
  for (let i = 0; i < 9; i++) { const d = E.cyl(.06, .06, .012, 8, '#ffd9a0', -.9 + (i % 3) * .9 + (Math.floor(i / 3) % 2) * .3, .8, .5 + Math.floor(i / 3) * .42, bl); d.castShadow = false; }
  const mo = E.motes(50, [4, 3, 2.4], { col: '#fff2c0', k: 2.2, size: .012, rise: .07 }); s.add(mo);
  E.sunLight(s, V(-.8, .85, .65), '#ffe0b0', 1.9, { target: V(0, 1, 0), area: 4 }); E.ambient(s, '#bfe0ff', '#c07a5a', 1.2); E.rimLight(s, V(.3, .5, 4), '#fff0e2', 1.05); E.rimLight(s, V(2.2, 1.2, -1), '#8fe8ff', 1.2);
  return { s, cam, tick(t) { mo.tick(t); } };
}
const MORNING = { fog: '#7ab8c8', fogSun: '#ffd9a0', fogD: .004, fogH: 0, sun: V(-.8, .7, .4), bloom: .2, bloomTh: 1, ex: 1.1, sat: 1.16, lift: '#0a1830', vig: .36 };
const BX = .44, HX0 = -.4, SY = .6, SS = .72;
const tuck = h => { h.sL.visible = h.sR.visible = false; return h; };   // feet stay under the blanket
const inBed = (w, ry = -.12) => { const h = tuck(hero(w.s, HX0, -.05, .1)); h.position.y = .17; const q = snowman(w.s, BX, SY, -.05, SS, ry); return { h, q }; };
const LAP = V(-.22, .9, .86), NECK = V(BX, SY + 1.8 * SS, -.05);

// ---------- the yard: pink morning, then a blue night ----------
function yard({ night = false } = {}) {
  const s = new THREE.Scene(), cam = E.camera(42), g = new THREE.Group(), r = rng(77);
  const sk = E.sky(night ? '#0a1650' : '#4a6cc8', night ? '#274a92' : '#f7a0b8', night ? '#6aa8c8' : '#ffe2b8', { sun: night ? V(.3, .4, -1) : V(.45, .2, -1), sunCol: night ? '#e8f4ff' : '#ffd9a0', disc: night ? .9975 : .9990, stars: night ? 1.5 : 0, glowK: night ? .4 : .8 }); s.add(sk);
  const te = E.terrain(50, 50, (x, z) => -.03 + Math.sin(x * .9) * Math.sin(z * .7) * .03 * Math.min(1, Math.abs(z) / 3), night ? '#8aa4e0' : '#eef2ff', night ? '#7890d0' : '#d8e2fa', 9); s.add(te);
  for (const [x, z, w, c, rf, sd] of [[-4.2, -10, 3.2, '#e8a07a', '#b8485a', 3], [.4, -12, 3.6, '#7ac0b8', '#4a5a9a', 5], [4.8, -10.5, 3, '#e8c070', '#a85048', 8]]) { const h = E.house({ w, h: 2.8, d: 2.4, wall: c, roof: rf, seed: sd, lit: night ? .85 : .2 }); h.position.set(x, 0, z); g.add(h); E.box(w + .5, .12, 2.9, '#f4f8ff', x, 2.86, z, g); }
  for (const [x, z, k] of [[-2.6, -5.5, 2.6], [2.8, -6.2, 3.1], [-5.5, -7, 3.4], [6, -7.5, 3]]) { const q = E.tree(Math.round(x * 3) + 40, { h: k, leaf: night ? '#2a7a86' : '#3f9a7a', kind: 'pine' }); q.position.set(x, 0, z); g.add(q); E.mesh(new THREE.ConeGeometry(k * .1, k * .13, 8), '#f4f8ff', x, k * 1.06, z, g); }
  for (let i = 0; i < 30; i++) { const x = (r() - .5) * 11, z = -r() * 7 - .2; if (Math.abs(x) < 1.6 && z > -3) continue; E.mesh(E.jitter(new THREE.IcosahedronGeometry(.18 + r() * .28, 1), .08, i), '#eef4ff', x, .02, z, g).scale.y = .5; }
  s.add(g);
  const snow = E.motes(260, [7, 4.5, 7], { col: '#ffffff', k: night ? 1.5 : 1.25, size: .016, rise: -.45, sway: .25 }); s.add(snow);
  if (night) { E.sunLight(s, V(.35, .8, .5), '#c0d0ff', 1.3, { target: V(0, .8, 0), area: 5 }); E.ambient(s, '#8aa0ff', '#5a4a8a', 1.15); E.rimLight(s, V(.3, .5, 4), '#ffe2cc', 1.15); E.rimLight(s, V(-2, 1, -2), '#7dffea', 1.6); const p = new THREE.PointLight('#ffae55', 7, 7, 1.4); p.position.set(-1.5, 1.6, .8); s.add(p); const ln = E.lantern(); ln.position.set(-1.05, .18, -.35); ln.light.intensity = 0; ln.light.castShadow = false; s.add(ln); }
  else { E.sunLight(s, V(-.7, .7, .6), '#ffd8b0', 1.55, { target: V(0, .8, 0), area: 5 }); E.ambient(s, '#c0ccff', '#c89aa8', 1.05); E.rimLight(s, V(.3, .5, 4), '#fff0e6', .8); E.rimLight(s, V(2, .9, -2), '#ff9ac0', 1.7); }
  return { s, cam, sk, tick(t) { sk.u.time.value = t; snow.tick(t); } };
}
const DAY = { fog: '#e8b8d0', fogSun: '#ffe0b8', fogD: .012, fogH: .02, skyFog: .4, sun: V(.45, .2, -1), bloom: .16, bloomTh: 1.1, ex: 1.0, sat: 1.18, lift: '#0c1234', vig: .34 };
const NIGHT = { fog: '#27407a', fogSun: '#9ad8ff', fogD: .014, fogH: .02, skyFog: .4, sun: V(.3, .4, -1), bloom: .26, bloomTh: .95, ex: 1.14, sat: 1.16, lift: '#0a1240', vig: .4 };
const breath = s => { const p = [0, 1, 2, 3, 4].map(i => { const q = E.ico(.05, 1, new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: .5, depthWrite: false }), 0, 0, 0, s); q.castShadow = false; return q; }); return (t, at) => p.forEach((q, i) => { const u = (t * 1.3 + i / 5) % 1; q.position.set(at.x + u * .35 + Math.sin(i * 3) * .04, at.y + u * .15, at.z + u * .1); q.scale.setScalar(Math.max(.01, Math.sin(u * Math.PI) * (.6 + u))); }); };

// a resting place in a snowdrift, used by the last two scenes
function drift(w) {
  const bank = E.mesh(E.jitter(new THREE.IcosahedronGeometry(1, 3), .1, 4), '#dfe8ff', -.2, .05, -.85, w.s); bank.scale.set(1.25, .8, .55);
  const h = hero(w.s, -.34, -.05, .14); h.position.y = .03; const q = snowman(w.s, .48, 0, -.1, .78, -.22); const sc = scarfRing(); sc.position.set(0, 1.56, 0); q.add(sc);
  const cover = E.mesh(E.jitter(new THREE.IcosahedronGeometry(1, 2), .09, 14), '#eef4ff', -.3, .06, .72, w.s); cover.scale.set(.6, .24, .58);
  const POSE = { y: -.4, lean: -.28, lL: 1.45, lR: 1.55, kL: .2, kR: .3, oL: .16, oR: .14, aL: .35, aR: .3, zL: .5, zR: .45, eL: .7, eR: .8 };
  return { h, q, POSE };
}

export const scenes = {
  // 1. A snowman's head drops into your lap
  drop() {
    const w = bedroom(), { s, cam } = w, { h, q } = inBed(w), puff = E.splash(40, { col: '#ffffff', size: .028, radius: .18, up: 1.0, out: .9 }); s.add(puff);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); const u = clamp((t - .12) / .42), land = seg(t, .5, .56);
      const p = NECK.clone().lerp(LAP, u); p.y = lerp(NECK.y, LAP.y, u * u) + Math.sin(u * Math.PI) * .42 + bang(t, .54, 16) * .12; headTo(q, p); q.head.rotation.set(-.25 * land + Math.sin(t * 6) * .03, .1 * land, u * 6.283 + bang(t, .54) * .3);
      q.arm(0, .5 + Math.sin(t * 17) * .4 * land, .3).arm(1, .5 - Math.sin(t * 17) * .4 * land, .3);
      q.stone(mixMood({ smile: .5, brow: .2 }, { ...mood.shock, mouth: .6 + .4 * line.talk(t) }, seg(t, .05, .2)), t + .5, { lid: .1, red: 0, pupil: .75 });
      const j = back(seg(t, .48, .75)); h.setPose({ ...INBED, lean: .12 - .3 * j, hx: .28 - .15 * j, aL: .5 + .5 * j, aR: .5 + .5 * j, zL: .3 + .8 * j, zR: .3 + .8 * j, eL: 1.2, eR: 1.2, y: .05 * bang(t, .54) }); h.stone(mixMood({ smile: .2 }, { ...mood.shock, mouth: .85, lookY: -.9 }, seg(t, .4, .6)), t + 1.4, { lid: lerp(.6, .02, j), red: .15 * (1 - j), pupil: lerp(1, .6, j) });
      puff.position.set(LAP.x, LAP.y - .2, LAP.z); puff.tick(t, .52);
      shot(cam, t, [V(.28, 2.45, 4.7), V(.02, 1.16, 0)], [V(0, 2.4, 4.2), V(-.06, 1.04, .1)], t / dur, { hand: .03, roll: bang(t, .54, 22) * .05 });
      return { ...MORNING, focus: cam.position.z - .2, blur: .12, capY: .8 }; } };
  },
  // 2. What are you staring at? Put me back!
  yell() {
    const w = bedroom(), { s, cam } = w, { h, q } = inBed(w), sh = E.shout(9, .5); q.head.add(sh); sh.position.z = .1;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 2); const a = line.talk(t);
      const p = LAP.clone().add(V(.06, Math.abs(Math.sin(t * 9)) * .05 * a, .02)); headTo(q, p); q.head.rotation.set(-.3 - a * .12, .18 + Math.sin(t * 2.6) * .1, Math.sin(t * 19) * .07 * a);
      q.stone({ ...GRUMP, mouth: .08 + a * .95, lookY: .5 }, t + 1, { lid: [.2, .08], red: 0, pupil: .72 }); sh.tick(t, a * .85); q.arm(0, .3 + a * .7, .4).arm(1, .8 - a * .5, .4);
      h.setPose({ ...INBED, lean: -.04, hx: .34, hz: .08, aL: 1.0, aR: 1.0, zL: .55, zR: .55, eL: 1.3, eR: 1.3, y: a * .015 }); h.stone({ smile: -.3, mouth: .3, brow: .7, tilt: .4, open: 1.2, lookY: -.95 }, t + 2, { lid: .06, red: .12, pupil: .65 });
      shot(cam, t, [V(-.6, 2.35, 3.55), V(-.22, .98, .35)], [V(-.25, 2.25, 3.15), V(-.24, .98, .4)], t / dur, { hand: .03, roll: -.04 + a * .03 });
      return { ...MORNING, focus: 2.75, blur: .3, capY: .8 }; } };
  },
  // 3. You put it back. Upside down
  flip() {
    const w = bedroom(), { s, cam } = w, { h, q } = inBed(w, -.05);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 4); const up = ease(clamp(t / .65)), l2 = line(1), a = line.talk(t), mad = seg(t, l2 - .15, l2 + .1), an = NECK.clone().add(V(0, .17, 0));
      const p = LAP.clone().lerp(an, up); p.y += Math.sin(up * Math.PI) * .3 + bang(t, .66, 15) * .08; p.z += Math.sin(up * Math.PI) * .2; headTo(q, p); q.head.rotation.set(0, -.1, up * Math.PI + bang(t, .66) * .25 + Math.sin(t * 24) * .04 * a * mad);
      q.stone(mixMood({ smile: -.1, brow: .6, mouth: .25, open: 1.25 }, { ...GRUMP, mouth: .1 + a * .9 }, mad), t + .4, { lid: lerp(.04, .2, mad), red: 0, pupil: lerp(.7, .65, mad) }); q.arm(0, .2 + mad * (.6 + Math.sin(t * 16) * .35), .2).arm(1, .2 + mad * (.6 - Math.sin(t * 16) * .35), .2);
      const done = seg(t, .7, 1.0); h.setPose({ ...INBED, twist: .4 * up * (1 - done * .5), lean: .14 * (1 - done), aL: lerp(1.8, .45, done), aR: lerp(1.7, 1.0, done), zL: .2, zR: .2, eL: .4, eR: lerp(.4, 2.1, done), hz: .15 * done, hx: -.08 }); h.stone(mixMood({ smile: .9, brow: .4, mouth: .2 }, { smile: -.2, brow: .7, tilt: .5, mouth: .35, lookX: .8, open: 1.2 }, mad), t + .9, { lid: lerp(.4, .06, mad), red: .2, pupil: [.9, lerp(.9, .55, mad)] });
      shot(cam, t, [V(-.25, 1.9, 4.3), V(.02, 1.48, 0)], [V(.2, 1.95, 3.75), V(.12, 1.58, -.02)], seg(t, 0, dur * .85), { hand: .02, roll: .05 * mad });
      return { ...MORNING, focus: cam.position.z - .15, blur: .2, capY: .8 }; } };
  },
  // 4. And he is already leaking into the bed
  melt() {
    const w = bedroom(), { s, cam } = w, { h, q } = inBed(w), dr = E.drips(16, .3); q.head.add(dr); const water = E.mat('#5ac8ee', { roughness: .1, emissive: '#1a7aa8', emissiveIntensity: .35 }), pud = [[.42, .5, .5], [.1, .72, .34], [.55, .95, .28], [-.12, .5, .22]].map(([x, z, r], i) => { const c = E.cyl(r, r, .02, 12, water, x, .78 + i * .003, z, s); c.castShadow = false; return c; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 6); const k = seg(t, 0, dur), a = line.talk(t); q.melt(.15 + .5 * k); q.head.rotation.set(.12 * k, -.2, .22 * k + Math.sin(t * 3) * .05); dr.tick(t * 1.6);
      pud.forEach((c, i) => { c.scale.setScalar(Math.max(.01, seg(t, i * .18, i * .18 + 1.4))); }); q.arm(0, -.4 * k, .2).arm(1, -.55 * k, .2);
      q.stone({ smile: -.6, brow: .5, tilt: .7, mouth: .2 + .2 * Math.sin(t * 5), lookY: -.6, open: .9 }, t + 1, { lid: lerp(.15, .5, k), red: 0, pupil: .9 });
      h.setPose({ ...INBED, lean: .05, hx: .12, hy: .35, hz: -.05, aL: .9, aR: .9, zL: .9, zR: .9, eL: 1.9, eR: 1.9 }); h.stone({ smile: -.5, mouth: .12 + a * .8, brow: .7, tilt: .6, open: 1.2, lookX: .7, lookY: -.6 }, t + .3, { lid: .08, red: .12, pupil: .65 });
      shot(cam, t, [V(.15, 2.25, 4.4), V(.02, 1.22, .1)], [V(.0, 2.45, 3.9), V(.04, 1.12, .25)], t / dur, { hand: .02 });
      return { ...MORNING, focus: cam.position.z - .2, blur: .18, capY: .8 }; } };
  },
  // 5. PearMind, my snowman is melting
  call() {
    const w = bedroom(), { s, cam } = w, { h, q } = inBed(w), sweat = E.drips(10, .36); h.head.add(sweat); sweat.position.set(0, .4, 0);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 8); const a = line.talk(t); q.melt(.6); q.head.rotation.set(.15, -.45, .3); q.stone({ smile: -.6, brow: .5, tilt: .7, mouth: .1, lookX: -.6 }, t, { lid: .55, red: 0, pupil: .9 }); sweat.tick(t * 1.4);
      h.setPose({ ...INBED, lean: .16, hx: -.16 - a * .1, hz: Math.sin(t * 7) * .04, aL: 1.0 + Math.sin(t * 14) * .25, aR: 1.0 - Math.sin(t * 14) * .25, zL: 1.6, zR: 1.6, eL: 1.2, eR: 1.2 }); h.stone({ smile: -.5, mouth: .15 + a * .85, brow: .8, tilt: .5, open: 1.3 }, t + 1.7, { lid: .04, red: .12, pupil: .6 });
      shot(cam, t, [V(-.2, 1.55, 3.6), V(-.2, 1.42, 0)], [V(-.45, 1.6, 2.75), V(-.34, 1.48, 0)], t / dur, { hand: .045, roll: Math.sin(t * 11) * .015 * a });
      return { ...MORNING, focus: cam.position.z, blur: .3, capY: .8 }; } };
  },
  // 6. The pear sets a timer: three minutes and he is a puddle
  promo() {
    const w = bedroom(), { s, cam } = w, q = snowman(s, .5, SY, -.2, .66, -.3), h = tuck(hero(s, -.62, -.25, .35)); h.position.y = .17;
    const p = new Pear({ size: .82, eyes: 1.12 }); p.position.set(-.08, .76, .75); s.add(p);
    const clocks = ['3:00', '2:59', '2:58', '2:57'].map(x => { const c = E.sign(x, { w: 1.02, h: .48, bg: '#10331f', ink: '#7dffa0', size: .8 }); c.material = new THREE.MeshBasicMaterial({ map: c.material.map }); c.position.set(-.02, 2.16, -.3); s.add(c); return c; }); const frame = E.box(1.14, .6, .08, '#4dff7c', -.02, 2.16, -.37, s);
    const water = E.mat('#5ac8ee', { roughness: .1, emissive: '#1a7aa8', emissiveIntensity: .35 }), pud = E.cyl(.62, .62, .02, 16, water, .48, .775, .2, s); pud.castShadow = false;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 10); const a = line.talk(t), go = back(seg(t, .05, .35)), lz = line.word('лужа') || dur * .75, z = seg(t, lz - .1, lz + .15);
      clocks.forEach((c, i) => { c.visible = go > .05 && Math.min(3, Math.floor(t / .75)) === i; c.scale.setScalar(Math.max(.01, go * (1 + .06 * bang(t, i * .75)))); }); frame.scale.setScalar(Math.max(.01, go)); frame.visible = go > .05;
      p.hop(t, .35 + .4 * a, 6); p.rotation.y = .1 + Math.sin(t * 2) * .08 - .25 * z; p.leaf.rotation.z = .5 + Math.sin(t * 8) * .1 + .7 * seg(t, .1, .3) * (1 - seg(t, .8, 1.1));
      p.stone({ smile: .95, mouth: .08 + a * .9, brow: .35, blush: .5 }, t + 1.2, { lid: [.02, lerp(.06, .45, z)], red: 0, pupil: [.85, .95] });
      q.melt(.55 + .25 * t / dur); q.head.rotation.set(.1, -.1, .2 * (1 - z)); q.arm(0, -.3 + z * 1.2, .2).arm(1, -.4 + z * 1.3, .2); q.stone(mixMood({ smile: -.3, brow: .3, mouth: .1, lookX: -.7 }, { ...mood.shock, mouth: .8 }, z), t, { lid: lerp(.3, .02, z), red: 0, pupil: lerp(.9, .55, z) });
      h.setPose({ ...INBED, lean: .08, hy: .25, hx: .1, aL: .6, aR: .6, zL: .4, zR: .4, eL: 1.3, eR: 1.3 }); h.stone(mixMood({ smile: .2, brow: .4, mouth: .15, lookX: .5 }, { ...mood.scared, lookX: .6 }, z), t + 2, { lid: .12, red: .12, pupil: .7 });
      shot(cam, t, [V(.1, 2.1, 4.9), V(-.02, 1.55, .1)], [V(-.05, 1.95, 4.35), V(-.02, 1.5, .2)], t / dur, { hand: .012 });
      return { ...MORNING, focus: cam.position.z - .7, blur: .12, capY: .8, ad: seg(t, .1, .45) }; } };
  },
  // 7. You grab the head and run outside barefoot
  run() {
    const w = yard(), { s, cam } = w, h = hero(s, 0, 0, 0), q = snowman(s, 0, 0, 0, .66), dust = E.splash(60, { col: '#ffffff', size: .035, radius: .2, up: 1.3, out: 1.0 }); q.body.visible = false; s.add(dust);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); const z = lerp(-2.6, .7, ease(clamp(t / dur) * .9 + .05)), f = 3.1, b = Math.abs(Math.sin(t * f * Math.PI)); h.position.set(Math.sin(t * 3) * .1, 0, z);
      h.setPose({ ...pose.walk(t, f, 1.5), aL: 1.15, aR: 1.15, zL: .1, zR: .1, eL: .9, eR: .9, wL: -.3, wR: -.3, lean: .2, hx: -.15 }); h.stone({ ...mood.scared, mouth: .55 + .2 * b, tilt: .2 }, t, { lid: .12, red: .12, pupil: .7 });
      headTo(q, V(h.position.x + .06, .8 + b * .05, z + .6)); q.head.rotation.set(-.1 + Math.sin(t * 8) * .08, 0, Math.sin(t * 6.5) * .18); q.stone({ ...mood.shock, mouth: .7 }, t + 1, { lid: .03, red: 0, pupil: .6 });
      dust.position.set(h.position.x, .05, z - .25); dust.tick((t % .42), 0);
      shot(cam, t, [V(.5, 2.1, 4.2), V(0, 1.02, -.8)], [V(-.25, 2.05, 4.0), V(0, .98, .2)], t / dur, { hand: .05, roll: Math.sin(t * f * Math.PI) * .015 });
      return { ...DAY, focus: cam.position.z - z - .3, blur: .25, capY: .8 }; } };
  },
  // 8. Freezing, but you build him a new behind
  cold() {
    const w = yard(), { s, cam } = w, h = hero(s, -.42, .1, .5), br = breath(s), q = snowman(s, .42, 0, -.1, .8, -.25); q.head.visible = false; const parts = q.body.children.slice(); const q2 = snowman(s, -.1, 0, .75, .5, -.4); q2.body.visible = false;
    const puff = E.splash(50, { col: '#ffffff', size: .03, radius: .42, up: 1.2, out: .8 }); puff.position.set(.42, .2, -.1); s.add(puff);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 3); const a = line.talk(t), j = line.word('жоп') || dur * .75, l = Math.max(.6, line.word('лепишь') || dur * .5), bot = back(seg(t, l, l + .3)), mid = back(seg(t, j, j + .3)), sh = 1 - seg(t, l - .2, l + .1);
      parts.forEach((o, i) => { const k = i === 0 ? bot : mid; o.visible = k > .02; o.scale.setScalar(Math.max(.01, k)); }); puff.tick(t, t < j ? l : j);
      h.setPose(mix(pose.shiver(t), { ...pose.reach(t), aL: 1.3 + Math.sin(t * 13) * .25, aR: 1.3 - Math.sin(t * 13) * .25, lean: .28, hx: -.3, hy: -.25 }, seg(t, l - .15, l + .15) * (1 - seg(t, j + .5, j + .7)))); h.position.x = -.42 + Math.sin(t * 40) * .008 * sh;
      h.stone(mixMood({ smile: -.6, mouth: .1 + a * .7, brow: .2, tilt: .7, blush: 1 }, { smile: .8, mouth: .1 + a * .7, brow: .3, blush: 1 }, seg(t, j + .1, j + .4)), t + .7, { lid: .3, red: .12, pupil: .75 });
      br(t, V(-.18, 1.08, .72));
      headTo(q2, V(.04, .28, .7)); q2.head.rotation.set(-.3, -.5, .1); q2.stone({ smile: lerp(-.3, .5, mid), brow: .4, mouth: .2, lookX: .6, lookY: .5 }, t, { lid: .15, red: 0 });
      shot(cam, t, [V(-.15, 1.75, 4.0), V(-.06, .74, 0)], [V(.15, 1.85, 4.4), V(.02, .74, 0)], t / dur, { hand: .025 });
      return { ...DAY, focus: cam.position.z - .2, blur: .22, capY: .8 }; } };
  },
  // 9. And who yelled at me yesterday: come in and warm up?
  why() {
    const w = yard(), { s, cam } = w, q = snowman(s, .26, 0, .1, 1.0, -.08), h = hero(s, -.47, .42, .7), sh = E.shout(9, .52); q.head.add(sh); sh.position.z = .1;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 6); const a = line.talk(t), pt = back(seg(t, .2, .5)); q.head.rotation.set(.12 + a * .12, -.35 + Math.sin(t * 2) * .06, Math.sin(t * 9) * .04 * a); q.head.position.y = q.neck.y + Math.abs(Math.sin(t * 8)) * .06 * a;
      q.arm(0, lerp(.1, -.45 + a * .15, pt), lerp(0, .7, pt)).arm(1, .9 + Math.sin(t * 7) * .2, .2); q.stone({ ...GRUMP, mouth: .08 + a * .95, lookX: -.5, lookY: -.4 }, t + 1, { lid: [.12, .26], red: 0, pupil: .75 }); sh.tick(t, a * .8);
      h.setPose(add(pose.shiver(t), { lean: -.25, hx: -.45 })); h.stone({ smile: -.2, mouth: .3, brow: .8, tilt: .4, open: 1.2, lookX: .5, lookY: .8, blush: 1 }, t + 2.3, { lid: .08, red: .12, pupil: .7 });
      shot(cam, t, [V(-.3, 1.15, 4.8), V(-.06, 1.45, 0)], [V(.02, 1.3, 4.1), V(0, 1.58, .1)], t / dur, { hand: .03, roll: .03 * a });
      return { ...DAY, focus: cam.position.z - .3, blur: .22, capY: .8 }; } };
  },
  // 10. Yesterday night: it was you
  memory() {
    const w = yard({ night: true }), { s, cam } = w, q = snowman(s, .46, 0, -.15, .86, -.35), h = hero(s, -.42, .2, .35, { scarf: '#ff4f6d', top: '#e8603c' }); const sg = E.sign('ВЧЕРА', { w: .96, h: .36, bg: '#3a2450', ink: '#ffe2a8', size: .72 }); sg.material = new THREE.MeshBasicMaterial({ map: sg.material.map }); sg.position.set(0, 2.45, -.4); s.add(sg);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 9); const l2 = line(1), wk = seg(t, l2 - .1, l2 + .25), a = line.talk(t); sg.scale.setScalar(Math.max(.01, back(seg(t, .05, .35)))); sg.rotation.z = Math.sin(t * 2) * .04;
      h.setPose({ ...pose.beckon(t * 1.5), zL: 1.5, eL: .5 + Math.abs(Math.sin(t * 7)) * 1.0, tilt: Math.sin(t * 4) * .12, hy: .3, hx: -.1, lean: .08 }); h.stone({ smile: 1, mouth: .45 + .35 * Math.abs(Math.sin(t * 8)) * (1 - wk), brow: .5, blush: 1 }, t, { lid: [.35, .5], red: .12, pupil: .9 });
      q.head.rotation.set(0, -.2 * wk, .12 * (1 - wk)); q.arm(0, .1, 0).arm(1, .1 + wk * .6, 0); q.stone(mixMood({ smile: .2 }, { smile: .9, brow: .6, mouth: .35 }, wk), t + .6, { lid: lerp(.97, .05, wk), red: 0, pupil: .9 });
      shot(cam, t, [V(-.25, 1.55, 4.7), V(0, 1.45, 0)], [V(.1, 1.6, 4.0), V(.04, 1.5, 0)], t / dur, { hand: .012, roll: -.03 });
      return { ...NIGHT, focus: cam.position.z - .1, blur: .2, tint: '#ffe8d8', vig: .6, capY: .8 }; } };
  },
  // 11. You give him your scarf: now I am your guest
  scarf() {
    const w = yard(), { s, cam } = w, q = snowman(s, .4, 0, -.05, .86, -.3), h = hero(s, -.42, .15, .55), sc = scarfRing(); s.add(sc);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 12); const a = line.talk(t), go = ease(clamp((t - .35) / .7)), on = seg(t, 1.0, 1.25);
      h.updateMatrixWorld(true); const from = V(-.4, 1.2, .2), to = V(.4, 1.56 * .86, -.05); sc.position.copy(from).lerp(to, go); sc.position.y += Math.sin(go * Math.PI) * .75; sc.rotation.set(Math.sin(go * Math.PI) * .7, go * 6.283 - .1, 0); sc.scale.setScalar(lerp(.74, 1, go) * (1 + bang(t, 1.05) * .2));
      h.setPose(add(pose.idle(t), { aR: 1.6 * Math.sin(Math.PI * clamp(t / 1.3)), aL: .4 * Math.sin(Math.PI * clamp(t / 1.3)), lean: .1, hx: -.08, hy: .12, tilt: Math.sin(t * 2) * .03 })); h.stone({ smile: .85, mouth: .06 + a * .7, brow: .4, blush: 1, lookX: .5 }, t + 1, { lid: .18, red: .2, pupil: .95 });
      q.head.rotation.set(0, -.2, -.14 * on + Math.sin(t * 2.4) * .03); q.arm(0, on * .7, .3).arm(1, on * .7, .3); q.stone(mixMood({ smile: -.4, brow: .2, tilt: .3 }, { ...mood.tender, smile: 1, mouth: .3 }, on), t + .8, { lid: lerp(.1, .35, on), red: 0, pupil: 1 });
      shot(cam, t, [V(.3, 1.8, 4.6), V(0, 1.3, 0)], [V(-.1, 1.6, 3.9), V(.02, 1.34, 0)], t / dur, { hand: .012 });
      return { ...DAY, rays: .12, rayPos: V(20, 12, -40), rayCol: '#ffd9a0', focus: cam.position.z - .15, blur: .2, capY: .8 }; } };
  },
  // 12. And you lie down in a snowdrift. Just don't snore
  snooze() {
    const w = yard({ night: true }), { s, cam } = w, { h, q, POSE } = drift(w), Z = zed(s);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 15); const br = Math.sin(t * 2.4), l2 = line(1), wk = seg(t, l2 - .2, l2 + .1), a = line.talk(t), fall = back(seg(t, 0, .45));
      h.setPose({ ...POSE, lean: lerp(.15, -.28, fall) + br * .012, hx: -.08, hz: .26 * fall, hy: .08 }); h.stone({ smile: .6, mouth: .15 + .25 * (br * .5 + .5), brow: .25, tilt: .2, blush: 1 }, t, { lid: lerp(.5, .97, seg(t, .2, .8)), red: 0 });
      q.head.rotation.set(.1, -.4 * wk, .12 - .1 * wk); q.arm(0, -.65 + wk * .2, .1).arm(1, .1, .2); q.stone(mixMood({ smile: .7, brow: .2 }, { ...GRUMP, mouth: .08 + a * .9, lookX: -.8 }, wk), t + .5, { lid: [lerp(.97, .25, wk), .97 - .1 * wk], red: 0, pupil: .8 });
      Z.forEach((z, i) => { const u = (t * .5 + i / 3) % 1; z.position.set(-.72 + u * .1 + Math.sin(u * 7) * .06, 1.45 + u * .8, .2); z.scale.setScalar(Math.max(.01, (.4 + u * .7) * Math.sin(Math.PI * u))); });
      shot(cam, t, [V(.3, 1.9, 4.7), V(0, 1.05, 0)], [V(.0, 1.65, 4.1), V(.02, 1.08, 0)], t / dur, { hand: .008 });
      return { ...NIGHT, focus: cam.position.z - .1, blur: .15, capY: .8 }; } };
  },
  // 13. His head is in your lap again. Who did you invite yesterday?
  ask() {
    const w = yard({ night: true }), { s, cam } = w, { h, q, POSE } = drift(w), puff = E.splash(40, { col: '#ffffff', size: .028, radius: .18, up: 1.0, out: .9 }), p = new Pear({ size: .52, eyes: 1.12 }); p.position.set(.52, .3, .85); p.rotation.y = -.3; s.add(p, puff);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 18); const a = line.talk(t), u = clamp((t - .05) / .42), land = seg(t, .42, .5), lap = V(-.16, .56, .92), neck = V(.48, 1.8 * .78, -.1);
      const pt = neck.clone().lerp(lap, u); pt.y = lerp(neck.y, lap.y, u * u) + Math.sin(u * Math.PI) * .4 + bang(t, .47, 16) * .1; headTo(q, pt); q.head.rotation.set(-.3 * land, .08 * land, -u * 6.283 + bang(t, .47) * .3 + Math.sin(t * 2) * .05 * land);
      q.stone({ smile: .9, mouth: .12 + .1 * Math.sin(t * 3), brow: .4, blush: .7, lookY: .5 }, t + 1, { lid: [.08, t > dur - .9 && t < dur - .4 ? .97 : .2], red: 0, pupil: .95 }); q.arm(0, .3 + Math.sin(t * 3) * .15, .2).arm(1, .5, .2);
      const j = back(seg(t, .4, .65)); h.setPose({ ...POSE, lean: lerp(-.28, -.05, j), hx: .22 * j, aL: lerp(.35, 1.1, j), aR: lerp(.3, 1.1, j), eL: 1.1, eR: 1.1 }); h.stone(mixMood({ ...mood.shock, mouth: .6, lookY: -.9 }, { smile: .6, mouth: .1 + a * .8, brow: .5, blush: 1 }, seg(t, .9, 1.3)), t + 2, { lid: lerp(.95, .06, j), red: 0, pupil: .8 });
      puff.position.set(lap.x, lap.y - .2, lap.z); puff.tick(t, .45); p.hop(t, .45 * seg(t, dur * .45, dur * .55), 5); p.stone({ smile: .95, mouth: .4, brow: .3, blush: .5 }, t + 1.7, { lid: [.04, .12], red: 0, pupil: [.85, .95] });
      shot(cam, t, [V(.2, 2.65, 5.0), V(.02, .7, 0)], [V(-.05, 2.5, 4.6), V(.02, .7, .1)], t / dur, { hand: .012 });
      return { ...NIGHT, focus: cam.position.z - .5, blur: .1, capY: .8, ad: seg(t, dur * .42, dur * .42 + .35), adText: { y: .135 } }; } };
  },
};
