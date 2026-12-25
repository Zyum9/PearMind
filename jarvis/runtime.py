"""Обычный запуск или собранный .exe: где взять Python для отдельных скриптов и что записать в ярлык."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
NO_PYTHON = "нужен установленный Python 3.10 или новее: скачайте его с python.org и отметьте «Add python.exe to PATH»"


def python():
    """Интерпретатор для запуска скриптов. Внутри .exe его нет, поэтому ищем установленный. None — не нашли."""
    if not FROZEN:
        return sys.executable
    if os.name == "nt":                     # иначе чужой Python возьмёт библиотеки из папки .exe
        import ctypes
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    for name in ("python", "py", "python3"):
        exe = shutil.which(name)
        try:                                # заглушка из Microsoft Store находится в PATH, но Python не запускает
            if exe and subprocess.run([exe, "-c", "import sys; sys.exit(sys.version_info < (3, 10))"], capture_output=True,
                                      timeout=15, creationflags=NO_WINDOW).returncode == 0:
                return exe
        except (OSError, subprocess.SubprocessError):
            pass
    return None


def shortcut(root):
    """-> (программа, параметры, рабочая папка) для ярлыка автозапуска."""
    if FROZEN:
        return sys.executable, "", str(Path(sys.executable).parent)
    return str(Path(sys.executable).with_name("pythonw.exe")), "-m jarvis", str(root)
