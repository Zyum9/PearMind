// Episode 33: your eyebrows quit. They walk off to your boss because you have been frowning at them all year.
import * as E from './engine.js';
const { THREE, V, C, Person, Pear, Brow, pose, mood, mix, mixMood, add, seg, ease, lerp, clamp, back, rng, wob, shot } = E;

const HERO = { top: '#7b63e8', pants: '#2f3560', hair: '#5a2a22', skin: '#f6c3a0', shoes: '#ffd23f', size: 1.08, seed: 57, scarf: '#ffcf4a' };
const BOSS = { top: '#2c3e66', pants: '#222a44', hair: '#9aa0ac', skin: '#eeb08c', style: 'bald', size: 1, seed: 23, scarf: '#d8343f' };
const mouth = (a, base = .06) => base + .94 * a;
const bang = (t, a, k = 17) => t > a ? Math.exp(-(t - a) * 5) * Math.sin((t - a) * k) : 0;
const MAD = { smile: -.7, open: 1.05 };
// a person without his own eyebrows
const person = (s, o, x = 0, z = 0, ry = 0) => { const p = E.redEyes(new Person(o)).at(x, z, ry); p.face.brows.forEach(q => { q.m.visible = false; }); s.add(p); return p; };
const hero = (s, x = 0, z = 0, ry = 0) => person(s, HERO, x, z, ry);
const brow = (i, size) => new Brow({ side: i ? 1 : -1, seed: 71 + i, size });
const ON = [[-.14, .115, .32], [.14, .115, .32]], STACHE = [[-.092, -.1, .345], [.092, -.1, .345]];
// put eyebrow i on a face at one of the spots above
const wear = (q, p, spot, i, size = .24, roll = 0) => { p.skull.add(q); q.bare(); q.scale.setScalar(size); q.position.set(spot[i][0], spot[i][1] - .29 * size, spot[i][2]); q.rotation.set(0, (i ? 1 : -1) * .36, roll); return q; };
const atSkull = (p, v) => { p.updateMatrixWorld(true); return p.skull.localToWorld(V(...v)); };
const talkBrow = (q, t, a, o = {}) => q.stone({ ...MAD, mouth: mouth(a), lookY: o.lookY ?? .1, lookX: o.lookX ?? 0 }, t + (o.ph || 0), { lid: o.lid ?? [.18, .1], red: 0, pupil: o.pupil ?? .85 });

// ---------- the bathroom: mint tiles, a coral sink, a morning window ----------
function bath() {
  const s = new THREE.Scene(), cam = E.camera(37), g = new THREE.Group(), r = rng(33); s.background = C('#2a7f86');
  E.box(8, 5, .14, '#4fc4bc', 0, 2.5, -1.35, g); for (let y = 0; y < 12; y++) for (let x = 0; x < 18; x++) E.box(.33, .33, .04, C('#8fe6d6').multiplyScalar(.86 + r() * .22), -3.06 + x * .36, .2 + y * .36, -1.27, g);
  for (let i = 0; i < 16; i++) E.box(.5, .1, 6, C('#d9825c').multiplyScalar(.85 + r() * .28), -4 + i * .53, -.05, .8, g);
  E.box(.9, 1.0, .08, '#fff6e6', .86, 2.25, -1.24, g); E.box(.78, .88, .04, E.glow('#ffd98a', 1.15), .86, 2.25, -1.19, g); E.box(.04, .88, .03, '#fff6e6', .86, 2.25, -1.16, g); E.box(.78, .04, .03, '#fff6e6', .86, 2.25, -1.16, g);
  E.box(.8, .06, .24, '#fff6e6', -.82, 1.72, -1.15, g); for (const [x, c] of [[-1.06, '#ff7a8a'], [-.82, '#ffd23f'], [-.58, '#7b63e8']]) { E.cyl(.08, .065, .17, 10, c, x, 1.84, -1.15, g); const t = E.cyl(.012, .012, .24, 5, '#ffffff', x + .02, 2.0, -1.15, g); t.rotation.z = -.25; E.box(.03, .06, .025, c, x + .055, 2.12, -1.15, g); }
  E.box(.55, .05, .06, '#c9d2da', -.95, 2.62, -1.2, g); E.box(.42, .7, .07, '#ff8a7a', -.95, 2.28, -1.16, g); E.box(.43, .08, .08, '#fff1dc', -.95, 2.05, -1.155, g);
  // the sink: a wide coral counter with a white bowl
  E.box(1.7, .12, .72, '#ff9a86', 0, .84, .55, g); E.box(1.62, .7, .6, '#e86f66', 0, .43, .52, g); for (const x of [-.4, .4]) E.ico(.035, 1, '#ffd23f', x, .55, .84, g);
  E.cyl(.27, .2, .08, 18, '#fbfdff', 0, .93, .42, g); E.cyl(.22, .17, .012, 18, '#bfe6f2', 0, .972, .42, g); E.cyl(.028, .034, .22, 8, '#e4ebf2', 0, 1.02, .2, g); E.box(.05, .045, .17, '#e4ebf2', 0, 1.12, .27, g);
  E.cyl(.055, .055, .2, 9, '#5db0ff', .66, 1.0, .4, g); E.cyl(.02, .02, .06, 6, '#ffffff', .66, 1.13, .4, g);
  s.add(E.bake(g, .04));
  const mo = E.motes(50, [2.6, 2.6, 1.6], { col: '#e8fbff', k: 1.8, size: .014, rise: .1 }); s.add(mo);
  E.sunLight(s, V(.6, .7, .7), '#fff0d0', 1.6, { target: V(0, 1.2, 0), area: 3.5 }); E.ambient(s, '#fff2e8', '#3f8a94', 1.15); E.rimLight(s, V(-.5, .5, 4), '#fff2ec', 1.0); E.rimLight(s, V(-2, 1.2, -.5), '#ffc070', 1.4);
  return { s, cam, tick(t) { mo.tick(t); } };
}
const BATH = { fog: '#2f8f96', fogSun: '#ffe0b0', fogD: .003, fogH: 0, sun: V(.6, .7, .6), bloom: .2, bloomTh: 1.1, ex: 1.06, sat: 1.16, lift: '#06222a', vig: .34, capY: .8 };

// ---------- the home office: warm yellow wall, a wooden desk, morning sun ----------
function office({ gold = false } = {}) {
  const s = new THREE.Scene(), cam = E.camera(37), g = new THREE.Group(), r = rng(34); s.background = C('#c96a3a');
  E.box(8, 5, .14, '#f0a84a', 0, 2.5, -1.5, g); for (let i = 0; i < 17; i++) E.box(.07, 5, .02, '#f7bc62', -3.8 + i * .48, 2.5, -1.42, g);
  for (let i = 0; i < 16; i++) E.box(.5, .1, 6, C('#8a5a48').multiplyScalar(.85 + r() * .28), -4 + i * .53, -.05, .8, g);
  E.box(1.0, 1.15, .08, '#fff6e6', -.82, 2.35, -1.4, g); E.box(.86, 1.02, .04, E.glow(gold ? '#ffe9a0' : '#9fdcff', 1.1), -.82, 2.35, -1.35, g); E.box(.04, 1.02, .03, '#fff6e6', -.82, 2.35, -1.31, g); E.box(.86, .04, .03, '#fff6e6', -.82, 2.35, -1.31, g);
  E.box(.95, .06, .26, '#7a4a3a', .9, 2.3, -1.3, g); ['#5db0ff', '#ff6f6a', '#38b8a0', '#7b63e8', '#ffd23f'].forEach((c, i) => E.box(.1, .34 + (i % 3) * .06, .2, c, .58 + i * .13, 2.5 + (i % 3) * .03, -1.3, g));
  E.cyl(.14, .1, .22, 10, '#d85a4a', 1.15, .92, -.1, g); for (let i = 0; i < 7; i++) { const a = i * 2.4; E.ico(.09, 0, i % 2 ? '#3fae6a' : '#2f8f58', 1.15 + Math.sin(a) * .1, 1.1 + i * .045, -.1 + Math.cos(a) * .08, g); }
  E.box(2.9, .09, .95, '#b8744c', 0, .755, .35, g); E.box(2.9, .22, .05, '#94583a', 0, .6, .8, g);
  s.add(E.bake(g, .04));
  const mo = E.motes(45, [3, 2.8, 1.8], { col: '#fff0c0', k: 2, size: .012, rise: .07 }); s.add(mo);
  E.sunLight(s, V(-.6, .75, .65), '#ffe6b8', 1.55, { target: V(0, 1.1, 0), area: 4 }); E.ambient(s, '#fff0e0', '#9a5048', 1.1); E.rimLight(s, V(.4, .5, 4), '#fff0e6', 1.0); E.rimLight(s, V(2, 1.3, -.6), '#8fd0ff', 1.3);
  return { s, cam, tick(t) { mo.tick(t); } };
}
const OFF = { fog: '#b86a40', fogSun: '#ffe0a0', fogD: .003, fogH: 0, sun: V(-.6, .7, .6), bloom: .22, bloomTh: 1.1, ex: 1.05, sat: 1.16, lift: '#1c0c08', vig: .36, capY: .8 };
const laptop = (s, x, z, ry) => { const g = new THREE.Group(); g.position.set(x, .8, z); g.rotation.y = ry; s.add(g); E.box(.5, .025, .34, '#cfd6e2', 0, .012, -.1, g); const lid = E.box(.5, .32, .022, '#cfd6e2', 0, .18, .1, g); lid.rotation.x = .12; E.ico(.03, 1, E.glow('#7dffea', 1.3), 0, .19, .125, g); return g; };
// a video call: a screen of w x h with the boss in it, wearing your eyebrows
function call(s, x, y, z, w, h, k = .62) {
  const g = new THREE.Group(); g.position.set(x, y, z); s.add(g);
  E.box(w + .1, h + .1, .06, '#221e34', 0, 0, -.2, g); E.box(w, h, .02, E.glow('#3f5fa8', .62), 0, 0, -.16, g).castShadow = false;
  const b = E.redEyes(new Person({ ...BOSS, size: k })); [b.aL, b.aR, b.lL, b.lR].forEach(q => { q.visible = false; }); b.position.set(0, .12 * h - 1.385 * k, 0); g.add(b);
  const q = [0, 1].map(i => wear(brow(i, 1), b, [[-.15, .2, .31], [.15, .2, .31]], i, .27));
  const bar = E.box(w + .1, .1, .12, '#221e34', 0, -h / 2 - .02, .14, g); void bar;
  g.traverse(o => { o.castShadow = false; }); return { g, b, q };
}
const bossFace = (c, t, a, proud = 1) => { c.b.stone({ smile: .9 * proud, mouth: mouth(a), brow: .4, lookY: .35 }, t + .8, { lid: [.3, .1], red: 0, pupil: .85 }); c.q.forEach((q, i) => { q.position.y = .2 - .29 * .27 + Math.max(0, Math.sin(t * 8 + i * 1.2)) * .045; q.rotation.z = (i ? -1 : 1) * Math.sin(t * 8 + i) * .2; }); };

export const scenes = {
  // 1. Your eyebrows jump off your face
  jump() {
    const w = bath(), { s, cam } = w, h = hero(s, 0, -.12, 0), bs = [0, 1].map(i => brow(i, .24)); bs.forEach(q => s.add(q));
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); const j = .1, u = clamp((t - j) / (dur * .72)), gone = seg(t, j, j + .3);
      h.setPose({ ...pose.idle(t), lean: -.1 * gone, hx: -.08 + .14 * u, aL: gone * 1.0, aR: gone * 1.0, zL: .3 + gone * .5, zR: .3 + gone * .5, eL: 1.9 * gone, eR: 1.9 * gone });
      h.stone(mixMood({ smile: .4, mouth: .1 }, { ...mood.shock, mouth: .9, lookY: -1 }, gone), t, { lid: lerp(.25, .02, gone), red: .12, pupil: lerp(1, .5, gone) });
      bs.forEach((q, i) => { const sd = i ? 1 : -1, from = atSkull(h, [ON[i][0], ON[i][1], ON[i][2] + .02]), to = V(sd * .27, .92, .66), k = ease(u), p = from.clone().lerp(to, k); p.y += Math.sin(Math.PI * k) * .42; p.z += Math.sin(Math.PI * k) * .25; p.x += sd * Math.sin(Math.PI * k) * .12; const sz = lerp(.24, .34, seg(k, 0, .5));
        q.bare(u < .12); q.scale.setScalar(sz); q.position.copy(p); q.position.y -= .29 * sz; q.rotation.set(0, sd * .36 * (1 - k), sd * Math.sin(Math.PI * k) * 1.3); q.arm(0, .3, 1.8).arm(1, .3, 1.8); talkBrow(q, t, .5 * Math.sin(Math.PI * k), { ph: i }); });
      shot(cam, t, [V(.05, 1.62, 2.55), V(0, 1.43, 0)], [V(-.05, 1.6, 3.05), V(0, 1.33, .2)], t / dur, { hand: .025, roll: bang(t, j, 22) * .05 });
      return { ...BATH, focus: cam.position.z - .3, blur: .12, capY: .69 }; } };
  },
  // 2. That is it, we quit
  quit() {
    const w = bath(), { s, cam } = w, h = hero(s, 0, -.3, 0), bs = [0, 1].map(i => { const q = brow(i, .36); q.position.set(i ? .2 : -.2, .9, .72); q.rotation.y = i ? -.2 : .2; s.add(q); return q; });
    const bags = bs.map((q, i) => { const g = new THREE.Group(); E.box(.34, .24, .14, i ? '#38b8a0' : '#ffd23f', 0, -.1, 0, g); E.box(.14, .08, .04, '#5a3424', 0, .05, 0, g); g.position.set(i ? .06 : -.06, -.14, .04); q.arms[i].add(g); return g; }); void bags;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 3); const a = line.talk(t), sh = seg(t, 0, .25);
      h.setPose({ ...pose.idle(t), lean: .22, hx: .15, aL: 1.0, aR: 1.0, eL: 1.8, eR: 1.8, zL: .25, zR: .25 }); h.stone({ ...mood.shock, mouth: .5, lookY: -1 }, t + 1, { lid: .05, red: .12, pupil: .55 });
      bs.forEach((q, i) => { q.step(t + i * .3, a * .8, 13); q.arm(i, .15, .5).arm(1 - i, 1.4 + Math.sin(t * 14) * .5 * a, 1.4); talkBrow(q, t, a, { ph: i * 1.3, lid: i ? [.12, .2] : [.22, .1] }); });
      shot(cam, t, [V(.12, 1.6, 3.35), V(0, 1.2, .5)], [V(-.04, 1.45, 2.8), V(0, 1.15, .65)], t / dur, { hand: .02, roll: sh * -.02 });
      return { ...BATH, focus: cam.position.z - .75, blur: .3 }; } };
  },
  // 3. You have been frowning at us all year
  year() {
    const w = bath(), { s, cam } = w, q = brow(0, .52), q2 = brow(1, .3); q.position.set(-.06, .9, .76); q2.position.set(.42, .9, .5); q2.rotation.y = -.5; s.add(q, q2);
    const h = hero(s, -.3, -.55, .2), y = E.sign('2026', { w: .52, h: .26, bg: '#fff6e0', ink: '#d8343f', size: .66 }); y.position.set(.22, 1.96, -1.0); s.add(y);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 6); const a = line.talk(t), pt = back(seg(t, 0, .3));
      q.body.position.y = a * .05; q.body.rotation.z = Math.sin(t * 9) * .06 * a; q.arm(0, .2, .7).arm(1, 1.5 * pt + Math.sin(t * 12) * .25 * a, .5); talkBrow(q, t, a, { lid: [.25, .05], pupil: .7 });
      q2.step(t, .25, 9); q2.arm(0, .2, .6).arm(1, .2, .6); q2.stone({ ...MAD, mouth: .08, lookX: -.8 }, t + 1.4, { lid: .35, red: 0, pupil: .8 });
      h.setPose({ ...pose.idle(t), lean: .12, hx: .2, hz: .1 }); h.stone({ ...mood.sad, mouth: .1, lookY: -.8, lookX: .4 }, t + 2, { lid: .3, red: .12, pupil: .9 });
      shot(cam, t, [V(.22, 1.55, 3.0), V(0, 1.27, .6)], [V(-.06, 1.38, 2.35), V(-.02, 1.18, .75)], t / dur, { hand: .03, roll: .04 - a * .03 });
      return { ...BATH, focus: cam.position.z - .85, blur: .3 }; } };
  },
  // 4. And you have a call at nine
  nine() {
    const w = bath(), { s, cam } = w, h = hero(s, -.12, -.15, 0), bs = [0, 1].map(i => { const q = brow(i, .27); q.rotation.y = 1.0; s.add(q); return q; });
    const clock = new THREE.Group(); clock.position.set(.4, 2.22, -1.0); s.add(clock); E.cyl(.29, .29, .05, 24, '#ff6f6a', 0, 0, 0, clock).rotation.x = Math.PI / 2; E.cyl(.25, .25, .05, 24, '#fff8ea', 0, 0, .02, clock).rotation.x = Math.PI / 2; for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283; E.box(.018, .04, .01, '#2a1620', Math.sin(a) * .2, Math.cos(a) * .2, .05, clock).rotation.z = -a; }
    E.box(.17, .035, .012, '#2a1620', -.075, 0, .06, clock); const mh = new THREE.Group(); mh.position.z = .07; clock.add(mh); E.box(.022, .2, .012, '#2a1620', 0, .09, 0, mh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 9); const a = line.talk(t), nv = line.word('девять') || dur * .35, pan = seg(t, nv - .15, nv + .15), sh = Math.sin(t * 19);
      clock.scale.setScalar(1 + .18 * pan + Math.abs(sh) * .06 * pan); clock.rotation.z = sh * .07 * pan; mh.rotation.z = lerp(.6, 0, seg(t, 0, nv));
      h.setPose({ ...pose.idle(t), lean: lerp(0, -.06, pan), tilt: sh * .02 * pan, hz: sh * .04 * pan, aL: .9 * pan, aR: .9 * pan, zL: .3 + 1.1 * pan, zR: .3 + 1.1 * pan, eL: 2.2 * pan, eR: 2.2 * pan });
      h.stone(mixMood({ smile: -.2, mouth: .05, lookX: .8, lookY: .7 }, { ...mood.scared, mouth: .75, lookX: 0 }, pan), t, { lid: lerp(.2, .03, pan), red: .2, pupil: lerp(.95, .5, pan) });
      bs.forEach((q, i) => { const x = -.05 + i * .34 + t * .26; q.position.set(x, .9, .72 - i * .12); q.step(t + i * .25, 1, 12); q.arm(0, Math.sin(t * 12) * .6, .5).arm(1, -Math.sin(t * 12) * .6, .5); q.stone({ smile: -.3, mouth: .08, lookX: .9 }, t + i, { lid: .3, red: 0, pupil: .8 }); });
      shot(cam, t, [V(.15, 1.75, 4.0), V(.04, 1.45, 0)], [V(-.02, 1.7, 3.55), V(0, 1.48, 0)], t / dur, { hand: .03 });
      return { ...BATH, focus: cam.position.z - .2, blur: .14 }; } };
  },
  // 5. PearMind, what is on my screen?!
  call() {
    const w = office(), { s, cam } = w, h = hero(s, .02, -.3, 0), lp = laptop(s, -.02, .48, 0); lp.scale.setScalar(1.1); const p = new Pear({ size: .4, eyes: 1.12 }); p.position.set(-.42, .8, .62); p.rotation.y = .35; s.add(p); h.position.y = -.04;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); const a = line.talk(t);
      h.setPose({ ...pose.idle(t), lean: .14, hx: -.14 - a * .1, hz: Math.sin(t * 9) * .05 * a, aL: 1.0 + Math.sin(t * 14) * .2, aR: 1.0 - Math.sin(t * 14) * .2, zL: 1.0, zR: 1.0, eL: 1.9, eR: 1.9 });
      h.stone({ smile: -.5, mouth: mouth(a, .15), open: 1.3 }, t + 2, { lid: .03, red: .2, pupil: .55 });
      p.stone({ smile: .3, mouth: .05, brow: .6, lookX: .9, lookY: .5 }, t + 1, { lid: .1, red: 0, pupil: 1 });
      shot(cam, t, [V(.2, 1.85, 3.9), V(-.04, 1.2, 0)], [V(-.08, 1.72, 3.25), V(-.05, 1.23, 0)], t / dur, { hand: .045, roll: Math.sin(t * 11) * .016 * a });
      return { ...OFF, focus: cam.position.z + .2, blur: .25 }; } };
  },
  // 6. Your boss. And he is already wearing your eyebrows
  promo() {
    const w = office(), { s, cam } = w, c = call(s, .24, 1.62, -.25, 1.0, 1.15, .7), h = hero(s, -.48, -.45, .55), p = new Pear({ size: .5, eyes: 1.12 }); p.position.set(.06, .8, .78); s.add(p);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 3); const a = line.talk(t), br = line.word('уже') || dur * .5, zm = seg(t, br - .2, br + .2);
      p.hop(t, .3 + .35 * a, 7.4); p.rotation.y = -.05 + Math.sin(t * 3.7) * .14; p.stone({ smile: .9, mouth: mouth(a), brow: .4, blush: .5 }, t + 1.2, { lid: [.02, .12], red: 0, pupil: [.85, .95] });
      bossFace(c, t, .15 + .1 * Math.sin(t * 7), 1); c.g.scale.setScalar(1 + .05 * zm);
      h.setPose({ ...pose.idle(t), lean: .06, hy: .2, aL: .5, aR: .5, eL: 1.6, eR: 1.6 }); h.stone({ ...mood.shock, mouth: .3 + .5 * zm, lookX: .9, lookY: .2 }, t + 2, { lid: .04, red: .15, pupil: .55 });
      shot(cam, t, [V(-.05, 1.8, 5.0), V(-.05, 1.36, .1)], [V(.08, 1.74, 4.35), V(.0, 1.36, .1)], seg(t, br - .5, br + .4), { hand: .014 });
      return { ...OFF, focus: cam.position.z - .3, blur: .1, ad: seg(t, .08, .4), capY: .8 }; } };
  },
  // 7. They suit me! I am keeping them
  boss() {
    const s = new THREE.Scene(), cam = E.camera(37); s.background = C('#141026'); const c = call(s, 0, 1.45, 0, 1.3, 2.1, 1.0); 
    const mo = E.motes(40, [1.3, 2, .3], { col: '#ffe9a0', k: 2.4, size: .016, rise: .2 }); mo.position.set(0, .6, -.08); s.add(mo);
    E.sunLight(s, V(-.4, .6, .8), '#fff0d8', 1.5, { target: V(0, 1.4, 0), area: 2.5 }); E.ambient(s, '#e8ecff', '#5a4a8a', 1.2); E.rimLight(s, V(.6, .3, 3), '#ffe6dc', 1.0); E.rimLight(s, V(2, 1, -.3), '#7ab8ff', 1.4);
    return { scene: s, cam, draw(t, dur, line) { mo.tick(t); const a = line.talk(t), k2 = line.word('оставляю') || dur * .5, nod = bang(t, k2, 14);
      bossFace(c, t, a); c.b.head.rotation.set(-.08 + nod * .25, Math.sin(t * 2.6) * .2, Math.sin(t * 3.3) * .1); c.b.tor.rotation.z = Math.sin(t * 3.3) * .05;
      shot(cam, t, [V(.08, 1.66, 3.5), V(0, 1.45, 0)], [V(-.05, 1.72, 2.75), V(0, 1.56, 0)], t / dur, { hand: .012, roll: nod * .03 });
      return { fog: '#1a1430', fogD: .002, fogH: 0, sun: V(-.4, .6, .8), bloom: .22, bloomTh: 1.1, ex: 1.05, sat: 1.15, vig: .36, lift: '#0a0820', capY: .8, focus: cam.position.z - .3, blur: .08 }; } };
  },
  // 8. Come back. I will not do it again
  sorry() {
    const w = office(), { s, cam } = w, h = hero(s, 0, -.1, 0);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 6); const a = line.talk(t);
      h.setPose({ ...pose.idle(t), lean: .12, hx: .08, hz: .14 + Math.sin(t * 2) * .03, aL: .95, aR: .95, zL: -.14, zR: -.14, eL: 1.9, eR: 1.9, wL: -.35, wR: -.35 });
      h.stone({ smile: -.55, mouth: a * .55, brow: .5, tilt: .7, open: 1.3, lookY: .25 }, t, { lid: .12, red: .25, pupil: 1.1 });
      shot(cam, t, [V(.2, 1.68, 2.9), V(0, 1.42, 0)], [V(-.03, 1.6, 2.35), V(0, 1.42, 0)], t / dur, { hand: .01 });
      return { ...OFF, focus: cam.position.z - .1, blur: .35, ex: 1.0, tint: '#e8e8ff' }; } };
  },
  // 9. And you smile, for the first time since March
  smile() {
    const w = office({ gold: true }), { s, cam } = w, h = hero(s, 0, -.1, 0), spark = E.motes(80, [1.8, 2.2, .9], { col: '#fff0a0', k: 3, size: .022, rise: .4, sway: .25 }); spark.position.set(0, .6, .1); s.add(spark);
    const sun = new THREE.PointLight('#ffd060', 0, 5, 1.4); sun.position.set(.6, 2.1, 1.0); s.add(sun);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 8); spark.tick(t); const g = back(seg(t, .15, .75)), mar = line.word('впервые') || dur * .5, ck = seg(t, mar - .1, mar + .15);
      sun.intensity = 4 * seg(t, .1, .8);
      h.setPose({ ...pose.idle(t), lean: .02, hx: -.06, hz: Math.sin(t * 3) * .08 * g, aL: .4, aR: .4, zL: .5 + 1.0 * ck, zR: .5 + 1.0 * ck, eL: 1.6, eR: 1.6, y: Math.abs(Math.sin(t * 6)) * .03 * ck });
      h.stone(mixMood({ smile: -.5, mouth: .05, open: 1 }, { smile: 1, mouth: .55, blush: 1, open: 1.1 }, g), t + 1, { lid: lerp(.2, .1, g), red: .05, pupil: 1.1 });
      shot(cam, t, [V(-.18, 1.65, 3.2), V(0, 1.42, 0)], [V(.1, 1.6, 2.6), V(0, 1.45, 0)], t / dur, { hand: .012 });
      return { ...OFF, rays: .16, rayPos: V(-6, 7, -20), rayCol: '#ffe0a0', focus: cam.position.z - .1, blur: .3, ex: 1.1 }; } };
  },
  // 10. The eyebrows jump back... under your nose
  back() {
    const w = office({ gold: true }), { s, cam } = w, h = hero(s, 0, -.1, 0), bs = [0, 1].map(i => brow(i, .3)); bs.forEach(q => s.add(q)); const st = [0, 1].map(i => { const q = wear(brow(i, 1), h, STACHE, i, .24, (i ? -1 : 1) * .2); q.visible = false; return q; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 10); const nose = line.word('под') || dur * .6, hit = nose, got = t >= hit, j = back(seg(t, hit, hit + .2));
      h.setPose({ ...pose.idle(t), lean: got ? -.06 : .02, hx: got ? .06 - .1 * j : -.04, hz: bang(t, hit, 20) * .15, aL: .9 * j, aR: .9 * j, zL: .4 + .3 * j, zR: .4 + .3 * j, eL: 2.0 * j, eR: 2.0 * j });
      h.stone(mixMood({ smile: 1, mouth: .4, blush: 1, lookY: .5 }, { smile: -.2, mouth: .4, open: 1.3, lookY: -1 }, seg(t, hit - .05, hit + .1)), t + 2, { lid: got ? .02 : .12, red: .1, pupil: got ? .55 : 1 });
      bs.forEach((q, i) => { const sd = i ? 1 : -1, u = clamp(t / hit), to = atSkull(h, [STACHE[i][0], STACHE[i][1], STACHE[i][2] + .03]), from = V(sd * .75, .9, .9), k = ease(u), p = from.clone().lerp(to, k); p.y += Math.sin(Math.PI * k) * .75; q.visible = !got; q.bare(u > .9); const sz = lerp(.34, .24, seg(k, .5, 1)); q.scale.setScalar(sz); q.position.copy(p); q.position.y -= .29 * sz; q.rotation.set(0, 0, sd * Math.sin(Math.PI * k) * 2.2); q.arm(0, .2, 1.9).arm(1, .2, 1.9); q.stone({ smile: 1, mouth: .4 }, t + i, { lid: .1, red: 0, pupil: .9 }); });
      st.forEach((q, i) => { q.visible = got; q.scale.setScalar(.24 * (1 + .5 * Math.max(0, bang(t, hit, 16)))); q.rotation.z = (i ? -1 : 1) * (.2 + Math.sin(t * 11) * .14 * (got ? 1 : 0)); });
      shot(cam, t, [V(.08, 1.66, 3.1), V(0, 1.45, 0)], [V(-.03, 1.5, 2.2), V(0, 1.4, 0)], seg(t, hit - .5, hit + .5), { hand: .016, roll: bang(t, hit, 24) * .05 });
      return { ...OFF, focus: cam.position.z - .15, blur: .3 }; } };
  },
  // 11. Have you smiled even once today?
  ask() {
    const w = office({ gold: true }), { s, cam } = w, h = hero(s, .1, -.25, 0), st = [0, 1].map(i => wear(brow(i, 1), h, STACHE, i, .24, (i ? -1 : 1) * .2)), p = new Pear({ size: .46, eyes: 1.12 }); p.position.set(-.45, .8, .6); p.rotation.y = .2; s.add(p);
    const bald = [0, 1].map(i => { const q = brow(i, .2); q.position.set(.42 + i * .26, .8, .66); q.rotation.y = -.3; s.add(q); return q; }); bald.forEach(q => { q.visible = false; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 12); const a = line.talk(t), sw = Math.sin(t * 3);
      h.setPose({ ...pose.idle(t), hx: -.03, hz: sw * .08, aL: .5, aR: 2.2, zL: .3, zR: .6, eL: 1.2, eR: .7, wR: Math.sin(t * 9) * .3 });
      h.stone({ smile: 1, mouth: .2 + a * .7, blush: 1 }, t + 2, { lid: [.1, t > dur - .9 && t < dur - .4 ? .97 : .1], red: .05, pupil: 1.05 });
      st.forEach((q, i) => { q.rotation.z = (i ? -1 : 1) * (.2 + Math.max(0, Math.sin(t * 7)) * .22); });
      p.hop(t, .45 * seg(t, dur * .45, dur * .55), 5); p.stone({ smile: .95, mouth: .4, brow: .3, blush: .5 }, t + 1.7, { lid: [.04, .12], red: 0, pupil: [.85, .95] });
      shot(cam, t, [V(.12, 2.05, 4.3), V(0, 1.68, 0)], [V(-.05, 1.98, 3.85), V(0, 1.66, 0)], t / dur, { hand: .012 });
      return { ...OFF, focus: cam.position.z - .2, blur: .12, capY: .3, ad: seg(t, dur * .42, dur * .42 + .35), adText: { y: .135 } }; } };
  },
};
