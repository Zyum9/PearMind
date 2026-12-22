import sys, pathlib, tempfile, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import jarvis.builder as B
B.PROJECTS = pathlib.Path(tempfile.mkdtemp())
B.SMOKE_TIMEOUT = 3

def sb_with(app_src):
    sb = B.Sandbox("launch"); sb.write("app.py", app_src); return sb

# 1. программа, которая умеет режим проверки: запускается и корректно выходит
ok_app = "import os\nif os.environ.get('PEARMIND_SMOKE'):\n    print('PEARMIND_WINDOW_OK')\nelse:\n    print('main')\n"
ok, msg = B.smoke_run(sb_with(ok_app)); assert ok, msg
# 1б. программа без окна (заглушка, возвращает строку) не засчитывается
ok, msg = B.smoke_run(sb_with("def start_game():\n    return 'Launching 3D game (placeholder).'\nif __name__ == '__main__':\n    print(start_game())\n"))
assert not ok and "не создала окно" in msg, msg
# 2. программа падает при запуске: трассировка возвращается модели
ok, msg = B.smoke_run(sb_with("raise RuntimeError('boom')\n")); assert not ok and "Traceback" in msg and "boom" in msg
# 3. программа зависла (mainloop без проверки): таймаут и понятная подсказка
ok, msg = B.smoke_run(sb_with("import time\ntime.sleep(60)\n")); assert not ok and "PEARMIND_SMOKE" in msg
# 4. нет app.py: понятная ошибка
ok, msg = B.smoke_run(B.Sandbox("noapp")); assert not ok and "app.py" in msg
# 5. лаунчер: run.bat с паузой, чтобы ошибка не исчезала
sb = B.Sandbox("bat"); B.write_launcher(sb)
bat = (sb.dir / "run.bat").read_bytes()
assert b"python app.py" in bat and b"pause" in bat and b"\r\n" in bat and all(c < 128 for c in bat)
# 6. готово только после тестов И запуска: без run_app «done» не принимается
class Scripted:
    def __init__(self, r): self.r = list(r)
    def chat(self, m, image=None, json_mode=True): return ({}, self.r.pop(0))
TEST = "import unittest\nfrom app import add\nclass T(unittest.TestCase):\n    def test(s): s.assertEqual(add(1, 2), 3)\n"
APP = "import os\nif os.environ.get('PEARMIND_SMOKE'):\n    print('PEARMIND_WINDOW_OK')\n    raise SystemExit(0)\ndef add(a, b):\n    return a + b\n"
steps = [json.dumps({"action": "write", "path": "app.py", "content": APP}),
         json.dumps({"action": "write", "path": "tests/test_app.py", "content": TEST}),
         json.dumps({"action": "run_tests"}),
         json.dumps({"action": "done", "summary": "рано"}),          # без run_app — не принимается
         json.dumps({"action": "run_app"}),
         json.dumps({"action": "done", "summary": "игра запущена"})]
r = B.build("тест запуска", Scripted(steps))
assert r["ok"] and r["summary"] == "игра запущена", r
assert (pathlib.Path(r["path"]) / "run.bat").exists()
# 7. после правки кода прошлый успешный запуск не засчитывается
steps2 = [json.dumps({"action": "write", "path": "app.py", "content": APP}),
          json.dumps({"action": "write", "path": "tests/test_app.py", "content": TEST}),
          json.dumps({"action": "run_tests"}), json.dumps({"action": "run_app"}),
          json.dumps({"action": "write", "path": "app.py", "content": APP + "\n# правка\n"}),
          json.dumps({"action": "run_tests"}),
          json.dumps({"action": "done", "summary": "без повторного запуска"}),
          json.dumps({"action": "give_up", "reason": "стоп"})]
r2 = B.build("тест правки", Scripted(steps2))
assert not r2["ok"], r2
# 8. клон чужой игры отклоняется до начала сборки, оригинальная игра проходит
class Never:
    def chat(self, *a, **k): raise SystemExit("модель не должна вызываться")
for bad in ("сделай GTA 5 в python", "клон Grand Theft Auto", "сделай как CS2 на tkinter", "игра как майнкрафт"):
    r = B.build(bad, Never()); assert not r["ok"] and "клон чужой" in r["error"], (bad, r)
assert B.refuse_reason("игра про гонки на космических кораблях") == ""
print("BUILDER LAUNCH TESTS OK")
