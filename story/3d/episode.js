// Episode 39: first of January. You sneeze and last year's you flies out. A lavender bedroom in low morning sun, one big bed.
import * as E from './engine.js';
const { THREE, V, C, Person, Pear, pose, mood, mix, seg, ease, lerp, clamp, back, rng, shot } = E;

const ME = { top: '#22b98e', pants: '#2b4f78', hair: '#b8432f', skin: '#f6bd97', shoes: '#fff1dc', size: 1, seed: 91 };
const OLD = { ...ME, top: '#7d8797', hair: '#96584c', skin: '#eab49a' };
const OLDER = { top: '#b98a4e', pants: '#5a4660', hair: '#f1ecf6', skin: '#eab49a', style: 'grey', size: .54, seed: 91, glasses: true };
const mouth = (a, base = .08) => base + .92 * a;
const bang = (t, a, k = 17) => t > a ? Math.exp(-(t - a) * 5) * Math.sin((t - a) * k) : 0;
const eyes = (p, m, t, o = {}) => p.stone(m, t, { lid: .03, red: 0, pupil: 1.05, ...o });
const SEAT = .62, BZ = -.25, DT = .77; // where people sit, and the top of the duvet
const sit = (t, o = {}) => ({ ...pose.sit(t), lean: .06, hx: .02, aL: .55, aR: .55, eL: .9, eR: .9, zL: .22, zR: .22, wL: 0, wR: 0, ...o });
const person = (s, o, x, z = BZ, ry = 0, y = SEAT) => { const p = E.redEyes(new Person(o)); p.at(x, z, ry); p.position.y = y; s.add(p); return p; };
const pear = (s, x, y, z, size = .5, ry = 0) => { const p = new Pear({ size, eyes: 1.12 }); p.position.set(x, y, z); p.rotation.y = ry; s.add(p); return p; };
function badge(p, text, ink = '#d8432f') { const q = E.sign(text, { w: .3, h: .15, bg: '#fff3d6', ink, size: .82 }); q.position.set(0, .22, .212); q.rotation.x = -.13; q.material.emissive = C('#ffffff'); q.material.emissiveMap = q.material.map; q.material.emissiveIntensity = .3; p.tor.add(q); return q; }
function tired(s, x, z = BZ, ry = 0, y = SEAT) { // last year's you: greyer, a squashed party hat, tinsel round the neck, the year on the chest
  const p = person(s, OLD, x, z, ry, y); badge(p, '2026');
  const hat = new THREE.Group(); hat.position.set(.12, .47, 0); hat.rotation.z = -.42; p.skull.add(hat);
  E.mesh(new THREE.ConeGeometry(.15, .34, 9), '#ffc93c', 0, .1, 0, hat); for (let i = 0; i < 2; i++) E.mesh(new THREE.TorusGeometry(.118 - i * .055, .017, 4, 12), '#ff5d8f', 0, .01 + i * .12, 0, hat).rotation.x = Math.PI / 2; E.ico(.055, 1, '#ff5d8f', 0, .28, 0, hat);
  for (let i = 0; i < 22; i++) { const a = i / 22 * 6.283, b = E.ico(.032, 0, E.glow(i % 2 ? '#ffe27a' : '#9ad8ff', 1.15), Math.cos(a) * .15, .43 + Math.sin(i * 2.4) * .015, Math.sin(a) * .13, p.tor); b.castShadow = false; }
  return p;
}
function older(s, x, y, z) { // the year before: small, grey, glasses and a moustache, so he reads as old, not as a child
  const p = person(s, OLDER, x, z, 0, y); badge(p, '2025', '#6a3a9a');
  for (const k of [-1, 1]) { const m = E.mesh(new THREE.ConeGeometry(.04, .17, 6), '#f1ecf6', k * .075, -.105, .345, p.skull); m.rotation.z = -k * (Math.PI / 2 - .35); m.castShadow = false; }
  return p;
}
function pillowMesh(w = .66, col = '#fff6ea') { // plump in the middle, thin at the seams, corners pulled out
  const g = new THREE.Group(), geo = new THREE.BoxGeometry(w, .4, .24, 8, 6, 2), p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) { const u = p.getX(i) / (w / 2), v = p.getY(i) / .2, thick = .16 + .84 * Math.sqrt(Math.max(0, (1 - u * u) * (1 - v * v))), c = u * u * v * v; p.setXYZ(i, p.getX(i) * (1 - .09 * (1 - Math.abs(u)) * 0 - .08 * (1 - v * v) * u * u + .04 * c), p.getY(i) * (1 - .14 * (1 - u * u) * v * v + .06 * c), p.getZ(i) * thick); }
  E.mesh(geo, col, 0, 0, 0, g); return g;
}

// ---------- the bedroom on the first morning of the year ----------
function room({ tree = true } = {}) {
  const s = new THREE.Scene(), cam = E.camera(38), g = new THREE.Group(); s.background = C('#6f5a9e');
  E.box(9, 5.5, .14, '#8f78bd', 0, 2.4, -1.75, g);
  for (let i = 0; i < 24; i++) E.box(.07, 5, .02, '#9c86c8', -4.2 + i * .37, 2.4, -1.67, g);
  for (let i = 0; i < 22; i++) E.box(.38, .06, 7, i % 2 ? '#b8815c' : '#a9734f', -4 + i * .385, -.035, 1.2, g);
  // bed
  E.box(2.1, .3, 2.5, '#6a4478', 0, .2, .15, g); E.box(2.0, .16, 2.4, '#f4eefc', 0, .43, .15, g);
  E.box(2.2, 1.05, .14, '#6a4478', 0, .78, -1.02, g); for (const x of [-1.08, 1.08]) { E.cyl(.075, .075, 1.45, 8, '#55356a', x, .72, -1.02, g); E.ico(.1, 1, '#ffd27a', x, 1.5, -1.02, g); }
  // window with snowy roofs
  const WX = .72, WY = 2.42; E.box(1.02, .98, .08, '#fff1dc', WX, WY, -1.65, g);
  // a framed date
  s.add(E.bake(g, .05));
  const duvet = E.box(2.08, .3, 2.6, E.mat('#ff7b66', { roughness: .95 }), 0, DT - .15, 1.23, s);
  const fold = E.box(2.1, .075, .2, '#fff3e2', 0, DT - .005, -.04, s); fold.castShadow = false;
  const r = rng(5), cols = ['#ffd23f', '#4fd8ff', '#c07bff', '#fff3e2', '#3fe0a0'];
  for (let i = 0; i < 44; i++) { const q = E.box(.05, .006, .022, cols[i % 5], (r() - .5) * 1.9, DT + .006, .15 + r() * 1.2, s); q.rotation.y = r() * 3; q.castShadow = false; }
  for (const [x, col, a] of [[-.66, '#fff6ea', .08], [.66, '#ffe9c4', -.08], [0, '#f1e6ff', 0]]) { const p = pillowMesh(.74, col); p.position.set(x, .86, -.86); p.rotation.set(-.2, 0, a); s.add(p); }
  const sky = E.box(.88, .84, .02, new THREE.MeshBasicMaterial({ color: '#8fc4ff' }), WX, WY, -1.59, s); sky.castShadow = false;
  const sun = E.cyl(.11, .11, .01, 20, E.glow('#fff0b0', 1.5), WX + .2, WY + .2, -1.575, s); sun.rotation.x = Math.PI / 2; sun.castShadow = false;
  for (const [x, w, h, col] of [[-.27, .3, .3, '#c0687a'], [.06, .32, .22, '#7a6ab8'], [.31, .24, .34, '#b8785a']]) { E.box(w, h, .02, col, WX + x, WY - .42 + h / 2, -1.57, s).castShadow = false; E.box(w + .04, .05, .03, '#ffffff', WX + x, WY - .42 + h + .02, -1.56, s).castShadow = false; }
  for (const [w, h] of [[.045, .86], [.9, .045]]) E.box(w, h, .03, '#fff1dc', WX, WY, -1.545, s).castShadow = false;
  const snow = E.gust(28, V(WX, WY + .38, -1.55), V(WX, WY - .38, -1.55), { spread: .3, size: .009, speed: .18 }); s.add(snow);
  const date = E.sign('1 января', { w: .66, h: .3, bg: '#fff3d6', ink: '#d8432f', size: .6 }); date.position.set(-.6, 2.5, -1.64); date.rotation.z = .06; s.add(date);
  const bulbs = []; for (let i = 0; i < 21; i++) { const u = i / 20, b = E.ico(.03, 1, E.glow(['#ffd23f', '#ff7a9a', '#7dffea'][i % 3], 2.1), lerp(-1.9, 1.9, u), 3.14 - Math.abs(Math.sin(u * Math.PI * 3)) * .14, -1.62, s); b.castShadow = false; bulbs.push(b); }
  if (tree) { const tr = E.tree(12, { h: 2.1, leaf: '#2f8f62', kind: 'pine' }); tr.position.set(-1.3, 0, -1.25); s.add(tr); for (let i = 0; i < 12; i++) { const a = i * 2.4, y = .75 + i * .1, rr = .46 - i * .029; E.ico(.04, 1, E.glow(cols[i % 5], 1.5), -1.3 + Math.sin(a) * rr, y, -1.25 + Math.cos(a) * rr, s).castShadow = false; } }
  const mo = E.motes(36, [2.4, 2.2, 1.4], { col: '#ffe6b0', k: 1.6, size: .009, rise: .06 }); s.add(mo);
  E.sunLight(s, V(.55, .7, .6), '#ffd8a8', 1.5, { target: V(0, 1.1, 0), area: 4 }); E.ambient(s, '#fff6ff', '#7a5a7a', 1.15); E.rimLight(s, V(-.3, .4, 4), '#fff0e4', 1.0); E.rimLight(s, V(2.2, 1.4, -.4), '#ffb070', 1.3); E.rimLight(s, V(-2.2, 1.2, -.3), '#7ab0ff', 1.0);
  return { s, cam, tick(t) { mo.tick(t); snow.tick(t); bulbs.forEach((b, i) => b.scale.setScalar(.8 + .4 * Math.max(0, Math.sin(t * 4 + i * 2.1)))); } };
}
const LOOK = { fog: '#7a5a8a', fogSun: '#ffd0a0', fogD: .002, fogH: 0, sun: V(.55, .7, .6), bloom: .22, bloomTh: 1.1, ex: 1.1, sat: 1.13, lift: '#06040a', vig: .33, capY: .76 };
const at = (cam, d) => ({ focus: cam.position.z - d, blur: .08 });

export const scenes = {
  // 1. You sneeze and out flies... you
  sneeze() {
    const w = room(), { s, cam } = w, h = person(s, ME, -.02), o = tired(s, .4);
    const spray = E.splash(70, { col: '#cfefff', size: .017, radius: .04, up: 1.1, out: 1.5, seed: 31 }); spray.position.set(0, 1.35, .15); s.add(spray);
    const conf = E.leaves(60, [1.8, 1.6, .8], ['#ff5d73', '#ffd23f', '#4fd8ff', '#c07bff'], 23); conf.position.set(0, .7, .2); s.add(conf);
    const sh = E.shout(11, .45, '#ffffff'); sh.position.set(0, 1.5, -.6); s.add(sh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t); const go = .24, k = seg(t, go, go + .55), j = bang(t, go, 20), a = line.talk(t);
      spray.tick(t, go - .08); conf.visible = t > go; conf.tick((t - go) * 2.4); sh.tick(t, t > go && t < .9 ? 1 - (t - go) / .7 : 0);
      h.position.x = lerp(-.02, -.46, ease(clamp(k * 1.8))); const pre = t < go;
      h.setPose(sit(t, pre ? { lean: -.2, hx: -.34 - t * .5, aL: 1.4, aR: 1.4, eL: 1.9, eR: 1.9 } : { lean: .3 * (1 - k), hx: .35 * (1 - k), hy: .45 * k, aL: .6, aR: lerp(1.4, .6, k), zL: .4, zR: lerp(.3, 1.2, k), tilt: j * .2 }));
      eyes(h, pre ? { smile: -.3, mouth: .45 + t * 2, brow: .8, tilt: .6, open: .6 } : { ...mood.shock, mouth: mouth(a, .45), lookX: .9 }, t + 1, { lid: pre ? .92 : .02, pupil: pre ? 1 : .55 });
      const sc = lerp(.1, 1, back(seg(t, go, go + .5))), head = V(0, 1.35, .25).lerp(V(.4, SEAT + .885, BZ), ease(k)); head.y += Math.sin(Math.PI * k) * .55; head.z += Math.sin(Math.PI * k) * .25;
      o.visible = t > go; o.scale.setScalar(Math.max(.05, sc)); o.position.set(head.x, head.y - .885 * sc, head.z); o.rotation.z = (1 - k) * .5;
      o.setPose(sit(t, { aL: lerp(2.4, .7, k), aR: lerp(2.4, .7, k), zL: lerp(1.2, .3, k), zR: lerp(1.2, .3, k), eL: .4, eR: .4, hy: -.3 * k })); eyes(o, k < .9 ? { ...mood.shock, mouth: .8 } : { smile: -.4, mouth: .1, brow: -.1, tilt: -.5, lookX: -.8 }, t + 2, { lid: k < .9 ? .02 : .42, red: .18 });
      const p0 = [V(.0, 1.55, 1.95), V(-.01, 1.45, -.1)], p1 = [V(.06, 1.78, 4.35), V(0, 1.38, -.1)], q = seg(t, go - .02, go + .45); shot(cam, t, [p0[0].clone().lerp(p1[0], q), p0[1].clone().lerp(p1[1], q)], [p1[0], p1[1]], seg(t, .9, dur) * .25, { hand: .015, roll: j * .09 });
      return { ...LOOK, ...at(cam, -.1), blur: .06 }; } };
  },
  // 2. Move over! That is MY pillow!
  shove() {
    const w = room(), { s, cam } = w, h = person(s, ME, -.38, BZ, .25), o = tired(s, .38, BZ, -.25), pl = pillowMesh(.46, '#ffe27a'), sh = E.shout(8, .42, '#ffe27a'); s.add(pl); sh.position.set(.38, 1.55, -.62); s.add(sh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 2); const a = line.talk(t), tug = Math.sin(t * 9), pil = line.word('подуш') || dur * .6, win = seg(t, pil, pil + .3), j = bang(t, pil + .05, 18);
      sh.tick(t, a * .7); pl.position.set(lerp(tug * .09, .22, win), .95 + Math.sin(Math.PI * win) * .14, .2); pl.rotation.set(0, 0, tug * .16 * (1 - win) - .2 * win); pl.scale.set(1 + Math.abs(tug) * .14 * (1 - win), 1 - Math.abs(tug) * .08 * (1 - win), 1);
      h.position.x = -.38 + (tug * .04) * (1 - win) - .05 * win; o.position.x = .4 + (tug * .04) * (1 - win);
      h.setPose(sit(t, { lean: lerp(-.12 + tug * .08, -.28, win), tilt: .2 * win, aL: 1.2, aR: 1.2, eL: lerp(.35, 1.4, win), eR: lerp(.35, 1.4, win), zL: lerp(.05, .6, win), zR: lerp(.05, .6, win), hy: .25, hx: -.05 }));
      eyes(h, { ...mood.scared, mouth: .35, lookX: .8, lookY: -.2 }, t + 1, { lid: .02, pupil: .75 });
      o.setPose(sit(t, { lean: -.08 - tug * .08 * (1 - win), tilt: -tug * .05, aL: 1.2, aR: 1.2, eL: lerp(.35, 1.9, win), eR: lerp(.35, 1.9, win), zL: lerp(.05, -.2, win), zR: lerp(.05, -.2, win), hy: -.2, hx: .04 }));
      eyes(o, { smile: -.8 + 1.6 * win, mouth: mouth(a, .1), brow: -.2, tilt: -.8, lookX: -.7 }, t + 2.4, { lid: lerp(.22, .55, win), red: .18 });
      shot(cam, t, [V(.08, 1.78, 4.25), V(0, 1.28, 0)], [V(-.02, 1.72, 3.9), V(.02, 1.28, 0)], t / dur, { hand: .03, roll: j * .07 });
      return { ...LOOK, ...at(cam, -.1) }; } };
  },
  // 3. I am LAST YEAR'S you. And I am not going anywhere
  who() {
    const w = room(), { s, cam } = w, o = tired(s, .06, BZ, -.06), h = person(s, ME, -2.4, .05, .7), sh = E.shout(9, .52, '#ffc93c'); sh.position.set(.06, 1.52, -.65); s.add(sh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 4); const a = line.talk(t), py = line.word('прошло') || dur * .18, no = line.word('никуда') || dur * .55, sw = line.word('бля') || dur * .85, k = seg(t, no - .15, no + .25), j = bang(t, sw, 22);
      sh.tick(t, t > sw ? 1 - (t - sw) : 0);
      o.setPose(sit(t, { lean: lerp(.1, -.3, k), hx: lerp(.02, -.1, k) + Math.sin(t * 8) * .03 * a, tilt: k * .1 + j * .12, aL: lerp(.9, .5, k), aR: lerp(1.15, .5, k), zL: lerp(.35, .5, k), zR: lerp(-.25, .5, k), eL: lerp(.9, 2.2, k), eR: lerp(1.9, 2.2, k), wL: -.9 * k, wR: -.9 * k }));
      eyes(o, { smile: lerp(.35, -.7, k), mouth: mouth(a, .05), brow: lerp(.5, -.2, k), tilt: lerp(.2, -.8, k), lookX: t < no ? 0 : -.7, lookY: t < py ? -.5 : 0 }, t + 2, { lid: lerp(.2, .4, k), red: .18 });
      h.setPose(sit(t, { hy: .2, lean: .18, tilt: -.1 })); eyes(h, { ...mood.shock, mouth: .3, lookX: .9 }, t + 1, { pupil: .6 });
      shot(cam, t, [V(.06, 1.62, 3.25), V(.06, 1.3, -.2)], [V(.02, 1.55, 2.75), V(.05, 1.3, -.2)], t / dur, { hand: .015, roll: j * .05 });
      return { ...LOOK, capY: .8, focus: cam.position.z + .2, blur: .14 }; } };
  },
  // 4. I promised the gym! Went once. To the toilet
  gym() {
    const w = room(), { s, cam } = w, o = tired(s, .24, BZ, -.1), h = person(s, ME, -.52, BZ, .3);
    const bell = new THREE.Group(); s.add(bell); E.cyl(.03, .03, .34, 8, '#cfd6dd', 0, 0, 0, bell).rotation.z = Math.PI / 2; for (const k of [-1, 1]) { E.cyl(.105, .105, .09, 10, '#ff5d8f', k * .17, 0, 0, bell).rotation.z = Math.PI / 2; }
    const card = E.sign('СПОРТЗАЛ 1/365', { w: .82, h: .24, bg: '#241d3f', ink: '#ffe27a', size: .5 }); card.material.emissive = C('#ffffff'); card.material.emissiveMap = card.material.map; card.material.emissiveIntensity = .4; card.position.set(-.08, 2.4, -.35); s.add(card);
    const roll = new THREE.Group(); s.add(roll); const tube = E.cyl(.13, .13, .19, 14, '#fffaf2', 0, 0, 0, roll); tube.rotation.x = Math.PI / 2; const hole = E.cyl(.048, .048, .2, 10, '#8a6a50', 0, 0, 0, roll); hole.rotation.x = Math.PI / 2; E.box(.19, .2, .008, '#fffaf2', .035, -.15, .09, roll);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 6); const a = line.talk(t), gy = line.word('спорт') || dur * .25, once = line.word('раз') || dur * .6, wc = line.word('туалет') || dur * .82, up = seg(t, gy - .15, gy + .2), drop = seg(t, wc - .25, wc - .05), pop = back(seg(t, wc - .05, wc + .25)), j = bang(t, wc, 20);
      o.setPose(sit(t, { aL: lerp(.5, 2.5, up) * (1 - drop) + 1.2 * drop, zL: .45, eL: lerp(1.4, .25, up) + .9 * drop, aR: t > once && t < wc ? 1.6 : .55, eR: t > once && t < wc ? 2.0 : .9, hx: -.05 + .12 * drop, hy: -.15, tilt: j * .1 }));
      o.updateMatrixWorld(true); const hand = o.fL.localToWorld(V(0, -.26, .02)); bell.position.copy(hand); bell.position.y -= drop * drop * .5; bell.rotation.z = Math.sin(t * 22) * .12 * up; bell.visible = drop < .98;
      eyes(o, { smile: .9 - 1.3 * drop, mouth: mouth(a, .1), brow: .5, tilt: drop * .7, lookX: .1, blush: drop }, t + 2, { lid: .16 + .2 * drop, red: .18 });
      h.setPose(sit(t, { hy: .25, hx: .1 * drop, aL: lerp(.55, 1.5, drop), eL: lerp(.9, 2.5, drop), zL: lerp(.22, -.3, drop) })); eyes(h, drop > .4 ? { smile: -.3, mouth: .06, brow: -.2, tilt: .3 } : { smile: .2, mouth: .1, brow: .7, lookX: .8, lookY: .3 }, t + 1, { lid: drop > .4 ? .6 : .05 });
      card.scale.setScalar(Math.max(.01, back(seg(t, gy - .1, gy + .25)))); card.rotation.z = Math.sin(t * 3) * .04;
      roll.visible = t > wc - .05; roll.scale.setScalar(Math.max(.01, pop)); roll.position.set(.43, 1.0 + Math.sin(Math.PI * clamp((t - wc) / .4)) * .18, .35); roll.rotation.z = j * .5;
      shot(cam, t, [V(.08, 1.85, 4.45), V(0, 1.4, 0)], [V(.02, 1.78, 4.05), V(0, 1.4, 0)], t / dur, { hand: .012 });
      return { ...LOOK, ...at(cam, -.1), capY: .78 }; } };
  },
  // 5. PearMind, turn him down!
  call() {
    const w = room(), { s, cam } = w, h = person(s, ME, -.55, BZ, .2), o = tired(s, .56, BZ, -.3), p = pear(s, 0, DT, .42, .48, -.05), sh = E.shout(9, .45, '#7dffb0'); sh.position.set(-.38, 1.55, -.62); s.add(sh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 8); const a = line.talk(t), pm = .1, say = line.word('сдела') || dur * .5;
      sh.tick(t, a * .8); h.setPose(sit(t, { lean: .1, hy: -.05, hx: -.06, aL: 2.15, aR: 2.15, eL: 2.3, eR: 2.3, zL: .75, zR: .75, tilt: Math.sin(t * 24) * .04 * a })); eyes(h, { smile: -.7, mouth: mouth(a, .2), brow: .5, tilt: .6, lookY: -.5, open: 1.1 }, t + 2, { lid: .05, pupil: .85 });
      const y = Math.abs(Math.sin(t * 14)); o.setPose(sit(t, { hy: -.4, lean: .18, aL: 1.6 + y * .6, aR: 1.6 - y * .4, zL: .7, zR: .7, eL: .6, eR: .6 })); eyes(o, { smile: -.6, mouth: .3 + y * .7, brow: -.1, tilt: -.6, lookX: -.8 }, t + 1, { lid: .18, red: .18 });
      p.scale.setScalar(.48 * Math.max(.02, back(seg(t, pm, pm + .35)))); p.hop(t, .15, 5); eyes(p, { smile: .6, mouth: .1, brow: .6, lookX: t > say ? .6 : -.8, lookY: .6 }, t + 1, { lid: .04 });
      shot(cam, t, [V(.05, 1.95, 4.85), V(0, 1.24, 0)], [V(.02, 1.88, 4.5), V(0, 1.24, 0)], t / dur, { hand: .03 });
      return { ...LOOK, ...at(cam, -.1) }; } };
  },
  // 6. Turned it down! It is not speakers, it is you
  promo() {
    const w = room(), { s, cam } = w, h = person(s, ME, -.6, BZ, .2), o = tired(s, .6, BZ, -.25), p = pear(s, 0, DT, .4, .58, .02);
    const lk = new THREE.PointLight('#5dffa8', 1.6, 2.4, 1.4); lk.position.set(-.1, 1.35, 1.4); s.add(lk);
    const vol = ['ЗВУК 80', 'ЗВУК 30', 'ЗВУК 0'].map(tx => { const q = E.sign(tx, { w: .44, h: .17, bg: '#0c241a', ink: '#8dffb4', size: .66 }); q.material.emissive = C('#ffffff'); q.material.emissiveMap = q.material.map; q.material.emissiveIntensity = .6; q.position.set(0, 1.86, -.2); s.add(q); return q; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 10); const a = line.talk(t), spk = line.word('это') || dur * .45, you = line.word('ты') || dur * .8, n = Math.min(2, Math.floor(clamp(t - .15, 0, 9) / .3)), j = bang(t, you, 18), point = seg(t, you - .15, you + .1);
      vol.forEach((q, i) => { q.visible = i === n; q.scale.setScalar(Math.max(.01, back(seg(t, .05, .3)))); });
      p.hop(t, .08 + .25 * a + Math.max(0, j) * .5, 6); p.rotation.y = .05 + .38 * point; eyes(p, { smile: .8 - .5 * point, mouth: mouth(a), brow: .4, tilt: -.5 * point, lookX: .8 * point, lookY: .5 * point }, t + 1.3, { lid: .08 });
      const y = Math.abs(Math.sin(t * 13)); o.setPose(sit(t, { hy: -.25, lean: .12 + .05 * y, aL: 1.7 + y * .5, aR: 1.7 - y * .3, zL: .6, zR: .6, eL: .6, eR: .6, tilt: j * .1 })); eyes(o, t > you ? { ...mood.shock, mouth: .6, lookX: -.8, lookY: -.5 } : { smile: -.5, mouth: .35 + y * .65, brow: -.1, tilt: -.6, lookX: -.4 }, t + 2, { lid: t > you ? .02 : .2, red: .18 });
      const look = t > spk ? .9 : .2; h.setPose(sit(t, { hy: .3 * look, hx: .05 })); eyes(h, { smile: t > you ? .6 : -.1, mouth: .08, brow: .5, lookX: look, lookY: -.2 }, t + 2.5, { lid: .15 });
      shot(cam, t, [V(.04, 1.9, 4.75), V(0, 1.28, 0)], [V(.0, 1.84, 4.45), V(0, 1.28, 0)], t / dur, { hand: .012 });
      return { ...LOOK, capY: .8, ex: 1.02, ...at(cam, .3), blur: .06, ad: seg(t, .1, .45) }; } };
  },
  // 7. Everyone saw me off yesterday. And they were all so happy
  sad() {
    const w = room({ tree: false }), { s, cam } = w, o = tired(s, .08, BZ, -.05), h = person(s, ME, -2.4, .02, .65);
    const fw = []; const conf = E.leaves(26, [2.0, 2.0, .9], ['#8ab0ff', '#c9b0ff', '#fff3e2'], 29); conf.position.set(0, .4, .1); s.add(conf);
    const cool = new THREE.PointLight('#6f9cff', 1.2, 3, 1.4); cool.position.set(1.0, 1.6, .6); s.add(cool);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 12); conf.tick(t * .45); const a = line.talk(t), glad = line.word('радов') || dur * .7, k = seg(t, glad - .25, glad + .25);
      o.setPose(sit(t, { lean: .16 + .08 * k, hx: .16 + .14 * k, hy: -.1, tilt: -.05 * k, aL: .4, aR: .4, zL: .1, zR: .1, eL: 1.1, eR: 1.1 }));
      eyes(o, { smile: -.65, mouth: mouth(a, .02), brow: .2, tilt: .85, tear: .55 * seg(t, glad - .2, glad + .4), lookY: -.5 + .3 * Math.sin(t), open: .9 }, t + 2, { lid: .26, red: .18, pupil: 1.3 });
      h.setPose(sit(t, { hy: .25, lean: .14, hx: .1 })); eyes(h, { ...mood.sad, mouth: .08, lookX: .9 }, t + 1, { lid: .2 });
      shot(cam, t, [V(.1, 1.6, 3.5), V(.08, 1.3, -.2)], [V(.08, 1.5, 2.75), V(.08, 1.36, -.2)], t / dur, { hand: .008 });
      return { ...LOOK, capY: .8, tint: '#d4e0ff', sat: 1.0, ex: 1.05, focus: cam.position.z + .2, blur: .18 }; } };
  },
  // 8. You hug him: you were all right. You tried
  hug() {
    const w = room(), { s, cam } = w, h = person(s, ME, -.4, BZ + .04, .2), o = tired(s, .4, BZ, -.2);
    const hearts = [...Array(6)].map((_, i) => { const q = E.heart(['#ff5f8a', '#ff9a5a', '#ffd23f'][i % 3], .6); s.add(q); return q; });
    const glowL = new THREE.PointLight('#ffb060', 0, 3.2, 1.3); glowL.position.set(0, 1.7, .7); s.add(glowL);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 14); const a = line.talk(t), hug = line.word('обним') || dur * .2, ok = line.word('нормал') || dur * .55, tr = line.word('старал') || dur * .82, k = seg(t, hug - .1, hug + .45), k2 = seg(t, ok - .1, ok + .3);
      h.position.x = lerp(-.5, -.4, k); o.position.x = lerp(.5, .41, k); glowL.intensity = 1.2 * k2;
      h.setPose(sit(t, { tilt: -.07 * k, hz: -.04 * k, hy: .12, lean: .08, aL: lerp(.55, .35, k), zL: lerp(.22, 1.45, k), eL: lerp(.9, .5, k), aR: lerp(.55, 1.35, k), zR: lerp(.22, -.35, k), eR: lerp(.9, 1.1, k) }));
      eyes(h, { smile: .75, mouth: mouth(a, 0) * .8, brow: .4, tilt: .35, lookX: .6, blush: k }, t + 1, { lid: lerp(.08, .45, k), pupil: 1.2 });
      o.setPose(sit(t, { tilt: .06 * k, hz: .03 * k, hy: -.12, hx: .04, aR: lerp(.4, .35, k), zR: lerp(.1, 1.4, k2), eR: lerp(1.1, .5, k2), aL: .4, eL: 1.1 }));
      eyes(o, k2 < .5 ? { smile: -.2, mouth: .15, brow: .6, tilt: .7, tear: .4, lookX: -.7, open: 1.15 } : { smile: 1, mouth: .1 + .15 * seg(t, tr, tr + .3), brow: .4, tilt: .5, tear: .45, blush: 1 }, t + 2.4, { lid: k2 < .5 ? .05 : .8, red: .16, pupil: 1.3 });
      hearts.forEach((q, i) => { const u = clamp((t - ok - i * .16) / 1.2); q.visible = u > 0 && u < 1; q.position.set((i % 2 ? 1 : -1) * (.12 + (i % 3) * .14) + Math.sin(t * 3 + i) * .04, 1.75 + u * .6, -.05); q.scale.setScalar(.6 * Math.sin(Math.PI * u)); });
      shot(cam, t, [V(.08, 1.72, 3.95), V(0, 1.38, -.1)], [V(-.02, 1.66, 3.6), V(0, 1.38, -.15)], t / dur, { hand: .008 });
      return { ...LOOK, tint: '#fff0e0', bloom: .2, ...at(cam, -.15), blur: .12 }; } };
  },
  // 9. He sneezes. "What about ME?" Great, there is a queue
  tiny() {
    const w = room(), { s, cam } = w, h = person(s, ME, -.6, BZ, .25), o = tired(s, .6, BZ, -.25), m = older(s, 0, DT - .04, .92);
    const spray = E.splash(60, { col: '#cfefff', size: .015, radius: .03, up: 1.0, out: 1.1, seed: 33 }); spray.position.set(.4, 1.35, .15); s.add(spray);
    const conf = E.leaves(40, [1.6, 1.5, .7], ['#ff5d73', '#ffd23f', '#4fd8ff', '#c07bff'], 37); conf.position.set(0, .7, .4); s.add(conf);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 16); const go = .55, k = seg(t, go, go + .45), me = line(1), q = line(2), a = line.talk(t), pre = t < go, j = bang(t, go, 20), land = bang(t, go + .45, 18);
      spray.tick(t, go - .08); conf.visible = t > go; conf.tick((t - go) * 2);
      o.setPose(sit(t, pre ? { lean: -.18 * seg(t, .1, go), hx: -.35 * seg(t, .1, go), aL: 1.4, aR: 1.4, eL: 1.9, eR: 1.9 } : { lean: .25 * (1 - k) + .05, hx: .3 * (1 - k) + .12, hy: -.28 * k, aL: .6, aR: .6, zL: t > q ? 1.5 : .3, zR: .3, eL: t > q ? .7 : .9, tilt: j * .16 }));
      eyes(o, pre ? { smile: -.3, mouth: .3 + t, brow: .8, tilt: .6, open: .6 } : { smile: -.5, mouth: t > q ? mouth(a, .05) : .4, brow: t > q ? -.1 : .7, tilt: t > q ? .5 : .2, lookX: -.5, lookY: -.7 }, t + 2, { lid: pre ? .9 : (t > q ? .45 : .03), red: .18, pupil: .8 });
      h.setPose(sit(t, { hy: .22, hx: .14 * k, lean: .04 })); eyes(h, { ...mood.shock, mouth: pre ? .1 : .45, lookX: pre || t > q ? .9 : .4, lookY: pre || t > q ? 0 : -.8 }, t + 1, { pupil: .6 });
      const sc = .48 * Math.max(.08, back(seg(t, go, go + .45))), from = V(.4, 1.2, .2), to = V(0, DT - .04, .92); m.visible = t > go; m.scale.setScalar(sc); m.position.copy(from).lerp(to, ease(k)); m.position.y += Math.sin(Math.PI * k) * .45 + Math.max(0, land) * .12; m.rotation.z = (1 - k) * -5;
      const talk = t >= me && t < q ? a : 0; m.setPose({ ...pose.idle(t), aL: t > me ? 2.4 + Math.sin(t * 15) * .3 : .4, aR: t > me ? 2.4 - Math.sin(t * 15) * .3 : .4, zL: .7, zR: .7, eL: .5, eR: .5, hx: -.12, y: t > me && t < q ? Math.abs(Math.sin(t * 13)) * .07 : 0 });
      eyes(m, { smile: -.6, mouth: mouth(talk, t > me && t < q ? .15 : .05), brow: .4, tilt: t < q ? -.5 : .7, open: 1.15 }, t + 3, { lid: .08, pupil: 1.2 });
      shot(cam, t, [V(.08, 2.5, 5.35), V(0, 1.3, 0)], [V(0, 2.35, 4.95), V(0, 1.3, .05)], t / dur, { hand: .014, roll: j * .07 });
      return { ...LOOK, ...at(cam, .2), blur: .05 }; } };
  },
  // 10. What will you say thank you for? (and you feel another sneeze coming, as in the first frame)
  ask() {
    const w = room(), { s, cam } = w, h = person(s, ME, -.6, BZ, .2), o = tired(s, .6, BZ, -.2), m = older(s, 0, DT - .04, .92);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 18); const a = line.talk(t), ach = Math.max(2.35, dur - 1.15), k = seg(t, ach, ach + .5), thx = line.word('спасиб') || dur * .3;
      h.setPose(sit(t, { lean: lerp(.04, -.22, k), hx: lerp(.02, -.38, k), hy: .1 * (1 - k), aL: lerp(.55, 1.4, k), aR: lerp(.55, 1.4, k), eL: lerp(.9, 1.9, k), eR: lerp(.9, 1.9, k) }));
      eyes(h, k > .2 ? { smile: -.3, mouth: .35 + .45 * k, brow: .9, tilt: .7, open: .6 } : { smile: .8, mouth: mouth(a, 0), brow: .4, lookX: t > thx ? 0 : .6 }, t + 1, { lid: lerp(.12, .88, k) });
      o.setPose(sit(t, { hy: -.15 - .35 * k, lean: -.18 * k, aL: .55 + k, aR: .55 + k, zL: .22 + .6 * k, zR: .22 + .6 * k })); eyes(o, k > .2 ? { ...mood.scared, mouth: .65, lookX: -.9 } : { smile: .9, mouth: .06, brow: .4, blush: .7 }, t + 2, { lid: k > .2 ? .02 : .3, red: .16 });
      m.setPose({ ...pose.idle(t), zL: 1.6 * (1 - k) + 2.5 * k, eL: .1, wL: (.7 + Math.sin(t * 8) * .4) * (1 - k), zR: .2 + 2.3 * k, aL: .2 * (1 - k), hx: -.15, hy: .6 * k }); eyes(m, k > .2 ? { ...mood.shock, mouth: .8, lookX: -.9 } : { smile: 1, mouth: .2, brow: .4, squint: 1, blush: 1 }, t + 3, { lid: .05 });
      m.scale.setScalar(.48);
      shot(cam, t, [V(.08, 2.5, 5.35), V(0, 1.4, 0)], [V(-.04, 2.35, 4.95), V(-.02, 1.4, 0)], t / dur, { hand: .012 + .02 * k });
      return { ...LOOK, ...at(cam, .2), blur: .05, ad: seg(t, 1.7, 2.1) }; } };
  },
};
