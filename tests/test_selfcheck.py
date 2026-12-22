import sys, json, tempfile, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import jarvis.selfcheck as S

tmp = pathlib.Path(tempfile.mkdtemp())
# 1. склонение «агент/агента/агентов»
assert S._plural_agents(1) == "1 агент работает" and S._plural_agents(2) == "2 агента работают"
assert S._plural_agents(5) == "5 агентов работают" and S._plural_agents(11) == "11 агентов работают"
assert S._plural_agents(21) == "21 агент работает" and S._plural_agents(14) == "14 агентов работают"
# 2. конфиг: нет файла — ок; битый JSON — ошибка
assert S.check_config(tmp / "none.json")[0] is True
bad = tmp / "config.json"; bad.write_text("{не json", encoding="utf-8")
assert S.check_config(bad)[0] is False
# 3. исправление: только повреждённый конфиг, с сохранением копии
actions = S.fix_automatically(bad)
assert actions and bad.read_text(encoding="utf-8") == "{}" and (tmp / "config.broken.json").exists()
assert S.fix_automatically(bad) == []                 # второй раз ничего не делает
# 4. синтаксис: ошибка в коде находится с номером строки, исправление кода не делается
pkg = tmp / "pkg"; pkg.mkdir()
(pkg / "ok.py").write_text("x = 1\n", encoding="utf-8")
(pkg / "broken.py").write_text("def f(:\n    pass\n", encoding="utf-8")
errs = S.check_syntax(pkg)
assert len(errs) == 1 and errs[0][0] == "broken.py" and errs[0][1].startswith("строка 1"), errs
# 5. пять агентов: с ключами и без
cfg_with = {"keys": [{"provider": "groq", "key": "gsk_x", "enabled": True}]}
rep = S.run(cfg_with, tmp / "config.json", pkg=pkg)
assert len(rep["agents"]) == 5 and rep["ok_count"] >= 2
names = [a[0] for a in rep["agents"]]
assert names == ["Конфиг", "Ключи ИИ", "Голос", "Экран", "Целостность"], names
assert rep["agents"][1][1] is True
rep2 = S.run({"keys": []}, tmp / "config.json", pkg=pkg)
assert rep2["agents"][1][1] is False
# 6. текст сводки: первая строка — сколько агентов работают
assert S.summary_text(rep).splitlines()[0].endswith("из 5")
# 7. автоисправление не предлагается для ошибок кода
assert S.can_fix_automatically({"config_ok": False}) is True and S.can_fix_automatically({"config_ok": True}) is False
print("SELFCHECK TESTS OK")
