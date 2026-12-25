/* Дополнения страницы. Каждое — файл этой папки с export default:
   { id, strings: { ключ: [ru, en, it] }, css: 'имя.css' | нет, icons: { имя: path 20×20 },
     sections: { страница: ctx => элемент },     раздел внизу страницы (myday, templates, tools, history, voice, style, system…)
     start(ctx) }                                один раз после первого состояния
   Ключи строк начинаются с id: 'notebook_title'. Данные: ctx.S.features[id], обновления: ctx.live('feature:' + id, fn).
   ctx.live(события, fn) кончается вместе со страницей; ctx.on(события, fn) живёт, пока не вызвать функцию, которую он вернул, — для start().
   Косточки фигуры: ctx.lamps('routine' | 'focus', [5 чисел 0…1] | null) — null, когда больше не нужны.
   Из ui.js: num(n, знаков, язык), pct(n, язык), locale(язык), isEnter(e) — Enter не во время набора иероглифов, keep(блок, рисовать) — перерисовать, не теряя фокус (строки с data-id).
   Команды: ctx.run('<id>.<команда>', {…}). Настройки: ctx.S.settings['<id>.<имя>'], ctx.save(путь, значение). */
const FILES = ['briefing', 'reminders', 'notebook', 'focus', 'routines', 'textwork', 'templates', 'history', 'palette', 'daylight'];
export const FEATURES = [];
/* без await на верхнем уровне: дополнения сами берут pages.js, а он — этот файл, и окно ждало бы само себя */
export const ready = (async () => {
  const got = await Promise.all(FILES.map(f => import(`./${f}.js`).then(m => { if (!m.default || !m.default.id) throw new Error('нет export default { id }'); return m.default; }).catch(e => { console.error('дополнение', f, e); })));
  FEATURES.push(...got.filter(Boolean));               // порядок — как в FILES; сломанный файл пропускаем
  for (const f of FEATURES) if (f.css) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = '/features/' + f.css; document.head.append(l); }
})();
export const sections = (page, ctx) => FEATURES.filter(f => f.sections && f.sections[page]).map(f => { try { return f.sections[page](ctx); } catch (e) { console.error(f.id, e); return null; } });
