import sys
import traceback


def _redirect_output_if_needed():
    """Под pythonw (без консоли) пишем сообщения в файл jarvis.log."""
    if sys.stderr is None or sys.stdout is None:
        from .config import DATA_DIR
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        log = open(DATA_DIR / "jarvis.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or log
        sys.stderr = sys.stderr or log


def main():
    _redirect_output_if_needed()
    if "--test" in sys.argv:
        from pathlib import Path
        from .config import Config, CONFIG_PATH
        from . import integrity, selfcheck
        res = integrity.check(Path(__file__).resolve().parent)
        rep = selfcheck.run(Config().data, CONFIG_PATH)
        print(selfcheck.summary_text(rep))
        print("Целостность файлов:", res["state"], "-", res["message"])
        for k in ("changed", "missing", "extra"):
            for f in res[k]:
                print(f"  {k}: {f}")
        sys.exit(0 if res["state"] == "ok" and not rep["syntax"] else 1)
    if "--check" in sys.argv:
        from .check import run
        run()
        return
    if "--classic" not in sys.argv:
        want = next((k for k in ("webview", "app", "browser") if "--" + k in sys.argv), "")
        try:
            from .webui import main as window
            if window(want):
                return
        except Exception:                   # новое окно не запустилось: программа всё равно должна работать
            traceback.print_exc()
        print("открываю классический интерфейс", file=sys.stderr)
    try:
        from .gui import App
        App().mainloop()
    except Exception:
        traceback.print_exc()
        try:
            import tkinter
            from tkinter import messagebox
            from .config import DATA_DIR
            root = tkinter.Tk()
            root.withdraw()
            messagebox.showerror("PearMind", "Не удалось запустить PearMind.\nПодробности: " + str(DATA_DIR / "jarvis.log")
                                 + "\nИли запустите run_debug.bat, чтобы увидеть ошибку.")
        except Exception:
            pass


if __name__ == "__main__":
    main()
