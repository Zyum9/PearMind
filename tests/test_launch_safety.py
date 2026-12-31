"""launch_app не обходит вопрос «Разрешить?» и жёсткие запреты. Ничего по-настоящему не запускается."""
import os, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from jarvis import tools as TL

started, asked = [], []
TL.shutil = types.SimpleNamespace(which=lambda n: None)
TL.subprocess.Popen = lambda *a, **k: started.append(a)
os.startfile = lambda name, *a, **k: started.append((name, k.get("arguments", "")))
TL.log_action = lambda text: None


def launch(name, *args, auto=False, answer=False, confirm="risky"):
    """-> (ответ инструмента, спросили ли, запустили ли)."""
    box = TL.Toolbox(types.SimpleNamespace(data={"ui_lang": "ru", "confirm_commands": confirm}),
                     lambda q: asked.append(q) or answer)
    box.auto_mode = auto
    a, s = len(asked), len(started)
    r, _ = box.run({"type": "launch_app", "name": name, "args": list(args)})
    return r, len(asked) > a, len(started) > s


# 1. программы с аргументами, меняющими систему, без разрешения не запускаются
for name, args in (("shutdown", ["/s", "/t", "0"]), ("shutdown.exe", ["/r"]), ("taskkill", ["/f", "/im", "explorer.exe"]),
                   ("forfiles", ["/c", "cmd /c del @file"]), ("conhost", ["cmd", "/c", "whoami"]),
                   ("explorer", ["C:\\tmp\\evil.bat"]), ("chrome", ["--renderer-cmd-prefix=calc", "https://a.example"]),
                   ("C:\\tmp\\notepad.exe", ["a.txt"]), ("notepad", ["/p", "a.txt"]), ("notepad", ["\\\\host\\share\\a"]),
                   ("shutdown.exe.", ["/s"]), ("logoff", []), ("C:\\tmp\\evil.bat.", []), ("evil.pif", [])):
    r, q, ran = launch(name, *args)
    assert q and not ran and "отклонил" in r, (name, args, r)

# 2. жёсткие запреты действуют и без оболочки: вопроса нет, запуска нет даже при «да»
for name, args in (("format", ["D:", "/q", "/y"]), ("format.com", ["D:"]), ("C:\\Windows\\System32\\format.com", ["E:"]),
                   ("vssadmin", ["delete", "shadows"]), ("cipher.exe", ["/w:C"]),
                   ("notepad", ["C:\\Users\\a\\AppData\\Roaming\\Jarvis\\config.json"])):
    r, q, ran = launch(name, *args, answer=True)
    assert not q and not ran and "отказ" in r, (name, args, r)

# 3. обычное открытие работает без вопросов
folder = tempfile.mkdtemp()
for name, args in (("notepad", []), ("calc", []), ("chrome", []), ("chrome", ["https://example.com/cookies"]),
                   ("firefox", ["https://youtube.com/watch?v=1&t=2"]), ("notepad", ["notes.txt"]),
                   ("explorer", [folder]), ("spotify", [])):
    r, q, ran = launch(name, *args)
    assert ran and not q, (name, args, r)

# 4. «спрашивать всегда» распространяется на запуск с аргументами
assert launch("notepad", "notes.txt", confirm="always")[1]

# 5. с разрешения пользователя запуск происходит
r, q, ran = launch("shutdown", "/a", answer=True)
assert q and ran, r

# 6. «Сделаю сам»: как и для команд, спрашиваем перед удалением; запреты и оболочки — как обычно
assert launch("winword", "report.docx", auto=True)[1:] == (False, True)
assert launch("winget", "uninstall", "x", auto=True)[1:] == (True, False)
assert launch("cmd", "/c", "whoami", auto=True)[1:] == (True, False)
assert launch("format", "D:", auto=True)[1:] == (False, False)

# 7. ipconfig: все формы сброса и освобождения адреса требуют вопроса
for c in ("ipconfig /release6", "ipconfig /renew6", "ipconfig -release", "ipconfig /setclassid6 a b", "ipconfig /flushdns"):
    assert not TL.is_safe_command(c), c
assert TL.is_safe_command("ipconfig") and TL.is_safe_command("ipconfig /all")
print("LAUNCH SAFETY TESTS OK")
