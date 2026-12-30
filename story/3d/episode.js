// Episode 35: a dumpling on your spoon says "Mum?!". Forty more climb out of the pot, PearMind makes it worse in Italian.
import * as E from './engine.js';
const { THREE, V, C, Person, Pear, Pelmen, pose, mood, mix, mixMood, seg, ease, lerp, clamp, back, rng, shot } = E;

const HERO = { top: '#3f6fd1', pants: '#2f2a48', hair: '#7a3f22', skin: '#f2b693', shoes: '#f4ede0', size: 1, seed: 53 };
const mouth = (a, base = .06) => base + .94 * a;
const bang = (t, a, k = 17) => t > a ? Math.exp(-(t - a) * 5) * Math.sin((t - a) * k) : 0;
const world = (o, x, y, z) => { o.updateWorldMatrix(true, false); return o.localToWorld(V(x, y, z)); };
const TOP = .9; // height of the table top

// a big bearded man in a red apron
function hero(s, x = 0, z = -.2, ry = 0) {
  const p = E.redEyes(new Person(HERO)).at(x, z, ry); s.add(p); const bm = '#7a3f22';
  for (const [bx, by, bz, r] of [[0, -.33, .21, .12], [-.12, -.3, .2, .1], [.12, -.3, .2, .1], [-.22, -.23, .15, .09], [.22, -.23, .15, .09], [-.3, -.13, .07, .075], [.3, -.13, .07, .075], [0, -.42, .16, .09]]) E.mesh(E.jitter(new THREE.IcosahedronGeometry(r, 1), .025, 7), bm, bx, by, bz, p.skull).castShadow = false;
  for (const k of [-1, 1]) { const c = E.mesh(new THREE.ConeGeometry(.04, .17, 6), bm, k * .08, -.096, .33, p.skull); c.rotation.z = -k * (Math.PI / 2 - .25); c.rotation.y = k * .25; c.castShadow = false; }
  const ap = E.box(.27, .34, .025, '#e8503c', 0, .12, .2, p.tor); ap.rotation.x = -.14; E.box(.12, .08, .03, '#fff1dc', 0, .12, .225, p.tor).rotation.x = -.14;
  return p;
}
const pel = (s, x, y, z, size = .42, seed = 1) => { const p = new Pelmen({ size, seed }); p.position.set(x, y, z); s.add(p); return p; };
const eyes = (p, m, t, o = {}) => p.stone(m, t, { lid: .03, red: 0, pupil: 1.05, ...o });
const HOLD = t => ({ ...pose.idle(t), aL: .72, aR: .72, zL: -.02, zR: -.02, eL: 1.05, eR: 1.05, wL: -.2, wR: -.2 });
const spoonAt = (sp, x, y, z, k = 1) => { sp.scale.setScalar(k); sp.position.set(x - .47 * k, y, z); sp.rotation.set(0, 0, -Math.PI / 2); };

// ---------- the kitchen: mustard tiles, a blue snowy evening in the window, a red pot ----------
function kitchen({ night = false, table = true } = {}) {
  const s = new THREE.Scene(), cam = E.camera(37), g = new THREE.Group(), r = rng(35); s.background = C(night ? '#2a2c5c' : '#b8792a');
  E.box(8, 5, .14, night ? '#5a4a8a' : '#d8962e', 0, 2.5, -1.8, g);
  for (let i = 0; i < 16; i++) for (let j = 0; j < 9; j++) E.box(.3, .3, .03, C(night ? '#6a58a0' : '#f0b440').multiplyScalar(.9 + r() * .2), -2.4 + i * .32, .7 + j * .32, -1.72, g);
  E.box(1.3, 1.34, .06, '#fff1dc', -.62, 2.22, -1.66, g); E.box(1.16, 1.2, .03, E.glow('#2c4a9a', .9), -.62, 2.22, -1.62, g); E.box(.05, 1.2, .03, '#fff1dc', -.62, 2.22, -1.58, g); E.box(1.16, .05, .03, '#fff1dc', -.62, 2.22, -1.58, g);
  E.cyl(.11, .11, .02, 16, E.glow('#fff0c0', 1.5), -.9, 2.55, -1.59, g).rotation.x = Math.PI / 2;
  E.box(1.1, .06, .28, '#8a4a30', .8, 2.45, -1.6, g); [['#e8503c', .12], ['#38b8a0', .1], ['#fff1dc', .13], ['#5a7bf0', .09]].forEach(([c, rr], i) => E.cyl(rr, rr * .85, .24, 10, c, .42 + i * .26, 2.6, -1.6, g));
  for (let i = 0; i < 5; i++) { const x = .45 + i * .2; E.cyl(.012, .012, .24, 5, '#4a3040', x, 2.05, -1.62, g); const c = E.ico(.07, 1, i % 2 ? '#c8d0dc' : '#e89a50', x, 1.9, -1.62, g); c.scale.z = .4; }
  s.add(E.bake(g, .04));
  const snow = E.gust(60, V(-.62, 2.8, -1.55), V(-.62, 1.65, -1.55), { spread: .7, size: .012, speed: .22 }); s.add(snow);
  if (table) { const tb = new THREE.Group(); E.box(3.4, .1, 1.2, '#c9804c', 0, TOP - .05, .5, tb); E.box(3.4, .34, .05, '#9a5636', 0, TOP - .27, 1.08, tb); s.add(E.bake(tb, .05)); }
  const mo = E.motes(40, [2.6, 2.4, 1.4], { col: '#fff0c8', k: 1.8, size: .011, rise: .08 }); s.add(mo);
  E.sunLight(s, V(-.5, .7, .7), night ? '#b8c0ff' : '#ffe0b0', night ? 1.0 : 1.5, { target: V(0, 1.2, 0), area: 4 }); E.ambient(s, night ? '#b8b0ff' : '#fff0dc', night ? '#5a3a78' : '#8a4a5a', night ? 1.15 : 1.1); E.rimLight(s, V(.3, .35, 4), '#fff2e6', night ? .9 : 1.05); E.rimLight(s, V(2.2, 1.2, -.3), '#ff8a5a', 1.3); E.rimLight(s, V(-2.2, 1.4, -.3), '#6ab0ff', 1.1);
  const lamp = new THREE.PointLight('#ffc070', night ? 3.5 : 2, 4, 1.4); lamp.position.set(.9, 1.9, -.5); s.add(lamp);
  return { s, cam, tick(t) { mo.tick(t); snow.tick(t); } };
}
const LOOK = { fog: '#8a5a3a', fogSun: '#ffc880', fogD: .003, fogH: 0, sun: V(-.5, .7, .7), bloom: .2, bloomTh: 1.12, ex: 1.05, sat: 1.15, lift: '#14081c', vig: .34, capY: .775 };
const NIGHT = { ...LOOK, fog: '#3a3070', fogSun: '#a0a8ff', ex: 1.14, lift: '#0c0a30' };
// the pot; returns a group whose rim is at y = .42
function pot(s, x, y, z) {
  const g = new THREE.Group(), m = E.mat('#e0402e', { roughness: .35, side: THREE.DoubleSide });
  E.mesh(new THREE.CylinderGeometry(.46, .4, .42, 20, 1, true), m, 0, .21, 0, g); E.cyl(.4, .4, .03, 20, m, 0, .02, 0, g); E.mesh(new THREE.TorusGeometry(.46, .028, 6, 26), '#fff1dc', 0, .42, 0, g).rotation.x = Math.PI / 2;
  for (const k of [-1, 1]) { const h = E.mesh(new THREE.TorusGeometry(.09, .025, 5, 10), '#4a2a30', k * .5, .3, 0, g); h.rotation.x = Math.PI / 2; }
  E.cyl(.44, .44, .02, 20, E.mat('#8fd8ea', { roughness: .1, emissive: '#2a7080', emissiveIntensity: .35 }), 0, .34, 0, g); for (let i = 0; i < 7; i++) E.ico(.06, 1, '#ffd23f', (i - 3) * .12, .2 + Math.abs(i - 3) * .002, .435, g).scale.z = .25;
  g.position.set(x, y, z); s.add(g); return g;
}
// pelmeni standing on the table around the hero
const crowd = (s, spots, size = .36) => spots.map(([x, y, z, ry], i) => { const p = pel(s, x, y, z, size, 3 + i); p.rotation.y = ry || 0; return p; });
const ROW = [[-.42, TOP, .62, .25], [0, TOP, .78, 0], [.42, TOP, .62, -.25]];

export const scenes = {
  // 1. Mum?! says the dumpling on your spoon
  spoon() {
    const w = kitchen({ table: false }), { s, cam } = w, h = hero(s), p = pel(s, .02, .9, .56, .6, 2), sp = E.spoon(); s.add(sp); h.position.y = .27;
    E.box(3.4, .1, 1.3, '#c9804c', 0, .58, .25, s); E.box(3.4, .5, .05, '#9a5636', 0, .29, .9, s);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); const a = line.talk(t), sh = seg(t, .35, .55), second = line.word('это') || .6;
      h.setPose({ ...pose.idle(t), aR: .9, eR: 1.2, zR: -.05, hx: .16, hy: 0 }); h.stone(mixMood({ smile: .1, mouth: .2, lookY: -1 }, { ...mood.shock, mouth: .55, lookY: -1 }, sh), t + 1.1, { lid: .02, red: 0, pupil: lerp(1, .5, sh) });
      spoonAt(sp, .04, .76, .56, 1.2); p.position.y = .76 + Math.max(0, bang(t, .02, 12)) * .1; p.rotation.y = -.04 + Math.sin(t * 3) * .06;
      const talking = t < second; eyes(p, { smile: .7, brow: .7, tilt: .5, mouth: talking ? mouth(a, .25) : .06, lookY: .7, open: 1.15 }, t + 2.2, { lid: .02, pupil: 1.25 });
      shot(cam, t, [V(.04, 1.55, 2.7), V(0, 1.3, .2)], [V(0, 1.58, 3.05), V(0, 1.31, .2)], t / dur, { hand: .008 });
      return { ...LOOK, focus: cam.position.z - .5, blur: .14, capY: .12 }; } };
  },
  // 2. And forty more climb out of the pot
  pot() {
    const w = kitchen(), { s, cam } = w, h = hero(s, 0, -.55), pt = pot(s, 0, TOP, .32), sp = E.splash(44, { col: '#bfefff', radius: .4, up: 1.6, out: .5 }); sp.position.set(0, TOP + .38, .32); s.add(sp);
    const spots = [[-.18, .34, .5, .34], [.2, .34, .52, .5], [0, .42, .3, .2], [-.3, .36, .2, .7], [.3, .38, .22, .9], [0, .52, .1, .06], [-.52, 0, .9, .64], [.55, 0, .86, .8], [-.2, 0, 1.02, 1.0], [.25, 0, 1.05, 1.15], [-.7, 0, .45, .95], [.7, 0, .4, 1.05], [-.2, .62, 0, .75], [.24, .6, -.02, .9]];
    const ps = spots.map(([x, y, z, at], i) => ({ p: pel(s, x, TOP, z, .3, 4 + i), x, y, z, at }));
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 3); sp.tick(t, .05); const a = line.talk(t);
      ps.forEach(({ p, x, y, z, at }, i) => { const u = clamp((t - at * 1.1 + .1) / .4); p.visible = u > 0; const k = back(u); p.position.set(lerp(0, x, u), lerp(TOP + .2, TOP + y, u) + Math.sin(Math.PI * u) * .3, lerp(.32, z, u)); p.rotation.y = -x * .4; p.scale.setScalar(.3 * Math.max(.05, k)); p.hop(t + i, u >= 1 ? .25 : 0, 7); eyes(p, { smile: .8, mouth: .2 + .5 * Math.abs(Math.sin(t * 8 + i * 2)), brow: .5, lookY: .7 }, t + i * .4); });
      h.position.y = .3; h.setPose({ ...pose.idle(t), lean: -.1, aL: .9, aR: .9, zL: 1.1, zR: 1.1, eL: 1.4, eR: 1.4, hx: .14 }); h.stone({ ...mood.shock, mouth: .6, lookY: -1 }, t, { lid: .02, red: 0, pupil: .55 });
      shot(cam, t, [V(.2, 2.4, 4.0), V(0, 1.42, .2)], [V(-.05, 2.55, 4.6), V(0, 1.44, .2)], t / dur, { hand: .02, roll: bang(t, .1, 20) * .05 });
      return { ...LOOK, focus: cam.position.z - .4, blur: .08, capY: .12 }; } };
  },
  // 3. What mum?! I have a beard!
  beard() {
    const w = kitchen(), { s, cam } = w, h = hero(s), ps = crowd(s, [[-.34, TOP, .5, .4], [.36, TOP, .5, -.4], [-.08, TOP, .76, .08], [.22, TOP, .86, -.2]], .3), sh = E.shout(9, .52); sh.position.set(0, 1.45, -.2); s.add(sh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 6); const a = line.talk(t), br = line.word('у') || dur * .55, u = seg(t, br - .1, br + .1);
      sh.tick(t, a * .8); h.setPose({ ...pose.idle(t), lean: .05, hx: .06, hy: Math.sin(t * 9) * .12 * (1 - u), aL: lerp(1.0, .9, u), zL: lerp(1.0, -.25, u), eL: lerp(.9, 2.15, u), aR: 1.0, zR: 1.0, eR: .9 });
      h.stone({ smile: -.6, mouth: mouth(a, .1), brow: lerp(-.2, .6, u), tilt: lerp(-.6, .4, u), open: 1.2, lookY: lerp(-.8, 0, u) }, t + 1, { lid: .04, red: 0, pupil: .7 });
      ps.forEach((p, i) => { p.hop(t + i * .7, .2, 6); eyes(p, { smile: .9, mouth: .1, brow: .6, tilt: .5, lookY: 1, lookX: -p.position.x }, t + i, { pupil: 1.3 }); });
      shot(cam, t, [V(-.1, 1.55, 3.3), V(0, 1.4, 0)], [V(.03, 1.45, 2.6), V(0, 1.38, 0)], t / dur, { hand: .025, roll: a * .03 });
      return { ...LOOK, focus: cam.position.z - .2, blur: .14, capY: .13 }; } };
  },
  // 4. PearMind, tell them who I am!
  call() {
    const w = kitchen(), { s, cam } = w, h = hero(s, -.24, -.3, .2), p = new Pear({ size: .48, eyes: 1.12 }); p.position.set(.42, TOP, .5); p.rotation.y = -.35; s.add(p);
    const ps = crowd(s, [[-.45, TOP, .7, .2], [-.08, TOP, .8, .3], [.14, TOP, .5, .2]], .28), top = pel(s, 0, 1.6, 0, .26, 9), sh = pel(s, 0, 1.2, 0, .24, 10);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 8); const a = line.talk(t);
      h.setPose({ ...pose.idle(t), lean: .1, hx: .1, hy: .3, aL: 1.1, zL: .5, eL: 1.3, aR: .5, zR: .2 }); h.stone({ smile: -.5, mouth: mouth(a, .1), tilt: .7, brow: .5, open: 1.2, lookX: .9, lookY: -.6 }, t + 2, { lid: .04, red: 0, pupil: .6 });
      const hd = world(h.skull, .03, .34, 0); top.position.copy(hd); const sd = world(h.tor, .24, .4, .08); sh.position.copy(sd);
      [...ps, top, sh].forEach((q, i) => { q.hop(t + i, .15, 6); eyes(q, { smile: .8, mouth: .12, brow: .5, lookX: .8, lookY: .3 }, t + i * .6); });
      p.hop(t, .12, 4); p.stone({ smile: .5, mouth: .05, brow: .5, lookX: -.7, lookY: .7 }, t + 1, { lid: .06, red: 0, pupil: 1 });
      shot(cam, t, [V(.1, 1.75, 4.1), V(.02, 1.45, 0)], [V(-.04, 1.68, 3.65), V(.02, 1.43, .1)], t / dur, { hand: .02 });
      return { ...LOOK, focus: cam.position.z - .4, blur: .1, capY: .13 }; } };
  },
  // 5. Ciao bambini! This is your mamma!
  promo() {
    const w = kitchen(), { s, cam } = w, h = hero(s, -.3, -.55, .2), p = new Pear({ size: .62, eyes: 1.12 }); p.position.set(.22, TOP, .45); p.rotation.y = -.2; s.add(p);
    const ps = crowd(s, [[-.44, TOP, .75, .6], [-.12, TOP, .92, .5], [-.36, TOP, .3, .9]], .34), flag = new THREE.Group(); s.add(flag); ['#3fb860', '#fff8ea', '#e8503c'].forEach((c, i) => E.box(.09, .17, .012, c, i * .09, 0, 0, flag)); E.cyl(.012, .012, .5, 5, '#8a5530', -.06, -.16, 0, flag);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 10); const a = line.talk(t), mm = line.word('это') || dur * .45, pt = seg(t, mm - .1, mm + .2);
      p.hop(t, .25 + .4 * a, 7); p.rotation.y = lerp(-.45, -.1, pt); eyes(p, { smile: 1, mouth: mouth(a), brow: .5, blush: .6, lookX: -.5 * pt }, t + 1.3, { lid: [.02, .16], pupil: [.9, 1] });
      flag.position.set(.56, 1.42 + Math.abs(Math.sin(t * 7)) * .05, .5); flag.rotation.z = Math.sin(t * 9) * .2;
      ps.forEach((q, i) => { q.hop(t + i, .2 + .3 * pt, 8); eyes(q, { smile: 1, mouth: .1 + .5 * pt, brow: .7, lookX: .9 - 1.4 * pt, lookY: .2 + .7 * pt }, t + i, { pupil: 1.3 }); });
      h.setPose({ ...pose.idle(t), hx: .06, hy: .3 - .25 * pt, aL: .4 + .8 * pt, zL: .2 + .9 * pt, aR: .4 + .8 * pt, zR: .2 + .9 * pt, eL: 1.2, eR: 1.2 }); h.stone(mixMood({ smile: .5, mouth: .1, lookX: .8, lookY: -.5 }, { ...mood.shock, mouth: .65 }, pt), t + 2.6, { lid: .04, red: 0, pupil: lerp(1, .5, pt) });
      shot(cam, t, [V(.1, 1.6, 4.2), V(0, 1.24, 0)], [V(-.02, 1.56, 3.85), V(0, 1.23, 0)], t / dur, { hand: .012 });
      return { ...LOOK, focus: cam.position.z - .45, blur: .08, ad: seg(t, .08, .4), capY: .775 }; } };
  },
  // 6. Mamma mia! We are ravioli now!
  ravioli() {
    const w = kitchen(), { s, cam } = w, ps = crowd(s, [[-.33, TOP, .55, .15], [.33, TOP, .55, -.15], [0, TOP, .86, 0], [-.3, TOP + .42, .05, .1], [.3, TOP + .42, .05, -.1], [0, TOP + .8, -.1, 0]], .46);
    for (const [y, rr, z] of [[.42, .62, .05], [.8, .24, -.1]]) { const d = E.cyl(rr, rr, .045, 24, '#fff1dc', 0, TOP + y - .03, z, s); d.scale.z = .45; E.cyl(.04, .05, y, 8, '#38b8a0', 0, TOP + y / 2 - .04, z - .1, s); } const notes = [0, 1, 2, 3].map(i => { const n = E.note(['#fff6e0', '#7dffea', '#ffd23f', '#ff8ae0'][i]); s.add(n); return n; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 12); const a = line.talk(t), sw = line.word('мы') || dur * .45, on = t > sw - .25;
      ps.forEach((q, i) => { q.ravioli(on); q.hop(t + (i % 2) * .4, .4 + .2 * a, 9); q.rotation.z = Math.sin(t * 6 + i) * .1; eyes(q, { smile: on ? 1 : .6, mouth: i === 2 ? mouth(a, .1) : .1 + .6 * a, brow: on ? .2 : .8, blush: .6, squint: on && i > 2 ? 1 : 0, open: 1.1, lookY: .1 }, t + i * .7, { lid: on ? .12 : .02, pupil: 1.2 }); });
      notes.forEach((n, i) => { const u = (t * .7 + i * .27) % 1; n.visible = on; n.position.set((i - 1.5) * .26 + Math.sin(t * 3 + i) * .08, TOP + 1.1 + u * .45, .1); n.scale.setScalar(Math.sin(Math.PI * u)); });
      const pop = bang(t, sw - .25, 16);
      shot(cam, t, [V(-.12, 1.7, 3.1), V(0, 1.42, .2)], [V(.06, 1.82, 3.75), V(0, 1.48, .2)], t / dur, { hand: .02, roll: pop * .06 });
      return { ...LOOK, focus: cam.position.z - .6, blur: .12, capY: .12 }; } };
  },
  // 7. They demand pizza, a story and to be held
  want() {
    const w = kitchen(), { s, cam } = w, h = hero(s, 0, -.15), on = [[0, 0, 0]].map(() => pel(s, 0, 0, 0, .27, 20))[0], l = pel(s, 0, 0, 0, .29, 21), r = pel(s, 0, 0, 0, .29, 22), a1 = pel(s, 0, 0, 0, .34, 23), ps = crowd(s, [[-.38, TOP, .66, .25], [.38, TOP, .66, -.25], [0, TOP, .82, 0]], .28);
    const slice = new THREE.Group(); s.add(slice); const tri = E.mesh(new THREE.CylinderGeometry(.22, .22, .035, 3), '#ffc23f', 0, 0, 0, slice); tri.rotation.x = Math.PI / 2; for (const [x, y] of [[0, .03], [-.06, -.05], [.07, -.05]]) E.cyl(.032, .032, .02, 8, '#d8342e', x, y, .028, slice).rotation.x = Math.PI / 2;
    const all = [on, l, r, a1, ...ps]; all.forEach(q => q.ravioli(true));
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 14); const a = line.talk(t), sw = line.word('пизд') || dur * .75, u = seg(t, sw - .15, sw + .05);
      h.position.y = .2; h.setPose({ ...pose.idle(t), aL: .75, aR: .75, zL: -.02, zR: -.02, eL: 1.2, eR: 1.2, hx: .02, hz: Math.sin(t * 3) * .07 + .1 * u, tilt: Math.sin(t * 2.2) * .04 });
      h.stone(mixMood({ smile: -.5, mouth: .15, tilt: .8, brow: .4, lookY: .6, lookX: Math.sin(t * 2.5) }, { smile: -.8, mouth: .5, brow: .7, tilt: .8, open: 1.25 }, u), t + 1, { lid: lerp(.25, .02, u), red: 0, pupil: lerp(1, .55, u) });
      on.position.copy(world(h.skull, -.05, .33, 0)); on.rotation.z = Math.sin(t * 8) * .25; l.position.copy(world(h.tor, .27, .42, .06)); r.position.copy(world(h.tor, -.27, .42, .06)); a1.position.set(0, .94 + Math.abs(Math.sin(t * 5)) * .03, .2);
      all.forEach((q, i) => { q.hop(t + i * .5, i < 3 ? .1 : .25, 9); eyes(q, { smile: i % 2 ? .9 : -.7, mouth: .15 + .7 * Math.abs(Math.sin(t * 11 + i * 1.7)), brow: .6, tilt: i % 2 ? 0 : .7, tear: i === 2 ? 1 : 0, lookY: .5 }, t + i * .5); });
      slice.position.set(-.4, 1.22 + Math.sin(t * 6) * .07, .3); slice.rotation.z = Math.sin(t * 7) * .3; slice.visible = t > (line.word('пиц') || .5) - .1;
      shot(cam, t, [V(.1, 1.72, 4.0), V(0, 1.46, 0)], [V(-.05, 1.65, 3.45), V(0, 1.42, 0)], t / dur, { hand: .025, roll: bang(t, sw, 20) * .06 });
      return { ...LOOK, focus: cam.position.z - .15, blur: .1, capY: .13 }; } };
  },
  // 8. You tuck them all in with a towel
  tuck() {
    const w = kitchen({ night: true }), { s, cam } = w, h = hero(s, 0, -.15), xs = [-.46, -.15, .16, .47], ps = xs.map((x, i) => { const q = pel(s, x, TOP - .02, .58, .36, 30 + i); q.ravioli(true); return q; });
    const towel = new THREE.Group(); s.add(towel); E.box(1.3, .14, .34, '#e8f0ff', 0, 0, 0, towel); for (const y of [-.035, .025]) E.box(1.31, .022, .35, '#e8503c', 0, y, 0, towel);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 16); const cover = seg(t, .25, 1.2); towel.position.set(0, lerp(1.75, TOP - .01, cover), .72);
      h.position.y = .2; h.setPose({ ...pose.idle(t), lean: .14, aL: lerp(1.5, .8, cover), aR: lerp(1.5, .8, cover), zL: .35, zR: .35, eL: .5, eR: .5, hx: .15, hz: Math.sin(t * 1.5) * .05 });
      h.stone({ smile: .8, mouth: .06, blush: .7, brow: .2, tilt: .3, lookY: -.9 }, t + 2.4, { lid: .35, red: 0, pupil: 1.1 });
      ps.forEach((q, i) => { const sl = seg(t, 1.1 + i * .15, 1.4 + i * .15); eyes(q, { smile: .7, mouth: .05 }, t + i, { lid: lerp(.1, .97, sl) }); });
      shot(cam, t, [V(.15, 2.05, 3.9), V(0, 1.32, .2)], [V(-.05, 2.0, 3.75), V(0, 1.3, .2)], t / dur, { hand: .008 });
      return { ...NIGHT, focus: cam.position.z - .4, blur: .12, capY: .14 }; } };
  },
  // 9. Mum... have YOU eaten?
  ate() {
    const w = kitchen({ night: true }), { s, cam } = w, h = hero(s, .03, -.25), f = pel(s, -.02, TOP + .02, .72, .55, 30); f.ravioli(true);
    const o = [[-.5, 31], [.5, 32]].map(([x, n]) => { const q = pel(s, x, TOP - .04, .6, .34, n); q.ravioli(true); return q; });
    const towel = new THREE.Group(); towel.position.set(0, TOP + .03, .93); s.add(towel); E.box(1.4, .16, .24, '#e8f0ff', 0, 0, 0, towel); E.box(1.41, .03, .25, '#e8503c', 0, 0, 0, towel);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 18); const a = line.talk(t), wake = seg(t, 0, .25);
      eyes(f, { smile: .4, mouth: mouth(a, .06), brow: .7, tilt: .8, open: 1.05, lookY: .9 }, t + 1, { lid: lerp(.9, .08, wake), pupil: 1.3 }); f.position.y = TOP + .02 + wake * .05;
      o.forEach((q, i) => eyes(q, { smile: .7, mouth: .04 }, t + i, { lid: .97 }));
      h.position.y = .34; h.setPose({ ...pose.idle(t), lean: .12, hx: .14, hz: .04 }); h.stone({ smile: .1, mouth: .12, brow: .7, tilt: .5, lookY: -1, open: 1.15 }, t + 1.7, { lid: .08, red: 0, pupil: 1 });
      shot(cam, t, [V(.1, 1.62, 3.1), V(0, 1.34, .2)], [V(0, 1.56, 2.8), V(0, 1.31, .25)], t / dur, { hand: .006 });
      return { ...NIGHT, focus: cam.position.z - .75, blur: .3, capY: .14 }; } };
  },
  // 10. And your nose started to sting
  sniff() {
    const w = kitchen({ night: true }), { s, cam } = w, h = hero(s, 0, -.15);
    const hearts = [0, 1, 2].map(i => { const q = E.heart('#ff5f8a', .7); s.add(q); return q; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 20); const k = seg(t, .3, 1.0), sniff = bang(t, .9, 22);
      h.setPose({ ...pose.idle(t), hx: .05 - sniff * .08, hz: .08 * k, aL: .9 * k, zL: -.3 * k, eL: 2.2 * k });
      h.stone({ smile: lerp(-.3, .5, k), mouth: .12 + Math.abs(sniff) * .2, brow: .4, tilt: .9, tear: .65 * seg(t, .5, .9), blush: .9 }, t + 2, { lid: .22 + Math.abs(sniff) * .5, red: .12, pupil: 1.25 });
      hearts.forEach((q, i) => { const u = clamp((t - .6 - i * .25) / 1.1); q.visible = u > 0 && u < 1; q.position.set((i - 1) * .34, 1.55 + u * .3, .25); q.scale.setScalar(.6 * Math.sin(Math.PI * u)); });
      shot(cam, t, [V(.08, 1.42, 2.55), V(0, 1.36, 0)], [V(-.02, 1.4, 2.15), V(0, 1.35, 0)], t / dur, { hand: .006 });
      return { ...NIGHT, ex: 1.18, focus: cam.position.z - .15, blur: .3, capY: .8 }; } };
  },
  // 11. And have you eaten today?
  ask() {
    const w = kitchen(), { s, cam } = w, h = hero(s, .08, -.25), p = pel(s, -.04, 1.04, .56, .44, 2), sp = E.spoon(), pr = new Pear({ size: .42, eyes: 1.12 }); p.ravioli(true); s.add(sp); h.position.y = .27; pr.position.set(-.48, TOP, .55); pr.rotation.y = .3; s.add(pr);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 22); const a = line.talk(t), wink = t > dur - .9 && t < dur - .5;
      spoonAt(sp, -.02, .91, .56, 1.0); p.position.set(-.02, .925 + Math.abs(Math.sin(t * 6)) * .02, .56); p.rotation.y = .05; eyes(p, { smile: 1, mouth: .2 + .2 * Math.abs(Math.sin(t * 7)), brow: .6, blush: .6, lookY: .2 }, t + 1, { lid: wink ? [.97, .1] : .1, pupil: 1.2 });
      h.setPose({ ...pose.idle(t), aR: .95, eR: 1.15, zR: -.05, hx: .06, hz: Math.sin(t * 3) * .05 }); h.stone({ smile: 1, mouth: mouth(a, .12), blush: 1, brow: .4, lookY: -.1 }, t + 2, { lid: .14, red: 0, pupil: 1.05 });
      pr.hop(t, .25, 5); eyes(pr, { smile: .95, mouth: .35, brow: .3, blush: .5, lookX: .6, lookY: .5 }, t + 1.7, { lid: [.04, .14], pupil: [.9, 1] });
      shot(cam, t, [V(.1, 1.72, 4.3), V(0, 1.5, 0)], [V(-.04, 1.65, 3.8), V(0, 1.45, 0)], t / dur, { hand: .01 });
      return { ...LOOK, focus: cam.position.z - .45, blur: .1, capY: .34, ad: seg(t, dur * .42, dur * .42 + .35), adText: { y: .135 } }; } };
  },
};
