import sys, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import jarvis.themes as TH
import jarvis.i18n as I
# 1. 22 декабря — праздничный стиль, в другие дни — выбранный
assert TH.effective_theme("jarvis", datetime.date(2026, 12, 22)) == "birthday"
assert TH.effective_theme("green", datetime.date(2026, 12, 21)) == "green"
assert TH.effective_theme("christmas", datetime.date(2026, 1, 5)) == "christmas"
# 2. праздничный стиль не попадает в обычный список выбора и не меняет настройку
assert "birthday" not in TH.THEME_ORDER
# 3. палитра полная и читаемая
need = {"BG", "PANEL", "PANEL2", "LINE", "CY", "CY2", "DIM", "TXT", "AMB", "RED", "GRN", "OFF", "BTN", "LOGBG", "USER", "hud", "fonts"}
p = TH.palette("birthday"); assert need <= set(p), need - set(p)
def lum(h):
    r, g, b = (int(h[i:i+2], 16) for i in (1, 3, 5)); return 0.2126*r + 0.7152*g + 0.0722*b
assert abs(lum(p["TXT"]) - lum(p["PANEL"])) > 120
# 4. кнопка поздравления переведена на три языка
for lang in ("ru", "en", "it"):
    assert I.T[lang]["bday_btn"].strip(), lang
# 5. сегодняшняя дата в среде: проверяем саму логику по текущему дню
today = datetime.date.today()
print("today:", today, "birthday now:", TH.birthday_active())
print("BIRTHDAY TESTS OK")
