/* Страницы: разговор, «Сделаю сам», инструменты, ключи, голос, характер, система. */
import { h, add, fill, icon, btn, ibtn, toggle, slider, choice, cards, select, field, area, dialog, notice, id, num, pct, locale, isEnter, keep } from './ui.js';
import { sections } from './features/index.js';

/* ---------- общие куски ---------- */
const day = (d, lang) => d.toLocaleDateString(locale(lang), { day: 'numeric', month: 'long' }), hour = (d, lang) => d.toLocaleTimeString(locale(lang), { hour: '2-digit', minute: '2-digit' });
const tongues = S => S.languages.map(([k, name]) => [k, name, undefined, k]);
/* язык текста по его письму: от него зависит, каким шрифтом показать иероглифы */
const script = (s, ui) => /[\u3040-\u30ff]/.test(s) ? 'ja' : /[\uac00-\ud7af]/.test(s) ? 'ko' : /[\u0900-\u097f]/.test(s) ? 'hi' : /[\u4e00-\u9fff]/.test(s) ? (ui === 'ja' ? 'ja' : 'zh') : undefined;
const plain = s => s.replace(/\u00a0/g, ' ');         // неразрывные пробелы нужны только на экране, команда уходит с обычными
export const clock = s => { s = Math.max(0, Math.round(s)); const m = Math.floor(s / 60), q = String(s % 60).padStart(2, '0'); return m < 60 ? `${m}:${q}` : `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}:${q}`; };
export const span = (t, s) => s < 60 ? `${s} ${t('s_s')}` : s >= 3600 ? t('hour1') : s % 60 ? `${Math.floor(s / 60)} ${t('min_s')} ${s % 60} ${t('s_s')}` : `${s / 60} ${t('min_s')}`;

const head = (title, lead) => h('header', { class: 'top' }, h('h1', { text: title }), lead && h('p', { class: 'lead', text: lead }));
const part = (title, lead, ...kids) => h('section', { class: 'part' }, title && h('h2', { text: title }), lead && h('p', { class: 'sub', text: lead }), kids);
function row(label, hint, control, o = {}) {
  const l = h('div', { class: 'row-l' }, h('span', { class: 'row-t', text: label }), hint && h('span', { class: 'row-h', text: hint }));
  return h('div', { class: 'row' + (o.tall ? ' tall' : '') }, l, h('div', { class: 'row-c' }, control));
}
/* привязка к настройке: значение сохраняется сразу и обновляется, если его изменили в другом месте */
const sw = (c, path, label) => { const el = toggle(c.S.settings[path], v => c.save(path, v), label); c.live('settings', () => el.set(c.S.settings[path])); return el; };
const pick = (c, path, options, label, kind = choice) => { const el = kind({ value: c.S.settings[path], options, label, change: v => c.save(path, v).catch(() => el.set(c.S.settings[path])) }); c.live('settings', () => el.set(c.S.settings[path])); return el; };
const range = (c, path, o, label) => { const el = slider({ ...o, value: c.S.settings[path], label, change: v => c.save(path, v).catch(() => el.set(c.S.settings[path])) }); c.live('settings', () => el.set(c.S.settings[path])); return el; };

/* недописанное переживает смену страницы, языка и стиля */
const memo = { chat: '', task: '', way: 'mouse', build: '', timer: '', voice: null };
export const draft = (key, value) => { memo[key] = value; };      // шаблон кладёт сюда готовый текст до перехода на страницу

/* ---------- разговор ---------- */
const STEP_ICON = { open_url: 'globe', launch_app: 'window', run_command: 'code', list_windows: 'window', focus_window: 'window', type_text: 'type', press_key: 'type', set_volume: 'volume', media: 'note', screenshot: 'eye', click: 'pointer', double_click: 'pointer', right_click: 'pointer', move: 'pointer', scroll: 'pointer', drag: 'pointer', wait: 'clock' };
const short = (s, n = 48) => { s = String(s || '').replace(/\s+/g, ' ').trim(); return s.length > n ? s.slice(0, n - 1).trimEnd() + '…' : s; };
function stepText(t, a, state) {
  const k = a.type || '', site = u => { try { const x = new URL(u); return x.hostname.replace(/^www\./, '') + (x.pathname.length > 1 ? short(decodeURI(x.pathname), 24) : ''); } catch { return short(u); } };
  const x = { open_url: site(a.url), launch_app: short(a.name), focus_window: short(a.title), type_text: short(a.text), press_key: short(a.keys), set_volume: a.percent }[k];
  const args = { x: x === undefined ? '' : x }, form = { ok: 'd_', fail: 'f_' }[state] || 's_', key = form + k, s = t(key, args); return s === key ? t(form === 'f_' ? 'f_other' : 's_other') : s;
}
function links(p, text, c) {                          // ссылки в ответе можно нажать, всё остальное — просто текст
  let last = 0; for (const m of text.matchAll(/https?:\/\/[^\s<>"«»“”„‘’\u0964\u0965\u3000-\u30ff\u3400-\u9fff\uac00-\ud7af\uff00-\uffef]+/g)) {      // иероглифы и их знаки идут вплотную к адресу и к нему не относятся
    let u = m[0]; for (;;) { const c1 = u.slice(-1), odd = c1 === ')' && u.split(')').length > u.split('(').length; if (!odd && !/[.,;:!?'*_\]}…]/.test(c1)) break; u = u.slice(0, -1); } if (!/^https?:\/\/[^/]/.test(u)) continue;
    p.append(text.slice(last, m.index)); p.append(h('button', { type: 'button', class: 'link', text: u.replace(/^https?:\/\/(www\.)?/, ''), title: u, on: { click: () => c.run('open_url', { url: u }) } })); last = m.index + u.length; } p.append(text.slice(last));
}
function item(c, x) {
  const { t, S } = c, d = x.data || {};
  if (x.kind === 'user') return h('div', { class: 'me' }, h('p', { text: x.text, lang: script(x.text, S.settings.ui_lang) }));
  if (x.kind === 'assistant') {
    const el = h('article', { class: 'say', lang: script(x.text, S.settings.ui_lang) }); for (const s of x.text.split(/\n+/)) { const p = h('p'); links(p, s, c); el.append(p); }
    add(el, [h('footer', {}, ibtn('copy', t('copy'), async () => { try { await navigator.clipboard.writeText(x.text); notice(t('copied'), { closeLabel: t('close') }); } catch { /* буфер недоступен */ } }, { size: 16 }), ibtn('volume', t('repeat'), () => c.run('say', { text: x.text }), { size: 16 }), d.by && d.by.name && h('span', { text: t('by', { m: d.by.name, s: num(d.by.seconds || 0, 1, S.settings.ui_lang) }) }))]); return el;
  }
  if (x.kind === 'error') {
    const code = d.code || 'other', go = { no_keys: 'keys', all_failed: 'keys', local_unset: 'keys', no_stt: 'keys', mic: 'voice' }[code];
    return h('div', { class: 'oops' }, icon('warn'), h('div', {}, h('p', { text: t('e_' + code) }), h('div', { class: 'oops-a' }, go && btn(t(go === 'keys' ? 'open_keys' : 'open_voice'), () => c.go(go)), h('details', {}, h('summary', { text: t('details') }), h('pre', { text: x.text })))));
  }
  const a = d.action || {}, step = x.kind === 'step', label = step ? stepText(t, a, d.state) : x.kind === 'heard' ? t('heard', { t: x.text }) : x.text, bad = d.state === 'fail';
  const extra = step && (a.type === 'run_command' ? a.command + (d.result ? '\n\n' + d.result : '') : bad ? d.result : '');
  return h('div', { class: `step ${d.state || ''}` }, icon(bad ? 'close' : step ? STEP_ICON[a.type] || 'dots' : x.kind === 'heard' ? 'ear' : 'dots', 16), extra ? h('details', {}, h('summary', { text: label + (bad && (d.code === 'denied' || /отклонил/.test(d.result)) ? ': ' + t('denied') : '') }), h('pre', { text: extra })) : h('span', { text: label }));
}
export function hello(c) {
  const { t, S } = c, hr = new Date().getHours(), who = (S.address || '').trim();
  const party = S.birthday && S.theme === 'birthday', greet = party ? t('bday') : t(hr < 5 ? 'evening' : hr < 12 ? 'morning' : hr < 17 ? 'day' : 'evening') + (who ? ({ ja: '、', zh: '，' }[S.settings.ui_lang] || ', ') + who : '');
  const ready = S.keys.some(k => k.enabled && (k.provider === 'ollama' || !S.settings.local_mode));
  if (!ready) return h('div', { class: 'hello' }, h('h1', { text: greet }), h('p', { class: 'lead', text: t('first_text') }), h('div', { class: 'acts' }, btn(t('first_key'), () => keyDialog(c), { main: true }), btn(t('first_local'), () => c.go('keys', 'local'))));
  const try_ = i => h('li', {}, h('button', { type: 'button', text: t('try' + i), on: { click: () => c.run('ask', { text: plain(t('try' + i)) }) } }));
  return h('div', { class: 'hello' }, h('h1', { text: greet }), h('p', { class: 'lead', text: t(party ? 'bday_lead' : 'lead') }), party && h('div', { class: 'acts' }, btn(t('congrats'), () => c.run('link', { id: 'developer' }), { main: true })), h('ul', { class: 'try' }, try_(1), try_(2), S.settings.allow_auto && try_(3), try_(4)), h('p', { class: 'tp-all' }, btn(t('templates_more'), () => c.go('templates'))));
}
export function chat(c) {
  const { t, S } = c, list = h('div', { class: 'talk-in', role: 'log', 'aria-live': 'polite' }), box = h('div', { class: 'talk-scroll', tabindex: '-1' }, list), els = new Map(); let empty = false, prev = 0, follow = true, was = 0;      // follow: держимся конца разговора, пока человек сам не отмотал вверх
  const near = () => box.scrollHeight - box.scrollTop - box.clientHeight < 90, down = smooth => { follow = true; box.scrollTo({ top: box.scrollHeight, behavior: smooth && !matchMedia('(prefers-reduced-motion: reduce)').matches ? 'smooth' : 'auto' }); };
  const latest = btn(t('latest'), () => down(true), { icon: 'down', class: 'latest' }); latest.hidden = true;
  const put = x => {
    if (x.ts - prev > 1500 && prev) { const d = new Date(x.ts * 1000), today = d.toDateString() === new Date().toDateString(); list.append(h('time', { class: 'when', text: (today ? t('today') : day(d, S.settings.ui_lang)) + (/ja|ko|zh/.test(S.settings.ui_lang) ? ' ' : ', ') + hour(d, S.settings.ui_lang) })); }
    prev = x.ts; const e = item(c, x); e.title = x.kind === 'user' || x.kind === 'assistant' ? hour(new Date(x.ts * 1000), S.settings.ui_lang) : ''; els.set(x.id, e); list.append(e);
  };
  const talking = () => S.chat.some(x => x.kind === 'user' || x.kind === 'assistant' || x.kind === 'error');
  const draw = () => { els.clear(); prev = 0; empty = !talking(); list.replaceChildren(); el.classList.toggle('empty', empty); if (empty) list.append(hello(c)); else { S.chat.forEach(put); down(); } clear.hidden = empty; };
  const input = h('textarea', { rows: '1', value: memo.chat, placeholder: t('placeholder'), 'aria-label': t('placeholder'), spellcheck: 'false' });
  const mic = h('button', { type: 'button', class: 'mic' }), face = () => { const typed = !!input.value.trim(), busy = !typed && (S.mode === 'listening' || S.speaking || !!S.auto); mic.dataset.k = typed ? 'send' : busy ? 'stop' : 'mic'; mic.replaceChildren(icon(mic.dataset.k, 22)); const l = t(typed ? 'send' : busy ? 'stop' : 'talk'); mic.setAttribute('aria-label', l); mic.title = l; };
  const grow = () => { memo.chat = input.value; input.style.height = 'auto'; input.style.height = Math.min(input.scrollHeight, 168) + 'px'; face(); };
  const send = () => { const s = input.value.trim(); if (!s) return; input.value = ''; grow(); c.run('ask', { text: s }).then(ok => { if (ok === false && !memo.chat) { memo.chat = s; if (input.isConnected) { input.value = s; grow(); } } }); };
  input.addEventListener('input', grow); input.addEventListener('keydown', e => { if (isEnter(e) && !e.shiftKey) { e.preventDefault(); send(); } });
  mic.addEventListener('click', () => { if (mic.dataset.k === 'send') { send(); input.focus(); } else if (mic.dataset.k === 'stop' && S.mode !== 'listening') c.run('stop'); else c.run('listen'); });
  const clear = btn(t('clear'), () => c.run('clear_chat'), { icon: 'plus', class: 'fresh' });
  const el = h('div', { class: 'talk' }, box, h('div', { class: 'dock' }, h('div', { class: 'dock-top' }, clear, latest), h('div', { class: 'compose' }, input, mic)));
  c.live('chat', m => { const stick = follow; if (empty && talking()) draw(); else if (!empty) { put(m.item); if (S.chat.length >= 500 && list.childElementCount > 620) draw(); } if (stick || m.item.kind === 'user') down(true); else latest.hidden = false; });
  c.live('chat_update', m => { const old = els.get(m.item.id); if (old) { const e = item(c, m.item); old.replaceWith(e); els.set(m.item.id, e); if (follow) down(true); } });
  c.live('chat_reset', () => { draw(); input.focus(); }); c.live(['mode', 'speaking', 'auto'], face); c.live(['keys', 'settings', 'lang'], () => { if (empty) draw(); });
  box.addEventListener('scroll', () => { const y = box.scrollTop; if (near()) { follow = true; latest.hidden = true; } else if (y < was - 2) follow = false; was = y; }, { passive: true });
  new ResizeObserver(() => { if (follow && !empty) down(); }).observe(box);
  el.focusInput = ch => { input.focus(); if (ch) { input.setRangeText(ch, input.selectionStart, input.selectionEnd, 'end'); grow(); } }; el.fillInput = s => { input.value = s; input.focus(); grow(); };
  draw(); face();   /* щелчок по пустому месту возвращает курсор в строку: так печатать можно сразу, и иероглифами тоже */
  el.addEventListener('click', () => { if (document.activeElement === document.body || document.activeElement === box) if (!String(getSelection())) input.focus({ preventScroll: true }); });
  el.place = () => follow ? null : box.scrollTop; el.setPlace = y => { follow = false; box.scrollTop = was = y; latest.hidden = false; };
  requestAnimationFrame(() => { if (input.value) grow(); if (!empty && follow) down(); const a = document.activeElement; if (!document.querySelector('dialog[open]') && (!a || a === document.body || a.closest('nav,.word,.talk'))) input.focus({ preventScroll: true }); }); return el;
}

/* ---------- «Сделаю сам» ---------- */
const TIMES = [10, 20, 30, 45, 60, 90, 120, 180, 300, 420, 600, 900, 1200, 1800, 2700, 3600];
const nearest = s => TIMES.reduce((b, x, i) => Math.abs(x - s) < Math.abs(TIMES[b] - s) ? i : b, 0);
export function auto(c) {
  const { t, S } = c, task = area({ value: memo.task, ph: t('auto_ph'), rows: 2, label: t('auto'), input: v => { memo.task = v; ready(); } }); task.classList.add('big');
  const time = slider({ value: nearest(S.settings.auto_default_seconds), min: 0, max: TIMES.length - 1, label: t('auto_time'), show: i => span(t, TIMES[i]), change: i => c.save('auto_default_seconds', TIMES[i]) });
  const cursor = row(t('auto_cursor'), null, pick(c, 'auto_cursor', ['off', 'fast', 'normal', 'slow'].map(v => [v, t('cur_' + v)]), t('auto_cursor')));
  const way = cards({ value: memo.way, label: t('auto_way'), options: [['mouse', t('way_mouse'), t('way_mouse_hint')], ['code', t('way_code'), t('way_code_hint')]], change: v => { memo.way = v; cursor.hidden = v !== 'mouse'; } }); cursor.hidden = memo.way !== 'mouse';
  const go = btn(t('start'), async () => { const s = task.value.trim(); if (!s) return task.focus(); const ok = await c.run('auto_start', { task: s, seconds: TIMES[time.get()], way: memo.way }); if (ok !== false) { memo.task = ''; c.go(memo.way === 'code' ? 'tools' : 'chat'); } }, { main: true });
  const halt = btn(t('stop'), () => c.run('auto_stop')), off = h('p', { class: 'warnline' }, h('span', { text: t('auto_off') }), btn(t('turn_on'), () => c.save('allow_auto', true)));
  const ready = () => { go.disabled = !task.value.trim() || !!S.auto || !S.settings.allow_auto; halt.hidden = !S.auto; off.hidden = S.settings.allow_auto; }; c.live(['auto', 'settings'], ready); ready();
  return h('div', { class: 'sheet' }, head(t('auto'), t('auto_lead')), off, task, h('div', { class: 'rows' }, row(t('auto_time'), t('auto_time_hint'), time), row(t('auto_way'), null, way, { tall: true }), cursor), h('div', { class: 'acts' }, go, halt), h('p', { class: 'fine', text: t('auto_safe') }));
}

/* ---------- инструменты ---------- */
export function tools(c) {
  const { t, S } = c, lang = S.settings.ui_lang;
  // таймер
  const what = h('input', { class: 'field', placeholder: t('timer_ph'), 'aria-label': t('timer_what'), maxlength: '120', value: memo.timer, on: { input: () => { memo.timer = what.value; } } }), mins = h('input', { class: 'field num', value: '10', inputmode: 'decimal', 'aria-label': t('minutes') });
  const set = async () => { if (await c.run('timer_add', { text: what.value, minutes: mins.value }) !== false) { what.value = memo.timer = ''; what.focus(); } };
  for (const e of [what, mins]) e.addEventListener('keydown', k => { if (isEnter(k)) set(); });
  const timers = h('ul', { class: 'timers' }), tick = () => { for (const li of timers.children) if (li.end) { const left = li.end - Date.now() / 1000 - c.skew; li.clock.textContent = clock(left); li.style.setProperty('--p', Math.max(0, Math.min(1, left / li.total))); } };
  const drawTimers = () => { fill(timers, S.timers.length ? S.timers.map(x => { const k = h('b'), li = h('li', { 'data-id': x.id }, h('span', { text: x.text }), k, ibtn('close', t('del'), () => c.run('timer_del', { id: x.id }), { size: 16 })); li.end = x.end; li.total = x.total; li.clock = k; return li; }) : h('li', { class: 'none', text: t('timer_none') })); tick(); };
  drawTimers(); c.live('timers', () => keep(timers, drawTimers)); c.every(500, tick);
  // создание приложений
  const about = area({ value: memo.build, ph: t('build_ph'), rows: 2, label: t('build'), input: v => { memo.build = v; } }), make = btn(t('build_go'), async () => { if (!about.value.trim()) return about.focus(); if (await c.run('build_start', { text: about.value }) !== false) { memo.build = ''; } }, { main: true }), halt = btn(t('stop'), () => { halt.disabled = true; c.run('build_stop').then(ok => { if (ok === false) halt.disabled = false; }); }, { icon: 'stop' }), log = h('div', { class: 'build' });
  const drawBuild = () => {
    const b = S.build, r = b.result; make.disabled = about.disabled = b.busy; if (halt.hidden === b.busy) { halt.hidden = !b.busy; halt.disabled = false; } if (b.stopping) halt.disabled = true; if (b.busy && b.text) about.value = b.text;
    fill(log, b.busy && h('div', { class: 'run' }, h('i', { class: 'bar' }), h('p', { text: t('build_run') })), r && h('div', { class: r.ok ? 'done' : 'oops' }, icon(r.ok ? 'check' : 'warn'), h('div', {}, h('p', { text: t(r.ok ? 'build_ok' : 'build_fail') }), h('p', { class: 'sub', text: r.ok ? r.summary : r.error }), r.path && btn(t('open_folder'), () => c.run('build_open')))), b.log.length > 0 && h('details', { open: b.busy }, h('summary', { text: t('details') }), h('pre', { text: b.log.slice(-14).join('\n') })));
  };
  drawBuild(); c.live('build', drawBuild);
  // курсы
  const rates = h('div', { class: 'rates' }), drawRates = () => {
    const r = S.rates; if (!r) return fill(rates, btn(t('rates_go'), get)); const v = r.values, line = (a, n, d, b) => h('li', {}, h('span', { text: a }), h('b', { text: num(n, d, lang) }), h('span', { text: b })); let when = ''; try { when = day(new Date(r.stamp), lang); } catch { /* без даты */ }
    fill(rates, h('ul', {}, v.RUB && line(t('eur'), v.RUB, 2, t('rub')), v.RUB && v.USD && line(t('usd1'), v.RUB / v.USD, 2, t('rub')), v.USD && line(t('eur'), v.USD, 3, t('usd')), v.GBP && line(t('eur'), v.GBP, 3, t('gbp'))), h('p', { class: 'acts' }, btn(t('rates_again'), get), h('span', { class: 'fine', text: t('rates_at', { d: when }) })));
  }, get = () => c.run('rates'); drawRates(); c.live('rates', drawRates);
  return h('div', { class: 'sheet' }, head(t('tools')),
    part(t('timer'), null, h('div', { class: 'timer-new' }, what, h('span', { text: t('timer_in') }), mins, h('span', { text: t('minutes') }), btn(t('timer_go'), set)), timers),
    part(t('build'), t('build_lead'), about, h('div', { class: 'acts' }, make, halt), log),
    part(t('rates'), t('rates_lead'), rates));
}

/* ---------- ключи ---------- */
export function keyDialog(c, k) {
  const { t, S } = c, prov = select({ value: k ? k.provider : 'gemini', label: t('service'), options: S.providers.map(p => [p.id, p.label]), change: sync });
  const key = h('input', { class: 'field', type: 'password', autocomplete: 'off', spellcheck: 'false', 'aria-label': t('key'), placeholder: k ? t('key_keep') : '' }), eye = btn(t('key_show'), async () => {
    const hid = key.type === 'password'; if (hid && k && !key.value) { const r = await c.run('key_show', { id: k.id }); if (r) key.value = r.key; } key.type = hid ? 'text' : 'password'; eye.lastChild.textContent = t(hid ? 'key_hide' : 'key_show');
  });
  const names = id('m'), seen = id('v'), list = h('datalist', { id: names }), vlist = h('datalist', { id: seen }), model = h('input', { class: 'field', 'aria-label': t('model'), value: k ? k.model : '', spellcheck: 'false' }), vision = h('input', { class: 'field', 'aria-label': t('vision'), value: k ? k.vision : '', placeholder: t('vision_no'), spellcheck: 'false' }); model.setAttribute('list', names); vision.setAttribute('list', seen);
  const err = h('p', { class: 'err', role: 'alert' }), info = h('span', { class: 'fine' }), load = btn(t('load_models'), async () => { err.textContent = ''; load.disabled = true; try { const r = await c.call('key_models', { id: k ? k.id : '', provider: prov.get(), key: key.value }); fill(list, r.chat.map(x => h('option', { value: x }))); fill(vlist, r.vision.map(x => h('option', { value: x }))); if (!model.value && r.chat[0]) model.value = r.chat[0]; if (!vision.value && r.vision[0]) vision.value = r.vision[0]; info.textContent = t('loaded_models', { n: r.chat.length }); } catch (e) { err.textContent = e.message; } load.disabled = false; });
  const where = btn(t('get_key'), () => c.run('link', { id: prov.get() })), keyRow = h('label', { class: 'f' }, h('span', { text: t('key') }), h('div', { class: 'f-in' }, key, eye));
  function sync() { keyRow.hidden = prov.get() === 'ollama'; where.hidden = prov.get() === 'ollama'; } sync();
  const save = btn(t('save'), async () => { err.textContent = ''; save.disabled = true; try { await c.call('key_save', { id: k ? k.id : '', provider: prov.get(), key: key.value, model: model.value, vision: vision.value }); d.close(); } catch (e) { err.textContent = e.message; } save.disabled = false; }, { main: true });
  const d = dialog({ title: k ? t('key_edit', { x: k.label }) : t('key_new'), closeLabel: t('close'), first: k ? model : key, body: h('div', { class: 'form' }, h('div', { class: 'f' }, h('span', { text: t('service') }), h('div', { class: 'f-in' }, prov, where)), keyRow, h('label', { class: 'f' }, h('span', { text: t('model') }), model), h('label', { class: 'f' }, h('span', { text: t('vision') }), vision), h('div', { class: 'acts' }, load, info), err, list, vlist), actions: [btn(t('cancel'), () => d.close()), save] });
  d.addEventListener('keydown', e => { if (isEnter(e) && e.target.tagName === 'INPUT') { e.preventDefault(); save.click(); } }); return d;
}
function importDialog(c) {
  const { t } = c, box = area({ ph: 'Groq: gsk_…\nAIza…', rows: 6, label: t('import_title') }), err = h('p', { class: 'err', role: 'alert' });
  const go = btn(t('import_go'), async () => { err.textContent = ''; try { const r = await c.call('key_import', { text: box.value }); box.value = ''; d.close(); notice(t('imported', { n: r.count }), { closeLabel: t('close') }); } catch (e) { err.textContent = e.message; } }, { main: true });
  const d = dialog({ title: t('import_title'), lead: t('import_text'), closeLabel: t('close'), body: [box, err], actions: [btn(t('cancel'), () => d.close()), go], first: box });
}
export function ask(c, { title, text, yes, no, danger }) {
  return new Promise(done => { let ok = false; const { t } = c, b = btn(yes, () => { ok = true; d.close(); }, { main: true, danger }), n = btn(no || t('cancel'), () => d.close()), d = dialog({ title, lead: text, closeLabel: t('close'), actions: [n, b], first: n, onclose: () => done(ok) }); });
}
export const keyState = (c, k) => k.testing ? c.t('k_test') : k.state === 'cool' ? c.t('k_cool', { t: clock(k.until - Date.now() / 1000 - c.skew) }) : c.t('k_' + k.state);
export function keys(c, part_) {
  const { t, S } = c, list = h('ul', { class: 'keys' }), all = btn(t('key_testall'), () => c.run('key_test'));
  const draw = () => {
    all.hidden = !S.keys.length; fill(list, S.keys.length ? S.keys.map(k => {
      const say = h('span', { class: 'k-s ' + (k.testing ? 'test' : k.state), text: keyState(c, k) }); say.k = k;
      const use = toggle(k.enabled, () => c.must('key_toggle', { id: k.id }), t('on_off', { x: k.label }));
      return h('li', { class: k.enabled ? '' : 'dim', 'data-id': k.id }, h('div', { class: 'k-m' }, h('b', { text: k.label }), h('span', { text: [k.model, k.vision && k.vision !== k.model ? k.vision : null].filter(Boolean).join(', ') }), k.note && !k.testing && h('span', { class: 'k-n' + (k.state === 'err' || k.state === 'dead' ? ' bad' : ''), text: k.note })), h('div', { class: 'k-e' }, h('div', { class: 'k-a' }, ibtn('refresh', t('test'), () => c.run('key_test', { id: k.id })), ibtn('pencil', t('edit'), () => keyDialog(c, k)), ibtn('trash', t('del'), async () => { if (await ask(c, { title: t('del_title', { x: k.label }), text: t('del_text'), yes: t('del'), danger: true })) c.run('key_del', { id: k.id }); })), say, use));
    }) : h('li', { class: 'none', text: t('keys_empty') }));
  };
  draw(); c.live('keys', () => keep(list, draw)); c.every(1000, () => { for (const s of list.querySelectorAll('.k-s.cool')) s.textContent = keyState(c, s.k); });
  const free = h('p', { class: 'free' }, h('span', { text: t('keys_free') }), [['gemini', 'Google Gemini'], ['groq', 'Groq'], ['mistral', 'Mistral']].map(([i, n]) => h('button', { type: 'button', class: 'link', text: n, on: { click: () => c.run('link', { id: i }) } })));
  // локальная модель
  const only = sw(c, 'local_mode', t('local_only')), stt = sw(c, 'local_stt', t('local_stt')), pair = h('span'), status = h('div', { class: 'local' }), pickB = btn(t('local_pick'), () => c.run('local_detect')), inst = btn(t('install'), () => c.run('local_install', { what: 'stt' }));
  const drawLocal = () => {
    const l = S.local, s = S.settings; pair.textContent = s.local_chat_model ? t('local_pair', { c: s.local_chat_model, v: s.local_vision_model || t('none') }) : t('local_none'); inst.hidden = S.local_stt_ready; pickB.disabled = l.busy;
    fill(status, l.text && h('p', { class: l.warn ? 'bad' : '', text: l.text }), l.busy && h('i', { class: 'bar' + (l.pct !== null && l.pct !== undefined ? ' part' : ''), vars: { '--p': (l.pct || 0) / 100 } }), l.warn && /ollama/i.test(l.text) && btn(t('local_ollama'), () => c.run('local_install', { what: 'ollama' })));
  };
  drawLocal(); c.live(['local', 'settings', 'stt_ready'], drawLocal); c.live('local_pick', m => pickModels(c, m));
  const local = part(t('local'), t('local_lead'), h('div', { class: 'rows' }, row(t('local_only'), t('local_only_hint'), only), h('div', { class: 'row' }, h('div', { class: 'row-l' }, h('span', { class: 'row-t', text: t('local_models') }), pair), h('div', { class: 'row-c' }, pickB)), row(t('local_stt'), t('local_stt_hint'), h('div', { class: 'pair' }, inst, stt))), status); pair.className = 'row-h';
  const el = h('div', { class: 'sheet' }, head(t('keys'), t('keys_lead')), h('div', { class: 'acts' }, btn(t('key_add'), () => keyDialog(c), { main: true }), btn(t('key_import'), () => importDialog(c)), all), free, list, local);
  if (part_ === 'local') requestAnimationFrame(() => local.scrollIntoView({ block: 'start' })); return el;
}
function pickModels(c, m) {
  if (document.querySelector('dialog.models')) return; const { t } = c, have = {}, size = {}, roles = {};
  const total = h('p', { class: 'fine' }), go = btn(t('pick_go'), async () => { if (await c.run('local_apply', { chat: roles.chat.get(), vision: roles.vision.get() }) !== false) d.close(); }, { main: true });
  const count = () => { const ns = [...new Set([roles.chat.get(), roles.vision.get()])].filter(Boolean), n = ns.reduce((a, x) => a + (have[x] ? 0 : size[x] || 0), 0); total.textContent = n ? t('pick_size', { n: num(n, 1, c.S.settings.ui_lang) }) : t('pick_ready'); go.lastChild.textContent = t(n ? 'pick_go' : 'pick_on'); go.disabled = !roles.chat.get(); };
  const column = (role, title, none) => {
    const g = id('r'), own = h('input', { class: 'field', placeholder: t('pick_custom_ph'), 'aria-label': t('pick_custom'), spellcheck: 'false' }), items = m.lists[role], cur = m[role] || (items.find(o => o.rec) || items[0] || {}).name || ''; items.forEach(o => { have[o.name] = o.have; size[o.name] = o.gb; });
    const opt = (v, name, notes, on) => h('label', { class: 'model' }, h('input', { type: 'radio', name: g, value: v, checked: on }), h('span', {}, h('b', { text: name }), notes.filter(Boolean).map(n => h('i', { class: n[1] || '', text: n[0] }))));
    const known = items.some(o => o.name === cur), box = h('fieldset', {}, h('legend', { text: title }), items.map(o => opt(o.name, o.name + (o.gb ? `, ${num(o.gb, 1, c.S.settings.ui_lang)} ${t('gb')}` : ''), [o.rec && [t('pick_rec'), 'good'], o.have && [t('pick_have'), 'good'], [o.note], o.req && [o.req.replace(/ · /g, ', ').replace(/^./, x => x.toUpperCase())], !o.fits && [t('pick_big'), 'bad']], o.name === cur)), none && opt('', none, [], !cur), opt('*', t('pick_custom'), [], cur && !known), own); if (cur && !known) own.value = cur;
    own.addEventListener('focus', () => { box.querySelector('input[value="*"]').checked = true; count(); }); own.addEventListener('input', count); box.addEventListener('change', count);
    roles[role] = { get: () => { const r = box.querySelector('input:checked'); return r ? r.value === '*' ? own.value.trim() : r.value : ''; } }; return box;
  };
  const body = h('div', { class: 'pick2' }, column('chat', t('pick_chat')), column('vision', t('pick_vision'), t('pick_none')));
  const d = dialog({ title: t('pick_title'), lead: m.head, wide: true, closeLabel: t('close'), body, actions: [total, btn(t('cancel'), () => d.close()), go], first: go }); d.classList.add('models'); count();
}

/* ---------- голос ---------- */
const nice = v => v.replace(/^[a-z]{2}-[A-Z]{2}-/, '').replace(/Neural$/, '');
export function voice(c) {
  const { t, S } = c, diff = (up, dn, zero) => n => n ? t(n > 0 ? up : dn, { n: Math.abs(n) }) : t(zero);
  const ui = S.settings.ui_lang, name = l => { const k = 'voice_' + l, s = t(k); return s === k ? (S.languages.find(x => x[0] === l) || [l, l])[1] : s; };
  const one = l => row(name(l), null, h('div', { class: 'pair' }, select({ value: S.settings['tts.voice_' + l], label: name(l), options: [...new Set([...S.voices[l] || [], S.settings['tts.voice_' + l]])].filter(Boolean).map(v => [v, nice(v), l === 'en' ? v.slice(3, 5) : undefined]), change: v => c.save('tts.voice_' + l, v) }), ibtn('play', t('try_voice'), () => c.run('voice_test', { lang: l }))));
  const edge = h('div', { class: 'rows' }, one(ui)), engine = pick(c, 'tts.engine', [['edge', t('eng_edge'), t('eng_edge_hint')], ['espeak', t('eng_win'), t('eng_win_hint')]], t('engine'), cards), pitch = row(t('pitch'), null, range(c, 'tts.pitch', { min: -50, max: 50, step: 5, show: diff('higher', 'lower', 'usual_m') }, t('pitch')));
  // остальные языки не стоят стеной: выбранный открывает одну строку
  let other = null; const reveal = l => { memo.voice = l; if (other) other.remove(); other = l ? one(l) : null; if (other) edge.append(other); }, first = memo.voice === null ? S.settings.reply_lang : memo.voice, spare = first && first !== 'auto' && first !== ui ? first : '';
  edge.append(row(t('voice_more'), t('voice_more_hint'), select({ value: spare, label: t('voice_more'), options: [['', t('voice_choose')], ...tongues(S).filter(l => l[0] !== ui)], change: reveal }))); if (spare) reveal(spare);
  const show = () => { edge.hidden = pitch.hidden = S.settings['tts.engine'] !== 'edge'; }; c.live('settings', show); show();
  const level = h('i', { class: 'hear', 'aria-hidden': 'true' }); c.live('level', m => level.style.setProperty('--v', Math.min(1, m.mic * 1.6)));
  const langs = [['auto', t('as_ui')], ...tongues(S)];
  return h('div', { class: 'sheet' }, head(t('voice'), t('voice_lead')),
    part(t('speaks'), null, h('div', { class: 'rows' }, row(t('tts_on'), null, sw(c, 'tts.enabled', t('tts_on'))), row(t('hello_on'), t('hello_hint'), sw(c, 'tts.hello', t('hello_on'))), row(t('engine'), null, engine, { tall: true })), edge, h('div', { class: 'rows' }, row(t('rate'), null, range(c, 'tts.rate', { min: -50, max: 50, step: 5, show: diff('faster', 'slower', 'usual') }, t('rate'))), pitch, row(t('volume'), null, range(c, 'tts.volume', { min: 10, max: 100, step: 5, show: n => pct(n, S.settings.ui_lang) }, t('volume')))), h('div', { class: 'acts' }, btn(t('try_voice'), () => c.run('voice_test'), { icon: 'play' }))),
    part(t('listens'), null, h('div', { class: 'rows' }, row(t('always'), t('always_hint'), sw(c, 'always_listen', t('always'))), row(t('wake'), t('wake_hint'), field({ value: S.settings.wake_words.join(', '), label: t('wake'), change: v => c.save('wake_words', v) }), { tall: true }), row(t('stt_lang'), null, pick(c, 'stt_language', langs, t('stt_lang'), select)), row(t('sens'), t('sens_hint'), h('div', {}, range(c, 'mic_sensitivity', { min: 1, max: 10, show: n => t('sens_v', { n }) }, t('sens')), level)), row(t('pause'), t('pause_hint'), range(c, 'mic_end_silence', { min: .3, max: 1.5, step: .1, show: n => t('sec', { n: num(n, 1, S.settings.ui_lang) }) }, t('pause'))), row(t('follow'), t('follow_hint'), range(c, 'followup_seconds', { min: 0, max: 60, step: 5, show: n => n ? t('sec', { n }) : t('off') }, t('follow'))), row(t('beep'), null, sw(c, 'wake_beep', t('beep'))))));
}

/* ---------- характер ---------- */
export function style(c) {
  const { t, S } = c, a = S.address || '', tone = pick(c, 'persona', S.personas.map(p => [p, t('p_' + p), t('q_' + p, { a }).replace(', .', '.')]), t('persona'), cards); tone.classList.add('tones');
  return h('div', { class: 'sheet' }, head(t('style'), t('style_lead')),
    h('div', { class: 'rows' }, row(t('his_name'), t('his_name_hint'), field({ value: S.settings.app_name, label: t('his_name'), change: v => c.save('app_name', v) }), { tall: true }), row(t('your_name'), null, field({ value: S.address, label: t('your_name'), change: v => c.save('address', v) }))),
    part(t('persona'), null, tone),
    h('div', { class: 'rows' }, row(t('humor'), null, range(c, 'style.humor', { min: 0, max: 100, step: 5, show: n => t('humor' + (n === 0 ? 0 : n <= 25 ? 1 : n <= 60 ? 2 : n <= 90 ? 3 : 4)) }, t('humor'))), row(t('length'), null, pick(c, 'style.verbosity', ['short', 'normal', 'detailed'].map(v => [v, t('v_' + v)]), t('length'))), row(t('reply_lang'), null, pick(c, 'reply_lang', [['auto', t('as_you')], ...tongues(S)], t('reply_lang'), select)), row(t('wishes'), t('wishes_hint'), area({ value: S.settings.custom_persona, ph: t('wishes_ph'), rows: 3, label: t('wishes'), change: v => c.save('custom_persona', v) }), { tall: true })));
}

/* ---------- система ---------- */
export function system(c, part_) {
  const { t, S } = c;
  const ask2 = row(t('ask_screen'), null, sw(c, 'confirm_screen', t('ask_screen'))), sync = () => { ask2.hidden = !S.settings.allow_screen; }; c.live('settings', sync); sync();
  const boot = toggle(S.autostart, v => c.must('autostart', { on: v }), t('autostart')); c.live('autostart', () => boot.set(S.autostart));
  const motion = toggle(S.settings.ui_motion !== 'off', v => c.save('ui_motion', v ? 'auto' : 'off'), t('motion'));
  // пять проверок
  const why = (a, r) => { for (const k of [a.code, a.id === 'files' && 'files_' + r.integrity]) { const s = k ? t('hc_' + k) : ''; if (s && s !== 'hc_' + k) return s; } return a.text && (S.settings.ui_lang === 'ru' || !/[а-яё]/i.test(a.text)) ? a.text : ''; };
  const five = h('ul', { class: 'five' }), drawFive = () => { const r = S.report; fill(five, r && r.agents.map(a => h('li', { class: a.ok ? 'ok' : 'bad' }, h('i'), h('span', { text: t('h_' + a.id) }), h('b', { text: t(a.ok ? 'h_ok' : 'h_bad') }), !a.ok && why(a, r) && h('small', { text: why(a, r) }))), r && r.syntax.map(x => h('li', { class: 'bad' }, h('i'), h('span', { text: x })))); }; drawFive(); c.live('report', drawFive);
  const files = h('p', { class: 'fine' }), verify = btn(t('check_files'), async () => { const r = await c.run('check_files'); if (r) files.textContent = r.text + (r.files.length ? ' ' + r.files.join(', ') : ''); });
  // что уходит в сеть
  const priv = h('div'), drawPriv = () => { const p = S.privacy; fill(priv, p.length ? h('ul', { class: 'plain' }, p.map(x => h('li', { text: t('pr_' + x) }))) : h('p', { text: t('pr_none') }), p.includes('voice') && h('p', { class: 'fine', text: t('pr_always') }), h('p', { class: 'fine', text: t('pr_dev') })); }; drawPriv(); c.live('privacy', drawPriv);
  // что показывать
  const order = (key, name, locked) => {
    const box = h('ul', { class: 'order' }), draw = () => { const l = S.settings[key], off = S.settings[key + '_hidden']; fill(box, l.map((k, i) => { const mv = d => { const n = [...l]; [n[i], n[i + d]] = [n[i + d], n[i]]; c.save(key, n); }; const fixed = key === 'ui_left' && (k === 'orb' || k === 'controls'); return h('li', { 'data-id': k }, h('span', { text: name(k) }), !fixed && h('div', { class: 'mv' }, i > (key === 'ui_left' ? 2 : 0) ? ibtn('up', t('up') + ': ' + name(k), () => mv(-1), { size: 16 }) : h('i'), i < l.length - 1 ? ibtn('down', t('down') + ': ' + name(k), () => mv(1), { size: 16 }) : h('i')), locked.includes(k) ? h('i', { class: 'lock' }) : toggle(!off.includes(k), v => c.save(key + '_hidden', v ? off.filter(x => x !== k) : [...off, k]), name(k))); })); }; draw(); c.live('settings', m => { if (!m || !m.values || key in m.values || key + '_hidden' in m.values) keep(box, draw); }); return box;
  };
  const el = h('div', { class: 'sheet' }, head(t('system'), t('sys_lead')),
    part(t('appearance'), null, h('div', { class: 'rows' }, row(t('collection'), null, btn(t('open_collection'), () => c.collection())), row(t('language'), null, select({ value: S.settings.ui_lang, options: tongues(S), label: t('language'), change: v => c.save('ui_lang', v) })), row(t('motion'), t('motion_hint'), motion), row(t('theme_folder'), t('theme_folder_hint'), btn(t('open_folder'), () => c.run('open_theme'))))),
    part(t('perms'), null, h('div', { class: 'rows' }, row(t('allow_screen'), t('allow_screen_hint'), sw(c, 'allow_screen', t('allow_screen'))), ask2, row(t('allow_auto'), t('allow_auto_hint'), sw(c, 'allow_auto', t('allow_auto'))), row(t('ask_cmd'), null, pick(c, 'confirm_commands', [['risky', t('ask_risky')], ['always', t('ask_always')]], t('ask_cmd'))))),
    part(t('startup'), null, h('div', { class: 'rows' }, S.windows && row(t('autostart'), null, boot), row(t('strategy'), null, pick(c, 'strategy', ['fast', 'balance', 'priority'].map(v => [v, t('st_' + v)]), t('strategy'), select)))),
    part(t('health'), t('health_lead'), five, h('div', { class: 'acts' }, btn(t('check_again'), () => c.run('selfcheck')), verify), files),
    part(t('privacy'), null, priv, h('div', { class: 'acts' }, btn(t('open_log'), () => c.run('open_log')))),
    part(t('layout'), null, h('div', { class: 'orders' }, h('div', {}, h('h3', { text: t('layout_tabs') }), order('ui_tabs', k => t(k), ['chat', 'system'])), h('div', {}, h('h3', { text: t('layout_blocks') }), order('ui_left', k => t('b_' + k), []))), h('div', { class: 'acts' }, btn(t('reset'), () => c.run('layout_reset')))));
  if (part_ === 'health') requestAnimationFrame(() => el.querySelector('.five').scrollIntoView({ block: 'center' })); return el;
}
const myday = c => h('div', { class: 'sheet' }, head(c.t('myday'))), templates = c => h('div', { class: 'sheet' }, head(c.t('templates'), c.t('templates_lead'))), history = c => h('div', { class: 'sheet' }, head(c.t('history')));
const own = { chat, myday, templates, auto, tools, history, keys, voice, style, system };
/* страница и разделы дополнений под ней */
export const PAGES = Object.fromEntries(Object.entries(own).map(([k, f]) => [k, (c, part_) => { const el = f(c, part_); if (k !== 'chat') add(el, sections(k, c)); return el; }]));
export { head, part, row, sw, pick, range };
