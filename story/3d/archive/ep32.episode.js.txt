// Episode 32: the olivier you chopped three days early is alive, it shoots peas and it has a date with a herring.
import * as E from './engine.js';
const { THREE, V, C, Person, Pear, Salad, Shuba, pose, mood, mix, mixMood, add, seg, ease, lerp, clamp, back, rng, wob, shot } = E;

const HERO = { top: '#2f9e6a', pants: '#3b3f70', hair: '#d8903a', skin: '#f4bd98', shoes: '#e84a4a', size: 1.08, seed: 83, glasses: true };
const hero = (s, x = 0, z = 0, ry = 0, o = {}) => { const p = E.redEyes(new Person({ ...HERO, ...o })).at(x, z, ry); p.position.y = .14; s.add(p); return p; };
const salad = (s, x, y, z, size, ry = 0) => { const q = new Salad({ size }); q.position.set(x, y, z); q.rotation.y = ry; s.add(q); return q; };
const shuba = (s, x, y, z, size, ry = 0) => { const q = new Shuba({ size }); q.position.set(x, y, z); q.rotation.y = ry; s.add(q); return q; };
const toLocal = (o, w) => { o.updateMatrixWorld(true); return o.body.worldToLocal(w.clone()); };
const headAt = h => { h.updateMatrixWorld(true); return h.skull.getWorldPosition(V(0, 0, 0)); };
const bang = (t, a, k = 17) => t > a ? Math.exp(-(t - a) * 5) * Math.sin((t - a) * k) : 0;
const MAD = { smile: -.7, brow: -.3, tilt: -.7, open: 1.05 };
const TY = .8; // table top
const stars = (s) => { const o = E.splash(22, { col: '#ffe14a', size: .028, radius: .2, up: 1.0, out: 1.1 }); s.add(o); return o; };

// ---------- the festive kitchen: crimson wall, cream tiles, a garland, a blue window, a tree ----------
function kitchen({ night = false, table = true } = {}) {
  const s = new THREE.Scene(), cam = E.camera(37), g = new THREE.Group(), r = rng(32); s.background = C('#2a0f22');
  for (let i = 0; i < 20; i++) E.box(.45, .1, 8, C('#a8663e').multiplyScalar(.85 + r() * .28), -4.3 + i * .45, -.05, .8, g);
  E.box(10, 5, .14, '#8f2f46', 0, 2.5, -1.75, g); for (let i = 0; i < 20; i++) E.box(.05, 5, .02, '#a63c55', -4.5 + i * .47, 2.5, -1.67, g);
  for (let y = 0; y < 3; y++) for (let x = 0; x < 16; x++) E.box(.3, .3, .03, C('#f6dfc0').multiplyScalar(.9 + r() * .14), -2.4 + x * .32, .95 + y * .32, -1.64, g);
  // window with a winter night
  E.box(1.12, 1.2, .06, '#fff1dc', .82, 2.62, -1.66, g); E.box(1.0, 1.08, .04, E.glow(night ? '#0e1a5c' : '#26408c', 1.0), .82, 2.62, -1.62, g); E.box(.05, 1.08, .03, '#fff1dc', .82, 2.62, -1.56, g); E.box(1.0, .05, .03, '#fff1dc', .82, 2.62, -1.56, g); E.box(1.2, .09, .2, '#fff1dc', .82, 1.98, -1.6, g);
  for (let i = 0; i < 16; i++) E.ico(.014, 0, E.glow('#ffffff', 1.4), .38 + r() * .9, 2.14 + r() * .95, -1.585, g);
  for (const k of [-1, 1]) for (let i = 0; i < 2; i++) E.box(.11, 1.4, .07, i ? '#ffb347' : '#ff9a3c', .82 + k * (.62 + i * .1), 2.6, -1.56 + i * .04, g);
  // shelf with jars
  E.box(1.0, .07, .28, '#c98a58', -.85, 2.16, -1.55, g); for (const [x, c] of [[-1.2, '#ffd23f'], [-.92, '#7bd389'], [-.55, '#ff8a5c']]) { E.cyl(.1, .1, .24, 10, c, x, 2.32, -1.55, g); E.cyl(.075, .075, .05, 10, '#8a4a34', x, 2.47, -1.55, g); }
  // the tree
  for (let i = 0; i < 4; i++) E.mesh(E.jitter(new THREE.ConeGeometry(.55 - i * .1, .55, 9), .05, i + 3), C('#1f6a4a').multiplyScalar(.9 + i * .08), -1.5, .65 + i * .34, -1.15, g); E.cyl(.09, .11, .4, 7, '#6b4433', -1.5, .2, -1.15, g);
  if (table) { E.box(2.3, .09, 1.15, '#c2263c', 0, TY - .045, .3, g); E.box(2.34, .2, 1.19, '#9e1c30', 0, TY - .17, .3, g); for (let i = 0; i < 12; i++) E.box(.09, .06, .02, '#fff1dc', -1.06 + i * .193, TY - .22, .9, g); for (const x of [-1, 1]) for (const z of [-.18, .78]) E.box(.11, .7, .11, '#8a4a34', x, .35, z, g); }
  s.add(E.bake(g, .04));
  const bulbs = [], cols = ['#ff5d73', '#ffd23f', '#5dff9a', '#5db0ff']; for (let i = 0; i < 17; i++) { const u = i / 16, x = -1.7 + u * 3.4, y = 3.38 - Math.sin((u * 2 % 1) * Math.PI) * .24, b = E.ico(.045, 1, E.glow(cols[i % 4], 2.6), x, y, -1.5, s); b.castShadow = false; bulbs.push(b); }
  for (let i = 0; i < 12; i++) { const a = i * 2.4, h = .55 + i * .1, rad = .46 - i * .032, b = E.ico(.04, 1, E.glow(cols[(i + 1) % 4], 2.2), -1.5 + Math.sin(a) * rad, h, -1.15 + Math.abs(Math.cos(a)) * rad, s); b.castShadow = false; bulbs.push(b); }
  const fw = night ? [['#ff5d73', .55, 2.9, 11], ['#ffd23f', 1.1, 2.55, 29], ['#5dff9a', .75, 2.35, 47]].map(([c, x, y, sd]) => { const o = E.splash(40, { col: c, size: .016, radius: .03, up: .55, out: .5, seed: sd }); o.position.set(x, y, -1.52); o.scale.z = .05; s.add(o); return o; }) : [];
  const mo = E.motes(45, [3.6, 3, 2], { col: '#ffd9a0', k: 2.2, size: .01, rise: .06 }); s.add(mo);
  E.sunLight(s, V(-.6, .75, .7), '#ffdcb0', 1.7, { target: V(0, 1, 0), area: 4 }); E.ambient(s, '#ffcfc4', '#5a3468', 1.15); E.rimLight(s, V(.3, .5, 4), '#fff0e4', 1.0); E.rimLight(s, V(2, 1, -1), '#7ab8ff', 1.7);
  const pl = new THREE.PointLight('#ffae55', 3, 6, 1.5); pl.position.set(-.9, 2.3, .4); s.add(pl);
  return { s, cam, tick(t) { mo.tick(t); bulbs.forEach((b, i) => b.scale.setScalar(.8 + .35 * Math.abs(Math.sin(t * 3 + i * 1.7)))); fw.forEach((o, i) => o.tick((t + i * .37) % 1.1, 0)); } };
}
const EVE = { fog: '#4a1c34', fogSun: '#ffa060', fogD: .004, fogH: 0, sun: V(-.6, .7, .5), bloom: .24, bloomTh: 1.05, ex: 1.1, sat: 1.15, lift: '#14081e', vig: .38, capY: .8 };
// the calendar on the wall says it is only the twenty-eighth
const calendar = (s, x, y) => { const a = E.sign('28', { w: .46, h: .46, bg: '#fff6e0', ink: '#d8243a', size: .7 }), b = E.sign('ДЕКАБРЬ', { w: .46, h: .14, bg: '#d8243a', ink: '#fff6e0', size: .72 }); a.position.set(x, y, -1.55); b.position.set(x, y + .3, -1.55); s.add(a, b); };
const peas = (s, n = 34) => { const o = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(.042, 1), E.mat('#7fdc3a', { emissive: '#3f8a14', emissiveIntensity: .45 }), n), r = rng(9), d = [...Array(n)].map(() => [r(), r() - .5, r() - .5]), M = new THREE.Matrix4(); o.frustumCulled = false; s.add(o); o.tick = (t, from, to, k = 1) => { d.forEach(([a, x, y], i) => { const u = (t * 1.9 + i / n + a * .05) % 1, p = from.clone().lerp(to, u * 1.35); p.x += x * .35 * u; p.y += y * .45 * u + Math.sin(u * 3.14) * .22; const q = k * Math.min(1, u * 7); M.makeScale(q, q, q).setPosition(p.x, p.y, p.z); o.setMatrixAt(i, M); }); o.instanceMatrix.needsUpdate = true; }; return o; };
const mouth = (a, base = .06) => base + .94 * a;

export const scenes = {
  // 1. The olivier smacks you on the forehead with a spoon
  slap() {
    const w = kitchen(), { s, cam } = w, h = hero(s, -.46, -.32, .25), q = salad(s, .38, TY, .3, .62, -.25), st = stars(s); calendar(s, -.02, 2.55);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); const hit = .24, a = line.talk(t), j = back(seg(t, hit, hit + .2));
      h.setPose({ ...pose.idle(t), lean: lerp(.16, -.12, j) + bang(t, hit) * .12, hx: lerp(-.18, -.3, j), hz: bang(t, hit, 20) * .2, aR: lerp(.9, 1.7, j), aL: lerp(.3, 1.6, j), zL: .4 + j * .6, zR: .3 + j * .6, eL: 1.0, eR: 1.0 });
      h.stone(mixMood({ smile: .7, mouth: .25, lookX: .6, lookY: -.3 }, { ...mood.shock, mouth: .85 }, seg(t, hit - .03, hit + .07)), t, { lid: t < hit ? .2 : .02, red: .1, pupil: lerp(.95, .55, j) });
      const fore = headAt(h).add(V(.07, .2, .36)), up = V(.02, 2.05, .45), k = clamp((t - .02) / (hit - .02)), rest = V(0, 1.75, .4).lerp(fore, .3), p = t < hit ? up.clone().lerp(fore, k * k) : fore.clone().lerp(rest, seg(t, hit + .05, hit + .5));
      const grip = p.clone().add(V(.34, -.2, .04)); q.hand(0, toLocal(q, grip), t < hit ? lerp(-.4, .95, k) : lerp(1.05, .5, seg(t, hit, hit + .5))); q.hand(1, V(.95, .72 + Math.sin(t * 9) * .08, .15), -.35);
      q.head.rotation.set(.05, -.05, -.1 * seg(t, 0, hit) + bang(t, hit) * .12); q.stone({ ...MAD, mouth: mouth(seg(t, .1, .25) * (1 - seg(t, .7, 1.0)), .1), lookX: -.6, lookY: .5 }, t + 1, { lid: [.1, .28], red: 0, pupil: .8 });
      st.position.copy(fore); st.tick(t, hit);
      shot(cam, t, [V(.1, 2.05, 4.55), V(-.03, 1.42, 0)], [V(.02, 1.98, 4.05), V(-.06, 1.42, 0)], t / dur, { hand: .025, roll: bang(t, hit, 24) * .06 });
      return { ...EVE, focus: cam.position.z - .1, blur: .14 }; } };
  },
  // 2. Get your paws off, it is only the twenty-eighth
  yell() {
    const w = kitchen(), { s, cam } = w, q = salad(s, .02, TY, .4, .86, -.05), sh = E.shout(9, .6); q.head.add(sh); sh.position.z = .1; calendar(s, -.58, 1.98);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 2); const a = line.talk(t), d = line.word('двадцать') || dur * .45;
      q.head.position.y = .68 + Math.abs(Math.sin(t * 10)) * .07 * a; q.head.rotation.set(-.05 - a * .1, Math.sin(t * 2.4) * .14, Math.sin(t * 15) * .08 * a);
      q.hand(0, V(-.92 - a * .1, .85 + Math.sin(t * 13) * .28 * a, .25), .5 + Math.sin(t * 13) * .5); q.hand(1, V(.9, .7 + seg(t, d - .2, d + .1) * .45, .2), -.3 - Math.sin(t * 11) * .3);
      q.stone({ ...MAD, mouth: mouth(a), lookY: .15 }, t + 1, { lid: [.14, .06], red: 0, pupil: [.72, .85] }); sh.tick(t, a * .8);
      shot(cam, t, [V(.35, 1.85, 4.4), V(0, 1.45, .2)], [V(-.05, 1.72, 3.55), V(0, 1.42, .3)], t / dur, { hand: .035, roll: .03 - a * .05 });
      return { ...EVE, focus: cam.position.z - .6, blur: .28 }; } };
  },
  // 3. It is shooting peas at you
  peas() {
    const w = kitchen(), { s, cam } = w, h = hero(s, -.55, -.25, .55), q = salad(s, .48, TY, .35, .55, -.55), pe = peas(s, 24);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 4); const a = line.talk(t), dodge = Math.sin(t * 7);
      h.position.x = -.55 + dodge * .08; h.setPose({ ...pose.idle(t), tilt: dodge * .28, lean: -.12, hz: -dodge * .15, hx: .1, aL: 1.7, aR: 1.5, zL: .35, zR: .25, eL: 1.3 + dodge * .3, eR: 1.3 - dodge * .3, lL: Math.max(0, dodge) * .6, kL: Math.max(0, dodge) * .9 });
      h.stone({ ...mood.scared, mouth: .3 + a * .6 }, t + 1, { lid: [.05, lerp(.05, .7, seg(dodge, .3, 1))], red: .1, pupil: .65 });
      q.head.rotation.set(.04 * Math.sin(t * 30), -.15, Math.sin(t * 30) * .04); q.hand(0, V(-.85, .7 + Math.sin(t * 12) * .1, .3), .9); q.hand(1, V(.88, 1.0 + Math.cos(t * 12) * .1, .1), -.4);
      q.stone({ ...MAD, smile: .3, mouth: .55 + .3 * Math.abs(Math.sin(t * 30)), lookX: -.8, lookY: .3 }, t, { lid: [.3, .5], red: 0, pupil: .75 });
      q.updateMatrixWorld(true); const from = q.head.localToWorld(V(-.1, -.2, .55)); pe.tick(t, from, headAt(h).add(V(.12, -.52, .25)), seg(t, 0, .2));
      shot(cam, t, [V(-.2, 2.0, 5.0), V(-.04, 1.36, 0)], [V(.25, 1.95, 4.5), V(-.02, 1.36, 0)], t / dur, { hand: .04, roll: dodge * .02 });
      return { ...EVE, focus: cam.position.z - .1, blur: .15 }; } };
  },
  // 4. PearMind, save my dinner
  call() {
    const w = kitchen(), { s, cam } = w, h = hero(s, -.1, -.4, 0), pe = peas(s, 20), bits = E.drips(9, .38); h.head.add(bits); bits.position.set(0, .42, 0);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 6); const a = line.talk(t);
      h.setPose({ ...pose.idle(t), lean: .14, hx: -.16 - a * .12, hz: Math.sin(t * 8) * .05, aL: 1.2 + Math.sin(t * 15) * .25, aR: 1.2 - Math.sin(t * 15) * .25, zL: 1.3, zR: 1.3, eL: 1.3, eR: 1.3, y: a * .02 });
      h.stone({ smile: -.5, mouth: mouth(a, .15), brow: .8, tilt: .5, open: 1.3 }, t + 2, { lid: .03, red: .12, pupil: .6 }); bits.tick(t * 1.5);
      pe.tick(t + .3, V(1.3, 1.25, .6), V(-1.0, 1.75, -.2));
      shot(cam, t, [V(.1, 1.8, 3.7), V(-.08, 1.48, -.2)], [V(-.18, 1.75, 2.95), V(-.1, 1.48, -.15)], t / dur, { hand: .05, roll: Math.sin(t * 11) * .018 * a });
      return { ...EVE, focus: cam.position.z + .2, blur: .3 }; } };
  },
  // 5. The pear puts music on, the salad dances
  promo() {
    const w = kitchen(), { s, cam } = w, q = salad(s, .42, TY, .12, .56, -.35), h = hero(s, -.66, -.45, .5), p = new Pear({ size: .66, eyes: 1.12 }); p.position.set(-.25, TY, .72); s.add(p);
    const notes = [0, 1, 2, 3, 4, 5].map(i => { const n = E.note(['#7dffea', '#ffd23f', '#ff7ab8'][i % 3]); s.add(n); return n; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 8); const a = line.talk(t), go = seg(t, .35, .8), d = line.word('танцует') || dur * .45, dn = seg(t, d - .3, d + .1), sw = Math.sin(t * 7.4);
      p.hop(t, .45 + .3 * a, 7.4); p.rotation.y = .12 + Math.sin(t * 3.7) * .18; p.leaf.rotation.z = .5 + sw * .2;
      p.stone({ smile: .95, mouth: mouth(a), brow: .4, blush: .5 }, t + 1.2, { lid: [.02, .12], red: 0, pupil: [.85, .95] });
      notes.forEach((n, i) => { const u = (t * .55 + i / 6) % 1, side = i % 2 ? 1 : -1; n.position.set(-.1 + side * (.25 + u * .6) + Math.sin(u * 9) * .08, 1.25 + u * 1.2, .5 - u * .3); n.rotation.z = Math.sin(t * 4 + i) * .4; n.scale.setScalar(Math.max(.01, go * Math.sin(Math.PI * u) * 1.2)); });
      q.head.rotation.set(0, sw * .25 * dn, sw * .28 * dn); q.head.position.y = .68 + Math.abs(sw) * .12 * dn; q.body.rotation.z = sw * .07 * dn;
      q.hand(0, V(-.9, lerp(.7, 1.15 + sw * .25, dn), .2), .5 + sw * .4 * dn); q.hand(1, V(.9, lerp(.7, 1.15 - sw * .25, dn), .2), -.5 + sw * .4 * dn);
      q.stone(mixMood({ ...MAD, mouth: .1 }, { smile: 1, mouth: .35 + .2 * Math.abs(sw), brow: .4, blush: 1 }, dn), t, { lid: lerp(.15, .9, dn), red: 0, pupil: .9 });
      h.setPose({ ...pose.idle(t), lean: .05, hy: .25, hz: sw * .06 * dn, aL: .5, aR: .5, eL: 1.2, eR: 1.2 }); h.stone({ smile: .5 * dn, mouth: .1, brow: .5, lookX: .7 }, t + 2, { lid: .2, red: .1, pupil: .85 });
      shot(cam, t, [V(.1, 2.15, 5.1), V(-.05, 1.55, .2)], [V(-.1, 2.0, 4.6), V(-.08, 1.5, .25)], t / dur, { hand: .012 });
      return { ...EVE, focus: cam.position.z - .7, blur: .12, ad: seg(t, .1, .45) }; } };
  },
  // 6. You sneak up with a spoon, it begs: I have a date at midnight
  sneak() {
    const w = kitchen(), { s, cam } = w, h = hero(s, -.5, -.2, .6), q = salad(s, .47, TY, .35, .55, -.5), sp = E.spoon(); sp.scale.setScalar(1.3); s.add(sp);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 10); const l2 = line(1), a = line.talk(t), wk = seg(t, l2 - .15, l2 + .1), k = ease(clamp(t / Math.max(.5, l2))), sw = Math.sin(t * 5);
      h.position.set(lerp(-.76, -.56, k), .14, -.2); h.setPose({ ...pose.walk(t, 1.2, .5 * (1 - wk)), lean: .28 - wk * .2, hx: -.2, aR: lerp(1.25, -.2, wk), eR: lerp(.7, .2, wk), zR: .2, aL: .9, eL: 1.8, zL: .2 });
      h.stone(mixMood({ smile: .9, brow: -.2, lookX: .7, mouth: .05 }, { ...mood.shock, mouth: .5, lookX: .7 }, wk), t, { lid: lerp(.45, .06, wk), red: .15, pupil: lerp(.9, .65, wk) });
      h.updateMatrixWorld(true); sp.position.copy(h.fR.localToWorld(V(0, -h.fR.userData.L - .04, .02))); sp.rotation.set(0, 0, -1.35 - wk * 1.4); sp.visible = wk < .5;
      q.head.rotation.set(-.08 * wk, -.1, sw * .12 * (1 - wk)); q.hand(0, V(lerp(-.9, -.5, wk), lerp(.8, .72, wk) + a * .06, lerp(.2, .62, wk)), .3, false); q.hand(1, V(lerp(.9, .42, wk), lerp(.8, .72, wk) + a * .06, lerp(.2, .65, wk)), -.3, false);
      q.stone(mixMood({ smile: .9, mouth: .25, blush: 1 }, { smile: -.6, mouth: mouth(a), brow: .8, tilt: .8, open: 1.3, blush: .6, lookX: -.6, lookY: .4, tear: .8 }, wk), t + .5, { lid: lerp(.93, .03, wk), red: 0, pupil: 1 });
      shot(cam, t, [V(-.1, 2.0, 5.0), V(-.06, 1.36, 0)], [V(.3, 1.8, 4.1), V(.02, 1.34, .1)], seg(t, 0, dur * .9), { hand: .012 });
      return { ...EVE, focus: cam.position.z - .2, blur: .2 }; } };
  },
  // 7. With whom?! With the herring under a fur coat
  who() {
    const w = kitchen(), { s, cam } = w, h = hero(s, -.55, 0, .7), q = salad(s, .47, TY, .42, .54, -.45), hs = [0, 1, 2, 3, 4].map(i => { const o = E.heart(i % 2 ? '#ff7ab0' : '#ff3f66'); s.add(o); return o; }), sh = E.shout(8, .48); h.skull.add(sh); sh.position.z = .1;
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 12); const l2 = line(1), a = line.talk(t), me = 1 - seg(t, l2 - .15, l2), it = 1 - me;
      h.setPose({ ...pose.idle(t), lean: .2 * me, hx: -.05, hz: -.1 * it, aL: .4 + me * a * .9, aR: .4 + me * a * 1.1, zL: .5 * me, zR: .4 * me, eL: 1.4, eR: 1.4 }); sh.tick(t, me * a * .9);
      h.stone(mixMood({ ...MAD, mouth: mouth(a), lookX: .6 }, { smile: -.1, mouth: .45, brow: .8, open: 1.3, lookX: .7 }, it), t + 1, { lid: [.05, lerp(.05, .35, it)], red: .15, pupil: .7 });
      q.head.rotation.set(-.05, -.05, lerp(0, Math.sin(t * 4) * .14, it)); q.hand(0, V(-.45, .65 + it * .12, .62), .3, false); q.hand(1, V(lerp(.45, .92, it), .65 + it * .45, lerp(.62, .2, it)), -.4, false);
      q.stone(mixMood({ smile: -.3, mouth: .1, brow: .5, open: 1.2 }, { smile: 1, mouth: mouth(a, .15), brow: .6, blush: 1, lookY: .5 }, it), t, { lid: lerp(.05, .3, it), red: 0, pupil: 1 });
      hs.forEach((o, i) => { const u = (t * .7 + i / 5) % 1; o.position.set(.5 + Math.sin(u * 7 + i * 2) * .3, 1.55 + u * .85, .5); o.scale.setScalar(Math.max(.01, it * Math.sin(Math.PI * u) * 1.15)); });
      shot(cam, t, [V(-.25, 1.75, 4.3), V(-.08, 1.45, .15)], [V(.2, 1.8, 4.15), V(.04, 1.47, .2)], seg(t, l2 - .25, l2 + .35), { hand: .022 });
      return { ...EVE, focus: cam.position.z - .3, blur: .2 }; } };
  },
  // 8. Seen from inside the fridge: no herring, you forgot the beetroot
  nobeet() {
    const s = new THREE.Scene(), cam = E.camera(37), w = kitchen({ table: false }); const room = w.s, h = hero(room, 0, .05, 0), g = new THREE.Group();
    for (const k of [-1, 1]) { E.box(.34, 3.2, .7, '#e8f6ff', k * .66, 1.5, 1.05, g); E.box(.03, 3.0, .03, E.glow('#bfeaff', 1.5), k * .485, 1.5, 1.42, g); }
    E.box(1.7, .3, .7, '#e8f6ff', 0, 2.5, 1.05, g); E.box(1.1, .045, .65, '#a8dcf2', 0, .84, 1.05, g); E.box(1.1, .05, .06, '#ffffff', 0, .84, 1.38, g); E.box(1.1, .045, .65, '#a8dcf2', 0, .46, 1.05, g);
    E.cyl(.075, .075, .17, 10, '#ffd23f', .3, .95, 1.1, g); E.cyl(.05, .05, .04, 10, '#d8543f', .3, 1.06, 1.1, g); const lem = E.ico(.07, 1, '#ffe14a', -.27, .56, 1.15, g); lem.scale.x = 1.3; room.add(g);
    const cold = new THREE.PointLight('#cfeeff', 2.6, 4, 1.4); cold.position.set(0, 1.75, 1.0); room.add(cold);
    E.cyl(.2, .17, .025, 20, '#ffffff', -.04, .875, 1.12, room); void s; void cam;
    return { scene: room, cam: w.cam, draw(t, dur, line) { w.tick(t + 14); const c = w.cam, a = line.talk(t), pr = line.word('про') || dur * .5, pk = back(seg(t, 0, .4)), os = seg(t, pr - .15, pr + .15);
      h.position.set(lerp(.5, 0, pk), .14, .05); h.setPose({ ...pose.idle(t), lean: .14, tilt: lerp(.3, 0, pk), hx: .14 - os * .05, hz: os * Math.sin(t * 6) * .1, aL: os * 1.9, aR: os * 1.9, zL: os * .5, zR: os * .5, eL: os * 2.2, eR: os * 2.2 });
      h.stone(mixMood({ smile: .5, brow: .5, lookY: -.8, mouth: .1 }, { ...mood.shock, mouth: .7 + .3 * a, lookY: -.3 }, os), t, { lid: lerp(.25, .02, os), red: .15, pupil: lerp(.95, .5, os) });
      shot(c, t, [V(0, 1.6, 3.55), V(0, 1.4, 0)], [V(0, 1.58, 3.05), V(0, 1.38, 0)], t / dur, { hand: .012 });
      return { ...EVE, focus: c.position.z - .1, blur: .1, tint: '#e8f4ff', ex: 1.05 }; } };
  },
  // 9. You build him a girlfriend, layer by layer
  cook() {
    const w = kitchen(), { s, cam } = w, h = hero(s, -.5, -.35, .35), q = salad(s, .68, TY, -.05, .32, -.7);
    const dish = E.cyl(.55, .48, .05, 24, '#f4f0ea', .2, TY + .025, .55, s); dish.scale.z = .75;
    const L = [['#9aa6b8', .46], ['#fbeec2', .43], ['#ff8a2a', .4], ['#ffe14a', .36], ['#cc2f74', .32]].map(([c, r], i) => { const o = E.cyl(r, r + .02, .105, 20, c, .2, TY + .1 + i * .105, .55, s); o.scale.z = .75; return o; });
    const pot = new THREE.Group(); pot.position.set(-.78, TY, .45); s.add(pot); E.cyl(.2, .18, .3, 16, E.mat('#3a3a58', { roughness: .3, metalness: .4 }), 0, .15, 0, pot); E.cyl(.17, .17, .02, 16, '#a3155a', 0, .31, 0, pot);
    const steam = [0, 1, 2, 3, 4, 5].map(() => { const o = E.ico(.06, 1, new THREE.MeshBasicMaterial({ color: '#fff0ff', transparent: true, opacity: .35, depthWrite: false }), 0, 0, 0, s); o.castShadow = false; return o; });
    const beets = [0, 1, 2].map(() => { const g = new THREE.Group(); E.ico(.085, 1, '#8a0f48', 0, 0, 0, g); const tail = E.mesh(new THREE.ConeGeometry(.022, .11, 6), '#8a0f48', 0, -.12, 0, g); tail.rotation.x = Math.PI; E.box(.03, .12, .01, '#3f9a3a', .015, .12, 0, g); s.add(g); return g; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 16); const a = line.talk(t), sl = line.word('слой') || dur * .6, slap = Math.sin(t * 11);
      h.setPose({ ...pose.idle(t), lean: .3, hx: -.12, hy: .2, aL: 1.1 + slap * .35, aR: 1.1 - slap * .35, zL: .15, zR: .15, eL: .6, eR: .6 }); h.stone({ smile: .9, mouth: .15 + .3 * a, brow: -.1, blush: 1, lookY: -.7, lookX: .5 }, t, { lid: .28, red: .15, pupil: .85 });
      L.forEach((o, i) => { const at = i < 2 ? .2 + i * .45 : sl - .05 + (i - 2) * .25, u = seg(t, at, at + .2); o.visible = t > at - .02; o.position.y = TY + .1 + i * .105 + (1 - u) * .65; o.scale.set(1 + bang(t, at + .2, 20) * .15, 1 - bang(t, at + .2, 20) * .3, .75); });
      beets.forEach((g, i) => { const u = (t * 1.1 + i / 3) % 1; g.position.set(lerp(-1.3, -.78, u), TY + .45 + Math.sin(u * Math.PI) * .75 - u * .25, .45); g.rotation.z = u * 7; g.scale.setScalar(u > .96 ? .01 : 1); });
      steam.forEach((o, i) => { const u = (t * .8 + i / 6) % 1; o.position.set(-.78 + Math.sin(u * 6 + i) * .08, TY + .38 + u * .7, .45); o.scale.setScalar(Math.max(.01, Math.sin(u * Math.PI) * (.7 + u))); });
      q.head.rotation.set(0, -.2, Math.sin(t * 5) * .1); q.hand(0, V(-.9, 1.05 + slap * .1, .2), .4, false); q.hand(1, V(.9, 1.05 - slap * .1, .2), -.4, false); q.stone({ smile: 1, mouth: .4, brow: .7, blush: 1, lookX: -.8, open: 1.3 }, t, { lid: .05, red: 0, pupil: 1 });
      shot(cam, t, [V(-.3, 2.35, 4.85), V(-.1, 1.28, .2)], [V(.2, 2.25, 4.35), V(-.02, 1.26, .25)], t / dur, { hand: .02 });
      return { ...EVE, focus: cam.position.z - .5, blur: .14 }; } };
  },
  // 10. The herring opens her eyes
  wake() {
    const w = kitchen(), { s, cam } = w, q = shuba(s, 0, TY, .35, .82, 0), spark = E.motes(60, [1.9, 1.5, .8], { col: '#ffd9f0', k: 2.6, size: .022, rise: .35, sway: .2 }); spark.position.set(0, TY, .5); s.add(spark);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 18); spark.tick(t); const o1 = seg(t, .35, .7), o2 = seg(t, .8, 1.15), a = line.talk(t);
      q.head.position.y = .66 + seg(t, .3, 1.2) * .04; q.head.rotation.set(-.06 * o2, Math.sin(t * 1.6) * .06, Math.sin(t * 2.2) * .03); q.hand(0, V(-1.0, .42 + o2 * .2, .2), .9, o2 > .1); q.hand(1, V(1.0, .42, .2), -.9, false);
      q.stone(mixMood({ smile: .5, mouth: .05 }, { smile: .2, mouth: .25, brow: .7, open: 1.25 }, o2), t + .2, { lid: [lerp(.97, .25, o1), lerp(.97, .25, o2)], red: 0, pupil: lerp(.7, 1, o2) });
      shot(cam, t, [V(.15, 1.85, 4.9), V(0, 1.38, .25)], [V(-.05, 1.7, 3.7), V(0, 1.38, .3)], t / dur, { hand: .008 });
      return { ...EVE, rays: .1, rayPos: V(6, 8, -30), rayCol: '#ffc0e0', focus: cam.position.z - .65, blur: .28 }; } };
  },
  // 11. Look how small he is. But with sausage!
  judge() {
    const w = kitchen(), { s, cam } = w, q = shuba(s, -.3, TY, .25, .68, .3), m = salad(s, .53, TY, .58, .4, -.5), sh = E.shout(9, .6); q.head.add(sh); sh.position.z = .1; calendar(s, -.3, 2.68);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 20); const l2 = line(1), a = line.talk(t), big = 1 - seg(t, l2 - .15, l2), sm = 1 - big;
      q.head.position.y = .66 + Math.abs(Math.sin(t * 8)) * .06 * a * big; q.head.rotation.set(.14, .28, -.08 * big + Math.sin(t * 10) * .04 * a * big);
      q.hand(0, V(-.95, .9 + Math.sin(t * 9) * .15 * big, .3), .5); q.hand(1, V(.8, lerp(.75, .55, sm), .65), -1.0, false);
      q.stone(mixMood({ smile: .3, mouth: mouth(a * big), brow: .6, lookX: .9, lookY: -.8, open: 1.2 }, { smile: .9, mouth: .2, blush: 1, lookX: .9, lookY: -.7 }, sm), t + 1, { lid: lerp(.12, .42, sm), red: 0, pupil: .85 }); sh.tick(t, a * big * .7);
      m.head.rotation.set(-.3, -.15, .08 * Math.sin(t * 6) * sm); m.head.position.y = .68 + sm * Math.abs(Math.sin(t * 9)) * .12; m.hand(0, V(-.9, lerp(.55, 1.25, sm), .2), .5, false); m.hand(1, V(.9, lerp(.55, 1.25, sm), .2), -.5, false);
      m.stone(mixMood({ smile: -.3, mouth: .15, brow: .7, tilt: .6, lookX: -.7, lookY: .8 }, { smile: 1, mouth: mouth(a * sm, .2), brow: .5, blush: 1, lookX: -.6, lookY: .7 }, sm), t, { lid: .06, red: 0, pupil: 1 });
      shot(cam, t, [V(.2, 2.15, 5.0), V(0, 1.38, .3)], [V(-.05, 1.95, 4.55), V(.03, 1.34, .35)], t / dur, { hand: .016 });
      return { ...EVE, focus: cam.position.z - .6, blur: .14 }; } };
  },
  // 12. You may not eat them. Now two of them hit you
  double() {
    const w = kitchen({ night: true }), { s, cam } = w, h = hero(s, 0, -.5, 0), m = salad(s, .57, TY, .46, .42, -.5), q = shuba(s, -.54, TY, .42, .41, .45), st = stars(s), st2 = stars(s);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 22); const hit = 1.3, a = line.talk(t), j = back(seg(t, hit, hit + .2)), rd = seg(t, hit - .7, hit - .15);
      h.setPose({ ...pose.idle(t), lean: lerp(.28, -.04, j) + bang(t, hit) * .1, hx: lerp(.1, -.15, j), hz: bang(t, hit, 20) * .2, aL: lerp(.8, 1.6, j), aR: lerp(.8, 1.6, j), zL: .1 + j * .9, zR: .1 + j * .9, eL: .7, eR: .7 });
      h.stone(mixMood({ smile: .8, lookY: -.8, mouth: .2 }, { ...mood.shock, mouth: .85 }, seg(t, hit - .05, hit + .08)), t, { lid: t < hit ? .3 : .02, red: .15, pupil: lerp(.95, .55, j) });
      const fore = headAt(h).add(V(0, .12, .38)), k = clamp((t - hit + .25) / .25);
      for (const [o, sd, i] of [[m, 1, 0], [q, -1, 1]]) { const ready = V(sd * .78, 1.95, .3), aim = fore.clone().add(V(sd * .2, .08, .03)), p = ready.clone().lerp(aim, t < hit ? k * k : 1 - seg(t, hit + .12, hit + .6) * .5); const idle = V(sd * .9, 1.45, .4); o.hand(i, toLocal(o, idle.lerp(p, rd)), sd * lerp(-.3, 1.05, t < hit ? k : 1)); o.hand(1 - i, V(-(i ? -1 : 1) * .9, .6, .2), 0, false);
        o.head.rotation.set(-.08, -sd * .1, Math.sin(t * 9 + i * 2) * .07); o.stone({ ...MAD, mouth: .15 + .4 * seg(t, hit, hit + .2), lookX: -sd * .7, lookY: .7 }, t + i, { lid: [.12, .24], red: 0, pupil: .8 }); }
      st.position.copy(fore).add(V(.18, 0, 0)); st.tick(t, hit); st2.position.copy(fore).add(V(-.18, 0, 0)); st2.tick(t, hit + .04);
      shot(cam, t, [V(.1, 2.2, 5.6), V(0, 1.45, 0)], [V(-.08, 2.05, 5.1), V(0, 1.45, 0)], t / dur, { hand: .02, roll: bang(t, hit, 24) * .06 });
      return { ...EVE, focus: cam.position.z - .2, blur: .12, tint: '#eef0ff' }; } };
  },
  // 13. They are a couple now; what of yours will live until the holiday?
  ask() {
    const w = kitchen({ night: true }), { s, cam } = w, h = hero(s, 0, -.52, 0), m = salad(s, .49, TY, .34, .41, -.35), q = shuba(s, -.47, TY, .32, .4, .35), p = new Pear({ size: .44, eyes: 1.12 }); p.position.set(.05, TY, .82); s.add(p);
    const hs = [0, 1, 2, 3, 4].map(i => { const o = E.heart(i % 2 ? '#ff7ab0' : '#ff3f66', .8); s.add(o); return o; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 25); const a = line.talk(t), sw = Math.sin(t * 2.6);
      h.setPose({ ...pose.idle(t), lean: .06, hx: .05, hz: sw * .1, aL: .7, aR: .7, zL: .5, zR: .5, eL: 1.5, eR: 1.5 }); h.stone({ smile: .8, mouth: .08 + a * .8, brow: .4, blush: 1 }, t + 2, { lid: [.12, t > dur - .9 && t < dur - .4 ? .97 : .12], red: .15, pupil: .95 });
      for (const [o, sd] of [[m, 1], [q, -1]]) { o.head.rotation.set(0, -sd * .15, sd * .16 + sw * .05); o.hand(sd > 0 ? 0 : 1, V(-sd * .85, .72, .35), sd * .5, false); o.hand(sd > 0 ? 1 : 0, V(sd * .95, .9 + sw * .1, .15), -sd * .35); o.stone({ smile: 1, mouth: .2, blush: 1, lookX: -sd * .7 }, t + sd, { lid: .55, red: 0, pupil: 1 }); }
      hs.forEach((o, i) => { const u = (t * .45 + i / 5) % 1; o.position.set((i - 2) * .07 + Math.sin(u * 6 + i) * .12 + (i % 2 ? .5 : -.5), 1.45 + u * .8, .35); o.scale.setScalar(Math.max(.01, Math.sin(Math.PI * u) * .85)); });
      p.hop(t, .45 * seg(t, dur * .45, dur * .55), 5); p.stone({ smile: .95, mouth: .4, brow: .3, blush: .5 }, t + 1.7, { lid: [.04, .12], red: 0, pupil: [.85, .95] });
      shot(cam, t, [V(.12, 2.5, 5.8), V(0, 1.5, .1)], [V(-.05, 2.38, 5.4), V(0, 1.48, .15)], t / dur, { hand: .012 });
      return { ...EVE, focus: cam.position.z - .5, blur: .1, ad: seg(t, dur * .42, dur * .42 + .35), adText: { y: .135 } }; } };
  },
};
