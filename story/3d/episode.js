// Episode 40: midnight on New Year's Eve at your parents'. Your puddle stands up and introduces itself. Teal wall, a red carpet on it, fireworks in the window.
import * as E from './engine.js';
const { THREE, V, C, Person, Pear, Puddle, pose, mood, mix, seg, ease, lerp, clamp, back, rng } = E;
const shot = (cam, t, from, to, k, o, dy = 0) => { const d = v => v.clone().setY(v.y - dy); E.shot(cam, t, from.map(d), to.map(d), k, o); }; // dy > 0 lifts everything in the frame, away from the captions

const ME = { top: '#f2b52e', pants: '#3a4a7a', hair: '#35221e', skin: '#f3bd94', shoes: '#f4ede0', size: 1, seed: 17 };
const MOM = { top: '#d8487a', pants: '#6a3a6a', hair: '#c8642e', skin: '#f6c09c', style: 'long', shoes: '#ffe0a0', size: .97, seed: 23 };
const DAD = { top: '#3f8f6a', pants: '#4a4660', hair: '#b9b4c4', skin: '#e9ac8a', style: 'grey', glasses: true, size: 1.03, seed: 31 };
const mouth = (a, base = .08) => base + .92 * a;
const bang = (t, a, k = 17) => t > a ? Math.exp(-(t - a) * 5) * Math.sin((t - a) * k) : 0;
const eyes = (p, m, t, o = {}) => p.stone(m, t, { lid: .04, red: 0, pupil: 1.08, ...o });
const SEAT = .3;
const sit = (t, o = {}) => ({ ...pose.sit(t), lean: .06, hx: .02, aL: .6, aR: .6, eL: .8, eR: .8, zL: .22, zR: .22, wL: 0, wR: 0, ...o });
const person = (s, o, x, z, ry = 0, y = 0) => { const p = E.redEyes(new Person(o)); p.at(x, z, ry); p.position.y = y; s.add(p); return p; };
function jaw(p, col, n = 13) { for (let i = 0; i < n; i++) { const a = -1.15 + i * 2.3 / (n - 1), q = E.ico(.04, 0, col, Math.sin(a) * .27, -.235 + Math.abs(a) * .085, Math.cos(a) * .235 + .015, p.skull); q.castShadow = false; } } // stubble: you are a grown man
const me = (s, x, z, ry = 0, y = 0) => { const p = person(s, ME, x, z, ry, y); jaw(p, '#5a3a30'); return p; };
function dad(s, x, z, ry = 0, y = 0) { const p = person(s, DAD, x, z, ry, y); for (const k of [-1, 1]) { const m = E.mesh(new THREE.ConeGeometry(.045, .19, 6), '#e8e4ee', k * .08, -.1, .345, p.skull); m.rotation.z = -k * (Math.PI / 2 - .4); m.castShadow = false; } return p; }
const puddle = (s, x, z, o = {}) => { const p = new Puddle(o); p.position.set(x, 0, z); s.add(p); return p; };
const pface = (p, m, t, o = {}) => p.stone(m, t, { lid: .04, red: 0, pupil: 1.15, ...o });
const lit = q => { q.material.emissive = C('#ffffff'); q.material.emissiveMap = q.material.map; q.material.emissiveIntensity = .45; return q; };

// ---------- the parents' living room at midnight ----------
function room({ chair = null, disco = false } = {}) {
  const s = new THREE.Scene(), cam = E.camera(38), g = new THREE.Group(); s.background = C('#123a4a');
  E.box(10, 6, .14, '#2b7d86', 0, 2.6, -2.25, g);
  for (let i = 0; i < 26; i++) E.box(.06, 5.5, .02, '#338c94', -4.5 + i * .36, 2.6, -2.17, g);
  for (let i = 0; i < 24; i++) E.box(.38, .06, 8, i % 2 ? '#a8663e' : '#955835', -4.4 + i * .385, -.035, 1.4, g);
  // the carpet on the wall
  const CX = -.2, CY = 1.75; E.box(1.9, 1.35, .04, '#b8283a', CX, CY, -2.14, g); E.box(1.72, 1.17, .045, '#e0a83a', CX, CY, -2.138, g); E.box(1.6, 1.05, .05, '#a81f34', CX, CY, -2.136, g);
  for (let i = -2; i <= 2; i++) for (let j = -1; j <= 1; j++) { const q = E.box(.16, .16, .02, (i + j) % 2 ? '#f0c25a' : '#2f6a8a', CX + i * .3, CY + j * .31, -2.1, g); q.rotation.z = Math.PI / 4; E.box(.06, .06, .025, '#fff0cc', CX + i * .3, CY + j * .31, -2.098, g).rotation.z = Math.PI / 4; }
  for (let i = 0; i < 24; i++) E.box(.025, .1, .02, '#f0d088', CX - .9 + i * .078, CY - .73, -2.13, g);
  // floor rug
  const rug = E.cyl(1.25, 1.25, .012, 28, '#7a2f5a', 0, .002, .25, g); rug.scale.z = .8; const rug2 = E.cyl(1.0, 1.0, .014, 28, '#c8556a', 0, .003, .25, g); rug2.scale.z = .8;
  // table
  const TZ = -.95; const top = E.cyl(.82, .82, .07, 24, '#fbf3ea', 0, .72, TZ, g); top.scale.z = .6; const cl = E.cyl(.84, .92, .34, 24, '#f4e6e0', 0, .54, TZ, g); cl.scale.z = .6; E.cyl(.08, .14, .5, 8, '#6a3a2a', 0, .25, TZ, g);
  const r = rng(12); for (const [x, z, c] of [[-.45, .05, '#2f7fd8'], [.08, -.12, '#e8604c']]) { E.cyl(.17, .11, .11, 14, c, x, .81, TZ + z, g); for (let i = 0; i < 22; i++) E.box(.045, .045, .045, ['#fbeec2', '#6fc23a', '#ff8a2a', '#ff7f98'][i % 4], x + (r() - .5) * .24, .87 + r() * .04, TZ + z + (r() - .5) * .14, g); }
  for (const [x, z] of [[.46, .1], [.57, .02], [.5, -.04]]) E.ico(.065, 1, '#ff9a2a', x, .82, TZ + z, g);
  if (chair) { const [x, z] = chair; E.box(.5, .06, .46, '#7a4630', x, SEAT - .06, z - .05, g); E.box(.5, .62, .06, '#7a4630', x, SEAT + .26, z - .3, g); for (const dx of [-.21, .21]) for (const dz of [-.24, .14]) E.box(.055, SEAT - .06, .055, '#5a3222', x + dx, (SEAT - .06) / 2, z + dz, g); }
  s.add(E.bake(g, .05));
  const flames = []; for (const x of [-.2, .3]) { E.cyl(.022, .022, .2, 8, '#fff3e2', x, .86, TZ + .2, s); const f = E.ico(.032, 1, E.glow('#ffd070', 2.2), x, 1.0, TZ + .2, s); f.scale.y = 1.6; f.castShadow = false; flames.push(f); }
  // window with fireworks
  const WX = .95, WY = 2.68; E.box(1.04, 1.0, .06, '#fff1dc', WX, WY, -2.14, s).castShadow = false; E.box(.9, .86, .02, new THREE.MeshBasicMaterial({ color: '#0e1a4a' }), WX, WY, -2.09, s).castShadow = false;
  for (const [w, h] of [[.04, .86], [.9, .04]]) E.box(w, h, .02, '#fff1dc', WX, WY, -2.03, s).castShadow = false;
  const burst = [['#ff5d8f', -.2, .18, 0], ['#ffd23f', .2, .06, .45], ['#5dffd0', -.05, -.16, .9]].map(([col, x, y, off]) => { const bs = [...Array(22)].map(() => { const q = E.ico(.017, 0, E.glow(col, 2.2), 0, 0, 0, s); q.castShadow = false; return q; }); return { bs, x: WX + x, y: WY + y, off }; });
  // clock at twelve
  const clock = lit(E.sign('00:00', { w: .58, h: .27, bg: '#14122a', ink: '#ff5d73', size: .8 })); clock.position.set(-.82, 2.78, -2.15); s.add(clock);
  const tr = E.tree(12, { h: 2.15, leaf: '#1f7a54', kind: 'pine' }); tr.position.set(-1.32, 0, -1.5); s.add(tr); const cols = ['#ffd23f', '#4fd8ff', '#c07bff', '#ff5d73', '#3fe0a0'];
  for (let i = 0; i < 16; i++) { const a = i * 2.4, y = .72 + i * .088, rr = .5 - i * .026; E.ico(.042, 1, E.glow(cols[i % 5], 1.6), -1.32 + Math.sin(a) * rr, y, -1.5 + Math.cos(a) * rr, s).castShadow = false; }
  const star = E.ico(.09, 0, E.glow('#ffe27a', 2.4), -1.32, 2.15, -1.5, s); star.castShadow = false;
  const bulbs = []; for (let i = 0; i < 25; i++) { const u = i / 24, b = E.ico(.032, 1, E.glow(cols[i % 5], 2.1), lerp(-2.1, 2.1, u), 3.42 - Math.abs(Math.sin(u * Math.PI * 4)) * .17, -2.1, s); b.castShadow = false; bulbs.push(b); }
  const mo = E.motes(40, [2.4, 2.4, 1.6], { col: '#ffd890', k: 1.8, size: .009, rise: .07 }); s.add(mo);
  E.sunLight(s, V(.5, .8, .65), '#ffd0a0', 1.45, { target: V(0, .9, 0), area: 4 }); E.ambient(s, '#eaf4ff', '#8a5a4a', 1.15); E.rimLight(s, V(-.3, .35, 4), '#fff0e0', 1.05); E.rimLight(s, V(2.2, 1.4, -.5), '#ff9060', 1.25); E.rimLight(s, V(-2.2, 1.2, -.4), '#60c0ff', 1.15);
  const dl = disco ? ['#ff4fa0', '#4fd8ff', '#ffd23f'].map(c => { const l = new THREE.PointLight(c, 1.4, 3.6, 1.3); s.add(l); return l; }) : [];
  return { s, cam, tick(t) { mo.tick(t); bulbs.forEach((b, i) => b.scale.setScalar(.8 + .4 * Math.max(0, Math.sin(t * 5 + i * 2.1)))); flames.forEach((f, i) => f.scale.set(1, 1.5 + .3 * Math.sin(t * 17 + i * 3), 1)); star.rotation.y = t * 2;
    for (const { bs, x, y, off } of burst) { const u = ((t + off) % 1.35) / 1.35; bs.forEach((q, i) => { const a = i / bs.length * 6.283, rr = (i % 2 ? .27 : .17) * (1 - Math.pow(1 - u, 3)); q.position.set(x + Math.cos(a) * rr, y + Math.sin(a) * rr - u * u * .1, -2.05); q.scale.setScalar(Math.max(.01, 1.2 * (1 - u))); }); }
    dl.forEach((l, i) => { const a = t * 3.2 + i * 2.1; l.position.set(Math.cos(a) * 1.2, 2.0 + Math.sin(a * 1.3) * .4, .6 + Math.sin(a) * .5); }); } };
}
const LOOK = { fog: '#1a4a5a', fogSun: '#ffc090', fogD: .002, fogH: 0, sun: V(.5, .8, .65), bloom: .24, bloomTh: 1.1, ex: 1.1, sat: 1.12, lift: '#04060a', vig: .34, capY: .8 };
const at = (cam, d) => ({ focus: cam.position.z - d, blur: .08 });
const confetti = (s, n = 50, seed = 23, y = .6) => { const c = E.leaves(n, [2.0, 1.8, 1.0], ['#ff5d73', '#ffd23f', '#4fd8ff', '#c07bff'], seed); c.position.set(0, y, .2); s.add(c); return c; };
const notes = (s, n = 6) => [...Array(n)].map((_, i) => { const q = E.note(['#7dffea', '#ffd23f', '#ff7ac0'][i % 3]); s.add(q); return q; });
const fly = (ns, t, k, y0 = 1.2) => ns.forEach((q, i) => { const u = (t * .6 + i / ns.length) % 1; q.visible = k > .05; q.position.set((i % 2 ? 1 : -1) * (.35 + (i % 3) * .12) + Math.sin(t * 4 + i) * .05, y0 + u * .9, .1); q.scale.setScalar(Math.max(.01, k * .8 * Math.sin(Math.PI * u))); q.rotation.z = Math.sin(t * 6 + i) * .3; });

export const scenes = {
  // 1. Your puddle stands up. Already in the air on the very first frame
  boom() {
    const w = room({ chair: [-.4, -.02] }), { s, cam } = w, h = me(s, -.4, -.02, .25, SEAT), p = puddle(s, .28, .55, { hat: true });
    const spray = E.splash(70, { col: '#bfeeff', size: .022, radius: .3, up: 1.9, out: 1.2, seed: 31 }); spray.position.set(.28, .1, .55); s.add(spray);
    const sh = E.shout(11, .5, '#bfeeff'); sh.position.set(.28, .75, .25); s.add(sh); const conf = confetti(s);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + .3); const a = line.talk(t), st = line.word('вста') || dur * .65, k = back(clamp((t + .22) / .55)), j = bang(t, st, 19);
      spray.tick(t + .1, 0); conf.tick(t * 1.4); sh.tick(t, t < 1 ? 1 - t * .8 : Math.max(0, j));
      p.rise(k, t, Math.max(0, Math.sin(clamp((t + .1) / .6) * Math.PI)) * .28 + Math.abs(j) * .15); p.arm(0, .2, 2.4 + Math.sin(t * 12) * .3).arm(1, .2, 2.4 - Math.sin(t * 12) * .3);
      pface(p, { smile: 1, mouth: .65 + .2 * Math.sin(t * 13), brow: .7, open: 1.15 }, t + 2);
      h.setPose(sit(t, { lean: lerp(-.02, -.22, seg(t, .05, .4)), hy: .45, hx: .16, aL: 1.2 + j * .3, aR: 1.5, eL: 1.7, eR: 1.5, zL: .6, zR: .5, tilt: j * .12 }));
      eyes(h, { ...mood.shock, mouth: mouth(a, .45), lookX: .8, lookY: -.7 }, t + 1, { lid: .01, pupil: .6 });
      const q = ease(seg(t, 0, .7)); shot(cam, t, [V(.28, 1.15, 2.6).lerp(V(.06, 1.45, 4.1), q), V(.22, .78, .4).lerp(V(0, .95, 0), q)], [V(0, 1.4, 3.95), V(0, .95, 0)], seg(t, .9, dur), { hand: .022, roll: j * .07 }, .32);
      return { ...LOOK, ...at(cam, .1), blur: .07 }; } };
  },
  // 2. Happy New Year! I am from your son!
  hello() {
    const w = room(), { s, cam } = w, h = me(s, -.4, -.3, .3), p = puddle(s, .22, .5, { hat: true, size: .86 });
    const hearts = [...Array(4)].map((_, i) => { const q = E.heart(['#ff5f8a', '#ffd23f'][i % 2], .6); s.add(q); return q; }); const conf = confetti(s, 36, 29);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 2); conf.tick(t); const a = line.talk(t), son = line.word('сыноч') || dur * .7, j = bang(t, son, 18);
      p.rise(1, t, Math.abs(Math.sin(t * 8)) * .06); p.arm(0, .3, .75).arm(1, .3, 2.25 + Math.sin(t * 13) * .4);
      pface(p, { smile: .9, mouth: mouth(a, .1), brow: .6, tilt: .25, blush: 1, lookX: t > son ? -.6 : 0 }, t + 2);
      hearts.forEach((q, i) => { const u = clamp((t - son - i * .12) / .9); q.visible = u > 0 && u < 1; q.position.set(.22 + (i - 1.5) * .2, .95 + u * .5, .4); q.scale.setScalar(.55 * Math.sin(Math.PI * u)); });
      h.setPose({ ...pose.idle(t), lean: .1, hy: .22, hx: .1, aL: 2.1, aR: 2.1, eL: 2.4, eR: 2.4, zL: .75, zR: .75, tilt: j * .15 });
      eyes(h, { ...mood.scared, mouth: .55 + Math.max(0, j), lookX: .9, lookY: -.5 }, t + 1, { pupil: .55 });
      shot(cam, t, [V(.12, 1.3, 3.75), V(-.06, .9, .1)], [V(.14, 1.15, 3.2), V(.0, .88, .2)], t / dur, { hand: .012, roll: j * .05 }, .34);
      return { ...LOOK, ...at(cam, .25), blur: .1 }; } };
  },
  // 3. Shut up! Get under the table!
  hush() {
    const w = room(), { s, cam } = w, h = me(s, -.42, .25, .5), p = puddle(s, .3, .45, { hat: true }), sh = E.shout(9, .42, '#ffd23f'); sh.position.set(-.42, 1.35, -.1); s.add(sh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 4); const a = line.talk(t), un = line.word('быстро') || dur * .55, sw = line.word('бля') || dur * .35, j = bang(t, sw, 22), push = seg(t, .15, .5), squash = .45 + .22 * Math.abs(Math.sin((t - .3) * 7));
      sh.tick(t, t > sw ? 1 - (t - sw) * 1.4 : 0);
      h.setPose({ ...pose.kneel(t), lean: .34 * push + j * .06, hx: -.12, hy: .15, aL: lerp(.4, 1.15, push), aR: t > un ? 1.7 : lerp(.4, 1.35, push), zL: .1, zR: t > un ? .9 : .1, eL: .35, eR: t > un ? .15 : .5, tilt: j * .1 });
      eyes(h, { smile: -.6, mouth: mouth(a, .12), brow: -.1, tilt: -.7, lookX: .8, lookY: -.5 }, t + 1, { lid: .1, pupil: .8 });
      p.rise(lerp(1, squash, push), t); p.arm(0, .5, 1.4 + Math.sin(t * 14) * .5).arm(1, .5, 1.4 - Math.sin(t * 14) * .5); pface(p, { smile: .5, mouth: .3 + .25 * Math.abs(Math.sin(t * 9)), brow: .6, lookX: -.7, lookY: .7 }, t + 2);
      shot(cam, t, [V(.1, 1.45, 3.85), V(-.02, .82, .25)], [V(.04, 1.3, 3.4), V(-.02, .8, .3)], t / dur, { hand: .02, roll: j * .05 }, .3);
      return { ...LOOK, ...at(cam, .2), blur: .09 }; } };
  },
  // 4. PearMind, turn the music up!
  call() {
    const w = room({ chair: [-.42, -.05] }), { s, cam } = w, h = me(s, -.42, -.05, .1, SEAT), p = puddle(s, .5, .15, { hat: true, size: .88 });
    const stool = new THREE.Group(); s.add(stool); E.cyl(.2, .2, .05, 14, '#6a3a2a', .04, .5, .55, stool); E.cyl(.04, .06, .5, 8, '#6a3a2a', .04, .25, .55, stool);
    const pr = new Pear({ size: .42, eyes: 1.12 }); pr.position.set(.04, .525, .55); s.add(pr);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 6); const a = line.talk(t), mus = line.word('музык') || dur * .75;
      h.setPose(sit(t, { lean: .28, hy: .1, hx: -.08, aL: 2.1, aR: 1.2, eL: 2.3, eR: .4, zL: .75, zR: .2, tilt: Math.sin(t * 25) * .04 * a })); eyes(h, { smile: -.5, mouth: mouth(a, .2), brow: .6, tilt: .7, lookX: .4, lookY: -.8, open: 1.1 }, t + 2, { pupil: .8 });
      p.rise(1, t, Math.abs(Math.sin(t * 11)) * .09); p.arm(0, .2, 2.4 + Math.sin(t * 15) * .3).arm(1, .2, 2.4 - Math.sin(t * 15) * .3); pface(p, { smile: .8, mouth: .5 + .5 * Math.abs(Math.sin(t * 12)), brow: .6, open: 1.1, lookX: -.2 }, t + 1);
      pr.hop(t, .12, 5); eyes(pr, { smile: .6, mouth: .1, brow: .6, lookX: t > mus ? .7 : -.8, lookY: .6 }, t + 1, { lid: .04 });
      shot(cam, t, [V(.08, 1.6, 4.2), V(0, .9, .1)], [V(.02, 1.5, 3.8), V(0, .9, .2)], t / dur, { hand: .025 }, .24);
      return { ...LOOK, ...at(cam, .3) }; } };
  },
  // 5. On it! Now nobody will hear the puddle
  promo() {
    const w = room({ chair: [-.62, -.35], disco: true }), { s, cam } = w, h = me(s, -.62, -.35, .25, SEAT), p = puddle(s, .58, -.05, { hat: true, size: .82 });
    const stool = new THREE.Group(); s.add(stool); E.cyl(.24, .24, .05, 14, '#6a3a2a', .0, .36, .72, stool); E.cyl(.05, .07, .36, 8, '#6a3a2a', 0, .18, .72, stool);
    const pr = new Pear({ size: .6, eyes: 1.12 }); pr.position.set(0, .385, .72); s.add(pr);
    const lk = new THREE.PointLight('#5dffa8', 1.5, 2.4, 1.4); lk.position.set(-.1, 1.1, 1.5); s.add(lk); const ns = notes(s, 8);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 8); const a = line.talk(t), hear = line.word('услыш') || dur * .75, j = bang(t, hear, 18), on = seg(t, .15, .5);
      fly(ns, t, on, .95);
      pr.hop(t, .12 + .25 * a + Math.max(0, j) * .5, 7); pr.rotation.y = Math.sin(t * 5) * .14; pr.leaf.rotation.z = .5 + Math.sin(t * 9) * .25; eyes(pr, { smile: .9, mouth: mouth(a), brow: .45, squint: t > hear ? 1 : 0, blush: .5 }, t + 1.3, { lid: .06 });
      p.rise(1, t, Math.abs(Math.sin(t * 9)) * .12); p.arm(0, .2, 1.9 + Math.sin(t * 9) * .7).arm(1, .2, 1.9 - Math.sin(t * 9) * .7); pface(p, { smile: 1, mouth: .6, brow: .5, squint: 1, blush: 1 }, t + 2);
      h.setPose(sit(t, { hy: .15 + Math.sin(t * 7) * .06, lean: -.05, hx: .05, aL: .5, aR: .5 })); eyes(h, t > hear ? { smile: .8, mouth: .2, brow: .5, lookX: .2 } : { smile: -.1, mouth: .15, brow: .6, lookX: .5, lookY: -.5 }, t + 2.5, { lid: .12 });
      shot(cam, t, [V(.03, 1.5, 4.25), V(0, .98, .2)], [V(0, 1.42, 3.95), V(0, .98, .25)], t / dur, { hand: .012 }, .1);
      return { ...LOOK, capY: .8, ex: 1.04, ...at(cam, .45), blur: .06, ad: seg(t, .08, .42), adText: { y: .14 } }; } };
  },
  // 6. Holy... Mum is dancing with it!
  dance() {
    const w = room({ disco: true }), { s, cam } = w, m = person(s, MOM, -.3, .45, .45), p = puddle(s, .36, .45, { hat: true }), h = me(s, -.55, -.5, .35); h.visible = false;
    const ns = notes(s, 7), conf = confetti(s, 55, 41);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 10); conf.tick(t * 1.6); const a = line.talk(t), mm = line.word('мама') || dur * .4, b = Math.sin(t * 8);
      fly(ns, t, 1, 1.35);
      m.setPose({ y: Math.abs(b) * .09, tilt: b * .18, twist: b * .15, hz: -b * .15, hx: -.1, aR: 1.2, eR: .35, zR: .15, aL: .3, zL: 2.3 + b * .35, eL: .35, wL: .4, lL: Math.max(0, b) * .7, kL: Math.max(0, b) * 1.1, lR: Math.max(0, -b) * .7, kR: Math.max(0, -b) * 1.1 });
      eyes(m, { smile: 1, mouth: .45 + .15 * b, brow: .5, squint: 1, blush: 1 }, t + 3);
      p.position.x = .36 + b * .05; p.rise(1.06, t, Math.abs(Math.cos(t * 8)) * .12); p.arm(1, 1.35, .3).arm(0, .1, 2.3 - b * .4); p.rotation.y = -.35; pface(p, { smile: 1, mouth: .55, brow: .5, blush: 1, lookX: -.8, lookY: .5 }, t + 2);
      const k = seg(t, 0, .3); h.setPose({ ...pose.idle(t), aL: 2.1 * k, aR: 2.1 * k, eL: 2.4 * k, eR: 2.4 * k, zL: .7, zR: .7, tilt: bang(t, mm, 16) * .15, hx: -.05 }); eyes(h, { ...mood.shock, mouth: mouth(a, .3), lookX: .5 }, t + 1, { pupil: .55 });
      shot(cam, t, [V(.1, 1.55, 4.3), V(-.02, 1.02, 0)], [V(-.06, 1.45, 3.9), V(-.02, 1.02, .1)], t / dur, { hand: .025, roll: b * .02 }, .32);
      return { ...LOOK, ...at(cam, .3), blur: .09 }; } };
  },
  // 7. Daughter-in-law! At last!
  bride() {
    const w = room(), { s, cam } = w, m = person(s, MOM, -.42, .4, .65), p = puddle(s, .26, .42, { size: 1.06 }); p.veil.visible = true; p.rotation.y = -.25;
    const hearts = [...Array(8)].map((_, i) => { const q = E.heart(['#ff5f8a', '#ff9a5a', '#ffd23f'][i % 3], .6); s.add(q); return q; });
    const gl = new THREE.PointLight('#ffb070', 1.4, 3.2, 1.3); gl.position.set(0, 1.6, 1.2); s.add(gl); const conf = confetti(s, 40, 47, 1.0);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 12); conf.tick(t * .6); const a = line.talk(t), lb = line.word('наконец') || dur * .35, sw = line.word('сука') || dur * .6, j = bang(t, sw, 20);
      m.setPose({ ...pose.idle(t), y: Math.abs(j) * .1, lean: .14, aR: 1.15, aL: 1.15, zL: -.1, zR: -.1, eL: 1.0 + j * .3, eR: 1.0, hy: .1, hx: .08, tilt: .05 });
      eyes(m, t < sw ? { smile: 1, mouth: mouth(a, .1), brow: .6, tilt: .6, tear: .7, blush: 1 } : { smile: 1, mouth: mouth(a, .2), brow: .7, tilt: .5, tear: 1, blush: 1 }, t + 3, { lid: .12, pupil: 1.35 });
      p.rise(1, t); p.arm(0, .9, .15).arm(1, .2, .9); pface(p, { smile: .8, mouth: .05, brow: .5, tilt: .4, blush: 1, lookX: t > lb ? -.7 : 0, lookY: -.2 }, t + 2, { lid: .3 + .2 * Math.max(0, Math.sin(t * 9)) });
      hearts.forEach((q, i) => { const u = clamp((t - .2 - i * .2) / 1.3); q.visible = u > 0 && u < 1; q.position.set((i % 2 ? 1 : -1) * (.08 + (i % 3) * .2), 1.4 + u * .8, -.1); q.scale.setScalar(.65 * Math.sin(Math.PI * u)); });
      shot(cam, t, [V(.08, 1.45, 3.85), V(-.06, 1.0, .2)], [V(.0, 1.35, 3.3), V(-.06, 1.0, .3)], t / dur, { hand: .012 }, .3);
      return { ...LOOK, tint: '#fff0e4', bloom: .28, ...at(cam, .3), blur: .12 }; } };
  },
  // 8. Relax, son. Mine has been with me since the wedding
  dad() {
    const w = room(), { s, cam } = w, d = dad(s, .3, .35, -.25), h = me(s, -.36, .4, .35), p = puddle(s, .82, -.35, { hat: true, size: .7 }); p.visible = false;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 14); const a = line.talk(t), mine = line.word('моя') || dur * .45, thirty = line.word('свадь') || dur * .7, k = seg(t, .1, .45), pt = seg(t, mine - .15, mine + .2), j = bang(t, thirty, 18);
      d.setPose({ ...pose.idle(t), y: -.01, lean: .05, tilt: .06 * k, hy: -.35 * (1 - pt) - .05, aR: lerp(.2, 1.25, k), zR: lerp(.16, 1.15, k), eR: lerp(.2, .55, k), aL: lerp(.2, 1.1, pt), eL: lerp(.2, 1.7, pt), zL: .3, wL: -.3 * pt });
      eyes(d, { smile: .7, mouth: mouth(a, .03), brow: t > thirty ? .8 : .2, tilt: .2, lookX: t < mine ? -.8 : 0, squint: t > thirty + .35 ? 1 : 0 }, t + 2, { lid: t > thirty ? .15 : .38 });
      h.setPose({ ...pose.idle(t), hy: .35, hx: .05, lean: .03, aL: .25, aR: .25, eL: .4, eR: .4, tilt: j * .1 }); eyes(h, t > thirty ? { ...mood.shock, mouth: .55, lookX: .9 } : { ...mood.sad, mouth: .1, lookX: .8 }, t + 1, { lid: t > thirty ? .02 : .22, pupil: t > thirty ? .6 : 1.2 });
      p.rise(1, t); pface(p, { smile: .8, mouth: .1, brow: .5, lookX: -.8 }, t + 2.5);
      shot(cam, t, [V(.08, 1.6, 3.8), V(0, 1.16, .2)], [V(.06, 1.52, 3.3), V(0, 1.18, .25)], t / dur, { hand: .01, roll: j * .04 }, .08);
      return { ...LOOK, ...at(cam, .35), blur: .11 }; } };
  },
  // 9. Dad's puddle, an old one with a moustache, climbs out from under the table
  old() {
    const w = room(), { s, cam } = w, o = puddle(s, -.24, .52, { col: '#2f8fc8', size: .96, dad: true, seed: 131 }), p = puddle(s, .46, .5, { hat: true, size: .82 }), d = dad(s, .45, -.35, -.1), h = me(s, -.48, -.45, .3);
    const spray = E.splash(60, { col: '#bfeeff', size: .02, radius: .3, up: 1.6, out: 1.0, seed: 37 }); spray.position.set(-.28, .1, .45); s.add(spray); const conf = confetti(s, 45, 53);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 16); conf.tick(t * 1.3); const a = line.talk(t), yng = line.word('молод') || dur * .3, ny = line.word('пизд') || dur * .65, j = bang(t, ny, 20), k = back(clamp((t + .05) / .5));
      spray.tick(t, 0); o.rise(k, t, Math.abs(j) * .14); o.rotation.y = .22; o.arm(0, .3, .6).arm(1, .3, t > yng ? 2.3 + Math.sin(t * 10) * .35 : .7);
      pface(o, { smile: .6, mouth: mouth(a, .04), brow: t > ny ? .6 : .1, tilt: .1, lookX: .5 }, t + 2, { lid: t > ny ? .18 : .36 });
      p.rotation.y = -.4; p.rise(1, t, Math.abs(Math.sin(t * 9)) * .07); p.arm(0, .3, 2.2 + Math.sin(t * 13) * .3).arm(1, .2, .7); pface(p, { smile: 1, mouth: .45, brow: .7, open: 1.15, lookX: -.8, lookY: .3 }, t + 1);
      d.setPose({ ...pose.idle(t), zL: 2.2, eL: .1, wL: .6 + Math.sin(t * 8) * .35, hy: -.2 }); eyes(d, { smile: .9, mouth: .15, brow: .5, squint: 1, blush: 1 }, t + 3);
      h.setPose({ ...pose.idle(t), aL: 2.1, aR: 2.1, eL: 2.4, eR: 2.4, zL: .7, zR: .7 }); eyes(h, { ...mood.shock, mouth: .6, lookX: .2, lookY: -.6 }, t + 1, { pupil: .55 });
      shot(cam, t, [V(.06, 1.5, 4.35), V(0, .95, 0)], [V(0, 1.4, 3.95), V(0, .93, .1)], t / dur, { hand: .018, roll: j * .05 }, .32);
      return { ...LOOK, ...at(cam, .3), blur: .07 }; } };
  },
  // 10. What did you hide from your parents? (your puddle is standing up again, as in the first frame)
  ask() {
    const w = room(), { s, cam } = w, m = person(s, MOM, -.5, -.3, .15), d = dad(s, .5, -.35, -.15), h = me(s, 0, -.12), p = puddle(s, .3, .62, { hat: true, size: .78 }), o = puddle(s, -.4, .6, { col: '#2f8fc8', size: .74, dad: true, seed: 131 });
    const spray = E.splash(50, { col: '#bfeeff', size: .018, radius: .22, up: 1.5, out: .9, seed: 39 }); spray.position.set(.3, .08, .62); s.add(spray); const conf = confetti(s, 50, 59);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 18); conf.tick(t); const a = line.talk(t), hid = line.word('прятал') || dur * .25, jt = Math.max(2.2, dur - 1.0), k = seg(t, jt, jt + .35), down = seg(t, .6, 1.2) * (1 - k);
      spray.visible = t > jt - .05; spray.tick(t, jt);
      h.setPose({ ...pose.idle(t), aL: lerp(.2, 1.3, k), aR: lerp(.2, 1.3, k), eL: lerp(.5, 2.1, k), eR: lerp(.5, 2.1, k), zL: lerp(.16, .6, k), zR: lerp(.16, .6, k), hx: .14 * k, hy: .25 * k }); eyes(h, k > .2 ? { ...mood.shock, mouth: .8, lookX: .7, lookY: -.8 } : { smile: .7, mouth: mouth(a, 0), brow: .5, lookX: t > hid ? 0 : -.5 }, t + 1, { lid: k > .2 ? .01 : .1, pupil: k > .2 ? .55 : 1.15 });
      m.setPose({ ...pose.idle(t, 2), zL: 1.6, eL: .1, wL: .7 + Math.sin(t * 8) * .35 }); eyes(m, { smile: 1, mouth: .15, brow: .4, blush: 1 }, t + 3);
      d.setPose({ ...pose.idle(t, 4), hy: -.2, aR: 1.5, eR: 2.0, zR: .4 }); eyes(d, { smile: .8, mouth: .08, brow: .4, lookX: -.6 }, t + 2, { lid: .34 });
      p.rise(1 - .55 * down + .25 * Math.sin(Math.PI * k), t, Math.sin(Math.PI * k) * .35); p.arm(0, .2, .8 + 1.6 * k).arm(1, .2, .8 + 1.6 * k); pface(p, { smile: .8, mouth: .1 + .6 * k, brow: .6, lookX: k > .2 ? -.5 : 0 }, t + 2, { lid: down > .5 ? .5 : .03 });
      o.rise(1, t); o.arm(0, .3, .6).arm(1, .3, .6); pface(o, { smile: .6, mouth: .05, brow: .2, lookX: .6 }, t + 4, { lid: .36 });
      shot(cam, t, [V(.04, 1.75, 4.9), V(0, .98, 0)], [V(0, 1.65, 4.45), V(0, .96, .05)], t / dur, { hand: .012 + .015 * k }, .22);
      return { ...LOOK, ...at(cam, .2), blur: .05, ad: seg(t, 1.85, 2.2), adText: { y: .13 } }; } };
  },
};
