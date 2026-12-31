// Episode 38: a few minutes to midnight, you peel a mandarin and it wants its jacket back. Aqua kitchen, a stopped clock.
import * as E from './engine.js';
const { THREE, V, C, Person, Pear, Mandarin, pose, mood, mix, mixMood, seg, ease, lerp, clamp, back, rng, shot } = E;

const HERO = { top: '#2f6fe0', pants: '#2c2f52', hair: '#e0a33c', skin: '#f3b48e', shoes: '#f4ead8', size: 1, seed: 57, scarf: '#ffd23f' };
const BARE = { ...HERO, top: '#f4f0f6', scarf: undefined };
const mouth = (a, base = .08) => base + .92 * a;
const bang = (t, a, k = 17) => t > a ? Math.exp(-(t - a) * 5) * Math.sin((t - a) * k) : 0;
const eyes = (p, m, t, o = {}) => p.stone(m, t, { lid: .03, red: 0, pupil: 1.05, ...o });
const person = (s, o, x, z, ry = 0) => { const p = E.redEyes(new Person(o)).at(x, z, ry); s.add(p); return p; };
const mando = (s, x, y, z, size = .6, ry = 0, seed = 101) => { const m = new Mandarin({ size, seed }); m.position.set(x, y, z); m.rotation.y = ry; s.add(m); return m; };
const pear = (s, x, y, z, size = .5, ry = 0) => { const p = new Pear({ size, eyes: 1.12 }); p.position.set(x, y, z); p.rotation.y = ry; s.add(p); return p; };
function strip(col = '#ff7a12') { // a curl of peel
  const g = new THREE.Group(), m = E.mat(col, { side: THREE.DoubleSide, emissive: '#a84400', emissiveIntensity: .2 }), w = E.mat('#ffe2b0', { side: THREE.DoubleSide });
  for (const [r, mm] of [[.16, m], [.15, w]]) { const q = E.mesh(new THREE.TorusGeometry(r, mm === m ? .045 : .03, 5, 16, Math.PI * 1.35), mm, 0, 0, 0, g); q.scale.z = .45; }
  g.traverse(o => { o.castShadow = false; }); return g;
}
function firework(s, x, y, z, col, at, seed) {
  const r = rng(seed), n = 48, o = new THREE.InstancedMesh(new THREE.OctahedronGeometry(.02, 0), E.glow(col, 2), n), M = new THREE.Matrix4(); o.frustumCulled = false; s.add(o);
  const d = [...Array(n)].map(() => { const a = r() * 6.283, u = r() * 2 - 1, q = Math.sqrt(1 - u * u); return [Math.cos(a) * q, u, .5 + r() * .5]; });
  o.tick = t => { const k = (((t - at) % 1.1) + 1.1) % 1.1 / .9, on = t >= at && k < 1; d.forEach(([a, b, e], i) => { const q = (1 - (1 - clamp(k)) ** 3) * .42 * e, sc = on ? (1 - k) * (.7 + e) : 0; M.makeScale(sc, sc, sc).setPosition(x + a * q, y + b * q - k * k * .12, z); o.setMatrixAt(i, M); }); o.instanceMatrix.needsUpdate = true; };
  o.tick(0); return o;
}

// ---------- the kitchen at night: aqua tiles, a snowy window, a big wall clock, a table with a checked cloth ----------
const TY = .78; // table top
function kitchen({ table = true, tz = .35, clockX = -.62, clockY = 2.2 } = {}) {
  const s = new THREE.Scene(), cam = E.camera(38), g = new THREE.Group(); s.background = C('#155a66');
  E.box(8, 5, .14, '#1f7a86', 0, 2.3, -1.9, g);
  for (let i = 0; i < 17; i++) for (let j = 0; j < 5; j++) E.box(.24, .24, .03, (i + j) % 2 ? '#2b93a0' : '#35a3ad', -2.1 + i * .26, .65 + j * .26, -1.82, g);
  for (let i = 0; i < 22; i++) E.box(.36, .06, 6, i % 2 ? '#c99a6a' : '#b8875a', -3.8 + i * .365, -.035, .9, g);
  // window
  const WX = .78, WY = 2.05; E.box(1.0, 1.14, .08, '#fff1dc', WX, WY, -1.82, g);
  // shelf with jars
  E.box(1.1, .06, .26, '#fff1dc', -.8, 1.55, -1.72, g); [['#ff8a5c', -1.15], ['#ffd23f', -.85], ['#ff6f9c', -.55]].forEach(([c, x]) => { E.cyl(.09, .09, .2, 10, c, x, 1.68, -1.72, g); E.cyl(.095, .095, .04, 10, '#fff6e4', x, 1.8, -1.72, g); });
  if (table) { E.box(1.9, .07, 1.0, '#e8584a', 0, TY - .045, tz, g); for (let i = 0; i < 10; i++) for (let j = 0; j < 5; j++) if ((i + j) % 2) E.box(.19, .006, .2, '#fff1dc', -.855 + i * .19, TY - .008, tz - .4 + j * .2, g); for (const x of [-.82, .82]) for (const z of [-.38, .38]) E.cyl(.04, .03, TY - .08, 7, '#8a5030', x, (TY - .08) / 2, tz + z, g); }
  s.add(E.bake(g, .05));
  const sky = E.box(.86, 1.0, .02, new THREE.MeshBasicMaterial({ color: '#243a9a' }), WX, WY, -1.76, s); sky.castShadow = false;
  const moon = E.cyl(.09, .09, .012, 20, E.glow('#fff2c0', 1.4), WX + .22, WY + .28, -1.745, s); moon.rotation.x = Math.PI / 2; moon.castShadow = false;
  for (const [w, h] of [[.045, 1.0], [.86, .045]]) E.box(w, h, .03, '#fff1dc', WX, WY, -1.72, s).castShadow = false;
  const snow = E.gust(40, V(WX, WY + .46, -1.73), V(WX, WY - .42, -1.73), { spread: .34, size: .011, speed: .2 }); s.add(snow);
  // clock
  const CX = clockX, CY = clockY, cg = new THREE.Group(); cg.position.set(CX, CY, -1.76); s.add(cg);
  E.cyl(.38, .38, .07, 28, '#ffc23a', 0, 0, 0, cg).rotation.x = Math.PI / 2; E.cyl(.31, .31, .08, 28, '#fffaf0', 0, 0, .005, cg).rotation.x = Math.PI / 2;
  for (let i = 0; i < 12; i++) E.box(i % 3 ? .016 : .028, .055, .01, '#3a2030', Math.sin(i / 12 * 6.283) * .25, Math.cos(i / 12 * 6.283) * .25, .05, cg).rotation.z = -i / 12 * 6.283;
  const hand = (len, w, z) => { const p = new THREE.Group(); p.position.z = z; cg.add(p); E.box(w, len, .012, '#2a1420', 0, len / 2 - .02, 0, p).castShadow = false; return p; }, hr = hand(.17, .04, .06), mn = hand(.27, .026, .075);
  hr.rotation.z = .08; mn.rotation.z = .11;
  const bells = [-1, 1].map(k => { const b = E.ico(.1, 1, '#ffc23a', k * .24, .4, 0, cg); b.scale.y = .7; return b; });
  const gar = []; for (let i = 0; i < 19; i++) { const u = i / 18, b = E.ico(.032, 1, E.glow(['#ffd23f', '#ff7a9a', '#7dffea'][i % 3], 2.1), lerp(-2, 2, u), 2.92 - Math.abs(Math.sin(u * Math.PI * 2)) * .16, -1.74, s); b.castShadow = false; gar.push(b); }
  const mo = E.motes(40, [2.4, 2.4, 1.2], { col: '#ffe0a0', k: 1.7, size: .01, rise: .08 }); s.add(mo);
  E.sunLight(s, V(.5, .75, .65), '#ffe0b8', 1.45, { target: V(0, 1.1, 0), area: 4 }); E.ambient(s, '#f4fbff', '#6a5a72', 1.15); E.rimLight(s, V(-.3, .35, 4), '#fff2e6', 1.05); E.rimLight(s, V(2.2, 1.2, -.3), '#ff9a5a', 1.3); E.rimLight(s, V(-2.2, 1.2, -.3), '#5ab8ff', 1.1);
  return { s, cam, sky, moon, snow, cg, hr, mn, tick(t, ring = 0) { mo.tick(t); snow.tick(t); gar.forEach((b, i) => b.scale.setScalar(.8 + .4 * Math.max(0, Math.sin(t * 4 + i * 2.1)))); cg.rotation.z = Math.sin(t * 34) * .09 * ring; bells.forEach((b, i) => b.position.y = .4 + Math.abs(Math.sin(t * 40 + i * 1.5)) * .05 * ring); } };
}
const LOOK = { fog: '#1f5a66', fogSun: '#ffd0a0', fogD: .002, fogH: 0, sun: V(.5, .75, .65), bloom: .22, bloomTh: 1.1, ex: 1.12, sat: 1.14, lift: '#04080c', vig: .33, capY: .79 };
function bowl(s, x, z) { const g = new THREE.Group(); g.position.set(x, TY, z); s.add(g); E.cyl(.27, .17, .13, 14, '#4a7ae0', 0, .065, 0, g); return g; }

export const scenes = {
  // 1. Give my jacket back!
  grab() {
    const w = kitchen(), { s, cam } = w, h = person(s, HERO, -.27, -.2, .15), m = mando(s, .2, TY, .62, .66, -.12), p = strip(), sh = E.shout(9, .42, '#ffe27a'); h.position.y = .2;
    sh.position.set(-.27, 1.85, -.55); s.add(sh); p.position.set(-.27, 1.02, .72); p.scale.setScalar(.85); s.add(p);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); const a = line.talk(t), j = bang(t, .02, 20);
      sh.tick(t, .3 + a * .6); m.hop(t, .5, 11); const sw = Math.sin(t * 16); m.arm(0, 1.0 + sw * .4, 1.5).arm(1, 1.0 - sw * .4, 1.1); eyes(m, { smile: -.8, mouth: mouth(a, .45), brow: -.2, tilt: -.7, lookX: -.5, lookY: .5, open: 1.2 }, t + 1.2, { lid: .08, pupil: .8 });
      h.setPose({ ...pose.idle(t), lean: .05, hx: .12, hy: .08, aR: 1.0, zR: .55, eR: 1.3, aL: .6, zL: .2, eL: .9 }); eyes(h, { ...mood.shock, mouth: .5, lookY: -1, lookX: .4 }, t + 2, { lid: .0, pupil: .55 });
      p.rotation.z = -.6 + sw * .15; p.position.y = 1.02 + j * .06;
      shot(cam, t, [V(.04, 1.75, 3.9), V(-.02, 1.38, 0)], [V(.06, 1.68, 3.55), V(0, 1.34, .1)], t / dur, { hand: .02, roll: j * .06 });
      return { ...LOOK, focus: cam.position.z - .4, blur: .08 }; } };
  },
  // 2. Are you crazy?! It is freezing out there!
  cold() {
    const w = kitchen(), { s, cam } = w, m = mando(s, -.02, TY, .5, .92), fl = E.gust(70, V(1.1, 2.1, .1), V(-1.0, .9, .9), { spread: .7, size: .012, speed: .6 }), b = bowl(s, -.62, -.05); s.add(fl);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 2); fl.tick(t); const a = line.talk(t), cuss = line.word('оху') || .5, frost = line.word('там') || dur * .65, j = bang(t, cuss, 20);
      m.hop(t, .12 + Math.max(0, j) * .6, 9); m.shiver(t, seg(t, frost - .2, frost + .1)); const k = seg(t, frost - .15, frost + .15); m.arm(0, lerp(.4, 1.5, k), lerp(1.9, -.5, k)).arm(1, lerp(.4, 1.5, k), lerp(1.9 + Math.sin(t * 13) * .4, -.5, k));
      eyes(m, mixMood({ smile: -.7, mouth: mouth(a, .2), brow: -.3, tilt: -.8 }, { smile: -.6, mouth: mouth(a, .2), brow: .5, tilt: .8, tear: .7, lookX: .6, open: 1.15 }, k), t + .7, { lid: .04, pupil: lerp(.8, 1.3, k) });
      shot(cam, t, [V(.1, 1.5, 3.15), V(0, 1.16, .4)], [V(-.04, 1.45, 2.75), V(0, 1.16, .45)], t / dur, { hand: .025, roll: j * .05 });
      return { ...LOOK, tint: '#cfe4ff', focus: cam.position.z - .65, blur: .2 }; } };
  },
  // 3. The mandarin yells and covers its bum
  gape() {
    const w = kitchen({ tz: .3 }), { s, cam } = w, h = person(s, HERO, -.4, -.45, .35), m = mando(s, .16, TY, .55, .6, -.1), b = bowl(s, -.52, .3);
    const oth = [[-.14, .12, .02], [.13, .12, .03], [0, .2, -.06]].map(([x, y, z], i) => { const q = mando(b, x, y - .06, z, .3, .12 * (1 - i), 111 + i); return q; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 4); const a = line.talk(t), bum = line.word('прикр') || dur * .5, k = seg(t, bum - .1, bum + .25);
      m.hop(t, .3 * (1 - k), 9); m.rotation.y = -.1 + Math.sin(k * Math.PI) * 1.0; m.arm(0, lerp(1.2, -.8, k), lerp(1.6, .15, k)).arm(1, lerp(1.2, -.8, k), lerp(1.6, .15, k)); eyes(m, { smile: -.6 + k * .4, mouth: .65 * (1 - k) + .1, brow: .3, tilt: .5, blush: k, lookX: .2, open: 1.1 }, t + 1, { lid: .06 + k * .1, pupil: 1 });
      h.setPose({ ...pose.idle(t), lean: .14, hx: .12, hy: .3, aL: .4, aR: .4, zL: .35, zR: .35, eL: 1.1, eR: 1.1 }); eyes(h, { ...mood.shock, mouth: .35 + .2 * k, lookY: -.9, lookX: .8 }, t + 2.3, { lid: .02, pupil: .65 });
      oth.forEach((q, i) => { const up = seg(t, bum + i * .12, bum + .25 + i * .12); q.position.y = .06 + (i === 2 ? .08 : 0) + up * .05; eyes(q, { ...mood.shock, mouth: .5 * up, lookX: .8 }, t + i, { lid: lerp(.95, .02, up), pupil: .7 }); q.arm(0, 0, .3 + up * 1.8).arm(1, 0, .3 + up * 1.8); });
      shot(cam, t, [V(.12, 1.8, 4.1), V(-.05, 1.2, .1)], [V(0, 1.68, 3.65), V(-.03, 1.17, .2)], t / dur, { hand: .015 });
      return { ...LOOK, focus: cam.position.z - .45, blur: .1 }; } };
  },
  // 4. And without him the New Year will not come
  clock() {
    const w = kitchen({ clockX: -.12, clockY: 2.22, tz: .45 }), { s, cam } = w, h = person(s, HERO, .42, -.35, -.35), m = mando(s, -.32, TY, .55, .52, .25);
    return { scene: s, cam, draw(t, dur, line) { const a = line.talk(t), ny = line.word('новый') || dur * .3, sw = line.word('пизд') || dur * .8, j = bang(t, sw, 20), stuck = bang(t, .35, 30);
      w.tick(t + 6); w.mn.rotation.z = .11 - Math.max(0, stuck) * .12 + (t > .35 ? Math.sin(t * 26) * .012 : 0); w.cg.rotation.z = stuck * .12; w.cg.scale.setScalar(1 + .12 * seg(t, ny - .2, ny + .3));
      m.hop(t, .08, 5); m.arm(0, 1.25, -.75).arm(1, 1.1, -.75); eyes(m, { smile: -.45, mouth: .06, brow: -.2, tilt: -.5, lookX: .8, lookY: .3 }, t + 3, { lid: .45, pupil: 1 });
      const up = 1 - seg(t, sw - .2, sw + .1); h.setPose({ ...pose.idle(t), hx: -.22 * up, hy: .28 * up - .1, aL: .2 + (1 - up) * 1.9, zL: .3 + (1 - up) * .5, eL: .3 + (1 - up) * 2.1, aR: .2 + (1 - up) * 1.9, zR: .3 + (1 - up) * .5, eR: .3 + (1 - up) * 2.1 });
      eyes(h, mixMood({ smile: -.3, mouth: .4, brow: .7, lookY: .8 * up, lookX: -.5, open: 1.25 }, { ...mood.scared, mouth: .6 }, 1 - up), t + 1, { lid: .03, pupil: .6 });
      shot(cam, t, [V(.1, 1.55, 4.55), V(0, 1.55, -.4)], [V(0, 1.55, 3.9), V(-.03, 1.55, -.4)], t / dur, { hand: .012, roll: j * .05 });
      return { ...LOOK, focus: cam.position.z + .3, blur: .06, capY: .13 }; } };
  },
  // 5. PearMind, set a timer, let him get dressed!
  call() {
    const w = kitchen({ tz: .4 }), { s, cam } = w, h = person(s, HERO, -.25, -.2, .25), p = pear(s, .42, TY, .55, .5, -.45), sh = E.shout(9, .5, '#ffd23f'); sh.position.set(-.25, 1.55, -.5); s.add(sh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 8); const a = line.talk(t);
      sh.tick(t, a * .75); h.setPose({ ...pose.idle(t), lean: .14, hy: .38, hx: .16, aL: 1.5 + Math.sin(t * 13) * .3, zL: .7, eL: 1.0, aR: 1.5 - Math.sin(t * 13) * .3, zR: .7, eR: 1.0 }); eyes(h, { smile: -.6, mouth: mouth(a, .15), brow: .5, tilt: .7, lookX: .9, lookY: -.6, open: 1.15 }, t + 2, { lid: .05, pupil: .9 });
      p.hop(t, .12, 4); eyes(p, { smile: .4, mouth: .08, brow: .7, lookX: -.8, lookY: .7 }, t + 1, { lid: .05 });
      shot(cam, t, [V(.15, 1.62, 4.15), V(0, 1.24, 0)], [V(.02, 1.55, 3.75), V(.03, 1.22, 0)], t / dur, { hand: .028 });
      return { ...LOOK, focus: cam.position.z - .3, blur: .1 }; } };
  },
  // 6. Three minutes! Move it, fruit!
  promo() {
    const w = kitchen({ tz: .4 }), { s, cam } = w, p = pear(s, .24, TY, .45, .68, -.28), m = mando(s, -.36, TY, .62, .46, .4);
    const lk = new THREE.PointLight('#5dffa8', 1.7, 2.5, 1.4); lk.position.set(.3, 1.6, 1.3); s.add(lk);
    const signs = ['3:00', '2:59', '2:58'].map(tx => { const q = E.sign(tx, { w: .62, h: .3, bg: '#0c241a', ink: '#6dff9a', size: .8 }); q.material.emissive = C('#ffffff'); q.material.emissiveMap = q.material.map; q.material.emissiveIntensity = .7; q.position.set(.14, 1.74, .3); s.add(q); return q; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 10); const a = line.talk(t), go = line.word('бегом') || dur * .5, k = seg(t, go - .1, go + .15), j = bang(t, go, 18);
      p.hop(t, .1 + .25 * a + Math.max(0, j) * .5, 6); eyes(p, { smile: .8 - k * .2, mouth: mouth(a), brow: .3, tilt: -.5 * k, lookX: -.7 * k, lookY: -.3 * k }, t + 1.3, { lid: .08 + .1 * k });
      const n = Math.min(2, Math.floor(Math.max(0, t - .7))); signs.forEach((q, i) => { q.visible = i === n; q.scale.setScalar(Math.max(.01, back(seg(t, .08, .35))) * (1 + .06 * Math.max(0, bang(t, .7 + n, 20)))); });
      m.hop(t, t > go ? .7 : .05, 12); m.arm(0, .2 + k, .6 + k * 1.4).arm(1, .2 + k, .6 + k * 1.4); eyes(m, mixMood({ smile: .1, mouth: .08, brow: .3, lookX: .9, lookY: .4 }, { ...mood.shock, mouth: .6, lookX: .9 }, k), t + 2.6, { lid: .06, pupil: lerp(1.1, .65, k) });
      shot(cam, t, [V(.08, 1.6, 3.9), V(0, 1.27, .2)], [V(0, 1.55, 3.5), V(.02, 1.27, .25)], t / dur, { hand: .012 });
      return { ...LOOK, ex: 1.02, focus: cam.position.z - .45, blur: .07, ad: seg(t, .08, .4) }; } };
  },
  // 7. The peel will not stick back on. He is shaking
  peel() {
    const w = kitchen(), { s, cam } = w, m = mando(s, .16, TY, .55, .72), h = person(s, HERO, -.34, -.3, .3), bits = [-1, 1, 0].map(() => { const q = strip(); q.scale.setScalar(.8); s.add(q); return q; }); h.position.y = .2;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 12); const a = line.talk(t), sh = line.word('тряс') || dur * .55, cuss = line.word('сука') || dur * .8;
      m.hop(t, .03, 4); m.shiver(t, .35 + .65 * seg(t, sh - .1, sh + .2)); m.arm(0, .9, .2 + Math.sin(t * 9) * .2 * (t < sh)).arm(1, .9, .2 - Math.sin(t * 9) * .2 * (t < sh));
      eyes(m, { smile: -.8, mouth: .12 + Math.abs(Math.sin(t * 31)) * .14 * seg(t, sh - .1, sh), brow: .5, tilt: .9, tear: seg(t, sh, sh + .3), lookY: t < sh ? -.6 : .4 }, t + 1.5, { lid: .1, pupil: 1.3 });
      bits.forEach((q, i) => { const at = .15 + i * .35, k = clamp((t - at) / .3), fall = clamp((t - at - .6) / .35), x = [-.13, .46, .18][i], y = [TY + .28, TY + .34, TY + .66][i];
        q.visible = t > at; q.position.set(lerp(.16 + (x - .16) * 2.6, x, ease(k)), lerp(y + .25, y, ease(k)) - fall * fall * (y - TY - .05), .84 + fall * .12); q.rotation.set(-fall * 1.35, 0, [1.9, -.7, .5][i] + fall * (i - 1) * .8); });
      h.setPose({ ...pose.idle(t), lean: .22, hx: .1, hy: .3 }); eyes(h, { ...mood.sad, mouth: .12, lookX: .8, lookY: -.6 }, t + 2.3, { lid: .2 });
      shot(cam, t, [V(.1, 1.72, 3.8), V(-.03, 1.28, .2)], [V(0, 1.66, 3.4), V(-.02, 1.27, .25)], t / dur, { hand: .016 });
      return { ...LOOK, tint: '#d8e8ff', focus: cam.position.z - .65, blur: .2, capY: .13 }; } };
  },
  // 8. You give him your sock. Almost clean
  sock() {
    const w = kitchen({ tz: .4 }), { s, cam } = w, h = person(s, HERO, -.45, -.15, .5), m = mando(s, .22, TY, .55, .72, -.15);
    const so = new THREE.Group(); s.add(so); ['#e8403c', '#f4f0e8', '#e8403c', '#f4f0e8'].forEach((c, i) => E.cyl(.085, .085, .075, 12, c, 0, -i * .075, 0, so)); E.ico(.1, 1, '#3fae6a', .06, -.32, 0, so).scale.set(1.4, .85, .95); so.traverse(o => { o.castShadow = false; });
    const stink = [0, 1, 2].map(() => { const q = E.ico(.035, 1, E.glow('#b8ff5a', 1.1), 0, 0, 0, s); q.castShadow = false; return q; }), hearts = [0, 1, 2].map(() => { const q = E.heart('#ff5f8a', .55); s.add(q); return q; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 14); const a = line.talk(t), giv = line.word('носок') || dur * .45, clean = line.word('почти') || dur * .7, k = clamp((t - giv) / .45), on = t > giv + .45, j = bang(t, giv + .45, 18);
      h.setPose({ ...pose.idle(t), lean: .12, hx: .05, hy: .12, aL: lerp(1.3, .3, seg(t, giv, giv + .4)), zL: .35, eL: .6, aR: .2, zR: .2 }); eyes(h, t < clean ? { smile: .5, mouth: .1, brow: .3, lookX: .8, lookY: -.4 } : { smile: .2, mouth: .12, brow: .7, tilt: .6, lookX: -.4, blush: 1 }, t + 1, { lid: .15 });
      so.visible = !on; const from = V(-.1, 1.12, .7), to = V(.22, 1.05, .8); so.position.copy(from).lerp(to, ease(k)); so.position.y += Math.sin(Math.PI * k) * .28; so.rotation.z = Math.sin(t * 5) * .15 + k * 1.6;
      m.wear(on ? 'sock' : null); m.hop(t, on ? .25 : .05, 6); m.shiver(t, on ? 0 : .7); m.scale.setScalar(.72 * (1 + Math.max(0, j) * .15)); m.arm(0, .1, on ? .9 : 1.4).arm(1, .1, on ? .9 : 1.4);
      eyes(m, on ? { smile: 1, mouth: .1, brow: .4, squint: 1, blush: 1 } : { smile: -.4, mouth: .2, brow: .6, tilt: .6, lookX: -.8, lookY: .4 }, t + 2, { lid: on ? .35 : .08, pupil: 1.2 });
      stink.forEach((q, i) => { const u = (t * .8 + i / 3) % 1; q.visible = t > clean; q.position.set(.02 + i * .18 + Math.sin(t * 5 + i * 2) * .04, 1.45 + u * .45, .6); q.scale.setScalar(Math.max(.01, Math.sin(Math.PI * u))); });
      hearts.forEach((q, i) => { const u = clamp((t - giv - .6 - i * .25) / 1.0); q.visible = u > 0 && u < 1; q.position.set(.5 + i * .08 - u * .1, 1.25 + u * .55, .6); q.scale.setScalar(.6 * Math.sin(Math.PI * u)); });
      shot(cam, t, [V(.1, 1.7, 4.0), V(-.02, 1.22, .2)], [V(.06, 1.58, 3.45), V(.04, 1.2, .3)], t / dur, { hand: .012 });
      return { ...LOOK, focus: cam.position.z - .5, blur: .1 }; } };
  },
  // 9. And the clock goes: bong! Twelve!
  bong() {
    const w = kitchen({ clockX: -.14, clockY: 2.22 }), { s, cam } = w, h = person(s, HERO, -.45, -.35, .3), m = mando(s, .28, TY, .5, .56, -.2); m.wear('sock');
    const fw = [firework(s, .75, 2.2, -1.68, '#ffd23f', 1.1, 3), firework(s, .95, 1.85, -1.68, '#ff6fa8', 1.35, 4), firework(s, .55, 2.6, -1.0, '#7dffea', 1.5, 5)];
    const conf = E.leaves(70, [2.4, 2.4, 1.0], ['#ff5d73', '#ffd23f', '#4fd8ff', '#c07bff'], 17); conf.position.set(0, .4, .4); s.add(conf);
    return { scene: s, cam, draw(t, dur, line) { const a = line.talk(t), b = line.word('бом') || dur * .5, k = seg(t, b - .08, b + .08), j = bang(t, b, 20), ring = t > b ? Math.exp(-(t - b) * 1.2) : 0;
      w.tick(t + 16, ring); w.hr.rotation.z = lerp(.08, 0, k); w.mn.rotation.z = lerp(.11, 0, k); w.cg.scale.setScalar(1.08 + .2 * Math.max(0, j)); fw.forEach(f => f.tick(t)); conf.visible = t > b; conf.tick(t * 1.6);
      h.setPose(t < b ? { ...pose.idle(t), hx: -.2, hy: .2 } : { ...pose.dance(t, 0), hx: -.05 }); eyes(h, t < b ? { smile: .1, mouth: .1, brow: .6, lookY: .9, open: 1.2 } : { ...mood.joy, mouth: mouth(a, .5) }, t + 1, { lid: .05 });
      m.hop(t, t > b ? 1 : .1, 10); m.arm(0, 0, t > b ? 2.4 : .7).arm(1, 0, t > b ? 2.4 : .7); eyes(m, t < b ? { smile: .2, mouth: .1, brow: .5, lookY: 1, lookX: -.6 } : mood.joy, t + 2, { lid: .05 });
      shot(cam, t, [V(.1, 1.65, 4.6), V(0, 1.55, -.3)], [V(0, 1.6, 4.1), V(-.02, 1.55, -.3)], t / dur, { hand: .012, roll: j * .08 });
      return { ...LOOK, bloom: .28, focus: cam.position.z + .2, blur: .06 }; } };
  },
  // 10. Happy New Year! Now I am peeling YOU
  you() {
    const w = kitchen({ tz: .4 }), { s, cam } = w, h = person(s, HERO, -.14, -.2, .08), u = person(s, BARE, -.14, -.2, .08), m = mando(s, .28, TY, .6, .62, -.22);
    const jg = new THREE.Group(); s.add(jg); E.box(.46, .46, .1, '#2f6fe0', 0, 0, 0, jg); for (const k of [-1, 1]) E.box(.14, .4, .09, '#2f6fe0', k * .3, .02, 0, jg).rotation.z = k * .6; E.box(.025, .46, .02, '#ffd23f', 0, 0, .06, jg); jg.traverse(o => { o.castShadow = false; });
    const gang = [[-.62, .55, 121], [.7, .2, 122], [-.45, .85, 123]].map(([x, z, sd]) => mando(s, x, TY, z, .34, -x * .5, sd));
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 18, .15); const a = line.talk(t), now = line.word('теперь') || dur * .6, pull = seg(t, now + .3, now + .7), j = bang(t, now + .35, 18);
      const hands = { aL: .5, zL: 1.4, eL: .4, aR: .5, zR: 1.4, eR: .4 }; h.setPose({ ...pose.idle(t), ...(t > now ? hands : {}), hy: .25, hx: .1 }); u.setPose({ ...pose.idle(t), aL: 1.0, zL: -.15, eL: 1.8, aR: 1.0, zR: -.15, eR: 1.8, hy: .2, hx: .15, tilt: j * .1 }); h.visible = pull < .5; u.visible = pull >= .5;
      const face = { ...mood.scared, mouth: .55, lookX: .9, lookY: -.6 }; eyes(h, t < now ? { smile: .4, mouth: .15, brow: .4, lookX: .9, lookY: -.5 } : face, t + 1, { lid: .04, pupil: .8 }); eyes(u, face, t + 1, { lid: .04, pupil: .55 });
      jg.visible = pull > .02 && pull < .98; jg.position.set(lerp(-.14, .3, pull), 1.12 + Math.sin(Math.PI * pull) * .4, lerp(.05, .6, pull)); jg.rotation.z = -pull * 1.3; jg.scale.setScalar(1 - .25 * pull);
      m.wear(pull >= .98 ? 'jacket' : 'sock'); m.hop(t, .6, 9); m.arm(0, .6, 2.0 + Math.sin(t * 12) * .3).arm(1, .9, lerp(.7, 1.8, seg(t, now, now + .2))); eyes(m, { smile: .9, mouth: mouth(a, .2), brow: -.2, tilt: -.6, lookX: -.7 }, t + 2, { lid: .2, pupil: 1 });
      gang.forEach((q, i) => { const k = seg(t, .1 + i * .18, .5 + i * .18); q.visible = k > .01; q.position.y = TY + (1 - k) * .7; q.hop(t + i * .3, .8, 9); q.arm(0, .6, 1.8 + Math.sin(t * 11 + i) * .5).arm(1, .6, 1.8 - Math.sin(t * 11 + i) * .5); eyes(q, { smile: .9, mouth: .3, brow: -.2, tilt: -.6, lookX: -q.position.x, lookY: .6 }, t + i + 3, { lid: .2 }); });
      shot(cam, t, [V(.08, 1.85, 4.6), V(0, 1.2, .1)], [V(0, 1.68, 3.95), V(.02, 1.2, .1)], t / dur, { hand: .02, roll: j * .04 });
      return { ...LOOK, focus: cam.position.z - .4, blur: .08 }; } };
  },
  // 11. That is MY jacket! (the first frame, the other way round)
  mine() {
    const w = kitchen(), { s, cam } = w, h = person(s, BARE, -.27, -.2, .15), m = mando(s, .2, TY, .62, .66, -.12), sh = E.shout(9, .5, '#ffe27a'); m.wear('jacket'); h.position.y = .2;
    sh.position.set(-.27, 1.85, -.55); s.add(sh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 20); const a = line.talk(t), j = bang(t, .02, 20);
      sh.tick(t, .3 + a * .6); m.hop(t, .18, 5); m.arm(0, 1.25, -.75).arm(1, 1.1, -.75); eyes(m, { smile: .9, mouth: .08, brow: .4, lookX: -.3, lookY: .5 }, t + 1.2, { lid: .4, pupil: 1 });
      h.setPose({ ...pose.idle(t), lean: .06, hx: .14, hy: .08, tilt: Math.sin(t * 27) * .02 * a, aR: 1.0, zR: .7, eR: 1.3, aL: 1.0, zL: .7, eL: 1.3 }); eyes(h, { smile: -.8, mouth: mouth(a, .25), brow: .3, tilt: -.6, lookY: -1, lookX: .4, tear: .4, open: 1.1 }, t + 2, { lid: .03, pupil: .7 });
      shot(cam, t, [V(.04, 1.75, 3.9), V(-.02, 1.38, 0)], [V(.06, 1.68, 3.55), V(0, 1.34, .1)], t / dur, { hand: .03, roll: j * .06 });
      return { ...LOOK, focus: cam.position.z - .4, blur: .08 }; } };
  },
  // 12. And how many mandarins have you offended?
  ask() {
    const w = kitchen({ tz: .4 }), { s, cam } = w, h = person(s, BARE, -.32, -.2, .2), m = mando(s, .26, TY, .55, .66, -.15); m.wear('jacket');
    const fw = [firework(s, .75, 2.2, -1.68, '#ffd23f', 0, 3), firework(s, .95, 1.85, -1.68, '#ff6fa8', .5, 4)], conf = E.leaves(40, [2.4, 2.4, 1.0], ['#ff5d73', '#ffd23f', '#4fd8ff'], 19); conf.position.set(0, .4, .4); s.add(conf);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 22); fw.forEach(f => f.tick(t)); conf.tick(t); const a = line.talk(t), q = line.word('обид') || dur * .5;
      h.setPose({ ...pose.shiver(t), hy: .2, hx: .08 }); eyes(h, { smile: .25, mouth: .1, brow: .6, tilt: .8, lookX: t > q ? 0 : .8, lookY: t > q ? 0 : -.4, blush: .8 }, t + 1, { lid: .18 });
      m.hop(t, .25, 6); const wv = seg(t, q + .2, q + .5); m.arm(0, .2, .8).arm(1, .3, .8 + wv * (1.4 + Math.sin(t * 9) * .35)); eyes(m, { smile: 1, mouth: mouth(a, .05), brow: .3, lookX: 0 }, t + 2, { lid: .12, pupil: 1.2 });
      shot(cam, t, [V(.1, 1.7, 4.3), V(0, 1.2, .1)], [V(0, 1.6, 3.75), V(0, 1.2, .2)], t / dur, { hand: .01 });
      return { ...LOOK, focus: cam.position.z - .4, blur: .08, ad: seg(t, 2.0, 2.4) }; } };
  },
};
