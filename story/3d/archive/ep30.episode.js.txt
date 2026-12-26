// Episode 30: three days without sleep. The chair is yelling, the mouse quits, PearMind shuts forty windows, and the sheep are furious.
import * as E from './engine.js';
const { THREE, V, C, Person, Pear, GameChair, DeskMouse, Sheep, pose, mood, mix, mixMood, add, seg, ease, lerp, clamp, back, rng, wob, shot } = E;

const HERO = { top: '#ffc83d', pants: '#3f5fa8', hair: '#4a2a24', skin: '#f0b48e', shoes: '#fff1dc', size: 1.04, seed: 41 };
const hero = (s, x = 0, z = 0, ry = 0) => { const p = E.redEyes(new Person(HERO)).at(x, z, ry); s.add(p); return p; };
const SIT = { lL: 1.5, lR: 1.5, kL: 1.5, kR: 1.5, oL: .12, oR: .12 };
const sitter = ch => { const h = E.redEyes(new Person(HERO)); h.position.set(0, -.33, .08); ch.seat.add(h); return h; };
const chair = (s, x = 0, z = 0, ry = 0) => { const c = new GameChair(); c.position.set(x, 0, z); c.rotation.y = ry; s.add(c); return c; };
const RAGE = { smile: -.75, brow: -.45, tilt: -.8, open: 1.1 };
const bang = (t, a, k = 18) => Math.exp(-Math.max(0, t - a) * 5) * Math.sin((t - a) * k) * (t > a ? 1 : 0); // a shake that dies out

// ---------- the room: night before New Year, window wide open ----------
const WX = -.78, WY = 2.2, WW = 1.2, WH = 1.45, ZW = -1.6;
function den({ dawn = false, desk = true, wind = 1 } = {}) {
  const s = new THREE.Scene(), cam = E.camera(42), g = new THREE.Group(), r = rng(30), wall = dawn ? '#d98a86' : '#a83a62', wall2 = dawn ? '#e8a098' : '#bd4a72'; s.background = C(dawn ? '#ffd0a0' : '#1d1548');
  for (let i = 0; i < 20; i++) E.box(.44, .1, 8, C(dawn ? '#a8687a' : '#40368a').multiplyScalar(.85 + r() * .3), -4.3 + i * .45, -.055, 1.8, g);
  const L = WX - WW / 2, R = WX + WW / 2, B = WY - WH / 2, T = WY + WH / 2; E.box(L + 5, 5, .14, wall, (L - 5) / 2, 2.5, ZW, g); E.box(5 - R, 5, .14, wall, (5 + R) / 2, 2.5, ZW, g); E.box(WW, B, .14, wall, WX, B / 2, ZW, g); E.box(WW, 5 - T, .14, wall, WX, (5 + T) / 2, ZW, g);
  for (let i = 0; i < 24; i++) { const x = -4.6 + i * .4; if (x > L - .08 && x < R + .08) { E.box(.1, B, .02, wall2, x, B / 2, ZW + .075, g); E.box(.1, 5 - T, .02, wall2, x, (5 + T) / 2, ZW + .075, g); } else E.box(.1, 5, .02, wall2, x, 2.5, ZW + .075, g); }
  E.box(9, .2, .1, '#ffe9d2', 0, .1, ZW + .1, g); for (const k of [-1, 1]) E.box(.1, WH + .2, .2, '#ffe9d2', WX + k * (WW / 2 + .03), WY, ZW + .05, g); E.box(WW + .16, .1, .2, '#ffe9d2', WX, T + .04, ZW + .05, g); E.box(WW + .4, .1, .4, '#ffe9d2', WX, B - .04, ZW + .14, g);
  for (const k of [-1, 1]) { const q = new THREE.Group(); q.position.set(WX + k * WW / 2, WY, ZW + .1); q.rotation.y = k * 1.9; g.add(q); const x = -k * WW * .24; for (const y of [-WH / 2 + .05, WH / 2 - .05]) E.box(WW * .48, .07, .05, '#ffe9d2', x, y, 0, q); for (const e of [0, -k * WW * .46]) E.box(.07, WH, .05, '#ffe9d2', e, 0, 0, q); } // open sashes
  E.box(1.5, .07, .32, '#c47a48', 1.15, 2.95, ZW + .2, g); ['#5db0ff', '#ffd23f', '#2fb8a0', '#ff8a5c', '#7b6cf0', '#ffe9d2'].forEach((c, i) => { const q = E.box(.12, .42 + (i % 3) * .07, .24, c, .56 + i * .14, 3.2 + (i % 3) * .035, ZW + .2, g); if (i === 5) q.rotation.z = -.22; }); E.cyl(.13, .1, .2, 8, '#ff5d73', 1.65, 3.09, ZW + .2, g); for (let i = 0; i < 5; i++) E.ico(.1, 0, '#3f9a6a', 1.65 + Math.sin(i * 2.4) * .1, 3.27 + i * .045, ZW + .2 + Math.cos(i * 2.4) * .08, g);
  E.box(.8, 1.0, .05, '#2c2648', 1.2, 2.1, ZW + .1, g); E.box(.7, .9, .06, '#38b8a0', 1.2, 2.1, ZW + .1, g); E.ico(.2, 1, '#ffd23f', 1.2, 2.2, ZW + .1, g).scale.z = .3; E.box(.7, .22, .07, '#246a8a', 1.2, 1.76, ZW + .1, g);
  if (desk) { E.box(3.8, .1, .8, '#d9965c', 0, .86, 1.4, g); E.box(3.8, .5, .05, '#a8623c', 0, .6, 1.72, g); E.box(1.15, .05, .36, '#2c2648', .05, .935, 1.35, g); for (let i = 0; i < 12; i++) for (let j = 0; j < 3; j++) E.box(.075, .035, .085, (i + j) % 5 === 0 ? '#ff6fa8' : '#6a5fb0', -.46 + i * .093, .97, 1.25 + j * .1, g); E.cyl(.09, .08, .2, 10, '#5db0ff', .95, 1.0, 1.35, g); E.cyl(.075, .075, .01, 10, '#4a2a20', .95, 1.1, 1.35, g); for (const [x, z, c] of [[-.82, 1.3, '#ff5d73'], [-.98, 1.42, '#7be08a'], [-.7, 1.5, '#ffd23f']]) { E.cyl(.06, .06, .22, 9, c, x, 1.02, z, g); E.cyl(.05, .05, .012, 9, '#e4e8f0', x, 1.135, z, g); } for (const [x, z] of [[.72, 1.5], [1.15, 1.55], [-1.15, 1.5]]) E.mesh(E.jitter(new THREE.IcosahedronGeometry(.08, 1), .05, x * 9), '#fff6ea', x, .97, z, g); }
  s.add(E.bake(g, .04));
  // sky, garland, curtains, snow
  const out = new THREE.Group(); s.add(out); const sky = E.box(7, 6, .05, E.glow(dawn ? '#ffc48a' : '#2c3aa8', dawn ? .95 : 1), WX, 2.4, -5.5, out); sky.castShadow = false; if (!dawn) { const mo = E.ico(.34, 2, E.glow('#fff0c0', 1.7), WX + .55, 3.35, -5.2, out); mo.castShadow = false; for (let i = 0; i < 16; i++) E.ico(.02, 0, E.glow('#ffffff', 2), WX + (r() - .5) * 4, 1.8 + r() * 2.6, -5.3, out); } else { const su = E.ico(.55, 2, E.glow('#fff2c8', 2.4), WX + .3, 2.5, -5.2, out); su.castShadow = false; }
  const bulbs = []; for (let i = 0; i < 19; i++) { const u = i / 18, x = lerp(-2.6, 2.6, u), y = 3.75 - Math.abs(Math.sin(u * Math.PI * 3)) * .22; const b = E.ico(.045, 1, E.glow(['#ff5d73', '#ffd23f', '#5dffa8', '#5db0ff', '#ff8ae0'][i % 5], 2.6), x, y, ZW + .14, s); b.castShadow = false; bulbs.push(b); }
  const cur = []; for (const k of [-1, 1]) for (let i = 0; i < 5; i++) { const q = E.box(.12, WH + .5, .05, dawn ? '#fff1dc' : (i % 2 ? '#3fc4c0' : '#2fa8a8'), 0, 0, 0, s); cur.push([q, k, i]); } E.cyl(.025, .025, WW + 1.3, 6, '#ffd23f', WX, T + .2, ZW + .24, s).rotation.z = Math.PI / 2;
  const sn = E.gust(110, V(WX, WY, ZW - .4), V(.75, 1.0, 1.7), { size: .017 }); s.add(sn); sn.visible = !dawn && wind > 0;
  E.sunLight(s, dawn ? V(-.55, .75, -.5) : V(-.5, 1, .55), dawn ? '#ffd090' : '#c4c0ff', dawn ? 2.0 : 1.35, { target: V(0, 1, 0), area: 4.5 }); E.ambient(s, dawn ? '#e4d8ff' : '#a08cff', dawn ? '#c07a88' : '#a83a6a', dawn ? 1.45 : 1.15); E.rimLight(s, V(.3, .55, 4), dawn ? '#ffe2c4' : '#ffe4d2', dawn ? 1.35 : 1.45); if (!dawn) E.rimLight(s, V(-.2, -.75, 3), '#8fe6ff', .95); // warm from the front, cold glow of the screen from below
  const p1 = new THREE.PointLight('#ffb45c', dawn ? 0 : 6, 6, 1.4), p2 = new THREE.PointLight('#ff5fb0', dawn ? 0 : 5, 6, 1.4); p1.position.set(1.7, 3.2, -.6); p2.position.set(-2.1, 3.0, .4); s.add(p1, p2);
  return { s, cam, out, sn, tick(t, k = wind) { bulbs.forEach((b, i) => { b.scale.setScalar(.75 + .45 * Math.max(0, Math.sin(t * 3.2 + (i % 5) * 1.26))); }); cur.forEach(([q, sd, i]) => { const f = Math.sin(t * 6.5 - i * .8 + sd) * .5 + .5; q.position.set(WX + sd * (WW / 2 + .3 - i * .1), WY + .02, ZW + .26 + (.1 + .34 * f) * k * (i + 1) / 5); q.rotation.set(-.24 * k * (f + .25) * (i + 1) / 5, 0, sd * .05 * k * f); }); if (sn.visible) sn.tick(t, k); } };
}
const NIGHT = { fog: '#4a2470', fogSun: '#ff9ad0', fogD: .006, fogH: 0, sun: V(-.5, 1, .55), bloom: .26, bloomTh: .9, ex: 1.18, sat: 1.18, lift: '#150a34', vig: .42 };
const DAWN = { fog: '#ffc090', fogSun: '#ffe8b8', fogD: .008, fogH: 0, sun: V(-.55, .5, -.6), bloom: .24, bloomTh: .95, ex: 1.08, sat: 1.14, lift: '#24100c', vig: .3 };

export const scenes = {
  // 1. Your chair is yelling at you
  chair() {
    const w = den(), { s, cam } = w, ch = chair(s), h = sitter(ch), sh = E.shout(9, .78); sh.position.set(0, .5, .32); ch.head.add(sh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t, .5); const y = 1 - seg(t, dur - .35, dur - .05) * .5, q = Math.abs(Math.sin(t * 15));
      ch.back.rotation.x = .1 + Math.sin(t * 27) * .018 * y; ch.head.rotation.set(.1 + q * .04, Math.sin(t * 5) * .08, Math.sin(t * 21) * .045 * y); ch.stone({ ...RAGE, mouth: .55 + .45 * q, lookY: -.9 }, t + .4, { lid: .14, red: 0, pupil: .72 }); ch.arm(0, 1.5 + Math.sin(t * 13) * .35, .75, 1.0).arm(1, 1.5 - Math.sin(t * 13) * .35, .75, 1.0); sh.tick(t, y);
      const j = back(seg(t, 0, .22)); h.setPose({ ...SIT, y: -.04 + .05 * j, zL: 1.3 * j, zR: 1.3 * j, aL: .5, aR: .5, eL: 1.5, eR: 1.5, lean: .1, hx: .1, hy: Math.sin(t * 24) * .03 }); h.stone({ ...mood.shock, mouth: .8, lookY: .95 }, t + 1, { lid: .04, pupil: .8 });
      shot(cam, t, [V(.2, 1.95, 4.0), V(0, 1.97, 0)], [V(-.12, 1.85, 4.9), V(0, 1.82, 0)], t / dur, { hand: .05, roll: Math.sin(t * 17) * .012 * y });
      return { ...NIGHT, focus: cam.position.z - .1, blur: .18, capY: .8 }; } };
  },
  // 2. Get off! I have been holding your ass for three days
  yell() {
    const w = den(), { s, cam } = w, ch = chair(s), h = sitter(ch), sh = E.shout(9, .78); sh.position.set(0, .5, .32); ch.head.add(sh);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 3, .5); const a = line.talk(t), lift = seg(t, dur * .5, dur * .62);
      ch.back.rotation.x = .12 + a * .1; ch.head.rotation.set(.06 + a * .1, Math.sin(t * 3.1) * .1, Math.sin(t * 23) * .035 * a); ch.stone({ ...RAGE, mouth: .1 + a * .95, lookY: -.85 }, t + .9, { lid: [.22, .1], red: 0, pupil: .72 }); sh.tick(t, a * .9);
      ch.arm(0, 1.0 + .5 * a, .5, 1.35).arm(1, 1.25 + Math.sin(t * 16) * .4 * a, .7, .9); h.position.y = -.4 + (.08 + Math.abs(Math.sin(t * 9)) * .07) * lift;
      h.setPose({ ...SIT, lean: .28, hx: -.25, hy: Math.sin(t * 2) * .06, aL: 1.9, aR: 1.9, eL: 1.7, eR: 1.7, zL: .1, zR: .1, wL: -.3, wR: -.3, kL: 1.5 - .8 * lift, kR: 1.5 - .8 * lift, tilt: bang(t, dur * .55, 20) * .15 }); h.stone({ smile: -.6, mouth: .25, brow: .5, tilt: .6, open: 1, lookY: .95 }, t + 2.2, { lid: .3, pupil: .85 });
      shot(cam, t, [V(-.75, 1.6, 4.3), V(0, 1.93, 0)], [V(-.3, 1.75, 3.8), V(0, 1.95, 0)], t / dur, { hand: .035, roll: -.05 + a * .03 });
      return { ...NIGHT, focus: 3.2, blur: .2, capY: .8 }; } };
  },
  // 3. And you really have not slept
  eyes() {
    const w = den(), { s, cam } = w, ch = chair(s), h = sitter(ch);
    w.sn.visible = false; E.rimLight(s, V(.5, .3, 3), '#fff0e2', .6); return { scene: s, cam, draw(t, dur, line) { w.tick(t + 6, .5); const tw = Math.max(0, Math.sin(t * 5)) * Math.sin(t * 43) * .1, wide = seg(t, dur * .5, dur * .62);
      ch.back.rotation.x = .2; ch.head.rotation.set(.3, .1, .12); ch.stone({ smile: -.5, brow: -.2, tilt: -.5, lookY: -1, lookX: -.2 }, t, { lid: .35, red: 0, pupil: .8 }); ch.rest(t);
      h.setPose({ ...SIT, lean: .06, hz: Math.sin(t * 1.6) * .07, hx: .02, hy: -.05, y: -.02 }); h.stone({ smile: lerp(.1, .55, wide), brow: .1 + .35 * wide, tilt: .3, open: 1, mouth: .16 * wide, lookX: Math.sin(t * 9) * .3 * (1 - wide) }, t, { lid: [lerp(.42, .06, wide) + tw, lerp(.55, .2, wide)], pupil: [lerp(1, .5, wide), .95] });
      shot(cam, t, [V(.16, 1.75, 2.5), V(0, 1.62, .1)], [V(-.04, 1.68, 1.82), V(-.01, 1.62, .1)], t / dur, { hand: .012, roll: Math.sin(t * 1.4) * .04 });
      return { ...NIGHT, focus: lerp(2.1, 1.45, ease(t / dur)), blur: .5, ca: .02 + .02 * wide, capY: .8 }; } };
  },
  // 4. Even the mouse has had enough: takes the blanket and leaves
  mouse() {
    const s = new THREE.Scene(), cam = E.camera(42), g = new THREE.Group(), r = rng(4); s.background = C('#2a1a5c'); const bg = E.box(30, 20, .1, E.glow('#4a2a86', .8), 0, 4, -11, s); bg.castShadow = false;
    for (let i = 0; i < 9; i++) E.box(1.95, .2, 9, C('#d9965c').multiplyScalar(.9 + r() * .2), -8 + i * 2, -.1, -.4, g); E.box(4.6, .16, 2.1, '#2c2648', -1.5, .08, -2.0, g); for (let i = 0; i < 9; i++) for (let j = 0; j < 4; j++) E.box(.42, .16, .42, (i * 3 + j) % 7 === 0 ? '#ff6fa8' : '#6a5fb0', -3.5 + i * .5, .22, -2.75 + j * .5, g); E.cyl(.62, .56, 1.3, 14, '#5db0ff', 1.75, .65, -2.3, g); E.mesh(new THREE.TorusGeometry(.33, .09, 6, 12), '#5db0ff', 2.4, .65, -2.3, g); s.add(E.bake(g, .04));
    for (let i = 0; i < 12; i++) { const b = E.ico(.16, 1, E.glow(['#ff5d73', '#ffd23f', '#5dffa8', '#5db0ff'][i % 4], 2.4), -3.4 + i * .62, 3.75 - Math.abs(Math.sin(i * .9)) * .35, -7, s); b.castShadow = false; }
    const h = hero(s, 0, -4.6, 0); h.scale.setScalar(3.5); h.position.y = -3.35; const m = new DeskMouse(); s.add(m); const st = new THREE.Group(); st.position.set(.1, .6, -.36); st.rotation.set(-.6, 0, -.12); m.body.add(st); E.cyl(.018, .018, .72, 5, '#a8623c', 0, 0, 0, st); E.mesh(E.jitter(new THREE.IcosahedronGeometry(.15, 1), .04, 4), '#ff5d73', 0, .36, 0, st);
    const dust = E.splash(50, { col: '#ffe0b8', size: .03, radius: .1, up: .9, out: 1.0 }); s.add(dust);
    E.sunLight(s, V(-.5, 1, .6), '#ffe0c8', 1.7, { target: V(0, 0, 0), area: 5 }); E.ambient(s, '#a89cff', '#a8506a', 1.2); E.rimLight(s, V(.4, .8, 4), '#d8f2ff', 1.2); E.rimLight(s, V(2, 1.5, -3), '#ff8ac8', 2);
    return { scene: s, cam, draw(t, dur, line) { const go = line.word('сь') || dur * .72, u = Math.max(0, t - go), tk = line.word('забрала') || go - 1.1, turn = seg(t, tk - .1, tk + .35), a = line.talk(t);
      const x = -.3 + .22 * seg(t, tk, go) + 5.5 * u * u + 1.2 * u; m.position.set(x, 0, .35 - .1 * u); m.rotation.y = lerp(.12, 1.95, turn) - .75 * Math.min(1, u * 8); m.step(t, seg(t, .6, .9) * .7 + 1.2 * Math.min(1, u * 4), 13 + 8 * Math.min(1, u * 3)); m.body.rotation.x = -.18 * Math.min(1, u * 6); m.cape.rotation.z = Math.sin(t * 9) * .03;
      m.stone({ ...RAGE, mouth: .1 + .8 * a * (1 - turn * .5), lookX: -.5 * (1 - turn) - .9 * turn, lookY: .5 }, t + .7, { lid: .2, red: 0, pupil: .8 }); m.cap.rotation.z = .25 + Math.sin(t * 11) * .08; dust.position.set(.1, .05, .3); dust.tick(t, go + .03);
      h.stone({ ...mood.sad, brow: .5, open: 1.05, lookY: -.95, lookX: clamp(x * .7, -.3, 1) }, t + 1, { lid: .22, pupil: .9 }); h.setPose(add(pose.idle(t), { hz: Math.sin(t) * .04, hx: .1 }));
      shot(cam, t, [V(.25, 1.25, 4.6), V(0, .78, 0)], [V(.1, 1.05, 3.9), V(.12, .72, 0)], t / dur, { hand: .012 });
      return { ...NIGHT, fogD: .012, focus: 3.7, blur: .22, capY: .8 }; } };
  },
  // 5. The window is open. You: PearMind, close the window!
  draft() {
    const w = den(), { s, cam } = w, ch = chair(s, .42, 0, -.12), h = sitter(ch);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 2, 1); const l2 = line(1), go = seg(t, l2 - .15, l2 + .15), a = line.talk(t);
      ch.back.rotation.x = .06 + Math.sin(t * 31) * .008; ch.head.rotation.set(.12, -.25 * (1 - go) + .1 * go, Math.sin(t * 29) * .015); ch.stone({ smile: -.7, mouth: .18, brow: .2, tilt: .4, lookX: -.7 * (1 - go), lookY: -.6 * go }, t + 1.3, { lid: .3, red: 0, pupil: .85 }); ch.arm(0, .9, -.25, 1.9).arm(1, .9, -.25, 1.9);
      h.setPose(mix({ ...pose.shiver(t), ...SIT, y: 0, hy: -.3 }, { ...SIT, lean: .22, hx: -.12 - a * .08, aL: 2.1, aR: 2.1, zL: .12, zR: .12, eL: 1.62, eR: 1.62, wL: -.12, wR: -.12, y: a * .03 }, go)); h.stone(mixMood({ smile: -.8, mouth: .12, brow: .3, tilt: .6, lookX: -.8 }, { smile: -.1, mouth: .15 + a * .95, brow: -.1, tilt: -.2, open: 1.1 }, go), t + .6, { lid: lerp(.45, .16, go), pupil: .9 });
      shot(cam, t, [V(-.35, 1.95, 5.5), V(-.12, 1.82, 0)], [V(.1, 1.78, 4.4), V(.12, 1.76, 0)], seg(t, .1, l2 + .6), { hand: .02 });
      return { ...NIGHT, focus: cam.position.z - .1, blur: .12, capY: .8 }; } };
  },
  // 6. Done, he says. All forty of them
  promo() {
    const s = new THREE.Scene(), cam = E.camera(42), g = new THREE.Group(); s.background = C('#1a1440'); const bg = E.box(16, 12, .1, E.glow('#3a2a86', .75), 0, 3, -5, s); bg.castShadow = false; E.box(9, .16, 4, '#d9965c', 0, .82, .6, g); for (const [x, c] of [[-1.25, '#ff5d73'], [1.35, '#5db0ff']]) E.cyl(.13, .12, .3, 10, c, x, 1.05, -.1, g); s.add(E.bake(g, .04));
    const mo = E.monitor(2.35, 1.5, '#0f3d2b'); mo.position.set(0, 2.3, -.7); s.add(mo); const sg = E.sign('40 / 40', { w: 1.12, h: .45, bg: '#0f3d2b', ink: '#7dffa0', size: .8 }); sg.material = new THREE.MeshBasicMaterial({ map: sg.material.map }); sg.position.set(.44, 2.46, -.63); s.add(sg);
    const st = new E.WindowStorm({ n: 40, w: 2.5, h: 2.1, d: 1.2 }); st.position.set(0, 2.25, .15); s.add(st); const p = new Pear({ size: 1.05, eyes: 1.12 }); p.position.set(-.27, .9, 1.25); s.add(p); const sn = E.gust(60, V(2.6, 3.0, -.5), V(-1.6, 1.0, 2.6), { size: .02 }); s.add(sn);
    for (let i = 0; i < 9; i++) { const b = E.ico(.07, 1, E.glow(['#ff5d73', '#ffd23f', '#5dffa8', '#5db0ff'][i % 4], 2.4), -2.4 + i * .6, 4.15 - Math.sin(i * .9) * .2, -2.5, s); b.castShadow = false; }
    E.sunLight(s, V(-.5, 1, .9), '#fff0dc', 1.9, { target: V(0, 1, 0), area: 4 }); E.ambient(s, '#b8b0ff', '#8a4a86', 1.25); E.rimLight(s, V(2, .8, -2), '#ff8ae0', 2.2); E.rimLight(s, V(-2.2, .8, -2), '#7dffea', 2.2); E.rimLight(s, V(.2, .5, 4), '#ffffff', .7);
    return { scene: s, cam, draw(t, dur, line) { const z = line.word('закрыл') || .7, l2 = line.word('сорок') || z + .8, k = clamp((t - z + .18) / (l2 - z + .2)), a = line.talk(t), pa = t > z - .1 ? a : 0, done = seg(t, l2 - .02, l2 + .25);
      st.close(Math.min(1, k * 1.02), t); st.visible = k < .999; sg.visible = done > .05; sg.scale.setScalar(Math.max(.01, back(done))); sn.tick(t, .8);
      const hop = Math.max(seg(t, z, z + .15) * (1 - seg(t, z + .5, z + .8)), done * (1 - seg(t, l2 + .7, l2 + 1.1))); p.hop(t, hop, 7); p.rotation.y = Math.sin(t * 2.1) * .12; p.body.rotation.z = Math.sin(t * 3) * .04; p.leaf.rotation.z = .5 + .75 * seg(t, z - .1, z + .1) * (1 - seg(t, z + .5, z + .75)) + Math.sin(t * 9) * .06; // salutes with the leaf
      p.stone({ smile: .95, mouth: .1 + pa * .85, brow: .35 + .3 * done, lookY: .1, blush: .5 }, t + 1.2, { lid: [.02, lerp(.1, .4, done)], red: 0, pupil: [.8, .95] });
      shot(cam, t, [V(.35, 1.95, 5.6), V(0, 1.72, 0)], [V(-.1, 1.75, 4.6), V(0, 1.55, .2)], seg(t, 0, dur * .9), { hand: .012 });
      return { ...NIGHT, fog: '#2a2470', focus: cam.position.z - 1.1, blur: .1, ex: 1.12, capY: .8, ad: seg(t, .12, .5) }; } };
  },
  // 7. Through the real one climbs a sheep. An angry one
  sheep() {
    const w = den(), { s, cam } = w, q = new Sheep({ size: 1.05 }); s.add(q); E.rimLight(s, V(-.4, .5, 3), '#ffe2d0', .8);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 5, 1.1); const up = back(seg(t, .35, .8)), lean = seg(t, 1.0, 1.6), mad = seg(t, dur * .6, dur * .72), a = line.talk(t);
      q.position.set(WX + Math.sin(t * 11) * .025 * (1 - mad), lerp(-.15, .72, up) + bang(t, .8, 15) * .05, lerp(-2.35, -1.72, lean)); q.body.rotation.x = .28 * lean; q.head.rotation.set(-.1 - .1 * mad, .22 * mad, Math.sin(t * 9) * .05 * (1 - mad)); q.arm(0, 1.2 + .25 * lean, .25).arm(1, 1.2 + .25 * lean + Math.max(0, Math.sin(t * 8)) * .3 * (1 - mad), .25);
      q.stone(mixMood({ smile: -.3, mouth: .3, brow: .4, open: 1.1, lookX: .3 }, { ...RAGE, mouth: .12, lookX: .4 }, mad), t + .5, { lid: lerp(.05, .3, mad), red: 0, pupil: lerp(.8, .7, mad) });
      shot(cam, t, [V(.15, 2.0, 2.9), V(-.62, 2.12, -1.4)], [V(-.4, 2.2, 1.35), V(-.74, 2.2, -1.4)], seg(t, .3, dur * .75), { hand: .02, roll: .04 * mad });
      return { ...NIGHT, focus: cam.position.z + 1.25, blur: .25, capY: .8 }; } };
  },
  // 8. I have been jumping over the fence for three nights
  jump() {
    const s = new THREE.Scene(), cam = E.camera(42), g = new THREE.Group(), sk = E.sky('#0c1a5c', '#2f5ab0', '#8ad0d8', { sun: V(.25, .42, -1), sunCol: '#fff4d0', disc: .9965, stars: 1.6, glowK: .5 }); s.add(sk); const hill = (x, z) => Math.sin(x * .35 + 1) * .25 - (x * x + z * z) * .006; const te = E.terrain(44, 44, (x, z) => hill(x, z) - .02, '#3fae7a', '#2f8f78', 5); s.add(te);
    const fn = new THREE.Group(); fn.rotation.y = .98; fn.position.y = hill(0, 0); g.add(fn); for (const z of [-1.05, -.35, .35, 1.05]) E.box(.13, 1.08, .14, '#f0c890', 0, .54, z, fn); for (const y of [.4, .8]) E.box(.07, .15, 2.5, '#ffe9d2', .06, y, 0, fn); for (const [x, z, k] of [[-3.2, -5, 2.4], [3.4, -6, 3], [-5.4, -8, 3.4], [5.8, -9, 3.4]]) { const q = E.tree(x * 3 + 20, { h: k, leaf: '#2a8a86', kind: 'pine' }); q.position.set(x, hill(x, z), z); g.add(q); } s.add(g);
    const post = new THREE.Group(); post.position.set(0, hill(0, -1.5), -1.5); s.add(post); E.box(.12, 3.3, .12, '#a8623c', -.72, 1.6, 0, post); E.box(.12, 3.3, .12, '#a8623c', .72, 1.6, 0, post); const sg = E.sign('ПОСЧИТАНО: 0', { w: 1.9, h: .52, size: .56, bg: '#8a4a2e' }); sg.material = new THREE.MeshBasicMaterial({ map: sg.material.map }); sg.position.set(0, 3.2, .07); post.add(sg); E.box(1.98, .6, .08, '#c47a48', 0, 3.2, 0, post);
    const q = new Sheep({ four: true, size: .98 }); s.add(q); const sw = E.drips(12, .4); q.head.add(sw); const gr = E.grass(500, rr => { const x = (rr() - .5) * 9, z = (rr() - .6) * 8; return Math.abs(x) < .3 && Math.abs(z) < 1.2 ? null : [x, hill(x, z) - .02, z, .5 + rr() * .5]; }, '#5fd08a', '#2f9a78', 3); s.add(gr); const mo = E.motes(50, [6, 3, 4], { col: '#fff4c0', k: 2.4, size: .018, rise: .12 }); s.add(mo);
    E.sunLight(s, V(-.4, .9, .8), '#d4dcff', 1.9, { target: V(0, .5, 0), area: 5 }); E.ambient(s, '#a8c4ff', '#3a7a78', 1.4); E.rimLight(s, V(.3, .8, 4), '#fff0dc', 1.0);
    return { scene: s, cam, draw(t, dur, line) { sk.u.time.value = t; gr.time.value = t; mo.tick(t); sw.tick(t); const P = .95, n = Math.floor((t + .3) / P), u = ((t + .3) / P) % 1, dir = n % 2 ? -1 : 1, x = dir * lerp(-.92, .92, u), hop = Math.max(0, 1 - (x / .8) ** 2), y = hill(x, 0) + .92 * hop; q.position.set(x, y, 0); q.rotation.set(0, dir * lerp(1.05, .5, Math.max(0, 1 - u * 6) + Math.max(0, u * 6 - 5)), 0); q.run(t, hop > .05 ? .25 : 1, 12); q.body.rotation.x = -.35 * (x * dir < 0 ? hop : -hop) * .9; q.legs.forEach((l, i) => { if (hop > .05) l.rotation.x = i < 2 ? -1.0 * hop : 1.0 * hop; });
      q.stone({ smile: -.5, mouth: .25 + .7 * line.talk(t), brow: -.2, tilt: -.5, open: 1.05, lookX: -.3 * dir }, t + .8, { lid: .2, red: 0, pupil: .8 }); sg.rotation.z = Math.sin(t * 3) * .02;
      shot(cam, t, [V(.3, 1.75, 6.1), V(0, 1.72, 0)], [V(-.15, 1.6, 5.6), V(0, 1.7, 0)], t / dur, { hand: .025 });
      return { fog: '#3a78b0', fogSun: '#bfe8ff', fogD: .02, fogH: .03, skyFog: .4, sun: V(.25, .42, -1), bloom: .22, bloomTh: .9, ex: 1.15, sat: 1.15, lift: '#06143a', vig: .38, focus: 5, blur: .12, capY: .8 }; } };
  },
  // 9. Why the hell are you not counting me?!
  angry() {
    const w = den({ desk: false }), { s, cam } = w, q = new Sheep({ size: 1.05 }), two = [new Sheep({ size: .95, seed: 5, face: '#5a5f86' }), new Sheep({ size: .95, seed: 8, face: '#7a5060' })], sh = E.shout(9, .55); s.add(q, ...two); q.head.add(sh); sh.position.z = .2; E.rimLight(s, V(-.3, .5, 3), '#ffe2d0', .6);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 9, 1); const a = line.talk(t), poke = Math.abs(Math.sin(t * 8)) * a;
      q.position.set(.08, Math.abs(Math.sin(t * 8)) * .05 * a, .7); q.rotation.y = -.05; q.body.rotation.set(.12 + a * .1, 0, Math.sin(t * 5) * .04); q.arm(0, 1.35 + poke * .35, .1).arm(1, .15, .75); q.head.rotation.set(.02 - a * .08, 0, Math.sin(t * 6) * .06); q.stone({ ...RAGE, mouth: .08 + a * .95 }, t + 1, { lid: [.12, .26], red: 0, pupil: .7 }); sh.tick(t, a * .8);
      two.forEach((o, i) => { o.position.set(WX + (i ? .33 : -.33), .7 + Math.sin(t * 7 + i * 2) * .03, -2.05); o.head.rotation.x = Math.sin(t * 9 + i) * .16; o.arm(0, 1.3, .1).arm(1, 1.3, .1); o.stone({ ...RAGE, mouth: .1 }, t + i, { lid: .3, red: 0 }); });
      shot(cam, t, [V(.4, 1.55, 4.3), V(-.05, 1.5, .5)], [V(.0, 1.45, 3.1), V(0, 1.48, .6)], t / dur, { hand: .035, roll: a * .03 });
      return { ...NIGHT, focus: cam.position.z - .85, blur: .25, capY: .8 }; } };
  },
  // 10. You count: one... two... three...
  count() {
    const w = den({ wind: .4 }), { s, cam } = w, ch = chair(s), h = sitter(ch), lam = [0, 1, 2].map(i => { const q = new Sheep({ four: true, size: .42, seed: 4 + i, face: ['#6a4f74', '#5a5f86', '#7a5060'][i] }); s.add(q); return q; });
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 12, .35); const T = [line.word('одна') || .8, line(1), line(2)], z = seg(t, T[1], T[2] + .5);
      lam.forEach((q, i) => { const u = (t - T[i] + .35) / .95, x = lerp(1.7, -1.7, u), hop = Math.max(0, 1 - (x / .8) ** 2); q.visible = u > -.1 && u < 1.1; q.position.set(x, .93 + .52 * hop, 1.35); q.rotation.y = -1.0; q.run(t, hop > .05 ? .2 : 1, 14); q.legs.forEach((l, j) => { if (hop > .05) l.rotation.x = j < 2 ? -.9 * hop : .9 * hop; }); q.body.rotation.x = (x > 0 ? -.3 : .3) * hop; q.stone({ smile: .9, mouth: .4, brow: .3 }, t + i, { lid: .05, red: 0 }); });
      const nod = Math.sin(t * 2.2) * .05; ch.back.rotation.x = .05; ch.head.rotation.set(.1 + .3 * z, 0, .06 * z); ch.stone({ smile: lerp(-.2, .3, z), brow: .1, tilt: .2, lookY: -.5 }, t, { lid: lerp(.3, .97, z), red: 0 }); ch.rest(t);
      h.setPose({ ...SIT, lean: .05 + .1 * z, hx: .3 * z + nod, hz: .2 * z, aL: .75, aR: .75, eL: 1.0, eR: 1.0, y: -.02 }); h.stone({ smile: lerp(-.1, .45, z), brow: .2, tilt: .35, mouth: .12 + .5 * line.talk(t), lookX: Math.sin(t * 3) * .4, lookY: -.4 }, t, { lid: [lerp(.45, .97, z), lerp(.55, .97, z)], red: lerp(1, .5, z) });
      shot(cam, t, [V(.15, 1.85, 5.0), V(0, 1.72, 0)], [V(-.05, 1.78, 4.4), V(0, 1.7, 0)], t / dur, { hand: .012, roll: Math.sin(t * 1.1) * .02 });
      return { ...NIGHT, focus: cam.position.z - .1, blur: .1, sat: lerp(1.18, 1.05, z), capY: .8 }; } };
  },
  // 11. And that is it: asleep right on the sheep
  out() {
    const w = den({ dawn: true, desk: false, wind: .2 }), { s, cam } = w, q = new Sheep({ four: true, size: 1.45 }), h = hero(s, -.1, .3, .12), m = new DeskMouse(); s.add(q, m); const rug = E.cyl(1.75, 1.75, .03, 22, '#4fb8b0', 0, .01, .6, s); rug.scale.z = .75; rug.castShadow = false;
    const bl = new THREE.Group(); s.add(bl); const cols = ['#ff7a59', '#ffd23f', '#38b8a0', '#7b6cf0']; for (let i = 0; i < 5; i++) for (let j = 0; j < 4; j++) { const c = E.mesh(E.jitter(new THREE.BoxGeometry(.27, .06, .25, 2, 1, 2), .03, i * 5 + j), cols[(i + j) % 4], (i - 2) * .25, 0, (j - 1.5) * .23, bl); c.position.y = .1 * Math.cos((i - 2) * .62); c.rotation.z = -(i - 2) * .24; }
    const Z = [0, 1, 2].map(() => { const z = new THREE.Group(), zm = E.glow('#ffffff', 1.3); E.box(.2, .04, .03, zm, 0, .09, 0, z); E.box(.2, .04, .03, zm, 0, -.09, 0, z); E.box(.24, .04, .03, zm, 0, 0, 0, z).rotation.z = .75; z.traverse(o => { o.castShadow = false; }); s.add(z); return z; }); const mo = E.motes(60, [4, 3, 2], { col: '#fff0b8', k: 2.4, size: .014, rise: .08 }); s.add(mo);
    return { scene: s, cam, draw(t, dur) { w.tick(t, .15); mo.tick(t); const br = Math.sin(t * 2.3), fall = back(seg(t, 0, .4)); q.position.set(-.05, -.3, -.78); q.rotation.y = 1.05; q.legs.forEach(l => { l.visible = false; }); q.body.scale.setScalar(1 + br * .012); q.head.rotation.set(.1 + br * .02, -.7, .1); q.stone({ smile: .9, brow: .3, blush: .6 }, t, { lid: .97, red: 0 });
      h.position.y = lerp(.25, .06, fall); h.setPose({ y: -.5, lean: -.42 + br * .012, lL: 1.35, lR: 1.5, kL: .55, kR: .8, oL: .2, oR: .16, aL: .35, aR: .3, zL: .55, zR: .5, eL: .5, eR: .7, hx: -.12, hz: .3, hy: .1 }); h.stone({ smile: .55, mouth: .22 + .14 * (br * .5 + .5), brow: .25, tilt: .2, blush: .5 }, t, { lid: .97, red: 0 });
      bl.position.set(-.08, .52 + br * .012, .78); bl.rotation.set(.42, .1, 0); bl.scale.setScalar(Math.max(.01, back(seg(t, .5, .9)))); m.position.set(.72, 0, 1.05); m.rotation.y = -.45; m.stone({ smile: .8, brow: .3 }, t, { lid: .97, red: 0 }); m.body.scale.y = 1 + br * .02; m.cape.visible = false;
      Z.forEach((z, i) => { const u = (t * .42 + i / 3) % 1; z.position.set(.12 + u * .5 + Math.sin(u * 7) * .06, 1.35 + u * 1.25, .5); z.scale.setScalar(Math.max(.01, (.5 + u * .9) * Math.sin(Math.PI * Math.min(1, u * 1.15)))); z.rotation.z = Math.sin(t * 2 + i) * .2; });
      shot(cam, t, [V(.6, 2.6, 5.6), V(.02, 1.0, 0)], [V(.1, 2.1, 4.9), V(.0, 1.02, .1)], t / dur, { hand: .008 });
      return { ...DAWN, focus: cam.position.distanceTo(V(-.1, .9, .4)), blur: .15, rays: .16, rayPos: V(WX, 2.5, -5), rayCol: '#ffd9a0', capY: .82 }; } };
  },
  // 12. The chair whispers to everybody: quiet
  hush() {
    const w = den({ dawn: true, desk: false, wind: .2 }), { s, cam } = w, ch = chair(s, .1, .2, -.05), two = [new Sheep({ size: .95, seed: 5, face: '#5a5f86' }), new Sheep({ size: .95, seed: 8, face: '#7a5060' })]; s.add(...two);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 3, .15); const a = line.talk(t), in_ = seg(t, .2, .8), hu = line.word('тихо') || dur * .4, f = seg(t, hu - .3, hu); ch.back.rotation.x = .12 + .16 * in_; ch.head.rotation.set(.0, Math.sin(t * 1.7) * .22 * (1 - f), .1 * f); ch.stone({ smile: .1, mouth: .08 + a * .5, brow: .3, tilt: -.1, lookX: Math.sin(t * 2.4) * .8 * (1 - f) }, t + .8, { lid: [.1, .3], red: 0, pupil: .9 });
      ch.arm(0, .3, .1, 1.2).arm(1, lerp(.4, 1.95, f), lerp(.1, .5, f), lerp(1.2, 1.0, f)); ch.arms[1].scale.setScalar(lerp(1, 1.4, f)); two.forEach((o, i) => { o.position.set(WX + (i ? .33 : -.33), .7 - .75 * seg(t, hu + .1 + i * .15, hu + .4 + i * .15), -2.05); o.arm(0, 1.3, .1).arm(1, 1.3, .1); o.stone({ smile: .1, brow: .7, open: 1.2, mouth: .1 }, t + i, { lid: .02, red: 0, pupil: .8 }); });
      shot(cam, t, [V(-.3, 2.2, 4.8), V(-.1, 2.0, 0)], [V(.02, 2.15, 4.0), V(.06, 2.05, .2)], seg(t, 0, dur * .8), { hand: .01 });
      return { ...DAWN, focus: cam.position.z - .5, blur: .25, capY: .8 }; } };
  },
  // 13. And when are you going to bed tonight?
  ask() {
    const w = den({ desk: false, wind: .3 }), { s, cam } = w, ch = chair(s, .12, -.35, -.05), q = new Sheep({ size: .9 }), p = new Pear({ size: .8, eyes: 1.12 }), m = new DeskMouse(); q.position.set(-.72, 0, .35); q.rotation.y = .22; p.position.set(0, .1, .16); ch.seat.add(p); m.visible = false; s.add(q);
    return { scene: s, cam, draw(t, dur, line) { w.tick(t + 15, .3); const a = line.talk(t), n = Math.sin(t * 2.1), wk = t > dur - 1.1 && t < dur - .45; ch.back.rotation.x = .1; ch.head.rotation.set(.12, n * .05, .08); ch.stone({ smile: .5, mouth: .05 + a * .7, brow: .35, tilt: -.1, lookY: -.3 }, t + .5, { lid: [.05, .32], red: 0, pupil: .9 }); ch.arm(0, .3, .1, 1.2).arm(1, 1.1 + .15 * n, .3, .7);
      q.head.rotation.z = -.12 + n * .04; q.arm(0, .1, .7).arm(1, .1, .7); q.stone({ smile: -.2, brow: .1, tilt: -.4, lookX: .1 }, t + 2, { lid: [.35, .1], red: 0, pupil: .85 }); m.step(t, .15, 5); m.stone({ smile: .3, brow: .2 }, t + 1, { lid: .5, red: 0 });
      p.hop(t, .5 * seg(t, .3, .6), 4.5); p.stone({ smile: .95, mouth: .45, brow: .3, blush: .5 }, t + 1.7, { lid: [.04, wk ? .97 : .15], red: 0, pupil: [.85, .95] });
      shot(cam, t, [V(.25, 2.0, 6.2), V(.04, 1.72, 0)], [V(-.05, 1.9, 5.6), V(.04, 1.72, 0)], t / dur, { hand: .01 });
      return { ...NIGHT, focus: cam.position.z - .4, blur: .1, capY: .8, ad: seg(t, dur * .4, dur * .4 + .35), adText: { y: .135 } }; } };
  },
};
