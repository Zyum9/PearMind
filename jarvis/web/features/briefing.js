/* Сводка дня: фразы, линия температуры и три следующих дня. Слова приходят готовыми из features/briefing.py. */
import { h, add, fill, btn, dialog, keep } from '../ui.js';
import { row, sw, pick } from '../pages.js';

const strings = {
  briefing_label: ['Сводка дня', 'Day briefing', 'Riepilogo della giornata'],
  briefing_none: ['Выберите город, и здесь появится погода.', 'Choose a city and the weather will appear here.', 'Scegli una città e qui comparirà il meteo.'],
  briefing_pick: ['Выбрать город', 'Choose a city', 'Scegli la città'],
  briefing_change: ['Город и единицы', 'City and units', 'Città e unità'],
  briefing_city: ['Город', 'City', 'Città'],
  briefing_find: ['Найти', 'Find', 'Cerca'],
  briefing_ph: ['Например: Осло', 'For example: Oslo', 'Per esempio: Oslo'],
  briefing_wait: ['Узнаю погоду', 'Getting the weather', 'Controllo il meteo'],
  briefing_searching: ['Ищу', 'Searching', 'Cerco'],
  briefing_nothing: ['Ничего не нашлось. Попробуйте написать название иначе.', 'Nothing found. Try spelling the name differently.', 'Nessun risultato. Prova a scrivere il nome in un altro modo.'],
  briefing_fail: ['Не удалось узнать погоду. Проверьте интернет.', 'Couldn’t get the weather. Check the internet connection.', 'Meteo non disponibile. Controlla la connessione.'],
  briefing_retry: ['Повторить', 'Try again', 'Riprova'],
  briefing_old: ['Нового прогноза нет, этот получен {x} назад.', 'No newer forecast, this one is {x} old.', 'Nessuna previsione più recente, questa è di {x} fa.'],
  briefing_min: ['{n} мин', '{n} min', '{n} min'], briefing_hour: ['{n} ч', '{n} h', '{n} h'], briefing_day: ['{n} дн.', '{n} d', '{n} g'],
  briefing_now: ['сейчас {t}', 'now {t}', 'adesso {t}'], briefing_hi: ['максимум {t}', 'high {t}', 'massima {t}'], briefing_lo: ['минимум {t}', 'low {t}', 'minima {t}'],
  briefing_chart: ['Температура сегодня: сейчас {now}, минимум {lo}, максимум {hi}.', 'Temperature today: now {now}, low {lo}, high {hi}.', 'Temperatura di oggi: adesso {now}, minima {lo}, massima {hi}.'],
  briefing_range: ['от {lo} до {hi}', '{lo} to {hi}', 'da {lo} a {hi}'],
  briefing_source: ['Погода: Open-Meteo.com', 'Weather data by Open-Meteo.com', 'Dati meteo di Open-Meteo.com'],
  briefing_rounded: ['значения округлены', 'values rounded', 'valori arrotondati'],
  briefing_geo: ['Названия городов: GeoNames через Open-Meteo.com. Местоположение не определяется, уходит только то, что вы напишете.', 'City names: GeoNames via Open-Meteo.com. Your location is never detected, only what you type is sent.', 'Nomi delle città: GeoNames tramite Open-Meteo.com. La posizione non viene rilevata, si invia solo ciò che scrivi.'],
  briefing_units: ['Температура', 'Temperature', 'Temperatura'], briefing_c: ['Цельсий', 'Celsius', 'Celsius'], briefing_f: ['Фаренгейт', 'Fahrenheit', 'Fahrenheit'],
  briefing_hello: ['Рассказывать при запуске', 'Tell me at start', 'Raccontamelo all’avvio'],
  briefing_hello_hint: ['Раз в день, вслед за первым приветствием', 'Once a day, after the first greeting', 'Una volta al giorno, dopo il primo saluto'],
  briefing_forget: ['Убрать город', 'Remove the city', 'Rimuovi la città'],
};
const deg = n => (n < 0 ? '−' : '') + Math.abs(n) + '°';
const link = (c, text, url) => h('button', { type: 'button', class: 'link', text, on: { click: () => c.run('open_url', { url }) } });

/* ---------- линия температуры ---------- */
const NS = 'http://www.w3.org/2000/svg', TOP = 32, LOW = 100, BASE = 130;
const s = (tag, cls, attrs = {}) => { const e = document.createElementNS(NS, tag); if (cls) e.setAttribute('class', cls); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
function draw(svg, L, t, W) {
  const H = L.start ? 158 : L.wet.length ? 136 : 112;                 // без дождя и снега шкала под линией не нужна
  svg.replaceChildren(); svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.setAttribute('height', H);
  svg.setAttribute('aria-label', t('briefing_chart', { now: deg(L.now.n), lo: deg(L.lo.n), hi: deg(L.hi.n) }) + (L.start ? ' ' + L.start.text + '.' : ''));
  // ровный день должен выглядеть ровным: меньше шести градусов на всю высоту не растягиваем
  const mid = (L.lo.t + L.hi.t) / 2, half = Math.max(3, (L.hi.t - L.lo.t) / 2), first = L.points[0][0], last = L.points[L.points.length - 1][0];
  const X = hr => 5 + (hr - first) / (last - first) * (W - 10), Y = v => LOW - (v - mid + half) / (2 * half) * (LOW - TOP), xy = L.points.map(p => [X(p[0]), Y(p[1])]);
  const i = L.points.findIndex(p => p[0] === L.now.h), path = a => a.map(p => p.map(n => n.toFixed(1)).join()).join(' ');
  if (L.wet.length) svg.append(s('line', 'bf-base', { x1: 0, x2: W, y1: BASE, y2: BASE }));
  for (const [a, b] of L.wet) svg.append(s('line', 'bf-wet', { x1: Math.max(0, X(a)), x2: Math.min(W, X(b)), y1: BASE, y2: BASE }));
  svg.append(s('polyline', 'bf-past', { points: path(xy.slice(0, i + 1)) }), s('polyline', 'bf-next', { points: path(xy.slice(i)) }), s('circle', 'bf-dot', { cx: xy[i][0], cy: xy[i][1], r: 4 }));
  const at = x => { const k = Math.max(1, xy.findIndex(p => p[0] >= x)), a = xy[k - 1], b = xy[k] || a; return b[0] === a[0] ? a[1] : a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]); }, taken = [];
  if (L.start) {
    const x = X(L.start.h), e = s('text', 'bf-t', { y: BASE + 20 }); e.textContent = L.start.text; svg.append(s('line', 'bf-start', { x1: x, x2: x, y1: at(x), y2: BASE }), e);
    e.setAttribute('x', Math.max(0, Math.min(W - e.getComputedTextLength(), x))); taken.push([x - 4, at(x), x + 4, BASE]);
  }
  // подпись ищет место рядом со своей точкой, не задевая линию и другие подписи; не нашла — её не будет
  const label = (p, text, up, must) => {
    const e = s('text', 'bf-t' + (must ? ' bf-now' : '')); e.textContent = text; svg.append(e); const w = e.getComputedTextLength(), px = X(p.h), py = Y(p.t), spots = [];
    for (const d of [0, 7, 14, 22]) for (const side of [up, !up]) for (const shift of [.5, 0, 1]) spots.push([Math.max(0, Math.min(W - w, px - w * shift)), side ? py - 10 - d : py + 21 + d]);
    const free = spots.find(([x, y]) => { if (y < 12 || y > BASE - 5) return false; const r = [x - 6, y - 13, x + w + 6, y + 4]; if (taken.some(q => q[0] < r[2] && q[2] > r[0] && q[1] < r[3] && q[3] > r[1])) return false; for (let k = 0; k <= 12; k++) { const y0 = at(Math.max(5, Math.min(W - 5, x + w * k / 12))); if (y0 > r[1] - 2 && y0 < r[3] + 2) return false; } return true; }) || (must && spots[0]);
    if (!free) return e.remove(); e.setAttribute('x', free[0]); e.setAttribute('y', free[1]); taken.push([free[0] - 6, free[1] - 13, free[0] + w + 6, free[1] + 4]);
  };
  label(L.now, t('briefing_now', { t: deg(L.now.n) }), L.now.t >= mid, true);
  if (L.hi.n !== L.now.n) label(L.hi, t('briefing_hi', { t: deg(L.hi.n) }), true);
  if (L.lo.n !== L.now.n && L.lo.n !== L.hi.n) label(L.lo, t('briefing_lo', { t: deg(L.lo.n) }), false);
}

/* ---------- город и единицы ---------- */
function setup(c) {
  const { t, S } = c, input = h('input', { class: 'field', placeholder: t('briefing_ph'), 'aria-label': t('briefing_city'), maxlength: '80', spellcheck: 'false', autocomplete: 'off' });
  const list = h('ul', { class: 'bf-found' }), say = h('p', { class: 'fine', role: 'status' }), d0 = S.features.briefing || {}; let turn = 0;
  const find = async () => {
    const q = input.value.trim(); if (q.length < 2) return input.focus(); const my = ++turn; list.replaceChildren(); say.textContent = t('briefing_searching'); let r;
    try { r = await c.call('briefing.search', { q }); } catch (e) { if (my === turn) say.textContent = e.offline ? t('briefing_fail') : e.message; return; }
    if (my !== turn) return; say.textContent = r.list.length ? '' : t('briefing_nothing');
    fill(list, r.list.map(x => h('li', {}, h('button', { type: 'button', on: { click: async () => { if (await c.run('briefing.choose', { id: x.id }) !== false) d.close(); } } }, h('b', { text: x.name }), h('span', { text: x.region })))));
  };
  input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); find(); } });
  const d = dialog({
    title: t('briefing_change'), closeLabel: t('close'), first: input,
    body: [h('div', { class: 'bf-find' }, input, btn(t('briefing_find'), find)), say, list,
      h('div', { class: 'rows' }, row(t('briefing_units'), null, pick(c, 'briefing.units', [['c', t('briefing_c')], ['f', t('briefing_f')]], t('briefing_units'))), row(t('briefing_hello'), t('briefing_hello_hint'), sw(c, 'briefing.hello', t('briefing_hello')))),
      d0.city && h('div', { class: 'acts' }, btn(t('briefing_forget'), async () => { if (await c.run('briefing.forget') !== false) d.close(); })), h('p', { class: 'fine bf-geo', text: t('briefing_geo') })],
  });
}

function section(c) {
  const { t, S } = c, lang = S.settings.ui_lang, say = h('div', { class: 'bf-say', 'aria-live': 'polite' }), svg = s('svg', 'bf-line', { role: 'img' }), days = h('ul', { class: 'bf-days' }), note = h('div', { class: 'bf-note' }), foot = h('p', { class: 'fine bf-foot' }), root = h('section', { class: 'part briefing', 'aria-label': t('briefing_label') });
  let line = null, width = 0, said = null; const paint = () => { if (line && width) draw(svg, line, t, width); };
  const age = d => { const m = Math.max(1, Math.round((Date.now() / 1000 + c.skew - d.at) / 60)); return m < 60 ? t('briefing_min', { n: m }) : m < 2880 ? t('briefing_hour', { n: Math.round(m / 60) }) : t('briefing_day', { n: Math.round(m / 1440) }); };
  const old = () => { const d = S.features.briefing || {}, p = note.querySelector('[data-old]'); if (p && d.at) p.textContent = t('briefing_old', { x: age(d) }); };
  const show = () => {
    const d = S.features.briefing || {}, text = d.text || [], stale = d.at && (d.failed || Date.now() / 1000 + c.skew - d.at > 2700);
    if (said !== text.join(' ')) { said = text.join(' '); fill(say, text.map(x => h('p', { text: x.replace(/(?<=^|\s)(\p{L}{1,2}) (?=\S)/gu, '$1\u00a0').replace(/ (?=\S{1,5}\.?$)/, '\u00a0') }))); }   // предлог не остаётся в конце строки, короткое слово — одно на последней
    line = d.line; svg.toggleAttribute('hidden', !line); paint();
    fill(days, (d.days || []).map(x => { const w = new Date(x.date + 'T12:00').toLocaleDateString(lang, { weekday: 'long' }); return h('li', {}, h('span', { text: w[0].toLocaleUpperCase(lang) + w.slice(1) }), h('span', { text: x.sky }), h('b', { text: t('briefing_range', { lo: deg(x.lo), hi: deg(x.hi) }) })); })); days.hidden = !(d.days || []).length;
    const retry = () => btn(t('briefing_retry'), () => c.run('briefing.retry'), { disabled: d.busy });
    fill(note, !d.city ? [h('p', { class: 'sub', text: t('briefing_none') }), btn(t('briefing_pick'), () => setup(c))] : !d.at ? [h('p', { class: 'sub', role: 'status', text: t(d.failed && !d.busy ? 'briefing_fail' : 'briefing_wait') }), d.failed && !d.busy && retry()] : stale && [h('p', { class: 'sub', 'data-old': '' }), retry()]); note.hidden = !note.childElementCount; old();
    fill(foot, d.city && [h('button', { type: 'button', class: 'link', text: d.city.name, title: t('briefing_change'), 'aria-label': `${d.city.name}. ${t('briefing_change')}`, on: { click: () => setup(c) } }), d.at && h('span', {}, link(c, t('briefing_source'), 'https://open-meteo.com/'), ', ', link(c, 'CC BY 4.0', 'https://creativecommons.org/licenses/by/4.0/'), ', ' + t('briefing_rounded'))]); foot.hidden = !d.city;
  };
  const look = () => c.call('briefing.look').catch(() => {});
  c.live('feature:briefing', () => keep(root, show)); c.live('feature:reminders', look); c.live('settings', m => { if (m && m.values && 'briefing.units' in m.values) look(); }); c.every(30000, old);
  show(); if ((S.features.briefing || {}).lang !== lang) look();      // язык сменили: фразы в снимке ещё на прежнем
  const ro = new ResizeObserver(e => { const w = Math.round(e[0].contentRect.width); if (w && w !== width) { width = w; paint(); } }), box = h('div', { class: 'bf-box' }, svg); ro.observe(box);
  document.fonts.ready.then(paint);
  return add(root, [say, note, box, days, foot]);
}
export default { id: 'briefing', strings, css: 'briefing.css', sections: { myday: section } };
