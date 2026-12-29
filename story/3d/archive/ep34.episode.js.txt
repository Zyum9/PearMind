// Episode 34: a tiny grandpa fishes off your nose into your coffee mug. He hooks a shark, because you have not washed the mug since summer.
import * as E from './engine.js';
const { THREE, V, C, Person, Pear, pose, mood, mix, mixMood, seg, ease, lerp, clamp, back, rng, shot } = E;

const HERO = { top: '#ff7a59', pants: '#3a3560', hair: '#2b2440', skin: '#f5bd97', shoes: '#f4ede0', size: 1, seed: 41, scarf: '#ffe066' };
const GRANDPA = { top: '#7d9a4a', pants: '#5a4632', hair: '#f2f0ea', skin: '#e89a74', shoes: '#3a2a20', style: 'grey', size: .2, seed: 77, scarf: '#d8a84a' };
const mouth = (a, base = .06) => base + .94 * a;
const bang = (t, a, k = 17) => t > a ? Math.exp(-(t - a) * 5) * Math.sin((t - a) * k) : 0;
const UP = V(0, 1, 0);
// a thin stick (rod or fishing line) stretched between two points
const stick = (s, r, col) => { const m = E.cyl(r, r, 1, 5, col, 0, 0, 0, s); m.castShadow = false; m.span = (a, b) => { const d = b.clone().sub(a), L = d.length() || .001; m.position.copy(a).addScaledVector(d, .5); m.scale.set(1, L, 1); m.quaternion.setFromUnitVectors(UP, d.divideScalar(L)); }; return m; };
const world = (o, x, y, z) => { o.updateWorldMatrix(true, false); return o.localToWorld(V(x, y, z)); };

const hero = (s, x = 0, z = 0, ry = 0) => { const p = E.redEyes(new Person(HERO)).at(x, z, ry); s.add(p); return p; };
function grandpa(s) {
  const p = new Person(GRANDPA), w = E.glow('#e9e4da', .9);
  // beard, moustache and a bucket hat
  [[0, -.24, .27, .13], [-.11, -.2, .26, .095], [.11, -.2, .26, .095], [0, -.34, .22, .09]].forEach(([x, y, z, r]) => E.ico(r, 0, '#e6e1d6', x, y, z, p.skull));
  E.cyl(.27, .33, .2, 10, '#d8b04a', 0, .33, -.02, p.skull); E.cyl(.47, .49, .035, 14, '#d8b04a', 0, .235, -.02, p.skull); E.cyl(.318, .318, .05, 10, '#7a4a2e', 0, .27, -.02, p.skull);
  p.traverse(o => { o.castShadow = false; }); s.add(p); void w;
  const rod = stick(s, .006, '#6b3f22'), line = stick(s, .0022, E.glow('#ffffff', 1.1));
  p.rod = rod; p.line = line;
  p.fish = (tip, end) => { const h = world(p.fR, 0, -p.fR.userData.L - .045, .02); rod.span(h, tip); line.span(tip, end); };
  return p;
}
// sit the grandpa on the hero's nose
const onNose = (g, h, dy = 0) => { const n = world(h.skull, 0, -.055, .37); g.position.set(n.x, n.y + .03 + dy, n.z + .035); };
const SIT = t => ({ ...pose.sit(t), lean: .12, hx: .02, aR: 1.25, eR: .5, zR: .2, wR: 0, aL: .9, eL: 1.2, zL: -.05 });
const talkG = (g, t, a, m = {}) => g.setFace({ smile: -.4, tilt: -.6, open: 1.15, ...m, mouth: mouth(a) }, t);

function shark(s) {
  const g = new THREE.Group(), sk = '#5f86b8', dk = '#46668f';
  const body = E.ico(1, 2, sk, 0, 0, 0, g); body.scale.set(.52, .235, .2);
  const belly = E.ico(1, 2, '#f4f1ea', .05, -.065, 0, g); belly.scale.set(.46, .19, .207);
  const fin = (x, y, z, r, h, rx, rz, col = dk) => { const c = E.mesh(new THREE.ConeGeometry(r, h, 4), col, x, y, z, g); c.rotation.set(rx, 0, rz); c.scale.z = .3; return c; };
  fin(-.06, .3, 0, .13, .3, 0, .45); fin(.05, -.13, .2, .1, .3, 1.9, -.7); fin(.05, -.13, -.2, .1, .3, -1.9, -.7);
  const tail = new THREE.Group(); tail.position.x = -.47; g.add(tail);
  const st = E.cyl(.03, .1, .24, 6, sk, -.08, 0, 0, tail); st.rotation.z = Math.PI / 2;
  for (const k of [1, -1]) { const c = E.mesh(new THREE.ConeGeometry(.09, .32, 4), dk, -.24, k * .13, 0, tail); c.rotation.z = k > 0 ? .7 : Math.PI - .7; c.scale.z = .3; }
  const eyes = [-1, 1].map(k => { const e = new THREE.Group(); e.position.set(.29, .085, k * .17); e.rotation.y = k * .25; g.add(e); E.ico(.075, 2, E.glow('#ffffff', .95), 0, 0, 0, e); const p = E.ico(.034, 1, '#140a14', .02, -.005, k * .062, e); const b = E.box(.17, .033, .05, '#24344e', .005, .09, k * .045, e); b.rotation.z = -.45; return { e, p, b }; });
  // the mouth: a dark gape with two rows of teeth
  const jaw = new THREE.Group(); jaw.position.set(.28, -.09, 0); g.add(jaw);
  const gape = E.ico(1, 1, '#4a1420', .08, 0, 0, jaw); gape.scale.set(.19, .055, .165);
  for (let i = 0; i < 7; i++) for (const k of [-1, 1]) { const x = -.03 + i * .038, z = k * (.165 - (i / 7) ** 2 * .09); const up = E.mesh(new THREE.ConeGeometry(.018, .06, 4), '#ffffff', x, .035, z, jaw); up.rotation.x = Math.PI; E.mesh(new THREE.ConeGeometry(.016, .05, 4), '#ffffff', x + .018, -.035, z, jaw); }
  g.traverse(o => { o.castShadow = false; }); s.add(g);
  g.swim = (t, k = 1, open = .6) => { tail.rotation.y = Math.sin(t * 17) * .6 * k; jaw.scale.y = .5 + open * 1.5; eyes.forEach(q => q.e.scale.setScalar(1 + Math.sin(t * 9) * .04)); return g; };
  g.nose = () => world(g, .5, -.08, 0);
  g.tailEnd = () => world(g, -.66, 0, 0);
  return g.swim(0);
}
// water drops thrown out of a point, deterministic
function splash(s, n = 46, col = '#8a5a34') {
  const o = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(.022, 0), E.glow(col, 1.15), n), r = rng(19), d = [...Array(n)].map(() => [r() * 6.3, .2 + r() * .8, r(), r()]), M = new THREE.Matrix4(); o.frustumCulled = false; s.add(o);
  o.at = (p, u, k = 1) => { d.forEach(([a, v, w, e], i) => { const q = u - w * .12, sz = q > 0 && q < .9 ? (.6 + e) * (1 - q / .9) : 0; M.makeScale(sz, sz * 1.5, sz).setPosition(p.x + Math.cos(a) * v * q * .9 * k, p.y + (1.5 + e) * v * q * k - 2.4 * q * q * k, p.z + Math.sin(a) * v * q * .5 * k); o.setMatrixAt(i, M); }); o.instanceMatrix.needsUpdate = true; };
  o.at(V(0, 0, 0), 0); return o;
}
const cup = (s, col = '#fff1dc', dirty = false) => { const m = E.mug(col); m.scale.setScalar(1.45); s.add(m); if (dirty) { const r = rng(5); for (let i = 0; i < 44; i++) { const a = i * 2.39996, y = i < 30 ? -.07 + r() * .08 : .02 + r() * .06; const q = E.ico(.006 + r() * .012, 0, i % 3 ? '#5d8a3c' : '#9bb04a', Math.sin(a) * (.078 + y * .06), y, Math.cos(a) * (.078 + y * .06), m); q.scale.y = .6; } for (let i = 0; i < 9; i++) { const a = i * .7; E.ico(.016 + r() * .012, 0, '#8fae44', Math.sin(a) * .07, .082, Math.cos(a) * .07, m); } } m.traverse(o => { o.castShadow = false; }); return m; };
// both arms forward, holding something at the chest
const HOLD = t => ({ ...pose.idle(t), aL: .72, aR: .72, zL: -.04, zR: -.04, eL: 1.05, eR: 1.05, wL: -.2, wR: -.2 });

// ---------- the room: teal wall, a big sunset over a lake in the window, a warm lamp ----------
function room() {
  const s = new THREE.Scene(), cam = E.camera(37), g = new THREE.Group(), r = rng(34); s.background = C('#173f52');
  E.box(8, 5, .14, '#22687a', 0, 2.5, -1.7, g); for (let i = 0; i < 17; i++) E.box(.05, 5, .02, '#2b7a8a', -3.8 + i * .48, 2.5, -1.62, g);
  for (let i = 0; i < 16; i++) E.box(.5, .1, 6, C('#8a5240').multiplyScalar(.85 + r() * .28), -4 + i * .53, -.05, .8, g);
  // window with the sunset
  E.box(1.42, 1.36, .08, '#fbe7cc', -.55, 2.15, -1.6, g);
  ['#7a5ab8', '#d8628c', '#ff8a5a', '#ffc066'].forEach((c, i) => E.box(1.28, .23, .03, E.glow(c, .9), -.55, 2.66 - i * .23, -1.55, g));
  E.box(1.28, .3, .03, E.glow('#2f6f9a', .85), -.55, 1.66, -1.55, g); E.cyl(.17, .17, .02, 18, E.glow('#ffe9a0', 1.5), -.75, 1.9, -1.52, g).rotation.x = Math.PI / 2;
  for (let i = 0; i < 6; i++) E.box(.24 - i * .025, .016, .01, E.glow('#ffd27a', 1.1), -.75 + (r() - .5) * .08, 1.78 - i * .04, -1.5, g);
  E.box(.045, 1.24, .04, '#fbe7cc', -.55, 2.15, -1.5, g); E.box(1.28, .045, .04, '#fbe7cc', -.55, 2.15, -1.5, g);
  // shelf with jars, a float and a tin fish
  E.box(1.0, .06, .26, '#8a5240', .95, 2.22, -1.5, g); [['#ffd23f', .12], ['#ff6f6a', .09], ['#7ee0c0', .11]].forEach(([c, rr], i) => { E.cyl(rr, rr, .26, 9, c, .62 + i * .27, 2.38, -1.5, g); E.cyl(rr * .7, rr * .7, .05, 9, '#fff1dc', .62 + i * .27, 2.53, -1.5, g); });
  E.ico(.09, 1, '#ff5a4a', 1.0, 2.82, -1.55, g); E.ico(.089, 1, '#fff1dc', 1.0, 2.76, -1.55, g);
  // floor lamp
  E.cyl(.02, .02, 1.7, 5, '#2c2f45', 1.22, .85, -1.1, g); E.cyl(.14, .25, .28, 10, E.glow('#ffd08a', 1.15), 1.22, 1.78, -1.1, g);
  s.add(E.bake(g, .04));
  const mo = E.motes(45, [3, 2.8, 1.8], { col: '#ffd8a0', k: 2, size: .012, rise: .07 }); s.add(mo);
  E.sunLight(s, V(-.55, .6, .75), '#ffd9b0', 1.55, { target: V(0, 1.2, 0), area: 4 }); E.ambient(s, '#ffe8dc', '#2f5a78', 1.15); E.rimLight(s, V(.3, .4, 4), '#fff0e6', 1.0); E.rimLight(s, V(2, 1.2, -.5), '#ff9a6a', 1.5); E.rimLight(s, V(-2, 1.5, -.6), '#7ab8ff', .9);
  const lamp = new THREE.PointLight('#ffc070', 2.5, 4, 1.5); lamp.position.set(1.0, 1.75, -.7); s.add(lamp);
  return { s, cam, tick(t) { mo.tick(t); } };
}
const LOOK = { fog: '#1f5566', fogSun: '#ffb880', fogD: .003, fogH: 0, sun: V(-.55, .6, .7), bloom: .2, bloomTh: 1.12, ex: 1.07, sat: 1.16, lift: '#061420', vig: .34, capY: .775 };
function desk(s) { const g = new THREE.Group(); E.box(3.2, .09, .95, '#b8744c', 0, .755, .42, g); E.box(3.2, .24, .05, '#94583a', 0, .6, .87, g); s.add(E.bake(g, .04)); }
// a monitor with a report on it: fill(k) types the lines, the little cursor follows
function screen(s, x, y, z, ry, sc = .55) {
  const m = E.monitor(1.5, 1.0, '#eef4ff'); m.position.set(x, y, z); m.rotation.y = ry; m.scale.setScalar(sc); s.add(m);
  const head = E.sign('ОТЧЁТ', { w: .8, h: .22, bg: '#eef4ff', ink: '#d8343f', size: .8 }); head.position.set(0, .32, .075); m.add(head);
  const lines = [0, 1, 2, 3].map(i => E.box(1, .085, .01, E.glow(i === 3 ? '#38b86a' : '#40508a', .9), 0, .09 - i * .15, .075, m));
  const cur = E.mesh(new THREE.ConeGeometry(.06, .17, 3), E.glow('#ff4f7a', 1.2), 0, 0, .12, m); cur.rotation.z = .65;
  m.traverse(o => { o.castShadow = false; });
  m.fill = k => { let cx = -.6, cy = .09; lines.forEach((l, i) => { const u = clamp(k * 4 - i), w = 1.2 * (i === 2 ? .8 : 1) * u; l.visible = u > .01; l.scale.x = Math.max(.001, w); l.position.x = -.6 + w / 2; if (u > 0) { cx = -.6 + w; cy = .09 - i * .15; } }); cur.position.set(cx + .06, cy - .06, .12); };
  m.fill(0); return m;
}

export const scenes = {
  // 1. A grandpa is fishing off your nose
  nose() {
    const w = room(), { s, cam } = w, h = hero(s, 0, -.1, 0), g = grandpa(s), m = cup(s); m.position.set(.13, .9, .56);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); const jerk = Math.max(0, bang(t, .55, 14));
      h.setPose({ ...HOLD(t), hx: .03, hz: 0 }); m.position.y = .9 + jerk * .01;
      h.stone({ smile: -.2, mouth: .25 + .2 * seg(t, .1, .4), brow: .7, open: 1.3, lookY: -1, lookX: 0 }, t + 1.3, { lid: .02, red: 0, pupil: .6 });
      onNose(g, h); g.setPose({ ...SIT(t), aR: 1.25 + jerk * .9, lean: .12 - jerk * .3 }); g.setFace({ smile: .7, mouth: .05, squint: jerk > .1 ? 1 : 0, open: 1 }, t);
      g.fish(V(.2, 1.36 + jerk * .14, .72), V(.17, .99, .57));
      shot(cam, t, [V(.1, 1.39, 2.55), V(0, 1.35, .1)], [V(0, 1.37, 2.2), V(.01, 1.33, .15)], t / dur, { hand: .012, roll: bang(t, .55, 20) * .03 });
      return { ...LOOK, focus: cam.position.z - .42, blur: .18, capY: .12 }; } };
  },
  // 2. Stop yelling, I have a bite
  quiet() {
    const w = room(), { s, cam } = w, h = hero(s, 0, -.1, 0), g = grandpa(s), m = cup(s); m.position.set(.17, .9, .56);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 2); const a = line.talk(t);
      h.setPose({ ...HOLD(t), hx: .03 }); h.stone({ smile: -.3, mouth: .06, brow: .8, open: 1.3, lookY: -1 }, t + 2.2, { lid: .03, red: 0, pupil: .55 });
      onNose(g, h); g.setPose({ ...SIT(t), hy: Math.sin(t * 5) * .12, lean: .05, aL: 1.3 + Math.sin(t * 16) * .35 * a, eL: 1.3, zL: .35 }); talkG(g, t, a);
      const tug = Math.abs(Math.sin(t * 13)) * seg(t, dur * .45, dur * .6); g.fish(V(.19, 1.34 - tug * .08, .74), V(.17, .99, .57));
      shot(cam, t, [V(-.1, 1.38, 1.85), V(.02, 1.36, .3)], [V(.03, 1.36, 1.55), V(.02, 1.35, .3)], t / dur, { hand: .008, roll: a * .025 });
      return { ...LOOK, focus: cam.position.z - .42, blur: .35, capY: .8 }; } };
  },
  // 3. A shark flies out of your coffee
  shark() {
    const w = room(), { s, cam } = w, h = hero(s, -.14, -.25, .15), g = grandpa(s), m = cup(s), sh = shark(s), sp = splash(s, 70); m.position.set(.08, .92, .42);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 4); const a = line.talk(t), out = .65, u = clamp((t - out) / .6), k = back(u), up = seg(t, out, out + .2);
      sh.visible = t >= out; const sz = lerp(.12, 1.0, ease(u)); sh.scale.setScalar(sz); sh.position.set(lerp(.08, .26, ease(u)), lerp(.95, 2.12, k) + Math.sin(t * 7) * .025 * u, .45); sh.rotation.set(0, -.55, lerp(1.5, .5, ease(u)) + Math.sin(t * 9) * .08); sh.swim(t, 1, .8);
      sp.at(V(.08, 1.0, .46), t - out, 1.1);
      h.setPose({ ...HOLD(t), lean: lerp(.05, -.14, up), hx: -.22 * up, hy: .25 * up, aL: .72 + .5 * up, zL: .9 * up });
      h.stone(mixMood({ smile: -.2, mouth: .1, lookY: -1 }, { ...mood.shock, mouth: .95, lookX: .9, lookY: .8 }, up), t + 1, { lid: .02, red: 0, pupil: lerp(.9, .45, up) });
      onNose(g, h); g.setPose({ ...SIT(t), lean: lerp(.1, -.55, up), aR: 1.25 + .9 * up, aL: 1.6 * up }); g.setFace({ ...mood.shock, mouth: .2 + .8 * up }, t);
      g.fish(V(.12, 1.44 + .2 * up, .66), sh.visible ? sh.nose() : V(.08, 1.0, .45));
      shot(cam, t, [V(.1, 1.45, 3.6), V(.02, 1.3, .1)], [V(.04, 1.8, 4.8), V(.04, 1.68, 0)], seg(t, out - .2, out + .5), { hand: .02, roll: bang(t, out, 20) * .07 });
      return { ...LOOK, focus: cam.position.z - .35, blur: .1, capY: .8 }; } };
  },
  // 4. And your report is due
  due() {
    const w = room(), { s, cam } = w; desk(s); const h = hero(s, -.32, -.35, .25), g = grandpa(s), sh = shark(s), sc = screen(s, .42, 1.22, .28, -.35, .41), m = cup(s); m.position.set(-.34, .91, .66);
    const clock = new THREE.Group(); clock.position.set(.45, 2.02, -1.0); s.add(clock); E.cyl(.25, .25, .05, 24, '#ff6f6a', 0, 0, 0, clock).rotation.x = Math.PI / 2; E.cyl(.21, .21, .05, 24, '#fff8ea', 0, 0, .02, clock).rotation.x = Math.PI / 2; const mh = new THREE.Group(); mh.position.z = .07; clock.add(mh); E.box(.022, .17, .012, '#2a1620', 0, .075, 0, mh); E.box(.13, .03, .012, '#2a1620', -.055, 0, 0, mh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 7); const a = line.talk(t), pz = line.word('пизд') || dur * .65, pn = seg(t, pz - .1, pz + .1);
      clock.scale.setScalar(1 + Math.abs(Math.sin(t * 17)) * .08); clock.rotation.z = Math.sin(t * 23) * .08; mh.rotation.z = -t * 2.5;
      h.setPose({ ...pose.idle(t), lean: .08, hx: .04, hy: lerp(.35, -.05, pn), aL: 1.0, aR: 1.0, zL: .3 + 1.2 * pn, zR: .3 + 1.2 * pn, eL: 1.7 + .5 * pn, eR: 1.7 + .5 * pn, hz: Math.sin(t * 21) * .04 * pn });
      h.position.y = .1; h.stone(mixMood({ smile: -.3, mouth: .1, lookX: .9 }, { ...mood.scared, mouth: .85 }, pn), t + 2, { lid: .03, red: 0, pupil: lerp(1, .5, pn) });
      onNose(g, h); g.setPose({ ...SIT(t), lean: -.2 + Math.sin(t * 11) * .15, aR: 1.8 }); g.setFace({ ...mood.angry, mouth: .3 }, t + 1);
      sh.scale.setScalar(.5); sh.position.set(.3 + Math.sin(t * 6) * .06, 2.02 + Math.abs(Math.sin(t * 8)) * .1, -.05); sh.rotation.set(0, -.5, .4 + Math.sin(t * 13) * .3); sh.swim(t, 1.2, .7); sh.visible = true; clock.position.x = -.5;
      g.fish(V(.12, 1.72, .35), sh.nose()); sc.fill(0);
      shot(cam, t, [V(.1, 1.7, 4.2), V(.02, 1.48, 0)], [V(-.05, 1.65, 3.8), V(0, 1.46, 0)], t / dur, { hand: .025 });
      return { ...LOOK, focus: cam.position.z - .2, blur: .1 }; } };
  },
  // 5. PearMind, do the report for me!
  call() {
    const w = room(), { s, cam } = w; desk(s); const h = hero(s, -.28, -.3, .2), g = grandpa(s), sh = shark(s), sc = screen(s, .43, 1.21, .22, -.4, .4), p = new Pear({ size: .42, eyes: 1.12 }); p.position.set(-.3, .8, .74); p.rotation.y = .3; s.add(p); const sp = splash(s, 40, '#9fe0ff');
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 9); const a = line.talk(t), pull = Math.sin(t * 11);
      h.setPose({ ...pose.idle(t), lean: -.1 + pull * .07, hx: .12, hy: -.2, aL: 1.6 + pull * .2, aR: 1.5 + pull * .2, zL: .15, zR: .15, eL: .5, eR: .5 });
      h.position.y = .1; h.stone({ smile: -.5, mouth: mouth(a, .12), open: 1.3, lookY: -.7, lookX: -.5 }, t + 1.5, { lid: .04, red: 0, pupil: .55 });
      onNose(g, h); g.setPose({ ...SIT(t), lean: -.4 + pull * .2, aR: 2.0, aL: 1.7 }); g.setFace({ ...mood.angry, squint: 1, mouth: .4 }, t);
      sh.scale.setScalar(.75); sh.position.set(.24 + pull * .08, 2.12 + Math.abs(Math.cos(t * 9)) * .1, -.1); sh.rotation.set(0, -.75, .25 + pull * .35); sh.swim(t, 1.3, .9);
      g.fish(V(.1, 1.8, .3), sh.nose()); sp.at(V(.3, 1.7, 0), (t * 1.1) % .9, .7); sc.fill(0);
      p.stone({ smile: .3, mouth: .05, brow: .6, lookX: .2, lookY: .8 }, t + 1, { lid: .06, red: 0, pupil: 1 }); p.hop(t, .12, 4);
      shot(cam, t, [V(.12, 1.72, 4.45), V(0, 1.42, 0)], [V(-.08, 1.6, 3.85), V(-.03, 1.38, .1)], t / dur, { hand: .03, roll: pull * .012 });
      return { ...LOOK, focus: cam.position.z - .4, blur: .15 }; } };
  },
  // 6. I will do it. You hold the shark
  promo() {
    const w = room(), { s, cam } = w; desk(s); const h = hero(s, -.46, -.45, .5), g = grandpa(s), sh = shark(s), sc = screen(s, .42, 1.29, .25, -.3, .47), p = new Pear({ size: .46, eyes: 1.12 }); p.position.set(-.3, .8, .76); p.rotation.y = .3; s.add(p);
    const kb = new THREE.Group(); kb.position.set(.14, .81, .7); s.add(kb); E.box(.46, .035, .17, '#2c2f45', 0, 0, 0, kb); const keys = [...Array(18)].map((_, i) => E.box(.052, .022, .036, '#e4ebf2', -.185 + (i % 6) * .073, .03, -.048 + Math.floor(i / 6) * .048, kb));
    const mouse = E.ico(.055, 1, '#fff1dc', .5, .83, .7, s); mouse.scale.set(.75, .45, 1.1);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 11); const a = line.talk(t), hold = line.word('а') || dur * .42, hd = seg(t, hold - .1, hold + .15), pull = Math.sin(t * 10);
      sc.fill(seg(t, .25, dur - .2)); keys.forEach((k, i) => { k.position.y = .03 - (Math.sin(t * 31 + i * 7) > .8 ? .014 : 0); });
      mouse.position.set(.47 + Math.sin(t * 7) * .06, .83, .7 + Math.cos(t * 9) * .04);
      p.hop(t, .3 + .3 * a, 7.4); p.rotation.y = lerp(.55, .05, seg(t, hold - .2, hold + .1)); p.stone({ smile: .95, mouth: mouth(a), brow: .4, blush: .5 }, t + 1.2, { lid: [.02, .14], red: 0, pupil: [.85, .95] });
      h.setPose({ ...pose.idle(t), lean: -.08 + pull * .06, aL: 1.7 + pull * .2, aR: 1.6 + pull * .2, eL: .5, eR: .5, zL: .25, zR: .25 }); h.position.y = .14; h.stone({ ...mood.shock, mouth: .25 + .3 * hd, lookX: hd ? 0 : .7, lookY: -.3 }, t + 2, { lid: .05, red: 0, pupil: .55 });
      onNose(g, h); g.setPose({ ...SIT(t), lean: -.3 + pull * .2, aR: 2.0 }); g.setFace({ ...mood.angry, mouth: .2 }, t);
      sh.scale.setScalar(.7); sh.position.set(.2 + pull * .07, 2.2 + Math.abs(pull) * .06, -.45); sh.rotation.set(0, -.6, .3 + pull * .3); sh.swim(t, 1.2, .7); g.fish(V(-.15, 1.85, 0), sh.nose());
      shot(cam, t, [V(-.05, 1.72, 4.9), V(0, 1.44, 0)], [V(.08, 1.68, 4.4), V(.02, 1.42, .1)], t / dur, { hand: .012 });
      return { ...LOOK, focus: cam.position.z - .45, blur: .1, ad: seg(t, .08, .4), capY: .775 }; } };
  },
  // 7. You and grandpa pull it by the tail
  tail() {
    const w = room(), { s, cam } = w, h = hero(s, -.4, -.2, 1.0), g = grandpa(s), sh = shark(s), sp = splash(s, 60, '#9fe0ff');
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 13); const pull = Math.sin(t * 9), yank = bang(t, 1.0, 12);
      h.setPose({ ...pose.idle(t), lean: -.22 + pull * .09 - yank * .2, hx: -.05, hy: -.75, aL: 1.45, aR: 1.3, zL: -.05, zR: .05, eL: .3, eR: .35, lL: .45, kL: .35, lR: -.35 });
      h.stone({ smile: -.2, mouth: .45 + .25 * Math.abs(pull), open: .9, brow: .2, tilt: -.5 }, t + 1, { lid: .28, red: 0, pupil: .8 });
      onNose(g, h); g.rotation.y = .55; g.setPose({ ...SIT(t), lean: -.45 - pull * .15, aR: 2.1, aL: 1.9 }); g.setFace({ ...mood.angry, squint: 1, mouth: .55 }, t);
      sh.scale.setScalar(.82); sh.rotation.set(Math.sin(t * 15) * .12, -.35, -.12 + pull * .14); sh.position.set(.24 + pull * .06 - yank * .1, 1.2 + Math.abs(pull) * .05, .2);
      // hands on the tail
      const tl = world(sh, -.62, 0, 0), hand = world(h.fR, 0, -h.fR.userData.L - .045, 0); sh.position.add(hand.sub(tl).multiplyScalar(.75)); sh.swim(t, .7, 1);
      g.fish(V(.3, 1.85, .4), sh.nose()); sp.at(V(.3, 1.1, .3), (t + .4) % .9, .9);
      shot(cam, t, [V(.15, 1.55, 4.7), V(.05, 1.27, 0)], [V(-.08, 1.5, 4.1), V(.03, 1.27, 0)], t / dur, { hand: .03, roll: yank * .05 });
      return { ...LOOK, focus: cam.position.z - .2, blur: .1, capY: .775 }; } };
  },
  // 8. Not washed since summer? There you go, it grew
  why() {
    const w = room(), { s, cam } = w, h = hero(s, -.02, -.1, 0), g = grandpa(s), m = cup(s, '#f4f0e6', true), sh = shark(s);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 15); const a = line.talk(t), gr = line.word('вот') || dur * .6, u = back(seg(t, gr, gr + .3));
      m.scale.setScalar(1.45); m.position.set(.2, .95, .56);
      h.setPose({ ...HOLD(t), hx: .05, hz: Math.sin(t * 2) * .03 }); h.stone({ smile: -.6, mouth: .08, brow: .4, tilt: .7, lookY: -.6, lookX: .5 }, t + 2, { lid: .3, red: 0, pupil: 1 });
      onNose(g, h); g.setPose({ ...SIT(t), lean: .1, hy: .1, aL: 1.0 + .5 * a + Math.sin(t * 8) * .15, zL: -.45, eL: .4, aR: .6 }); talkG(g, t, a); g.line.visible = false;
      g.fish(V(-.2, 1.45, .6), V(-.2, 1.45, .6));
      sh.visible = t > gr; sh.scale.setScalar(Math.max(.01, .34 * u)); sh.position.set(.21, 1.09 + .07 * u + Math.sin(t * 9) * .012, .6); sh.rotation.set(0, -1.05, 1.0); sh.swim(t, 1, .6);
      shot(cam, t, [V(.14, 1.4, 2.75), V(.02, 1.28, .2)], [V(0, 1.38, 2.3), V(.02, 1.26, .25)], t / dur, { hand: .012 });
      return { ...LOOK, focus: cam.position.z - .42, blur: .2, capY: .16 }; } };
  },
  // 9. You wash it. Grandpa howls
  wash() {
    const w = room(), { s, cam } = w, h = hero(s, -.02, -.2, 0), g = grandpa(s), m = cup(s), sp = splash(s, 60, '#c8f0ff'); m.children[1].visible = false;
    const sink = new THREE.Group(); E.box(1.8, .12, .66, '#ffd9b8', 0, .72, .55, sink); E.box(1.7, .62, .55, '#e8806a', 0, .36, .52, sink); E.cyl(.03, .035, .3, 8, '#e4ebf2', .36, .94, .42, sink); E.box(.3, .045, .05, '#e4ebf2', .23, 1.09, .48, sink); s.add(E.bake(sink, .04));
    const water = stick(s, .016, E.glow('#8fdcff', 1.1)), foam = [...Array(22)].map((_, i) => E.ico(.028 + (i % 3) * .012, 1, E.glow('#f4fbff', .95), 0, 0, 0, s));
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 17); const a = line.talk(t), cut = line.word('всю') || dur * .57, second = t >= cut - .1, sc = Math.sin(t * 15);
      m.position.set(.08 + sc * .025, .98, .58); m.rotation.z = sc * .25; water.span(V(.09, 1.07, .49), V(.09, 1.02, .55));
      foam.forEach((f, i) => { const an = i * 2.4 + t * 3, rr = .08 + (i % 4) * .018; f.position.set(m.position.x + Math.cos(an) * rr, m.position.y + Math.sin(an * 1.3) * .06 + .02, m.position.z + Math.sin(an) * rr * .6 + .05); f.scale.setScalar(second ? .7 : 1); });
      sp.at(V(.08, 1.03, .62), (t * 1.2) % .9, .45);
      h.setPose({ ...HOLD(t), aL: .72 + sc * .08, aR: .72 - sc * .08, hx: .12 });
      h.stone(second ? { ...mood.shock, mouth: .2, lookY: -1 } : { smile: .7, mouth: .2, blush: .6, lookY: -.8, lookX: .2 }, t + 2.4, { lid: second ? .04 : .22, red: 0, pupil: second ? .6 : 1 });
      onNose(g, h); const howl = seg(t, line.word('дед') || .9, (line.word('дед') || .9) + .4); g.line.visible = false;
      g.setPose(second ? { ...SIT(t), hx: -.25, aL: 2.4 + Math.sin(t * 18) * .3, aR: 2.4 - Math.sin(t * 18) * .3, zL: .5, zR: .5, eL: .4, eR: .4 } : { ...SIT(t), lean: .1 + .15 * howl, hx: .2 * howl, aL: 1.9 * howl, eL: 2.2 * howl });
      g.setFace(second ? { ...mood.cry, mouth: mouth(a, .5), tilt: .9, tear: 1 } : { ...mood.sad, mouth: .1 + .6 * howl * Math.abs(Math.sin(t * 9)), tear: howl }, t);
      g.fish(V(second ? -.3 : .2, 1.55, .5), V(second ? -.3 : .2, 1.55, .5)); g.rod.visible = !second;
      if (second) shot(cam, t, [V(-.08, 1.42, 1.75), V(0, 1.38, .25)], [V(.04, 1.4, 1.45), V(0, 1.37, .25)], (t - cut) / (dur - cut), { hand: .02, roll: a * .05 });
      else shot(cam, t, [V(.16, 1.45, 3.2), V(.02, 1.24, .2)], [V(0, 1.4, 2.75), V(.02, 1.2, .25)], t / cut, { hand: .012 });
      return { ...LOOK, focus: cam.position.z - .42, blur: .22, capY: second ? .8 : .16 }; } };
  },
  // 10. A fresh cup, and now you both have a bite
  again() {
    const w = room(), { s, cam } = w, h = hero(s, -.02, -.15, 0), g = grandpa(s), m = cup(s, '#ffd23f'), fish = shark(s), sp = splash(s, 40);
    const rod = stick(s, .012, '#8a5530'), ln = stick(s, .004, E.glow('#ffffff', 1.1));
    const steam = E.motes(24, [.16, .42, .1], { col: '#fff4e0', k: 1.4, size: .016, rise: .4, sway: .06 }); steam.position.set(.1, 1.02, .56); s.add(steam);
    const hearts = [0, 1, 2].map(i => { const q = E.heart('#ff5f8a', .8); s.add(q); return q; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 19); steam.tick(t); const a = line.talk(t), bite = line.word('клю') || dur * .5, j = seg(t, bite, bite + .7), hop = Math.sin(Math.PI * j);
      m.position.set(.1, .92, .56);
      h.setPose({ ...HOLD(t), aL: .72, zL: .02, aR: 1.15, eR: 1.3, zR: .15, hz: Math.sin(t * 3) * .06 });
      h.stone({ smile: 1, mouth: .12 + .4 * hop, blush: 1, open: 1.05, lookY: -.3 }, t + 1, { lid: .14, red: 0, pupil: 1.1 });
      onNose(g, h); g.setPose({ ...SIT(t), aR: 1.25 + hop * .8, lean: .1 - hop * .25 }); g.setFace({ smile: 1, mouth: .15 + .6 * hop, squint: 1, blush: 1 }, t);
      g.fish(V(.16, 1.38 + hop * .12, .74), V(.11, 1.0, .58));
      const hand = world(h.fR, 0, -h.fR.userData.L - .045, 0), tip = V(-.14, 1.3 + hop * .14, .8); rod.span(hand, tip); ln.span(tip, V(.07, 1.0, .58));
      fish.visible = t > bite; fish.scale.setScalar(.24); fish.position.set(.1 + (j - .5) * .42, 1.02 + hop * .24, .72); fish.rotation.set(0, -.3, lerp(1.1, -1.1, j)); fish.swim(t, 1, .4); if (j >= 1) fish.visible = false;
      sp.at(V(.1, 1.02, .6), t - bite, .7);
      hearts.forEach((q, i) => { const u = clamp((t - bite - .25 - i * .2) / 1.2); q.visible = u > 0 && u < 1; q.position.set((i - 1) * .25, 1.72 + u * .3, .3); q.scale.setScalar(.7 * Math.sin(Math.PI * u)); });
      shot(cam, t, [V(.14, 1.45, 3.35), V(0, 1.31, .15)], [V(-.04, 1.42, 2.85), V(0, 1.29, .2)], t / dur, { hand: .012 });
      return { ...LOOK, focus: cam.position.z - .45, blur: .2, capY: .16, ex: 1.1, rays: .1, rayPos: V(-6, 8, -20), rayCol: '#ffd9a0' }; } };
  },
  // 11. And when did you last wash your mug?
  ask() {
    const w = room(), { s, cam } = w; desk(s); const h = hero(s, .08, -.2, 0), g = grandpa(s), m = cup(s, '#ffd23f'), p = new Pear({ size: .46, eyes: 1.12 }); p.position.set(-.42, .8, .62); p.rotation.y = .25; s.add(p);
    const fin = E.mesh(new THREE.ConeGeometry(.045, .12, 4), '#46668f', 0, 0, 0, s); fin.scale.z = .3; fin.castShadow = false;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 22); const a = line.talk(t), sh = seg(t, dur * .45, dur * .55);
      m.position.set(.2, .93, .58);
      h.setPose({ ...HOLD(t), aR: .72, aL: .55 + 1.6 * sh, zL: .4 * sh, eL: .9 - .2 * sh, wL: Math.sin(t * 9) * .3 * sh, hz: Math.sin(t * 3) * .07 });
      h.stone({ smile: 1, mouth: .15 + a * .7, blush: 1, open: 1.05 }, t + 2, { lid: [.1, t > dur - .9 && t < dur - .45 ? .97 : .1], red: 0, pupil: 1.05 });
      onNose(g, h); g.setPose({ ...SIT(t), aL: 2.3 * sh, zL: .5 * sh, wL: Math.sin(t * 10) * .4 }); g.setFace({ smile: 1, mouth: .3, blush: .8 }, t + 1);
      g.fish(V(.25, 1.36, .75), V(.22, 1.02, .6));
      const an = t * 3.2; fin.position.set(.2 + Math.cos(an) * .055, 1.075, .58 + Math.sin(an) * .055); fin.rotation.y = -an + Math.PI / 2;
      p.hop(t, .45 * sh, 5); p.stone({ smile: .95, mouth: .4, brow: .3, blush: .5 }, t + 1.7, { lid: [.04, .12], red: 0, pupil: [.85, .95] });
      shot(cam, t, [V(.12, 2.02, 4.4), V(0, 1.64, 0)], [V(-.04, 1.95, 3.95), V(0, 1.62, 0)], t / dur, { hand: .012 });
      return { ...LOOK, focus: cam.position.z - .3, blur: .12, capY: .3, ad: seg(t, dur * .42, dur * .42 + .35), adText: { y: .135 } }; } };
  },
};
