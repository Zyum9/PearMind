/* Кирпичики интерфейса: элементы, значки, переключатели, ползунки, списки, окна, сообщения. */
export function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const k in props || {}) {
    const v = props[k]; if (v === undefined || v === null || v === false) continue;
    if (k === 'class') el.className = v; else if (k === 'text') el.textContent = v; else if (k === 'on') for (const e in v) el.addEventListener(e, v[e]);
    else if (k === 'vars') for (const n in v) el.style.setProperty(n, v[n]); else if (k in el && k !== 'list' && k !== 'form' && typeof v !== 'string') el[k] = v; else if (k === 'value') el.value = v; else el.setAttribute(k, v === true ? '' : v);
  }
  add(el, kids); return el;
}
export const add = (el, kids) => { for (const k of kids.flat(9)) if (k !== null && k !== undefined && k !== false) el.append(k); return el; };
export const fill = (el, ...kids) => { el.replaceChildren(); return add(el, kids); };

/* значки: сетка 20 × 20, линия 1,5 */
const ICONS = {
  sun: 'M10 6.6a3.4 3.4 0 1 0 0 6.8 3.4 3.4 0 0 0 0-6.8ZM10 2.4v1.8M10 15.8v1.8M2.4 10h1.8M15.8 10h1.8M4.6 4.6l1.3 1.3M14.1 14.1l1.3 1.3M15.4 4.6l-1.3 1.3M5.9 14.1l-1.3 1.3', book: 'M4 4.4c2-.8 4.2-.6 6 .8 1.8-1.4 4-1.6 6-.8v10.8c-2-.8-4.2-.6-6 .8-1.8-1.4-4-1.6-6-.8ZM10 5.2V16',
  mic: 'M10 2.8a2.6 2.6 0 0 1 2.6 2.6v4.4a2.6 2.6 0 0 1-5.2 0V5.4A2.6 2.6 0 0 1 10 2.8ZM4.6 9.4a5.4 5.4 0 0 0 10.8 0M10 14.8v2.6', send: 'M10 16.4V4M4.8 9.2 10 4l5.2 5.2', stop: 'M6 6h8v8H6z', close: 'M5 5l10 10M15 5 5 15', check: 'M4 10.6l4 4 8-9', plus: 'M10 4v12M4 10h12',
  play: 'M7 4.6v10.8l8.4-5.4z', copy: 'M7.2 7.2h8.6v8.6H7.2zM4.2 12.8V4.2h8.6', trash: 'M4 5.8h12M8 5.6V3.8h4v1.8M5.6 5.8l.7 10.4h7.4l.7-10.4', pencil: 'M4 16l.7-3.2L13.2 4.3l2.5 2.5-8.5 8.5L4 16ZM11.6 5.9l2.5 2.5', refresh: 'M15.8 8.2A6.2 6.2 0 0 0 4.6 7M4.2 11.8A6.2 6.2 0 0 0 15.4 13M4.4 3.6V7h3.4M15.6 16.4V13h-3.4',
  chevron: 'M5.6 8l4.4 4.4L14.4 8', up: 'M5.6 12 10 7.6l4.4 4.4', down: 'M5.6 8l4.4 4.4L14.4 8', globe: 'M10 3a7 7 0 1 0 0 14 7 7 0 0 0 0-14ZM3.2 10h13.6M10 3c2.4 2 3.4 4.4 3.4 7s-1 5-3.4 7c-2.4-2-3.4-4.4-3.4-7S7.6 5 10 3Z', window: 'M3.4 4.6h13.2v10.8H3.4zM3.4 7.8h13.2', type: 'M3 6h14v8.4H3zM6 9h.01M9 9h.01M12 9h.01M14.6 9h.01M7 11.8h6', pointer: 'M6 3.6 15 10l-4.4.9-2 4.3z', eye: 'M2.6 10S5.2 5.4 10 5.4 17.4 10 17.4 10 14.8 14.6 10 14.6 2.6 10 2.6 10ZM10 8a2 2 0 1 0 0 4 2 2 0 0 0 0-4Z', code: 'M4 5.4 8 10l-4 4.6M10 14.6h6', volume: 'M3.6 8v4h2.8L10 15.2V4.8L6.4 8zM13 7.4a3.8 3.8 0 0 1 0 5.2M15 5.4a6.6 6.6 0 0 1 0 9.2',
  note: 'M8 14.4a1.9 1.9 0 1 1-1.9-1.9c1 0 1.9.8 1.9 1.9ZM8 14.4V4.6l7.4-1.4v9.6M15.4 12.8a1.9 1.9 0 1 1-1.9-1.9c1 0 1.9.8 1.9 1.9Z', clock: 'M10 3.4a6.6 6.6 0 1 0 0 13.2 6.6 6.6 0 0 0 0-13.2ZM10 6.2V10l2.6 1.8', ear: 'M6 8.2a4 4 0 0 1 8 0c0 3-2.8 3.2-2.8 5.6a2.3 2.3 0 0 1-4 1.5M8.2 8.4a1.8 1.8 0 0 1 3.6 0', dots: 'M5 10h.01M10 10h.01M15 10h.01', chat: 'M3.6 4.6h12.8v8.8H9.2l-3.4 3v-3H3.6z', tools: 'M4 6.2h7M14.4 6.2H16M4 13.8h1.6M9 13.8h7M12.7 4.4a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 0 0 0-3.6ZM7.3 12a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 0 0 0-3.6Z', key: 'M7.2 7.4a3.4 3.4 0 1 0 0 6.8 3.4 3.4 0 0 0 0-6.8ZM9.8 8.6 16 3.4M13.4 5.6l1.8 2', person: 'M10 3.6a3 3 0 1 0 0 6 3 3 0 0 0 0-6ZM4.4 16.4c.4-3 2.6-4.6 5.6-4.6s5.2 1.6 5.6 4.6', gear: 'M8.6 4.8L8.8 3L11.2 3L11.4 4.8L12.6 5.3L14.1 4.2L15.8 5.9L14.7 7.4L15.2 8.6L17 8.8L17 11.2L15.2 11.4L14.7 12.6L15.8 14.1L14.1 15.8L12.6 14.7L11.4 15.2L11.2 17L8.8 17L8.6 15.2L7.4 14.7L5.9 15.8L4.2 14.1L5.3 12.6L4.8 11.4L3 11.2L3 8.8L4.8 8.6L5.3 7.4L4.2 5.9L5.9 4.2L7.4 5.3ZM10 7.7a2.3 2.3 0 1 0 0 4.6 2.3 2.3 0 0 0 0-4.6Z', warn: 'M10 3.4 17.2 16H2.8zM10 8v3.6M10 13.8h.01',
};
export function icon(name, size = 20) {
  const NS = 'http://www.w3.org/2000/svg', s = document.createElementNS(NS, 'svg'), p = document.createElementNS(NS, 'path');
  s.setAttribute('viewBox', '0 0 20 20'); s.setAttribute('width', size); s.setAttribute('height', size); s.setAttribute('class', 'i'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', ICONS[name] || ICONS.dots); s.append(p); return s;
}

/* числа и даты по правилам языка интерфейса */
export const locale = lang => ({ en: 'en-GB', pt: 'pt-BR', zh: 'zh-CN' }[lang] || lang);
export const num = (n, d = 0, lang = document.documentElement.lang) => Number(n).toLocaleString(locale(lang), { minimumFractionDigits: d, maximumFractionDigits: d });
export const pct = (n, lang = document.documentElement.lang) => (n / 100).toLocaleString(locale(lang), { style: 'percent', maximumFractionDigits: 0 });
/* Enter, которым подтверждают иероглифы, — часть набора, а не команда */
export const composing = e => e.isComposing || e.keyCode === 229;
export const isEnter = e => e.key === 'Enter' && !composing(e);
/* перерисовать блок и вернуть фокус туда, где он был: сначала ищем строку с тем же data-id, в ней — ту же кнопку */
const CAN = 'button,input,textarea,select,summary,[tabindex]';
export function keep(box, draw) {
  const a = document.activeElement; if (!a || a === box || !box.contains(a)) return draw();
  const lines = () => [...box.querySelectorAll('[data-id]')], can = el => [...el.querySelectorAll(CAN)], line = a.closest('[data-id]'), own = line && box.contains(line);
  const row = own ? lines().indexOf(line) : 0, at = can(own ? line : box).indexOf(a), label = a.getAttribute('aria-label'), typed = a.dirty && a.dirty() ? [a.value, a.selectionStart, a.selectionEnd] : null, back = draw();
  if (a.isConnected && document.activeElement === a) return back;
  const now = lines(), to = own && (now.find(x => x.dataset.id === line.dataset.id) || now[Math.min(row, now.length - 1)]) || box, all = can(to), b = label && all.find(x => x.getAttribute('aria-label') === label) || all.filter(x => x.className === a.className).pop() || all[Math.min(at, all.length - 1)];      // стрелки «ниже» больше нет — фокус на «выше», а не на соседнем выключателе
  if (!b) return back; b.focus({ preventScroll: true });
  if (typed && b.dirty) { b.value = typed[0]; b.setSelectionRange(typed[1], typed[2]); b.dispatchEvent(new Event('input', { bubbles: true })); }      // недописанное не теряется
  return back;
}

export const addIcons = o => Object.assign(ICONS, o);
let uid = 0; export const id = p => `${p}${++uid}`;

/* кнопка-слово; main — единственная заметная кнопка экрана */
export const btn = (label, fn, o = {}) => h('button', { type: 'button', class: ['btn', o.main && 'main', o.danger && 'danger', o.class].filter(Boolean).join(' '), disabled: o.disabled, on: { click: fn } }, o.icon && icon(o.icon), h('span', { text: label }));
export const ibtn = (name, label, fn, o = {}) => h('button', { type: 'button', class: 'ibtn ' + (o.class || ''), 'aria-label': label, title: label, on: { click: fn } }, icon(name, o.size));

/* выключатель */
export function toggle(on, fn, label) {
  const el = h('button', { type: 'button', role: 'switch', class: 'switch', 'aria-checked': String(!!on), 'aria-label': label });
  el.set = v => el.setAttribute('aria-checked', String(!!v));
  el.addEventListener('click', async () => { const v = el.getAttribute('aria-checked') !== 'true'; el.set(v); try { await fn(v); } catch (e) { el.set(!v); throw e; } });
  return el;
}
/* ползунок: подпись значения словами справа */
export function slider({ value, min, max, step = 1, show, label, input, change }) {
  const out = h('output', { class: 'val' }), r = h('input', { type: 'range', min: String(min), max: String(max), step: String(step), 'aria-label': label });
  const draw = () => { const v = +r.value; r.style.setProperty('--p', (v - min) / (max - min)); out.textContent = show(v); r.setAttribute('aria-valuetext', show(v)); };
  r.value = value; draw(); r.addEventListener('input', () => { draw(); input && input(+r.value); }); r.addEventListener('change', () => change && change(+r.value));
  const el = h('div', { class: 'slider' }, r, out); el.set = v => { r.value = v; draw(); }; el.get = () => +r.value; return el;
}
/* выбор из нескольких слов в строку */
export function choice({ value, options, change, label }) {
  const el = h('div', { class: 'choice', role: 'radiogroup', 'aria-label': label });
  el.set = v => { value = v; for (const b of el.children) { const on = b.dataset.v === String(v); b.setAttribute('aria-checked', String(on)); b.tabIndex = on ? 0 : -1; } if (![...el.children].some(b => b.tabIndex === 0) && el.firstChild) el.firstChild.tabIndex = 0; };
  el.get = () => value; const pick = v => { el.set(v); change && change(v); };
  for (const [v, t] of options) el.append(h('button', { type: 'button', role: 'radio', 'data-v': String(v), text: t, on: { click: () => pick(v) } }));
  el.addEventListener('keydown', e => { const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!d) return; e.preventDefault(); const i = (options.findIndex(o => String(o[0]) === String(value)) + d + options.length) % options.length; pick(options[i][0]); el.children[i].focus(); });
  el.set(value); return el;
}
/* выбор с пояснением у каждого варианта */
export function cards({ value, options, change, label }) {
  const el = h('div', { class: 'cards', role: 'radiogroup', 'aria-label': label });
  el.set = v => { value = v; for (const b of el.children) { const on = b.dataset.v === String(v); b.setAttribute('aria-checked', String(on)); b.tabIndex = on ? 0 : -1; } };
  el.get = () => value; const pick = v => { el.set(v); change && change(v); };
  for (const [v, t, d] of options) el.append(h('button', { type: 'button', role: 'radio', 'data-v': String(v), on: { click: () => pick(v) } }, h('b', { text: t }), d && h('span', { text: d })));
  el.addEventListener('keydown', e => { const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!d) return; e.preventDefault(); const i = (options.findIndex(o => String(o[0]) === String(value)) + d + options.length) % options.length; pick(options[i][0]); el.children[i].focus(); });
  el.set(value); return el;
}
/* выпадающий список */
export function select({ value, options, change, label }) {
  const of = v => options.find(o => String(o[0]) === String(v)) || [v, String(v || '')], name = v => of(v)[1], said = v => (label ? label + ': ' : '') + name(v);      // четвёртое в строке списка — язык её текста
  const b = h('button', { type: 'button', class: 'select', 'aria-haspopup': 'listbox', 'aria-expanded': 'false', 'aria-label': said(value) }, h('span', { text: name(value), lang: of(value)[3] }), icon('chevron', 16));
  b.get = () => value; b.set = v => { value = v; b.firstChild.textContent = name(v); b.firstChild[of(v)[3] ? 'setAttribute' : 'removeAttribute']('lang', of(v)[3]); b.setAttribute('aria-label', said(v)); }; b.options = o => { options = o; b.set(value); };
  const pick = v => { b.set(v); change && change(v); };
  b.addEventListener('click', () => menu(b, options.map(([v, t, d, lang]) => ({ text: t, hint: d, lang, on: String(v) === String(value), act: () => pick(v) })), { width: b.offsetWidth, list: true }));
  b.addEventListener('keydown', e => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); b.click(); } });
  return b;
}
/* поле ввода в строке настроек: сохраняется по Enter или при уходе */
export function field({ value, change, label, ph, width, type = 'text' }) {
  const el = h('input', { type, class: 'field', 'aria-label': label, placeholder: ph, spellcheck: 'false', autocomplete: 'off' }); el.value = value || ''; let old = el.value; if (width) el.style.width = width;
  el.dirty = () => el.value !== old; const done = () => { if (el.value !== old) { old = el.value; change && change(el.value); } };
  el.addEventListener('blur', done); el.addEventListener('keydown', e => { if (isEnter(e)) { e.preventDefault(); done(); el.blur(); } if (e.key === 'Escape' && !composing(e)) { el.value = old; el.blur(); } });
  el.set = v => { if (document.activeElement !== el) { el.value = old = v || ''; } }; return el;
}
export function area({ value, ph, rows = 3, label, input, change, max = 12 }) {
  const el = h('textarea', { class: 'field area', rows: String(rows), placeholder: ph, 'aria-label': label }); el.value = value || ''; let old = el.value; el.dirty = () => el.value !== old;
  const grow = () => { el.style.height = 'auto'; const lh = parseFloat(getComputedStyle(el).lineHeight) || 24; el.style.height = Math.min(el.scrollHeight + 2, lh * max + 26) + 'px'; }; el.grow = grow;
  el.addEventListener('input', () => { grow(); input && input(el.value); }); el.addEventListener('blur', () => { if (change && el.value !== old) { old = el.value; change(el.value); } }); requestAnimationFrame(grow); return el;
}

/* ---------- всплывающее меню ---------- */
let open = null;
export function closeMenu(back) { if (!open) return; const o = open; open = null; o.el.remove(); if (!o.at && o.from.setAttribute) o.from.setAttribute('aria-expanded', 'false'); if (back && o.from.focus) o.from.focus(); }
export function menu(from, items, { width = 0, at = null, list = false, align = 'left' } = {}) {
  if (open && open.from === from) return closeMenu(true); closeMenu();
  const el = h('div', { class: 'menu', role: list ? 'listbox' : 'menu' }); if (width) el.style.minWidth = width + 'px';
  for (const it of items) el.append(h('button', { type: 'button', role: list ? 'option' : 'menuitem', class: it.on ? 'on' : '', 'aria-selected': list ? String(!!it.on) : undefined, disabled: it.off, on: { click: () => { closeMenu(true); it.act(); } } }, h('span', {}, h('b', { text: it.text, lang: it.lang }), it.hint && h('i', { text: it.hint })), it.on && icon('check', 16)));
  (from.closest && from.closest('dialog') || document.body).append(el);
  // на больших экранах интерфейс увеличен (zoom), поэтому размеры берём экранные, а отступы делим на увеличение
  const z = el.currentCSSZoom || 1, own = el.getBoundingClientRect(), r = at ? { left: at[0], right: at[0], top: at[1], bottom: at[1] } : from.getBoundingClientRect(), room = innerHeight - r.bottom - 16, below = room >= Math.min(own.height, 260) || room > r.top;
  const H = Math.min(own.height, Math.max(160, below ? room : r.top - 20)), top = below ? r.bottom + 6 : r.top - H - 6; el.style.maxHeight = H / z + 'px';
  el.style.left = Math.max(10, Math.min(innerWidth - own.width - 10, align === 'right' ? r.right - own.width : r.left)) / z + 'px'; el.style.top = Math.max(8, top) / z + 'px';
  open = { el, from, at }; if (!at && from.setAttribute) from.setAttribute('aria-expanded', 'true');
  const bs = [...el.querySelectorAll('button:not(:disabled)')], cur = bs.find(b => b.classList.contains('on')) || bs[0]; cur && cur.focus({ preventScroll: false });
  el.addEventListener('keydown', e => { const i = bs.indexOf(document.activeElement); if (e.key === 'ArrowDown') { e.preventDefault(); bs[(i + 1) % bs.length].focus(); } else if (e.key === 'ArrowUp') { e.preventDefault(); bs[(i - 1 + bs.length) % bs.length].focus(); } else if (e.key === 'Home') bs[0].focus(); else if (e.key === 'End') bs[bs.length - 1].focus(); else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeMenu(true); } else if (e.key === 'Tab') closeMenu(true); else if (e.key.length === 1) { const f = bs.find((b, k) => k > i && b.textContent.toLowerCase().startsWith(e.key.toLowerCase())) || bs.find(b => b.textContent.toLowerCase().startsWith(e.key.toLowerCase())); f && f.focus(); } });
}
addEventListener('pointerdown', e => { if (open && !open.el.contains(e.target) && (open.at || !(open.from.contains && open.from.contains(e.target)))) closeMenu(); }, true);
addEventListener('resize', () => closeMenu()); addEventListener('blur', () => closeMenu());

/* ---------- окно поверх страницы ---------- */
export function dialog({ title, lead, body, actions = [], wide = false, onclose, closeLabel = 'Close', first }) {
  const t = id('t'), d = h('dialog', { class: 'dlg' + (wide ? ' wide' : ''), 'aria-labelledby': t });
  const x = ibtn('close', closeLabel, () => d.close(), { class: 'x' });
  add(d, [h('div', { class: 'dlg-in' }, h('h2', { id: t, text: title }), lead && h('p', { class: 'lead', text: lead }), h('div', { class: 'dlg-body' }, body), actions.length ? h('div', { class: 'dlg-act' }, actions) : null), x]);
  document.body.append(d); d.live = []; d.addEventListener('close', () => { d.live.forEach(f => f()); const n = document.getElementById('notices'); if (n && d.contains(n)) document.body.append(n); d.remove(); onclose && onclose(); }); d.addEventListener('pointerdown', e => { if (e.target === d) d.dataset.out = '1'; else delete d.dataset.out; }); d.addEventListener('click', e => { if (e.target === d && d.dataset.out && !d.dataset.keep) d.close(); });
  d.showModal(); const f = first || d.querySelector('input,textarea,.select'); if (f) f.focus(); return d;
}

/* ---------- короткие сообщения внизу ---------- */
export function notice(text, { warn = false, action, stay = false, closeLabel = 'Close' } = {}) {
  let box = document.getElementById('notices'); if (!box) { box = h('div', { id: 'notices', role: 'status', 'aria-live': 'polite' }); document.body.append(box); }
  (document.querySelector('dialog[open]:last-of-type') || document.body).append(box);
  const n = h('div', { class: 'notice' + (warn ? ' warn' : '') }, h('span', { text }), action && btn(action[0], () => { n.remove(); action[1](); }), ibtn('close', closeLabel, () => n.remove(), { size: 16 }));
  while (box.children.length > 2) box.firstChild.remove(); box.append(n); if (!stay) setTimeout(() => n.remove(), warn ? 9000 : 4200); return n;
}
