import sys, pathlib, os, tempfile
os.environ["XDG_CONFIG_HOME"] = os.environ["APPDATA"] = tempfile.mkdtemp()
os.environ["XDG_DATA_HOME"] = os.environ["LOCALAPPDATA"] = tempfile.mkdtemp()
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from jarvis.timers import Timers, MAX_ACTIVE
from jarvis.tools import Toolbox
from jarvis.config import Config
from jarvis.i18n import T


class Fake:
    """Вместо threading.Timer: срабатывает только по команде теста."""
    made = []

    def __init__(self, seconds, fn):
        self.seconds, self.fn, self.cancelled, self.started = seconds, fn, False, False
        Fake.made.append(self)

    def start(self):
        self.started = True

    def cancel(self):
        self.cancelled = True


now = [1000.0]
fired = []
tm = Timers(fired.append, clock=lambda: now[0], factory=Fake)

# постановка, порядок по остатку времени, срабатывание
a = tm.add(300, "  чай  \n заварить ")
b = tm.add(60, "яйца")
assert [r[0] for r in tm.active()] == [b, a] and tm.active()[1][1] == "чай заварить"
assert Fake.made[0].started and Fake.made[0].daemon and Fake.made[0].seconds == 300
now[0] += 30
assert tm.active()[0][2] == 30
Fake.made[1].fn()
assert fired == ["яйца"] and [r[0] for r in tm.active()] == [a]

# отмена: таймер, который всё же «выстрелил» после отмены, молчит
assert tm.cancel(a) and not tm.cancel(a) and Fake.made[0].cancelled
Fake.made[0].fn()
assert fired == ["яйца"] and tm.active() == []

# пределы
for bad in (0, 5, 24 * 3600 + 1, float("nan"), float("inf"), -60):
    try:
        tm.add(bad, "x")
        raise AssertionError(bad)
    except ValueError as e:
        assert str(e) == "range"
for _ in range(MAX_ACTIVE):
    tm.add(60, "x")
try:
    tm.add(60, "x")
    raise AssertionError("limit")
except ValueError as e:
    assert str(e) == "limit"
assert tm.cancel_all() == MAX_ACTIVE and tm.active() == []

# действия модели
box = Toolbox(Config(), lambda q: False)
assert box.run({"type": "set_timer", "minutes": 1})[0] == "таймеры недоступны"
box.timers = tm
run = lambda **a: box.run(a)[0]
assert "поставлен" in run(type="set_timer", minutes=5, text="чай")
assert "поставлен" in run(type="set_timer", seconds=90, text="яйца")
assert [round(r[2]) for r in tm.active()] == [90, 300]
assert "числом" in run(type="set_timer", minutes="пять")
assert "от 6 секунд" in run(type="set_timer")
assert "от 6 секунд" in run(type="set_timer", minutes=2000)
assert "чай" in run(type="list_timers") and "яйца" in run(type="list_timers")
assert "не ясно" in run(type="cancel_timer") and len(tm.active()) == 2        # два таймера: не угадываем
assert "не ясно" in run(type="cancel_timer", text="суп") and len(tm.active()) == 2
assert "не ясно" in run(type="cancel_timer", id=999) and len(tm.active()) == 2
assert "не ясно" in run(type="cancel_timer", all="false") and len(tm.active()) == 2
assert "«чай» отменён" in run(type="cancel_timer", text="ЧАЙ")
assert "«яйца» отменён" in run(type="cancel_timer")                             # остался один
assert run(type="cancel_timer") == "активных таймеров нет"
run(type="set_timer", minutes=1)
tid = tm.active()[0][0]
assert "отменён" in run(type="cancel_timer", id=str(tid))
run(type="set_timer", minutes=1); run(type="set_timer", minutes=2)
assert run(type="cancel_timer", all=True) == "отменено таймеров: 2"

# модель знает о действиях; подписи есть на трёх языках
from jarvis.brain import ACTIONS_DOC
assert all(k in ACTIONS_DOC for k in ("set_timer", "list_timers", "cancel_timer"))
for lang in ("ru", "en", "it"):
    assert T[lang]["timer_cancel_all"] and T[lang]["timer_limit"]

# настоящий поток: Assistant отдаёт событие «timer» окну
from jarvis.assistant import Assistant
import jarvis.timers as TM, threading
got = threading.Event(); events = []
TM.MIN_SECONDS = 0.01
asst = Assistant(Config(), lambda ev: (events.append(ev), ev[0] == "timer" and got.set()), lambda q: False)
asst.tools.timers.add(0.05, "готово")
assert got.wait(3) and ("timer", "готово") in events and asst.tools.timers.active() == []
# напоминание во время записи по кнопке «Говорить» не должно попасть в микрофон
import jarvis.assistant as AS
said = []
asst.speaker.say, asst.speaker.stop = said.append, lambda: None
def fake_record(**kw):
    asst.announce("Таймер: чай")
    assert said == []                       # пока идёт запись — молчим
    return None
AS.record_utterance = fake_record
asst._listen_once()
assert said == ["Таймер: чай"] and ("assistant", "Таймер: чай") in events
asst.announce("ещё"); assert said[-1] == "ещё"

# сквозной путь: ответ модели с действием -> Brain -> Toolbox -> таймер
asst.brain.speak = lambda t: None
replies = ['{"say": "ставлю", "actions": [{"type": "set_timer", "minutes": 5, "text": "чай"}]}',
           '{"say": "готово", "actions": []}']
asst.router.chat = lambda msgs, image=None: ({"provider": "groq", "key": "test"}, replies.pop(0))
asst.brain.handle("поставь таймер на 5 минут, чай")
assert [r[1] for r in asst.tools.timers.active()] == ["чай"]
asst.tools.timers.cancel_all()
print("TIMERS OK")
