/* PearMind: сборка окна, навигация, стили и связь с программой. */
import { call, connect } from './api.js';
import { h, add, fill, icon, btn, ibtn, toggle, menu, closeMenu, dialog, notice, pct, keep, composing } from './ui.js';
import { text, loadLang } from './text.js';
import { FEATURES, ready } from './features/index.js';
import { ORDER, resolve } from './styles.js';
import { Stage } from './stage.js';
import { PAGES, ask, clock, keyState } from './pages.js';

const root = document.documentElement, app = document.getElementById('app'), $ = s => document.querySelector(s);
const hub = new Map(), timers = new Set();
let S = null, t = k => k, page = null, current = 'chat', live = [], stage = null, linked = false, boot = null;

/* ---------- события ---------- */
const on = (types, fn) => { const ts = [types].flat(); for (const k of ts) { if (!hub.has(k)) hub.set(k, new Set()); hub.get(k).add(fn); } return () => ts.forEach(k => hub.get(k).delete(fn)); };
const emit = (type, m) => { for (const fn of [...(hub.get(type) || [])]) { try { fn(m || {}); } catch (e) { console.error(type, e); } } };
const fail = e => notice(e.offline ? t('offline') : e.message, { warn: true, closeLabel: t('close') });

const ctx = {
  get S() { return S; }, get t() { return t; }, skew: 0, call, words: l => text(l, S.name), on,
  run: (cmd, args) => call(cmd, args).then(r => r === null || r === undefined ? true : r, e => { fail(e); return false; }),
  must: (cmd, args) => call(cmd, args).catch(e => { fail(e); throw e; }),      // то же, но с отказом: выключатель вернётся назад
  async save(path, value) { try { const r = await call('set', { path, value }); S.settings[path] = r.value; saved(); return r.value; } catch (e) { fail(e); emit('settings', {}); throw e; } },
  get stage() { return stage; }, lamps: (owner, values) => stage && stage.lamps(owner, values),
  live: (types, fn) => live.push(on(types, fn)), every(ms, fn) { const i = setInterval(fn, ms); live.push(() => clearInterval(i)); }, go, collection,
};
for (const k of ['dragover', 'drop']) addEventListener(k, e => { if (!e.target.closest || !e.target.closest('input,textarea') || e.dataTransfer.types.includes('Files')) e.preventDefault(); });   // брошенный в окно файл не должен заменить страницу
addEventListener('unhandledrejection', e => { if (e.reason instanceof Error) e.preventDefault(); });   // текст ошибки уже показан сообщением
let savedAt; const saved = () => { const el = $('.saved'); if (!el) return; el.classList.add('on'); clearTimeout(savedAt); savedAt = setTimeout(() => el.classList.remove('on'), 1400); };

/* ---------- вид ---------- */
const wide = f => f.replace(/, *(system-ui|sans-serif|monospace)/, ', var(--cjk)$&');     // шрифты для иероглифов и деванагари — после латинских, до общего имени (см. --cjk в app.css)
function look() {
  const L = resolve(S.theme, { light: S.light, custom: S.custom }), u = L.ui, st = root.style;
  const vars = { field: u.field, raised: u.raised, raised2: u.raised2, ink: u.ink, muted: u.muted, accent: u.accent, 'on-accent': u.onAccent, danger: u.danger, ok: u.ok, warn: u.warn, face: wide(u.face), 'face-d': wide(u.disp), own: u.face.split(',')[0], fvs: u.fvs, 'fvs-d': u.fvsD, h1: u.h1, seed: L.look.seed || '#ffcf7a' };
  for (const k in vars) st.setProperty('--' + k, vars[k]);
  if (u.line) st.setProperty('--line', u.line); else st.removeProperty('--line');
  root.dataset.style = S.theme; root.dataset.tone = u.dark ? 'dark' : 'light'; st.colorScheme = u.dark ? 'dark' : 'light'; $('meta[name=theme-color]').content = u.field; $('meta[name=color-scheme]').content = u.dark ? 'dark' : 'light';
  const im = S.custom && S.custom.images || {}; for (const k of ['button', 'button_accent']) { if (im[k]) st.setProperty('--img-' + k, `url("${im[k]}")`); root.toggleAttribute('data-' + k.replace('_', '-'), !!im[k]); }
  document.title = S.title; if (stage) { const key = S.theme + figure() + S.light; if (key !== look.key) { const early = look.key === undefined; look.key = key; renew(!early); } stage.setLook(L.look, figure()); } call('window', { bg: u.field, fg: u.ink, dark: u.dark }).catch(() => {}); fit();
}
/* Пока видеокарта собирает материал, на месте фигуры стоит готовый кадр: тот же ракурс, тот же размер */
const stillUrl = (k, flat = '') => `/stills/${k}${k === 'win11' && S.light ? '-light' : ''}${flat}.webp`, stillAt = (p, s = p.unit / (560 / 3.02)) => `translate(${p.x - .765 * 960 * s}px, ${p.y - .545 * 560 * s}px) scale(${s})`;
function poster(on_) {
  let im = $('#poster'); if (!on_) { if (im) im.classList.remove('on'); return; } if (figure() !== 'pear' && stage.canDraw || S.settings.ui_left_hidden.includes('orb') || S.custom && S.custom.colors && S.custom.colors.field) return;
  if (!im) { im = h('img', { id: 'poster', alt: '' }); $('#scene').after(im); } const u = stillUrl(S.theme, '-flat'); if (!im.src.endsWith(u)) im.src = u; im.style.transform = stillAt(stage.place(innerWidth, innerHeight, 1)); im.classList.add('on'); poster.used = true;
}
const align = () => { const im = $('#poster.on'); if (im && stage.slot.getClientRects().length) im.style.transform = stillAt(stage.place(innerWidth, innerHeight, 1)); };
let late; function renew(now) { stage.shown = false; root.removeAttribute('data-alive'); clearTimeout(late); if (now || !stage.canDraw) poster(true); else late = setTimeout(() => { if (!stage.shown) poster(true); }, 600); }
const figure = () => { const f = S.settings.ui_orb; return f === 'auto' ? 'pear' : f; };

/* ---------- каркас ---------- */
const NAV_ICON = { chat: 'chat', myday: 'sun', templates: 'copy', history: 'book', auto: 'pointer', tools: 'tools', keys: 'key', voice: 'mic', style: 'person', system: 'gear' };
function frame() {
  const im = S.custom && S.custom.images || {}, nav = h('nav', { 'aria-label': S.name });
  let hits = []; const word = h('button', { type: 'button', class: 'word', 'aria-label': S.name, on: { click: () => { const now = Date.now(); hits = hits.filter(x => now - x < 4000).concat(now); if (hits.length >= 10) { hits = []; ctx.run('easter'); } else if (current !== 'chat') go('chat'); } } }, im.logo && h('img', { src: im.logo, alt: '' }), h('span', { text: S.name }));
  const langs = h('button', { type: 'button', class: 'plain-b', 'aria-haspopup': 'menu', title: t('language'), text: (S.languages.find(l => l[0] === S.settings.ui_lang) || S.languages[1])[1], on: { click: e => menu(e.currentTarget, S.languages.map(([k, n]) => ({ text: n, lang: k, on: k === S.settings.ui_lang, act: () => ctx.save('ui_lang', k) })), { align: 'right' }) } });
  const main = h('main', { class: 'page' }), slot = h('button', { type: 'button', class: 'figure', 'aria-label': t('talk') }), always = toggle(S.settings.always_listen, v => ctx.save('always_listen', v), t('always'));
  const aside = h('aside', { class: 'stage' }, slot, h('div', { class: 'state' }, h('p', { class: 'state-t', 'aria-live': 'polite' }), h('p', { class: 'state-h' })), h('label', { class: 'always' }, h('span', { text: t('always') }), always));
  fill(app, h('header', { class: 'bar' }, word, nav, h('div', { class: 'bar-e' }, h('span', { class: 'saved', text: t('saved') }), h('button', { type: 'button', class: 'plain-b quick', text: 'Ctrl K', title: t('palette_title'), 'aria-label': t('palette_open'), 'aria-keyshortcuts': 'Control+K', on: { click: () => dispatchEvent(new Event('palette')) } }), h('button', { type: 'button', class: 'plain-b', text: t('look'), on: { click: () => collection() } }), langs)), main, aside, h('footer', { class: 'foot' }));
  main.addEventListener('scroll', () => root.toggleAttribute('data-scrolled', main.scrollTop > 6), { passive: true });
  slot.addEventListener('pointerdown', async e => { if (e.button) return; delete slot.dataset.spun; const spun = stage && !stage.still && await stage.grab(e, slot); if (spun) slot.dataset.spun = '1'; });
  slot.addEventListener('click', () => { if (slot.dataset.spun) { delete slot.dataset.spun; return; } talk(); }); slot.addEventListener('pointerenter', () => { if (stage) { stage.hover = 1; stage.wake(); } }); slot.addEventListener('pointerleave', () => { if (stage) { stage.hover = 0; stage.wake(); } });
  frame.always = always; if (stage) stage.slot = slot; else { stage = new Stage($('#scene'), slot); stage.onready = () => { clearTimeout(late); root.setAttribute('data-alive', ''); poster(false); }; stage.onfail = () => renew(true); }
  tabs(nav); foot(); blocks(); state(); document.fonts.ready.then(() => { fit(); align(); });
}
/* скрытая в настройках страница занимает место в меню, только пока открыта */
const shownTab = k => k === current || !S.settings.ui_tabs_hidden.includes(k);
const room = new ResizeObserver(() => fit());
function tabs(nav = $('.bar nav')) {
  const more = h('button', { type: 'button', class: 'more', 'aria-haspopup': 'menu', 'aria-expanded': 'false', hidden: true, on: { click: () => menu(more, [...nav.querySelectorAll('[data-k]')].filter(b => b.hidden && shownTab(b.dataset.k)).map(({ dataset: { k } }) => ({ text: t(k), on: k === current, act: () => go(k) }))), keydown: e => { if (e.key === 'ArrowDown') { e.preventDefault(); more.click(); } } } }, icon('dots'), h('span', { text: t('more') }));
  fill(nav, S.settings.ui_tabs.map(k => h('button', { type: 'button', 'data-k': k, on: { click: () => go(k) } }, icon(NAV_ICON[k]), h('span', { text: t(k) }))), more, h('i', { class: 'mark', 'aria-hidden': 'true' }));
  room.disconnect(); room.observe(nav); fit();
}
function fit() {                                      // вкладки, которым не хватило места, уходят в «Ещё»
  const nav = $('.bar nav'); if (!nav || !nav.firstChild) return; const side = getComputedStyle(nav).flexDirection === 'column', all = [...nav.querySelectorAll('[data-k]')], bs = all.filter(b => shownTab(b.dataset.k)), more = nav.querySelector('.more'), quick = $('.quick'), need = () => bs.reduce((a, b) => a + b.offsetWidth, 0) > nav.clientWidth;
  quick.hidden = false; nav.classList.remove('tight');  all.forEach(b => { b.hidden = !bs.includes(b); }); more.hidden = true; if (!side && need()) quick.hidden = true;       // первой место уступает подсказка: Ctrl K работает и без неё, потом сжимаются промежутки
  if (!side && need()) { nav.classList.add('tight'); if (need()) nav.classList.remove('tight'); }
  if (!side) { let room = nav.clientWidth; const ws = bs.map(b => b.offsetWidth); if (ws.reduce((a, b) => a + b, 0) > room) { more.hidden = false; room -= more.offsetWidth; let sum = 0; bs.forEach((b, i) => { sum += ws[i]; b.hidden = sum > room; }); } } mark();
}
function mark() {
  const nav = $('.bar nav'); if (!nav) return; const b = nav.querySelector(`[data-k="${current}"]`), on = b && !b.hidden ? b : nav.querySelector('.more'), m = nav.querySelector('.mark'); nav.querySelectorAll('button').forEach(x => x.removeAttribute('aria-current')); on.setAttribute('aria-current', 'page');
  m.style.setProperty('--x', on.offsetLeft + 'px'); m.style.setProperty('--w', on.offsetWidth + 'px'); m.style.setProperty('--y', on.offsetTop + 'px'); m.style.setProperty('--h', on.offsetHeight + 'px');
}
function blocks() { const off = S.settings.ui_left_hidden; root.toggleAttribute('data-nofigure', off.includes('orb')); root.toggleAttribute('data-nostate', off.includes('controls')); if (stage) { stage.motion = S.settings.ui_motion !== 'off'; stage.wake(); } $('#scene').hidden = off.includes('orb'); }
function foot() {
  const off = S.settings.ui_left_hidden, meter = k => h('span', { class: 'meter', 'data-m': k }, h('span', { text: t(k) }), h('i'), h('b'));
  const make = { sys: () => [meter('cpu'), meter('ram')], cores: () => h('span', { class: 'cores' }), support: () => h('span', { class: 'made' }, S.birthday && S.theme !== 'birthday' && h('button', { type: 'button', class: 'link', text: t('congrats'), on: { click: () => ctx.run('link', { id: 'developer' }) } }), h('span', { text: t('made') }), h('button', { type: 'button', class: 'link', text: 'Telegram', on: { click: () => ctx.run('link', { id: 'telegram' }) } }), h('button', { type: 'button', class: 'link', text: 'Patreon', on: { click: () => ctx.run('link', { id: 'patreon' }) } })) };
  fill($('.foot'), S.settings.ui_left.filter(k => make[k] && !off.includes(k)).map(k => h('div', { class: 'f-' + k }, make[k]()))); stats(); cores();
}
function stats() { for (const m of document.querySelectorAll('.meter')) { const v = S.stats[m.dataset.m] || 0; m.children[1].style.setProperty('--p', v); m.children[1].dataset.hot = v > .9 ? '1' : ''; m.lastChild.textContent = pct(Math.round(v * 100), S.settings.ui_lang); } }
function cores() {
  const el = $('.cores'); if (!el) return; const by = new Map(), rank = { ok: 0, cool: 1, idle: 2, err: 3, dead: 3, off: 4 };
  for (const k of S.keys) { const b = by.get(k.label); if (!b || rank[k.state] < rank[b.state]) by.set(k.label, k); }
  fill(el, [...by.values()].slice(0, 5).map(k => h('button', { type: 'button', class: 'core ' + (k.testing ? 'test' : k.state), title: `${k.label}: ${keyState(ctx, k)}`, on: { click: () => go('keys') } }, h('i'), h('span', { text: k.label.replace(/^Google /, '').replace(/ \(.*/, '') }))));
}

/* ---------- состояние под фигурой ---------- */
const talk = () => { if (S.auto) return ctx.run('stop'); if (S.speaking && S.mode !== 'listening') return ctx.run('stop'); ctx.run('listen'); };
function mode() { if (!linked) return 'offline'; if (S.auto) return 'working'; return (S.mode === 'ready' || S.mode === 'waiting_wake') && S.speaking ? 'speaking' : S.mode; }
function state() {
  const m = mode(), a = $('.state-t'), b = $('.state-h'); if (!a) return; root.dataset.mode = m;
  if (boot) { a.textContent = boot[0]; b.textContent = boot[1] || ''; if (stage) stage.setMode('boot'); return; }
  a.textContent = t(m); const left = S.auto ? clock(S.auto.until - Date.now() / 1000 - ctx.skew) : '';
  b.textContent = { ready: t('hint_ready'), waiting_wake: t('hint_waiting'), listening: S.settings.always_listen ? '' : t('hint_listening'), offline: t('hint_offline'), working: t('hint_auto', { t: left }) }[m] || '';
  if (stage) stage.setMode(m); const f = $('.figure'); if (f) f.setAttribute('aria-label', t(m === 'speaking' || m === 'working' ? 'stop' : 'talk'));
}
setInterval(() => { if (S && S.auto) state(); }, 500);

/* Запуск: пять проверок зажигают пять косточек внутри фигуры */
const wait = ms => new Promise(r => setTimeout(r, ms));
async function ignite() {
  const r = S.report; if (!r) { boot = [t('boot_wait')]; state(); stage.lamps('startup', [.12, .12, .12, .12, .12]); return; } const lamps = r.agents.map(a => a.ok ? 1 : .06);
  stage.lamps('health', lamps); if (ignite.done) { if (!boot) trouble(); return; } ignite.done = true;
  const sees = () => !stage.still && stage.canDraw && !document.hidden && stage.slot.getClientRects().length > 0;      // фигуру спрятали — ждать её незачем
  if (sees()) {
    if (!stage.shown) { boot = [t('boot_wait')]; state(); } for (let i = 0; i < 100 && !stage.shown && sees(); i++) await wait(80);            // первая сборка материала на этом компьютере может занять несколько секунд
    const on_ = poster.used ? [...lamps] : [0, 0, 0, 0, 0]; stage.lamps('startup', on_); await wait(350); for (let i = 0; i < 5; i++) { on_[i] = lamps[i]; stage.lamps('startup', on_); boot = [t('boot_' + r.agents[i].id)]; state(); await wait(330); } }
  stage.lamps('startup', null);
  const off = r.agents.find(a => !a.ok); boot = [r.head, off ? t('h_' + off.id) + ': ' + t('h_bad') : '']; state(); call('hello').catch(() => {}); await wait(off ? 3200 : 1900); boot = null; state(); trouble();
}
function trouble() {
  const r = S.report; if (!r || trouble.said) return; trouble.said = true;
  if (r.can_fix) ask(ctx, { title: t('broken_title'), text: t('broken_text'), yes: t('fix'), no: t('cancel') }).then(ok => { if (ok) ctx.run('fix_config'); });
  else if (r.syntax.length || ['tampered', 'badsig'].includes(r.integrity)) notice(t('h_files') + ': ' + t('h_bad'), { warn: true, stay: true, action: [t('system'), () => go('system', 'health')], closeLabel: t('close') });
}

/* ---------- страницы ---------- */
function go(name, part) {
  if (!PAGES[name]) name = 'chat'; closeMenu(); const order = S.settings.ui_tabs, d = order.indexOf(name) - order.indexOf(current); if (d && stage) stage.nudge(Math.sign(d)); live.forEach(f => f()); live = []; current = name; page = PAGES[name](ctx, part); requestAnimationFrame(align);
  const m = $('.page'); m.dataset.k = name; m.replaceChildren(page); m.scrollTop = 0; root.removeAttribute('data-scrolled'); root.dataset.page = name; fit();
}
/* пересборка окна: страница, прокрутка и фокус остаются на месте */
function redraw() {
  const m = $('.page'), y = m ? m.scrollTop : 0, talk = page && page.place ? page.place() : null, zone = ['.page', '.bar', '.stage', '.foot'].find(z => $(z) && $(z).contains(document.activeElement));
  const draw = () => { frame(); go(current); }; if (zone) keep({ contains: x => $(zone).contains(x), querySelectorAll: q => $(zone).querySelectorAll(q) }, draw); else draw();
  if (talk !== null && page.setPlace) requestAnimationFrame(() => page.setPlace(talk)); else $('.page').scrollTop = y;
}
async function rebuild() { const l = S.settings.ui_lang; await loadLang(l); if (l !== S.settings.ui_lang) return; t = nbsp(text(S.settings.ui_lang, S.name), S.settings.ui_lang); root.lang = l; try { sessionStorage.setItem('pear_lang', l); } catch { /* хранилище закрыто */ } redraw(); look(); }
/* короткие слова не остаются в конце строки — там, где это правило есть; в иероглифах и корейском пробел значит другое */
function nbsp(f, lang) {
  if (['ja', 'ko', 'zh', 'hi'].includes(lang)) return f; const short = ['ru', 'uk', 'pl', 'cs', 'en', 'it', 'es', 'fr', 'pt', 'ro'].includes(lang);
  return (k, a) => { let s = f(k, a); if (short) s = s.replace(/(?<=^|[\s(«“„])(\p{L}{1,2}) (?=\S)/gu, '$1\u00a0'); if (lang === 'fr') s = s.replace(/ (?=[;:!?»])/g, '\u00a0').replace(/« /g, '«\u00a0'); return s.replace(/ (?=[%₽€])/g, '\u00a0'); };
}

/* ---------- коллекция стилей ---------- */
function collection(greet) {
  if ($('.col')) return; const ids = S.birthday ? ['birthday', ...ORDER.filter(x => x !== 'win11')] : ORDER; let picked = S.theme;
  const tile = k => { const u = resolve(k, { light: S.light }).ui, b = h('button', { type: 'button', class: 'tile', 'data-k': k, 'aria-pressed': String(k === S.theme), vars: { '--field': u.field, '--ink': u.ink, '--muted': u.muted, '--accent': u.accent, '--face': wide(u.face), '--face-d': wide(u.disp), '--h1': u.h1, '--fvs': u.fvs, '--fvs-d': u.fvsD }, on: { click: () => choose(k, b) } }, h('img', { src: stillUrl(k), alt: '', draggable: 'false' }), h('span', { class: 'tile-t' }, h('b', { text: t('t_' + k) }), h('span', { text: t('m_' + k) })), h('i', { class: 'tick' }, icon('check'))); return b; };
  const shapes = h('div', { class: 'col-f' }, h('span', { text: t('figure') }), h('div', { class: 'choice', role: 'radiogroup', 'aria-label': t('figure') }, [['auto', 'f_auto'], ['sphere', 'f_sphere'], ['core', 'f_core']].map(([v, k]) => h('button', { type: 'button', role: 'radio', 'aria-checked': String(S.settings.ui_orb === v || v === 'auto' && S.settings.ui_orb === 'pear'), text: t(k), on: { click: e => { for (const x of e.currentTarget.parentNode.children) x.setAttribute('aria-checked', String(x === e.currentTarget)); ctx.save('ui_orb', v); } } }))));
  const d = h('dialog', { class: 'col', 'aria-label': t('col_title') }, h('header', {}, h('h2', { text: greet ? t('col_first') : t('col_title') }), shapes, ibtn('close', t('close'), () => d.close())), h('div', { class: 'tiles' }, ids.map(tile)));
  document.body.append(d); d.showModal(); (d.querySelector('[aria-pressed=true]') || d.querySelector('.tile')).focus({ focusVisible: false }); d.addEventListener('close', () => { const n = document.getElementById('notices'); if (n && d.contains(n)) document.body.append(n); d.remove(); if (S.settings.ui_seen !== S.version) call('set', { path: 'ui_seen', value: S.version }).then(() => { S.settings.ui_seen = S.version; }).catch(() => {}); });
  /* Груша из карточки летит на своё место в окне, цвет стиля заливает экран, под ним уже собран новый вид */
  async function choose(k, b) {
    if (choose.busy) return; if (k === picked) return d.close(); choose.busy = true;
    const from = b.getBoundingClientRect(), css = getComputedStyle(root), body = getComputedStyle(document.body);
    for (const v of ['field', 'ink', 'muted', 'accent', 'on-accent', 'line', 'edge', 'wash', 'face', 'face-d', 'fvs', 'fvs-d', 'h1']) d.style.setProperty('--' + v, css.getPropertyValue('--' + v)); d.style.fontSize = body.fontSize; d.style.lineHeight = body.lineHeight;
    try { await call('set', { path: 'ui_theme', value: k }); } catch (e) { choose.busy = false; return fail(e); }
    picked = S.theme = k; if (k !== 'birthday') S.settings.ui_theme = k; await rebuild();
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches || stage.still || !stage.canDraw || S.settings.ui_left_hidden.includes('orb');
    if (!calm) {
      const W = 960, H = 560, s0 = Math[getComputedStyle(b.querySelector('img')).objectFit === 'contain' ? 'min' : 'max'](from.width / W, from.height / H), p = stage.place(innerWidth, innerHeight, 1);
      const cover = h('div', { class: 'spread', vars: { '--field': resolve(k, { light: S.light, custom: S.custom }).ui.field } }), fly = ['-flat', ''].map(f => h('img', { class: 'fly', src: stillUrl(k, f), alt: '' })); d.append(cover, ...fly);
      cover.animate([{ clipPath: `inset(${from.top}px ${innerWidth - from.right}px ${innerHeight - from.bottom}px ${from.left}px)` }, { clipPath: 'inset(0px)' }], { duration: 640, easing: 'cubic-bezier(.5,0,.1,1)', fill: 'both' });
      fly[1].animate([{ opacity: 1 }, { opacity: 0 }], { duration: 560, easing: 'ease-in', fill: 'both' });          // свет карточки гаснет в полёте, свет сцены загорится на месте
      await Promise.all(fly.map(f => f.animate([{ transform: `translate(${from.right - W * s0}px, ${from.top + (from.height - H * s0) / 2}px) scale(${s0})` }, { transform: stillAt(p) }], { duration: 820, easing: 'cubic-bezier(.5,0,.1,1)', fill: 'both' }).finished));
      await d.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 420, easing: 'ease-out', fill: 'forwards' }).finished;
    }
    d.close(); if (page.focusInput) page.focusInput();
  }
}

/* ---------- вопрос «Разрешить?» ---------- */
function confirmBox(m) {
  if ($(`dialog[data-confirm="${m.id}"]`)) return; const [title, ...rest] = m.text.split(/\n\n+/), asks = s => !m.command && /^[^\n]{1,40}[?？]\s*$/.test(s);
  if (rest.length && asks(rest[rest.length - 1])) rest.pop();      // «Разрешить?» повторяют кнопки
  const what = m.command || rest.join('\n\n'); let answered = false; const reply = ok => { answered = true; call('confirm', { id: m.id, ok }).catch(fail); d.close(); };
  const no = btn(t('deny'), () => reply(false)), yes = btn(t('allow'), () => reply(true), { main: true }), left = h('p', { class: 'fine' }), tickIt = () => { left.textContent = t('confirm_auto', { t: clock(m.until - Date.now() / 1000 - ctx.skew) }); };
  const d = dialog({ title: (m.title || title).replace(/[:：]\s*$/, ''), closeLabel: t('close'), body: [what && h('pre', { class: 'ask', text: what }), left], actions: [no, yes], first: no, onclose: () => { clearInterval(i); if (!answered) call('confirm', { id: m.id, ok: false }).catch(() => {}); } }); d.dataset.keep = '1'; d.dataset.confirm = m.id; d.drop = () => { answered = true; d.close(); }; tickIt(); const i = setInterval(tickIt, 1000);
}

/* ---------- контекстное меню полей ---------- */
addEventListener('contextmenu', e => {
  const el = e.target.closest('input:not([type=range]):not([type=radio]),textarea'), sel = String(getSelection()); e.preventDefault(); if (!el && !sel) return; const picked = el ? el.value.slice(el.selectionStart, el.selectionEnd) : sel, secret = el && el.type === 'password';
  const copy = s => navigator.clipboard.writeText(s).catch(() => document.execCommand('copy')), put = s => { el.focus(); el.setRangeText(s, el.selectionStart, el.selectionEnd, 'end'); el.dispatchEvent(new Event('input', { bubbles: true })); };
  const items = el ? [{ text: t('cut'), off: !picked || secret, act: () => { copy(picked); put(''); } }, { text: t('copy'), off: !picked || secret, act: () => copy(picked) }, { text: t('paste'), act: async () => { let s = ''; try { const r = await call('clipboard'); s = r.text; if (!s && !S.windows) s = await navigator.clipboard.readText(); } catch { /* буфер пуст или недоступен */ } if (s) put(el.tagName === 'INPUT' ? s.replace(/[\r\n]+/g, ' ').trim() : s); } }, { text: t('select_all'), off: !el.value, act: () => { el.focus(); el.select(); } }] : [{ text: t('copy'), act: () => copy(sel) }];
  menu(el || document.body, items, { at: [e.clientX, e.clientY] });
});
addEventListener('keydown', e => {
  if (!S || document.querySelector('dialog[open]')) return; const typing = e.target.closest && e.target.closest('input,textarea,.menu');
  if (e.key === 'Escape' && !composing(e) && !e.defaultPrevented && (!typing || typing.closest('.compose') || S.auto && !typing.closest('.menu')) && (S.speaking || S.auto || S.mode === 'listening')) { ctx.run('stop'); return; }
  if (e.ctrlKey && !e.altKey && /^[0-9]$/.test(e.key)) { const tabs = S.settings.ui_tabs.filter(k => !S.settings.ui_tabs_hidden.includes(k)); const n = (+e.key || 10) - 1; if (tabs[n]) { e.preventDefault(); go(tabs[n]); } return; }
  // не вставляем букву сами: строка получает фокус до ввода, и дальше всё делает система — и раскладка, и набор иероглифов
  if (!typing && current === 'chat' && (e.key.length === 1 && e.key !== ' ' || e.key === 'Process' || e.key === 'Dead' || e.keyCode === 229) && (!e.ctrlKey && !e.altKey || e.getModifierState('AltGraph')) && !e.metaKey && page.focusInput) page.focusInput();
});
addEventListener('resize', () => { fit(); align(); });
matchMedia('(prefers-color-scheme: light)').addEventListener('change', e => { if (S) { S.light = e.matches; if (S.theme === 'win11') look(); } });

/* ---------- приём событий ---------- */
const put = (k, get) => m => { S[k] = get ? get(m) : m[k]; emit(k, m); };
const HANDLE = {
  async state(m) {
    await loadLang(m.state.settings.ui_lang); const was = S; S = m.state; ctx.skew = S.now - Date.now() / 1000; await rebuild(); $('#lost').hidden = true; asked(); if (!was) for (const f of FEATURES) if (f.start) { try { f.start(ctx); } catch (e) { console.error(f.id, e); } } ignite(); if (!was) setTimeout(() => { if (!S.report && boot) { boot = null; stage.lamps('startup', null); stage.lamps('health', [1, 1, 1, 1, 1]); state(); } }, 9000); if (!was && S.settings.ui_seen !== S.version) setTimeout(() => collection(true), stage.still ? 300 : 3200);
  },
  mode(m) { S.mode = m.mode; state(); emit('mode', m); }, speaking(m) { S.speaking = m.on; state(); emit('speaking', m); }, auto(m) { S.auto = m.auto; state(); emit('auto', m); }, level(m) { if (stage) { stage.mic = m.mic; if (m.out > .01) { stage.out = m.out; stage.outAt = performance.now(); } else stage.out = 0; } emit('level', m); },
  chat(m) { S.chat.push(m.item); if (S.chat.length > 500) S.chat.shift(); emit('chat', m); }, chat_update(m) { const i = S.chat.findIndex(x => x.id === m.item.id); if (i >= 0) S.chat[i] = m.item; emit('chat_update', m); }, chat_reset(m) { S.chat = m.chat; emit('chat_reset', m); },
  settings(m) { Object.assign(S.settings, m.values); if ('ui_lang' in m.values) return rebuild(); if ('always_listen' in m.values) { frame.always.set(S.settings.always_listen); state(); } if (['ui_tabs', 'ui_tabs_hidden'].some(k => k in m.values)) { const nav = $('.bar nav'); keep(nav, () => tabs(nav)); } if (['ui_left', 'ui_left_hidden', 'ui_motion'].some(k => k in m.values)) { foot(); blocks(); } if ('ui_orb' in m.values) look(); emit('settings', m); },
  look(m) { const theme = m.theme !== S.theme, name = m.name !== S.name; S.theme = m.theme; S.name = m.name; S.title = m.title; if (name) rebuild(); else if (theme) { look(); if (current === 'chat') redraw(); } document.title = S.title; },
  lang(m) { S.address = m.address; emit('lang', m); }, keys: m => { S.keys = m.keys; cores(); emit('keys', m); }, stats(m) { S.stats = m.stats; stats(); }, timers: put('timers'), build: put('build'), local: put('local'), rates: put('rates'), privacy: put('privacy'), autostart: put('autostart', m => m.on), stt_ready: put('local_stt_ready', m => m.ready),
  report(m) { S.report = m.report; emit('report', m); ignite(); }, notice: m => notice(m.text, { warn: m.warn, closeLabel: t('close') }), timer_done: m => notice(t('timer_done', { t: m.text }), { stay: true, closeLabel: t('close') }), local_pick: m => { if (current !== 'keys') go('keys', 'local'); emit('local_pick', m); }, ollama_missing: () => {},
  feature(m) { S.features[m.id] = m.data; emit('feature:' + m.id, m); },
  awake(m) { if (stage) { stage.asleep = !m.on; stage.wake(); } }, confirm: confirmBox, confirm_close(m) { const d = document.querySelector(`dialog[data-confirm="${m.id}"]`); if (d) d.drop(); },
};
/* вопросы, которые ещё ждут ответа: после перезагрузки страницы открываем снова, решённые без нас закрываем */
function asked() {
  if (!Array.isArray(S.confirms)) return; const live_ = new Set(S.confirms.map(c => c.id)); for (const d of document.querySelectorAll('dialog[data-confirm]')) if (!live_.has(d.dataset.confirm)) d.drop();
  S.confirms.filter(c => c.until > S.now).forEach(confirmBox);
}
/* пока загружается язык и собирается окно, остальные события ждут своей очереди, а не теряются */
let queue = null;
function take(m) {
  if (queue) { queue.push(m); return; } if (!S && m.type !== 'state') return; const f = HANDLE[m.type]; if (!f) return; if (m.type !== 'state') { f(m); return; }
  queue = []; f(m).catch(e => console.error('состояние', e)).finally(() => { const q = queue; queue = null; q.forEach(take); });
}
/* программа не ответила: языка из настроек ещё нет, берём прошлый или язык системы */
async function lost() {
  let l = navigator.language.slice(0, 2); try { l = sessionStorage.getItem('pear_lang') || l; } catch { /* хранилище закрыто */ } if (!['ru', 'en', 'it'].includes(l)) await loadLang(l); if (S) return; root.lang = l; const el = $('#lost'); el.hidden = false; el.textContent = text(l, 'PearMind')('lost');
}
addEventListener('load', align); document.fonts.addEventListener('loadingdone', () => { fit(); align(); });
await ready;
connect(take, up => { if (up === linked) return; linked = up; if (S) state(); if (!S && !up) setTimeout(() => { if (!linked && !S) lost(); }, 3000); });
export { S, ctx, stage };
window.pear = { get stage() { return stage; }, get S() { return S; }, go, collection, ctx, feed: take };
void add;
