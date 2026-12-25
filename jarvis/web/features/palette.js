/* Быстрый поиск: Ctrl+K из любого места. Страницы, строки настроек, стили, языки, команды и вопрос помощнику.

   Любое дополнение может добавить свои строки: функция palette(ctx) рядом с strings и sections.
     palette: ctx => [{ text, hint, run, id, names }]
       text   что видно и ищется                      hint   куда ведёт или что сделает (тихая вторая колонка)
       run()  вызывается после закрытия поиска; опасное действие само спрашивает подтверждение, как на своей странице
       id     не обязателен: постоянное имя для «недавних»; без него запоминается только отпечаток текста
       names  не обязателен: другие слова, по которым строку тоже надо найти
     Функция вызывается при каждом открытии, поэтому должна быть быстрой и без запросов. Ключи и пароли не отдавать.

   Открыть из кода: dispatchEvent(new Event('palette')).
   Имена на русском и английском при любом языке окна: нужен ctx.words = язык => t (см. app.js); без него ищем по видимым словам. */
import { h, fill, ibtn, notice, closeMenu } from '../ui.js';
import { ORDER } from '../styles.js';
import { PAGES } from '../pages.js';
import { FEATURES } from './index.js';

const LIMIT = 40, KEEP = 8, STORE = 'palette.recent', LABELS = '.row-t, .part > h2';
let ctx = null, box = null;

/* ---------- сравнение ---------- */
const EXTRA = { ł: 'l', ø: 'o', đ: 'd', ı: 'i', ß: 'ss', æ: 'ae', œ: 'oe' };
/* регистр, ударения, ё/е, полная ширина и катакана не важны; NFKD делит корейский слог на буквы, поэтому находится и недописанный */
export const norm = s => String(s).toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[łøđıßæœ]/g, c => EXTRA[c]).replace(/[\u30a1-\u30f6]/g, c => String.fromCharCode(c.charCodeAt(0) - 96));
const split = s => norm(s).match(/[\p{L}\p{N}\p{M}]+/gu) || [];
const EN = "`qwertyuiop[]asdfghjkl;'zxcvbnm,.", RU = 'ёйцукенгшщзхъфывапролджэячсмитьбю', UK = { ы: 'і', э: 'є', ъ: 'ї' };
const swap = (from, to) => s => [...s].map(c => { const i = from.indexOf(c); return i < 0 ? c : to[i]; }).join('');
const toRu = swap(EN, RU), toEn = swap(RU, EN);
/* та же фраза, набранная в другой раскладке */
export function layouts(q) {
  const s = q.toLowerCase().replace(/[{}:"<>~]/g, c => "[];',.`"['{}:"<>~'.indexOf(c)]), ru = toRu(s), en = toEn(s.replace(/[іїє]/g, c => ({ і: 'ы', ї: 'ъ', є: 'э' }[c])));
  return [...new Set([ru, ru.replace(/[ыэъ]/g, c => UK[c]), en])].filter(x => x !== s);
}
const CJK = /[\u1100-\u11ff\u3040-\u30ff\u3400-\u9fff]/;
function hit(tok, words) {                            // 100 — слово целиком, 60–90 — начало слова, 45 — внутри слова, до 25 — буквы по порядку
  let best = 0;
  for (const w of words) {
    if (w === tok) return 100;
    if (w.startsWith(tok)) best = Math.max(best, 90 - Math.min(30, w.length - tok.length)); else if (best < 45 && (tok.length > 2 || CJK.test(tok)) && w.includes(tok)) best = 45;
  }
  if (best || tok.length < 2) return best;
  const line = words.join(' ');
  for (let at = 0, i = 0; i < words.length; at += words[i++].length + 1) {
    if (line[at] !== tok[0]) continue; let p = at, n = 1;
    while (n < tok.length && (p = line.indexOf(tok[n], p + 1)) >= 0) n++;
    if (n === tok.length && p - at < tok.length * 3 + 2) best = Math.max(best, 25 - Math.min(20, p - at - tok.length));
  }
  return best;
}
/* каждое слово запроса обязано найтись; fields — [[слова, вес], …] */
export function score(q, fields) {
  const one = s => { const ts = split(s); if (!ts.length) return 0; let sum = 0; for (const t of ts) { let b = 0; for (const [ws, k] of fields) b = Math.max(b, hit(t, ws) * k); if (!b) return 0; sum += b; } return sum / ts.length; };
  const straight = one(q); let other = 0; for (const s of layouts(q)) other = Math.max(other, one(s));
  return Math.max(straight, other >= 40 ? other - 12 : 0);      // чужая раскладка — только по явному совпадению
}

/* ---------- что можно найти ---------- */
/* Подписи берём у самих страниц. Страница собирается вхолостую: команды, настройки и подписки у неё ничего не делают,
   а вместо текста t возвращает метку «номер ключа». Так список не устаревает и не зависит от языка. */
const calls = [], known = new Map(), mark = (k, a) => { const id = k + (a ? JSON.stringify(a) : ''); let i = known.get(id); if (i === undefined) { i = calls.push([k, a]) - 1; known.set(id, i); } return `\ue000${i}\ue001`; };
const say = (s, t) => s.replace(/\ue000(\d+)\ue001/g, (_, i) => t(...calls[i]));
const never = () => new Promise(() => {}), nothing = () => () => {}, seen = {};
function labels(page) {
  const c = Object.create(ctx, Object.fromEntries(Object.entries({ t: mark, call: never, run: never, must: never, save: never, live: nothing, every: nothing, go: nothing, collection: nothing }).map(([k, value]) => [k, { value }])));
  return visible(PAGES[page](c)).map(e => e.textContent);
}
const visible = el => [...el.querySelectorAll(LABELS)].filter(e => e.textContent.trim() && !e.closest('[hidden]'));
const here = () => document.documentElement.dataset.page;
function rows(page) {
  try {
    if (page !== here()) return seen[page] = labels(page);
    // открытую страницу не собираем второй раз: дополнение могло запомнить её живые элементы
    const by = new Map((seen[page] || []).map(s => [say(s, ctx.t), s])); return visible(document.querySelector('.page')).map(e => by.get(e.textContent) || e.textContent);
  } catch (e) { console.warn('поиск', page, e); return seen[page] || []; }
}
const hash = s => { let n = 5381; for (const c of s) n = (n * 33 ^ c.codePointAt(0)) >>> 0; return n.toString(36); };
const big = s => s.charAt(0).toUpperCase() + s.slice(1);

function show(page, label, nth) {                     // прийти на страницу и показать строку
  ctx.go(page); let left = 20;
  (function look() {
    const el = visible(document.querySelector('.page')).filter(e => e.textContent === label)[nth];
    if (!el) { if (left-- && here() === page) setTimeout(look, 50); return; }         // раздел дополнения может появиться чуть позже
    const line = el.closest('.row') || el; line.scrollIntoView({ block: el.matches('h2') ? 'start' : 'center' }); if (el.matches('h2')) document.querySelector('.page').scrollTop -= 34;
    el.classList.add('palette-hit'); setTimeout(() => el.classList.remove('palette-hit'), 2200);
    const f = line.querySelector('.row-c :is(button, input, textarea):not(:disabled):not([tabindex="-1"])'); if (f && !document.querySelector('dialog[open]')) f.focus({ preventScroll: true });
  })();
}
function askChat(text) {
  if (here() !== 'chat') ctx.go('chat');              // уже в чате: страницу не пересобираем, чтобы не потерять черновик
  ctx.run('ask', { text }).then(ok => { const f = document.querySelector('.compose textarea'); if (ok === false && f && !f.value) { f.value = text; f.dispatchEvent(new Event('input')); } });
}
/* Дополнение без функции palette: берём записи из его данных. Сценарий запускаем, к заметке или напоминанию ведём */
function guess(f) {
  const { S, t } = ctx, page = Object.keys(f.sections || {}).find(open), d = S.features && S.features[f.id]; if (!page || !d || typeof d !== 'object') return [];
  const list = v => Array.isArray(v) ? v.filter(x => x && typeof x === 'object' && !x.done) : [], name = x => [x.text, x.title, x.name, x.phrase].find(s => typeof s === 'string' && s.trim());
  const to = (x, hint) => { const s = name(x); return s && { text: s.replace(/\s+/g, ' ').trim().slice(0, 160), hint, run: () => seek(page, s.trim()) }; };
  if (f.id === 'routines') return list(d.items).map(x => name(x) && { id: x.id, text: name(x), hint: t('palette_act'), run: () => ctx.run('routines.run', { id: x.id }) });
  return [...list(d.items), ...list(d.reminders)].map(x => to(x, t(page))).concat(list(d.lists).flatMap(l => [to(l, t(page)), ...list(l.items).map(x => to(x, name(l) || t(page)))]));
}
function seek(page, text) {                           // запись человека на странице: по самому тексту
  ctx.go(page); let left = 20;
  (function look() {
    const el = [...document.querySelectorAll('.page *')].find(e => !e.childElementCount && (e.value ?? e.textContent).trim() === text && e.getClientRects().length);
    if (!el) { if (left-- && here() === page) setTimeout(look, 50); return; }
    el.scrollIntoView({ block: 'center' }); el.classList.add('palette-hit'); setTimeout(() => el.classList.remove('palette-hit'), 2200);
  })();
}
const open = k => PAGES[k] && ctx.S.settings.ui_tabs.includes(k) && !ctx.S.settings.ui_tabs_hidden.includes(k);

function collect() {
  const { S, t } = ctx, out = [], words = ctx.words ? ['en', 'ru'].map(l => ctx.words(l)) : [];
  const put = (id, raw, hint, run, names = []) => { const own = say(raw, t), all = words.map(w => say(raw, w)); out.push({ id, text: big(own), hint, run, fields: [[split(own), 1], [[...all, ...names].flatMap(split), .92], [split(hint), .5]] }); };
  const act = (id, raw, run, names) => put('act:' + id, raw, t('palette_act'), run, names), tabs = S.settings.ui_tabs.filter(open);
  const chat = () => { if (here() !== 'chat') ctx.go('chat'); };
  for (const k of tabs) put('page:' + k, mark(k), t('palette_page'), () => ctx.go(k));
  act('clear', mark('clear'), () => { chat(); ctx.run('clear_chat'); }); act('stop', mark('stop'), () => ctx.run('stop')); act('talk', mark('talk'), () => ctx.run('listen'));
  act('always', mark(S.settings.always_listen ? 'palette_always_off' : 'palette_always_on'), () => ctx.save('always_listen', !ctx.S.settings.always_listen).catch(() => {}));
  act('collection', mark('open_collection'), () => ctx.collection()); act('log', mark('open_log'), () => ctx.run('open_log'));
  act('files', mark('check_files'), async () => { const r = await ctx.run('check_files'); if (r) notice(r.text + (r.files.length ? ' ' + r.files.join(', ') : ''), { warn: r.files.length > 0, closeLabel: ctx.t('close') }); });
  for (const k of tabs) if (k !== 'chat') { const n = {}; for (const raw of rows(k)) { const label = say(raw, t), nth = n[label] = (n[label] ?? -1) + 1, key = raw.replace(/\ue000(\d+)\ue001/g, (_, i) => calls[i][0]); put(`row:${k}:${key === raw ? hash(raw) : key}:${nth}`, raw, t(k), () => show(k, label, nth)); } }
  const now = (on, x) => on ? t('palette_now', { x }) : x, L = S.settings;
  for (const k of S.birthday ? ['birthday', ...ORDER] : ORDER) put('style:' + k, mark('t_' + k), now(S.theme === k, t('look')), () => ctx.save('ui_theme', k).catch(() => {}), [k]);
  for (const [v, k] of [['auto', 'f_auto'], ['sphere', 'f_sphere'], ['core', 'f_core']]) put('figure:' + v, mark(k), now(L.ui_orb === v || v === 'auto' && L.ui_orb === 'pear', t('figure')), () => ctx.save('ui_orb', v).catch(() => {}));
  const called = ['en', 'ru', L.ui_lang].map(l => new Intl.DisplayNames([l], { type: 'language' }));
  for (const [k, name] of S.languages) put('lang:' + k, name, now(L.ui_lang === k, t('language')), () => ctx.save('ui_lang', k).catch(() => {}), called.map(d => d.of(k)));
  for (const f of FEATURES) {
    let list = []; try { list = typeof f.palette === 'function' ? f.palette(ctx) || [] : f === own ? [] : guess(f); } catch (e) { console.warn('поиск', f.id, e); }
    for (const x of list) if (x && x.text && typeof x.run === 'function') put(`${f.id}:${x.id || hash(x.text)}`, String(x.text), String(x.hint || ''), x.run, x.names);
  }
  return out;
}

/* ---------- недавние: только имена строк, без текста человека ---------- */
const recent = () => { try { const l = JSON.parse(localStorage.getItem(STORE)); return Array.isArray(l) ? l.filter(x => typeof x === 'string').slice(0, KEEP) : []; } catch { return []; } };
const remember = id => { try { localStorage.setItem(STORE, JSON.stringify([id, ...recent().filter(x => x !== id)].slice(0, KEEP))); } catch { /* хранилище закрыто: обойдёмся без недавних */ } };

export function find(q, all, last) {
  const near = new Map(last.map((id, i) => [id, i]));
  if (!q.trim()) { const old = last.map(id => all.find(x => x.id === id)).filter(Boolean); return [...old, ...all.filter(x => !near.has(x.id) && /^(page|act):/.test(x.id))]; }
  return all.map((x, i) => ({ x, i, s: score(q, x.fields) })).filter(r => r.s).map(r => (r.s += near.has(r.x.id) ? 4 : 0, r)).sort((a, b) => b.s - a.s || a.i - b.i).slice(0, LIMIT).map(r => r.x);
}

/* ---------- окно ---------- */
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches || ctx.S.settings.ui_motion === 'off';
function openBox() {
  if (!ctx || !ctx.S || document.querySelector('dialog[open]')) return; closeMenu(true);
  const { t } = ctx, all = collect(), last = recent(), from = document.activeElement, caret = from.matches('textarea, input') ? [from.selectionStart, from.selectionEnd] : null; let list = [], cur = 0, busy = false, gone = false;
  const input = h('input', { type: 'text', role: 'combobox', 'aria-expanded': 'true', 'aria-controls': 'palette-list', 'aria-autocomplete': 'list', 'aria-label': t('palette_title'), placeholder: t('palette_ph'), spellcheck: 'false', autocomplete: 'off', maxlength: '8000' });
  const ul = h('ul', { class: 'palette-l', id: 'palette-list', role: 'listbox', 'aria-label': t('palette_title') }), count = h('p', { class: 'palette-n', role: 'status' }), x = ibtn('close', t('close'), () => close());
  const d = h('dialog', { class: 'palette', 'aria-label': t('palette_title') }, h('div', { class: 'palette-in' }, h('div', { class: 'palette-q' }, input, x), ul, count));
  const select = (i, scroll = true) => { cur = i; [...ul.children].forEach((li, n) => li.setAttribute('aria-selected', String(n === i))); const li = ul.children[i]; if (!li) return input.removeAttribute('aria-activedescendant'); input.setAttribute('aria-activedescendant', li.id); if (scroll) li.scrollIntoView({ block: 'nearest' }); };
  const draw = () => {
    const q = input.value.trim(); list = find(q, all, last); const n = list.length; if (q) list.push({ text: `${t('palette_ask')} ${q}`, hint: t('chat'), run: () => askChat(q) });
    fill(ul, list.map((e, i) => h('li', { role: 'option', id: 'palette-' + i, on: { pointermove: () => { if (cur !== i) select(i, false); }, click: () => choose(i) } }, h('span', { text: e.text }), h('span', { text: e.hint })))); ul.scrollTop = 0; select(0); count.textContent = q ? t('palette_found', { n }) : '';
  };
  const end = () => { if (gone) return; gone = true; const n = document.getElementById('notices'); if (n && d.contains(n)) document.body.append(n); d.close(); d.remove(); box = null; if (caret && caret[0] !== null && document.activeElement === from) from.setSelectionRange(...caret); };      // сообщения не должны исчезнуть вместе с окном, а курсор — прыгнуть в начало черновика
  const close = () => { if (gone || busy) return; if (calm()) return end(); busy = true; d.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 90, easing: 'ease-in', fill: 'forwards' }); setTimeout(end, 90); };
  const choose = i => {
    const e = list[i]; if (!e || busy || gone) return; if (e.id) remember(e.id); end(); e.run();
    if (!document.activeElement || document.activeElement === document.body) { const b = document.querySelector('.bar nav [aria-current]'); if (b && !document.querySelector('dialog[open]')) b.focus({ focusVisible: false }); }   // прежнее место исчезло вместе со страницей
  };
  let composing = false; input.addEventListener('compositionstart', () => { composing = true; }); input.addEventListener('compositionend', () => { composing = false; });
  input.addEventListener('input', draw); ul.addEventListener('pointerdown', e => e.preventDefault()); d.addEventListener('cancel', e => { e.preventDefault(); if (!composing) close(); });
  d.addEventListener('keydown', e => {
    if (e.isComposing || e.keyCode === 229) return; const n = list.length, to = { ArrowDown: (cur + 1) % n, ArrowUp: (cur - 1 + n) % n, Home: 0, End: n - 1, PageDown: Math.min(n - 1, cur + 8), PageUp: Math.max(0, cur - 8) }[e.key];
    if (e.key === 'Escape') { e.preventDefault(); close(); } else if (e.key === 'Tab') { e.preventDefault(); (document.activeElement === input ? x : input).focus(); }
    else if (to !== undefined && !e.ctrlKey && !e.shiftKey && !e.altKey) { e.preventDefault(); input.focus(); if (n) select(to); } else if (e.key === 'Enter' && e.target === input) { e.preventDefault(); if (!e.repeat) choose(cur); }
  });
  box = { d, close }; document.body.append(d); draw(); d.showModal(); input.focus(); select(0); if (!calm()) d.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 110, easing: 'ease-out' });
}
function onKey(e) {
  const k = e.key.toLowerCase(); if (!e.ctrlKey || e.altKey || e.shiftKey || e.metaKey || e.isComposing || k !== 'k' && (e.code !== 'KeyK' || /^[a-z]$/.test(k))) return;      // при русской раскладке key — «л»
  e.preventDefault(); e.stopPropagation(); if (e.repeat) return;
  if (!box) openBox(); else if (!document.querySelector('dialog[open][data-confirm]')) box.close();
}

const own = {
  id: 'palette', css: 'palette.css',
  strings: {
    palette_title: ['Быстрый поиск', 'Quick search', 'Ricerca rapida'], palette_ph: ['Найти или спросить', 'Find or ask', 'Cerca o chiedi'],
    palette_open: ['Быстрый поиск, Ctrl K', 'Quick search, Ctrl K', 'Ricerca rapida, Ctrl K'],
    palette_page: ['Страница', 'Page', 'Pagina'], palette_act: ['Команда', 'Action', 'Azione'], palette_now: ['{x}, сейчас', '{x}, in use', '{x}, in uso'],
    palette_ask: ['Спросить {name}:', 'Ask {name}:', 'Chiedi a {name}:'], palette_found: ['Найдено: {n}', 'Results: {n}', 'Risultati: {n}'],
    palette_always_on: ['Включить «Слушать всегда»', 'Turn on “Always listen”', 'Attiva «Ascolta sempre»'], palette_always_off: ['Выключить «Слушать всегда»', 'Turn off “Always listen”', 'Disattiva «Ascolta sempre»'],
  },
  start(c) {
    ctx = c; addEventListener('keydown', onKey, true); addEventListener('palette', openBox);
    requestIdleCallback(() => { for (const k of ctx.S.settings.ui_tabs) if (k !== 'chat' && PAGES[k]) rows(k); }, { timeout: 5000 });
  },
};
export default own;
