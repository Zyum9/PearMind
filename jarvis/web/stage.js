/* Живая фигура: следит за состоянием программы, курсором и голосом и решает, когда рисовать. */
import { Sculpture } from './sculpture.js';

const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const FLOOR = .985 + .08;
const MODES = {                                       // яркость сверх обычной и «мысль»
  ready: [0, 0], waiting_wake: [.05, 0], listening: [.30, 0], transcribing: [.22, .5], thinking: [.30, 1], speaking: [.34, 0], working: [.28, .8], offline: [-.4, 0], boot: [.1, 0],
};

const OWNERS = ['startup', 'routine', 'focus', 'health'];      // кто главнее, когда косточками хотят светить сразу несколько
const IDLE = ['ready', 'offline', 'waiting_wake'];

export class Stage {
  constructor(canvas, slot) {
    this.cv = canvas; this.look = null; this.shape = 'pear'; this.mode = 'boot'; this.alive = true; this.motion = true; this.quality = 1; this.fine = true; this.slow = 0; this.frames = 0;
    this.t = 0; this.s = { level: 0, glow: 0, spin: 0, yaw: .16, pitch: .06, orbit: 0, turn: 0, swing: .10, vswing: 0, seeds: [0, 0, 0, 0, 0] };
    this.owners = new Map(); this.lit = [0, 0, 0, 0, 0]; this.mic = this.out = 0; this.outAt = -1e9; this.px = .5; this.py = .5; this.drag = 0; this.vdrag = 0; this.hover = 0; this.busyUntil = 0; this.last = 0;
    this.canDraw = false; this.build();
    canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); this.fail(); });
    canvas.addEventListener('webglcontextrestored', () => { this.shown = false; this.build(); this.wake(1200); });      // видеокарта вернулась: прежние сетки и шейдеры пропали, собираем заново
    this.calm = matchMedia('(prefers-reduced-motion: reduce)'); this.calm.addEventListener('change', () => this.wake());
    this.seen = new ResizeObserver(() => this.wake()); this.slot = slot;
    addEventListener('resize', () => this.wake());
    addEventListener('pointermove', e => { if (this.still) return; this.px = e.clientX / innerWidth; this.py = e.clientY / innerHeight; this.wake(900); }, { passive: true });
    document.addEventListener('visibilitychange', () => this.wake());
    this.frame = this.frame.bind(this); requestAnimationFrame(this.frame);
  }
  build() {
    try {
      this.art = new Sculpture(this.cv); this.canDraw = true;
      const gl = this.art.gl, info = gl.getExtension('WEBGL_debug_renderer_info'), name = info ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) : '';
      this.software = /swiftshader|basic render|llvmpipe|softpipe/i.test(name);      // без видеокарты живая фигура заняла бы весь процессор
    } catch (e) { console.warn('фигура:', e.message); }
    if (/[?&]live\b/.test(location.search)) this.software = false;
  }
  fail() { if (!this.canDraw) return; this.canDraw = this.shown = false; this.onfail && this.onfail(); }
  /* место фигуры: каркас окна пересобирается, и следить надо за новым элементом */
  get slot() { return this.box; }
  set slot(el) { if (el === this.box) return; if (this.box) this.seen.unobserve(this.box); this.box = el; this.seen.observe(el); this.wake(); }
  get still() { return !this.motion || this.software || this.calm.matches; }
  wake(ms = 700) { this.busyUntil = Math.max(this.busyUntil, performance.now() + ms); this.dirty = true; }
  setLook(look, shape) { if (this.broken && this.broken !== look.field + look.kind + shape) { this.broken = ''; this.canDraw = true; } this.look = look; this.shape = shape; if (!this.fine) { this.fine = true; this.quality = 1; this.slow = this.frames = 0; } this.wake(1200); }
  setMode(mode) { if (mode !== this.mode) { this.mode = mode; if (mode === 'listening') this.s.vswing += .5; this.wake(1500); } }
  /* косточки: у каждого хозяина свои значения (5 чисел от 0 до 1), горят у самого главного; null — больше не нужны */
  lamps(owner, values) {
    if (values) this.owners.set(owner, [0, 1, 2, 3, 4].map(i => clamp(+values[i] || 0, 0, 1))); else this.owners.delete(owner);
    const top = OWNERS.find(o => this.owners.has(o)); this.lit = top ? this.owners.get(top) : [0, 0, 0, 0, 0]; this.wake(1500);
  }
  setLamps(l) { this.lamps('health', l); }
  nudge(dir) { if (!this.still) { this.vdrag -= dir * .016; this.s.vswing -= dir * .22; this.wake(1800); } }     // смена страницы слегка поворачивает фигуру
  /* поворот мышью: возвращает true, если это было вращение, а не нажатие */
  grab(e, el) {
    let x = e.clientX, far = 0, v = 0; el.setPointerCapture(e.pointerId);
    const move = m => { const d = m.clientX - x; x = m.clientX; far += Math.abs(d); v = d * .011; this.drag += v; this.s.vswing += d * .012; this.wake(1500); };
    return new Promise(done => { const up = () => { el.removeEventListener('pointermove', move); el.removeEventListener('pointerup', up); el.removeEventListener('pointercancel', up); this.vdrag = v; done(far > 6); }; el.addEventListener('pointermove', move); el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up); });
  }
  place(w, h, dpr) {                                  // место фигуры в пикселях холста
    const r = this.slot.getBoundingClientRect(), k = { pear: 1, sphere: 1.12, core: 1.06 }[this.shape];
    const foot = Math.min(58, r.height * .17), unit = Math.max(20, Math.min((r.height - foot) / 2.44, r.width / 1.82)) * k;      // foot — место под отражение
    return { unit: unit * dpr, x: (r.left + r.width / 2 - (this.shape === 'pear' ? unit * .09 : 0)) * dpr, y: (r.bottom - foot - FLOOR * unit) * dpr };
  }
  step(dt) {
    const s = this.s, L = this.look, [more, spin] = MODES[this.mode] || MODES.ready, ease = r => 1 - Math.exp(-dt * r);
    this.t += dt;
    let voice = 0;
    if (this.mode === 'listening') voice = clamp(this.mic * 1.5, 0, 1);
    else if (this.mode === 'speaking' && performance.now() - this.outAt < 1500) voice = clamp(this.out * 1.4, 0, 1);      // настоящая громкость голоса, если программа её знает
    else if (this.mode === 'speaking') { const t = this.t; voice = clamp(.30 + .30 * Math.sin(t * 9.1) * Math.sin(t * 3.7 + 1) + .22 * Math.sin(t * 17.3 + 2) * Math.sin(t * 2.3), 0, 1) * (Math.sin(t * 1.9) > -.86 ? 1 : .1); }
    s.level += (voice - s.level) * ease(voice > s.level ? 22 : 8);
    s.glow += ((L.idle || .55) + more + .10 * this.hover - s.glow) * ease(4); s.spin += (spin - s.spin) * ease(3);
    s.orbit += dt * (.22 + 2.0 * s.spin); s.turn += dt * (.30 + 1.5 * s.spin);
    this.drag += this.vdrag; this.vdrag *= Math.exp(-dt * 2.4); if (Math.abs(this.vdrag) < .0006) this.vdrag = 0;
    const home = Math.round(this.drag / (2 * Math.PI)) * 2 * Math.PI; if (!this.vdrag) this.drag += (home - this.drag) * ease(1.1);
    s.yaw += (.17 + (this.px - .55) * .42 + this.drag + .035 * Math.sin(this.t * .33) - s.yaw) * ease(5); s.pitch += (.06 + (this.py - .5) * .07 - s.pitch) * ease(4);
    s.vswing += (-9 * s.swing - .55 * s.vswing + s.level * 1.6 * Math.sin(this.t * 3)) * dt; s.swing = clamp(s.swing + s.vswing * dt, -.5, .5);
    for (let i = 0; i < 5; i++) s.seeds[i] += (this.lit[i] - s.seeds[i]) * ease(5);
    return Math.abs(this.vdrag) > 0 || Math.abs(this.drag - home) > .01;
  }
  paint() {
    if (!this.canDraw || !this.look || !this.slot.getClientRects().length) return false;      // фигура скрыта: рисовать нечего
    const dpr = Math.min(devicePixelRatio || 1, 2) * this.quality, w = Math.round(innerWidth * dpr), h = Math.round(innerHeight * dpr);
    if (this.cv.width !== w || this.cv.height !== h) { this.cv.width = w; this.cv.height = h; }
    const look = this.shape === 'pear' ? this.look : Object.assign({}, this.look, { shape: this.shape, hang: 0, ribbon: 0, float: 0, mirror: this.look.kind === 'holo' || this.look.kind === 'ascii' ? 0 : 1 });
    let ok = false;
    try {
      if (!this.art.prepare(look)) return false;
      ok = this.art.draw(look, Object.assign({ t: this.t, dpr, cell: 8.5, fine: this.fine && dpr < 1.8 }, this.s, this.place(w, h, dpr)));
    } catch (e) {                                     // шейдер не собрался: показываем готовый кадр, а не ту же ошибку каждый кадр
      if (this.art.gl.isContextLost()) return false; console.warn('фигура:', e.message); this.broken = this.look.field + this.look.kind + this.shape; this.fail(); return false;
    }
    if (ok && !this.shown) { this.shown = true; this.onready && this.onready(); }
    return ok;
  }
  settle() {                                          // спокойное положение без движения
    this.px = .55; this.py = .5; this.drag = this.vdrag = 0; for (let i = 0; i < 60; i++) this.step(.1);
    Object.assign(this.s, { orbit: .30, turn: .9, swing: 0, vswing: 0, level: this.mode === 'speaking' ? .25 : 0 }); this.t = 1;
  }
  frame(now) {
    if (!this.alive) return;
    requestAnimationFrame(this.frame);
    if (this.manual || this.asleep || document.hidden || !this.look || !this.canDraw) { this.last = now; return; }
    const active = !IDLE.includes(this.mode) || now < this.busyUntil || this.moving || !this.shown;
    if (this.still) {                                 // неподвижная фигура: кадр только при изменениях
      if (this.dirty || !this.shown) { this.settle(); if (this.paint()) this.dirty = false; }
      this.last = now; return;
    }
    if (!active && now - this.last < (now - this.busyUntil > 90000 ? 95 : 30)) return;   // в покое 30 кадров в секунду, после полутора минут тишины — 10
    const dt = clamp((now - this.last) / 1000, .001, .05); this.last = now;
    this.moving = this.step(dt); if (!this.paint()) return;
    // видеокарта не успевает: уменьшаем чёткость, а если и это не помогло — останавливаем фигуру
    this.avg = (this.avg || 16) * .92 + (active ? (now - (this.prev || now - 16)) : 16) * .08; this.prev = now;
    if (++this.frames > 50 && active) { if (this.avg > 42) { this.frames = 0; this.avg = 16; if (this.fine) this.fine = false; else if (this.quality > .5) this.quality -= .2; else if (++this.slow > 1) { this.software = true; this.dirty = true; } } }
  }
}
