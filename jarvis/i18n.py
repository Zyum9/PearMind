"""Строки интерфейса (RU/EN/IT). {name} подставляется названием помощника."""

T = {
    "ru": {
        "chat": "Чат", "keys": "Ключи", "voice": "Голос", "style": "Манера общения", "system": "Система",
        "send": "Отправить", "speak": "🎤 Говорить", "stop": "⏹ Замолчать", "clear": "Очистить диалог",
        "always": "Всегда слушать (скажите «{name}»)", "type_here": "Напишите команду или вопрос…",
        "ready": "Готов", "listening": "Слушаю…", "thinking": "Думаю…", "transcribing": "Распознаю речь…",
        "waiting_wake": "Жду слово «{name}»…",
        "add": "Добавить", "import": "Импорт из текста", "edit": "Изменить", "delete": "Удалить",
        "toggle": "Вкл/выкл", "test": "Проверить", "test_all": "Проверить все",
        "provider": "Сервис", "key": "Ключ", "model": "Модель (диалог)", "vision": "Модель с экраном (vision)",
        "refresh": "Обновить список моделей", "ok": "ОК", "cancel": "Отмена", "show": "показать",
        "c_on": "Вкл", "c_prov": "Сервис", "c_key": "Ключ", "c_model": "Модель", "c_vis": "Vision",
        "import_hint": "Вставьте ключи — по одному в строке. Можно «Groq: ключ». Сервис определяется сам, его можно поправить потом.",
        "imported": "Добавлено ключей: {n}", "no_keys": "Ключи не распознаны.",
        "tts_on": "Озвучивать ответы", "engine": "Движок голоса",
        "engine_edge": "Edge (онлайн, красивый)", "engine_espeak": "Windows (офлайн)",
        "voice_ru": "Голос (русский)", "voice_en": "Голос (английский)",
        "rate": "Скорость, %", "pitch": "Тон, Гц", "volume": "Громкость, %", "test_voice": "Проверить голос",
        "test_text": "Добрый день. Все системы работают в штатном режиме.",
        "persona": "Манера общения", "address": "Обращение к вам", "humor": "Юмор, %",
        "verbosity": "Длина ответов", "v_short": "коротко", "v_normal": "средне", "v_detailed": "подробно",
        "reply_lang": "Язык ответов", "l_auto": "как у вас", "custom": "Свои пожелания к стилю (по желанию)",
        "ui_lang": "Язык интерфейса", "stt_lang": "Язык распознавания речи", "wake": "Слова активации (через запятую)",
        "allow_screen": "Разрешить доступ к экрану", "confirm_screen": "Спрашивать перед каждым снимком экрана",
        "confirm_cmd": "Подтверждение команд", "c_risky": "только для рискованных", "c_always": "для всех команд",
        "strategy": "Выбор ключей", "s_balance": "равномерно", "s_priority": "по порядку списка",
        "autostart": "Запускать при входе в систему", "open_log": "Открыть журнал действий",
        "save": "Сохранить", "saved": "Сохранено", "confirm_title": "{name} спрашивает",
        "test_ok": "работает ({n} моделей)", "testing": "Проверяю…",
        "hint_keys": "Бесплатные ключи: aistudio.google.com/apikey, console.groq.com/keys, console.mistral.ai",
    },
    "en": {
        "chat": "Chat", "keys": "Keys", "voice": "Voice", "style": "Personality", "system": "System",
        "send": "Send", "speak": "🎤 Speak", "stop": "⏹ Stop talking", "clear": "Clear conversation",
        "always": "Always listen (say “{name}”)", "type_here": "Type a command or question…",
        "ready": "Ready", "listening": "Listening…", "thinking": "Thinking…", "transcribing": "Transcribing…",
        "waiting_wake": "Waiting for “{name}”…",
        "add": "Add", "import": "Import from text", "edit": "Edit", "delete": "Delete",
        "toggle": "On/off", "test": "Test", "test_all": "Test all",
        "provider": "Provider", "key": "Key", "model": "Chat model", "vision": "Vision model (screen)",
        "refresh": "Refresh model list", "ok": "OK", "cancel": "Cancel", "show": "show",
        "c_on": "On", "c_prov": "Provider", "c_key": "Key", "c_model": "Model", "c_vis": "Vision",
        "import_hint": "Paste keys, one per line. “Groq: key” works too. The provider is detected automatically and can be changed later.",
        "imported": "Keys added: {n}", "no_keys": "No keys recognised.",
        "tts_on": "Speak replies", "engine": "Voice engine",
        "engine_edge": "Edge (online, natural)", "engine_espeak": "Windows (offline)",
        "voice_ru": "Voice (Russian)", "voice_en": "Voice (English)",
        "rate": "Speed, %", "pitch": "Pitch, Hz", "volume": "Volume, %", "test_voice": "Test voice",
        "test_text": "Good afternoon. All systems are running normally.",
        "persona": "Personality", "address": "How to address you", "humor": "Humor, %",
        "verbosity": "Answer length", "v_short": "short", "v_normal": "medium", "v_detailed": "detailed",
        "reply_lang": "Reply language", "l_auto": "same as yours", "custom": "Extra style instructions (optional)",
        "ui_lang": "Interface language", "stt_lang": "Speech recognition language", "wake": "Wake words (comma separated)",
        "allow_screen": "Allow screen access", "confirm_screen": "Ask before every screenshot",
        "confirm_cmd": "Command confirmation", "c_risky": "risky ones only", "c_always": "all commands",
        "strategy": "Key selection", "s_balance": "balanced", "s_priority": "list order",
        "autostart": "Start at login", "open_log": "Open action log",
        "save": "Save", "saved": "Saved", "confirm_title": "{name} asks",
        "test_ok": "works ({n} models)", "testing": "Testing…",
        "hint_keys": "Free keys: aistudio.google.com/apikey, console.groq.com/keys, console.mistral.ai",
    },
}

T["ru"].update({
    "app_sub": "голосовой помощник", "mic": "Говорить", "stop_talk": "Замолчать",
    "empty_keys": "Ключей пока нет. Нажмите «Добавить» или «Импорт из текста».",
    "engine_edge_s": "Edge (онлайн)", "engine_espeak_s": "Windows (офлайн)",
    "keys_title": "API-ключи", "voice_title": "Голос", "style_title": "Манера общения", "system_title": "Система",
    "fixed": "модель заменена на {m}", "ok_state": "работает", "tip_free": "Ключи проверяются при запуске; устаревшие модели заменяются автоматически.",
})
T["en"].update({
    "app_sub": "voice assistant", "mic": "Speak", "stop_talk": "Stop",
    "empty_keys": "No keys yet. Press “Add” or “Import from text”.",
    "engine_edge_s": "Edge (online)", "engine_espeak_s": "Windows (offline)",
    "keys_title": "API keys", "voice_title": "Voice", "style_title": "Personality", "system_title": "System",
    "fixed": "model replaced with {m}", "ok_state": "works", "tip_free": "Keys are checked at startup; outdated models are replaced automatically.",
})

T["ru"].update({"speaking": "говорю", "cores": "Ядра ИИ", "cpu": "ЦП", "ram": "ОЗУ", "no_cores": "нет ключей",
                "core_ok": "готов", "core_cool": "пауза", "core_off": "выкл", "core_err": "ошибка"})
T["en"].update({"speaking": "speaking", "cores": "AI cores", "cpu": "CPU", "ram": "RAM", "no_cores": "no keys",
                "core_ok": "ready", "core_cool": "cooling", "core_off": "off", "core_err": "error"})

T["ru"]["you"] = "вы"
T["en"]["you"] = "you"

T["ru"]["mic_sens"] = "Чувствительность микрофона (1-10)"
T["en"]["mic_sens"] = "Microphone sensitivity (1-10)"

T["ru"].update({"s_fast": "самый быстрый", "mic_end": "Пауза в конце фразы (0.1 с)", "paste": "Вставить",
                "copy": "Копировать", "cut": "Вырезать", "paste_clip": "Вставить из буфера"})
T["en"].update({"s_fast": "fastest", "mic_end": "End-of-phrase pause (0.1 s)", "paste": "Paste",
                "copy": "Copy", "cut": "Cut", "paste_clip": "Paste from clipboard"})

T["ru"].update({"auto":"Автоматизация", "auto_desc":"Режим «Сделаю сам»: опишите задачу, дайте время. {name} сканирует экран и управляет мышкой и клавиатурой.", "auto_task":"Задача:", "auto_time":"Время (сек):", "auto_start":"Начать", "auto_running":"Выполняю...", "auto_empty":"Введите задачу", "warning":"Предупреждение"})
T["en"].update({"auto":"Automation", "auto_desc":"Do it for me: describe the task and give time. {name} scans and controls.", "auto_task":"Task:", "auto_time":"Time (sec):", "auto_start":"Start", "auto_running":"Running...", "auto_empty":"Enter task", "warning":"Warning"})

T["ru"].update({
    "auto": "Сделаю сам", "auto_title": "Режим «Сделаю сам»",
    "auto_desc": "Опишите задачу и время на неё. {name} свернётся, будет смотреть на экран и сам управлять мышью и клавиатурой. "
                 "Не успеет или застрянет — просто остановится. Спросит разрешение только перед удалением. "
                 "Остановить в любой момент: клавиша Esc, кнопка «Стоп» или слово «стоп». "
                 "Можно и голосом: «{name}, сделай сам …» — он спросит, сколько времени дать.",
    "auto_task": "Задача", "auto_time": "Время на задачу (секунд)", "auto_start": "Начать", "auto_stop": "Стоп (Esc)",
    "auto_empty": "Опишите задачу", "auto_off": "Режим «Сделаю сам» выключен в настройках (вкладка «Система»).",
    "allow_auto": "Разрешить режим «Сделаю сам» ({name} управляет мышью и клавиатурой)",
    "support": "Поддержать", "warning": "Внимание"})
T["en"].update({
    "auto": "Do it myself", "auto_title": "Do-it-myself mode",
    "auto_desc": "Describe the task and a time limit. {name} minimizes itself, watches the screen and controls the mouse and "
                 "keyboard. If it cannot finish in time or gets stuck, it just stops. It asks permission only before deleting. "
                 "Stop any time: Esc key, the Stop button or say \"stop\". "
                 "By voice: \"{name}, do it yourself ...\" - it will ask how much time to take.",
    "auto_task": "Task", "auto_time": "Time limit (seconds)", "auto_start": "Start", "auto_stop": "Stop (Esc)",
    "auto_empty": "Describe the task", "auto_off": "Do-it-myself mode is turned off in settings (System tab).",
    "allow_auto": "Allow do-it-myself mode ({name} controls the mouse and keyboard)",
    "support": "Support", "warning": "Notice"})

# ---------- Italiano ----------
T["it"] = {
    "chat": "Chat",
    "keys": "Chiavi",
    "voice": "Voce",
    "style": "Personalità",
    "system": "Sistema",
    "send": "Invia",
    "speak": "🎤 Parla",
    "stop": "⏹ Taci",
    "clear": "Cancella conversazione",
    "always": "Ascolta sempre (di' «{name}»)",
    "type_here": "Scrivi un comando o una domanda…",
    "ready": "Pronto",
    "listening": "Ascolto…",
    "thinking": "Penso…",
    "transcribing": "Riconosco la voce…",
    "waiting_wake": "Attendo «{name}»…",
    "add": "Aggiungi",
    "import": "Importa da testo",
    "edit": "Modifica",
    "delete": "Elimina",
    "toggle": "Attiva/disattiva",
    "test": "Verifica",
    "test_all": "Verifica tutto",
    "provider": "Servizio",
    "key": "Chiave",
    "model": "Modello (chat)",
    "vision": "Modello con schermo (vision)",
    "refresh": "Aggiorna elenco modelli",
    "ok": "OK",
    "cancel": "Annulla",
    "show": "mostra",
    "c_on": "On",
    "c_prov": "Servizio",
    "c_key": "Chiave",
    "c_model": "Modello",
    "c_vis": "Vision",
    "import_hint": "Incolla le chiavi, una per riga. Funziona anche «Groq: chiave». Il servizio viene riconosciuto da solo e si può cambiare dopo.",
    "imported": "Chiavi aggiunte: {n}",
    "no_keys": "Nessuna chiave riconosciuta.",
    "tts_on": "Rispondi a voce",
    "engine": "Motore vocale",
    "engine_edge": "Edge (online, naturale)",
    "engine_espeak": "Windows (offline)",
    "voice_ru": "Voce (russo)",
    "voice_en": "Voce (inglese)",
    "voice_it": "Voce (italiano)",
    "rate": "Velocità, %",
    "pitch": "Tono, Hz",
    "volume": "Volume, %",
    "test_voice": "Prova la voce",
    "test_text": "Buon pomeriggio. Tutti i sistemi funzionano regolarmente.",
    "persona": "Personalità",
    "address": "Come rivolgersi a te",
    "humor": "Umorismo, %",
    "verbosity": "Lunghezza delle risposte",
    "v_short": "brevi",
    "v_normal": "medie",
    "v_detailed": "dettagliate",
    "reply_lang": "Lingua delle risposte",
    "l_auto": "come la tua",
    "custom": "Istruzioni di stile aggiuntive (facoltativo)",
    "ui_lang": "Lingua dell'interfaccia",
    "stt_lang": "Lingua del riconoscimento vocale",
    "wake": "Parole di attivazione (separate da virgola)",
    "allow_screen": "Consenti l'accesso allo schermo",
    "confirm_screen": "Chiedi prima di ogni schermata",
    "confirm_cmd": "Conferma dei comandi",
    "c_risky": "solo quelli rischiosi",
    "c_always": "tutti i comandi",
    "strategy": "Scelta delle chiavi",
    "s_balance": "bilanciata",
    "s_priority": "ordine dell'elenco",
    "autostart": "Avvia all'accesso",
    "open_log": "Apri il registro delle azioni",
    "save": "Salva",
    "saved": "Salvato",
    "confirm_title": "{name} chiede",
    "test_ok": "funziona ({n} modelli)",
    "testing": "Verifica in corso…",
    "hint_keys": "Chiavi gratuite: aistudio.google.com/apikey, console.groq.com/keys, console.mistral.ai",
    "app_sub": "assistente vocale",
    "mic": "Parla",
    "stop_talk": "Taci",
    "empty_keys": "Ancora nessuna chiave. Premi «Aggiungi» o «Importa da testo».",
    "engine_edge_s": "Edge (online)",
    "engine_espeak_s": "Windows (offline)",
    "keys_title": "Chiavi API",
    "voice_title": "Voce",
    "style_title": "Personalità",
    "system_title": "Sistema",
    "fixed": "modello sostituito con {m}",
    "ok_state": "funziona",
    "tip_free": "Le chiavi vengono verificate all'avvio; i modelli obsoleti vengono sostituiti automaticamente.",
    "speaking": "parlo",
    "cores": "Core IA",
    "cpu": "CPU",
    "ram": "RAM",
    "no_cores": "nessuna chiave",
    "core_ok": "pronto",
    "core_cool": "in pausa",
    "core_off": "off",
    "core_err": "errore",
    "you": "tu",
    "mic_sens": "Sensibilità del microfono (1-10)",
    "s_fast": "il più veloce",
    "mic_end": "Pausa a fine frase (0,1 s)",
    "paste": "Incolla",
    "copy": "Copia",
    "cut": "Taglia",
    "paste_clip": "Incolla dagli appunti",
    "auto": "Fai da solo",
    "auto_title": "Modalità «Fai da solo»",
    "auto_desc": "Descrivi il compito e il tempo a disposizione. {name} si riduce a icona, guarda lo schermo e usa mouse e tastiera da solo. Se non fa in tempo o si blocca, si ferma. Chiede il permesso solo prima di eliminare qualcosa. Per fermarlo in qualsiasi momento: tasto Esc, pulsante «Stop» o la parola «stop». Anche a voce: «{name}, fai da solo …»: ti chiederà quanto tempo concedergli.",
    "auto_task": "Compito",
    "auto_time": "Tempo a disposizione (secondi)",
    "auto_start": "Avvia",
    "auto_stop": "Stop (Esc)",
    "auto_running": "In esecuzione...",
    "auto_empty": "Descrivi il compito",
    "auto_off": "La modalità «Fai da solo» è disattivata nelle impostazioni (scheda «Sistema»).",
    "allow_auto": "Consenti la modalità «Fai da solo» ({name} usa mouse e tastiera)",
    "support": "Supporta",
    "warning": "Attenzione",
}
T["ru"]["voice_it"] = "Голос (итальянский)"
T["en"]["voice_it"] = "Voice (Italian)"

T["ru"].update({"auto_cursor": "Движение курсора", "cur_off": "мгновенно", "cur_fast": "быстро", "cur_normal": "плавно", "cur_slow": "медленно"})
T["en"].update({"auto_cursor": "Cursor movement", "cur_off": "instant", "cur_fast": "fast", "cur_normal": "smooth", "cur_slow": "slow"})
T["it"].update({"auto_cursor": "Movimento del cursore", "cur_off": "istantaneo", "cur_fast": "veloce", "cur_normal": "fluido", "cur_slow": "lento"})

T["ru"].update({"theme": "Стиль оформления", "theme_jarvis": "Jarvis (классический)", "theme_green": "Яркий зелёный",
                "theme_win11": "Windows 11", "rename": "Название", "style_btn": "Стиль",
                "rename_title": "Название помощника",
                "rename_hint": "Как назвать помощника? Название видно в окне и работает как слово активации.",
                "rename_reset": "По умолчанию"})
T["en"].update({"theme": "Interface style", "theme_jarvis": "Jarvis (classic)", "theme_green": "Bright green",
                "theme_win11": "Windows 11", "rename": "Name", "style_btn": "Style",
                "rename_title": "Assistant name",
                "rename_hint": "What should the assistant be called? The name is shown in the window and works as the wake word.",
                "rename_reset": "Default"})
T["it"].update({"theme": "Stile dell'interfaccia", "theme_jarvis": "Jarvis (classico)", "theme_green": "Verde brillante",
                "theme_win11": "Windows 11", "rename": "Nome", "style_btn": "Stile",
                "rename_title": "Nome dell'assistente",
                "rename_hint": "Come vuoi chiamare l'assistente? Il nome appare nella finestra e funziona come parola di attivazione.",
                "rename_reset": "Predefinito"})

T["ru"].update({
    "local_title": "Локальный режим (видеокарта этого ПК)",
    "local_idle": "Модель работает на этом ПК через Ollama, без облака. Нажмите «Определить и настроить».",
    "local_only": "Только локально (без облака)", "local_setup": "Определить и настроить", "local_install": "Установить Ollama",
    "local_chat": "Модель чата", "local_vision": "Модель экрана", "local_stt": "Распознавание речи на этом ПК",
    "local_stt_install": "Установить", "local_gpu": "Видеокарта: {gpu}, {gb} ГБ",
    "local_nogpu": "Видеокарта NVIDIA не найдена, будет медленно (процессор).",
    "local_noollama": "Ollama не найдена. Нажмите «Установить Ollama».", "local_starting": "Запускаю Ollama…",
    "local_pull": "Скачиваю {model}: {pct}%", "local_warm": "Загружаю модель в видеопамять…",
    "local_ready": "Готово: чат {chat}, экран {vision}. Локальный режим включён.", "local_err": "Ошибка: {err}",
    "local_installing": "Устанавливаю {what}… это может занять несколько минут.", "local_installed": "Установлено: {what}.",
    "local_on": "Локальный режим включён: запросы идут только на этот ПК.",
    "local_off": "Локальный режим выключен: используются облачные ключи.",
    "local_stt_hint": "Скачает модель распознавания при первом использовании (до 1,6 ГБ)."})
T["en"].update({
    "local_title": "Local mode (this PC's GPU)",
    "local_idle": "The model runs on this PC through Ollama, no cloud. Press “Detect and set up”.",
    "local_only": "Local only (no cloud)", "local_setup": "Detect and set up", "local_install": "Install Ollama",
    "local_chat": "Chat model", "local_vision": "Screen model", "local_stt": "Speech recognition on this PC",
    "local_stt_install": "Install", "local_gpu": "GPU: {gpu}, {gb} GB",
    "local_nogpu": "No NVIDIA GPU found, it will be slow (CPU).",
    "local_noollama": "Ollama not found. Press “Install Ollama”.", "local_starting": "Starting Ollama…",
    "local_pull": "Downloading {model}: {pct}%", "local_warm": "Loading the model into video memory…",
    "local_ready": "Done: chat {chat}, screen {vision}. Local mode is on.", "local_err": "Error: {err}",
    "local_installing": "Installing {what}… this may take a few minutes.", "local_installed": "Installed: {what}.",
    "local_on": "Local mode on: requests go only to this PC.",
    "local_off": "Local mode off: cloud keys are used.",
    "local_stt_hint": "Downloads the recognition model on first use (up to 1.6 GB)."})
T["it"].update({
    "local_title": "Modalità locale (GPU di questo PC)",
    "local_idle": "Il modello gira su questo PC tramite Ollama, senza cloud. Premi «Rileva e configura».",
    "local_only": "Solo in locale (senza cloud)", "local_setup": "Rileva e configura", "local_install": "Installa Ollama",
    "local_chat": "Modello chat", "local_vision": "Modello schermo", "local_stt": "Riconoscimento vocale su questo PC",
    "local_stt_install": "Installa", "local_gpu": "GPU: {gpu}, {gb} GB",
    "local_nogpu": "Nessuna GPU NVIDIA trovata: sarà lento (CPU).",
    "local_noollama": "Ollama non trovata. Premi «Installa Ollama».", "local_starting": "Avvio Ollama…",
    "local_pull": "Scarico {model}: {pct}%", "local_warm": "Carico il modello nella memoria video…",
    "local_ready": "Fatto: chat {chat}, schermo {vision}. Modalità locale attiva.", "local_err": "Errore: {err}",
    "local_installing": "Installo {what}… può richiedere qualche minuto.", "local_installed": "Installato: {what}.",
    "local_on": "Modalità locale attiva: le richieste vanno solo a questo PC.",
    "local_off": "Modalità locale disattivata: si usano le chiavi cloud.",
    "local_stt_hint": "Scarica il modello di riconoscimento al primo uso (fino a 1,6 GB)."})

T["ru"]["local_stt_missing"] = "Пакет faster-whisper не установлен: нажмите «Установить»."
T["en"]["local_stt_missing"] = "The faster-whisper package is not installed: press “Install”."
T["it"]["local_stt_missing"] = "Il pacchetto faster-whisper non è installato: premi «Installa»."

T["ru"].update({"theme_green": "Pear (яркий зелёный)", "orb": "Кружок (анимация)", "orb_auto": "как в стиле",
    "orb_arc": "Реактор", "orb_pear": "Груши", "orb_ring": "Кольцо",
    "pick_title": "Выбор моделей", "pick_chat": "Модель для чата", "pick_vision": "Модель для экрана",
    "pick_none": "Не использовать экран", "pick_custom": "Своя модель:", "pick_big": "может не поместиться в видеопамять",
    "pick_go": "Скачать и включить", "pick_dl": "К скачиванию: ≈{gb} ГБ", "pick_nodl": "Всё уже скачано",
    "pick_hint": "★ рекомендуем для вашей видеокарты, ✓ уже скачана. Другие модели: ollama.com/library"})
T["en"].update({"theme_green": "Pear (bright green)", "orb": "Orb animation", "orb_auto": "match the style",
    "orb_arc": "Reactor", "orb_pear": "Pears", "orb_ring": "Ring",
    "pick_title": "Choose models", "pick_chat": "Chat model", "pick_vision": "Screen model",
    "pick_none": "Do not use the screen", "pick_custom": "Your own model:", "pick_big": "may not fit in video memory",
    "pick_go": "Download and enable", "pick_dl": "To download: ≈{gb} GB", "pick_nodl": "Everything is already downloaded",
    "pick_hint": "★ recommended for your GPU, ✓ already downloaded. More models: ollama.com/library"})
T["it"].update({"theme_green": "Pear (verde brillante)", "orb": "Animazione del cerchio", "orb_auto": "come lo stile",
    "orb_arc": "Reattore", "orb_pear": "Pere", "orb_ring": "Anello",
    "pick_title": "Scelta dei modelli", "pick_chat": "Modello chat", "pick_vision": "Modello schermo",
    "pick_none": "Non usare lo schermo", "pick_custom": "Modello a scelta:", "pick_big": "potrebbe non entrare nella memoria video",
    "pick_go": "Scarica e attiva", "pick_dl": "Da scaricare: ≈{gb} GB", "pick_nodl": "Tutto già scaricato",
    "pick_hint": "★ consigliato per la tua scheda, ✓ già scaricato. Altri modelli: ollama.com/library"})

T["ru"].update({"tools": "ИНСТРУМЕНТЫ", "layout_title": "Расположение на главном экране",
    "layout_hint": "Стрелками меняйте порядок, галочкой скрывайте. Чат всегда виден.",
    "layout_left": "Левая колонка", "layout_tabs": "Вкладки", "layout_reset": "Сбросить расположение",
    "blk_orb": "Кружок", "blk_controls": "Управление", "blk_sys": "Система (ЦП, ОЗУ)", "blk_support": "Поддержать", "blk_cores": "Ядра ИИ",
    "timers_title": "Таймеры", "timer_what": "Что напомнить:", "timer_min": "минут:", "timer_start": "Запустить",
    "timer_default": "Время вышло", "timer_done": "Таймер: {text}", "timer_none": "Активных таймеров нет",
    "timer_bad": "Укажите от 0,1 до 1440 минут.", "timer_min_unit": "мин",
    "rates_title": "Курсы валют", "rates_refresh": "Обновить", "rates_none": "Нажмите «Обновить» (нужен интернет)",
    "rates_as_of": "обновлено", "rates_err": "Курсы не загрузились: {err}"})
T["en"].update({"tools": "TOOLS", "layout_title": "Main screen layout",
    "layout_hint": "Use the arrows to change the order, untick to hide. The chat is always visible.",
    "layout_left": "Left column", "layout_tabs": "Tabs", "layout_reset": "Reset layout",
    "blk_orb": "Orb", "blk_controls": "Controls", "blk_sys": "System (CPU, RAM)", "blk_support": "Support", "blk_cores": "AI cores",
    "timers_title": "Timers", "timer_what": "Remind me about:", "timer_min": "minutes:", "timer_start": "Start",
    "timer_default": "Time is up", "timer_done": "Timer: {text}", "timer_none": "No active timers",
    "timer_bad": "Enter from 0.1 to 1440 minutes.", "timer_min_unit": "min",
    "rates_title": "Exchange rates", "rates_refresh": "Refresh", "rates_none": "Press “Refresh” (needs internet)",
    "rates_as_of": "updated", "rates_err": "Rates did not load: {err}"})
T["it"].update({"tools": "STRUMENTI", "layout_title": "Disposizione della schermata principale",
    "layout_hint": "Usa le frecce per cambiare l'ordine, togli la spunta per nascondere. La chat è sempre visibile.",
    "layout_left": "Colonna sinistra", "layout_tabs": "Schede", "layout_reset": "Ripristina disposizione",
    "blk_orb": "Cerchio", "blk_controls": "Comandi", "blk_sys": "Sistema (CPU, RAM)", "blk_support": "Sostieni", "blk_cores": "Core IA",
    "timers_title": "Timer", "timer_what": "Ricordami di:", "timer_min": "minuti:", "timer_start": "Avvia",
    "timer_default": "Tempo scaduto", "timer_done": "Timer: {text}", "timer_none": "Nessun timer attivo",
    "timer_bad": "Inserisci da 0,1 a 1440 minuti.", "timer_min_unit": "min",
    "rates_title": "Cambi valutari", "rates_refresh": "Aggiorna", "rates_none": "Premi «Aggiorna» (serve Internet)",
    "rates_as_of": "aggiornato", "rates_err": "Cambi non caricati: {err}"})

T["ru"].update({"build_title": "Сверхразум: создать приложение", "build_desc": "Опишите приложение обычными словами. Модель напишет код, сама создаст тесты, запустит их и исправит ошибки. Окно программы не откроется само: проект появится в папке Projects.",
    "build_start": "Создать", "build_empty": "Опишите, какое приложение нужно.", "build_busy_msg": "Уже идёт создание приложения, дождитесь окончания.",
    "build_idle": "Готово к работе. Нужна локальная модель или ключи (вкладка «Ключи»).", "build_running": "Работаю… это может занять несколько минут.",
    "build_ok": "Приложение готово.\nПапка: {path}\n{summary}", "build_fail": "Не получилось: {err}\nПапка с последней версией: {path}"})
T["en"].update({"build_title": "Super-mind: build an application", "build_desc": "Describe the app in plain words. The model writes the code, creates its own tests, runs them and fixes errors. The program window is not opened automatically: the project appears in the Projects folder.",
    "build_start": "Build", "build_empty": "Describe the application you need.", "build_busy_msg": "An application is already being built, please wait.",
    "build_idle": "Ready. Needs a local model or keys (Keys tab).", "build_running": "Working… this may take a few minutes.",
    "build_ok": "Application is ready.\nFolder: {path}\n{summary}", "build_fail": "Did not work out: {err}\nFolder with the latest version: {path}"})
T["it"].update({"build_title": "Super-mente: crea un'applicazione", "build_desc": "Descrivi l'app con parole semplici. Il modello scrive il codice, crea i propri test, li esegue e corregge gli errori. La finestra del programma non si apre da sola: il progetto compare nella cartella Projects.",
    "build_start": "Crea", "build_empty": "Descrivi l'applicazione che ti serve.", "build_busy_msg": "Un'applicazione è già in creazione, attendi.",
    "build_idle": "Pronto. Serve un modello locale o le chiavi (scheda Chiavi).", "build_running": "Lavoro… può richiedere qualche minuto.",
    "build_ok": "Applicazione pronta.\nCartella: {path}\n{summary}", "build_fail": "Non ci sono riuscito: {err}\nCartella con l'ultima versione: {path}"})

T["ru"].update({"build_disabled": "Сверхразум выключен. Он включается в настройках (builder_enabled в config.json) после проверки безопасности.",
    "privacy_title": "Конфиденциальность",
    "priv_chat": "тексты вопросов и ответов (облачная модель)", "priv_voice": "речь для распознавания (облако)",
    "priv_screen": "снимки экрана, когда Jarvis их смотрит (облако)",
    "priv_cloud_list": "В облако уходит:", "priv_nothing_cloud": "В облако ничего не уходит: включён полностью локальный режим.",
    "priv_local_ok": "Всё остальное остаётся на этом ПК. Журнал действий: jarvis.log.",
    "priv_local_none": "Для полностью локальной работы включите «Только локально» и «Распознавание речи на этом ПК».",
    "priv_log": "«Всегда слушай» выключено по умолчанию и не отправляет речь, пока не услышит слово активации."})
T["en"].update({"build_disabled": "The super-mind builder is off. Enable it in settings (builder_enabled in config.json) after the safety check.",
    "privacy_title": "Privacy",
    "priv_chat": "question and answer text (cloud model)", "priv_voice": "speech for recognition (cloud)",
    "priv_screen": "screenshots when Jarvis looks at the screen (cloud)",
    "priv_cloud_list": "Sent to the cloud:", "priv_nothing_cloud": "Nothing is sent to the cloud: fully local mode is on.",
    "priv_local_ok": "Everything else stays on this PC. Action log: jarvis.log.",
    "priv_local_none": "For fully local work enable “Local only” and “Speech recognition on this PC”.",
    "priv_log": "“Always listen” is off by default and sends no speech until it hears the wake word."})
T["it"].update({"build_disabled": "Super-mente disattivata. Si attiva nelle impostazioni (builder_enabled in config.json) dopo il controllo di sicurezza.",
    "privacy_title": "Privacy",
    "priv_chat": "testo di domande e risposte (modello cloud)", "priv_voice": "voce per il riconoscimento (cloud)",
    "priv_screen": "schermate quando Jarvis guarda lo schermo (cloud)",
    "priv_cloud_list": "Inviato al cloud:", "priv_nothing_cloud": "Nel cloud non va nulla: modalità completamente locale attiva.",
    "priv_local_ok": "Il resto resta su questo PC. Registro azioni: jarvis.log.",
    "priv_local_none": "Per lavorare del tutto in locale attiva «Solo in locale» e «Riconoscimento vocale su questo PC».",
    "priv_log": "«Ascolta sempre» è disattivato di default e non invia audio finché non sente la parola di attivazione."})

T["ru"]["priv_dev"] = "Разработчику не передаётся ничего: в программе нет сбора данных и телеметрии (на текущей версии)."
T["en"]["priv_dev"] = "Nothing is sent to the developer: the program has no data collection or telemetry (in the current version)."
T["it"]["priv_dev"] = "Non viene inviato nulla allo sviluppatore: il programma non raccoglie dati né telemetria (versione attuale)."

T["ru"]["orb_sphere"] = "Сфера из шариков (3D)"
T["en"]["orb_sphere"] = "Ball sphere (3D)"
T["it"]["orb_sphere"] = "Sfera di palline (3D)"

T["ru"].update({"selfcheck_ask_fix": "Исправить найденное автоматически? (исправляется только повреждённый конфиг, ошибки в коде нужно исправить вручную)",
    "selfcheck_integrity_warn": "Внимание: файлы программы изменены или подпись не совпадает. Переустановите программу из официальной сборки.",
    "selfcheck_nothing": "Исправлять нечего.", "integrity_title": "Целостность программы",
    "integrity_btn": "Проверить файлы", "integrity_ok": "Файлы не изменены.", "integrity_nosig": "Сборка для разработки: файлы не подписаны.",
    "integrity_badsig": "Подпись не совпадает: манифест изменён.", "integrity_tampered": "Найдены изменения в файлах.",
    "integrity_nocrypto": "Проверка подписи недоступна: нет пакета cryptography."})
T["en"].update({"selfcheck_ask_fix": "Fix what was found automatically? (only a broken config is fixed; code errors must be fixed by hand)",
    "selfcheck_integrity_warn": "Warning: program files were changed or the signature does not match. Reinstall from the official build.",
    "selfcheck_nothing": "Nothing to fix.", "integrity_title": "Program integrity",
    "integrity_btn": "Check files", "integrity_ok": "Files are unchanged.", "integrity_nosig": "Development build: files are not signed.",
    "integrity_badsig": "Signature mismatch: the manifest was changed.", "integrity_tampered": "Files have been changed.",
    "integrity_nocrypto": "Signature check unavailable: the cryptography package is missing."})
T["it"].update({"selfcheck_ask_fix": "Correggere automaticamente ciò che è stato trovato? (si corregge solo una configurazione danneggiata; gli errori nel codice vanno corretti a mano)",
    "selfcheck_integrity_warn": "Attenzione: i file del programma sono stati modificati o la firma non corrisponde. Reinstalla dalla build ufficiale.",
    "selfcheck_nothing": "Niente da correggere.", "integrity_title": "Integrità del programma",
    "integrity_btn": "Controlla i file", "integrity_ok": "I file non sono stati modificati.", "integrity_nosig": "Build di sviluppo: i file non sono firmati.",
    "integrity_badsig": "La firma non corrisponde: il manifest è stato modificato.", "integrity_tampered": "I file sono stati modificati.",
    "integrity_nocrypto": "Controllo della firma non disponibile: manca il pacchetto cryptography."})

T["ru"].update({"auto_mode_label": "Режим", "auto_mode_visual": "Визуально: мышь и клавиатура по экрану",
                "auto_mode_console": "Консольно: код в песочнице (игры, скрипты), быстрее и легче"})
T["en"].update({"auto_mode_label": "Mode", "auto_mode_visual": "Visual: mouse and keyboard on screen",
                "auto_mode_console": "Console: code in a sandbox (games, scripts), faster and lighter"})
T["it"].update({"auto_mode_label": "Modalità", "auto_mode_visual": "Visiva: mouse e tastiera sullo schermo",
                "auto_mode_console": "Console: codice in sandbox (giochi, script), più veloce e leggera"})

T["ru"].update({"pick_need_chat": "Выберите модель для чата: без неё локальный режим не запустится."})
T["en"].update({"pick_need_chat": "Choose a chat model: the local mode cannot start without one."})
T["it"].update({"pick_need_chat": "Scegli un modello per la chat: senza di esso la modalità locale non può partire."})

T["ru"].update({"local_busy": "Настройка уже идёт: дождитесь окончания загрузки, прежде чем нажимать снова."})
T["en"].update({"local_busy": "Setup is already running: wait for the download to finish before pressing again."})
T["it"].update({"local_busy": "La configurazione è già in corso: attendi la fine del download prima di premere di nuovo."})

T["ru"]["theme_christmas"] = "Новогодний (красно-зелёный)"
T["en"]["theme_christmas"] = "Christmas (red and green)"
T["it"]["theme_christmas"] = "Natalizio (rosso e verde)"

T["ru"]["bday_btn"] = "Поздравить разработчика?"
T["en"]["bday_btn"] = "Congratulate the developer?"
T["it"]["bday_btn"] = "Fai gli auguri allo sviluppatore?"

# ---------- версия с новыми стилями ----------
T["ru"].update({
    "theme_green": "Pear (груша)", "theme_aurora": "Полярное сияние", "theme_terminal": "Ретро-терминал",
    "theme_porcelain": "Фарфор (светлый)", "theme_eclipse": "Затмение", "theme_synthwave": "Неоновый закат",
    "theme_christmas": "Новогодний", "theme_birthday": "День рождения",
    "theme_khokhloma": "Хохлома", "theme_celadon": "Селадон", "theme_malachite": "Малахит", "theme_hearth": "Очаг", "theme_linen": "Лён",
    "orb_globe": "Снежный шар", "orb_aurora": "Сияние", "orb_scope": "Осциллограф", "orb_rosette": "Розетка",
    "orb_eclipse": "Затмение", "orb_sun": "Солнце", "orb_sphere": "Сфера 3D",
    "sys_title": "Компьютер", "tools": "Инструменты", "type_here": "Напишите команду или вопрос…",
    "weekdays": "понедельник вторник среда четверг пятница суббота воскресенье",
    "hello": "Здравствуйте! Я {name}.", "hello_hint": "Спросите голосом или текстом. Для начала попробуйте:",
    "try1": "Открой YouTube", "try2": "Что у меня на экране?", "try3": "Сделай сам: открой блокнот и напиши привет",
    "try4": "Поставь громкость на 40", "key_empty": "Сначала вставьте ключ.", "models_n": "Моделей: {n}",
    "key_del_ask": "Удалить этот ключ?",
    "priv_tts": "тексты ответов для озвучки (голос Edge, серверы Microsoft; офлайн-голос Windows это отключает)",
    "priv_screen": "снимки экрана, когда помощник их смотрит (облако)",
    "priv_nothing_cloud": "Вопросы, речь, снимки экрана и озвучка обрабатываются на этом ПК.",
    "priv_local_ok": "Журнал действий хранится на этом ПК: commands.log.",
    "priv_local_none": "Чтобы всё работало на этом ПК, включите «Только локально» и «Распознавание речи на этом ПК» (вкладка «Ключи») и голос «Windows (офлайн)» (вкладка «Голос»).",
    "priv_log": "«Всегда слушать» выключено по умолчанию. Когда оно включено, каждая услышанная фраза отправляется на распознавание, чтобы найти слово активации. Если включено распознавание на этом ПК, речь остаётся здесь."})
T["en"].update({
    "theme_green": "Pear", "theme_aurora": "Northern lights", "theme_terminal": "Retro terminal",
    "theme_porcelain": "Porcelain (light)", "theme_eclipse": "Eclipse", "theme_synthwave": "Neon sunset",
    "theme_christmas": "Christmas", "theme_birthday": "Birthday",
    "theme_khokhloma": "Khokhloma", "theme_celadon": "Celadon", "theme_malachite": "Malachite", "theme_hearth": "Hearth", "theme_linen": "Linen",
    "orb_globe": "Snow globe", "orb_aurora": "Aurora", "orb_scope": "Oscilloscope", "orb_rosette": "Rosette",
    "orb_eclipse": "Eclipse", "orb_sun": "Sun", "orb_sphere": "3D sphere",
    "sys_title": "Computer", "tools": "Tools", "type_here": "Type a command or a question…",
    "weekdays": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday",
    "hello": "Hello! I am {name}.", "hello_hint": "Ask by voice or text. To begin, try:",
    "try1": "Open YouTube", "try2": "What is on my screen?", "try3": "Do it yourself: open Notepad and type hello",
    "try4": "Set the volume to 40", "key_empty": "Paste a key first.", "models_n": "Models: {n}",
    "key_del_ask": "Delete this key?",
    "priv_tts": "reply text for speech (Edge voice, Microsoft servers; the offline Windows voice avoids this)",
    "priv_screen": "screenshots when the assistant looks at the screen (cloud)",
    "priv_nothing_cloud": "Questions, speech, screenshots and spoken replies are processed on this PC.",
    "priv_local_ok": "The action log is stored on this PC: commands.log.",
    "priv_local_none": "To keep everything on this PC, turn on “Local only” and “Speech recognition on this PC” (Keys tab) and the “Windows (offline)” voice (Voice tab).",
    "priv_log": "“Always listen” is off by default. When it is on, every phrase it hears is sent for recognition to find the wake word. With recognition on this PC, speech stays here."})
T["it"].update({
    "theme_green": "Pear (pera)", "theme_aurora": "Aurora boreale", "theme_terminal": "Terminale retrò",
    "theme_porcelain": "Porcellana (chiaro)", "theme_eclipse": "Eclissi", "theme_synthwave": "Tramonto al neon",
    "theme_christmas": "Natalizio", "theme_birthday": "Compleanno",
    "theme_khokhloma": "Khokhloma", "theme_celadon": "Céladon", "theme_malachite": "Malachite", "theme_hearth": "Focolare", "theme_linen": "Lino",
    "orb_globe": "Palla di neve", "orb_aurora": "Aurora", "orb_scope": "Oscilloscopio", "orb_rosette": "Rosone",
    "orb_eclipse": "Eclissi", "orb_sun": "Sole", "orb_sphere": "Sfera 3D",
    "sys_title": "Computer", "tools": "Strumenti", "type_here": "Scrivi un comando o una domanda…",
    "weekdays": "lunedì martedì mercoledì giovedì venerdì sabato domenica",
    "hello": "Ciao! Sono {name}.", "hello_hint": "Chiedi a voce o per iscritto. Per iniziare, prova:",
    "try1": "Apri YouTube", "try2": "Cosa c'è sul mio schermo?", "try3": "Fai da solo: apri il Blocco note e scrivi ciao",
    "try4": "Imposta il volume a 40", "key_empty": "Prima incolla una chiave.", "models_n": "Modelli: {n}",
    "key_del_ask": "Eliminare questa chiave?",
    "priv_tts": "testo delle risposte per la voce (voce Edge, server Microsoft; la voce offline di Windows lo evita)",
    "priv_screen": "schermate quando l'assistente guarda lo schermo (cloud)",
    "priv_nothing_cloud": "Domande, voce, schermate e risposte parlate vengono elaborate su questo PC.",
    "priv_local_ok": "Il registro delle azioni resta su questo PC: commands.log.",
    "priv_local_none": "Per tenere tutto su questo PC attiva «Solo in locale» e «Riconoscimento vocale su questo PC» (scheda Chiavi) e la voce «Windows (offline)» (scheda Voce).",
    "priv_log": "«Ascolta sempre» è disattivato di default. Quando è attivo, ogni frase sentita viene inviata al riconoscimento per trovare la parola di attivazione. Con il riconoscimento su questo PC la voce resta qui."})

# ---------- сообщения ядра для нового окна ----------
T["ru"].update({"key_dup": "Такой ключ уже есть в списке.", "ollama_silent": "Ollama не отвечает. Перезапустите её и попробуйте снова.",
                "mic_missing": "Микрофон не найден. Подключите его и проверьте разрешение в параметрах Windows: Конфиденциальность, Микрофон."})
T["en"].update({"key_dup": "This key is already in the list.", "ollama_silent": "Ollama is not responding. Restart it and try again.",
                "mic_missing": "No microphone found. Connect one and check the permission in Windows settings: Privacy, Microphone."})
T["it"].update({"key_dup": "Questa chiave è già nell'elenco.", "ollama_silent": "Ollama non risponde. Riavvialo e riprova.",
                "mic_missing": "Microfono non trovato. Collegalo e controlla il permesso nelle impostazioni di Windows: Privacy, Microfono."})

T["ru"]["ask_long"] = "Текст слишком длинный: не больше {n} знаков за раз."
T["en"]["ask_long"] = "The text is too long: up to {n} characters at a time."
T["it"]["ask_long"] = "Il testo è troppo lungo: al massimo {n} caratteri per volta."
