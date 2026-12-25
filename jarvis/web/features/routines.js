/* Сценарии: одна фраза, до пяти шагов. Раздел на странице «Инструменты», окно правки, ход выполнения. */
import { h, fill, btn, ibtn, choice, select, slider, dialog, notice } from '../ui.js';
import { ORDER as STYLES } from '../styles.js';

const strings = {
  routines: ['Сценарии', 'Routines', 'Routine'],
  routines_lead: ['Одна фраза, до пяти шагов подряд. Скажите или напишите её, и {name} сделает остальное.', 'One phrase, up to five steps in a row. Say it or type it, and {name} does the rest.', 'Una frase, fino a cinque passaggi di fila. Dilla o scrivila, e {name} fa il resto.'],
  routines_new: ['Новый сценарий', 'New routine', 'Nuova routine'], routines_edit: ['Сценарий', 'Routine', 'Routine'],
  routines_run: ['Запустить', 'Run', 'Avvia'], routines_run_x: ['Запустить: {x}', 'Run: {x}', 'Avvia: {x}'], routines_edit_x: ['Изменить: {x}', 'Edit: {x}', 'Modifica: {x}'], routines_del_x: ['Удалить: {x}', 'Delete: {x}', 'Elimina: {x}'],
  routines_deleted: ['Сценарий удалён', 'Routine deleted', 'Routine eliminata'], routines_undo: ['Вернуть', 'Undo', 'Annulla'], routines_unsaved: ['Правки не сохранены', 'Changes were not saved', 'Le modifiche non sono state salvate'], routines_reopen: ['Продолжить', 'Keep editing', 'Continua'],
  routines_ready: ['Готовые примеры', 'Ready examples', 'Esempi pronti'], routines_take: ['Взять', 'Add', 'Aggiungi'], routines_take_x: ['Взять пример: {x}', 'Add the example: {x}', 'Aggiungi l’esempio: {x}'],
  routines_now: ['Шаг {n} из {m}. Esc остановит', 'Step {n} of {m}. Esc stops it', 'Passaggio {n} di {m}. Esc per fermare'], routines_ending: ['Останавливаю после этого шага', 'Stopping after this step', 'Mi fermo dopo questo passaggio'], routines_done: ['Готово', 'Done', 'Fatto'], routines_stopped: ['Остановлено на шаге {n}', 'Stopped at step {n}', 'Fermata al passaggio {n}'], routines_failed: ['Шаг {n} не выполнен, дальше не пошли', 'Step {n} failed, so the rest was skipped', 'Passaggio {n} non riuscito, il resto è stato saltato'],
  routines_w_denied: ['Вы не разрешили эту команду', 'You did not allow this command', 'Non hai consentito questo comando'], routines_w_missing: ['Программа не найдена. Проверьте название', 'The program was not found. Check the name', 'Programma non trovato. Controlla il nome'], routines_w_blocked: ['Команда опасна, {name} её не выполняет', 'The command is dangerous, {name} will not run it', 'Il comando è pericoloso, {name} non lo esegue'], routines_w_slow: ['Команда не завершилась вовремя', 'The command did not finish in time', 'Il comando non è terminato in tempo'], routines_w_auto: ['Начался режим «Сделаю сам»', '“Do it myself” has started', 'È iniziato «Faccio da solo»'], routines_w_other: ['Не получилось', 'It did not work', 'Non ha funzionato'],
  // шаги словами
  routines_s_site: ['Открыть {x}', 'Open {x}', 'Apri {x}'], routines_s_app: ['Запустить {x}', 'Start {x}', 'Avvia {x}'], routines_s_volume: ['Громкость {x} %', 'Volume {x}%', 'Volume {x} %'], routines_s_say: ['Сказать «{x}»', 'Say “{x}”', 'Di’ «{x}»'], routines_s_wait: ['Подождать {x}', 'Wait {x}', 'Attendi {x}'], routines_s_style: ['Включить стиль «{x}»', 'Switch to the {x} style', 'Passa allo stile {x}'], routines_s_on: ['Включить «{x}»', 'Turn on “{x}”', 'Attiva «{x}»'], routines_s_off: ['Выключить «{x}»', 'Turn off “{x}”', 'Disattiva «{x}»'], routines_s_command: ['Команда', 'Command', 'Comando'],
  'routines_m_play-pause': ['Музыка: пауза или продолжить', 'Music: pause or resume', 'Musica: pausa o riprendi'], routines_m_next: ['Музыка: следующая запись', 'Music: next track', 'Musica: brano successivo'], routines_m_previous: ['Музыка: предыдущая запись', 'Music: previous track', 'Musica: brano precedente'], routines_m_stop: ['Музыка: остановить', 'Music: stop', 'Musica: ferma'],
  // окно правки
  routines_phrase: ['Фраза', 'Phrase', 'Frase'], routines_phrase_ph: ['рабочий режим', 'good night', 'buonanotte'], routines_phrase_hint: ['Регистр и знаки не важны. Можно сказать и со словом «запусти»', 'Capitals and punctuation do not matter. “Run” before it works too', 'Maiuscole e punteggiatura non contano. Funziona anche con «avvia» davanti'],
  routines_steps: ['Шаги', 'Steps', 'Passaggi'], routines_add: ['Добавить шаг', 'Add a step', 'Aggiungi un passaggio'], routines_keys: ['Alt и стрелка вверх или вниз переставляют шаг', 'Alt with the up or down arrow moves a step', 'Alt con la freccia su o giù sposta il passaggio'],
  routines_step: ['Шаг {n}', 'Step {n}', 'Passaggio {n}'], routines_up: ['Шаг {n}: выше', 'Step {n}: move up', 'Passaggio {n}: sposta su'], routines_down: ['Шаг {n}: ниже', 'Step {n}: move down', 'Passaggio {n}: sposta giù'], routines_rm: ['Шаг {n}: убрать', 'Step {n}: remove', 'Passaggio {n}: rimuovi'], routines_moved: ['Теперь это шаг {n}', 'This is step {n} now', 'Ora è il passaggio {n}'],
  routines_k_site: ['Открыть сайт', 'Open a site', 'Aprire un sito'], routines_k_app: ['Запустить программу', 'Start a program', 'Avviare un programma'], routines_k_volume: ['Поставить громкость', 'Set the volume', 'Regolare il volume'], routines_k_media: ['Управлять музыкой', 'Control music', 'Controllare la musica'], routines_k_say: ['Сказать фразу', 'Say a phrase', 'Dire una frase'], routines_k_wait: ['Подождать', 'Wait', 'Attendere'], routines_k_setting: ['Изменить настройку', 'Change a setting', 'Cambiare un’impostazione'], routines_k_command: ['Выполнить команду', 'Run a command', 'Eseguire un comando'],
  routines_app_hint: ['Название программы или полный путь к файлу', 'A program name or the full path to a file', 'Il nome di un programma o il percorso completo di un file'], routines_say_ph: ['Хорошего дня', 'Have a good day', 'Buona giornata'], routines_command_hint: ['PowerShell. {name} спросит разрешение при каждом запуске', 'PowerShell. {name} asks for permission on every run', 'PowerShell. {name} chiede il permesso a ogni avvio'],
  routines_on: ['Включить', 'Turn on', 'Attiva'], routines_off: ['Выключить', 'Turn off', 'Disattiva'],
  // примеры
  routines_e1: ['Рабочий режим', 'Work mode', 'Modalità lavoro'], routines_e1_h: ['Тише звук, открыть календарь, напомнить о главном', 'Lower the volume, open the calendar, a word to begin with', 'Abbassa il volume, apre il calendario, una parola per iniziare'], routines_e1_say: ['Начните с самого важного.', 'Start with what matters most.', 'Inizia dalla cosa più importante.'],
  routines_e2: ['Спокойной ночи', 'Good night', 'Buonanotte'], routines_e2_h: ['Остановить музыку, попрощаться, перестать слушать', 'Stop the music, say good night, stop listening', 'Ferma la musica, saluta, smette di ascoltare'], routines_e2_say: ['Спокойной ночи. До завтра.', 'Good night. See you tomorrow.', 'Buonanotte. A domani.'],
  routines_e3: ['Короткий перерыв', 'Short break', 'Pausa breve'], routines_e3_h: ['Пять минут тишины, затем позвать обратно', 'Five quiet minutes, then a call back', 'Cinque minuti di silenzio, poi ti richiama'], routines_e3_say: ['Встаньте и посмотрите вдаль.', 'Stand up and look into the distance.', 'Alzati e guarda lontano.'], routines_e3_end: ['Перерыв окончен.', 'The break is over.', 'La pausa è finita.'],
};

const KINDS = ['site', 'app', 'volume', 'media', 'say', 'wait', 'setting', 'command'], MEDIA = ['play-pause', 'next', 'previous', 'stop'];
const WAITS = [1, 2, 3, 5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 240, 300, 420, 600];
const BLANK = { kind: 'site', url: '', name: '', percent: 30, action: 'play-pause', text: '', seconds: 10, path: 'ui_theme', style: 'green', on: true, command: '' };
const EXAMPLES = t => [
  { phrase: t('routines_e1'), hint: t('routines_e1_h'), steps: [{ kind: 'volume', percent: 30 }, { kind: 'site', url: 'https://calendar.google.com' }, { kind: 'say', text: t('routines_e1_say') }] },
  { phrase: t('routines_e2'), hint: t('routines_e2_h'), steps: [{ kind: 'media', action: 'stop' }, { kind: 'say', text: t('routines_e2_say') }, { kind: 'setting', path: 'always_listen', value: false }] },
  { phrase: t('routines_e3'), hint: t('routines_e3_h'), steps: [{ kind: 'say', text: t('routines_e3_say') }, { kind: 'wait', seconds: 300 }, { kind: 'say', text: t('routines_e3_end') }] },
];
const lasts = (t, s) => [s >= 60 && `${Math.floor(s / 60)} ${t('min_s')}`, s % 60 && `${s % 60} ${t('s_s')}`].filter(Boolean).join(' ');
const plain = s => s.replace(/\s+/g, ' ').trim().toLowerCase();
const data = c => { const d = c.S.features.routines || {}; return { items: d.items || [], run: d.run || null, max: d.max || 5 }; };

function words(t, s) {
  if (s.kind === 'command') return [t('routines_s_command'), ' ', h('code', { text: s.command })];
  if (s.kind === 'media') return t('routines_m_' + s.action);
  if (s.kind === 'setting') return s.path === 'ui_theme' ? t('routines_s_style', { x: t('t_' + s.value) }) : t(s.value ? 'routines_s_on' : 'routines_s_off', { x: t(s.path === 'local_mode' ? 'local_only' : 'always') });
  return t('routines_s_' + s.kind, { x: { site: (s.url || '').replace(/^https?:\/\/(www\.)?|\/$/g, ''), app: s.name, volume: s.percent, say: s.text, wait: lasts(t, s.seconds) }[s.kind] });
}

/* ---------- раздел ---------- */
function section(c) {
  const { t } = c, list = h('ul', { class: 'rt-list' }), ready = h('div', { class: 'rt-ready' }), live = h('p', { class: 'rt-live', role: 'status' }), add = btn(t('routines_new'), () => editor(c), { icon: 'plus' });
  let told = '';
  const mark = (el, k) => { el.dataset.f = k; return el; };
  const state = r => {
    if (r.status === 'run') return r.stopping ? t('routines_ending') : t('routines_now', { n: r.step + 1, m: r.total });
    return r.status === 'done' ? t('routines_done') : t(r.status === 'stop' ? 'routines_stopped' : 'routines_failed', { n: r.step + 1 });
  };
  const recipe = (x, run) => {
    const r = run && run.id === x.id ? run : null, on = !!r && r.status === 'run', at = i => !r ? '' : r.status === 'done' || i < r.step ? 'ok' : i > r.step ? 'wait' : r.status;
    const steps = x.steps.map((s, i) => { const k = at(i); return h('li', { class: k, 'aria-current': k === 'run' && 'step' }, h('b', { text: i + 1 }), h('span', {}, words(t, s), k === 'fail' && h('i', { text: r.why === 'other' && r.detail || t('routines_w_' + r.why) }))); });
    return h('li', { class: r ? 'rt ' + r.status : 'rt' },
      h('div', { class: 'rt-h' }, h('h3', { text: x.phrase }), !on && h('div', { class: 'rt-a' }, mark(ibtn('pencil', t('routines_edit_x', { x: x.phrase }), () => editor(c, x)), x.id + 'edit'), mark(ibtn('trash', t('routines_del_x', { x: x.phrase }), () => drop(x)), x.id + 'del'))),
      h('ol', {}, steps), h('div', { class: 'rt-f' }, on ? act(t('stop'), () => c.run('routines.stop'), x.id + 'go') : act(t('routines_run'), () => c.run('routines.run', { id: x.id }), x.id + 'go', run && run.status === 'run', t('routines_run_x', { x: x.phrase })), r && h('span', { class: 'fine', text: state(r) })));
  };
  const act = (label, fn, k, off, full) => { const b = mark(btn(label, fn, { disabled: !!off }), k); if (full) b.setAttribute('aria-label', full); return b; };
  const drop = async x => { if (await c.run('routines.delete', { id: x.id }) === false) return; add.focus(); notice(t('routines_deleted'), { closeLabel: t('close'), action: [t('routines_undo'), () => c.run('routines.save', { phrase: x.phrase, steps: x.steps })] }); };
  const draw = () => {
    const d = data(c), was = document.activeElement, k = was && list.contains(was) ? was.dataset.f : '', have = d.items.map(x => plain(x.phrase)), left = EXAMPLES(t).filter(x => !have.includes(plain(x.phrase)));
    fill(list, d.items.map(x => recipe(x, d.run)));
    if (k) { const el = list.querySelector(`[data-f="${k}"]`); if (el) el.focus({ preventScroll: true }); }      // кнопки созданы заново: возвращаем место с клавиатуры
    fill(ready, left.length > 0 && [h('h3', { text: t('routines_ready') }), h('div', { class: 'rows' }, left.map(x => { const b = btn(t('routines_take'), async () => { if (await c.run('routines.save', { phrase: x.phrase, steps: x.steps }) !== false) add.focus(); }); b.setAttribute('aria-label', t('routines_take_x', { x: x.phrase })); return h('div', { class: 'row' }, h('div', { class: 'row-l' }, h('span', { class: 'row-t', text: x.phrase }), h('span', { class: 'row-h', text: x.hint })), h('div', { class: 'row-c' }, b)); }))]);
    const s = d.run ? state(d.run) : ''; if (s !== told) live.textContent = told = s;
  };
  draw(); c.live('feature:routines', draw);
  return h('section', { class: 'part rt-part' }, h('h2', { text: t('routines') }), h('p', { class: 'sub', text: t('routines_lead') }), list, h('div', { class: 'acts' }, add), ready, live);
}

/* ---------- окно правки ---------- */
function editor(c, x, draft) {
  const { t } = c, max = data(c).max, open = s => ({ ...BLANK, ...s, ...(s.kind === 'setting' ? s.path === 'ui_theme' ? { style: s.value } : { on: s.value } : {}) });
  const w = draft || { phrase: x ? x.phrase : '', steps: x ? x.steps.map(open) : [{ ...BLANK }] }, first = JSON.stringify(w); let kept = false;
  const phrase = h('input', { class: 'field rt-phrase', value: w.phrase, maxlength: '60', placeholder: t('routines_phrase_ph'), spellcheck: 'false', autocomplete: 'off', on: { input: () => { w.phrase = phrase.value; } } });
  const list = h('ol', { class: 'rt-edit' }), err = h('p', { class: 'err', role: 'alert' }), live = h('p', { class: 'rt-live', role: 'status' });
  const add = btn(t('routines_add'), () => { w.steps.push({ ...BLANK }); draw(w.steps.length - 1, 'val'); }, { icon: 'plus' });
  const text = (s, k, i, ph, hint, limit) => { const el = h('input', { class: 'field' + (k === 'command' ? ' rt-mono' : ''), 'data-f': 'val', value: s[k], placeholder: ph, maxlength: limit, spellcheck: k === 'text' ? 'true' : 'false', autocomplete: 'off', 'aria-label': `${t('routines_step', { n: i + 1 })}: ${t('routines_k_' + s.kind)}`, on: { input: () => { s[k] = el.value; } } }); return hint ? [el, h('p', { class: 'fine', text: hint })] : el; };
  const form = (s, i) => {
    const label = t('routines_k_' + s.kind);
    switch (s.kind) {
      case 'site': return text(s, 'url', i, 'youtube.com', '', '2000');
      case 'app': return text(s, 'name', i, 'notepad', t('routines_app_hint'), '260');
      case 'say': return text(s, 'text', i, t('routines_say_ph'), '', '300');
      case 'command': return text(s, 'command', i, 'Get-Date', t('routines_command_hint'), '1000');
      case 'volume': return slider({ value: s.percent, min: 0, max: 100, step: 5, label, show: n => n + (c.S.settings.ui_lang === 'en' ? '%' : ' %'), input: n => { s.percent = n; } });
      case 'wait': return slider({ value: WAITS.reduce((b, v, k) => Math.abs(v - s.seconds) < Math.abs(WAITS[b] - s.seconds) ? k : b, 0), min: 0, max: WAITS.length - 1, label, show: k => lasts(t, WAITS[k]), input: k => { s.seconds = WAITS[k]; } });
      case 'media': return select({ value: s.action, label, options: MEDIA.map(m => [m, t('routines_m_' + m)]), change: v => { s.action = v; } });
      default: return h('div', { class: 'rt-set' }, select({ value: s.path, label, options: [['ui_theme', t('look')], ['always_listen', t('always')], ['local_mode', t('local_only')]], change: v => { s.path = v; draw(i, 'val'); } }),
        s.path === 'ui_theme' ? select({ value: s.style, label: t('look'), options: STYLES.map(k => [k, t('t_' + k)]), change: v => { s.style = v; } }) : choice({ value: s.on, label: t(s.path === 'local_mode' ? 'local_only' : 'always'), options: [[true, t('routines_on')], [false, t('routines_off')]], change: v => { s.on = v; } }));
    }
  };
  const move = (i, d, f) => { const j = i + d; if (j < 0 || j >= w.steps.length) return; [w.steps[i], w.steps[j]] = [w.steps[j], w.steps[i]]; draw(j, f); live.textContent = t('routines_moved', { n: j + 1 }); };
  const draw = (i = -1, f = 'kind') => {
    fill(list, w.steps.map((s, n) => {
      const kind = select({ value: s.kind, label: `${t('routines_step', { n: n + 1 })}: ${t('routines_k_' + s.kind)}`, options: KINDS.map(k => [k, t('routines_k_' + k)]), change: v => { s.kind = v; draw(n, 'val'); } }); kind.dataset.f = 'kind';
      const tool = (name, key, fn, off) => { const b = ibtn(name, t('routines_' + key, { n: n + 1 }), fn, { size: 16 }); b.dataset.f = key; b.disabled = off; return b; };
      const li = h('li', {}, h('b', { text: n + 1 }), kind, h('div', { class: 'rt-a' }, tool('up', 'up', () => move(n, -1, 'up'), n === 0), tool('down', 'down', () => move(n, 1, 'down'), n === w.steps.length - 1), tool('trash', 'rm', () => { w.steps.splice(n, 1); w.steps.length ? draw(Math.min(n, w.steps.length - 1), 'rm') : (draw(), add.focus()); }, false)), h('div', { class: 'rt-v' }, form(s, n)));
      li.addEventListener('keydown', e => { if (e.altKey && (e.key === 'ArrowUp' || e.key === 'ArrowDown')) { e.preventDefault(); e.stopPropagation(); const o = e.target.closest('[data-f]'); move(n, e.key === 'ArrowUp' ? -1 : 1, o ? o.dataset.f : 'val'); } }, true);      // раньше списка: он открывается той же стрелкой
      return li;
    }));
    add.disabled = w.steps.length >= max; if (i < 0) return;
    const li = list.children[i], pick = k => li.querySelector(k === 'val' ? '.rt-v :is(input, button)' : `[data-f="${k}"]:not(:disabled)`), el = pick(f) || pick(f === 'up' ? 'down' : 'up') || pick('kind'); if (el) el.focus();
  };
  const send = s => ({ site: { url: s.url }, app: { name: s.name }, volume: { percent: s.percent }, media: { action: s.action }, say: { text: s.text }, wait: { seconds: s.seconds }, setting: { path: s.path, value: s.path === 'ui_theme' ? s.style : s.on }, command: { command: s.command } })[s.kind];
  const save = btn(t('save'), async () => {
    err.textContent = ''; save.disabled = true;
    try { await c.call('routines.save', { id: x ? x.id : '', phrase: w.phrase, steps: w.steps.map(s => ({ kind: s.kind, ...send(s) })) }); kept = true; d.close(); }
    catch (e) { err.textContent = e.message; err.scrollIntoView({ block: 'nearest' }); const empty = [phrase, ...list.querySelectorAll('.rt-v input:not([type=range])')].find(el => !el.value.trim()); if (empty) empty.focus(); }
    save.disabled = false;
  }, { main: true });
  draw();
  const d = dialog({ title: t(x ? 'routines_edit' : 'routines_new'), closeLabel: t('close'), first: phrase, actions: [btn(t('cancel'), () => d.close()), save],
    body: [h('label', { class: 'f' }, h('span', { text: t('routines_phrase') }), phrase), h('p', { class: 'fine', text: t('routines_phrase_hint') }), h('h3', { class: 'rt-t', text: t('routines_steps') }), list, h('div', { class: 'rt-more' }, add, h('span', { class: 'fine', text: t('routines_keys') })), err, live],
    onclose: () => { if (!kept && JSON.stringify(w) !== first) notice(t('routines_unsaved'), { warn: true, closeLabel: t('close'), action: [t('routines_reopen'), () => editor(c, x, w)] }); } });
  d.classList.add('rt-dlg'); d.dataset.keep = '1';      // нажатие мимо окна не должно терять шаги
  d.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.tagName === 'INPUT' && !e.isComposing) { e.preventDefault(); save.click(); } });
}

/* ---------- всегда, на любой странице ---------- */
function start(c) {
  const run = () => (c.S.features.routines || {}).run;
  addEventListener('keydown', e => {
    const r = run(); if (e.key !== 'Escape' || e.defaultPrevented || !r || r.status !== 'run' || document.querySelector('dialog[open], .menu') || e.target.closest && e.target.closest('.field')) return;
    c.run('routines.stop');
  });
  // По косточке на шаг. ctx.live живёт до смены страницы, а косточки нужны всегда, поэтому сверяемся по времени
  let seen = null, off = 0;
  setInterval(() => {
    const r = run() || null, stage = window.pear && window.pear.stage; if (r === seen || !stage || typeof stage.lamps !== 'function') return; seen = r; clearTimeout(off);
    if (!r) return stage.lamps('routine', null);
    stage.lamps('routine', [0, 1, 2, 3, 4].map(i => i >= r.total ? 0 : r.status === 'done' || i < r.step ? 1 : i === r.step && r.status === 'run' ? .5 : .06));
    if (r.status !== 'run') off = setTimeout(() => stage.lamps('routine', null), 2500);
  }, 200);
}

export default { id: 'routines', strings, css: 'routines.css', sections: { tools: section }, start };
