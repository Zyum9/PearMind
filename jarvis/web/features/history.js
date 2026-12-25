/* История: дневник разговоров. Пока человек не выбрал срок хранения, страница объясняет, что и где сохранится. */
import { h, add, fill, btn, ibtn, select, dialog, notice } from '../ui.js';

const strings = {
  history_what: ['Ваши сообщения и ответы {name} будут храниться в одном файле на этом компьютере, history.db в папке данных программы, без команд, снимков экрана и ошибок. Сам файл никуда не отправляется, но когда вы спросите о прошлом разговоре, несколько подходящих строк может получить модель, которая вам отвечает.',
    'Your messages and the answers from {name} would be kept in one file on this computer, history.db in the program’s data folder, without commands, screenshots or errors. The file itself is never sent anywhere, but when you ask about an earlier conversation, the model that answers you may receive a few matching lines.',
    'I tuoi messaggi e le risposte di {name} resterebbero in un solo file su questo computer, history.db nella cartella dei dati del programma, senza comandi, schermate né errori. Il file non viene mai inviato, ma quando chiedi di una conversazione passata il modello che ti risponde può ricevere qualche riga pertinente.'],
  history_month: ['Хранить 30 дней', 'Keep 30 days', 'Conserva per 30 giorni'],
  history_forever: ['Хранить, пока не удалю', 'Keep until I delete it', 'Conserva finché non la elimino'],
  history_off: ['Не хранить', 'Don’t keep', 'Non conservare'],
  history_keep: ['Срок хранения', 'How long to keep', 'Per quanto conservare'],
  history_off_ok: ['Разговоры не сохраняются. Передумать можно здесь.', 'Conversations are not saved. You can change this here.', 'Le conversazioni non vengono salvate. Puoi cambiare idea qui.'],
  history_paused: ['Новые разговоры не сохраняются.', 'New conversations are not being saved.', 'Le nuove conversazioni non vengono salvate.'],
  history_empty: ['Здесь пока пусто. Следующий разговор появится на этой странице.', 'Nothing here yet. Your next conversation will appear on this page.', 'Qui non c’è ancora nulla. La prossima conversazione apparirà in questa pagina.'],
  history_search: ['Найти в разговорах', 'Search conversations', 'Cerca nelle conversazioni'],
  history_found: ['Найдено: {n}', 'Found: {n}', 'Risultati: {n}'],
  history_nothing: ['Ничего не нашлось. Попробуйте одно слово или его часть.', 'Nothing found. Try a single word or part of it.', 'Nessun risultato. Prova con una sola parola o una sua parte.'],
  history_more: ['Показать раньше', 'Show earlier', 'Mostra precedenti'],
  history_full: ['Показать целиком', 'Show in full', 'Mostra tutto'],
  history_today: ['Сегодня', 'Today', 'Oggi'],
  history_yesterday: ['Вчера', 'Yesterday', 'Ieri'],
  history_copy: ['Копировать запись', 'Copy entry', 'Copia la voce'],
  history_copied: ['Запись скопирована', 'Entry copied', 'Voce copiata'],
  history_nocopy: ['Не получилось скопировать', 'Could not copy', 'Copia non riuscita'],
  history_del: ['Удалить запись', 'Delete entry', 'Elimina la voce'],
  history_deleted: ['Запись удалена', 'Entry deleted', 'Voce eliminata'],
  history_undo: ['Вернуть', 'Undo', 'Annulla'],
  history_export: ['Сохранить в файл', 'Save to a file', 'Salva in un file'],
  history_exported: ['Файл в папке «Загрузки»: {f}', 'Saved to Downloads: {f}', 'Salvato in Download: {f}'],
  history_clear: ['Удалить всё', 'Delete everything', 'Elimina tutto'],
  history_clear_q: ['Удалить всю историю?', 'Delete the whole history?', 'Eliminare tutta la cronologia?'],
  history_clear_text: ['Все сохранённые разговоры будут стёрты с этого компьютера. Вернуть их не получится.', 'All saved conversations will be erased from this computer. They cannot be restored.', 'Tutte le conversazioni salvate saranno cancellate da questo computer. Non si potranno recuperare.'],
  history_cleared: ['История удалена', 'History deleted', 'Cronologia eliminata'],
  history_cancel: ['Отмена', 'Cancel', 'Annulla'],
  history_stop_q: ['Удалить то, что уже сохранено?', 'Delete what is already saved?', 'Eliminare ciò che è già salvato?'],
  history_stop_text: ['Новые разговоры сохраняться не будут. Прежние можно стереть сейчас или оставить, пока вы не удалите их сами.', 'New conversations will not be saved. You can erase the earlier ones now or leave them until you delete them yourself.', 'Le nuove conversazioni non saranno salvate. Puoi cancellare subito quelle vecchie o lasciarle finché non le elimini tu.'],
  history_leave: ['Оставить', 'Leave them', 'Lasciale'],
  history_fail: ['Не получилось прочитать историю.', 'The history could not be read.', 'Non è stato possibile leggere la cronologia.'],
  history_again: ['Ещё раз', 'Try again', 'Riprova'],
};
const KEEP = ['month', 'forever', 'off'], LONG = 600;
const locale = l => ({ en: 'en-GB', pt: 'pt-BR', zh: 'zh-CN' }[l] || l);

/* ---------- совпадения: те же правила, что в history.py (регистр, ё = е, ширина знаков) ---------- */
const fold = s => s.normalize('NFKC').toLowerCase().replace(/ё/g, 'е').replace(/ß/g, 'ss');
function hits(text, words) {
  let low = ''; const at = [], end = []; let i = 0; for (const ch of text) { const f = fold(ch); low += f; for (let k = 0; k < f.length; k++) { at.push(i); end.push(i + ch.length); } i += ch.length; }
  const out = []; for (const w of words) for (let p = low.indexOf(w); p >= 0; p = low.indexOf(w, p + w.length)) out.push([at[p], end[p + w.length - 1]]);
  out.sort((a, b) => a[0] - b[0]); const m = []; for (const x of out) { const l = m[m.length - 1]; if (l && x[0] <= l[1]) l[1] = Math.max(l[1], x[1]); else m.push(x); } return m;
}
function marked(text, words) { const out = []; let last = 0; for (const [a, b] of hits(text, words)) { out.push(text.slice(last, a), h('mark', { text: text.slice(a, b) })); last = b; } out.push(text.slice(last)); return out; }

function page(c) {
  const { t, S } = c, root = h('div', { class: 'hist' }), loc = locale(S.settings.ui_lang), keep = () => S.settings['history.keep'], count = () => (S.features.history || {}).count || 0;
  let kind = '', view = null;
  const save = async (value, erase = false) => { if (await c.run('history.keep', { value, erase }) === false) return false; if (value === 'off' && (erase || !count())) notice(t('history_off_ok'), { closeLabel: t('close') }); return true; };
  const draw = () => { const k = count() ? 'diary' : keep() === 'off' ? 'choose' : 'empty'; if (k !== kind) { kind = k; const had = root.contains(document.activeElement); view = { diary, choose, empty }[k](); fill(root, view); if (had) { const f = root.querySelector('input,button'); if (f) f.focus({ preventScroll: true }); } } else if (view.refresh) view.refresh(); };

  const choose = () => h('div', {}, h('p', { class: 'lead', text: t('history_what') }), h('div', { class: 'acts hist-choose' }, btn(t('history_month'), () => save('month'), { main: true }), btn(t('history_forever'), () => save('forever')), btn(t('history_off'), () => save('off'))));

  /* выключение спрашивает, что делать с уже сохранённым; закрыли окно — всё остаётся как было */
  function keeper() {
    const el = select({ value: keep(), options: KEEP.map(k => [k, t('history_' + k)]), label: t('history_keep'), change: async v => {
      if (v === keep()) return; if (v !== 'off' || !count()) { if (!await save(v)) el.set(keep()); return; }
      const act = async erase => { d.close(); await save('off', erase); el.set(keep()); };
      const leave = btn(t('history_leave'), () => act(false)), d = dialog({ title: t('history_stop_q'), lead: t('history_stop_text'), closeLabel: t('close'), actions: [leave, btn(t('history_clear'), () => act(true), { main: true, danger: true })], first: leave, onclose: () => el.set(keep()) });
    } }); return el;
  }
  const empty = () => { const k = keeper(), el = h('div', {}, h('p', { class: 'lead', text: t('history_empty') }), h('div', { class: 'hist-bar' }, k)); el.refresh = () => k.set(keep()); return el; };

  function diary() {
    const rows = new Map(), days = new Map(); let words = [], query = '', more = false, seq = 0, busy = false, wait = 0;
    const input = h('input', { type: 'text', class: 'field hist-q', placeholder: t('history_search'), 'aria-label': t('history_search'), maxlength: '200', spellcheck: 'false', autocomplete: 'off' });
    const k = keeper(), paused = h('p', { class: 'sub', text: t('history_paused') }), said = h('p', { class: 'fine hist-n', role: 'status' }), list = h('div', { class: 'hist-list' }), next = btn(t('history_more'), () => load(true)), tail = h('div', { class: 'hist-more' }, next);
    const clear = () => { const no = btn(t('history_cancel'), () => d.close()), d = dialog({ title: t('history_clear_q'), lead: t('history_clear_text'), closeLabel: t('close'), first: no, actions: [no, btn(t('history_clear'), async () => { d.close(); if (await c.run('history.clear') !== false) notice(t('history_cleared'), { closeLabel: t('close') }); }, { main: true, danger: true })] }); };
    const out = async () => { const r = await c.run('history.export'); if (r) notice(t('history_exported', { f: r.file }), { closeLabel: t('close') }); };

    const el = h('div', {}, h('div', { role: 'search' }, input), h('div', { class: 'hist-bar' }, k, h('div', { class: 'hist-acts' }, btn(t('history_export'), out), btn(t('history_clear'), clear))), paused, said, list, tail);
    const day = ts => { const d = new Date(ts * 1000); return `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`; };
    function heading(ts) {
      const d = new Date(ts * 1000), now = new Date(), y = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1), key = day(ts), rel = key === day(now / 1000) ? t('history_today') : key === day(y / 1000) ? t('history_yesterday') : '', o = { day: 'numeric', month: 'long' }; if (d.getFullYear() !== now.getFullYear()) o.year = 'numeric';
      return h('header', { class: 'hist-d' }, h('h2', { text: d.toLocaleDateString(loc, o) }), h('span', { text: rel || d.toLocaleDateString(loc, { weekday: 'long' }) }));
    }
    function answer(text) {
      const p = h('p', { class: 'hist-a' }); if (text.length <= LONG + 200) return add(p, marked(text, words));
      const cut = text.lastIndexOf(' ', LONG), at = cut > LONG / 2 ? cut : LONG, whole = () => fill(p, marked(text, words)); if (hits(text, words).some(x => x[1] > at)) return whole();      // совпадение не должно прятаться за кнопкой
      return add(p, [marked(text.slice(0, at).trimEnd() + '… ', words), h('button', { type: 'button', class: 'link', text: t('history_full'), on: { click: () => { whole(); p.tabIndex = -1; p.focus({ preventScroll: true }); } } })]);
    }
    const entry = e => h('li', { 'data-id': String(e.id) }, h('time', { text: new Date(e.ts * 1000).toLocaleTimeString(loc, { hour: '2-digit', minute: '2-digit' }) }), h('div', { class: 'hist-t' }, e.q && h('h3', {}, marked(e.q, words)), e.a && answer(e.a)),
      h('div', { class: 'hist-e' }, ibtn('copy', t('history_copy'), () => copy(e), { size: 16 }), ibtn('trash', t('history_del'), () => drop(e), { size: 16 })));
    async function copy(e) { const s = [rows.get(e.id) ? rows.get(e.id).e.q : e.q, rows.get(e.id) ? rows.get(e.id).e.a : e.a].filter(Boolean).join('\n\n'); try { await navigator.clipboard.writeText(s); notice(t('history_copied'), { closeLabel: t('close') }); } catch { notice(t('history_nocopy'), { warn: true, closeLabel: t('close') }); } }

    /* записи стоят по номеру: и новая, и возвращённая, и подгруженная находят своё место */
    function place(e) {
      const old = rows.get(e.id); if (old && old.e.a === e.a) return; const li = entry(e); rows.set(e.id, { e, li }); if (old) return old.li.replaceWith(li);
      const key = day(e.ts), below = (nodes, n) => [...nodes].find(x => +n(x) < e.id) || null; let s = days.get(key);
      if (!s) { s = h('section', {}, heading(e.ts), h('ol')); days.set(key, s); list.insertBefore(s, below(list.children, x => x.lastChild.firstChild.dataset.id)); } s.lastChild.insertBefore(li, below(s.lastChild.children, x => x.dataset.id));
    }
    function lift(e) { const r = rows.get(e.id); if (!r) return; const s = r.li.closest('section'); rows.delete(e.id); r.li.remove(); if (!s.lastChild.children.length) { s.remove(); for (const [key, v] of days) if (v === s) days.delete(key); } }
    async function drop(e) {
      const all = [...list.querySelectorAll('li')], i = all.indexOf(rows.get(e.id).li), near = all[i + 1] || all[i - 1]; if (await c.run('history.delete', { id: e.id }) === false) return; const was = rows.get(e.id) || { e }; lift(e); total = Math.max(0, total - 1); (near ? near.querySelector('.hist-e button:last-child') : input).focus({ preventScroll: true });
      const n = notice(t('history_deleted'), { stay: true, closeLabel: t('close'), action: [t('history_undo'), async () => { if (await c.run('history.undo', { id: e.id }) !== false && el.isConnected) { place(was.e); total++; note(); } }] }); setTimeout(() => n.remove(), 10000); note();
    }
    let total = 0; const note = () => { said.textContent = query && rows.size ? t('history_found', { n: total.toLocaleString(loc) }) : query && !more && !busy ? t('history_nothing') : ''; said.classList.toggle('none', !rows.size); paused.hidden = keep() !== 'off'; tail.hidden = !more; };
    async function load(older) {
      if (older && (busy || !more)) return; const n = ++seq; busy = true; let r; next.disabled = true;
      try { r = await c.call('history.list', { query, before: older ? Math.min(...rows.keys()) : 0 }); } catch (e) { if (n !== seq) return; busy = false; next.disabled = false; if (!older) { rows.clear(); days.clear(); more = false; note(); said.textContent = ''; fill(list, h('p', { class: 'warnline' }, h('span', { text: e.offline ? t('offline') : t('history_fail') }), btn(t('history_again'), () => load()))); } else notice(e.offline ? t('offline') : e.message, { warn: true, closeLabel: t('close') }); return; }
      if (n !== seq) return; busy = false; next.disabled = false; if (!older) { rows.clear(); days.clear(); list.replaceChildren(); total = r.total; }
      r.items.forEach(place); more = r.more; note(); eye.unobserve(tail); if (more) eye.observe(tail);      // наблюдатель срабатывает заново, если кнопка всё ещё видна
    }
    const eye = new IntersectionObserver(es => { if (es.some(x => x.isIntersecting)) load(true); }, { root: null, rootMargin: '300px' });
    const find = () => { const q = input.value.trim(); if (q === query) return; query = q; words = [...new Set(fold(q).split(/\s+/).filter(Boolean))].slice(0, 8); load(); };
    input.addEventListener('input', () => { clearTimeout(wait); wait = setTimeout(find, 160); }); input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) { clearTimeout(wait); find(); } if (e.key === 'Escape' && input.value) { e.preventDefault(); input.value = ''; clearTimeout(wait); find(); } });
    /* пока страница открыта, разговор продолжается: дописываем новое сверху, найденное не трогаем */
    el.refresh = async () => { k.set(keep()); note(); if (query || busy) return; const n = seq; try { const r = await c.call('history.list', {}); if (n === seq && !query) { if (!rows.size) more = r.more; r.items.forEach(place); note(); } } catch { /* связь вернётся вместе со снимком */ } };
    note(); load(); return el;
  }
  draw(); c.live(['feature:history', 'settings'], draw); return root;
}
export default { id: 'history', css: 'history.css', strings, sections: { history: page } };
