/* Таймер работы. Время считает программа (features/focus.py), здесь — строка, кнопки, семь дней и косточки внутри груши. */
import { h, fill, btn, choice, field, toggle } from '../ui.js';
import { part, row } from '../pages.js';
import { resolve } from '../styles.js';

const strings = {
  focus_title: ['Работа без отвлечений', 'Focus', 'Concentrazione'],
  focus_plan: ['{focus}, потом {rest} отдыха', '{focus}, then {rest} of rest', '{focus}, poi {rest} di pausa'],
  focus_min_one: ['{n} минута', '{n} minute', '{n} minuto'], focus_min_few: ['{n} минуты', '{n} minutes', '{n} minuti'], focus_min_many: ['{n} минут', '{n} minutes', '{n} minuti'],
  focus_h_one: ['{n} час', '{n} hour', '{n} ora'], focus_h_few: ['{n} часа', '{n} hours', '{n} ore'], focus_h_many: ['{n} часов', '{n} hours', '{n} ore'],
  focus_left_one: ['Осталась {n} минута', '{n} minute left', 'Manca {n} minuto'], focus_left_few: ['Осталось {n} минуты', '{n} minutes left', 'Mancano {n} minuti'], focus_left_many: ['Осталось {n} минут', '{n} minutes left', 'Mancano {n} minuti'],
  focus_left_less: ['Осталось меньше минуты', 'Less than a minute left', 'Manca meno di un minuto'],
  focus_till: ['До {t}, потом {rest} отдыха.', 'Until {t}, then {rest} of rest.', 'Fino alle {t}, poi {rest} di pausa.'], focus_resting: ['Отдых до {t}.', 'Rest until {t}.', 'Pausa fino alle {t}.'], focus_paused: ['На паузе.', 'Paused.', 'In pausa.'],
  focus_length: ['Работа и отдых, минут', 'Focus and rest, minutes', 'Lavoro e pausa, minuti'], focus_custom: ['Свои', 'Custom', 'A scelta'], focus_work_min: ['Работа, минут', 'Focus, minutes', 'Lavoro, minuti'], focus_rest_min: ['Отдых, минут', 'Rest, minutes', 'Pausa, minuti'],
  focus_custom_label: ['Своё время', 'Your own times', 'I tuoi tempi'], focus_custom_hint: ['Работа от 5 до 180, отдых от 1 до 60', 'Focus 5 to 180, rest 1 to 60', 'Lavoro da 5 a 180, pausa da 1 a 60'],
  focus_task: ['Над чем работаете', 'What you are working on', 'A cosa lavori'], focus_task_ph: ['Можно не заполнять', 'Optional', 'Facoltativo'],
  focus_quiet: ['Не слушать, пока работаю', 'Do not listen while I focus', 'Non ascoltare mentre lavoro'], focus_quiet_hint: ['Если включено «Слушать всегда», микрофон ответит только на кнопку', 'With “always listen” on, the microphone answers only to the button', 'Con l’ascolto continuo attivo, il microfono risponde solo al pulsante'],
  focus_start: ['Начать', 'Start', 'Inizia'], focus_pause: ['Пауза', 'Pause', 'Pausa'], focus_resume: ['Продолжить', 'Resume', 'Riprendi'], focus_skip: ['Сразу к отдыху', 'Skip to rest', 'Vai alla pausa'], focus_again: ['Снова за работу', 'Skip the rest', 'Salta la pausa'], focus_finish: ['Закончить', 'Finish', 'Termina'],
  focus_week: ['За семь дней: {t}.', 'Over seven days: {t}.', 'In sette giorni: {t}.'], focus_week_none: ['За семь дней сессий не было.', 'No sessions in the last seven days.', 'Nessuna sessione negli ultimi sette giorni.'], focus_today: ['Сегодня', 'Today', 'Oggi'], focus_zero: ['не было', 'none', 'nessuna'],
};
const PLANS = [[25, 5], [50, 10], [90, 15]];
const lang = c => c.S.settings.ui_lang, data = c => c.S && c.S.features.focus || {};
const form = (c, n) => { const k = new Intl.PluralRules(lang(c)).select(n); return k === 'one' || k === 'few' ? k : 'many'; };
const word = (c, kind, n) => c.t(`focus_${kind}_${form(c, n)}`, { n });
const span = (c, sec) => { const m = Math.floor(sec / 60), a = Math.floor(m / 60), b = m % 60; return [a && word(c, 'h', a), (b || !a) && word(c, 'min', b)].filter(Boolean).join(' '); };
const at = (c, ts) => new Date(ts * 1000).toLocaleTimeString(lang(c), { hour: '2-digit', minute: '2-digit' });

/* пять косточек: каждая — пятая часть работы, гаснут по очереди; на отдыхе горят все */
const lamps = s => !s ? null : s.phase === 'rest' ? [1, 1, 1, 1, 1] : [0, 1, 2, 3, 4].map(i => Math.min(1, Math.max(0, i + 1 - (1 - s.left / s.total) * 5)));
const inside = c => !resolve(c.S.theme).look.kind && !c.S.settings.ui_left_hidden.includes('orb');      // косточки видны только в стеклянных фигурах: у них kind не задан

function section(c) {
  const { t } = c, line = h('p', { class: 'focus-line' }), sub = h('p', { class: 'sub' }), work = h('p', { class: 'focus-task' }), marks = h('div', { class: 'focus-marks', 'aria-hidden': 'true' }, [0, 1, 2, 3, 4].map(() => h('i')));
  const mins = () => c.S.settings['focus.minutes'], rest = () => c.S.settings['focus.rest']; let own = !PLANS.some(p => p[0] === mins() && p[1] === rest());
  // выбор времени
  const set = async (m, r) => { try { if (m !== mins()) await c.save('focus.minutes', m); if (r !== rest()) await c.save('focus.rest', r); } catch { /* причина уже показана */ } draw(); };
  const plan = choice({ value: '', label: t('focus_length'), options: [...PLANS.map(p => [p.join('/'), p.join(' / ')]), ['own', t('focus_custom')]], change: v => { own = v === 'own'; if (own) { draw(); a.focus(); a.select(); } else set(...v.split('/').map(Number)); } });
  const num = (label, get, path) => { const el = field({ value: String(get()), label, change: v => { const n = Math.round(Number(v.replace(',', '.'))); if (v.trim() && Number.isFinite(n)) c.save(path, n).then(draw, draw); else draw(); } }); el.classList.add('num'); el.inputMode = 'numeric'; el.maxLength = 3; return el; };
  const a = num(t('focus_work_min'), mins, 'focus.minutes'), b = num(t('focus_rest_min'), rest, 'focus.rest'), ownRow = row(t('focus_custom_label'), t('focus_custom_hint'), h('div', { class: 'pair' }, a, h('span', { text: '/' }), b));
  const task = h('input', { class: 'field', maxlength: '120', placeholder: t('focus_task_ph'), 'aria-label': t('focus_task'), spellcheck: 'false', autocomplete: 'off', on: { keydown: e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); start(); } } } });
  const quiet = toggle(c.S.settings['focus.quiet'], v => c.save('focus.quiet', v), t('focus_quiet'));
  const start = () => { if (document.activeElement && el.contains(document.activeElement)) document.activeElement.blur(); return c.run('focus.start', { minutes: Number(a.value) && own ? Math.round(Number(a.value)) : mins(), rest: Number(b.value) && own ? Math.round(Number(b.value)) : rest(), task: task.value }); };
  const setup = h('div', { class: 'rows' }, row(t('focus_length'), null, plan), ownRow, row(t('focus_task'), null, task), row(t('focus_quiet'), t('focus_quiet_hint'), quiet));
  const acts = h('div', { class: 'acts' }), week = h('div', { class: 'focus-week' });
  const buttons = s => { const go = (key, cmd, o) => btn(t('focus_' + key), () => c.run('focus.' + cmd), o); return !s ? [btn(t('focus_start'), start, { main: true })] : [s.paused ? go('resume', 'resume', { main: true }) : go('pause', 'pause'), go(s.phase === 'rest' ? 'again' : 'skip', 'skip'), go('finish', 'finish')]; };
  let shown = null;
  function draw() {
    const d = data(c), s = d.session || null, days = d.week || [], n = s && Math.ceil(s.left / 60);
    line.textContent = !s ? t('focus_plan', { focus: word(c, 'min', mins()), rest: word(c, 'min', rest()) }) : s.left < 60 ? t('focus_left_less') : word(c, 'left', n);
    sub.hidden = !s; if (s) sub.textContent = s.paused ? t('focus_paused') : s.phase === 'rest' ? t('focus_resting', { t: at(c, s.end) }) : t('focus_till', { t: at(c, s.end), rest: word(c, 'min', s.rest) });
    work.hidden = !(s && s.task); work.textContent = s ? s.task : ''; setup.hidden = !!s; ownRow.hidden = !own; plan.set(own ? 'own' : `${mins()}/${rest()}`); a.set(String(mins())); b.set(String(rest()));
    marks.hidden = !s; const l = lamps(s); marks.classList.toggle('need', !inside(c)); if (l) l.forEach((v, i) => marks.children[i].style.setProperty('--v', v));
    const key = s ? s.phase + s.paused : ''; if (key !== shown) { const had = shown !== null && (acts.contains(document.activeElement) || document.activeElement === document.body && draw.hit); shown = key; fill(acts, buttons(s)); if (had) acts.firstChild.focus({ preventScroll: true }); }
    const total = days.reduce((x, y) => x + y.s, 0), top = Math.max(3600, ...days.map(x => x.s));
    fill(week, h('p', { class: 'fine', text: total < 60 ? t('focus_week_none') : t('focus_week', { t: span(c, total) }) }), total >= 60 && h('ul', {}, days.map((x, i) => {
      const name = i === 6 ? t('focus_today') : new Date(x.day + 'T12:00').toLocaleDateString(lang(c), { weekday: 'long' });
      return h('li', { class: i === 6 ? 'now' : '' }, h('span', { text: name.charAt(0).toLocaleUpperCase(lang(c)) + name.slice(1) }), h('i', { vars: { '--p': x.s < 60 ? 0 : x.s / top } }), h('b', { text: x.s < 60 ? t('focus_zero') : span(c, x.s) }));
    })));
  }
  acts.addEventListener('keydown', e => { draw.hit = e.key === 'Enter' || e.key === ' '; }); acts.addEventListener('pointerdown', () => { draw.hit = false; });       // с клавиатуры фокус остаётся на кнопках
  const el = part(t('focus_title'), null, line, marks, work, sub, setup, acts, week); el.classList.add('focus');
  draw(); c.live(['feature:focus', 'look'], draw);
  c.live('settings', m => { quiet.set(c.S.settings['focus.quiet']); if (m && m.values && ('focus.minutes' in m.values || 'focus.rest' in m.values || 'ui_left_hidden' in m.values)) { if (!el.contains(document.activeElement)) own = own || !PLANS.some(p => p[0] === mins() && p[1] === rest()); draw(); } });
  return el;
}

/* Косточки живут на всех страницах, а подписки ctx.live снимаются при переходе, поэтому сверяемся раз в полсекунды */
function start(c) {
  let mine = null;
  setInterval(() => {
    const stage = window.pear && window.pear.stage; if (!stage || !c.S || stage.mode === 'boot') return;           // при запуске косточки показывают пять проверок
    const l = lamps(data(c).session), key = l && l.join();
    if (key !== mine) { mine = key; stage.lamps('focus', l); }
  }, 500);
}
export default { id: 'focus', css: 'focus.css', strings, sections: { myday: section }, start };
