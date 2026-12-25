"""python -m jarvis --check : диагностика окружения (Windows)."""
import shutil
import subprocess
import sys

from . import langs

STR = {
    "title": {"ru": "проверка", "en": "check", "it": "controllo"},
    "no": {"ru": "НЕТ ", "en": "NO  ", "it": "NO  "},
    "window": {"ru": "окно", "en": "window", "it": "finestra"},
    "own": {"ru": "своё (WebView2)", "en": "its own (WebView2)", "it": "propria (WebView2)"},
    "in_browser": {"ru": "в {name}", "en": "in {name}", "it": "in {name}"},
    "tab": {"ru": "вкладка браузера", "en": "a browser tab", "it": "una scheda del browser"},
    "mic": {"ru": "Микрофон по умолчанию:", "en": "Default microphone:", "it": "Microfono predefinito:"},
    "no_mic": {"ru": "Микрофон не найден (проверьте Параметры -> Конфиденциальность -> Микрофон):",
               "en": "No microphone found (check Settings -> Privacy -> Microphone):",
               "it": "Microfono non trovato (controlla Impostazioni -> Privacy -> Microfono):"},
    "voices": {"ru": "Офлайн-голоса Windows:", "en": "Offline Windows voices:", "it": "Voci offline di Windows:"},
    "none": {"ru": "не найдены", "en": "none found", "it": "nessuna"},
    "add_voice": {"ru": "Подсказка: офлайн-голоса для языка «{lang}» нет. Добавить: Параметры -> Время и язык -> Речь -> Добавить голоса. "
                        "Основной голос (Edge) этого не требует.",
                  "en": "Tip: there is no offline voice for {lang}. To add one: Settings -> Time & language -> Speech -> Add voices. "
                        "The main voice (Edge) does not need it.",
                  "it": "Suggerimento: manca una voce offline per {lang}. Per aggiungerla: Impostazioni -> Data/ora e lingua -> "
                        "Riconoscimento vocale -> Aggiungi voci. La voce principale (Edge) non ne ha bisogno."},
    "voices_failed": {"ru": "Не удалось получить список голосов:", "en": "Could not get the list of voices:",
                      "it": "Impossibile ottenere l'elenco delle voci:"},
}


def run():
    try:
        from .config import Config
        data = Config().data
    except Exception:               # проверка нужна как раз тогда, когда что-то сломано
        data = {}
    ui = data.get("ui_lang", "ru")

    def tr(key, **kw):
        text = langs.pick("check." + key, STR[key], ui)
        return text.format(**kw) if kw else text
    print(f"== PearMind (made by PearStudio): {tr('title')} ==")
    print("Python:", sys.version.split()[0])
    for mod in ("requests", "numpy", "sounddevice", "edge_tts", "mss", "PIL", "tkinter"):
        try:
            __import__(mod)
            print(f"OK   python: {mod}")
        except Exception as e:
            print(f"{tr('no')} python: {mod} ({e.__class__.__name__})")
    from . import webui, winshell
    try:
        __import__("webview")
        own = winshell.webview2_present()
    except Exception:
        own = False
    found = webui.browsers()
    print(f"OK   {tr('window')}: " + (tr("own") if own else tr("in_browser", name=found[0].stem) if found else tr("tab")))
    print(("OK   " if shutil.which("powershell") else tr("no") + " ") + "powershell")
    try:
        import sounddevice as sd
        print(tr("mic"), sd.query_devices(kind="input")["name"])
    except Exception as e:
        print(tr("no_mic"), e)
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer)."
             "GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name + ' (' + $_.VoiceInfo.Culture.Name + ')' }"],
            capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        voices = r.stdout.strip().splitlines()
        print(tr("voices"), ", ".join(voices) if voices else tr("none"))
        lang = data.get("reply_lang", "auto")
        lang = lang if lang in langs.LANGUAGES else ui
        if not any(f"({lang}-" in v.lower() for v in voices):
            print(tr("add_voice", lang=langs.LANGUAGES[lang]["name"]))
    except Exception as e:
        print(tr("voices_failed"), e)
