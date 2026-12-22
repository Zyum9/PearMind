import sys, json, tempfile, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import jarvis.theme_assets as TA

# 1. папка по умолчанию существует и содержит логотип и манифест
assert TA.THEME_DIR.is_dir() and (TA.THEME_DIR / "theme.json").exists() and (TA.THEME_DIR / "logo.png").exists()
# 2. цвета: только известные ключи в формате #rrggbb, остальное отбрасывается
d = pathlib.Path(tempfile.mkdtemp())
(d / "theme.json").write_text(json.dumps({"colors": {"CY": "#ff8800", "BG": "red", "EVIL": "#000000", "TXT": 5}}), encoding="utf-8")
assert TA.color_overrides(d) == {"CY": "#ff8800"}
# 3. битый или отсутствующий манифест не ломает программу
(d / "theme.json").write_text("{не json", encoding="utf-8")
assert TA.color_overrides(d) == {} and TA.font_family(d) is None and TA.manifest(d) == {}
assert TA.color_overrides(pathlib.Path(tempfile.mkdtemp())) == {}
# 4. шрифт из манифеста
(d / "theme.json").write_text(json.dumps({"font": "  Segoe UI  "}), encoding="utf-8")
assert TA.font_family(d) == "Segoe UI"
# 5. картинки: по умолчанию имена из DEFAULT_IMAGES, из манифеста можно переименовать
(d / "theme.json").write_text(json.dumps({"images": {"logo": "my_logo.png"}}), encoding="utf-8")
(d / "my_logo.png").write_bytes(b"x")
assert TA.image_path("logo", d).name == "my_logo.png"
assert TA.image_path("button", d) is None                  # файла нет — None, а не ошибка
# 6. выход за папку темы запрещён
(d / "theme.json").write_text(json.dumps({"images": {"logo": "../../etc/passwd"}}), encoding="utf-8")
assert TA.image_path("logo", d) is None
# 7. неизвестная картинка и пустой ключ
assert TA.image_path("нет-такого", d) is None
print("THEME ASSETS TESTS OK")

# 8. шаблоны кнопок лежат в папке темы и читаются как PNG с прозрачностью
from PIL import Image as _Img
for _n in ("button.png", "button_accent.png"):
    assert (TA.THEME_DIR / _n).exists(), _n
    _im = _Img.open(TA.THEME_DIR / _n); assert _im.size == (200, 48) and _im.mode == "RGBA", _n
    assert _im.getpixel((0, 0))[3] == 0, "углы должны быть прозрачными"
print("THEME SKINS TESTS OK")
