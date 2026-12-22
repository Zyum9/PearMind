import pathlib
import sys, tempfile, pathlib
ROOT = str(pathlib.Path(__file__).resolve().parents[1]); sys.path.insert(0, ROOT)
import jarvis.config as C
tmp = pathlib.Path(tempfile.mkdtemp()); C.DATA_DIR = tmp / "d"
import jarvis.builder as B
B.PROJECTS = tmp / "P"
sb = B.Sandbox("rules")

def scan(code):
    sb.write("app.py", code)
    return B.scan_code(sb)

# разрешено: чтение железа
ok_samples = {
 "температура CPU и загрузка (psutil)": "import psutil\nprint(psutil.cpu_percent(), psutil.sensors_temperatures())\n",
 "модель процессора (platform, cpuinfo)": "import platform\nimport cpuinfo\nprint(platform.processor(), cpuinfo.get_cpu_info()['brand_raw'])\n",
 "видеокарта через nvidia-smi со списком аргументов": "import subprocess\nout = subprocess.run(['nvidia-smi', '--query-gpu=name,temperature.gpu', '--format=csv'], capture_output=True, text=True)\n",
 "компоненты через wmic": "import subprocess\nsubprocess.run(['wmic', 'cpu', 'get', 'name'], capture_output=True)\n",
 "чтение реестра без записи": "import winreg\nk = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\\DESCRIPTION\\System\\CentralProcessor\\0')\nprint(winreg.QueryValueEx(k, 'ProcessorNameString'))\n",
 "обычная утилита": "def add(a, b):\n    return a + b\n",
}
for name, code in ok_samples.items():
    assert scan(code) == [], (name, scan(code))

# запрещено: вредоносное и опасное
bad_samples = {
 "os.system": ("import os\nos.system('calc')\n", "os.system"),
 "shell=True": ("import subprocess\nsubprocess.run('dir', shell=True)\n", "shell=True"),
 "subprocess с произвольной командой": ("import subprocess\nsubprocess.run(['cmd', '/c', 'del x'])\n", "разрешёнными"),
 "subprocess с переменной": ("import subprocess\nsubprocess.run(cmd)\n", "разрешёнными"),
 "запись в реестр": ("import winreg\nwinreg.SetValueEx(k, 'Run', 0, 1, 'x')\n", "реестр"),
 "автозапуск через Run": ("import winreg\nkey = r'Software\\Microsoft\\Windows\\CurrentVersion\\Run'\n", "автозапуск"),
 "сокеты": ("import socket\ns = socket.socket()\n", "сокет"),
 "отправка данных на сервер": ("import requests\nrequests.post('http://x', data={'a': 1})\n", "отправка"),
 "перехват клавиатуры": ("import pynput\nfrom pynput import keyboard\nkeyboard.Listener(on_press=print)\n", "клавиатур"),
 "управление мышью": ("import pyautogui\npyautogui.click(1, 1)\n", "клавиатур"),
 "WinAPI через ctypes": ("import ctypes\nctypes.windll.user32.MessageBoxW(0, 'x', 'y', 0)\n", "ctypes"),
 "удаление системной папки": ("import shutil\nshutil.rmtree('C:/Windows/System32')\n", "абсолютному"),
 "eval": ("x = eval(input())\n", "eval"),
 "FTP": ("import ftplib\nftplib.FTP('h')\n", "FTP"),
}
for name, (code, needle) in bad_samples.items():
    found = scan(code)
    assert found and any(needle in f for f in found), (name, found)

# отказ по описанию осталось как было
assert B.refuse_reason("скрипт для мониторинга температуры процессора") == ""
assert B.refuse_reason("программа-шпион") != ""
assert B.refuse_reason("кейлоггер для ноутбука") != ""
print("BUILDER RULES OK")
