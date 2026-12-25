/* Напоминания. Время разбирает и считает программа (features/reminders.py), здесь — строка ввода, список и сообщения. */
import { h, fill, btn, ibtn, menu, notice } from '../ui.js';
import { part } from '../pages.js';

const strings = {
  reminders_title: ['Напоминания', 'Reminders', 'Promemoria'],
  reminders_what: ['О чём напомнить', 'What to remind you about', 'Che cosa ricordarti'], reminders_when: ['Когда', 'When', 'Quando'],
  reminders_ph: ['Позвонить маме', 'Call mum', 'Chiamare la mamma'], reminders_example: ['завтра в 9', 'tomorrow at 9', 'domani alle 9'],
  reminders_add: ['Добавить', 'Add', 'Aggiungi'],
  reminders_hint: ['Можно и так: «{x}» или «{y}».', 'These work too: “{x}” or “{y}”.', 'Va bene anche «{x}» o «{y}».'],
  reminders_hint_x: ['через 20 минут', 'in 20 minutes', 'tra 20 minuti'], reminders_hint_y: ['по будням в 8', 'every weekday at 8', 'nei giorni feriali alle 8'],
  reminders_got: ['Напомню {when}', 'I will remind you {when}', 'Te lo ricordo {when}'], reminders_saved: ['Записано: {when}', 'Saved: {when}', 'Salvato: {when}'],
  reminders_unclear: ['Пока не понимаю, когда. Нужны день и время, например «{x}».', 'Not clear when yet. Give a day and a time, for example “{x}”.', 'Non è ancora chiaro quando. Servono giorno e ora, per esempio «{x}».'],
  reminders_past: ['Это время уже прошло', 'That time has already passed', 'Quell’ora è già passata'],
  reminders_none: ['Пока ничего не запланировано.', 'Nothing planned yet.', 'Ancora niente in programma.'],
  reminders_blocked: ['Файл с напоминаниями занят другой программой. Попробую открыть его снова через несколько секунд.', 'Another program is using the reminders file. I will try to open it again in a few seconds.', 'Un altro programma sta usando il file dei promemoria. Riprovo ad aprirlo tra qualche secondo.'],
  reminders_away: ['Пока меня не было', 'While I was away', 'Mentre non c’ero'], reminders_now: ['Пора', 'Due now', 'È ora'], reminders_today: ['Сегодня', 'Today', 'Oggi'], reminders_tomorrow: ['Завтра', 'Tomorrow', 'Domani'],
  reminders_daily: ['Каждый день', 'Every day', 'Ogni giorno'], reminders_weekdays: ['По будням', 'Every weekday', 'Nei giorni feriali'], reminders_weekly: ['Каждую неделю', 'Every week', 'Ogni settimana'],
  reminders_done: ['Готово', 'Done', 'Fatto'], reminders_skip: ['Пропустить один раз', 'Skip once', 'Salta una volta'], reminders_snooze: ['Отложить', 'Snooze', 'Rimanda'], reminders_delete: ['Удалить', 'Delete', 'Elimina'],
  reminders_10m: ['На 10 минут', 'For 10 minutes', 'Di 10 minuti'], reminders_1h: ['На час', 'For an hour', 'Di un’ora'], reminders_next: ['На завтра', 'Until tomorrow', 'A domani'],
  reminders_later: ['Отложить на 10 минут', 'Snooze 10 minutes', 'Rimanda di 10 minuti'], reminders_moved: ['Напомню {when}', 'I will remind you {when}', 'Te lo ricordo {when}'],
  reminders_deleted: ['Удалено: {text}', 'Deleted: {text}', 'Eliminato: {text}'], reminders_finished: ['Сделано: {text}', 'Done: {text}', 'Fatto: {text}'], reminders_skipped: ['Один раз пропускаю: {text}', 'Skipping once: {text}', 'Salto una volta: {text}'],
  reminders_undo: ['Вернуть', 'Undo', 'Annulla'], reminders_show: ['Показать', 'Show', 'Mostra'],
  reminders_fired: ['Напоминание: {text}', 'Reminder: {text}', 'Promemoria: {text}'], reminders_fired_many: ['Напоминания: {text}', 'Reminders: {text}', 'Promemoria: {text}'],
  reminders_missed: ['Пока меня не было: {text}', 'While I was away: {text}', 'Mentre non c’ero: {text}'], reminders_rest: ['{text} и ещё {n}', '{text} and {n} more', '{text} e altri {n}'],
  reminders_only: ['Напоминания срабатывают, только пока {name} запущен. Пропущенные покажу при следующем запуске.', 'Reminders go off only while {name} is running. Missed ones are shown at the next start.', 'I promemoria scattano solo mentre {name} è in esecuzione. Quelli persi li mostro al prossimo avvio.'],
  reminders_autostart: ['Запускать вместе с Windows', 'Start with Windows', 'Avvia con Windows'],
};
const lang = c => c.S.settings.ui_lang, items = c => (c.S && c.S.features.reminders && c.S.features.reminders.items) || [];
const time = (c, x) => new Date(x.at * 1000).toLocaleTimeString(lang(c), { hour: 'numeric', minute: '2-digit' });
const cut = (s, n = 80) => s.length > n ? s.slice(0, n - 1).trimEnd() + '…' : s;
const today = c => Date.now() + c.skew * 1000, dayKey = ms => new Date(ms).toDateString();
/* Слова понимаем на трёх языках; на остальных показываем запись цифрами, она понятна всегда */
const example = c => { if (['ru', 'en', 'it'].includes(lang(c))) return c.t('reminders_example'); const d = new Date(today(c) + 864e5), p = n => String(n).padStart(2, '0'); return `${p(d.getDate())}.${p(d.getMonth() + 1)}.${d.getFullYear()} 9:00`; };
function dayName(c, ms) {
  const now = new Date(today(c)), next = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1), d = new Date(ms);
  if (dayKey(ms) === now.toDateString()) return c.t('reminders_today'); if (dayKey(ms) === next.toDateString()) return c.t('reminders_tomorrow');
  const s = d.toLocaleDateString(lang(c) === 'en' ? 'en-GB' : lang(c), { weekday: 'long', day: 'numeric', month: 'long', year: d.getFullYear() === now.getFullYear() ? undefined : 'numeric' }); return s.charAt(0).toLocaleUpperCase(lang(c)) + s.slice(1);
}
/* отменить можно девять секунд: обычное сообщение гаснет слишком быстро */
function undoable(c, key, text, r) { const n = notice(c.t(key, { text: cut(text) }), { stay: true, closeLabel: c.t('close'), action: [c.t('reminders_undo'), () => c.run('reminders.undo', { key: r.undo })] }); setTimeout(() => n.remove(), 9000); }
const snooze = async (c, x, by) => { const r = await c.run('reminders.snooze', { id: x.id, by }); if (r) notice(c.t('reminders_moved', { when: r.when }), { closeLabel: c.t('close') }); };

function section(c) {
  const { t } = c, input = (label, ph, max) => h('input', { class: 'field', placeholder: ph, 'aria-label': label, maxlength: String(max), spellcheck: 'false', autocomplete: 'off' });
  const what = input(t('reminders_what'), t('reminders_ph'), 300), when = input(t('reminders_when'), example(c), 120), said = h('p', { class: 'fine rem-said', role: 'status' });
  const plain = ['ru', 'en', 'it'].includes(lang(c));
  const show = (text, kind) => { said.textContent = text; said.dataset.k = kind || ''; };
  const idle = () => show(plain ? t('reminders_hint', { x: t('reminders_hint_x'), y: t('reminders_hint_y') }) : '');
  // как понято время: ответы могут прийти не по порядку, верим только последнему
  let turn = 0, wait = 0;
  const check = () => { clearTimeout(wait); const n = ++turn; if (!when.value.trim() && !what.value.trim()) return idle(); wait = setTimeout(async () => {
    try { const r = await c.call('reminders.parse', { text: what.value, when: when.value }); if (n !== turn) return; if (r.ok) show(t('reminders_got', { when: r.when }), 'ok'); else if (r.past) show(t('reminders_past'), 'bad'); else if (when.value.trim()) show(t('reminders_unclear', { x: example(c) })); else idle(); } catch { /* нет связи: об этом скажет сама страница */ }
  }, 180); };
  let busy = false; const add = async () => { if (busy) return; busy = true; try { await save(); } finally { busy = false; } };      // двойной Enter не записывает дважды
  const save = async () => {
    if (!what.value.trim()) return what.focus(); clearTimeout(wait); turn++;
    if (!when.value.trim()) { const p = await c.call('reminders.parse', { text: what.value }).catch(() => null); if (p && !p.ok && !p.past) { idle(); return when.focus(); } }        // время можно написать и в первой строке
    const r = await c.run('reminders.add', { text: what.value, when: when.value }); if (!r) return check(); what.value = when.value = ''; show(t('reminders_saved', { when: r.when }), 'ok'); what.focus();
  };
  for (const el of [what, when]) { el.addEventListener('input', check); el.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); add(); } }); }

  const list = h('div', { class: 'rem-list' });
  function line(x) {
    const act = async (cmd, key) => { const r = await c.run('reminders.' + cmd, { id: x.id }); if (r) undoable(c, key, x.text, r); }, skip = x.repeat && !x.due;
    const late = h('button', { type: 'button', class: 'btn', 'aria-haspopup': 'menu', 'aria-label': `${t('reminders_snooze')}: ${x.text}`, on: { click: e => menu(e.currentTarget, [['10m', 'reminders_10m'], ['1h', 'reminders_1h'], ['tomorrow', 'reminders_next']].map(([by, k]) => ({ text: t(k), act: () => snooze(c, x, by) })), { align: 'right' }) } }, h('span', { text: t('reminders_snooze') }));
    const old = x.due && dayKey(x.at * 1000) !== dayKey(today(c));
    return h('li', { class: x.due ? 'due' : '', 'data-id': x.id }, h('b', { text: time(c, x) }), h('div', { class: 'rem-t' }, h('span', { text: x.text }), (x.repeat || old) && h('i', { text: x.repeat ? t('reminders_' + x.repeat) : dayName(c, x.at * 1000) })),
      h('div', { class: 'rem-a' }, late, ibtn('check', `${t(skip ? 'reminders_skip' : 'reminders_done')}: ${x.text}`, () => act('done', skip ? 'reminders_skipped' : 'reminders_finished')), ibtn('trash', `${t('reminders_delete')}: ${x.text}`, () => act('delete', 'reminders_deleted'))));
  }
  let day = '';
  function draw() {
    // строка с клавиатурным фокусом исчезает вместе с кнопкой: переводим его на соседнюю
    const at = document.activeElement, rows = [...list.querySelectorAll('li')], i = rows.findIndex(r => r.contains(at)), j = i < 0 ? -1 : [...rows[i].querySelectorAll('button')].indexOf(at);
    const all = items(c), groups = new Map(); day = dayKey(today(c));
    for (const x of all) { const k = x.due ? t(x.missed ? 'reminders_away' : 'reminders_now') : dayName(c, x.at * 1000); if (!groups.has(k)) groups.set(k, []); groups.get(k).push(x); }
    const order = [...groups].sort((a, b) => (b[1][0].due - a[1][0].due) || a[1][0].at - b[1][0].at), blocked = c.S.features.reminders && c.S.features.reminders.blocked;
    fill(list, blocked ? h('p', { class: 'fine' }, t('reminders_blocked')) : !all.length ? h('p', { class: 'none', text: t('reminders_none') }) : order.map(([name, xs]) => h('section', {}, h('h3', { text: name }), h('ul', {}, xs.map(line)))));
    if (i >= 0) { const now = [...list.querySelectorAll('li')], r = now.find(r => r.dataset.id === rows[i].dataset.id) || now[Math.min(i, now.length - 1)]; (r ? r.querySelectorAll('button')[Math.max(0, j)] : what).focus({ preventScroll: true }); }
  }
  const auto = btn(t('reminders_autostart'), () => c.run('autostart', { on: true })), foot = () => { auto.hidden = !!c.S.autostart || !c.S.windows; };
  idle(); draw(); foot(); c.live('feature:reminders', draw); c.live('autostart', foot); c.every(20000, () => { if (day !== dayKey(today(c))) draw(); });
  const el = part(t('reminders_title'), null, h('div', { class: 'rem-new' }, what, when, btn(t('reminders_add'), add)), said, list, h('div', { class: 'rem-foot' }, h('p', { class: 'fine', text: t('reminders_only') }), auto)); el.classList.add('rem'); return el;
}

/* Сообщения видны на любой странице. Показанное отмечает программа, поэтому после перезапуска оно не повторится. */
function start(c) {
  const told = new Set(), names = xs => { const s = xs.slice(0, 3).map(x => cut(x.text, 50)).join('; '); return xs.length > 3 ? c.t('reminders_rest', { text: s, n: xs.length - 3 }) : s; };
  const look = () => {
    const xs = items(c).filter(x => x.due && !x.seen && !told.has(x.id)); if (!xs.length) return; xs.forEach(x => told.add(x.id));
    const away = xs.filter(x => x.missed), now = xs.filter(x => !x.missed), closeLabel = c.t('close'), open = [c.t('reminders_show'), () => c.go('myday')];
    if (away.length) notice(c.t('reminders_missed', { text: names(away) }), { stay: true, closeLabel, action: open });
    if (now.length) notice(c.t(now.length > 1 ? 'reminders_fired_many' : 'reminders_fired', { text: names(now) }), { stay: true, closeLabel, action: now.length > 1 ? open : [c.t('reminders_later'), () => snooze(c, now[0], '10m')] });
    c.call('reminders.seen', { ids: xs.map(x => x.id) }).catch(() => {});
  };
  c.on('feature:reminders', look); look();
}
/* строки для быстрого поиска: что записано и куда за этим идти */
const palette = c => items(c).filter(x => !x.due).map(x => ({ id: x.id, text: x.text, hint: `${dayName(c, x.at * 1000)}, ${time(c, x)}`, run: () => c.go('myday') }));
export default { id: 'reminders', css: 'reminders.css', strings, sections: { myday: section }, start, palette };
