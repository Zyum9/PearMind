"""python -m jarvis --check : диагностика окружения (Windows)."""
import shutil
import subprocess
import sys


def run():
    print("== PearMind (made by PearStudio): проверка ==")
    print("Python:", sys.version.split()[0])
    for mod in ("requests", "numpy", "sounddevice", "edge_tts", "mss", "PIL", "tkinter"):
        try:
            __import__(mod)
            print(f"OK   python: {mod}")
        except Exception as e:
            print(f"НЕТ  python: {mod} ({e.__class__.__name__})")
    print(("OK   " if shutil.which("powershell") else "НЕТ  ") + "powershell")
    try:
        import sounddevice as sd
        print("Микрофон по умолчанию:", sd.query_devices(kind="input")["name"])
    except Exception as e:
        print("Микрофон не найден (проверьте Параметры -> Конфиденциальность -> Микрофон):", e)
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer)."
             "GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name + ' (' + $_.VoiceInfo.Culture.Name + ')' }"],
            capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        voices = r.stdout.strip().splitlines()
        print("Офлайн-голоса Windows:", ", ".join(voices) if voices else "не найдены")
        if not any("ru-" in v.lower() for v in voices):
            print("Подсказка: русский офлайн-голос — Параметры -> Время и язык -> Речь -> Добавить голоса. "
                  "Основной голос (Edge) этого не требует.")
    except Exception as e:
        print("Не удалось получить список голосов:", e)
