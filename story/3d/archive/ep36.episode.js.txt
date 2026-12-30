// Episode 36: the last sheet of the calendar bites your finger. Next year has not been delivered.
import * as E from './engine.js';
const { THREE, V, C, Person, Pear, CalendarPad, pose, mood, mix, mixMood, seg, ease, lerp, clamp, back, rng, shot } = E;

const HERO = { top: '#ff6a4d', pants: '#27335c', hair: '#23202f', skin: '#e9a47c', shoes: '#fff1dc', size: 1, seed: 61, glasses: true };
const MUM = { top: '#8a5ad0', pants: '#3a2a50', hair: '#d9d6e4', skin: '#efb590', style: 'long', size: 1, seed: 7, glasses: true, scarf: '#ffd23f' };
const mouth = (a, base = .06) => base + .94 * a;
const bang = (t, a, k = 17) => t > a ? Math.exp(-(t - a) * 5) * Math.sin((t - a) * k) : 0;
const world = (o, x, y, z) => { o.updateWorldMatrix(true, false); return o.localToWorld(V(x, y, z)); };
const TOP = .9;

const hero = (s, x = 0, z = -.3, ry = 0) => { const p = E.redEyes(new Person(HERO)).at(x, z, ry); s.add(p); return p; };
const eyes = (p, m, t, o = {}) => p.stone(m, t, { lid: .03, red: 0, pupil: 1.05, ...o });
const cal = (s, x, y, z, size = .7, o = {}) => { const c = new CalendarPad({ size, ...o }); c.position.set(x, y, z); s.add(c); return c; };
const pear = (s, x, y, z, size = .46, ry = 0) => { const p = new Pear({ size, eyes: 1.12 }); p.position.set(x, y, z); p.rotation.y = ry; s.add(p); return p; };

// your own arm, stretched from the shoulder to wherever the finger has to be
function finger(s) {
  const g = new THREE.Group(); s.add(g); const Y = V(0, 1, 0), sleeve = E.cyl(.062, .075, 1, 9, HERO.top, 0, 0, 0, g), cuff = E.cyl(.072, .072, .05, 9, '#b8402e', 0, 0, 0, g);
  const palm = E.ico(.072, 1, HERO.skin, 0, 0, 0, g), tip = E.cyl(.026, .03, 1, 8, HERO.skin, 0, 0, 0, g), end = E.ico(.028, 1, HERO.skin, 0, 0, 0, g);
  const lay = (m, a, b) => { const d = b.clone().sub(a), L = d.length(); m.position.copy(a).addScaledVector(d, .5); m.quaternion.setFromUnitVectors(Y, d.normalize()); m.scale.y = L; };
  const upper = E.cyl(.075, .08, 1, 9, HERO.top, 0, 0, 0, g), joint = E.ico(.075, 1, HERO.top, 0, 0, 0, g);
  g.to = (from, at, elbow) => { elbow = elbow || from.clone().lerp(at, .5); lay(upper, from, elbow); joint.position.copy(elbow); const d = at.clone().sub(elbow).normalize(), hand = at.clone().addScaledVector(d, -.17); lay(sleeve, elbow, hand); cuff.position.copy(hand).addScaledVector(d, -.05); cuff.quaternion.setFromUnitVectors(Y, d); palm.position.copy(hand); lay(tip, hand, at); end.position.copy(at); };
  g.traverse(o => { o.castShadow = false; }); return g;
}
const shoulder = h => world(h.tor, -.21, .37, .04);
const mouthOf = c => world(c.head, 0, -.155, .42);

// sparks of a firework
function firework(s, x, y, z, col, at, seed) {
  const r = rng(seed), n = 60, o = new THREE.InstancedMesh(new THREE.OctahedronGeometry(.022, 0), E.glow(col, 2.2), n), M = new THREE.Matrix4(); o.frustumCulled = false; s.add(o);
  const d = [...Array(n)].map(() => { const a = r() * 6.283, u = r() * 2 - 1, q = Math.sqrt(1 - u * u); return [Math.cos(a) * q, u, Math.sin(a) * q * .3, .5 + r() * .5]; });
  o.tick = t => { const k = (((t - at) % 1.5) + 1.5) % 1.5 / 1.2, on = t >= at && k < 1; d.forEach(([a, b, c, e], i) => { const q = (1 - (1 - clamp(k)) ** 3) * .62 * e, sc = on ? (1 - k) * (.6 + e) : 0; M.makeScale(sc, sc, sc).setPosition(x + a * q, y + b * q - k * k * .25, z + c * q); o.setMatrixAt(i, M); }); o.instanceMatrix.needsUpdate = true; };
  o.tick(0); return o;
}

// ---------- the study: teal wallpaper, a round window with a pink winter sunset, a little fir ----------
function study({ night = false, table = true } = {}) {
  const s = new THREE.Scene(), cam = E.camera(37), g = new THREE.Group(), r = rng(36); s.background = C(night ? '#1c2458' : '#2a8c8a');
  E.box(8, 5.4, .14, night ? '#2e4a7a' : '#2f9a94', 0, 2.5, -1.85, g);
  for (let i = 0; i < 15; i++) E.box(.09, 5, .02, night ? '#3a5a90' : '#45b0a6', -2.8 + i * .4, 2.5, -1.77, g);
  for (let i = 0; i < 40; i++) E.ico(.035, 0, '#ffd27a', -2.6 + (i % 8) * .74 + (i % 16 < 8 ? .2 : 0), 1.15 + Math.floor(i / 8) * .62, -1.74, g).scale.z = .25;
  // round window
  const WX = -.55, WY = 2.3; E.cyl(.68, .68, .06, 28, '#fff1dc', WX, WY, -1.73, g).rotation.x = Math.PI / 2;
  const sky = (rr, col, k, dz) => { const m = E.cyl(rr, rr, .02, 28, E.glow(col, k), WX, WY, dz, s); m.rotation.x = Math.PI / 2; m.castShadow = false; };
  sky(.6, night ? '#1a2668' : '#ff8a6a', night ? 1 : .95, -1.69); const sun = E.cyl(.17, .17, .02, 24, E.glow(night ? '#fff2c8' : '#ffd36a', 1.5), WX + .18, WY + (night ? .24 : -.1), -1.67, s); sun.rotation.x = Math.PI / 2; sun.castShadow = false;
  for (let i = 0; i < 7; i++) { const x = WX - .46 + i * .15, hh = .16 + r() * .24; E.box(.13, hh, .02, night ? '#0e1440' : '#7a3a72', x, WY - .5 + hh / 2, -1.65, g); for (let j = 0; j < 2; j++) if (r() < .7) E.box(.028, .035, .015, E.glow('#ffd97a', 1.6), x, WY - .44 + j * .09, -1.635, g); }
  E.box(.045, 1.2, .03, '#fff1dc', WX, WY, -1.62, g); E.box(1.2, .045, .03, '#fff1dc', WX, WY, -1.62, g); E.box(1.3, .08, .24, '#fff1dc', WX, WY - .68, -1.66, g);
  // shelf with books and a clock
  E.box(1.2, .06, .3, '#8a4f30', .95, 2.62, -1.64, g); ['#ff6a4d', '#ffd23f', '#5a7bf0', '#fff1dc', '#c05ab0', '#ffd23f'].forEach((c, i) => E.box(.09, .28 + (i % 3) * .05, .2, c, .48 + i * .1, 2.8 + (i % 3) * .025, -1.64, g));
  E.cyl(.16, .16, .06, 18, '#ffd23f', 1.35, 2.83, -1.62, g).rotation.x = Math.PI / 2; E.cyl(.125, .125, .065, 18, '#fff6e4', 1.35, 2.83, -1.61, g).rotation.x = Math.PI / 2; E.box(.016, .1, .02, '#2a1a2a', 1.35, 2.87, -1.57, g); E.box(.016, .075, .02, '#2a1a2a', 1.325, 2.85, -1.57, g).rotation.z = .8;
  // fir
  const fx = .92; E.cyl(.06, .08, .3, 6, '#6a4030', fx, .15, -1.25, g); for (let i = 0; i < 4; i++) E.mesh(E.jitter(new THREE.ConeGeometry(.52 - i * .09, .55, 9, 1), .05, 30 + i), C('#1f7a4a').offsetHSL(0, 0, i * .04), fx, .55 + i * .36, -1.25, g);
  s.add(E.bake(g, .05));
  const balls = []; for (let i = 0; i < 16; i++) { const u = i / 16, y = .5 + u * 1.35, rr = .46 * (1 - u * .8), a = i * 2.4, b = E.ico(.042, 1, E.glow(['#ff5d73', '#ffd23f', '#5dffd8', '#8a9bff'][i % 4], 2), fx + Math.sin(a) * rr, y, -1.25 + Math.cos(a) * rr, s); b.castShadow = false; balls.push(b); }
  const star = E.ico(.09, 0, E.glow('#ffe27a', 2.6), fx, 2.0, -1.25, s); star.castShadow = false;
  const gar = []; for (let i = 0; i < 17; i++) { const u = i / 16, b = E.ico(.034, 1, E.glow(['#ffd23f', '#ff7a9a', '#7dffea'][i % 3], 2.3), lerp(-1.7, 1.7, u), 3.22 - Math.abs(Math.sin(u * Math.PI * 2)) * .2, -1.66, s); b.castShadow = false; gar.push(b); }
  const snow = E.gust(46, V(WX, WY + .55, -1.6), V(WX, WY - .5, -1.6), { spread: .55, size: .011, speed: .2 }); s.add(snow);
  if (table) { const tb = new THREE.Group(); E.box(3.4, .1, 1.2, '#b86a42', 0, TOP - .05, .5, tb); E.box(3.4, .34, .05, '#86452c', 0, TOP - .27, 1.08, tb); s.add(E.bake(tb, .05)); }
  const mo = E.motes(44, [2.6, 2.4, 1.4], { col: night ? '#bfd0ff' : '#ffe2b0', k: 1.8, size: .011, rise: .07 }); s.add(mo);
  E.sunLight(s, V(-.6, .65, .65), night ? '#b8c4ff' : '#ffc89a', night ? 1.1 : 1.5, { target: V(0, 1.2, 0), area: 4 }); E.ambient(s, night ? '#b0b8ff' : '#fff0e0', night ? '#3a3a80' : '#7a4a6a', 1.12); E.rimLight(s, V(.3, .35, 4), '#fff2e6', 1.0); E.rimLight(s, V(2.2, 1.2, -.3), '#ff7a9a', 1.3); E.rimLight(s, V(-2.2, 1.4, -.3), '#5ae0d0', 1.0);
  const lamp = new THREE.PointLight('#ffc070', night ? 3.5 : 2, 4, 1.4); lamp.position.set(-1.0, 2.0, -.4); s.add(lamp);
  return { s, cam, tick(t) { mo.tick(t); snow.tick(t); balls.forEach((b, i) => b.scale.setScalar(.75 + .45 * Math.max(0, Math.sin(t * 3 + i * 1.9)))); gar.forEach((b, i) => b.scale.setScalar(.8 + .4 * Math.max(0, Math.sin(t * 4 + i * 2.1)))); star.rotation.y = t * 2; } };
}
const LOOK = { fog: '#3a7a80', fogSun: '#ffc0a0', fogD: .003, fogH: 0, sun: V(-.6, .65, .65), bloom: .22, bloomTh: 1.1, ex: 1.05, sat: 1.15, lift: '#0c1020', vig: .34, capY: .775 };
const NIGHT = { ...LOOK, fog: '#2a3470', fogSun: '#a0a8ff', ex: 1.14, lift: '#0a0c30' };

export const scenes = {
  // 1. Ouch! A calendar is biting you
  bite() {
    const w = study(), { s, cam } = w, h = hero(s, -.24, -.4), c = cal(s, .14, TOP, .45, .68), arm = finger(s); h.position.y = .56; h.aR.visible = false; c.rotation.y = -.12;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); const a = line.talk(t), yank = Math.sin(t * 9) * Math.exp(-(((t % .7) - .2) ** 2) * 30);
      const chomp = .72 + .28 * Math.sin(t * 15); c.position.x = .14 + yank * .05; c.rotation.z = yank * .1; c.hop(t, .35, 9);
      eyes(c, { smile: -.6, mouth: .3, brow: -.3, tilt: -.7, lookY: .3, open: 1.05 }, t + .7, { lid: .16, pupil: .75 }); c.bite(chomp); c.arm(0, .5 + Math.sin(t * 14) * .4, 1.3).arm(1, .5 - Math.sin(t * 14) * .4, 1.3);
      h.setPose({ ...pose.idle(t), lean: -.06 - yank * .1, hx: .12, hy: .05, aL: 1.1, zL: .9, eL: 1.3, tilt: yank * .07 }); h.stone({ ...mood.shock, mouth: mouth(a, .45), lookY: -1, lookX: .3 }, t + 1.1, { lid: .02, red: 0, pupil: .5 });
      s.updateMatrixWorld(true); arm.to(shoulder(h), mouthOf(c), V(-.45, 1.3, .55));
      shot(cam, t, [V(.2, 1.85, 3.15), V(0, 1.6, 0)], [V(.04, 1.88, 3.45), V(0, 1.6, 0)], t / dur, { hand: .02, roll: yank * .035 });
      return { ...LOOK, focus: cam.position.z - .45, blur: .14, capY: .115 }; } };
  },
  // 2. Don't tear me, I am the last one!
  beg() {
    const w = study(), { s, cam } = w, h = hero(s, -.4, -.6, .25), c = cal(s, .1, TOP, .55, .7); h.position.y = .82;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 2); const a = line.talk(t), last = line.word('я') || dur * .55, u = seg(t, last - .1, last + .15);
      c.hop(t, .2, 6); c.rotation.z = Math.sin(t * 5) * .04;
      eyes(c, mixMood({ smile: -.7, mouth: mouth(a, .1), brow: -.3, tilt: -.6, lookY: .7 }, { smile: -.8, mouth: mouth(a, .12), brow: .7, tilt: .9, tear: 1, lookY: .7 }, u), t + 1.4, { lid: lerp(.14, .02, u), pupil: lerp(.75, 1.35, u) });
      c.arm(0, 1.3 * u + .2, lerp(1.6, .3, u)).arm(1, 1.3 * u + .2, lerp(1.6, .3, u));
      h.setPose({ ...pose.idle(t), lean: .1, hx: .14, hy: .2, aL: .5, aR: .5 }); h.stone({ smile: -.1, mouth: .3, brow: .7, lookX: .5, lookY: -.8, open: 1.2 }, t + 2.2, { lid: .08, red: 0, pupil: .8 });
      shot(cam, t, [V(.12, 1.75, 3.9), V(0, 1.54, .2)], [V(-.04, 1.66, 3.5), V(0, 1.5, .3)], t / dur, { hand: .012 });
      return { ...LOOK, focus: cam.position.z - .65, blur: .24, capY: .8 }; } };
  },
  // 3. And behind me there is a hole: the year has not been delivered
  hole() {
    const w = study(), { s, cam } = w, h = hero(s, -.44, -.45, .3), c = cal(s, .12, TOP, .45, .64), wind = E.gust(80, V(1.2, 1.9, 1.2), V(.14, TOP + .42, .5), { spread: .7, col: '#bfe0ff', size: .012, speed: .9 }); s.add(wind); h.position.y = .76;
    const glowL = new THREE.PointLight('#6a7bff', 0, 3, 1.4); glowL.position.set(.14, 1.4, .75); s.add(glowL);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 4); const a = line.talk(t), up = seg(t, .1, .55), miss = line.word('год') || dur * .5, u = seg(t, miss - .1, miss + .15);
      c.lift(up * .98 + Math.sin(t * 9) * .02); c.swirl.rotation.z = -t * 3; wind.tick(t, up); glowL.intensity = 4 * up;
      eyes(c, { smile: -.5, mouth: .1, tilt: .8, lookY: -1 }, t, { lid: .1 }); c.arm(0, .3, 2.4).arm(1, .3, 2.4);
      h.setPose({ ...pose.idle(t), lean: .08 + u * .04, hx: .12, hy: .3, hz: -.1 * u, aL: .9, zL: .4 + u * .8, eL: 1.2, aR: .5 + u * .4, zR: .2 + u * .8, eR: 1.2 }); h.stone(mixMood({ smile: 0, mouth: .35, brow: .6, lookX: .8, lookY: -.6, open: 1.2 }, { ...mood.shock, mouth: .8, lookX: .2 }, u), t + .8, { lid: .02, red: 0, pupil: lerp(.9, .45, u) });
      shot(cam, t, [V(.35, 1.9, 4.2), V(0, 1.66, .1)], [V(.15, 1.8, 3.65), V(0, 1.6, .3)], t / dur, { hand: .025, roll: bang(t, miss, 18) * .05 });
      return { ...LOOK, ex: 1.0, focus: cam.position.z - .45, blur: .12, capY: .12, fogSun: '#a0a0ff' }; } };
  },
  // 4. Finish the old one first!
  deal() {
    const w = study(), { s, cam } = w, h = hero(s, -.32, -.45, .2), c = cal(s, .24, TOP, .5, .66); h.position.y = .52; c.rotation.y = -.2;
    const items = [0, 1, 2].map(() => new THREE.Group()); items.forEach(q => s.add(q));
    const db = items[0]; E.cyl(.022, .022, .22, 6, '#dfe6f0', 0, 0, 0, db).rotation.z = Math.PI / 2; for (const k of [-1, 1]) E.cyl(.08, .08, .06, 10, '#4a5ad0', k * .12, 0, 0, db).rotation.z = Math.PI / 2;
    const ph = items[1]; E.phone && ph.add(E.phone()); ph.children[0].scale.setScalar(1.5); ph.children[0].rotation.y = Math.PI;
    const bk = items[2]; E.box(.2, .26, .06, '#c05ab0', 0, 0, 0, bk); E.box(.17, .23, .065, '#fff6e4', .012, 0, 0, bk); E.box(.2, .26, .012, '#c05ab0', 0, 0, .036, bk);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 6); const a = line.talk(t);
      c.hop(t, .3 + a * .4, 8); eyes(c, { smile: .5, mouth: mouth(a, .08), brow: -.1, tilt: -.5, lookX: -.6, lookY: .5 }, t + .5, { lid: [.3, .08], pupil: .95 }); c.arm(0, .4, .7).arm(1, 1.4 + Math.sin(t * 9) * .3, 2.2);
      items.forEach((q, i) => { const u = back(seg(t, .15 + i * .22, .4 + i * .22)); q.visible = u > .01; q.position.set(-.34 + i * .34, 2.55 + Math.sin(t * 4 + i * 2) * .04 - (i === 1 ? -.06 : 0), 0); q.scale.setScalar(Math.max(.01, u)); q.rotation.y = Math.sin(t * 2 + i) * .5; });
      h.setPose({ ...pose.idle(t), hx: .04, hy: .18, aL: .6, zL: .3, eL: 1.6 }); h.stone({ smile: -.4, mouth: .1, brow: .2, tilt: .8, lookX: .7, lookY: Math.sin(t * 4) * .7 }, t + 1.5, { lid: .3, red: 0, pupil: 1 });
      shot(cam, t, [V(.1, 1.75, 4.1), V(0, 1.55, 0)], [V(-.08, 1.72, 3.8), V(0, 1.52, 0)], t / dur, { hand: .012 });
      return { ...LOOK, focus: cam.position.z - .4, blur: .1, capY: .79 }; } };
  },
  // 5. PearMind, I have done nothing all year!
  call() {
    const w = study(), { s, cam } = w, h = hero(s, -.16, -.35, .25), p = pear(s, .34, TOP, .5, .5, -.4), c = cal(s, -.48, TOP, .2, .4); c.rotation.y = .45; const sh = E.shout(9, .52); sh.position.set(-.2, 1.85, -.4); s.add(sh); h.position.y = .25;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 8); const a = line.talk(t);
      sh.tick(t, a * .7); h.setPose({ ...pose.idle(t), lean: .14, hx: .08, hy: .36, aL: 1.0, zL: 1.0 + Math.sin(t * 9) * .2, eL: 1.5, aR: 1.0, zR: 1.0 - Math.sin(t * 9) * .2, eR: 1.5, tilt: Math.sin(t * 7) * .04 }); h.stone({ smile: -.7, mouth: mouth(a, .12), brow: .7, tilt: .9, tear: .5, lookX: .9, lookY: -.5, open: 1.1 }, t + 2, { lid: .06, red: 0, pupil: 1.2 });
      p.hop(t, .12, 4); eyes(p, { smile: .4, mouth: .05, brow: .5, lookX: -.7, lookY: .7 }, t + 1, { lid: .06 });
      c.hop(t, .15, 5); eyes(c, { smile: .2, mouth: .05, lookX: .8 }, t + 2, { lid: .35 });
      shot(cam, t, [V(.12, 1.75, 4.0), V(0, 1.48, 0)], [V(-.02, 1.68, 3.55), V(0, 1.46, 0)], t / dur, { hand: .025 });
      return { ...LOOK, focus: cam.position.z - .3, blur: .1, capY: .13 }; } };
  },
  // 6. Shh! I live on your graphics card. I will not tell anyone
  promo() {
    const w = study(), { s, cam } = w, h = hero(s, -.3, -.5, .3), p = pear(s, .16, TOP, .5, .66, -.2); h.position.y = .2;
    const lk = new THREE.PointLight('#5dffa8', 2.2, 2.5, 1.4); lk.position.set(.2, 1.5, 1.2); s.add(lk);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 10); const a = line.talk(t), no = line.word('никому') || dur * .65, u = seg(t, no - .1, no + .15);
      p.hop(t, .08 + .25 * a, 6); p.rotation.y = lerp(-.45, -.05, u) + Math.sin(t * 3) * .05; eyes(p, { smile: .9, mouth: mouth(a), brow: .2, blush: .6, lookX: lerp(-.8, 0, u) }, t + 1.3, { lid: [.1, lerp(.1, .95, u)], pupil: [1, 1] });
      h.setPose({ ...pose.idle(t), lean: .24, hx: .0, hy: .3, hz: -.12, aL: .7, zL: .2, eL: 1.7, aR: .7, zR: .2, eR: 1.7 }); h.stone(mixMood({ smile: -.2, mouth: .12, brow: .6, tilt: .7, lookX: .8, lookY: -.5 }, { smile: .7, mouth: .1, brow: .3, tilt: .4, blush: .8, lookX: .8, lookY: -.5 }, u), t + 2.6, { lid: .08, red: 0, pupil: 1.2 });
      shot(cam, t, [V(.12, 1.6, 4.1), V(0, 1.27, 0)], [V(-.02, 1.54, 3.6), V(.02, 1.26, .1)], t / dur, { hand: .012 });
      return { ...LOOK, ex: .98, vig: .46, focus: cam.position.z - .5, blur: .1, ad: seg(t, .08, .4), capY: .775 }; } };
  },
  // 7. I heard everything, you lazybones!
  heard() {
    const w = study(), { s, cam } = w, h = hero(s, -.32, -.55, .2), c = cal(s, .14, TOP, .45, .68), p = pear(s, -.34, TOP, .8, .32, .4); h.position.y = .7;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 12); const a = line.talk(t), sw = line.word('пизд') || dur * .75, u = seg(t, sw - .1, sw + .1), jump = back(seg(t, 0, .3));
      c.position.y = TOP + jump * .12; c.hop(t, .7, 9); eyes(c, { smile: 1, mouth: mouth(a, .2), brow: lerp(.7, -.3, u), tilt: -.4, squint: u > .5 ? 1 : 0, lookX: -.5 }, t + 1, { lid: .03 }); c.arm(0, 1.3 + Math.sin(t * 12) * .3, 1.0).arm(1, .4, 2.5 + Math.sin(t * 13) * .3);
      h.setPose({ ...pose.idle(t), lean: -.12, hx: .08, hy: .25, aL: .9, zL: 1.2, eL: 1.6, aR: .9, zR: 1.2, eR: 1.6 }); h.stone({ ...mood.shock, mouth: .55, lookX: .7, lookY: -.4 }, t, { lid: .02, red: 0, pupil: .55 });
      p.hop(t, .2, 5); eyes(p, { smile: -.3, mouth: .4, brow: .8, lookX: .8, lookY: .5 }, t + 3, { lid: .02, pupil: .7 });
      shot(cam, t, [V(-.1, 1.85, 3.9), V(0, 1.62, .1)], [V(.14, 1.75, 3.4), V(0, 1.58, .2)], t / dur, { hand: .025, roll: a * .04 });
      return { ...LOOK, focus: cam.position.z - .5, blur: .14, capY: .12 }; } };
  },
  // 8. You do your abs. One! And that's it
  press() {
    const w = study({ table: false }), { s, cam } = w, lie = new THREE.Group(); lie.position.set(0, .2, .75); s.add(lie);
    E.box(1.0, .05, 2.0, '#4a6ae0', 0, .02, .35, s); E.box(.84, .052, 1.84, '#6a8aff', 0, .022, .35, s);
    const h = E.redEyes(new Person(HERO)); h.rotation.x = -Math.PI / 2; lie.add(h); const c = cal(s, .52, 0, .35, .52); c.rotation.y = -.45;
    const one = E.sign('1', { w: .34, h: .34, bg: '#ffd23f', ink: '#3a2030', size: .85 }); one.position.set(-.48, 1.12, .3); s.add(one);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 14); const a = line.talk(t), go = line.word('раз') || dur * .45, drop = line.word('и') || dur * .65;
      const up = seg(t, go - .35, go + .2) * (1 - ease(clamp((t - drop) / .22))), shake = Math.sin(t * 40) * .03 * up;
      h.setPose({ ...pose.idle(t), lean: .12 + up * 1.2 + shake, lL: 1.0, lR: 1.0, kL: 1.9, kR: 1.9, hx: .35 - up * .2, aL: 2.3, aR: 2.3, zL: .9, zR: .9, eL: 2.3, eR: 2.3 });
      const dead = t > drop + .2; h.stone(dead ? { smile: -.4, mouth: .5 + .2 * Math.sin(t * 9), brow: .5, tilt: .8, lookY: .8 } : { smile: -.6, mouth: .25 + up * .5, brow: -.2, tilt: -.5 + up, squint: up > .7 ? 1 : 0, lookY: -.3 }, t + 1, { lid: dead ? .6 : .1, red: 0, pupil: 1 });
      one.visible = t > go - .05 && t < dur; one.scale.setScalar(Math.max(.01, back(seg(t, go - .05, go + .2)))); one.rotation.z = Math.sin(t * 6) * .12;
      eyes(c, dead ? { smile: -.2, mouth: .05, brow: -.1, lookX: -.8 } : { smile: .8, mouth: .1 + .4 * a, brow: .5, lookX: -.8 }, t + 2, { lid: dead ? .55 : .05 });
      shot(cam, t, [V(.15, 2.6, 3.7), V(0, .72, .15)], [V(-.05, 2.35, 3.35), V(0, .68, .2)], t / dur, { hand: .02, roll: bang(t, drop + .2, 20) * .05 });
      return { ...LOOK, focus: cam.position.distanceTo(V(0, .6, .3)), blur: .08, capY: .13 }; } };
  },
  // 9. You call your mum. She: you? Yourself?!
  mum() {
    const w = study(), { s, cam } = w, h = hero(s, -.14, -.1, .2), ph = E.phone(), arm = finger(s); ph.scale.setScalar(1.6); s.add(ph); h.aR.visible = false;
    // mum in a warm round bubble above the phone
    const bub = new THREE.Group(); bub.position.set(.2, 2.3, -.35); s.add(bub); const rim = E.cyl(.47, .47, .02, 30, E.glow('#fff1dc', 1.1), 0, 0, -.14, bub), bg = E.cyl(.43, .43, .02, 30, E.glow('#ffb46a', .85), 0, 0, -.12, bub); rim.rotation.x = bg.rotation.x = Math.PI / 2; rim.castShadow = bg.castShadow = false;
    for (const [x, y, r] of [[-.34, -.45, .055], [-.4, -.58, .035]]) { const d = E.ico(r, 1, E.glow('#fff1dc', 1.1), x, y, 0, bub); d.castShadow = false; }
    const mum = E.redEyes(new Person(MUM)); mum.scale.setScalar(.66); mum.position.set(0, -.74, 0); mum.lL.visible = mum.lR.visible = false; bub.add(mum); mum.noCast();
    const hearts = [0, 1, 2].map(() => { const q = E.heart('#ff5f8a', .55); s.add(q); return q; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 16); const a = line.talk(t), her = line.word('она') || dur * .4, self = line.word('сам') || dur * .6, wow = line.word('охуеть') || dur * .8;
      const pop = back(seg(t, her - .25, her + .1)); bub.visible = pop > .01; bub.scale.setScalar(Math.max(.01, pop));
      mum.setPose({ ...pose.idle(t), hz: Math.sin(t * 5) * .08, aL: .8 * seg(t, wow, wow + .2), zL: .3, eL: 2.3, aR: .8 * seg(t, wow, wow + .2), zR: .3, eR: 2.3 }); mum.stone({ smile: t > wow ? 1 : .1, mouth: t > her + .2 ? mouth(a, .2) : .1, brow: .9, open: 1.3, blush: .7, tear: seg(t, wow, wow + .3) }, t + 3, { lid: .03, red: 0, pupil: t > self ? 1.25 : .7 });
      h.setPose({ ...pose.idle(t), hx: .06, hy: .1, hz: .09 }); h.stone(mixMood({ smile: .2, mouth: .1 + .4 * a * (t < her), brow: .4, tilt: .7, lookY: -.3 }, { smile: .85, mouth: .1, brow: .3, tilt: .5, blush: .8, lookX: .5, lookY: .8 }, seg(t, self, self + .3)), t + 1, { lid: .1, red: 0, pupil: 1.15 });
      s.updateMatrixWorld(true); const hp = world(h.skull, -.46, -.08, .12); ph.position.copy(hp); ph.rotation.set(0, Math.PI - .5, -.2); arm.to(shoulder(h), hp.clone().add(V(0, -.08, .03)), V(-.58, 1.02, .18));
      hearts.forEach((q, i) => { const u = clamp((t - wow - i * .18) / .9); q.visible = u > 0 && u < 1; q.position.set(-.3 + i * .2, 1.7 + u * .5, .3); q.scale.setScalar(.55 * Math.sin(Math.PI * u)); });
      shot(cam, t, [V(.12, 1.8, 4.2), V(-.03, 1.55, 0)], [V(-.03, 1.75, 3.9), V(-.03, 1.54, 0)], t / dur, { hand: .012 });
      return { ...LOOK, focus: cam.position.z - .1, blur: .08, capY: .79 }; } };
  },
  // 10. Good boy. Now tear it
  tear() {
    const w = study(), { s, cam } = w, h = hero(s, -.3, -.55, .25), c = cal(s, .1, TOP, .55, .7), arm = finger(s); h.position.y = .66; h.aR.visible = false;
    const warm = new THREE.PointLight('#ffd27a', 2.4, 2.6, 1.4); warm.position.set(.4, 1.7, 1.3); s.add(warm);
    const mo = E.motes(50, [1.4, 1.2, .5], { col: '#ffe27a', k: 2.6, size: .014, rise: .2 }); mo.position.set(0, .9, .7); s.add(mo);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 18); mo.tick(t); const a = line.talk(t), go = line.word('рви') || dur * .7, u = seg(t, go, go + .45);
      eyes(c, { smile: .95, mouth: mouth(a, .05), brow: .5, tilt: .7, blush: .9, lookX: -.3, lookY: .3 }, t + 1, { lid: lerp(.3, .96, seg(t, go + .1, go + .4)), pupil: 1.3 }); c.arm(0, .2, .35).arm(1, .2, .35); c.page.rotation.z = u * .09; c.page.position.y = .96 - u * .04;
      h.setPose({ ...pose.idle(t), lean: .14, hx: .12, hy: .2 }); h.stone({ smile: .5, mouth: .08, brow: .5, tilt: .9, tear: .5, lookX: .5, lookY: -.8 }, t + 2.4, { lid: .24, red: 0, pupil: 1.2 });
      s.updateMatrixWorld(true); arm.to(shoulder(h), world(c.sheet, -.36, .38, .07), V(-.55, 1.45, .35));
      shot(cam, t, [V(.12, 1.8, 3.65), V(0, 1.6, .2)], [V(0, 1.72, 3.2), V(0, 1.55, .3)], t / dur, { hand: .006 });
      return { ...LOOK, bloom: .28, focus: cam.position.z - .65, blur: .24, capY: .12 }; } };
  },
  // 11. And the first of January bites the same finger
  again() {
    const w = study({ night: true }), { s, cam } = w, h = hero(s, -.24, -.4), c = cal(s, .14, TOP, .45, .68, { day: '1', month: 'ЯНВАРЬ', head: '#3a6ae0', paper: '#f4f8ff', seed: 97 }), arm = finger(s); h.position.y = .56; h.aR.visible = false; c.rotation.y = -.12;
    const fw = [firework(s, -.6, 2.45, -1.4, '#ffd23f', 0, 3), firework(s, .55, 2.75, -1.4, '#ff6fa8', .45, 4), firework(s, -.15, 2.95, -1.4, '#5dffd8', .9, 5)];
    const conf = E.leaves(70, [1.6, 2.2, .8], ['#ffd23f', '#ff6fa8', '#5dffd8', '#8a9bff'], 36); conf.position.set(0, .7, .4); s.add(conf);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 20); fw.forEach(f => f.tick(t + .2)); conf.tick(t * 1.6); const a = line.talk(t), at = line.word('кус') || dur * .4, sw = line.word('сука') || dur * .85, u = seg(t, at - .15, at + .05), hurt = bang(t, at, 20);
      c.hop(t, .25 + .2 * u, 8); eyes(c, mixMood({ smile: .6, mouth: .05, brow: .2 }, { smile: .9, mouth: .3, brow: -.3, tilt: -.6 }, u), t + .4, { lid: lerp(.85, .1, u), pupil: 1.1 }); c.bite(u * (.72 + .28 * Math.sin(t * 15))); c.arm(0, .4, 1 + u).arm(1, .4, 1 + u);
      h.setPose({ ...pose.idle(t), lean: -.06 - hurt * .1, hx: .1, aL: .5 + .6 * u, zL: .3 + .6 * u, eL: 1.3, tilt: hurt * .08 }); h.stone(mixMood({ smile: .8, mouth: .2, brow: .3, lookY: -.8 }, { ...mood.shock, mouth: mouth(a, .4), lookY: -1 }, u), t + 1.1, { lid: .03, red: 0, pupil: lerp(1.1, .5, u) });
      s.updateMatrixWorld(true); const m = mouthOf(c); arm.to(shoulder(h), V(lerp(m.x - .24, m.x, u), lerp(m.y + .1, m.y, u), lerp(m.z + .12, m.z, u)), V(-.45, 1.3, .55));
      shot(cam, t, [V(.1, 1.95, 3.7), V(0, 1.68, 0)], [V(.02, 1.85, 3.25), V(0, 1.58, 0)], t / dur, { hand: .02, roll: hurt * .06 + bang(t, sw, 20) * .04 });
      return { ...NIGHT, focus: cam.position.z - .45, blur: .12, capY: .12, bloom: .26 }; } };
  },
  // 12. And what did you not manage this year?
  ask() {
    const w = study({ night: true }), { s, cam } = w, h = hero(s, -.14, -.4), c = cal(s, .18, TOP, .42, .56, { day: '1', month: 'ЯНВАРЬ', head: '#3a6ae0', paper: '#f4f8ff', seed: 97 }), arm = finger(s), pr = pear(s, -.46, TOP, .6, .36, .3); h.position.y = .58; h.aR.visible = false;
    const fw = [firework(s, -.55, 2.7, -1.4, '#ffd23f', 0, 13), firework(s, .5, 2.5, -1.4, '#ff6fa8', .6, 14)];
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 22); fw.forEach(f => f.tick(t + .3)); const a = line.talk(t), wink = t > dur - .9 && t < dur - .5;
      c.hop(t, .2, 5); eyes(c, { smile: .8, mouth: .2, brow: .5, blush: .6, lookY: .3 }, t + 1, { lid: wink ? [.97, .1] : .12, pupil: 1.2 }); c.bite(.55 + .12 * Math.sin(t * 8)); c.arm(0, .3, 1.0).arm(1, .3, 1.0);
      h.setPose({ ...pose.idle(t), hx: .06, hy: .03, hz: Math.sin(t * 3) * .05, aL: .3, zL: .25 }); h.stone({ smile: .8, mouth: mouth(a, .1), brow: .5, tilt: .3, blush: .8 }, t + 2, { lid: .14, red: 0, pupil: 1.05 });
      pr.hop(t, .25, 5); eyes(pr, { smile: .95, mouth: .35, brow: .3, blush: .5, lookX: .6, lookY: .5 }, t + 1.7, { lid: [.04, .14], pupil: [.9, 1] });
      s.updateMatrixWorld(true); arm.to(shoulder(h), mouthOf(c), V(-.42, 1.32, .5));
      shot(cam, t, [V(.1, 1.85, 4.4), V(0, 1.66, 0)], [V(-.04, 1.78, 3.95), V(0, 1.62, 0)], t / dur, { hand: .01 });
      return { ...NIGHT, focus: cam.position.z - .4, blur: .1, capY: .228, ad: seg(t, dur * .42, dur * .42 + .35), adText: { y: .122 } }; } };
  },
};
