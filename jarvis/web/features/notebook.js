/* Заметки и списки: один разлинованный лист. Пишем в первой пустой строке, вычёркиваем одним росчерком. */
import { h, fill, icon, btn, ibtn, choice, dialog, notice } from '../ui.js';

const memo = { list: 'notes', draft: {}, edit: null };       // недописанное переживает смену страницы, языка и связи
const LINES = 7;                                             // столько строк видно на пустом листе
let queue = Promise.resolve();                               // команды по одной: быстрые нажатия выполняются по порядку

function sheet(c) {
  const { t } = c, data = () => c.S.features.notebook || {}, lists = () => data().lists || [];
  if (!lists().length) return null;
  const list = () => lists().find(x => x.id === memo.list) || lists()[0], run = (cmd, args) => queue = queue.then(() => c.run('notebook.' + cmd, args));
  const names = h('div', { class: 'nb-lists' }), rows = h('ul', { class: 'nb-rows' }), said = h('p', { class: 'nb-said', role: 'status' }), els = new Map(); let shown = '', sig = '';
  const grow = el => { el.style.height = '0'; el.style.height = el.scrollHeight + 'px'; };
  const line = (label, o) => { const el = h('textarea', { rows: '1', class: 'nb-in', 'aria-label': label, maxlength: String(data().max_text || 2000), ...o }); el.addEventListener('input', () => grow(el)); return el; };

  /* первая пустая строка */
  const write = line(t('notebook_write'), { placeholder: t('notebook_write') });
  const add = async () => {
    const text = write.value.trim(), to = memo.list; if (!text) return; write.value = memo.draft[to] = ''; grow(write);
    if (await run('add', { list: to, text }) === false && !memo.draft[to]) { memo.draft[to] = text; if (memo.list === to) { write.value = text; grow(write); } } else if (write.isConnected && document.activeElement === write) write.scrollIntoView({ block: 'nearest' });
  };
  write.addEventListener('input', () => { memo.draft[memo.list] = write.value; });
  write.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); add(); } else if (e.key === 'ArrowUp' && !e.altKey && !write.value && rows.lastChild) { e.preventDefault(); rows.lastChild.word.focus(); } });
  const paper = h('div', { class: 'nb-paper', on: { click: e => { if (e.target === paper || e.target === blank) write.focus(); } } }, rows, h('div', { class: 'nb-row nb-new' }, h('i'), write));
  const blank = h('div', { class: 'nb-blank', 'aria-hidden': 'true' }); paper.append(blank);

  /* удаление всегда с возвратом */
  const back = async (text, r) => {
    if (!r || !r.undo) return; let n; const undo = async () => { const x = await run('undo', { undo: r.undo }); if (!x) return; if (lists().some(l => l.id === x.list)) show(x.list); const li = els.get(x.id); if (li) li.word.focus(); };
    n = notice(text, { action: [t('notebook_undo'), undo], stay: true, closeLabel: t('close') }); setTimeout(() => n.remove(), 12000);
  };
  const drop = async li => { const next = li.nextSibling || li.previousSibling, r = await run('delete', { id: li.dataset.id }); if (!r) return; (next && next.isConnected ? next.word : write).focus(); back(t('notebook_deleted'), r); };
  const move = async (li, by, from) => { if (by < 0 ? !li.previousSibling : !li.nextSibling) return; const r = await run('move', { id: li.dataset.id, by }); if (r) { said.textContent = t('notebook_moved', { n: r.place, all: r.of }); (from.disabled ? li.word : from).focus(); } };

  /* правка на месте: слова превращаются в поле и обратно */
  function edit(li, text) {
    if (li.field) return li.field.focus(); const f = li.field = line(t('notebook_edit')); let over = false; f.value = text === undefined ? li.item.text : text; memo.edit = { id: li.dataset.id, text: f.value };
    const end = async (keep, focus) => {
      if (over) return; over = true; const v = f.value.trim(), id = li.dataset.id; memo.edit = null; li.field = null; if (f.isConnected) f.replaceWith(li.word); if (focus) li.word.focus();
      if (!keep || v === li.item.text) return; if (!v) return drop(li); const old = li.item.text; li.mark.textContent = v;
      if (await run('edit', { id, text: v }) === false) { li.mark.textContent = old; if (!memo.draft[memo.list]) { memo.draft[memo.list] = write.value = v; grow(write); } }          // отказ: написанное остаётся в пустой строке
    };
    f.addEventListener('input', () => { memo.edit = { id: li.dataset.id, text: f.value }; }); f.addEventListener('blur', () => { if (!li.moving && f.isConnected) end(true); });
    f.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); end(true, true); } else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); end(false, true); } });
    li.word.replaceWith(f); grow(f); f.focus(); f.setSelectionRange(f.value.length, f.value.length);
  }
  function make(item) {
    const mark = h('span'), word = h('button', { type: 'button', class: 'nb-word', title: t('notebook_edit') }, mark), tick = h('button', { type: 'button', role: 'checkbox', class: 'nb-tick' }, icon('check', 14));
    const up = ibtn('up', t('notebook_up'), () => move(li, -1, up), { size: 16 }), down = ibtn('down', t('notebook_down'), () => move(li, 1, down), { size: 16 }), del = ibtn('trash', t('notebook_delete'), () => drop(li), { size: 16 });
    const li = h('li', { class: 'nb-row', 'data-id': item.id }, tick, word, h('div', { class: 'nb-acts' }, up, down, del)); Object.assign(li, { mark, word, tick, up, down });
    const paint = on => { li.classList.toggle('done', on); tick.setAttribute('aria-checked', String(on)); };
    li.set = x => { li.item = x; if (mark.textContent !== x.text) mark.textContent = x.text; tick.setAttribute('aria-label', x.text.slice(0, 120)); paint(x.done); };
    tick.addEventListener('click', async () => { const on = !li.classList.contains('done'); paint(on); if (await run('finish', { id: item.id, done: on }) === false) paint(li.item.done); });
    word.addEventListener('click', () => edit(li));
    li.addEventListener('keydown', e => {
      if (e.target === li.field) return; const d = { ArrowUp: -1, ArrowDown: 1 }[e.key];
      if (d && e.altKey) { e.preventDefault(); move(li, d, li.word); } else if (d) { e.preventDefault(); const n = d < 0 ? li.previousSibling : li.nextSibling; if (n) n.word.focus(); else if (d > 0) write.focus(); } else if (e.key === 'Delete') { e.preventDefault(); drop(li); }
    });
    li.set(item); return li;
  }

  /* названия списков и лист */
  const ask = (title, value, yes, send, then) => {
    const f = h('input', { class: 'field', value, 'aria-label': t('notebook_name'), placeholder: t('notebook_name'), maxlength: String(data().max_name || 40), autocomplete: 'off', spellcheck: 'false' }), err = h('p', { class: 'err', role: 'alert' });
    const go = btn(yes, async () => { err.textContent = ''; go.disabled = true; try { await send(f.value); d.close(); if (then) then(); } catch (e) { err.textContent = e.offline ? t('offline') : e.message; go.disabled = false; f.focus(); } }, { main: true });
    const d = dialog({ title, closeLabel: t('close'), body: [f, err], actions: [btn(t('cancel'), () => d.close()), go], first: f }); f.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); if (!go.disabled) go.click(); } });
  };
  const fresh = btn(t('notebook_new'), () => ask(t('notebook_new_title'), '', t('notebook_create'), async name => { const r = await c.call('notebook.list_add', { name }); memo.list = r.id; draw(); }, () => write.focus()), { icon: 'plus', class: 'nb-add' });
  const copy = btn(t('notebook_copy'), async () => { const r = await run('text', { list: memo.list }); if (!r) return; try { await navigator.clipboard.writeText(r.text); notice(t('copied'), { closeLabel: t('close') }); } catch { notice(t('notebook_nocopy'), { warn: true, closeLabel: t('close') }); } });
  const save = btn(t('notebook_export'), async () => { const r = await run('export', { list: memo.list }); if (r) notice(t('notebook_exported', { file: r.file }), { closeLabel: t('close') }); });
  const sink = btn(t('notebook_sink'), () => run('sink', { list: memo.list })), rename = btn(t('notebook_rename'), () => { const l = list(); ask(t('notebook_rename'), l.name, t('save'), name => c.call('notebook.list_rename', { list: l.id, name })); });
  const remove = btn(t('notebook_list_delete'), async () => { const l = list(), r = await run('list_delete', { list: l.id }); if (!r) return; show('notes'); write.focus(); back(t('notebook_list_deleted', { list: l.name }), r); });
  function show(id) { memo.list = id; draw(); }
  function draw() {
    const l = list(), held = document.activeElement, inside = rows.contains(held); memo.list = l.id;
    const now = JSON.stringify(lists().map(x => [x.id, x.name]));
    if (now !== sig) { const had = names.contains(held) && held !== fresh; sig = now; names.pick = choice({ value: l.id, options: lists().map(x => [x.id, x.name]), label: t('notebook_lists'), change: show }); fill(names, names.pick, fresh); if (had) names.querySelector('[aria-checked=true]').focus(); } else if (names.pick.get() !== l.id) names.pick.set(l.id);
    if (shown !== l.id) { shown = l.id; els.clear(); rows.replaceChildren(); rows.setAttribute('aria-label', l.name); write.value = memo.draft[l.id] || ''; requestAnimationFrame(() => grow(write)); }
    const live = new Set(l.items.map(i => i.id));
    for (const [id, li] of els) if (!live.has(id) && !(li.field && li.field.value.trim() !== li.item.text)) { els.delete(id); li.remove(); }        // начатую правку не отбираем, даже если строку удалили из разговора
    /* узлы, которые уже на месте, не трогаем: иначе прервётся росчерк и пропадёт фокус */
    let at = rows.firstChild; for (const i of l.items) { let li = els.get(i.id); if (li) li.set(i); else els.set(i.id, li = make(i)); while (at && !live.has(at.dataset.id)) at = at.nextSibling; if (li === at) at = at.nextSibling; else { li.moving = true; rows.insertBefore(li, at); li.moving = false; } }
    for (const li of rows.children) { li.up.disabled = !li.previousSibling; li.down.disabled = !li.nextSibling; }
    if (inside && held.isConnected && document.activeElement !== held) held.focus({ preventScroll: true });
    blank.style.setProperty('--n', Math.max(1, LINES - l.items.length - 1));
    const done = l.items.findIndex(i => i.done); sink.hidden = done < 0 || l.items.slice(done).every(i => i.done); copy.hidden = save.hidden = !l.items.length; rename.hidden = remove.hidden = !l.own;
  }
  draw(); c.live('feature:notebook', draw);
  if (memo.edit && els.has(memo.edit.id)) requestAnimationFrame(() => { const m = memo.edit; if (m && els.has(m.id)) edit(els.get(m.id), m.text); });
  return h('section', { class: 'part nb' }, h('h2', { text: t('notebook_title') }), names, paper, said, h('div', { class: 'acts nb-foot' }, sink, copy, save, rename, remove), h('p', { class: 'fine', text: t('notebook_hint') }));
}

export default {
  id: 'notebook', css: 'notebook.css', sections: { myday: sheet },
  strings: {
    notebook_title: ['Записи', 'Notebook', 'Quaderno'], notebook_lists: ['Списки', 'Lists', 'Liste'], notebook_write: ['Напишите и нажмите Enter', 'Write and press Enter', 'Scrivi e premi Invio'],
    notebook_edit: ['Изменить строку', 'Edit this line', 'Modifica la riga'], notebook_up: ['Поднять выше', 'Move up', 'Sposta su'], notebook_down: ['Опустить ниже', 'Move down', 'Sposta giù'], notebook_delete: ['Удалить строку', 'Delete this line', 'Elimina la riga'],
    notebook_moved: ['Строка {n} из {all}', 'Line {n} of {all}', 'Riga {n} di {all}'], notebook_deleted: ['Строка удалена', 'Line deleted', 'Riga eliminata'], notebook_undo: ['Вернуть', 'Undo', 'Annulla'],
    notebook_new: ['Новый список', 'New list', 'Nuova lista'], notebook_new_title: ['Новый список', 'New list', 'Nuova lista'], notebook_name: ['Название списка', 'List name', 'Nome della lista'], notebook_create: ['Создать', 'Create', 'Crea'],
    notebook_rename: ['Переименовать список', 'Rename list', 'Rinomina lista'], notebook_list_delete: ['Удалить список', 'Delete list', 'Elimina lista'], notebook_list_deleted: ['Список «{list}» удалён', 'The list “{list}” is deleted', 'Lista «{list}» eliminata'],
    notebook_sink: ['Вычеркнутое вниз', 'Move finished down', 'Sposta giù le righe barrate'], notebook_copy: ['Скопировать текст', 'Copy as text', 'Copia come testo'], notebook_nocopy: ['Не получилось скопировать', 'The text could not be copied', 'Impossibile copiare il testo'],
    notebook_export: ['Сохранить в файл', 'Save to a file', 'Salva in un file'], notebook_exported: ['Файл «{file}» лежит в «Загрузках»', '“{file}” is in Downloads', 'Il file «{file}» è in Download'],
    notebook_hint: ['Alt со стрелками двигает строку, Shift с Enter переносит текст внутри неё.', 'Alt with the arrow keys moves a line. Shift with Enter starts a new row inside it.', 'Alt con le frecce sposta una riga. Maiusc con Invio va a capo al suo interno.'],
  },
};
