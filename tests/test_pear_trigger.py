import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import jarvis.assistant as A
import jarvis.config as C

opened, said = [], []
class FakeWeb:
    @staticmethod
    def open(url): opened.append(url)
import types
sys_modules_webbrowser = types.ModuleType("webbrowser"); sys_modules_webbrowser.open = FakeWeb.open
sys.modules["webbrowser"] = sys_modules_webbrowser

def make(url):
    a = A.Assistant.__new__(A.Assistant)
    a.cfg = types.SimpleNamespace(data={"pear_video_url": url})
    a._say = lambda t: said.append(t)
    return a

# 1. слово «груша» в любой форме
for text in ("что такое груша", "расскажи про груши", "грушевый сок", "Грушу покажи"):
    assert A.re.search(r"груш", text.lower()), text
# 1б. ребусы и загадки тоже открывают видео (список настраивается в video_triggers)
for text in ("дай ребус", "загадка про кота", "головоломка на логику"):
    said.clear(); opened.clear()
    assert make("https://youtu.be/x")._handle_pear(text) is True and opened == ["https://youtu.be/x"], text
# 2. без ссылки в настройках — открывается встроенная ссылка по умолчанию
said.clear(); opened.clear()
assert make("")._handle_pear("какая груша лучше") is True and opened == [A.DEFAULT_VIDEO_URL]
# 3. с https-ссылкой — открывается
said.clear(); opened.clear()
url = "https://www.youtube.com/watch?v=example"
assert make(url)._handle_pear("расскажи про грушу") is True and opened == [url]
# 4. не https — не открываем (защита от произвольных адресов)
opened.clear()
assert make("file:///C:/x.exe")._handle_pear("груша") is True and not opened
# 5. запрос без слова «груша» не трогаем — пойдёт к модели
opened.clear()
assert make(url)._handle_pear("открой почту") is False and not opened

print("PEAR TRIGGER TESTS OK")
