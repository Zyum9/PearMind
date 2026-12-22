"""Проверяет исправленные ошибки, чтобы они не вернулись."""
import json, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from jarvis import assistant as A, automation as AU, builder as B, providers as P, router as RT, selfcheck as SC, tools as TL

# 1. время «Сделаю сам»: до часа, а не до 10 минут
for text, sec in (("час", 3600), ("полчаса", 1800), ("20 минут", 1200), ("два часа", 3600), ("30 секунд", 30), ("две минуты", 120),
                  ("half an hour", 1800), ("mezz'ora", 1800), ("un'ora", 3600), ("one hour", 3600), ("полторы минуты", 90)):
    assert A.parse_duration(text) == sec, (text, A.parse_duration(text))
assert A.parse_duration("не знаю") is None

# 2. скобки PowerShell и запуск оболочек больше не обходят вопрос «Разрешить?»
assert TL.is_safe_command("dir") and not TL.is_safe_command("dir (ri C:\\x)") and not TL.is_safe_command("dir @(rm x)")
asked = []
cfg = types.SimpleNamespace(data={"ui_lang": "ru"})
box = TL.Toolbox(cfg, lambda q: asked.append(q) or False)
r, _ = box.run({"type": "launch_app", "name": "powershell.exe", "args": ["-c", "Get-ChildItem"]})
assert asked and "отклонил" in r, r
r, _ = box.run({"type": "launch_app", "name": "powershell", "args": ["Remove-Item C:\\ -Recurse"]})
assert len(asked) == 1 and "отказ" in r, r
box.run({"type": "launch_app", "name": "C:\\tmp\\evil.bat"}); assert len(asked) == 2

# 3. четыре клика в разные места — обычная работа, а не «окно не закрывается»
acts = [json.dumps({"action": {"type": "click", "x": 100 * i, "y": 40 * i}}) for i in range(1, 8)] + ['{"done": true, "say": "ok"}']
class Tools:
    auto_mode, shot, n = False, (0, 0, 9, 9, 900, 600), 0
    def run(self, a):
        if a["type"] == "screenshot":
            import base64, io
            from PIL import Image
            self.n += 1; b = io.BytesIO(); Image.new("RGB", (90, 60), (self.n * 25 % 256, 0, 99)).save(b, "PNG")
            return "ok", base64.b64encode(b.getvalue()).decode()
        return "ok", None
class R:
    def chat(self, m, image=None): return {}, acts.pop(0)
AU.Automator._sleep = lambda self, s: None
assert AU.Automator(cfg, R(), Tools(), lambda e: None).run("x", 60) == ("done", "ok")

# 4. сборщик получает длинный ответ целиком, Ollama — явный размер контекста
sent = {}
class Resp:
    status_code = 200; headers = {}; text = ""
    def json(self): return {"message": {"content": "{}"}, "choices": [{"message": {"content": "{}"}}]}
def post(url, headers=None, json=None, timeout=None, **k): sent.update(url=url, p=json, t=timeout); return Resp()
P.requests = types.SimpleNamespace(post=post, get=None, RequestException=Exception)
data = {"keys": [{"provider": "ollama", "key": "ollama", "model": "gemma3:12b", "vision_model": "v"}], "local_mode": True}
rt = RT.Router(types.SimpleNamespace(data=data, save=lambda: None))
B._ask(rt, [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}])
assert sent["url"] == "http://127.0.0.1:11434/api/chat" and sent["p"]["options"]["num_predict"] == B.MAX_REPLY
assert sent["p"]["options"]["num_ctx"] > B.MAX_REPLY and sent["t"] >= 300 and sent["p"]["format"] == "json"
rt.chat([{"role": "user", "content": "u"}], image="QUJD"); assert sent["p"]["messages"][-1]["images"] == ["QUJD"] and sent["p"]["model"] == "v"
data["keys"][0].update(provider="mistral"); data["local_mode"] = False
B._ask(rt, [{"role": "user", "content": "u"}]); assert sent["p"]["max_tokens"] == B.MAX_REPLY
# «живые» переносы строк внутри JSON от локальных моделей
assert B.parse_action('{"action":"write","path":"a.py","content":"x=1\ny=2"}')["content"] == "x=1\ny=2"

# 5. самопроверка на языке интерфейса
rep = SC.run({"keys": []}, pathlib.Path(tempfile.mkdtemp()) / "c.json")
assert SC.summary_text(rep, "it").startswith(f"{rep['ok_count']} agenti su 5") and "Конфиг" not in SC.summary_text(rep, "en")
print("FIXES TESTS OK")
