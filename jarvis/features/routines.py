"""Сценарии: одна фраза выполняет до пяти шагов подряд.

Модель может только запустить готовый сценарий или прочитать список. Создавать и менять сценарии ей нельзя намеренно:
текст на экране или на сайте мог бы уговорить её записать вредные шаги, которые сработают позже от обычной фразы.
Поэтому сохранение и удаление есть только у страницы (do_save, do_delete), и в TOOLS их добавлять не нужно.
Действия идут через assistant.tools.run со всеми его вопросами; команда спрашивает разрешение каждый раз, даже безопасная.
"""
import os
import re
import sys
import threading
import time
import unicodedata
from urllib.parse import urlsplit

from ..assistant import AUTO_RX, CANCEL_RX, STOP_RX
from ..core import Refused
from ..themes import THEME_ORDER
from ..tools import Stopped, blocked_reason, is_safe_command
from . import Base

MAX_STEPS, MAX_ITEMS, MAX_WAIT = 5, 30, 600
SAY_LIMIT, LINGER = 90, 8          # секунд: сколько ждать конца фразы; сколько страница показывает итог
MEDIA = ("play-pause", "next", "previous", "stop")
SETTING = {"ui_theme": tuple(THEME_ORDER), "always_listen": (True, False), "local_mode": (True, False)}
PREFIX = re.compile(r"^(?:запусти|run|avvia) (?=\S)")
STOP_WORDS = set("стоп хватит остановись прекрати отмена отмени stop abort cancel ferma fermati basta smettila annulla".split())
# другие языки; первое слово фразы для ru, en и it проверяет ещё и STOP_RX
STOP_WORDS |= set("зупинись зупини скасуй скасувати відміна anuluj przestań halt stopp abbrechen aufhören arrête arrêter "
                            "annuler para parar detente cancela cancelar pare annuleer annuleren dur durdur iptal zastav zrušit zruš avbryt sluta "
                            "oprește anulează 停止 止めて やめて キャンセル 멈춰 중지 취소 停下 取消 रुको रुकें रद्द".split())


def key(phrase):
    """Фраза без регистра, знаков и слова «запусти»: по ней сценарии сравниваются."""
    s = re.sub(r"[’'`ʼ‘]", "", unicodedata.normalize("NFKC", str(phrase)).casefold().replace("ё", "е"))
    s = "".join(c if unicodedata.category(c)[0] in "LNM" else " " for c in s)      # M: огласовки хинди — часть слова
    return PREFIX.sub("", " ".join(s.split()), count=1)


def reserved(phrase):
    k = key(phrase)
    return bool(k in STOP_WORDS or k in ("запусти", "avvia") or STOP_RX.match(k) or CANCEL_RX.search(k) or AUTO_RX.match(k))


def line(v, limit):
    """Одна строка без управляющих символов; None, если это не текст, пусто или слишком длинно."""
    if not isinstance(v, str):
        return None
    v = " ".join(v.split())
    return v if 0 < len(v) <= limit and all(unicodedata.category(c) not in ("Cc", "Cs") for c in v) else None


def site(v):
    v = line(v, 2000)
    if not v or re.search(r"[\s\"<>\\]", v):
        return None
    v = v if "://" in v else "https://" + v
    try:
        u = urlsplit(v)
        _ = u.port                      # «javascript:…» превращается в неверный порт
    except ValueError:
        return None
    host = u.hostname or ""
    return v if u.scheme.lower() in ("http", "https") and (host == "localhost" or re.fullmatch(r"[^.\s]+(\.[^.\s]+)+", host)) else None


def whole(v, lo, hi):
    return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi else None


class Feature(Base):
    id = "routines"
    TOOLS = {
        "run_routine": '{"type":"run_routine","name":"good night"}             start a routine the user has made, by its exact name; only when the user asks for it',
        "list_routines": '{"type":"list_routines"}                              names and steps of the user\'s routines (only the user can create or change them)',
    }
    AUTO_TOOLS = ()                     # в режиме «Сделаю сам» сценарии недоступны
    STR = {
        "short": {"ru": "Фраза слишком короткая: нужно хотя бы четыре буквы.", "en": "The phrase is too short: it needs at least four letters.", "it": "La frase è troppo corta: servono almeno quattro lettere."},
        "long": {"ru": "Фраза слишком длинная: хватит 60 знаков.", "en": "The phrase is too long: keep it within 60 characters.", "it": "La frase è troppo lunga: bastano 60 caratteri."},
        "taken": {"ru": "Эта фраза занята: так помощника останавливают или передают ему управление. Возьмите другую.", "en": "This phrase is taken: it stops the assistant or hands over control. Choose another one.", "it": "Questa frase è riservata: serve a fermare l’assistente o a dargli il controllo. Scegline un’altra."},
        "dup": {"ru": "Сценарий с такой фразой уже есть.", "en": "There is already a routine with this phrase.", "it": "Esiste già una routine con questa frase."},
        "many": {"ru": "Больше сценариев не поместится. Удалите лишний.", "en": "There is no room for more routines. Delete one first.", "it": "Non c’è posto per altre routine. Eliminane una."},
        "nosteps": {"ru": "Добавьте хотя бы один шаг.", "en": "Add at least one step.", "it": "Aggiungi almeno un passaggio."},
        "toomany": {"ru": "В сценарии может быть не больше пяти шагов.", "en": "A routine can have five steps at most.", "it": "Una routine può avere al massimo cinque passaggi."},
        "bad_site": {"ru": "Шаг {n}: нужен адрес сайта, например youtube.com.", "en": "Step {n}: enter a site address, such as youtube.com.", "it": "Passaggio {n}: serve l’indirizzo di un sito, per esempio youtube.com."},
        "bad_app": {"ru": "Шаг {n}: укажите программу, например notepad.", "en": "Step {n}: enter a program, such as notepad.", "it": "Passaggio {n}: indica un programma, per esempio notepad."},
        "bad_say": {"ru": "Шаг {n}: напишите, что сказать, не длиннее 300 знаков.", "en": "Step {n}: write what to say, up to 300 characters.", "it": "Passaggio {n}: scrivi che cosa dire, fino a 300 caratteri."},
        "bad_command": {"ru": "Шаг {n}: напишите команду PowerShell одной строкой.", "en": "Step {n}: write a PowerShell command on one line.", "it": "Passaggio {n}: scrivi un comando PowerShell su una riga."},
        "bad_block": {"ru": "Шаг {n}: такая команда опасна, {name} её не выполнит.", "en": "Step {n}: this command is dangerous, {name} will not run it.", "it": "Passaggio {n}: questo comando è pericoloso, {name} non lo eseguirà."},
        "bad_step": {"ru": "Шаг {n} заполнен неверно.", "en": "Step {n} is not filled in correctly.", "it": "Il passaggio {n} non è compilato correttamente."},
        "gone": {"ru": "Такого сценария нет.", "en": "There is no such routine.", "it": "Questa routine non esiste."},
        "busy": {"ru": "Сценарий уже выполняется. Сначала остановите его.", "en": "A routine is already running. Stop it first.", "it": "Una routine è già in corso. Prima fermala."},
        "auto": {"ru": "Сейчас идёт режим «Сделаю сам». Сценарий можно запустить после него.", "en": "“Do it myself” is working now. You can run the routine after it finishes.", "it": "È in corso «Faccio da solo». Potrai avviare la routine quando avrà finito."},
        "done": {"ru": "Готово: {x}.", "en": "Done: {x}.", "it": "Fatto: {x}."},
        "failed": {"ru": "Сценарий остановлен на шаге {n}: {why}.", "en": "The routine stopped at step {n}: {why}.", "it": "La routine si è fermata al passaggio {n}: {why}."},
        "stopped": {"ru": "Сценарий остановлен.", "en": "The routine was stopped.", "it": "La routine è stata fermata."},
        "w_denied": {"ru": "вы не разрешили", "en": "you did not allow it", "it": "non hai dato il permesso"},
        "w_missing": {"ru": "программа не найдена", "en": "the program was not found", "it": "programma non trovato"},
        "w_blocked": {"ru": "команда опасна", "en": "the command is dangerous", "it": "il comando è pericoloso"},
        "w_slow": {"ru": "команда не завершилась вовремя", "en": "the command did not finish in time", "it": "il comando non è terminato in tempo"},
        "w_auto": {"ru": "начался режим «Сделаю сам»", "en": "“Do it myself” has started", "it": "è iniziato «Faccio da solo»"},
        "w_other": {"ru": "не получилось", "en": "it did not work", "it": "non ha funzionato"},
        "started": {"ru": "сценарий «{x}» запущен, шагов: {n}. Ход и ошибки пользователь видит сам", "en": "routine “{x}” has started, steps: {n}. The user sees its progress and any errors", "it": "routine «{x}» avviata, passaggi: {n}. L’utente vede da sé l’avanzamento e gli errori"},
        "unknown": {"ru": "такого сценария нет. Есть: {x}", "en": "there is no such routine. Available: {x}", "it": "questa routine non esiste. Disponibili: {x}"},
        "none": {"ru": "сценариев пока нет, пользователь создаёт их на странице «Инструменты»", "en": "there are no routines yet; the user creates them on the Tools page", "it": "non ci sono ancora routine; l’utente le crea nella pagina Strumenti"},
        "l_site": {"ru": "Открыть {x}", "en": "Open {x}", "it": "Aprire {x}"},
        "l_app": {"ru": "Запустить {x}", "en": "Start {x}", "it": "Avviare {x}"},
        "l_volume": {"ru": "Громкость {x} %", "en": "Volume {x}%", "it": "Volume {x} %"},
        "l_media": {"ru": "Управление музыкой", "en": "Music control", "it": "Controllo della musica"},
        "l_say": {"ru": "Сказать: {x}", "en": "Say: {x}", "it": "Dire: {x}"},
        "l_wait": {"ru": "Подождать {x}", "en": "Wait {x}", "it": "Attendere {x}"},
        "l_ui_theme": {"ru": "Сменить стиль", "en": "Change the style", "it": "Cambiare stile"},
        "l_always_listen": {"ru": "Настройка «Слушать всегда»", "en": "The “Always listen” setting", "it": "Impostazione «Ascolta sempre»"},
        "l_local_mode": {"ru": "Настройка локального режима", "en": "The local mode setting", "it": "Impostazione della modalità locale"},
        "l_command": {"ru": "Команда: {x}", "en": "Command: {x}", "it": "Comando: {x}"},
        "u_min": {"ru": "{n} мин", "en": "{n} min", "it": "{n} min"},
        "u_s": {"ru": "{n} с", "en": "{n} s", "it": "{n} s"},
    }

    def __init__(self, core):
        super().__init__(core)
        # Списки и ход не меняются на месте, а заменяются целиком: снимок для страницы читает их без блокировки
        self.items, self.now, self.halt, self.worker = [], None, threading.Event(), None
        data = self.load([])
        for x in data if isinstance(data, list) else []:
            try:
                phrase, steps = self.check(x["phrase"], x["steps"], self.items)
                self.items = self.items + [dict(id=os.urandom(4).hex(), phrase=phrase, steps=steps)]
            except (Refused, KeyError, TypeError) as e:
                print("routines: пропущена запись:", type(e).__name__, file=sys.stderr)

    # ---------- проверка ----------
    def check(self, phrase, steps, others):
        phrase = " ".join(str(phrase).split()) if isinstance(phrase, str) else ""
        k = key(phrase)
        if sum(c.isalpha() for c in k) < 4:
            # «стоп» короче четырёх букв на части языков, но причина отказа важнее длины
            raise Refused(self.tr("taken" if k and reserved(phrase) else "short"))
        if len(phrase) > 60:
            raise Refused(self.tr("long"))
        if reserved(phrase):
            raise Refused(self.tr("taken"))
        if any(key(x["phrase"]) == k for x in others):
            raise Refused(self.tr("dup"))
        if not isinstance(steps, list) or not steps:
            raise Refused(self.tr("nosteps"))
        if len(steps) > MAX_STEPS:
            raise Refused(self.tr("toomany"))
        return phrase, [self.clean(s, n) for n, s in enumerate(steps, 1)]

    def clean(self, s, n):
        """Шаг только с известными полями: лишнее со страницы не сохраняется."""
        s = s if isinstance(s, dict) else {}
        kind, field, v = s.get("kind"), "", None
        if kind == "site":
            field, v = "url", site(s.get("url"))
        elif kind == "app":
            field, v = "name", line(s.get("name"), 260)
            v = v.strip('" ') if v else None
            v = v if v and not re.search(r'["<>|*?]', v) else None
        elif kind == "volume":
            field, v = "percent", whole(s.get("percent"), 0, 100)
        elif kind == "media":
            field, v = "action", s.get("action") if s.get("action") in MEDIA else None
        elif kind == "say":
            field, v = "text", line(s.get("text"), 300)
        elif kind == "wait":
            field, v = "seconds", whole(s.get("seconds"), 1, MAX_WAIT)
        elif kind == "command":
            field, v = "command", s.get("command")
            # пробелы внутри команды значимы, поэтому строку не сжимаем
            v = v.strip() if isinstance(v, str) else ""
            v = v if 0 < len(v) <= 1000 and not any(unicodedata.category(c) == "Cc" for c in v) else None
            if v and blocked_reason(v):
                raise Refused(self.tr("bad_block", n=n))
        elif kind == "setting":
            path, v = s.get("path"), s.get("value")
            allowed = SETTING.get(path, ()) if isinstance(path, str) else ()
            if any(type(v) is type(a) and v == a for a in allowed):
                return dict(kind=kind, path=path, value=v)
            v = None
        if v is None:
            raise Refused(self.tr(f"bad_{kind}" if kind in ("site", "app", "say", "command") else "bad_step", n=n))
        return {"kind": kind, field: v}

    # ---------- страница ----------
    def snapshot(self):
        return dict(items=self.items, run=self.now, max=MAX_STEPS)

    def active(self):
        return bool(self.now and self.now["status"] == "run")

    def item(self, id):
        x = next((x for x in self.items if x["id"] == id), None)
        if not x:
            raise Refused(self.tr("gone"))
        return x

    def _free(self, id):
        if self.active() and self.now["id"] == id:
            raise Refused(self.tr("busy"))

    def do_save(self, id="", phrase="", steps=None):
        with self.lock:
            old = self.item(id) if id else None
            if old:
                self._free(id)
            elif len(self.items) >= MAX_ITEMS:
                raise Refused(self.tr("many"))
            phrase, steps = self.check(phrase, steps, [x for x in self.items if x is not old])
            new = dict(id=id or os.urandom(4).hex(), phrase=phrase, steps=steps)
            items = [new if x is old else x for x in self.items] if old else self.items + [new]
            self.save(items)                # сначала диск: при ошибке записи список на странице не изменится
            self.items = items
            if self.now and not self.active():
                self.now = None
        self.push()
        return dict(id=new["id"])

    def do_delete(self, id=""):
        with self.lock:
            x = self.item(id)
            self._free(id)
            items = [y for y in self.items if y is not x]
            self.save(items)
            self.items = items
            if self.now and self.now["id"] == id:
                self.now = None
        self.push()

    def do_run(self, id=""):
        self.launch(self.item(id), chat=False)

    def do_stop(self):
        """Остановить сценарий: Esc и кнопка на странице, общий «Стоп» программы, слово «стоп»."""
        with self.lock:
            if not self.active():
                return
            self.halt.set()
            self.now = dict(self.now, stopping=True)
        self.push()
        # шаг может ждать ответа «Разрешить?»: остановка означает «нет»
        for cid in list(self.core.confirms):
            self.core.do_confirm(cid, False)

    def stop(self):
        self.halt.set()

    def halted(self):
        """Для Toolbox: действие, которое идёт сейчас в потоке сценария, пора прервать. Чужих действий не касается."""
        return threading.current_thread() is self.worker and self.halt.is_set()

    # ---------- фраза и модель ----------
    def match(self, text):
        if len(text) > 120:
            return False
        k = key(text)
        if self.active() and k in STOP_WORDS:
            self.do_stop()
            return True
        x = next((x for x in self.items if key(x["phrase"]) == k), None) if k else None
        if not x:
            return False
        try:
            self.launch(x, chat=True)
        except Refused as e:
            self.say(str(e))
        return True

    def tool_run_routine(self, a):
        k = key(a.get("name", ""))
        x = next((x for x in self.items if key(x["phrase"]) == k), None)
        if not x:
            return self.fail(self.tr("unknown", x="; ".join(y["phrase"] for y in self.items)) if self.items else self.tr("none"))
        try:
            self.launch(x, chat=True)
        except Refused as e:
            return self.fail(e)
        return self.ok(self.tr("started", x=x["phrase"], n=len(x["steps"])))

    def tool_list_routines(self, a):
        return self.ok("\n".join(f"{x['phrase']}: " + "; ".join(self.label(s) for s in x["steps"]) for x in self.items) or self.tr("none"))

    # ---------- выполнение ----------
    def label(self, s):
        kind = s["kind"]
        if kind == "setting":
            return self.tr("l_" + s["path"])
        if kind == "media":
            return self.tr("l_media")
        x = next(v for f, v in s.items() if f != "kind")
        if kind == "wait":
            x = " ".join(self.tr(u, n=n) for u, n in (("u_min", x // 60), ("u_s", x % 60)) if n)
        elif kind == "site":
            x = re.sub(r"^https?://(www\.)?|/$", "", x)
        x = str(x)
        return self.tr("l_" + kind, x=x if len(x) <= 80 else x[:79] + "…")

    def taken(self):
        a = self.core.assistant
        return a.auto_running or a.tools.auto_mode      # в этом режиме вопросы о командах отключены

    def show(self, **kw):
        with self.lock:
            self.now = now = dict(self.now, **kw)
        self.push()                         # вне блокировки: core.send берёт свою, а снимок страницы — обратным порядком
        return now

    def launch(self, x, chat):
        with self.lock:
            if self.active():
                raise Refused(self.tr("busy"))
            if self.taken():
                raise Refused(self.tr("auto"))
            self.halt = halt = threading.Event()
            self.now = dict(id=x["id"], status="run", step=0, total=len(x["steps"]), why="", detail="", stopping=False)
            self.worker = threading.Thread(target=self._run, args=(x, halt, chat), daemon=True)
        self.push()
        self.worker.start()

    def _run(self, x, halt, chat):
        status, why, detail, n = "done", "", "", 0
        for n, s in enumerate(x["steps"]):
            if halt.is_set():
                status = "stop"
                break
            self.show(step=n)
            note = self.core.add("note", f"{n + 1}. {self.label(s)}", state="run") if chat else None
            try:
                why, detail = self.perform(s, halt)
            except Stopped:                 # остановили всю программу, а не только сценарий
                why = "stop"
            except Refused as e:
                why, detail = "other", str(e)
            except Exception as e:
                print("routines:", type(e).__name__, self.core.safe(e), file=sys.stderr)
                why, detail = "other", self.core.safe(e)
            if halt.is_set() or why == "stop":
                status = "stop"
            elif why:
                status = "fail"
            if note:
                self._mark(note, "ok" if status == "done" else "fail", self.reason(why, detail) if status == "fail" else "")
            if status != "done":
                break
        end = self.show(status=status, step=n, why=why if status == "fail" else "", detail=detail if status == "fail" else "", stopping=False)
        self._tell(x, status, n, why, detail, chat)
        if status != "fail":                # ошибка остаётся на странице, пока её не прочитают
            t = threading.Timer(LINGER, self._forget, args=(end,))
            t.daemon = True
            t.start()

    def _forget(self, end):
        with self.lock:
            if self.now is not end:
                return
            self.now = None
        self.push()

    def reason(self, why, detail):
        return detail.rstrip(". ") if why == "other" and detail else self.tr("w_" + (why or "other"))

    def _mark(self, item, state, why):
        with self.core.lock:
            item["data"]["state"] = state
            if why:
                item["text"] += ": " + why
            self.core.send("chat_update", item=item)

    def _tell(self, x, status, n, why, detail, chat):
        if status == "stop":                # просили замолчать: итог только текстом
            if chat:
                self.core.add("note", self.tr("stopped"))
        elif status == "fail":
            text = self.tr("failed", n=n + 1, why=self.reason(why, detail))
            self.say(text) if chat else self.core.notice(text, warn=True)
        elif chat and all(s["kind"] != "say" for s in x["steps"]):      # иначе сценарий уже сказал своё
            self.say(self.tr("done", x=x["phrase"]))

    def perform(self, s, halt):
        """Один шаг. Возвращает (причина отказа или "", подробность)."""
        kind, core = s["kind"], self.core
        tools, speaker = core.assistant.tools, core.assistant.speaker
        if self.taken():
            return "auto", ""
        if kind == "wait":
            halt.wait(s["seconds"])
        elif kind == "say":
            self.say(s["text"])
            end = time.monotonic() + SAY_LIMIT
            while speaker.is_busy() and time.monotonic() < end and not halt.wait(.1):
                pass
            if halt.is_set():
                speaker.stop()
        elif kind == "setting":
            path, value = s["path"], s["value"]
            if (core.theme if path == "ui_theme" else core.value(path)) != value:
                core.do_set(path, value)
        else:
            action = {"site": dict(type="open_url", url=s.get("url")), "app": dict(type="launch_app", name=s.get("name")),
                      "volume": dict(type="set_volume", percent=s.get("percent")), "media": dict(type="media", action=s.get("action")),
                      "command": dict(type="run_command", command=s.get("command"))}[kind]
            # безопасные команды Toolbox выполняет молча; в сценарии спрашиваем и о них, но не дважды
            if kind == "command" and not tools._always() and is_safe_command(s["command"]) and not tools._ask_command(s["command"]):
                return "denied", ""
            if halt.is_set():
                return "", ""
            if self.taken():                # режим мог начаться, пока ждали ответа
                return "auto", ""
            res, _img = tools.run(action)
            if res == "отказ: остановлено":
                raise Stopped
            if core.failed(res):
                low = res.lower()
                why = next((w for p, w in (("пользователь отклонил", "denied"), ("программа не найдена", "missing"), ("отказ", "blocked"),
                                           ("команда не завершилась", "slow")) if low.startswith(p)), "other")
                return why, core.safe(re.sub(r"^ошибка: ", "", res)) if why == "other" else ""
        return "", ""
