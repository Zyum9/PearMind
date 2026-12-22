import sys, pathlib, tempfile, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import jarvis.providers as P
import jarvis.builder as B
class R:
    def __init__(self, text): self.text = text
    def json(self):
        return json.loads(self.text)
# сообщение об ошибке из JSON-ответа Ollama, а не сырой текст
assert P._error_text(R('{"error":{"message":"model requires more system memory"}}')) == "model requires more system memory"
assert P._error_text(R('{"error":"out of memory"}')) == "out of memory"
assert P._error_text(R("not json at all")) == "not json at all"
# пустая папка удаляется, папка с файлами остаётся
B.PROJECTS = pathlib.Path(tempfile.mkdtemp())
empty = B.Sandbox("empty"); B._drop_if_empty(empty); assert not empty.dir.exists()
full = B.Sandbox("full"); full.write("app.py", "x = 1\n"); B._drop_if_empty(full); assert full.dir.exists()
print("ERROR TEXT TESTS OK")
