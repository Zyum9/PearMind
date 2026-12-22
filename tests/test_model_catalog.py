import sys, re, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import jarvis.local as L

# 1. каждая модель каталога имеет требования и описание на трёх языках
for name, role, size, notes in L.CATALOG:
    assert name in L.REQUIREMENTS, f"нет требований: {name}"
    assert set(notes) >= {"ru", "en", "it"} and all(notes[k].strip() for k in ("ru", "en", "it")), name
    assert role in ("chat", "vision", "both") and size > 0, name
    assert re.fullmatch(r"[a-z0-9.\-]+(:[a-z0-9.\-]+)?", name), f"странное имя: {name}"
# 2. уровни идут от слабых к сильным: минимальная видеопамять не убывает вместе с размером
ordered = sorted([c for c in L.CATALOG if L.REQUIREMENTS[c[0]][0] != "huge"], key=lambda c: c[2])  # 70B частично в RAM, для неё порядок иной
vram = [L.REQUIREMENTS[c[0]][1] for c in ordered]
assert all(vram[i] <= vram[i + 1] + 4 for i in range(len(vram) - 1)), list(zip([c[0] for c in ordered], vram))
# 3. выбор: рекомендуемая первой, дальше по возрастанию размера
o = L.options(16303, "chat")
assert o[0]["rec"] and o[0]["name"] == "gemma3:12b", o[0]
rest = [x["gb"] for x in o[1:]]
assert rest == sorted(rest), rest
# 4. влезает ли в видеопамять: 16 ГБ — 27B нет, 12B да; 24 ГБ — 27B да; 8 ГБ — только малые
names16 = {x["name"]: x for x in L.options(16303, "chat", limit=50)}
assert {x["name"]: x for x in L.options(16303, "chat", limit=50)}["gemma3:27b"]["fits"] is False
assert {x["name"]: x for x in L.options(24576, "chat", limit=50)}["gemma3:27b"]["fits"] is True
small = {x["name"]: x["fits"] for x in L.options(8192, "chat", limit=50)}
assert small["llama3.1:8b"] is True and small["qwen3:14b"] is False
# 5. строка требований на трёх языках
assert "видеопамять от 10 ГБ" in L.requirements_text("gemma3:12b", "ru")
assert "GPU 10+ GB" in L.requirements_text("gemma3:12b", "en") and "GPU 10+ GB" in L.requirements_text("gemma3:12b", "it")
assert L.requirements_text("нет-такой") == ""
# 6. роль: экран получает только vision-модели или «both»
for x in L.options(16303, "vision", limit=50):
    assert x["name"] in {c[0] for c in L.CATALOG if c[1] in ("vision", "both")}
# 7. установленные вручную модели не теряются
ex = L.options(16303, "chat", have=["mymodel:latest"], limit=50)
assert any(x["name"] == "mymodel" and x["have"] for x in ex)
print("MODEL CATALOG TESTS OK")
