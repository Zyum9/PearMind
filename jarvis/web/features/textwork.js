/* Работа с текстом: слева оригинал, справа результат, изменённые слова подчёркнуты. */
import { h, add, fill, btn, ibtn, select, area, dialog, notice } from '../ui.js';

const ACTS = ['fix', 'shorten', 'polite', 'simplify', 'summary'];
const memo = { text: '', prev: null, seen: 0 };      // черновик переживает переход на другую страницу; prev — текст до замены
const jobOf = c => (c.S.features.textwork || {}).job || null;
const copy = s => navigator.clipboard.writeText(s).then(() => true, () => {      // без фокуса у окна новый способ отказывает
  const el = h('textarea', { value: s }); document.body.append(el); el.select(); const ok = document.execCommand('copy'); el.remove(); return ok; });

/* ---------- сравнение по словам ---------- */
const words = (s, lang) => typeof Intl.Segmenter === 'function' ? [...new Intl.Segmenter(lang, { granularity: 'word' }).segment(s)].map(x => x.segment) : s.match(/\s+|[\p{L}\p{N}]+|[^\s\p{L}\p{N}]/gu) || [];
/* Какие слова новой версии отсутствовали в старой: самая длинная общая последовательность. Пробелы не сравниваем. */
export function changes(before, after, lang) {
  const A = words(before, lang).filter(w => w.trim()), out = words(after, lang).map(text => ({ text, blank: !text.trim(), fresh: false })), B = out.filter(w => !w.blank);
  let s = 0, a = A.length, b = B.length; while (s < a && s < b && A[s] === B[s].text) s++; while (a > s && b > s && A[a - 1] === B[b - 1].text) { a--; b--; }
  const n = a - s, m = b - s; if (n * m > 9e7) return null;
  const ids = new Map(), num = w => { if (!ids.has(w)) ids.set(w, ids.size); return ids.get(w); }, x = Uint32Array.from(A.slice(s, a), num), y = Uint32Array.from(B.slice(s, b), w => num(w.text));
  const way = new Uint8Array(n * m); let up = new Uint16Array(m + 1), row = new Uint16Array(m + 1);
  for (let i = n - 1; i >= 0; i--) { for (let j = m - 1; j >= 0; j--) { if (x[i] === y[j]) { row[j] = up[j + 1] + 1; way[i * m + j] = 1; } else if (up[j] >= row[j + 1]) { row[j] = up[j]; way[i * m + j] = 2; } else row[j] = row[j + 1]; } [up, row] = [row, up]; row.fill(0); }
  for (let i = 0, j = 0; j < m;) { const k = i < n ? way[i * m + j] : 0; if (k === 1) { i++; j++; } else if (k === 2) i++; else B[s + j++].fresh = true; }
  return { list: out, fresh: B.filter(w => w.fresh && /[\p{L}\p{N}]/u.test(w.text)).length, total: B.length, same: n === 0 && m === 0 };
}
/* Соседние новые слова подчёркиваем одной чертой, вместе с пробелом между ними */
function marked(list) {
  const out = []; let run = '', gap = '';
  const flush = () => { if (run) out.push(h('ins', { text: run })); if (gap) out.push(gap); run = gap = ''; };
  for (const w of list) { if (w.fresh) { run += gap + w.text; gap = ''; } else if (run && w.blank && !w.text.includes('\n')) gap += w.text; else { flush(); out.push(w.text); } }
  flush(); return out;
}

/* ---------- свои указания ---------- */
function rules(c) {
  const { t } = c, data = () => c.S.features.textwork; let edit = '';
  const name = h('input', { class: 'field', maxlength: '40', placeholder: t('textwork_mine_name_ph'), autocomplete: 'off' }), rule = area({ rows: 2, max: 6, ph: t('textwork_mine_rule_ph'), label: t('textwork_mine_rule') }); rule.maxLength = 600;
  const list = h('ul', { class: 'tw-mine' }), save = btn(t('textwork_save'), async () => {
    if (!name.value.trim()) return name.focus(); if (!rule.value.trim()) return rule.focus();
    if (await c.run('textwork.mine_save', { id: edit, name: name.value, rule: rule.value }) !== false) { set(); name.focus(); }
  }, { main: true });
  const set = m => { edit = m ? m.id : ''; name.value = m ? m.name : ''; rule.value = m ? m.rule : ''; rule.grow(); draw(); };
  const draw = () => {
    const mine = data().mine, full = mine.length >= data().max_mine && !edit; if (edit && !mine.some(m => m.id === edit)) edit = '';
    fill(list, mine.map(m => h('li', { class: m.id === edit ? 'on' : '' }, h('div', {}, h('b', { text: m.name }), h('span', { text: m.rule })), ibtn('pencil', `${t('textwork_edit')}: ${m.name}`, () => { set(m); name.focus(); }), ibtn('trash', `${t('textwork_del')}: ${m.name}`, () => c.run('textwork.mine_del', { id: m.id })))));
    save.disabled = name.disabled = rule.disabled = full; note.textContent = full ? t('textwork_mine_full') : '';
  }, note = h('p', { class: 'fine' });
  const d = dialog({ title: t('textwork_mine'), lead: t('textwork_mine_lead'), closeLabel: t('close'), first: name, body: h('div', { class: 'form' }, list, h('label', { class: 'f' }, h('span', { text: t('textwork_mine_name') }), name), h('label', { class: 'f' }, h('span', { text: t('textwork_mine_rule') }), rule), note), actions: [btn(t('close'), () => d.close()), save] });
  draw(); const iv = setInterval(() => { const k = JSON.stringify(data().mine); if (k !== d.key) { d.key = k; draw(); } }, 300); d.addEventListener('close', () => clearInterval(iv));
}

/* ---------- раздел на странице «Инструменты» ---------- */
function section(c) {
  const { t, S } = c, ui = S.settings.ui_lang, limit = S.features.textwork.limit || 12000, n = v => v.toLocaleString(ui === 'en' ? 'en-GB' : ui, { useGrouping: 'always' });
  const src = area({ value: memo.text, rows: 7, max: 13, ph: t('textwork_ph'), label: t('textwork_from'), input: v => { memo.text = v; count(); } }), size = h('span', { class: 'tw-size' });
  const count = () => { const k = src.value.trim().length; size.textContent = k ? `${n(k)} / ${n(limit)}` : ''; size.classList.toggle('bad', k > limit); };
  const put = (v, keep = true) => { if (keep && src.value.trim() && src.value !== v) memo.prev = src.value; src.value = memo.text = v; src.grow(); count(); back.hidden = memo.prev === null; };
  const back = btn(t('textwork_back'), () => { const v = memo.prev; memo.prev = null; put(v, false); src.focus(); });
  const take = btn(t('textwork_take'), async () => {
    let s = ''; const r = await c.run('clipboard'); if (r === false) return; s = r.text || ''; if (!s && !S.windows) s = await navigator.clipboard.readText().catch(() => '');
    s = s.replace(/\r\n/g, '\n').trim(); if (s) put(s); else notice(t('textwork_nothing'), { closeLabel: t('close') });
  });
  const run = (action, more) => { if (!src.value.trim()) return src.focus(); c.run('textwork.run', { text: src.value, action, ...more }); };
  const lang = () => S.settings['textwork.lang'] || (ui === 'en' ? 'it' : 'en');
  const to = select({ value: lang(), options: S.languages, label: t('textwork_to'), change: v => c.save('textwork.lang', v).catch(() => to.set(lang())) });
  const acts = h('div', { class: 'tw-acts' }), row = h('div', { class: 'acts' }), own = h('div', { class: 'acts tw-own' }), all = () => acts.querySelectorAll('button');
  fill(row, ACTS.map(k => btn(t('textwork_' + k), () => run(k)))); add(acts, [row, h('div', { class: 'acts tw-tr' }, btn(t('textwork_translate'), () => run('translate', { lang: to.get() })), to), own]);
  const out = h('div', { class: 'tw-out' }), foot = h('div', { class: 'acts' }), say = h('p', { class: 'fine tw-say', role: 'status' }), cloud = h('p', { class: 'fine' });
  const stop = btn(t('stop'), () => { c.run('textwork.stop'); src.focus(); }, { icon: 'stop' });
  let shown = '', rulesKey = '';
  const draw = () => {
    const f = S.features.textwork, j = f.job, mk = JSON.stringify(f.mine), busy = !!(j && j.busy);
    if (mk !== rulesKey) { rulesKey = mk; fill(own, f.mine.map(m => btn(m.name, () => run('mine', { mine: m.id }))), btn(t('textwork_mine'), () => rules(c), { class: 'tw-add' })); }
    if (j && j.by === 'voice' && j.id > (memo.took || 0)) { memo.took = j.id; put(j.source); }      // просили голосом: слева то, что было скопировано
    const key = j ? `${j.id}${j.busy}` : '-'; if (key === shown) return; const first = !shown; shown = key;
    if (j && !first) requestAnimationFrame(() => out.parentNode.scrollIntoView({ block: 'nearest' }));      // в узком окне результат ниже кнопок
    const inside = acts.contains(document.activeElement), onFoot = foot.contains(document.activeElement); for (const b of all()) b.disabled = busy;
    out.removeAttribute('tabindex'); out.classList.toggle('none', !j || busy); out.removeAttribute('lang');
    if (!j) { fill(out, t('textwork_wait')); fill(foot); say.textContent = ''; }
    else if (busy) { fill(out, h('i', { class: 'bar' }), t('textwork_busy')); fill(foot, stop); say.textContent = ''; if (inside) stop.focus(); }
    else if (j.error) { fill(out, h('p', { class: 'bad', text: j.error })); fill(foot); say.textContent = ''; if (onFoot) src.focus(); }
    else {
      const d = j.action === 'translate' ? null : changes(j.source, j.result, ui), most = d && d.fresh > d.total * .7;      // переписано почти всё: сплошная черта ничего не показывает
      fill(out, d && !most ? marked(d.list) : j.result); if (j.lang) out.lang = j.lang; out.tabIndex = 0; out.scrollTop = 0;
      const cp = btn(t('copy'), async () => { const ok = await copy(j.result); notice(t(ok ? 'textwork_copied' : 'textwork_not_copied'), { warn: !ok, closeLabel: t('close') }); }, { icon: 'copy' });
      fill(foot, cp, btn(t('textwork_use'), () => { put(j.result); src.focus(); })); if (onFoot) cp.focus();
      say.textContent = j.cut ? t('textwork_cut') : !d ? '' : d.same ? t('textwork_same') : most ? t('textwork_most') : d.fresh ? t('textwork_marked', { n: n(d.fresh) }) : ''; say.classList.toggle('bad', !!j.cut);
    }
  };
  const where = () => { const ks = S.keys.filter(k => k.enabled); cloud.textContent = t(S.settings.local_mode || ks.length && ks.every(k => k.provider === 'ollama') ? 'textwork_here' : 'textwork_cloud'); };
  back.hidden = memo.prev === null; count(); where(); draw(); c.live('feature:textwork', draw); c.live(['settings', 'keys'], () => { where(); to.set(lang()); });
  return h('section', { class: 'part tw' }, h('h2', { text: t('textwork_title') }), h('p', { class: 'sub', text: t('textwork_lead') }), cloud,
    h('div', { class: 'acts tw-top' }, take, back), h('div', { class: 'tw-sheet' },
      h('div', { class: 'tw-a' }, h('p', { class: 'tw-h' }, h('span', { text: t('textwork_from') }), size), src), acts,
      h('div', { class: 'tw-b' }, h('p', { class: 'tw-h' }, h('span', { text: t('textwork_out') })), out, say, foot)));
}

/* Просили голосом или в чате: результат открываем сами, но не уводим от начатого сообщения */
function watch(c) {
  const j = jobOf(c); if (!j || j.busy || j.id <= memo.seen) return; memo.seen = j.id; if (j.by !== 'voice') return;
  const show = () => { c.go('tools'); const el = document.querySelector('.tw'); if (el) { el.scrollIntoView({ block: 'start' }); el.querySelector('.tw-b').scrollIntoView({ block: 'nearest' }); } }, a = document.activeElement, hid = c.S.settings.ui_tabs_hidden.includes('tools');
  if (hid || document.querySelector('dialog[open]') || a && /^(INPUT|TEXTAREA)$/.test(a.tagName) && a.value.trim()) { if (!j.error) notice(c.t('textwork_ready'), { stay: true, closeLabel: c.t('close'), action: hid ? [c.t('copy'), () => copy(j.result)] : [c.t('textwork_show'), show] }); } else show();
}

export default {
  id: 'textwork', css: 'textwork.css', sections: { tools: section },
  start(c) { const j = jobOf(c); if (j && !j.busy) memo.seen = j.id; if (c.on) c.on('feature:textwork', () => watch(c)); else setInterval(() => watch(c), 400); },      // ctx.live живёт до смены страницы, а следить нужно всегда
  strings: {
    textwork_title: ['Текст', 'Text', 'Testo'],
    textwork_lead: ['Исправит ошибки, сократит, скажет вежливее или переведёт. Оригинал остаётся на месте.', 'Fixes mistakes, shortens, softens the tone or translates. The original stays as it is.', 'Corregge gli errori, accorcia, addolcisce il tono o traduce. L’originale resta com’è.'],
    textwork_cloud: ['Текст уйдёт в облако: его обработает сервис вашей модели.', 'The text will go to the cloud: your model’s service processes it.', 'Il testo andrà nel cloud: lo elabora il servizio del tuo modello.'],
    textwork_here: ['Текст останется на этом компьютере.', 'The text stays on this computer.', 'Il testo resta su questo computer.'],
    textwork_take: ['Взять из буфера', 'Take from clipboard', 'Prendi dagli appunti'], textwork_back: ['Вернуть прежний текст', 'Bring back the previous text', 'Ripristina il testo precedente'],
    textwork_nothing: ['В буфере обмена нет текста', 'There is no text on the clipboard', 'Non c’è testo negli appunti'],
    textwork_ph: ['Вставьте или напишите текст', 'Paste or type your text', 'Incolla o scrivi il testo'], textwork_from: ['Оригинал', 'Original', 'Originale'], textwork_out: ['Результат', 'Result', 'Risultato'],
    textwork_fix: ['Исправить ошибки', 'Fix mistakes', 'Correggi gli errori'], textwork_shorten: ['Сократить', 'Shorten', 'Accorcia'], textwork_polite: ['Сделать вежливее', 'Make politer', 'Rendi più cortese'], textwork_simplify: ['Сказать проще', 'Simplify', 'Semplifica'], textwork_summary: ['Пересказать кратко', 'Summarise', 'Riassumi'],
    textwork_translate: ['Перевести на', 'Translate into', 'Traduci in'], textwork_to: ['Язык перевода', 'Target language', 'Lingua di destinazione'],
    textwork_wait: ['Здесь появится результат', 'The result will appear here', 'Il risultato apparirà qui'], textwork_busy: ['Работаю с текстом', 'Working on the text', 'Lavoro sul testo'],
    textwork_use: ['Сделать оригиналом', 'Use as original', 'Usa come originale'], textwork_copied: ['Скопировано', 'Copied', 'Copiato'], textwork_not_copied: ['Не удалось скопировать. Выделите текст и нажмите Ctrl+C', 'Could not copy. Select the text and press Ctrl+C', 'Copia non riuscita. Seleziona il testo e premi Ctrl+C'],
    textwork_same: ['Менять нечего, текст прежний', 'Nothing to change, the text is the same', 'Niente da cambiare, il testo è lo stesso'], textwork_marked: ['Новые слова подчёркнуты. Их здесь: {n}', 'New words are underlined. Count: {n}', 'Le parole nuove sono sottolineate. Totale: {n}'], textwork_most: ['Почти весь текст написан заново', 'Almost all of the text is rewritten', 'Quasi tutto il testo è riscritto'],
    textwork_cut: ['Модель не дописала ответ, конец текста потерян. Возьмите часть поменьше', 'The model did not finish, so the end is missing. Take a smaller part', 'Il modello non ha finito e manca la parte finale. Prendi un testo più breve'],
    textwork_ready: ['Текст готов', 'The text is ready', 'Il testo è pronto'], textwork_show: ['Показать', 'Show', 'Mostra'],
    textwork_mine: ['Свои указания', 'Your own instructions', 'Le tue istruzioni'], textwork_mine_lead: ['Напишите, что делать с текстом. Название станет кнопкой рядом с остальными.', 'Say what to do with a text. The name becomes a button next to the others.', 'Scrivi che cosa fare con un testo. Il nome diventa un pulsante accanto agli altri.'],
    textwork_mine_name: ['Название', 'Name', 'Nome'], textwork_mine_name_ph: ['Для начальника', 'For my boss', 'Per il capo'], textwork_mine_rule: ['Что сделать', 'What to do', 'Che cosa fare'], textwork_mine_rule_ph: ['Перепиши деловым тоном, не длиннее трёх предложений', 'Rewrite in a businesslike tone, three sentences at most', 'Riscrivi con tono professionale, al massimo tre frasi'],
    textwork_mine_full: ['Список заполнен. Удалите одно указание, чтобы добавить новое.', 'The list is full. Delete one to add another.', 'L’elenco è pieno. Eliminane una per aggiungerne un’altra.'],
    textwork_save: ['Сохранить', 'Save', 'Salva'], textwork_edit: ['Изменить', 'Edit', 'Modifica'], textwork_del: ['Удалить', 'Delete', 'Elimina'],
  },
};
