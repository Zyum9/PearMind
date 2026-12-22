import sys, io, base64, json, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from PIL import Image
import jarvis.automation as A
import jarvis.builder as B

# --- снимок-заглушка (одинаковый кадр = экран не меняется)
im = Image.new("RGB", (120, 80), (30, 40, 90))
buf = io.BytesIO(); im.save(buf, "PNG"); SHOT = base64.b64encode(buf.getvalue()).decode()

class Tools:
    auto_mode = False
    shot = (0, 0, 120, 80, 120, 80)
    def __init__(self): self.actions = []
    def run(self, action):
        if action.get("type") == "screenshot":
            return "ok", SHOT
        self.actions.append(action.get("type"))
        return "done", None

class Router:
    def __init__(self, replies): self.replies = list(replies)
    def chat(self, messages, image=None):
        return ({}, self.replies.pop(0) if self.replies else json.dumps({"give_up": True, "say": "конец"}))

class Cfg: data = {}

def make(replies):
    t = Tools()
    a = A.Automator(Cfg(), Router(replies), t, emit=lambda e: None)
    return a, t

# 1. окно не закрывается: серия попыток Alt+F4 -> остановка с понятной причиной, а не бесконечный цикл
close = json.dumps({"action": {"type": "press_key", "keys": "alt+f4"}})
a, t = make([close] * 20)
status, text = a.run("закрыть окно", 300)
assert status == "stuck" and "не закрывается" in text, (status, text)
assert len(t.actions) <= 5, t.actions
# 2. клики по крестику тоже считаются попытками закрытия
click = json.dumps({"action": {"type": "click", "x": 10, "y": 10}})
a, t = make([click] * 20)
status, text = a.run("закрыть", 300)
assert status == "stuck" and "не закрывается" in text, (status, text)
# 3. обычные действия не считаются закрытием
assert not A._is_close({"type": "type_text", "text": "hi"}) and A._is_close({"type": "press_key", "keys": "Alt+F4"})
# 4. лимит времени автоматического режима — до часа
assert A.Automator.run.__code__ is not None
import inspect
src = inspect.getsource(A.Automator.run)
assert "min(3600" in src and "step >= 200" in src

# --- сборщик: лимит времени на каждом шаге
class Dead:
    def chat(self, *a, **k): raise SystemExit("модель не должна вызываться после лимита")
ticks = iter([0, 4000, 4000, 4000])
r = B.build("игра змейка", Dead(), max_seconds=3600, clock=lambda: next(ticks))
assert not r["ok"] and "лимит времени" in r["error"], r
# --- сборщик: инструкции для игр присутствуют (tkinter/консоль, без окон в тестах)
assert "tkinter" in B.SYSTEM and "console text games" in B.SYSTEM and "Never open a window in tests" in B.SYSTEM
assert B.MAX_SECONDS == 3600 and B.MAX_STEPS >= 14
print("AUTO MODES TESTS OK")
