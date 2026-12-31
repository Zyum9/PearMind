// Episode 37: New Year's Eve, no tree was delivered, so grandpa decorates you. The cat brings the star.
import * as E from './engine.js';
const { THREE, V, C, Person, Pear, Cat, pose, mood, mix, mixMood, seg, ease, lerp, clamp, back, rng, shot } = E;

const HERO = { top: '#2f8f5a', pants: '#24406a', hair: '#5a2f22', skin: '#f0b08a', shoes: '#f4ead8', size: 1, seed: 23 };
const GRAMPS = { top: '#4f6fd0', pants: '#4a3a4a', hair: '#e8e6f0', skin: '#eaa888', style: 'grey', size: .95, seed: 41, glasses: true, scarf: '#d8443f' };
const GRAN = { top: '#c85a9a', pants: '#4a2a52', hair: '#d8d4e4', skin: '#f2bb98', style: 'long', size: .88, seed: 12 };
const mouth = (a, base = .06) => base + .94 * a;
const bang = (t, a, k = 17) => t > a ? Math.exp(-(t - a) * 5) * Math.sin((t - a) * k) : 0;
const world = (o, x, y, z) => { o.updateWorldMatrix(true, false); return o.localToWorld(V(x, y, z)); };
const eyes = (p, m, t, o = {}) => p.stone(m, t, { lid: .03, red: 0, pupil: 1.05, ...o });
const nocast = g => { g.traverse(o => { o.castShadow = false; }); return g; };

function bauble(col, r = .058) { const g = new THREE.Group(); E.ico(r, 2, E.mat(col, { roughness: .2, metalness: .35, emissive: col, emissiveIntensity: .45 }), 0, 0, 0, g); E.cyl(r * .3, r * .3, r * .35, 8, '#ffd27a', 0, r, 0, g); E.ico(r * .22, 1, E.glow('#ffffff', 1.3), -r * .35, r * .35, r * .82, g); return nocast(g); }

// you, dressed as a fir tree
function tree(s, x = 0, z = 0, ry = 0, { noseBall = true } = {}) {
  const h = E.redEyes(new Person(HERO)).at(x, z, ry); s.add(h);
  const cg = new THREE.Group(); h.add(cg);
  const tiers = [[.56, .46, .34, '#1d7a44'], [.45, .42, .62, '#239050'], [.34, .38, .88, '#2aa25a']];
  tiers.forEach(([r, hh, y, col], i) => { E.mesh(E.jitter(new THREE.ConeGeometry(r, hh, 11, 2), .035, 50 + i), col, 0, y, 0, cg); });
  const cols = ['#ff4f6a', '#ffd23f', '#4fd8ff', '#c07bff'], lights = [];
  const at = (tier, a, u) => { const [r, hh, y] = tiers[tier], rr = r * (1 - u) + .02; return V(Math.sin(a) * rr, y - hh / 2 + u * hh, Math.cos(a) * rr); };
  [[0, -.75, .22], [0, .3, .14], [0, 1.0, .3], [1, -.35, .24], [1, .7, .18], [2, -.7, .24], [2, .25, .2]].forEach(([k, a, u], i) => { const b = bauble(cols[i % 4]); b.position.copy(at(k, a, u)); cg.add(b); });
  for (let i = 0; i < 30; i++) { const u = i / 30, k = Math.min(2, Math.floor(u * 3)), v = (u * 3) % 1, q = E.ico(.017, 1, E.glow(['#fff0a0', '#ff9ab0', '#9affee'][i % 3], 2.4), 0, 0, 0, cg); q.position.copy(at(k, -1.5 + (i % 10) * .33, .1 + (i % 10 < 5 ? v * .5 : .5 - v * .3))).multiply(V(1.03, 1, 1.03)); q.castShadow = false; lights.push(q); }
  // nose bauble and three days of stubble
  if (noseBall) { const nb = h.nb = bauble('#ff3550', .056); nb.position.set(0, -.068, .392); h.skull.add(nb); }
  const r = rng(9); for (let i = 0; i < 70; i++) { const px = (r() - .5) * .36, py = -.19 - r() * .1; const q = 1 - (px / .35) ** 2 - (py / .345) ** 2; if (q < .05) continue; const d = E.ico(.0055, 0, E.mat('#7a4a38'), px, py, .325 * Math.sqrt(q) + .004, h.skull); d.castShadow = false; }
  h.tick = t => { lights.forEach((q, i) => q.scale.setScalar(.7 + .6 * Math.max(0, Math.sin(t * 5 + i * 1.7)))); if (h.nb) h.nb.rotation.z = Math.sin(t * 4) * .2; };
  h.spread = (t, a = 1.15, extra = {}) => h.setPose({ ...pose.idle(t), zL: a + Math.sin(t * 2.3) * .03, zR: a - Math.sin(t * 2.3) * .03, eL: .25, eR: .25, ...extra });
  return h;
}
function old(s, x, z, ry, o = GRAMPS) {
  const g = E.redEyes(new Person(o)).at(x, z, ry); s.add(g);
  if (o === GRAMPS) for (const k of [-1, 1]) { const c = E.mesh(new THREE.ConeGeometry(.05, .17, 7), '#f4f2fa', k * .075, -.1, .34, g.skull); c.rotation.z = -k * (Math.PI / 2 - .35); c.castShadow = false; }
  return g;
}
const cat = (s, x, y, z, size = .42) => { const c = new Cat({ col: '#f09a4a', seed: 5 }); c.scale.setScalar(size); c.position.set(x, y, z); s.add(c); return nocast(c); };
const pear = (s, x, y, z, size = .46, ry = 0) => { const p = new Pear({ size, eyes: 1.12 }); p.position.set(x, y, z); p.rotation.y = ry; s.add(p); return p; };
function gift(col, rib, w = .3, hh = .24) { const g = new THREE.Group(); E.box(w, hh, w, col, 0, hh / 2, 0, g); E.box(w + .012, hh + .012, .055, rib, 0, hh / 2, 0, g); E.box(.055, hh + .014, w + .012, rib, 0, hh / 2, 0, g); for (const k of [-1, 1]) E.ico(.05, 0, rib, k * .05, hh + .035, 0, g).scale.set(1.2, .7, .7); return g; }
function firework(s, x, y, z, col, at, seed) {
  const r = rng(seed), n = 50, o = new THREE.InstancedMesh(new THREE.OctahedronGeometry(.018, 0), E.glow(col, 2), n), M = new THREE.Matrix4(); o.frustumCulled = false; s.add(o);
  const d = [...Array(n)].map(() => { const a = r() * 6.283, u = r() * 2 - 1, q = Math.sqrt(1 - u * u); return [Math.cos(a) * q, u, .5 + r() * .5]; });
  o.tick = t => { const k = (((t - at) % 1.4) + 1.4) % 1.4 / 1.1, on = t >= at && k < 1; d.forEach(([a, b, e], i) => { const q = (1 - (1 - clamp(k)) ** 3) * .34 * e, sc = on ? (1 - k) * (.6 + e) : 0; M.makeScale(sc, sc, sc).setPosition(x + a * q, y + b * q - k * k * .12, z); o.setMatrixAt(i, M); }); o.instanceMatrix.needsUpdate = true; };
  o.tick(0); return o;
}

// ---------- grandpa's living room: brick-red wall, fireplace, a snowy window, a wall clock ----------
function room() {
  const s = new THREE.Scene(), cam = E.camera(38), g = new THREE.Group(); s.background = C('#7a2c34');
  E.box(8, 5, .14, '#a8424a', 0, 2.3, -1.95, g);
  for (let i = 0; i < 17; i++) E.box(.07, 4.6, .02, '#b95258', -3.2 + i * .4, 2.4, -1.87, g);
  E.box(8, .8, .06, '#7a4a34', 0, .4, -1.84, g); E.box(8, .07, .09, '#e8c08a', 0, .82, -1.82, g);
  for (let i = 0; i < 22; i++) E.box(.36, .06, 6, i % 2 ? '#a86a44' : '#96593a', -3.8 + i * .365, -.035, .9, g);
  E.cyl(1.25, 1.25, .012, 28, '#3a5a9a', 0, .004, .1, g); E.cyl(1.0, 1.0, .016, 28, '#e8c87a', 0, .006, .1, g); E.cyl(.86, .86, .02, 28, '#c85048', 0, .008, .1, g);
  // fireplace
  const FX = -1.15; E.box(1.0, 1.05, .34, '#c9a184', FX, .52, -1.72, g); E.box(1.18, .09, .46, '#6a3a28', FX, 1.09, -1.68, g); E.box(.6, .62, .06, '#2a1418', FX, .36, -1.54, g);
  for (let i = 0; i < 5; i++) E.box(.19, .12, .02, '#a87860', FX - .38 + i * .19, .84 + (i % 2) * .02, -1.545, g);
  ['#4fd8ff', '#ffd23f', '#ff6a8a'].forEach((c, i) => { E.box(.11, .2, .06, c, FX - .3 + i * .3, .93 - .04, -1.5, g); E.box(.15, .07, .065, c, FX - .28 + i * .3, .78, -1.5, g); });
  // window
  const WX = .9, WY = 1.95; E.box(1.12, 1.32, .08, '#fff1dc', WX, WY, -1.86, g);
  s.add(E.bake(g, .05));
  const skyM = new THREE.MeshBasicMaterial({ color: '#2a3a8a' }), pane = E.box(.98, 1.18, .02, skyM, WX, WY, -1.81, s); pane.castShadow = false;
  const hills = []; for (let i = 0; i < 4; i++) { const q = E.cyl(.22, .22, .012, 16, E.glow('#c8d8ff', .9), WX - .36 + i * .24, WY - .59 + (i % 2) * .03, -1.795, s); q.rotation.x = Math.PI / 2; q.scale.z = .55; q.castShadow = false; hills.push(q); }
  const moon = E.cyl(.1, .1, .012, 20, E.glow('#fff2c0', 1.4), WX + .22, WY + .33, -1.792, s); moon.rotation.x = Math.PI / 2; moon.castShadow = false;
  for (const [w, hh] of [[.05, 1.2], [1.0, .05]]) E.box(w, hh, .03, '#fff1dc', WX, WY, -1.77, s).castShadow = false;
  E.box(1.24, .08, .2, '#fff1dc', WX, WY - .68, -1.8, s);
  const snow = E.gust(40, V(WX, WY + .55, -1.76), V(WX, WY - .5, -1.76), { spread: .38, size: .011, speed: .2 }); s.add(snow);
  // clock
  const CX = -.25, CY = 2.45; E.cyl(.27, .27, .06, 24, '#e8b84a', CX, CY, -1.84, s).rotation.x = Math.PI / 2; E.cyl(.22, .22, .07, 24, '#fff6e4', CX, CY, -1.83, s).rotation.x = Math.PI / 2;
  for (let i = 0; i < 12; i++) E.box(.014, .035, .01, '#3a2030', CX + Math.sin(i / 12 * 6.283) * .18, CY + Math.cos(i / 12 * 6.283) * .18, -1.79, s).rotation.z = -i / 12 * 6.283;
  const hand = (len, w) => { const p = new THREE.Group(); p.position.set(CX, CY, -1.78); s.add(p); E.box(w, len, .01, '#2a1420', 0, len / 2, 0, p).castShadow = false; return p; }, hr = hand(.11, .022), mn = hand(.17, .015);
  hr.rotation.z = 0; mn.rotation.z = .5;
  // garland and fire
  const gar = []; for (let i = 0; i < 19; i++) { const u = i / 18, b = E.ico(.032, 1, E.glow(['#ffd23f', '#ff7a9a', '#7dffea'][i % 3], 2.1), lerp(-2, 2, u), 3.05 - Math.abs(Math.sin(u * Math.PI * 2)) * .18, -1.78, s); b.castShadow = false; gar.push(b); }
  const flames = [0, 1, 2, 3].map(i => { const f = E.mesh(new THREE.ConeGeometry(.08, .3, 6), E.glow(['#ff7a2a', '#ffc040'][i % 2], 1.7), FX - .16 + i * .11, .24, -1.48, s); f.castShadow = false; return f; });
  const fire = new THREE.PointLight('#ff9a40', 2.6, 3.5, 1.3); fire.position.set(FX, .7, -1.1); s.add(fire);
  const mo = E.motes(40, [2.6, 2.4, 1.2], { col: '#ffd9a0', k: 1.7, size: .01, rise: .08 }); s.add(mo);
  E.sunLight(s, V(-.5, .75, .65), '#ffd2a8', 1.45, { target: V(0, 1.1, 0), area: 4 }); E.ambient(s, '#fff0e4', '#7a4a6a', 1.12); E.rimLight(s, V(.3, .35, 4), '#fff2e6', 1.05); E.rimLight(s, V(2.2, 1.2, -.3), '#7ab0ff', 1.2); E.rimLight(s, V(-2.2, 1.2, -.3), '#ffb060', 1.0);
  return { s, cam, skyM, hills, snow, moon, tick(t) { mo.tick(t); snow.tick(t); gar.forEach((b, i) => b.scale.setScalar(.8 + .4 * Math.max(0, Math.sin(t * 4 + i * 2.1)))); flames.forEach((f, i) => { const k = .8 + .35 * Math.abs(Math.sin(t * 9 + i * 2.2)); f.scale.set(1, k, 1); f.position.y = .1 + .15 * k; }); fire.intensity = 2.4 + Math.sin(t * 13) * .35; } };
}
const LOOK = { fog: '#7a3a44', fogSun: '#ffc0a0', fogD: .002, fogH: 0, sun: V(-.5, .75, .65), bloom: .22, bloomTh: 1.1, ex: 1.12, sat: 1.12, lift: '#100810', vig: .34, capY: .775 };

export const scenes = {
  // 1. Do not blink! You are the tree now
  nose() {
    const w = room(), { s, cam } = w, h = tree(s, -.25, 0, .12), d = old(s, .47, .02, -.62); d.position.y = -.04;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); h.tick(t); const a = line.talk(t), hit = .3, j = bang(t, hit, 22);
      h.spread(t, 1.2, { hy: .1, tilt: j * .06, hx: .03 }); eyes(h, { smile: -.2, mouth: .42, brow: .9, tilt: .4, lookY: -.9, lookX: .2, open: 1.3 }, t + .9, { lid: .0, pupil: .6 });
      h.nb.scale.setScalar(1 + .45 * Math.max(0, j) + .9 * Math.exp(-t * 7));
      d.setPose({ ...pose.idle(t), lean: .1, hy: -.1, hz: .08, aL: .3, zL: .3, aR: 1.5, zR: .1 + Math.sin(t * 9) * .05, eR: .5 }); eyes(d, { smile: .7, mouth: mouth(a, .08), brow: -.25, tilt: -.5, lookX: -.7 }, t + 2, { lid: .22 });
      shot(cam, t, [V(.08, 1.45, 4.15), V(.1, 1.3, 0)], [V(.09, 1.47, 4.5), V(.08, 1.24, 0)], t / dur, { hand: .012, roll: j * .04 });
      return { ...LOOK, focus: cam.position.z - .25, blur: .14, capY: .79 }; } };
  },
  // 2. Grandpa, I am a human, actually!
  human() {
    const w = room(), { s, cam } = w, h = tree(s, -.05, 0, .1), sh = E.shout(9, .5, '#ffd23f'); sh.position.set(-.05, 1.55, -.45); s.add(sh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 2); h.tick(t + 2); const a = line.talk(t), man = line.word('человек') || dur * .6, u = seg(t, man - .1, man + .1);
      sh.tick(t, a * .7); h.spread(t, 1.2 + u * .9 + Math.sin(t * 14) * .08 * u, { hx: -.05, hz: Math.sin(t * 9) * .06, y: Math.abs(Math.sin(t * 9)) * .03 });
      eyes(h, { smile: -.6, mouth: mouth(a, .15), brow: .5, tilt: .7, open: 1.15, lookY: .1 }, t + 1.4, { lid: .06, pupil: lerp(1, .7, u) });
      shot(cam, t, [V(.12, 1.35, 3.9), V(0, 1.22, 0)], [V(-.02, 1.4, 3.35), V(0, 1.27, 0)], t / dur, { hand: .025 });
      return { ...LOOK, focus: cam.position.z - .2, blur: .14, capY: .79 }; } };
  },
  // 3. And a cat is already climbing up your leg
  cat() {
    const w = room(), { s, cam } = w, h = tree(s, -.05, -.05), c = cat(s, .12, .05, .5, .5);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 4); h.tick(t + 4); const a = line.talk(t), name = line.word('кот') || dur * .6, sw = line.word('бля') || dur * .8, up = seg(t, 0, dur * .9), j = bang(t, name, 20);
      c.position.set(.14 - up * .06 + Math.sin(t * 13) * .02, .04 + up * .46, .53 - up * .1); c.rotation.z = Math.sin(t * 13) * .14; c.wag(t * 2); c.arms[0].rotation.set(-1.9 - Math.sin(t * 13) * .6, 0, -.3); c.arms[1].rotation.set(-1.9 + Math.sin(t * 13) * .6, 0, .3); c.setFace({ smile: .9, mouth: .25, brow: -.2, lookY: .6 }, t);
      h.spread(t, 1.35 + j * .3 + Math.sin(t * 12) * .05, { hx: .2, hy: .06, tilt: j * .08, y: Math.abs(j) * .08 });
      eyes(h, mixMood({ smile: -.3, mouth: .3, brow: .6, lookY: -1, open: 1.2 }, { ...mood.shock, mouth: mouth(a, .35), lookY: -1 }, seg(t, name - .15, name + .05)), t + .8, { lid: .02, pupil: t > sw ? .45 : .7 });
      shot(cam, t, [V(.15, 1.55, 3.9), V(0, 1.02, 0)], [V(-.05, 1.6, 3.55), V(0, 1.05, 0)], t / dur, { hand: .02, roll: j * .05 });
      return { ...LOOK, focus: cam.position.z - .4, blur: .12, capY: .13 }; } };
  },
  // 4. Three days unshaven? Prickly, you will do!
  beard() {
    const w = room(), { s, cam } = w, h = tree(s, -.3, 0, .25), d = old(s, .5, .15, -.7); d.position.y = -.03; const c = cat(s, -.62, .5, .3, .3);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 6); h.tick(t + 6); const a = line.talk(t), pr = line.word('колюч') || dur * .5, ok = line.word('год') || dur * .75, ouch = bang(t, pr, 22);
      c.position.y = .5 + Math.sin(t * 7) * .02; c.wag(t); c.setFace({ smile: .7, lookX: .8 }, t);
      d.setPose({ ...pose.idle(t), lean: .06, hy: -.05, hz: -.06, aR: t < pr ? 1.45 : 1.45 - seg(t, pr, pr + .2) * .5, zR: .05, eR: t < pr ? .45 + Math.sin(t * 11) * .12 : .6 + Math.sin(t * 30) * .2 * Math.exp(-(t - pr) * 3), aL: t > ok ? 1.2 : .2, zL: .4, eL: t > ok ? 1.9 : .3 });
      eyes(d, { smile: t > ok ? 1 : -.1, mouth: mouth(a, .06), brow: t > pr ? .9 : .3, tilt: -.3, lookX: -.7, squint: t > ok ? 1 : 0 }, t + 2.4, { lid: t > ok ? .25 : .1, pupil: 1 });
      h.spread(t, 1.15, { hz: ouch * .1, hy: .12, hx: .05 }); eyes(h, { smile: -.4, mouth: .12, brow: .4, tilt: .8, lookX: .9, lookY: -.4 }, t + 1, { lid: .34, pupil: .9 });
      shot(cam, t, [V(.12, 1.42, 4.45), V(.08, 1.22, 0)], [V(.04, 1.4, 4.1), V(.08, 1.22, 0)], t / dur, { hand: .012 });
      return { ...LOOK, focus: cam.position.z - .3, blur: .12, capY: .79 }; } };
  },
  // 5. PearMind, message mum: help!
  call() {
    const w = room(), { s, cam } = w, h = tree(s, -.22, -.1, .3), stool = new THREE.Group(); E.cyl(.2, .2, .05, 14, '#8a4f30', .45, .66, .4, stool); E.cyl(.035, .05, .66, 7, '#6a3a26', .45, .33, .4, stool); s.add(stool);
    const p = pear(s, .45, .69, .4, .46, -.45), sh = E.shout(9, .5, '#ffd23f'); sh.position.set(-.24, 1.55, -.45); s.add(sh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 8); h.tick(t + 8); const a = line.talk(t);
      sh.tick(t, a * .7); h.spread(t, 1.5 + Math.sin(t * 12) * .25, { hy: .34, hx: .1, tilt: Math.sin(t * 7) * .04 }); eyes(h, { smile: -.8, mouth: mouth(a, .15), brow: .6, tilt: .9, tear: .5, lookX: .9, lookY: -.6, open: 1.1 }, t + 2, { lid: .06, pupil: 1.2 });
      p.hop(t, .12, 4); eyes(p, { smile: .3, mouth: .08, brow: .6, lookX: -.8, lookY: .7 }, t + 1, { lid: .05 });
      shot(cam, t, [V(.12, 1.5, 4.15), V(0, 1.18, 0)], [V(0, 1.45, 3.75), V(.02, 1.18, 0)], t / dur, { hand: .025 });
      return { ...LOOK, focus: cam.position.z - .3, blur: .1, capY: .79 }; } };
  },
  // 6. Sent! Mum asks: where is the star?!
  promo() {
    const w = room(), { s, cam } = w, h = tree(s, -.42, -.45, .3), stool = new THREE.Group(); E.cyl(.22, .22, .05, 14, '#8a4f30', .2, .44, .55, stool); E.cyl(.04, .055, .44, 7, '#6a3a26', .2, .22, .55, stool); s.add(stool);
    const p = pear(s, .2, .47, .55, .6, -.15), lk = new THREE.PointLight('#5dffa8', 1.8, 2.5, 1.4); lk.position.set(.2, 1.1, 1.3); s.add(lk);
    const bubble = (text, bg, ink, x, y, ww) => { const g = new THREE.Group(); const q = E.sign(text, { w: ww, h: .2, bg, ink, size: .6 }); q.material.emissive = C('#ffffff'); q.material.emissiveMap = q.material.map; q.material.emissiveIntensity = .3; g.add(q); g.position.set(x, y, .15); s.add(g); return g; };
    const out = bubble('Мам, спасай!', '#d8ffd0', '#14361c', .22, 1.72, .7), inc = bubble('А где ЗВЕЗДА?!', '#ffffff', '#3a1830', .25, 1.45, .78);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 10); h.tick(t + 10); const a = line.talk(t), mum = line.word('мама') || dur * .35, star = line.word('где') || dur * .65, u = seg(t, mum - .1, mum + .2), v = seg(t, star, star + .2);
      p.hop(t, .08 + .22 * a, 6); p.rotation.y = -.15 + Math.sin(t * 3) * .08; eyes(p, { smile: .9, mouth: mouth(a), brow: .2 + v * .7, blush: .6, lookX: -.2 + v * .4 }, t + 1.3, { lid: .08, pupil: lerp(1, 1.25, v) });
      out.scale.setScalar(Math.max(.01, back(seg(t, .1, .35)))); inc.visible = u > .01; inc.scale.setScalar(Math.max(.01, back(u)) * (1 + .08 * Math.max(0, bang(t, star, 18))));
      h.spread(t, 1.15, { hy: .22, hx: .06, lean: .03 }); eyes(h, mixMood({ smile: .3, mouth: .1, brow: .5, lookX: .8, lookY: -.4 }, { ...mood.shock, mouth: .6, lookX: .9 }, v), t + 2.6, { lid: .05, pupil: lerp(1.1, .6, v) });
      shot(cam, t, [V(.1, 1.45, 4.4), V(0, 1.14, 0)], [V(0, 1.4, 3.95), V(.02, 1.14, .1)], t / dur, { hand: .01 });
      return { ...LOOK, ex: .99, vig: .44, focus: cam.position.z - .45, blur: .07, ad: seg(t, .08, .4), capY: .775 }; } };
  },
  // 7. The kitty jumps straight onto the top of your head
  star() {
    const w = room(), { s, cam } = w, h = tree(s, -.06, 0, .08), c = cat(s, .7, .3, .4, .44);
    const st = [...Array(10)].map(() => { const q = E.ico(.028, 0, E.glow('#ffe27a', 2.4), 0, 0, 0, s); q.castShadow = false; return q; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 12); h.tick(t + 12); const a = line.talk(t), go = (line.word('прыг') || dur * .4) - .1, k = clamp((t - go) / .5), land = go + .5, j = bang(t, land, 20), top = 1.67 - Math.max(0, j) * .06;
      c.position.set(lerp(.62, -.06, ease(k)), lerp(.02, top, k) + Math.sin(Math.PI * k) * .55, lerp(.55, .02, k)); c.rotation.z = Math.sin(Math.PI * k) * .7; c.scale.set(.44 * (1 + Math.max(0, j) * .2), .44 * (1 - Math.max(0, j) * .25), .44); c.wag(t * 1.5);
      c.arms[0].rotation.set(0, 0, -(k > 0 && k < 1 ? 1.8 : .1 + seg(t, land + .2, land + .4) * 2.2)); c.arms[1].rotation.set(0, 0, k > 0 && k < 1 ? 1.8 : .1 + seg(t, land + .2, land + .4) * 2.2); c.setFace({ smile: 1, mouth: t > land ? .35 : .1, brow: .5, squint: t > land + .2 ? 1 : 0 }, t);
      h.spread(t, 1.2, { hz: j * .09, y: -Math.max(0, j) * .06 }); eyes(h, t < land ? { smile: -.2, mouth: .5, brow: .9, lookX: .9 * (1 - k), lookY: k, open: 1.3 } : { smile: -.3, mouth: .1, brow: .5, tilt: .8, lookY: 1 }, t + 1.5, { lid: t < land ? .02 : .18, pupil: .85 });
      st.forEach((q, i) => { const u = (t - land - .15) * 1.3 - i * .05, an = i / 10 * 6.283; q.visible = u > 0 && u < 1; q.position.set(-.06 + Math.cos(an) * (.2 + u * .45), 2.0 + Math.sin(an) * (.15 + u * .3), .1); q.scale.setScalar(Math.max(.01, Math.sin(Math.PI * clamp(u)))); });
      shot(cam, t, [V(.12, 1.65, 4.5), V(0, 1.35, 0)], [V(-.02, 1.7, 3.95), V(-.02, 1.48, 0)], t / dur, { hand: .014, roll: j * .04 });
      return { ...LOOK, focus: cam.position.z - .25, blur: .1, capY: .13 }; } };
  },
  // 8. Midnight: they put presents at your feet
  gifts() {
    const w = room(), { s, cam } = w, h = tree(s, -.05, -.1), c = cat(s, -.05, 1.66, -.08, .42), d = old(s, .78, .05, -.75), gr = old(s, -.8, .05, .75, GRAN);
    const G = [['#ff5d73', '#ffd23f', -.42, .5, .3, .24], ['#4fb8ff', '#fff1dc', .42, .55, .26, .3], ['#ffd23f', '#c05ab0', 0, .74, .32, .2], ['#8a6af0', '#7dffea', -.2, .98, .2, .17], ['#5ad08a', '#ff6a8a', .27, .98, .2, .2]].map(([col, rib, x, z, ww, hh]) => { const q = gift(col, rib, ww, hh); q.position.set(x, 0, z); s.add(q); return q; });
    const fw = [firework(s, .72, 2.2, -1.74, '#ffd23f', 0, 3), firework(s, 1.08, 1.9, -1.74, '#ff6fa8', .45, 4)];
    const warm = new THREE.PointLight('#ffd27a', 1.6, 2.5, 1.4); warm.position.set(0, .8, 1.4); s.add(warm);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 14); h.tick(t + 14); fw.forEach(f => f.tick(t + .3)); const a = line.talk(t), put = line.word('под') || dur * .4;
      G.forEach((q, i) => { const k = clamp((t - .25 - i * .34) / .32); q.visible = k > 0; q.position.y = (1 - k * k) * 1.0; q.scale.set(1, 1 - .25 * Math.max(0, bang(t, .57 + i * .34, 20)), 1); });
      for (const [p, k] of [[d, 1], [gr, -1]]) { const b = .5 + .5 * Math.sin(t * 5 + k); p.setPose({ ...pose.idle(t, k), lean: .18 + b * .12, aL: .7 + b * .4, aR: .7 + b * .4, zL: .2, zR: .2, eL: .4, eR: .4, hx: -.08 }); eyes(p, { smile: .9, mouth: .2 + .2 * b, brow: .4, lookY: -.6 }, t + k + 3, { lid: .2 }); }
      h.spread(t, 1.2); eyes(h, { smile: t > put ? .5 : .1, mouth: .12, brow: .8, lookY: -1, open: 1.25 }, t + 1, { lid: .1, pupil: 1.25 });
      c.wag(t); c.setFace({ smile: .9, lookY: -.8 }, t + 1); c.arms[0].rotation.set(0, 0, -.15); c.arms[1].rotation.set(0, 0, .15);
      shot(cam, t, [V(.15, 2.1, 5.3), V(0, 1.12, 0)], [V(-.05, 1.9, 4.75), V(0, 1.1, 0)], t / dur, { hand: .012 });
      return { ...LOOK, focus: cam.position.z - .3, blur: .06, capY: .13 }; } };
  },
  // 9. And everyone hugs you, for the first time all year
  hug() {
    const w = room(), { s, cam } = w, h = tree(s, 0, -.05), c = cat(s, 0, 1.66, -.03, .42), d = old(s, .9, .15, -1.1), gr = old(s, -.9, .15, 1.1, GRAN);
    const hearts = [0, 1, 2, 3, 4].map(() => { const q = E.heart('#ff5f8a', .55); s.add(q); return q; });
    const warm = new THREE.PointLight('#ffb870', 2.0, 3, 1.4); warm.position.set(.2, 1.6, 1.4); s.add(warm);
    const mo = E.motes(50, [1.8, 1.6, .6], { col: '#ffe27a', k: 2.4, size: .013, rise: .18 }); mo.position.set(0, .4, .5); s.add(mo);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 16); h.tick(t + 16); mo.tick(t); const a = line.talk(t), hug = line.word('обним') || dur * .3, u = seg(t, hug - .5, hug + .2), first = line.word('впервые') || dur * .55;
      gr.position.set(lerp(-.9, -.66, u), -.2 * u, .15); d.position.set(lerp(.9, .68, u), -.24 * u, .15);
      gr.setPose({ ...pose.idle(t), lean: .1 * u, tilt: .06 * u, aL: 1.4 * u, zL: .15, eL: .5, aR: 1.3 * u, zR: .15, eR: .8, hz: .1 * u }); d.setPose({ ...pose.idle(t, 2), lean: .1 * u, tilt: -.06 * u, aR: 1.4 * u, zR: .15, eR: .5, aL: 1.3 * u, zL: .15, eL: .8, hz: -.1 * u });
      eyes(gr, { smile: 1, mouth: .1, brow: .3, squint: u > .8 ? 1 : 0, blush: 1 }, t + 3, { lid: .25 }); eyes(d, { smile: 1, mouth: .1, brow: .3, squint: u > .8 ? 1 : 0, blush: .8 }, t + 1, { lid: .25 });
      h.spread(t, 1.15 - u * .25, { hz: Math.sin(t * 2.5) * .08 }); eyes(h, { smile: .9, mouth: .08, brow: .5, tilt: .7, tear: seg(t, first, first + .4), blush: .9, lookY: -.1 }, t + 2, { lid: .2, pupil: 1.3 });
      c.wag(t * .7); c.setFace({ smile: .9, mouth: .05, squint: 1 }, t); c.arms[0].rotation.set(0, 0, -.15); c.arms[1].rotation.set(0, 0, .15);
      hearts.forEach((q, i) => { const k = clamp((t - first - i * .2) / 1.1); q.visible = k > 0 && k < 1; q.position.set((i - 2) * .26, 1.75 + k * .5 + (i % 2) * .1, .25); q.scale.setScalar(.6 * Math.sin(Math.PI * k)); });
      shot(cam, t, [V(.15, 1.65, 5.2), V(0, 1.2, 0)], [V(-.05, 1.55, 4.55), V(0, 1.25, 0)], t / dur, { hand: .008 });
      return { ...LOOK, bloom: .27, focus: cam.position.z - .25, blur: .08, capY: .13 }; } };
  },
  // 10. Good tree. You stand till March. Till MARCH?!
  march() {
    const w = room(), { s, cam } = w, h = tree(s, -.3, 0, .2), c = cat(s, -.3, 1.66, .0, .4), d = old(s, .47, .1, -.65); d.position.y = -.03;
    const tag = E.sign('МАРТ', { w: .5, h: .24, bg: '#ffffff', ink: '#2a7a3a', size: .7 }); tag.material.emissive = C('#ffffff'); tag.material.emissiveMap = tag.material.map; tag.material.emissiveIntensity = .25; tag.position.set(.34, 2.05, -.3); s.add(tag);
    const petals = E.leaves(60, [1.8, 2.2, .8], ['#ffb0c8', '#fff1dc', '#9ae07a'], 12); petals.position.set(0, .3, .5); s.add(petals);
    const extra = bauble('#ffd23f', .05); s.add(extra);
    const green = [0, 1, 2, 3].map(i => { const q = E.ico(.17, 1, E.glow(['#6ac85a', '#8ade6a'][i % 2], .95), .9 - .36 + i * .24, 1.45 + (i % 2) * .05, -1.785, s); q.scale.z = .08; q.castShadow = false; return q; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 18); h.tick(t + 18); petals.tick(t * 1.5); const a = line.talk(t), till = line.word('стоишь') || .8, yell = line(1), sw = line.word('пизд') || dur * .8, u = seg(t, till, till + .5), j = bang(t, yell, 20), me = t >= yell - .05;
      w.skyM.color.set('#2a3a8a').lerp(C('#8ad8ff'), u); w.moon.visible = u < .5; w.snow.visible = u < .5; green.forEach((q, i) => { q.visible = u > .2 + i * .1; }); w.hills.forEach(q => { q.visible = u < .5; });
      tag.visible = u > .05; tag.scale.setScalar(Math.max(.01, back(u))); tag.rotation.z = Math.sin(t * 5) * .08; petals.visible = u > .1;
      d.setPose({ ...pose.idle(t), lean: .06, hy: -.08, aR: me ? .5 : 1.2, zR: .2, eR: me ? .8 : 1.0 + Math.sin(t * 9) * .2 * (t < yell), aL: .2, zL: .3 });
      eyes(d, { smile: me ? .5 : .95, mouth: me ? .05 : mouth(a, .05), brow: me ? .8 : .1, tilt: -.3, lookX: -.7 }, t + 1.2, { lid: me ? .42 : .2 });
      h.spread(t, me ? 1.6 + Math.sin(t * 16) * .2 * Math.exp(-(t - yell)) : 1.15, { hz: j * .08, y: Math.abs(j) * .05 });
      eyes(h, me ? { smile: -.8, mouth: mouth(a, .25), brow: .7, tilt: t > sw ? -.6 : .8, open: 1.35, lookX: .5 } : { smile: .3, mouth: .08, brow: .4, tilt: .5, lookX: .8 }, t + 2, { lid: me ? .02 : .2, pupil: me ? .6 : 1.1 });
      s.updateMatrixWorld(true); extra.visible = t < yell; extra.position.copy(world(d.fR, 0, -d.fR.userData.L - .12, .05));
      c.wag(t); c.position.y = 1.66 + Math.max(0, j) * .1; c.setFace({ smile: .6, mouth: .05, brow: me ? .9 : .1, lookY: -.4 }, t + 2); c.arms[0].rotation.set(0, 0, -.15); c.arms[1].rotation.set(0, 0, .15);
      shot(cam, t, [V(.14, 1.65, 4.8), V(.08, 1.38, 0)], [V(-.02, 1.62, 4.45), V(.05, 1.38, 0)], t / dur, { hand: .014, roll: j * .05 });
      return { ...LOOK, focus: cam.position.z - .3, blur: .08, capY: .79 }; } };
  },
  // 11. Is your tree decorated already?
  ask() {
    const w = room(), { s, cam } = w, h = tree(s, -.08, 0, .06), c = cat(s, -.08, 1.66, .02, .4), pr = pear(s, .47, .55, .45, .34, -.3), stool = new THREE.Group(); E.cyl(.17, .17, .05, 14, '#8a4f30', .47, .52, .45, stool); E.cyl(.03, .045, .52, 7, '#6a3a26', .47, .26, .45, stool); s.add(stool);
    const fw = [firework(s, .75, 2.2, -1.74, '#ffd23f', 0, 13), firework(s, 1.05, 1.9, -1.74, '#5dffd8', .5, 14)];
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 20); h.tick(t + 20); fw.forEach(f => f.tick(t + .4)); const a = line.talk(t), wink = t > dur - .85 && t < dur - .45, pop = bang(t, .3, 20);
      h.spread(t, 1.2, { hz: Math.sin(t * 3) * .05 }); h.nb.scale.setScalar(1 + .4 * Math.max(0, pop)); eyes(h, { smile: .8, mouth: mouth(a, .08), brow: .5, tilt: .3, blush: .8 }, t + 2, { lid: wink ? [.97, .1] : .12, pupil: 1.1 });
      c.wag(t); c.setFace({ smile: .9, mouth: .1, brow: .3 }, t + 1); c.arms[0].rotation.set(0, 0, -.15); c.arms[1].rotation.set(0, 0, 1.9 + Math.sin(t * 8) * .35);
      pr.hop(t, .2, 5); eyes(pr, { smile: .95, mouth: .3, brow: .3, blush: .5, lookX: -.5, lookY: .5 }, t + 1.7, { lid: .06 });
      shot(cam, t, [V(.1, 1.7, 5.0), V(0, 1.42, 0)], [V(-.02, 1.65, 4.45), V(0, 1.4, 0)], t / dur, { hand: .008 });
      return { ...LOOK, focus: cam.position.z - .3, blur: .08, capY: .79, ad: seg(t, dur * .3, dur * .3 + .35), adText: { y: .13 } }; } };
  },
};
