// Episode 29: red eyes and a talking fridge. Nothing is ever smoked, drunk or named: only the night gets strange.
import * as E from './engine.js';
const { THREE, V, C, Person, Sofa, Fridge, Cat, pose, mood, mix, mixMood, add, seg, ease, lerp, clamp, back, rng, wob, shot } = E;

const HERO = { top: '#ff8a3c', pants: '#4a5aa8', hair: '#5a2f63', skin: '#f3b892', shoes: '#fff1dc', size: 1.04, seed: 33 };
const HIM = { top: '#ff5d73', pants: '#ff5d73', shoes: '#d99a78', style: 'bald', skin: '#e0a27c', hair: '#3a2a2a', seed: 14, size: .5 };
const hero = (s, x = 0, z = 0, ry = 0) => { const p = E.redEyes(new Person(HERO)).at(x, z, ry); s.add(p); return p; };
const BLANK = { smile: .25, brow: .25, tilt: .25, open: 1 };       // happily empty
const HUH = { smile: -.1, brow: .75, tilt: .3, open: 1.05, mouth: .25 };

// ---------- the kitchen ----------
function kitchen({ night = true } = {}) {
  const s = new THREE.Scene(), cam = E.camera(44), g = new THREE.Group(), r = rng(12), n = night; s.background = C(n ? '#1a1038' : '#c9a088');
  for (let i = 0; i < 12; i++) for (let j = 0; j < 9; j++) E.box(.54, .06, .54, (i + j) % 2 ? (n ? '#6a55b8' : '#f4e2c6') : (n ? '#3d2f86' : '#e59a6c'), -3.1 + i * .56, -.03, -1.5 + j * .56, g);
  E.box(9, 7, .1, n ? '#5b3fa6' : '#ffd08a', 0, 3.5, -1.5, g); for (let i = 0; i < 15; i++) for (let j = 0; j < 4; j++) E.box(.42, .24, .03, C(n ? '#7a5ad0' : '#fff0d0').multiplyScalar(.9 + r() * .18), -3.1 + i * .45, 1.1 + j * .27, -1.44, g);
  E.box(2.6, .86, .7, n ? '#37a08a' : '#6cc7a4', -1.75, .45, -1.1, g); E.box(2.7, .08, .8, '#ffe3bd', -1.75, .92, -1.08, g); for (let i = 0; i < 4; i++) { E.box(.56, .66, .03, n ? '#2f8a7a' : '#5ab594', -2.72 + i * .64, .46, -.74, g); E.box(.16, .03, .03, '#ffe3bd', -2.72 + i * .64, .7, -.71, g); }
  E.box(1.9, .75, .4, n ? '#37a08a' : '#6cc7a4', -2.0, 2.9, -1.25, g); E.cyl(.13, .11, .24, 9, '#ff5d73', -1.35, 1.08, -1.05, g); E.cyl(.03, .03, .1, 6, '#3a2a48', -1.35, 1.25, -1.05, g); for (let i = 0; i < 3; i++) E.cyl(.07, .06, .16, 8, ['#ffd23f', '#8fd8ff', '#ff9fb0'][i], -.95 + i * .19, 1.04, -1.1, g);
  E.box(1.1, 1.2, .07, '#fff1dc', -.35, 2.55, -1.43, g); E.box(.96, 1.06, .05, E.glow(n ? '#2a2f9a' : '#a8e6ff', n ? 1.1 : 1.35), -.35, 2.55, -1.4, g); E.box(.05, 1.06, .04, '#fff1dc', -.35, 2.55, -1.36, g); E.box(.96, .05, .04, '#fff1dc', -.35, 2.55, -1.36, g);
  if (n) for (const [x, y] of [[-.62, 2.85], [-.15, 2.78], [-.52, 2.3], [-.1, 2.35]]) E.ico(.014, 0, E.glow('#fff0c0', 2.4), x, y, -1.36, g);
  s.add(E.bake(g, .04));
  const a = new THREE.PointLight('#ff4fc0', n ? 9 : 0, 8, 1.4), b = new THREE.PointLight('#38ffb0', n ? 6 : 0, 8, 1.4); a.position.set(-2.2, 2.4, 1.4); b.position.set(2.3, 1.2, 1.2); s.add(a, b);
  E.sunLight(s, V(-.4, .9, .8), n ? '#c9b4ff' : '#ffe0b0', n ? 1.35 : 2.0, { target: V(0, .8, 0), area: 4, res: 1024 }); E.ambient(s, n ? '#a08cff' : '#fff2e0', n ? '#a04a80' : '#b0705a', n ? 1.15 : 1.2); E.rimLight(s, V(-.6, 1.3, 4), n ? '#ffd9c0' : '#fff4e4', n ? 1.15 : 1.5);
  const mo = E.motes(60, [3.6, 3.2, 1.8], { col: n ? '#b8ffdc' : '#ffe6a0', k: 2.6, size: .014, rise: .1, sway: .25 }); s.add(mo);
  return { s, cam, tick(t) { mo.tick(t); if (n) { a.color.setHSL((.88 + Math.sin(t * .9) * .09 + 1) % 1, 1, .62); b.color.setHSL(.42 + Math.sin(t + 1) * .1, 1, .6); } } };
}
const HIGH = { fog: '#3a2480', fogSun: '#ff8ad0', fogD: .008, fogH: 0, sun: V(-.4, .8, .7), bloom: .3, bloomTh: .85, ex: 1.18, sat: 1.22, lift: '#1a0838', vig: .42 };
const DAY = { fog: '#c9a088', fogSun: '#ffe8c0', fogD: .005, fogH: 0, sun: V(-.4, .9, .8), bloom: .2, bloomTh: .95, ex: 1.24, sat: 1.12, lift: '#20100c', vig: .3 };
const drift = (t, k = 1) => ({ ca: .02 + .018 * (1 + Math.sin(t * 1.7)) * k }); // colours slide apart, like the head does
const sway = (t, k = 1) => Math.sin(t * 1.15) * .05 * k;
function fridge(s, x = .52, z = -.5, ry = -.3, open = 1) { const f = new Fridge(); f.position.set(x, 0, z); f.rotation.y = ry; f.door(open); s.add(f); return f; }

function bedroom() {
  const s = new THREE.Scene(), cam = E.camera(42), g = new THREE.Group(); s.background = C('#141036');
  for (let i = 0; i < 16; i++) E.box(.4, .1, 7, C('#5a4a9a').multiplyScalar(.85 + (i * 7 % 5) * .07), -3.1 + i * .41, -.06, .5, g);
  E.box(8, 4.6, .1, '#6a4ac0', 0, 2.3, -1.55, g); for (let i = 0; i < 18; i++) E.box(.1, 4.6, .03, '#7d5cd8', -3.4 + i * .4, 2.3, -1.49, g);
  E.box(.62, .5, .05, '#ffe3bd', -1.35, 1.75, -1.47, g); E.box(.5, .38, .06, '#38b89c', -1.35, 1.75, -1.465, g); E.ico(.09, 1, '#ffd23f', -1.42, 1.8, -1.42, g);
  const rug = E.cyl(1.7, 1.7, .02, 22, '#2f9a8a', 0, .01, .9, g); rug.scale.z = .9;
  E.box(2.0, .3, 2.5, '#a8623c', 0, .2, .1, g); E.box(2.1, .95, .12, '#c47a48', 0, .55, -1.2, g); E.box(1.86, .24, 2.36, '#f4ecff', 0, .45, .1, g);
  for (const x of [-1.45, 1.45]) { E.box(.5, .5, .46, '#a8623c', x, .25, -.9, g); } E.cyl(.09, .13, .2, 8, '#ffd23f', 1.45, .6, -.9, g);
  s.add(E.bake(g, .03));
  const sh = E.cyl(.14, .22, .24, 9, E.glow('#ffb45c', 1.8), 1.45, .82, -.9, s); sh.castShadow = false;
  const l = new THREE.PointLight('#ff9a4a', 7, 6, 1.4); l.position.set(1.5, 1.5, -.5); s.add(l); const p = new THREE.PointLight('#ff4fc0', 5, 6, 1.4); p.position.set(-2.3, 3.0, 2.4); s.add(p);
  for (const x of [-.46, .46]) { const q = E.box(.76, .16, .5, x < 0 ? '#8fd8ff' : '#ffc2dc', x, .63, -.82, s); q.rotation.x = .12; }
  E.sunLight(s, V(-.4, 1, .35), '#c4b8ff', 1.7, { target: V(0, .5, 0), area: 4, res: 1024 }); E.ambient(s, '#a898ff', '#a04a80', 1.2); E.rimLight(s, V(.3, 4, 1.6), '#ffd9c8', .9);
  const mo = E.motes(50, [3, 2, 3], { col: '#b8ffdc', k: 2.4, size: .012, rise: .12 }); mo.position.y = .8; s.add(mo);
  return { s, cam, mo };
}
// a person lying on the back, head on the pillow, under a blanket
function lying(s, x) { const h = hero(s); h.rotation.set(-Math.PI / 2, 0, 0); h.position.set(x, .7, .72); return h; }
function blanket(s, x, w) { const g = new THREE.BoxGeometry(w, .3, 1.55, 9, 1, 10); E.jitter(g, .055, 5); const b = E.mesh(g, '#ffb13c', x, .8, .55, s); const c = E.box(w + .02, .08, .2, '#fff1dc', 0, .15, -.72, b); void c; return b; }
const TOP = { fog: '#241a5a', fogSun: '#ff8ad0', fogD: .006, fogH: 0, sun: V(-.4, 1, .3), bloom: .28, bloomTh: .85, ex: 1.18, sat: 1.18, lift: '#160a36', vig: .45 };

export const scenes = {
  // 1. Red eyes, and then who is talking
  eyes() {
    const w = kitchen(), { s, cam } = w, f = fridge(s), h = hero(s, -.55, .15, .5);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); const l2 = line(1), go = seg(t, l2 - .15, l2 + .55), sw = Math.sin(t * 1.3) * .05;
      h.setPose(add(pose.idle(t), { tilt: sw, hz: sw * 1.6, hx: -.04, hy: .1 * go - .28 * (1 - go), aL: .2, eL: .5 }));
      h.stone({ ...mixMood(BLANK, HUH, go), lookX: .8 * go }, t + 1, { lid: lerp(.4, .24, go) });
      f.setFace({ smile: -.3, brow: .3, tilt: -.25, open: 1.05, mouth: go * (.25 + .45 * Math.abs(Math.sin(t * 10))), lookX: -.9, lookY: -.1 }, t + 1.2); f.body.rotation.z = Math.sin(t * 10) * .012 * go; f.dr.rotation.y = 1.9 + Math.sin(t * 5) * .05;
      shot(cam, t, [V(-.38, 1.62, 1.75), V(-.55, 1.45, .2)], [V(-.1, 1.7, 5.3), V(.03, 1.18, 0)], go, { hand: .012, roll: sway(t) });
      return { ...HIGH, ...drift(t), focus: lerp(1.35, 4.9, go), blur: lerp(.45, .2, go), capY: lerp(.78, .8, go) }; } };
  },
  // 2. Close the door, it is cold
  cold() {
    const w = kitchen(), { s, cam } = w, f = fridge(s, 0, -.5, -.12), sn = E.motes(60, [1.0, 1.3, .8], { col: '#e8fbff', k: 2.2, size: .016, rise: -.35, sway: .2 }); sn.position.set(-.05, .05, .3); s.add(sn);
    const sc = E.mesh(new THREE.TorusGeometry(.5, .085, 6, 18), '#ff5d73', 0, 1.27, -.08, f.body); sc.rotation.x = Math.PI / 2; sc.scale.set(1.16, .98, 1); const e = E.box(.18, .46, .06, '#ff5d73', -.32, 1.02, .5, f.body); e.rotation.z = -.1; E.box(.185, .06, .065, '#fff1dc', 0, -.14, 0, e);
    return { scene: s, cam, draw(t, dur) { w.tick(t + 3); sn.tick(t); const k = Math.sin(t * 38) * .012; f.body.position.x = k; f.body.rotation.z = Math.sin(t * 31) * .008; f.dr.rotation.y = 1.75 + Math.sin(t * 22) * .03;
      f.setFace({ smile: -.65, brow: .1, tilt: -.45, open: .85, mouth: .2 + .5 * Math.abs(Math.sin(t * 9.5)), lookX: -.35, lookY: -.1 }, t + .6);
      shot(cam, t, [V(-.75, 1.7, 4.3), V(.08, 1.2, -.2)], [V(-.4, 1.78, 3.6), V(.05, 1.38, -.2)], t / dur, { hand: .012, roll: sway(t + 2, .7) });
      return { ...HIGH, ...drift(t), focus: 3.7, blur: .25, capY: .8 }; } };
  },
  // 3. You apologise and close it
  sorry() {
    const w = kitchen(), { s, cam } = w, f = fridge(s, .5, -.55, -.42), h = hero(s, -.5, .1, .55);
    return { scene: s, cam, draw(t, dur) { w.tick(t + 6); const bow = seg(t, .15, .55) * (1 - seg(t, 1.0, 1.35)), sh = seg(t, 1.1, 1.55);
      f.door(lerp(1, 0, ease(sh))); f.lamp.intensity = 5 * (1 - sh); h.setPose(mix(add(pose.idle(t), { lean: .5 * bow, hx: .15 * bow, aL: 1.05 * bow, aR: 1.05 * bow, eL: 1.3 * bow, eR: 1.3 * bow, wL: -.55 * bow, wR: -.55 * bow, hy: -.35 }), { aL: 1.15, eL: .2, zL: .2, lean: .1, zR: .3, eR: .3, hy: -.4 }, seg(t, 1.0, 1.3) * (1 - seg(t, 1.9, 2.3))));
      h.stone({ ...mixMood({ ...mood.sad, smile: -.2, tilt: .7 }, { ...BLANK, smile: .8 }, seg(t, 1.5, 1.9)), lookX: .6 }, t + 1, { lid: .38 });
      f.setFace(mixMood({ smile: -.6, tilt: -.4, open: .8, lookX: -.7 }, { smile: .9, squint: 1, blush: 1, brow: .4, lookX: -.5 }, seg(t, 1.55, 1.75)), t + 2); f.body.rotation.z = .03 * Math.sin((t - 1.5) * 26) * Math.exp(-Math.max(0, t - 1.5) * 6) * (t > 1.5 ? 1 : 0);
      shot(cam, t, [V(-.35, 1.75, 5.4), V(.02, 1.15, -.1)], [V(.1, 1.65, 4.9), V(.02, 1.2, -.1)], t / dur, { hand: .012, roll: sway(t + 4) });
      return { ...HIGH, ...drift(t), focus: 4.9, blur: .2, capY: .8 }; } };
  },
  // 4. Fine. Just some water
  water() {
    const w = kitchen(), { s, cam } = w, h = hero(s, 0, .2, 0); const c = E.tumbler(.075, .19, .7); h.fR.add(c); c.position.set(0, -h.fR.userData.L - .1, .06); c.rotation.x = 1.45; E.rimLight(s, V(.8, .8, 3), '#ffd0e8', .5);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 9); const up = seg(t, dur * .35, dur * .7), rub = 1 - seg(t, dur * .25, dur * .42);
      h.setPose(add(pose.idle(t), { aL: 1.9 * rub, eL: 1.75 * rub, zL: -.1 * rub, wL: -.35 * rub, aR: .5 + .65 * up, eR: .95 + .25 * up, zR: .14, hx: .16 * up, hz: Math.sin(t * 1.5) * .07 }));
      h.stone(mixMood({ smile: -.4, tilt: .3, brow: -.1, open: 1, mouth: .25 }, { ...BLANK, smile: .5, lookX: -.35, lookY: -.75 }, up), t + .9, { lid: lerp(.75, .42, up) });
      shot(cam, t, [V(.35, 1.6, 4.1), V(0, 1.12, .2)], [V(-.05, 1.62, 2.9), V(-.02, 1.26, .2)], t / dur, { hand: .014, roll: sway(t + 1) });
      return { ...HIGH, ...drift(t), focus: lerp(3.9, 2.6, ease(t / dur)), blur: .35, capY: .8 }; } };
  },
  // 5. There is your neighbour in the glass
  glass() {
    const w = kitchen(), { s, cam } = w, g = E.tumbler(.62, 1.35, .84), k = 2.15; g.position.set(0, .35, 1.3); s.add(g); E.box(5, .12, 2.2, '#ffe3bd', 0, .29, 1.2, s);
    const h = hero(s, 0, -.55, 0); h.scale.setScalar(k); h.position.y = -.02; const n = swimmer(s, g);
    return { scene: s, cam, draw(t, dur) { w.tick(t + 12); n.tick(t); const lean = seg(t, .05, .7);
      h.setPose(add(pose.idle(t * .6), { lean: .1 + .12 * lean, hx: .12, hz: Math.sin(t * 1.2) * .06 })); h.stone({ ...mixMood(BLANK, { ...HUH, mouth: .5, open: 1.12 }, seg(t, .5, 1.0)), lookY: -.95 }, t + 1, { lid: lerp(.45, .12, seg(t, .5, 1.0)) });
      shot(cam, t, [V(.35, 2.6, 7.4), V(0, 1.95, 0)], [V(-.1, 2.4, 6.6), V(0, 1.95, 0)], t / dur, { hand: .012, roll: sway(t + 3, .7) });
      return { ...HIGH, ...drift(t, .7), focus: 5.1, blur: .12, capY: .82 }; } };
  },
  // 6. He wants to know when breakfast is
  resort() {
    const w = kitchen(), { s, cam } = w, g = E.tumbler(.62, 1.35, .84); g.position.set(0, .35, 1.3); s.add(g); E.box(5, .12, 2.2, '#ffe3bd', 0, .29, 1.2, s); const n = swimmer(s, g), h = hero(s, .3, -1.0, 0); h.scale.setScalar(2.15); h.position.y = .1;
    return { scene: s, cam, draw(t, dur) { w.tick(t + 15); n.tick(t + 3, 1); h.setPose(add(pose.idle(t * .6), { lean: .15, hx: .1 })); h.stone({ ...HUH, lookY: -.9, lookX: -.3 }, t + 1, { lid: .3 });
      shot(cam, t, [V(.35, 2.3, 4.7), V(0, 1.62, 1.3)], [V(.1, 2.1, 4.1), V(0, 1.6, 1.3)], t / dur, { hand: .008, roll: sway(t + 5, .6) });
      return { ...HIGH, ...drift(t, .5), focus: lerp(3.2, 2.6, ease(t / dur)), blur: .5, capY: .8 }; } };
  },
  // 7. Your cat is doing the rent
  cat() {
    const w = lounge(), { s, cam, cat } = w;
    return { scene: s, cam, draw(t, dur) { w.tick(t); const tap = Math.abs(Math.sin(t * 11));
      cat.arms[0].rotation.set(-1.0 - tap * .35, 0, .25); cat.arms[1].rotation.set(-1.05, 0, -.15); cat.head.rotation.set(.22 - .18 * seg(t, dur - .8, dur - .5), Math.sin(t * 1.4) * .1, Math.sin(t * .9) * .05);
      cat.setFace({ smile: -.45, brow: -.1, tilt: -.45, open: .8, lookY: lerp(-.9, .1, seg(t, dur - .8, dur - .55)), lookX: -.2 }, t + 1);
      shot(cam, t, [V(.75, 2.0, 4.6), V(0, 1.32, 0)], [V(.1, 1.72, 3.2), V(0, 1.38, .1)], t / dur, { hand: .01, roll: sway(t + 2, .6) });
      return { ...HIGH, ...drift(t, .6), focus: lerp(4.4, 3.0, ease(t / dur)), blur: .3, capY: .8 }; } };
  },
  // 8. But you have no cat
  nocat() {
    const w = lounge({ x: .5, z: -.35 }), { s, cam, cat } = w, h = hero(s, -.52, .4, .15);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 4); const k = seg(t, dur * .42, dur * .55);
      h.setPose(mix({ ...pose.idle(t), hy: .35, zL: .5, eL: 1.2, zR: .4, eR: 1.2 }, { zL: .35, aL: 2.35, eL: 1.55, wL: -.4, zR: .35, aR: 2.35, eR: 1.55, wR: -.4, lean: -.04, hy: -.18, hx: -.02 }, k));
      h.stone(mixMood({ ...HUH, lookX: .9, mouth: .4 }, { ...mood.shock, mouth: .9, lookX: 0 }, k), t + 1, { lid: lerp(.3, .02, k) });
      cat.arms[0].rotation.set(-1.0, 0, .25); cat.arms[1].rotation.set(-1.0, 0, -.15); const slow = seg(t, dur * .55, dur * .75); cat.head.rotation.set(.02, -.45 * (1 - slow), .16 * slow); cat.setFace({ smile: -.3, brow: .1 + .5 * slow, tilt: -.2, open: .75, lookX: -.9 * (1 - slow) }, t + 2);
      shot(cam, t, [V(.05, 1.8, 5.3), V(0, 1.3, 0)], [V(-.05, 1.7, 4.7), V(0, 1.38, 0)], t / dur, { hand: .012, roll: sway(t + 6) });
      return { ...HIGH, ...drift(t), focus: 4.5, blur: .1, capY: .8 }; } };
  },
  // 9. You go to bed and you are already in it
  bed() {
    const w = bedroom(), { s, cam, mo } = w, a = lying(s, -.38), b = blanket(s, 0, 1.75), h = hero(s, -1.32, .9, .5); const hl = new THREE.PointLight('#ffd0b8', 7, 4, 1.4); hl.position.set(-1.0, 2.4, 2.4); s.add(hl);
    return { scene: s, cam, draw(t, dur, line) { mo.tick(t); const l2 = line(1), see = seg(t, l2 + .3, l2 + .7), x = lerp(-1.95, -1.42, seg(t, 0, l2 * .9)), wk = 1 - seg(t, l2 - .3, l2);
      h.at(x, .55, lerp(1.0, .15, see)); h.setPose(mix(pose.idle(t), pose.walk(t, 1.5, .8), wk)); h.setPose(add(mix(pose.idle(t), pose.walk(t, 1.5, .8), wk), { hx: -.3 + .12 * see, zL: .9 * see, zR: .7 * see, eL: 1.2 * see, eR: 1.2 * see })); h.stone(mixMood(BLANK, { ...mood.shock, lookY: -.5, lookX: .5 }, see), t + 1, { lid: lerp(.6, .05, see) });
      a.setPose({ zL: .15, zR: .15, hx: .02, hz: .05 }); const op = seg(t, l2 + .25, l2 + .5); a.stone(mixMood({ smile: .3, open: 1 }, { ...BLANK, smile: .15, lookX: -.7 }, op), 1, { lid: lerp(.97, .4, op) }); b.scale.y = 1 + Math.sin(t * 2) * .05;
      shot(cam, t, [V(-.8, 4.2, 5.2), V(-.75, .75, .1)], [V(-.9, 3.75, 3.5), V(-.95, .95, -.25)], seg(t, l2 - .5, l2 + .5), { hand: .012, roll: sway(t, .6) });
      return { ...TOP, ...drift(t, .7), focus: 4.8, blur: .1, capY: .8 }; } };
  },
  // 10. Move over
  move() {
    const w = bedroom(), { s, cam, mo } = w, a = lying(s, .44), h = lying(s, -.44), b = blanket(s, 0, 1.8);
    return { scene: s, cam, draw(t, dur) { mo.tick(t + 5); const sl = seg(t, .55, 1.25), tk = 1 - seg(t, .8, 1.0), late = seg(t, dur - 1.0, dur - .6);
      a.position.x = lerp(.05, .44, sl); h.position.x = lerp(-1.6, -.44, seg(t, .75, 1.45)); h.visible = t > .7; a.setPose({ hy: -.45 * (1 - late), zL: .1, zR: .1 }); h.setPose({ hy: .5 * (1 - late) + .0, zL: .1, zR: .1 });
      a.stone({ ...BLANK, lookX: -.8 * (1 - late), mouth: tk * .5 * Math.abs(Math.sin(t * 9)) }, t + 1, { lid: .42 }); h.stone({ ...mixMood(HUH, BLANK, late), lookX: .8 * (1 - late) }, t + 1, { lid: lerp(.2, .45, late) }); b.scale.y = 1 + Math.sin(t * 2) * .05;
      shot(cam, t, [V(0, 4.3, 1.9), V(0, .8, -.28)], [V(0, 4.0, 1.4), V(0, .8, -.36)], t / dur, { hand: .01, roll: sway(t + 3, .8) });
      return { ...TOP, ...drift(t, .7), focus: 3.4, blur: .1, capY: .8 }; } };
  },
  // 11. Morning: the eyes are fine
  morning() {
    const w = kitchen({ night: false }), { s, cam } = w, f = fridge(s, .62, -.85, -.2, 0), h = hero(s, -.28, .35, .05); f.head.visible = false;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); const l2 = line(1), st = 1 - seg(t, l2 - .3, l2 + .1), wipe = seg(t, l2, l2 + .3);
      h.setPose(add(pose.idle(t), { zL: 2.5 * st, zR: 2.5 * st, eL: .5 * st, eR: .5 * st, hx: -.12 * st + .06 * wipe, lean: -.06 * st, aL: .0, aR: 1.75 * wipe, y: .02 * st }, )); if (wipe > 0) h.setPose(add(pose.idle(t), { zL: 2.5 * st, eL: .5 * st, aR: 1.95 * wipe, eR: 1.75 * wipe, wR: -.2 * wipe, zR: 2.5 * st * (1 - wipe) }));
      h.stone(mixMood({ smile: .9, mouth: .5, brow: .5, blush: .6 }, { smile: .8, brow: .2, blush: .5 }, wipe), t + .9, { lid: .12, red: 0 });
      shot(cam, t, [V(-.3, 1.55, 2.5), V(-.27, 1.42, .3)], [V(.1, 1.7, 4.7), V(.05, 1.2, 0)], seg(t, .5, dur - .4), { hand: .008 });
      return { ...DAY, ca: .008, focus: lerp(2.1, 4.2, seg(t, .5, dur - .4)), blur: .3, capY: .8 }; } };
  },
  // 12. So, feeling better?
  back() {
    const w = kitchen({ night: false }), { s, cam } = w, f = fridge(s, .5, -.55, -.32, 0), h = hero(s, -.52, .35, -.1);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 4); const pk = seg(t, .35, .7), tk = seg(t, dur * .38, dur * .42) * (1 - seg(t, dur - .75, dur - .6)), fr = seg(t, dur * .6, dur * .68);
      f.rotation.y = lerp(-.32, -.42, pk); f.body.rotation.z = .07 * pk; f.setFace({ smile: .9, brow: .5 * pk, tilt: .2, open: lerp(.07, 1.1, pk), mouth: tk * (.15 + .4 * Math.abs(Math.sin(t * 10))), lookX: -.9, blush: .5 }, t + 1); f.dr.rotation.y = .12 * tk * Math.abs(Math.sin(t * 10));
      h.setPose(add(pose.idle(t), { hy: .1 * fr, zL: .15 + .6 * fr, zR: .15 + .6 * fr, eL: 1.3 * fr, eR: 1.3 * fr, y: .03 * fr })); h.stone(mixMood({ smile: .8, brow: .2, blush: .4 }, { ...mood.shock, mouth: .75, lookX: .95 }, fr), t + 1, { lid: lerp(.12, 0, fr), red: 0 });
      shot(cam, t, [V(-.1, 1.75, 5.1), V(.02, 1.25, 0)], [V(-.2, 1.7, 4.6), V(-.03, 1.38, 0)], seg(t, .2, dur * .7), { hand: .008, roll: .05 * fr });
      return { ...DAY, ca: lerp(.008, .04, fr), focus: 3.9, blur: .15, capY: .8 }; } };
  },
  // 13. Who talked to you last night?
  ask() {
    const w = kitchen(), { s, cam } = w, f = fridge(s, .35, -.7, -.12, .0), cat = new Cat(); cat.position.set(-.62, 0, .35); cat.rotation.y = .18; s.add(cat); const g = E.tumbler(.26, .56, .84); g.position.set(-.0, 0, .95); s.add(g); const n = swimmer(s, g, .42);
    return { scene: s, cam, draw(t, dur) { w.tick(t + 20); n.tick(t + 1, 1); cat.wag(t); const bl = t > dur - 1.1 && t < dur - .4;
      f.door(.16 + .1 * Math.abs(Math.sin(t * 5))); f.setFace({ smile: .9, brow: .4, open: 1.1, blush: .8, mouth: .35 * Math.abs(Math.sin(t * 9)) * (1 - seg(t, dur - 1.5, dur - 1.3)) }, t + 1); cat.arms[0].rotation.set(-.3, 0, .1); cat.arms[1].rotation.set(-.3, 0, -.1); cat.head.rotation.z = .12 * Math.sin(t * 1.6); cat.setFace({ smile: .25, open: .85, brow: .2, tilt: -.15 }, t + 1);
      if (bl) { const e = f.face.eyes[0]; e.g.visible = false; e.arc.visible = true; }
      shot(cam, t, [V(.25, 1.75, 5.6), V(-.02, 1.12, 0)], [V(-.05, 1.6, 4.9), V(-.02, 1.12, 0)], t / dur, { hand: .01, roll: sway(t, .6) });
      return { ...HIGH, ...drift(t, .6), focus: 4.8, blur: .12, capY: .82 }; } };
  },
};

// the neighbour on a swimming ring in a glass
function swimmer(s, g, k = 1) {
  const a = new THREE.Group(); a.scale.setScalar(k); a.position.copy(g.position).add(V(0, g.top, 0)); s.add(a);
  const p = new Person({ ...HIM, glasses: 1 }); a.add(p); const rg = E.mesh(new THREE.TorusGeometry(.225, .085, 8, 16), '#ffd23f', 0, .03, 0, a); rg.rotation.x = Math.PI / 2; for (let i = 0; i < 6; i++) { const q = i / 6 * 6.283, b = E.ico(.05, 1, '#ff5d73', Math.cos(q) * .24, .085, Math.sin(q) * .24, a); b.scale.y = .5; }
  const u = new THREE.Group(); E.cyl(.012, .012, .3, 5, '#fff1dc', 0, .0, 0, u); const c = E.mesh(new THREE.ConeGeometry(.12, .08, 8), '#ff5d73', 0, .16, 0, u); void c; E.cyl(.055, .035, .1, 8, '#ff9a3c', 0, -.1, 0, u); p.fL.add(u); u.position.set(0, -p.fL.userData.L - .1, .08); u.rotation.x = 1.9; u.scale.setScalar(1.3);
  a.tick = (t, talk = 0) => { a.position.y = g.position.y + g.top + Math.sin(t * 2.4) * .02 * k; a.rotation.set(Math.sin(t * 1.9) * .05, Math.sin(t * .8) * .25, Math.sin(t * 1.6) * .06); p.position.y = -.2; p.setPose({ lean: -.12, aL: .8, eL: 1.1, zL: .45, zR: 1.55 + Math.sin(t * 8) * .12, wR: .7 + Math.sin(t * 8) * .35, eR: 0, lL: 1.0, lR: 1.0, kL: .4, kR: .4, hx: .02 }); p.setFace({ smile: 1, brow: .5, blush: .7, open: 1.05, mouth: talk ? .15 + .5 * Math.abs(Math.sin(t * 10)) : .4 }, t + 1); };
  return a;
}
// the sofa with the accountant cat
function lounge({ x = 0, z = 0 } = {}) {
  const w = kitchen(), { s, cam } = w, f = new Sofa({ col: '#2f9a8a' }); f.head.visible = false; f.position.set(x, 0, z); s.add(f); const cat = new Cat(); cat.position.set(x, .84, z + .12); s.add(cat);
  const t0 = E.box(.62, .035, .34, '#c98d5a', x, 1.02, z + .55, s); void t0; for (const k of [-.26, .26]) E.box(.04, .2, .3, '#a8623c', x + k, .92, z + .55, s);
  const c = new THREE.Group(); c.position.set(x - .14, 1.05, z + .55); c.rotation.x = .25; s.add(c); E.box(.2, .03, .24, '#2b2540', 0, .02, 0, c); E.box(.16, .01, .05, E.glow('#9dffb0', 1.3), 0, .04, -.08, c); for (let i = 0; i < 9; i++) E.box(.035, .015, .03, i === 8 ? '#ff5d73' : '#e8e4f0', (i % 3 - 1) * .055, .042, -.02 + Math.floor(i / 3) * .045, c);
  const pp = []; for (let i = 0; i < 4; i++) { const q = E.box(.17, .012, .23, '#fffaf0', x + .15 + i * .012, 1.045 + i * .014, z + .55, s); q.rotation.y = i * .13 - .2; } for (let i = 0; i < 3; i++) { const q = E.box(.2, .27, .008, '#fffaf0', x + [-.8, .72, -.62][i], 1.9 + i * .25, z - .2, s); E.box(.13, .02, .01, '#ff5d73', 0, .07, .004, q); E.box(.13, .015, .01, '#8a86a8', 0, .02, .004, q); E.box(.1, .015, .01, '#8a86a8', -.015, -.03, .004, q); pp.push(q); }
  E.rimLight(s, V(.6, .5, 4), '#ffe4d0', .5);
  return { s, cam, cat, tick(t) { w.tick(t + 7); cat.wag(t); pp.forEach((q, i) => { q.position.y = 1.95 + i * .22 + Math.sin(t * 1.6 + i * 2) * .08; q.rotation.set(Math.sin(t + i) * .3, Math.sin(t * .8 + i * 2) * .5, Math.sin(t * 1.2 + i) * .3); }); } };
}
