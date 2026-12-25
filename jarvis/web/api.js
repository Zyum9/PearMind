/* Связь с программой: команды и поток событий. Секрет приходит в адресе после # и сразу убирается из строки. */
const token = location.hash.slice(1) || sessionStorage.getItem('pear') || '';
if (token) { try { sessionStorage.setItem('pear', token); } catch { /* хранилище закрыто: секрет остаётся в памяти */ } }
if (location.hash) history.replaceState(null, '', location.pathname + location.search);

export async function call(cmd, args = {}) {
  let r;
  try { r = await fetch('/api/do', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Pear': token }, body: JSON.stringify({ cmd, args }) }).then(x => x.ok ? x.json() : Promise.reject(new Error(x.status))); }
  catch (e) { throw Object.assign(new Error('offline'), { offline: true, cause: e }); }
  if (!r.ok) throw new Error(r.error);
  return r.result;
}

export function connect(onEvent, onLink) {
  let wait = 400;
  (async function loop() {
    try {
      const res = await fetch('/api/events', { headers: { 'X-Pear': token } });
      if (!res.ok) throw new Error(res.status);
      const reader = res.body.getReader(), dec = new TextDecoder(); let buf = '';
      for (;;) {
        const { value, done } = await reader.read(); if (done) break;
        buf += dec.decode(value, { stream: true }); let i;
        while ((i = buf.indexOf('\n\n')) >= 0) {
          const line = buf.slice(0, i); buf = buf.slice(i + 2);
          if (line.startsWith('data: ')) { wait = 400; const m = JSON.parse(line.slice(6)); if (m.type === 'state') onLink(true); try { onEvent(m); } catch (e) { console.error(e); } }
        }
      }
    } catch (e) { console.warn('события:', e.message); }
    onLink(false); setTimeout(loop, wait); wait = Math.min(wait * 1.7, 4000);
  })();
}
