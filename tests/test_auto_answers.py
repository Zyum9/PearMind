import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from jarvis.assistant import Assistant, parse_duration


class Automator:
    def __init__(self):
        self.stopped = 0

    def stop(self):
        self.stopped += 1


class Cfg:
    def __init__(self):
        self.data = {"ui_lang": "ru", "allow_auto": True}


def make():
    """Assistant без микрофона, голоса и сети: только диалог «Сделаю сам»."""
    a = Assistant.__new__(Assistant)
    a.cfg, a.auto_running, a.auto_state = Cfg(), False, None
    a.automator = Automator()
    a.started, a.said = [], []
    a._say = a.said.append
    a.start_auto = lambda task, secs: a.started.append((task, secs))
    return a


# 1. отказ на вопрос о времени не запускает управление мышью
for answer in ("стоп", "Стоп!", "стоп, стоп", "стоп машина", "хватит", "нет", "нет, не надо", "отмена",
               "stop", "stop it", "no", "no, stop", "ferma", "basta", "annulla"):
    a = make()
    assert a._handle_auto("сделай сам открой блокнот") and a.auto_state[0] == "time"
    assert a._handle_auto(answer), answer
    assert not a.started and a.auto_state is None, (answer, a.started)

# 2. отказ на вопрос «что сделать?», а настоящая задача со словом stop не теряется
a = make()
a._handle_auto("сделай сам")
a._handle_auto("стоп")
assert a.auto_state is None and not a.started
a = make()
a._handle_auto("do it yourself")
a._handle_auto("stop the music")
assert a.auto_state[:2] == ("time", "stop the music"), a.auto_state

# 3. названное время по-прежнему запускает задачу, непонятный ответ берёт 60 с
for answer, secs in (("две минуты", 120), ("stop after two minutes", 120), ("нет, 5 минут", 300), ("не знаю", 60)):
    a = make()
    a._handle_auto("сделай сам открой блокнот")
    a._handle_auto(answer)
    assert a.started == [("открой блокнот", secs)], (answer, a.started)

# 4. кнопка «Стоп» снимает вопрос: следующее сообщение не запускает задачу
a = make()
a._handle_auto("сделай сам открой блокнот")
a.stop_auto()
assert a.auto_state is None and a.automator.stopped == 1
assert not a._handle_auto("который час") and not a.started

# 5. запуск с вкладки тоже снимает вопрос
a = make()
del a.start_auto
a.cfg.data["allow_auto"] = True
a._handle_auto("сделай сам открой блокнот")
a._auto_thread = lambda task, secs: None
a.start_auto("другая задача", 30)
assert a.auto_state is None and a.auto_running

# 6. разбор времени
CASES = {
    "две минуты": 120, "30 секунд": 30, "1.5 мин": 90, "1,5 минуты": 90, "полминуты": 30, "полторы минуты": 90,
    "полчаса": 1800, "полтора часа": 3600, "четверть часа": 900, "три четверти часа": 2700, "пару минут": 120,
    "две с половиной минуты": 150, "1 минута 30 секунд": 90, "минута тридцать секунд": 90,
    "две минуты тридцать": 150, "тридцать пять секунд": 35, "минуту или две": 60, "5 минут, максимум 10 минут": 300,
    "двадцать минут": 1200, "на час": 3600, "три часа": 3600, "минутку": 60, "10": 600, "90": 90, "2 с": 10,
    "a quarter of an hour": 900, "half an hour": 1800, "an hour": 3600, "a minute": 60, "a minute and a half": 90,
    "two and a half minutes": 150, "a couple of minutes": 120, "90 seconds": 90, "5 sec": 10,
    "un quarto d'ora": 900, "mezz'ora": 1800, "un'ora": 3600, "un minuto e mezzo": 90, "due minuti e mezzo": 150,
    "due minuti e trenta secondi": 150, "ora non so": None,
    "2-3 минуты": 120, "2 или 3 минуты": 120, "две-три минуты": 120, "one or two minutes": 60, "due o tre minuti": 120,
    "час двадцать": 3600, "2 минуты - 30 секунд": 150, "не знаю": None, "привет": None,
}
for said, want in CASES.items():
    assert parse_duration(said) == want, (said, parse_duration(said), want)

print("AUTO ANSWERS TESTS OK")
