/* Шаблоны: готовые просьбы с пропусками. Выбрал, вписал своё, отправил — в чат, в «Сделаю сам», в сборщик или в сценарии.
   Пропуск — [подпись] или [подпись|пример]; «…» в конце подписи — поле на несколько строк. Одинаковые подписи — одно поле. */
import { h, fill, btn, ibtn, choice, area, dialog, notice, isEnter, keep } from '../ui.js';
import { draft } from '../pages.js';

const strings = {
  templates: ['Шаблоны', 'Templates', 'Template'],
  templates_lead: ['Готовые просьбы. Выберите, впишите своё и отправьте.', 'Ready-made requests. Pick one, fill in your details and send it.', 'Richieste già pronte. Scegline una, aggiungi i tuoi dati e invia.'],
  templates_all: ['Все', 'All', 'Tutti'], templates_more: ['Все шаблоны', 'All templates', 'Tutti i template'], templates_filter: ['Раздел', 'Section', 'Sezione'],
  templates_own: ['Мои', 'Mine', 'I miei'], templates_write: ['Написать', 'Writing', 'Scrivere'], templates_learn: ['Разобраться', 'Learning', 'Imparare'], templates_plan: ['Спланировать', 'Planning', 'Pianificare'],
  templates_pc: ['Компьютер', 'This PC', 'Computer'], templates_build: ['Приложения', 'Apps', 'App'], templates_routine: ['Сценарии', 'Routines', 'Routine'],
  templates_new: ['Новый шаблон', 'New template', 'Nuovo template'], templates_edit: ['Изменить шаблон', 'Edit template', 'Modifica template'], templates_change: ['Изменить', 'Edit', 'Modifica'], templates_del: ['Удалить', 'Delete', 'Elimina'],
  templates_none: ['Своих шаблонов пока нет. Сохраните сюда просьбу, которую часто повторяете.', 'No templates of your own yet. Save a request you make often.', 'Non hai ancora template tuoi. Salva qui una richiesta che fai spesso.'],
  templates_deleted: ['Шаблон «{x}» удалён', 'Template “{x}” deleted', 'Template «{x}» eliminato'], templates_undo: ['Вернуть', 'Undo', 'Annulla'],
  templates_name: ['Название', 'Name', 'Nome'], templates_text: ['Текст просьбы', 'Text of the request', 'Testo della richiesta'], templates_text_ph: ['Напиши отзыв о книге [название]', 'Write a review of the book [title]', 'Scrivi una recensione del libro [titolo]'],
  templates_hint: ['Слово в квадратных скобках станет полем: [город]. После черты можно дать пример: [город|Рим].', 'A word in square brackets becomes a field: [city]. Add an example after a bar: [city|Rome].', 'Una parola tra parentesi quadre diventa un campo: [città]. Dopo la barra puoi mettere un esempio: [città|Roma].'],
  templates_to: ['Кому отдать', 'Where it goes', 'A chi affidarla'], templates_k_ask: ['Чат', 'Chat', 'Chat'], templates_k_auto: ['Сделаю сам', 'Do it myself', 'Faccio da solo'], templates_k_build: ['Сборка приложения', 'App builder', 'Creazione di app'],
  templates_go_ask: ['Отправить', 'Send', 'Invia'], templates_go_auto: ['Продолжить', 'Continue', 'Continua'], templates_go_build: ['Собрать', 'Build', 'Crea'], templates_go_routine: ['Добавить сценарий', 'Add routine', 'Aggiungi routine'],
  templates_tweak: ['Дописать в чате', 'Edit in chat', 'Modifica in chat'], templates_mine: ['Сохранить как свой', 'Save as mine', 'Salva tra i miei'], templates_saved: ['Шаблон сохранён', 'Template saved', 'Template salvato'],
  templates_long: ['Получилось слишком длинно. Сократите до {n} знаков.', 'This is too long. Keep it under {n} characters.', 'Il testo è troppo lungo. Resta entro {n} caratteri.'],
  templates_unsaved: ['Шаблон не сохранён', 'The template was not saved', 'Il template non è stato salvato'], templates_reopen: ['Вернуться', 'Go back', 'Torna indietro'],
  templates_say: ['Запускается фразой «{x}».', 'Starts when you say “{x}”.', 'Si avvia con la frase «{x}».'], templates_added: ['Сценарий добавлен. Скажите «{x}»', 'Routine added. Say “{x}”', 'Routine aggiunta. Di’ «{x}»'], templates_look: ['Показать', 'Show', 'Mostra'],

  templates_n_email: ['Письмо', 'Email', 'E-mail'],
  templates_x_email: ['Напиши письмо. Кому: [кому|хозяину квартиры]. О чём: [тема|не работает отопление]. Тон: [тон|вежливый, но твёрдый]. Не длиннее 150 слов, начни с темы письма.', 'Write an email to [recipient|my landlord] about [subject|the broken heating]. Tone: [tone|polite but firm]. Keep it under 150 words and start with a subject line.', 'Scrivi un’e-mail a [destinatario|padrone di casa]. Argomento: [argomento|il riscaldamento non funziona]. Tono: [tono|gentile ma deciso]. Massimo 150 parole, comincia dall’oggetto.'],
  templates_n_reply: ['Ответ на сообщение', 'Reply to a message', 'Risposta a un messaggio'],
  templates_x_reply: ['Помоги ответить на сообщение.\nСообщение: [сообщение…|Можем перенести встречу на пятницу?]\nЧто хочу сказать: [ответ|да, но после трёх]\nДай два варианта: короткий и теплее.', 'Help me reply to a message.\nThe message: [message…|Can we move the meeting to Friday?]\nWhat I want to say: [your answer|yes, but after 3 pm]\nGive me two versions: a short one and a warmer one.', 'Aiutami a rispondere a un messaggio.\nMessaggio: [messaggio…|Possiamo spostare la riunione a venerdì?]\nChe cosa voglio dire: [risposta|sì, ma dopo le 15]\nDammi due versioni: una breve e una più calorosa.'],
  templates_n_post: ['Пост', 'Social post', 'Post per i social'],
  templates_x_post: ['Напиши пост. Площадка: [площадка|Telegram]. Тема: [тема|открываем мастерскую]. Первая строка должна зацепить, дальше живо и без штампов. Предложи три варианта.', 'Write a post for [platform|Instagram] about [topic|opening our workshop]. Make the first line catch attention, then keep it lively and free of clichés. Offer three versions.', 'Scrivi un post per [piattaforma|Instagram]. Argomento: [argomento|apriamo il laboratorio]. La prima riga deve colpire, poi tono vivace e senza frasi fatte. Proponi tre versioni.'],
  templates_n_wish: ['Поздравление', 'Greeting', 'Auguri'],
  templates_x_wish: ['Напиши короткое поздравление. Кого: [кого|подругу Машу]. С чем: [повод|с днём рождения]. Упомяни: [что важно|она любит горы и кофе]. Тепло, своими словами, без стихов.', 'Write a short greeting for [person|my friend Kate]. Occasion: [occasion|her birthday]. Mention: [detail|she loves mountains and coffee]. Make it warm and personal, no rhymes.', 'Scrivi un breve messaggio di auguri per [persona|la mia amica Giulia]. Occasione: [occasione|compleanno]. Ricorda: [dettaglio|ama la montagna e il caffè]. Caldo e personale, senza rime.'],
  templates_n_claim: ['Жалоба или возврат', 'Complaint or refund', 'Reclamo o rimborso'],
  templates_x_claim: ['Составь жалобу. Компания: [компания|интернет-магазин]. Что случилось: [проблема…|наушники сломались через неделю]. Чего хочу: [результат|вернуть деньги]. Спокойно, по фактам, со сроком ответа.', 'Write a complaint to [company|an online shop]. What happened: [problem…|the headphones broke after a week]. What I want: [outcome|my money back]. Calm and factual, with a deadline for a reply.', 'Scrivi un reclamo a [azienda|un negozio online]. Che cosa è successo: [problema…|le cuffie si sono rotte dopo una settimana]. Che cosa chiedo: [risultato|il rimborso]. Calmo, basato sui fatti, con un termine per la risposta.'],

  templates_n_explain: ['Объяснить просто', 'Explain it simply', 'Spiegare in modo semplice'],
  templates_x_explain: ['Объясни простыми словами: [тема|как работает инфляция]. Сначала главное в двух предложениях, потом пример из жизни, потом частая ошибка.', 'Explain in plain words: [topic|how inflation works]. First the main idea in two sentences, then an everyday example, then a common mistake.', 'Spiega con parole semplici: [argomento|come funziona l’inflazione]. Prima l’idea principale in due frasi, poi un esempio quotidiano, poi un errore comune.'],
  templates_n_quiz: ['Проверить себя', 'Quiz me', 'Mettimi alla prova'],
  templates_x_quiz: ['Устрой мне проверку. Тема: [тема|столицы Европы]. Задавай по одному вопросу и жди ответа. После ответа скажи, верно ли, и коротко почему. Через десять вопросов подведи итог.', 'Quiz me on [topic|capitals of Europe]. Ask one question at a time and wait for my answer. Then say whether it is right and briefly why. After ten questions, sum up how I did.', 'Fammi un quiz su questo argomento: [argomento|capitali d’Europa]. Una domanda alla volta, aspetta la mia risposta, poi dimmi se è giusta e perché in breve. Dopo dieci domande fai il bilancio.'],
  templates_n_study: ['План учёбы', 'Study plan', 'Piano di studio'],
  templates_x_study: ['Составь план учёбы. Чему учусь: [предмет|основы Python]. Срок: [срок|четыре недели]. Время: [время|40 минут в день]. Распиши по неделям: что изучить, что сделать руками и как проверить себя.', 'Make a study plan for [subject|the basics of Python]. Duration: [duration|four weeks]. Time: [time|40 minutes a day]. Week by week: what to learn, what to practise and how to check myself.', 'Prepara un piano di studio. Materia: [materia|le basi di Python]. Durata: [durata|quattro settimane]. Tempo: [tempo|40 minuti al giorno]. Settimana per settimana: che cosa studiare, che cosa provare e come verificare.'],
  templates_n_words: ['Фразы на другом языке', 'Phrases in another language', 'Frasi in un’altra lingua'],
  templates_x_words: ['Научи меня десяти полезным фразам. Язык: [язык|итальянский]. Ситуация: [ситуация|заказ в кафе]. К каждой дай перевод и подсказку, как произнести.', 'Teach me ten useful phrases in [language|Italian] for this situation: [situation|ordering in a café]. For each, give a translation and a hint on how to say it.', 'Insegnami dieci frasi utili. Lingua: [lingua|inglese]. Situazione: [situazione|ordinare al bar]. Per ognuna dammi la traduzione e un aiuto per la pronuncia.'],

  templates_n_trip: ['Поездка', 'Trip', 'Viaggio'],
  templates_x_trip: ['Спланируй поездку. Куда: [город|Рим]. На сколько: [срок|три дня]. Бюджет: [бюджет|средний]. Люблю: [интересы|еду и прогулки]. Распиши по дням, без спешки, и добавь список вещей.', 'Plan a trip to [city|Rome] for [length|three days]. Budget: [budget|medium]. I enjoy [interests|food and walking]. Go day by day at an easy pace and add a packing list.', 'Organizza un viaggio. Dove: [città|Roma]. Quanto: [durata|tre giorni]. Budget: [budget|medio]. Mi piace: [interessi|mangiare bene e camminare]. Giorno per giorno, senza fretta, con una lista per la valigia.'],
  templates_n_menu: ['Меню на неделю', 'Meals for the week', 'Menù della settimana'],
  templates_x_menu: ['Составь меню ужинов на неделю. Человек: [сколько|двое]. Не едим: [исключить|грибы]. Готовить не дольше [время|30 минут]. В конце дай список покупок по отделам магазина.', 'Plan dinners for a week for [people|two people]. We do not eat [avoid|mushrooms]. Cooking time: up to [time|30 minutes]. Finish with a shopping list grouped by shop section.', 'Prepara il menù delle cene per una settimana. Persone: [persone|due]. Non mangiamo: [da evitare|funghi]. Tempo in cucina: massimo [tempo|30 minuti]. Alla fine dai la lista della spesa divisa per reparto.'],
  templates_n_decide: ['Помочь выбрать', 'Help me decide', 'Aiutami a scegliere'],
  templates_x_decide: ['Помоги выбрать: [первый вариант|снимать квартиру] или [второй вариант|взять ипотеку]. Для меня важно: [что важно|спокойствие и свобода]. Сравни честно, скажи, что выбрать, и что изменило бы твой ответ.', 'Help me choose between [first option|renting] and [second option|buying a flat]. What matters to me: [priorities|peace of mind and freedom]. Compare them honestly, recommend one and say what would change your answer.', 'Aiutami a scegliere tra [prima opzione|l’affitto] e [seconda opzione|il mutuo]. Per me conta: [priorità|tranquillità e libertà]. Confrontale con onestà, consigliane una e di’ che cosa ti farebbe cambiare idea.'],
  templates_n_talk: ['Подготовка к разговору', 'Prepare for a talk', 'Prepararsi a un colloquio'],
  templates_x_talk: ['Помоги подготовиться к разговору. Собеседник: [собеседник|начальник]. Цель: [цель|повысить зарплату]. Сыграй собеседника: говори по одной реплике и жди моего ответа. Когда скажу «разбор», подскажи, что улучшить.', 'Help me prepare for a talk with [person|my manager]. My goal: [goal|a pay rise]. Play that person: one line at a time, then wait for my answer. When I say “review”, tell me what to improve.', 'Aiutami a preparare un colloquio. Con chi: [persona|il mio capo]. Obiettivo: [obiettivo|un aumento]. Interpreta quella persona: una battuta alla volta, poi aspetta la mia risposta. Quando dico «analisi», dimmi che cosa migliorare.'],

  templates_n_error: ['Ошибка на экране', 'Error on screen', 'Errore sullo schermo'],
  templates_x_error: ['Посмотри на ошибку на моём экране. Скажи простыми словами, что она значит, и как её исправить по шагам.', 'Look at the error on my screen. Tell me in plain words what it means and how to fix it step by step.', 'Guarda l’errore sul mio schermo. Dimmi con parole semplici che cosa significa e come risolverlo passo dopo passo.'],
  templates_n_slow: ['Почему тормозит', 'Why is it slow', 'Perché è lento'],
  templates_x_slow: ['Проверь, какие программы сильнее всего занимают процессор и память. Скажи, что можно спокойно закрыть. Сам ничего не закрывай.', 'Check which programs use the most processor time and memory. Tell me what is safe to close. Do not close anything yourself.', 'Controlla quali programmi usano più processore e memoria. Dimmi che cosa posso chiudere senza problemi. Non chiudere nulla da solo.'],
  templates_n_space: ['Что занимает место', 'What takes up space', 'Che cosa occupa spazio'],
  templates_x_space: ['Найди десять самых больших файлов в папке «Загрузки» и покажи их имена, размер и дату. Ничего не удаляй.', 'Find the ten largest files in my Downloads folder and show their names, sizes and dates. Do not delete anything.', 'Trova i dieci file più grandi nella cartella Download e mostra nome, dimensione e data. Non eliminare nulla.'],
  templates_n_hands: ['Сделать в программе', 'Do it in a program', 'Fallo in un programma'],
  templates_x_hands: ['Открой программу «[программа|Калькулятор]» и сделай там: [что сделать|посчитай 15 % от 240]. Потом остановись и скажи результат.', 'Open [program|Calculator] and do this: [task|work out 15% of 240]. Then stop and tell me the result.', 'Apri il programma [programma|Calcolatrice] e fai questo: [compito|calcola il 15% di 240]. Poi fermati e dimmi il risultato.'],

  templates_n_money: ['Учёт расходов', 'Expense tracker', 'Registro delle spese'],
  templates_x_money: ['Учёт расходов. Валюта: [валюта|рубли]. Сумма, категория и заметка, итог за месяц по категориям, простой график. Данные хранятся в файле рядом с программой.', 'An expense tracker in [currency|euros]. Amount, category and note, monthly totals by category and a simple chart. Data is kept in a file next to the program.', 'Un registro delle spese. Valuta: [valuta|euro]. Importo, categoria e nota, totale mensile per categoria e un grafico semplice. I dati restano in un file accanto al programma.'],
  templates_n_cards: ['Карточки для слов', 'Flash cards', 'Schede per le parole'],
  templates_x_cards: ['Карточки для запоминания. Тема: [тема|английские слова]. Можно добавлять свои, переворачивать и отмечать «помню» или «повторить». Забытые показываются чаще. Карточки сохраняются в файл.', 'Flash cards for [topic|Spanish words]. Add your own cards, flip them and mark “know it” or “again”. Forgotten cards come up more often. Cards are saved to a file.', 'Schede per memorizzare. Argomento: [argomento|parole inglesi]. Si possono aggiungere, girare e segnare come «la so» o «da ripetere». Quelle dimenticate tornano più spesso. Le schede si salvano in un file.'],
  templates_n_focus: ['Таймер для работы', 'Work timer', 'Timer per il lavoro'],
  templates_x_focus: ['Таймер для работы: [работа|25] минут работы и [отдых|5] минут отдыха по кругу. Крупные цифры, пауза, счётчик кругов за сегодня, окно поверх остальных.', 'A work timer: [work|25] minutes of work and [rest|5] minutes of rest in a loop. Large digits, pause, a count of today’s rounds and a window that stays on top.', 'Un timer per il lavoro: [lavoro|25] minuti di lavoro e [pausa|5] di pausa, in ciclo. Cifre grandi, pausa, conteggio dei cicli di oggi e finestra sempre in primo piano.'],
  templates_n_snake: ['Игра «Змейка»', 'Snake game', 'Gioco Snake'],
  templates_x_snake: ['Игра «Змейка». Управление стрелками, счёт и рекорд, скорость растёт, пробел ставит паузу. Цвета: [цвета|тёмный фон и зелёная змейка].', 'A Snake game. Arrow keys, score and best score, rising speed, Space to pause. Colours: [colours|dark background and a green snake].', 'Un gioco Snake. Frecce per muoversi, punteggio e record, velocità crescente, Spazio per la pausa. Colori: [colori|sfondo scuro e serpente verde].'],

  templates_n_start: ['Начинаем день', 'Start my day', 'Iniziamo la giornata'], templates_x_start: ['Громкость 35 %, приветствие и новости в браузере.', 'Volume at 35%, a greeting and the news in the browser.', 'Volume al 35%, un saluto e le notizie nel browser.'], templates_s_start: ['Доброе утро. Вот новости.', 'Good morning. Here is the news.', 'Buongiorno. Ecco le notizie.'],
  templates_n_work: ['Режим работы', 'Work mode', 'Modalità lavoro'], templates_x_work: ['Музыка на паузу, громкость 20 %, почта и календарь Google.', 'Music stops, volume at 20%, Google mail and calendar open.', 'Musica ferma, volume al 20%, posta e calendario di Google.'], templates_s_work: ['Почта и календарь открыты.', 'Mail and calendar are open.', 'Posta e calendario sono aperti.'],
  templates_n_rest: ['Пять минут отдыха', 'Five minute break', 'Cinque minuti di pausa'], templates_x_rest: ['Предложит отвлечься, подождёт пять минут и позовёт обратно.', 'Suggests a rest, waits five minutes and calls you back.', 'Propone una pausa, aspetta cinque minuti e ti richiama.'], templates_s_rest: ['Отдохните. Позову через пять минут.', 'Take a rest. I will call you in five minutes.', 'Riposati. Ti chiamo tra cinque minuti.'], templates_s_back: ['Пять минут прошли. Можно продолжать.', 'Five minutes are up. You can carry on.', 'Sono passati cinque minuti. Puoi riprendere.'],
  templates_n_night: ['Спокойной ночи', 'Good night', 'Buona notte'], templates_x_night: ['Остановит музыку, попрощается и убавит громкость до 10 %.', 'Stops the music, says good night and lowers the volume to 10%.', 'Ferma la musica, saluta e abbassa il volume al 10%.'], templates_s_night: ['Спокойной ночи.', 'Good night.', 'Buona notte.'],
};

/* ---------- что есть ---------- */
const GROUPS = { write: ['email', 'reply', 'post', 'wish', 'claim'], learn: ['explain', 'quiz', 'study', 'words'], plan: ['trip', 'menu', 'decide', 'talk'], pc: ['error', 'slow', 'space', 'hands'], build: ['money', 'cards', 'focus', 'snake'], routine: ['start', 'work', 'rest', 'night'] };
const KIND = { hands: 'auto', ...Object.fromEntries(GROUPS.build.map(k => [k, 'build'])), ...Object.fromEntries(GROUPS.routine.map(k => [k, 'routine'])) };
const say = k => ({ kind: 'say', text: k }), vol = percent => ({ kind: 'volume', percent }), site = url => ({ kind: 'site', url }), halt = { kind: 'media', action: 'stop' };
const STEPS = {
  start: [vol(35), say('start'), site('https://news.google.com')], work: [halt, vol(20), site('https://mail.google.com'), site('https://calendar.google.com'), say('work')],
  rest: [say('rest'), { kind: 'wait', seconds: 300 }, say('back')], night: [halt, say('night'), vol(10)],
};
const MAX = { ask: 8000, auto: 4000, build: 4000 };                  // столько принимает программа; лишнее она молча отрезала бы
const plain = s => s.replace(/\u00a0/g, ' ');                       // неразрывные пробелы нужны только на экране
const builtin = (t, id) => ({ id, kind: KIND[id] || 'ask', name: plain(t('templates_n_' + id)), text: plain(t('templates_x_' + id)) });
const own = c => ((c.S.features.templates || {}).items || []).map(x => ({ ...x, own: true }));

/* ---------- пропуски ---------- */
/* [[текст], [подпись, пример, много строк], …] */
export function parse(s) {
  const out = []; let at = 0;
  for (const m of s.matchAll(/\[([^[\]\n|]{1,60})(?:\|([^[\]\n]{0,120}))?\]/g)) { const raw = m[1].trim(); if (!raw.replace('…', '')) continue; if (m.index > at) out.push(s.slice(at, m.index)); out.push([raw.replace(/…$/, '').trim(), (m[2] || '').trim(), raw.endsWith('…')]); at = m.index + m[0].length; }
  if (at < s.length) out.push(s.slice(at)); return out;
}
const join = (parts, v) => parts.map(p => typeof p === 'string' ? p : (v[p[0]] || '').trim()).join('');
const gist = s => parse(s).map(p => typeof p === 'string' ? p : p[1] || p[0]).join('').replace(/\s+/g, ' ');
const big = s => s.charAt(0).toUpperCase() + s.slice(1);

/* ---------- заполнить и отправить ---------- */
const typed = new Map();                                              // вписанное переживает закрытие окна
export function use(c, x) {
  const { t } = c, routine = x.kind === 'routine', parts = routine ? [x.text] : parse(x.text), key = x.id + x.text, v = typed.get(key) || {}; typed.set(key, v);
  const names = new Map(); for (const p of parts) if (typeof p !== 'string' && !names.has(p[0])) names.set(p[0], p);
  const view = h('p', { class: 'tp-view' }), err = h('p', { class: 'err', role: 'alert' }), inputs = [];
  const draw = () => fill(view, parts.map(p => typeof p === 'string' ? p : (v[p[0]] || '').trim() ? h('b', { text: v[p[0]].trim() }) : h('i', { text: p[0] })));
  const fields = [...names.values()].map(([name, ph, many]) => {
    const set = s => { v[name] = s; err.textContent = ''; draw(); }, el = many ? area({ value: v[name], ph, rows: 2, max: 6, label: big(name), input: set }) : h('input', { class: 'field', placeholder: ph, 'aria-label': big(name), autocomplete: 'off', spellcheck: 'false', value: v[name] || '', on: { input: () => set(el.value) } });
    el.maxLength = many ? 4000 : 300; el.addEventListener('keydown', e => { if (isEnter(e) && (!many || e.ctrlKey)) { e.preventDefault(); const next = inputs[inputs.indexOf(el) + 1]; next && !next.value.trim() ? next.focus() : main.click(); } });
    inputs.push(el); return h('label', { class: 'f' }, h('span', { text: big(name) }), el);
  });
  /* готовый текст или null, если что-то не вписано или длина больше допустимой */
  const ready = kind => { const empty = inputs.find(el => !el.value.trim()); if (empty) { empty.focus(); return null; } const s = join(parts, v).trim(); if (s.length > MAX[kind]) { err.textContent = t('templates_long', { n: MAX[kind] }); return null; } return s; };
  const main = btn(t('templates_go_' + x.kind), async () => {
    if (routine) {
      main.disabled = true; const steps = STEPS[x.id].map(s => s.kind === 'say' ? { ...s, text: plain(t('templates_s_' + s.text)) } : s);
      try { await c.call('routines.save', { phrase: x.name, steps }); d.close(); notice(t('templates_added', { x: x.name }), { closeLabel: t('close'), action: [t('templates_look'), () => { c.go('tools'); const el = document.querySelector('.rt-list'); if (el) el.scrollIntoView({ block: 'center' }); }] }); }
      catch (e) { err.textContent = e.offline ? t('offline') : e.message; } main.disabled = false; return;
    }
    const s = ready(x.kind); if (s === null) return;
    if (x.kind === 'auto') { draft('task', s); draft('way', 'mouse'); d.close(); return c.go('auto'); }       // время и предупреждение человек увидит там, поэтому сразу не запускаем
    main.disabled = true; const ok = await c.run(x.kind === 'build' ? 'build_start' : 'ask', { text: s }); main.disabled = false; if (ok === false) return;
    typed.delete(key); d.close(); c.go(x.kind === 'build' ? 'tools' : 'chat'); if (x.kind === 'build') { const el = document.querySelector('.build'); if (el) el.scrollIntoView({ block: 'center' }); }
  }, { main: true });
  const tweak = x.kind === 'ask' && btn(t('templates_tweak'), () => { draft('chat', join(parts.map(p => typeof p === 'string' || (v[p[0]] || '').trim() ? p : `[${p[0]}]`), v)); d.close(); c.go('chat'); });
  const mine = !routine && !x.own && btn(t('templates_mine'), () => { d.close(); edit(c, { id: '', name: x.name, text: x.text, kind: x.kind }); }, { class: 'tp-mine' });
  draw(); const d = dialog({ title: x.name, closeLabel: t('close'), first: inputs[0] || main, body: [view, routine && h('p', { class: 'fine', text: t('templates_say', { x: x.name }) }), fields, err], actions: [mine, tweak, main] }); d.classList.add('tp-dlg'); if (fields.length) d.dataset.keep = '1';
}

/* ---------- свой шаблон ---------- */
export function edit(c, x) {
  const { t } = c, S = c.S.features.templates, was = JSON.stringify([x.name, x.text, x.kind]); let kept = false, kind = x.kind || 'ask';
  const name = h('input', { class: 'field tp-name', value: x.name || '', autocomplete: 'off', spellcheck: 'false' }), text = area({ value: x.text, ph: t('templates_text_ph'), rows: 4, max: 9, label: t('templates_text') }), err = h('p', { class: 'err', role: 'alert' });
  name.maxLength = S.name_max; text.maxLength = S.text_max; const now = () => ({ id: x.id, name: name.value, text: text.value, kind });
  const save = btn(t('save'), async () => {
    err.textContent = ''; save.disabled = true;
    try { await c.call('templates.save', now()); kept = true; d.close(); if (document.documentElement.dataset.page !== 'templates') c.go('templates'); notice(t('templates_saved'), { closeLabel: t('close') }); }
    catch (e) { err.textContent = e.offline ? t('offline') : e.message; (name.value.trim() && !text.value.trim() ? text : name).focus(); } save.disabled = false;
  }, { main: true });
  name.addEventListener('keydown', e => { if (isEnter(e)) { e.preventDefault(); text.focus(); } });
  const d = dialog({
    title: t(x.id ? 'templates_edit' : 'templates_new'), closeLabel: t('close'), first: name, actions: [btn(t('cancel'), () => { kept = true; d.close(); }), save],
    body: [h('label', { class: 'f' }, h('span', { text: t('templates_name') }), name), h('label', { class: 'f' }, h('span', { text: t('templates_text') }), text, h('span', { class: 'fine', text: t('templates_hint') })), h('div', { class: 'f' }, h('span', { text: t('templates_to') }), choice({ value: kind, options: ['ask', 'auto', 'build'].map(k => [k, t('templates_k_' + k)]), label: t('templates_to'), change: k => { kind = k; } })), err],
    onclose: () => { const n = now(); if (!kept && JSON.stringify([n.name, n.text, n.kind]) !== was && (n.name.trim() || n.text.trim())) notice(t('templates_unsaved'), { warn: true, closeLabel: t('close'), action: [t('templates_reopen'), () => edit(c, n)] }); },
  });
  d.classList.add('tp-dlg'); d.dataset.keep = '1';
}
async function remove(c, x) {
  if (await c.run('templates.delete', { id: x.id }) === false) return;
  notice(c.t('templates_deleted', { x: x.name }), { closeLabel: c.t('close'), action: [c.t('templates_undo'), () => c.run('templates.save', { name: x.name, text: x.text, kind: x.kind })] });
}

/* ---------- страница ---------- */
let part = 'all';
function section(c) {
  const { t } = c, box = h('div'), line = x => h('li', { 'data-id': x.id }, h('button', { type: 'button', class: 'tp-o', on: { click: () => use(c, x) } }, h('b', { text: x.name }), h('span', { text: (x.own && x.kind !== 'ask' ? t('templates_k_' + x.kind) + ': ' : '') + gist(x.text) })),
    x.own && h('div', { class: 'tp-a' }, ibtn('pencil', `${t('templates_change')}: ${x.name}`, () => edit(c, x)), ibtn('trash', `${t('templates_del')}: ${x.name}`, () => remove(c, x))));
  const group = (k, list, none) => h('section', { class: 'part tp-part' }, h('h2', { text: t('templates_' + k) }), list.length ? h('ul', { class: 'tp-list' }, list.map(line)) : h('p', { class: 'sub', text: none }));
  const draw = () => { const my = own(c); fill(box, (part === 'own' || part === 'all' && my.length > 0) && group('own', my, t('templates_none')), Object.keys(GROUPS).filter(k => part === 'all' || part === k).map(k => group(k, GROUPS[k].map(id => builtin(t, id))))); };
  const tabs = choice({ value: part, label: t('templates_filter'), options: ['all', 'own', ...Object.keys(GROUPS)].map(k => [k, t('templates_' + k)]), change: k => { part = k; draw(); } });
  draw(); c.live('feature:templates', () => keep(box, draw));
  return h('div', {}, h('div', { class: 'tp-top' }, tabs), btn(t('templates_new'), () => edit(c, { id: '', name: '', text: '', kind: 'ask' }), { icon: 'plus', class: 'tp-new' }), box);
}

/* голосом: «открой шаблоны» или «шаблон …» со своим именем */
function start(c) {
  let seen = ((c.S.features.templates || {}).show || {}).n || 0;
  c.on('feature:templates', m => { const s = m.data.show || {}; if (s.n <= seen) { seen = s.n; return; } seen = s.n; if (document.querySelector('dialog[open]')) return; c.go('templates'); const x = s.id && own(c).find(y => y.id === s.id); if (x) use(c, x); });
}
const palette = c => [...own(c), ...Object.values(GROUPS).flat().map(id => builtin(c.t, id))].map(x => ({ id: x.id, text: x.name, hint: c.t('templates'), names: x.own ? [] : ['en', 'ru'].map(l => c.words(l)('templates_n_' + x.id)), run: () => use(c, x) }));

export default { id: 'templates', strings, css: 'templates.css', sections: { templates: section }, start, palette };
