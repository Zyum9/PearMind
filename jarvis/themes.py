"""Стили интерфейса: палитра, форма кнопок и панелей, шрифты, шапка и «кружок» каждого стиля."""
import sys

THEME_ORDER = ["jarvis", "green", "win11", "aurora", "terminal", "porcelain", "eclipse", "synthwave", "christmas",
               "khokhloma", "celadon", "malachite", "hearth", "linen"]
VERSION = "1.0.1"
DESIGN = "2.0"                           # версия оформления: после обновления один раз показываем коллекцию стилей
EDITION = {"christmas": "Christmas edition"}

BIRTHDAY = (12, 22)                      # 22 декабря: стиль включается сам


def birthday_active(today=None):
    """Сегодня 22 декабря (по часовому поясу компьютера)."""
    import datetime
    d = today or datetime.date.today()
    return (d.month, d.day) == BIRTHDAY


def effective_theme(theme, today=None):
    """Тема для запуска: в день рождения — праздничная, иначе выбранная пользователем. Настройку не меняет."""
    return "birthday" if birthday_active(today) else theme


def window_title(app_name, theme):
    """Заголовок окна: в новогоднем стиле — с версией и названием издания."""
    if theme in EDITION:
        return f"{app_name} {VERSION} {EDITION[theme]}"
    return app_name


# Шрифты, которые уже есть в Windows 10/11 (первый найденный используется).
TECH_FONTS = ("Bahnschrift", "Segoe UI", "Consolas")
WIN_FONTS = ("Segoe UI Variable Text", "Segoe UI", "Calibri", "Arial")
MONO_FONTS = ("Cascadia Mono", "Consolas", "Courier New")
SERIF_FONTS = ("Constantia", "Georgia", "Cambria", "Segoe UI")
HUD_FONTS = TECH_FONTS                    # старое имя, оставлено для совместимости

# shape: форма кнопок и панелей (cut — срезанные углы, round — скругление, square — прямые углы); r — радиус в px
# hud: надписи заглавными буквами; disp: шрифт названия; head: рисунок шапки; orb: «кружок» по умолчанию
PALETTES = {
    "jarvis": dict(BG="#040a12", PANEL="#071522", PANEL2="#0c2438", LINE="#14506e", CY="#00e5ff", CY2="#55c8e8",
                   DIM="#6aa3bb", TXT="#d6f7ff", AMB="#ffb300", RED="#ff6b5e", GRN="#2dffb0", OFF="#3d5566",
                   BTN="#02121a", LOGBG="#050e18", USER="#9fe8ff", hud=True, fonts=TECH_FONTS, disp=TECH_FONTS,
                   shape="cut", r=8, head="hex", orb="arc"),
    "green": dict(BG="#04150b", PANEL="#08240f", PANEL2="#0f3d1c", LINE="#1f8a44", CY="#4dff7c", CY2="#9dffb8",
                  DIM="#82c79a", TXT="#effff4", AMB="#ffe14d", RED="#ff7d70", GRN="#d2ff52", OFF="#3a6649",
                  BTN="#03230d", LOGBG="#061c0d", USER="#b8ffd0", hud=False, fonts=WIN_FONTS, disp=TECH_FONTS,
                  shape="round", r=16, head="orchard", orb="pear"),
    "win11_dark": dict(BG="#1c1c1f", PANEL="#28282c", PANEL2="#35353a", LINE="#434349", CY="#60cdff", CY2="#8fdcff",
                       DIM="#ababb2", TXT="#ffffff", AMB="#fce100", RED="#ff99a4", GRN="#6ccb5f", OFF="#62626a",
                       BTN="#04212e", LOGBG="#222226", USER="#a6e6ff", hud=False, fonts=WIN_FONTS, disp=WIN_FONTS,
                       shape="round", r=7, head="mica", orb="ring"),
    "win11_light": dict(BG="#eef1f6", PANEL="#ffffff", PANEL2="#f1f3f7", LINE="#d3d8e0", CY="#0067c0", CY2="#0a5a9c",
                        DIM="#5c6470", TXT="#1a1a1a", AMB="#8a5200", RED="#c42b1c", GRN="#0f7b0f", OFF="#b9bec7",
                        BTN="#ffffff", LOGBG="#fbfcfe", USER="#005a9e", hud=False, fonts=WIN_FONTS, disp=WIN_FONTS,
                        shape="round", r=7, head="mica", orb="ring"),
    # Полярное сияние: ночное небо, мятный и сиреневый свет
    "aurora": dict(BG="#070b1c", PANEL="#0e1533", PANEL2="#18224c", LINE="#2c3d78", CY="#5ef2c0", CY2="#b39dff",
                   DIM="#97a6d4", TXT="#edf2ff", AMB="#ffd27a", RED="#ff8ba1", GRN="#9cf58a", OFF="#434f80",
                   BTN="#04211a", LOGBG="#0a102a", USER="#cdc1ff", hud=False, fonts=WIN_FONTS, disp=WIN_FONTS,
                   shape="round", r=14, head="aurora", orb="aurora"),
    # Ретро-терминал: янтарный люминофор на тёплом чёрном
    "terminal": dict(BG="#0c0802", PANEL="#130d04", PANEL2="#241906", LINE="#6b4810", CY="#ffb000", CY2="#ffd079",
                     DIM="#c4923a", TXT="#ffe2a8", AMB="#fff07a", RED="#ff7a4d", GRN="#b6ff5c", OFF="#57441f",
                     BTN="#1a1002", LOGBG="#0f0a03", USER="#ffd079", hud=True, fonts=MONO_FONTS, disp=MONO_FONTS,
                     shape="square", r=0, head="scan", orb="scope"),
    # Фарфор: светлый стиль, кобальтовая роспись на белой глазури
    "porcelain": dict(BG="#e4ebf6", PANEL="#fbfcff", PANEL2="#eaf0fa", LINE="#b4c5e4", CY="#1f47b4", CY2="#2f5bc9",
                      DIM="#52648b", TXT="#14203f", AMB="#8a5000", RED="#b3261e", GRN="#17703f", OFF="#aab6cf",
                      BTN="#ffffff", LOGBG="#ffffff", USER="#1f3f9c", hud=False, fonts=WIN_FONTS, disp=SERIF_FONTS,
                      shape="round", r=4, head="tiles", orb="rosette"),
    # Затмение: чёрный диск и раскалённая корона
    "eclipse": dict(BG="#0b0807", PANEL="#15110f", PANEL2="#271d18", LINE="#573b2c", CY="#ff8038", CY2="#ffc689",
                    DIM="#b89c8c", TXT="#fff2e8", AMB="#ffd54a", RED="#ff6b78", GRN="#86e6a8", OFF="#5b4a41",
                    BTN="#240d02", LOGBG="#100c0a", USER="#ffd2a8", hud=True, fonts=TECH_FONTS, disp=TECH_FONTS,
                    shape="round", r=3, head="corona", orb="eclipse"),
    # Неоновый закат: солнце над сеткой
    "synthwave": dict(BG="#140a2c", PANEL="#1d1142", PANEL2="#2d1c62", LINE="#5f3bb0", CY="#ff66d4", CY2="#4fe9ff",
                      DIM="#b09be0", TXT="#f8eeff", AMB="#ffd166", RED="#ff7d88", GRN="#66ffb8", OFF="#54428a",
                      BTN="#2b0423", LOGBG="#170d36", USER="#a8f4ff", hud=True, fonts=TECH_FONTS, disp=TECH_FONTS,
                      shape="cut", r=10, head="sunset", orb="sun"),
    "christmas": dict(BG="#0a1a10", PANEL="#11291a", PANEL2="#17361f", LINE="#2f8550", CY="#ff6b6b", CY2="#5cd65c",
                      DIM="#a3cdaa", TXT="#f7fff7", AMB="#ffd166", RED="#ff8080", GRN="#4ade80", OFF="#45604c",
                      BTN="#2a0505", LOGBG="#0c1f13", USER="#ffd6d6", hud=False, fonts=WIN_FONTS, disp=SERIF_FONTS,
                      shape="round", r=11, head="garland", orb="globe"),
    # Хохлома: чёрный лак, золото и красная рябина
    "khokhloma": dict(BG="#160d0a", PANEL="#20130f", PANEL2="#33201a", LINE="#6d4a2a", CY="#e9b04a", CY2="#ff9a80",
                      DIM="#c9a888", TXT="#fbead0", AMB="#f2cf7c", RED="#ff9a80", GRN="#c3d68a", OFF="#57433a",
                      BTN="#24130a", LOGBG="#1a0f0c", USER="#f2cf7c", hud=False, fonts=WIN_FONTS, disp=SERIF_FONTS,
                      shape="round", r=12, head="orchard", orb="pear"),
    # Селадон: светлый стиль, серо-зелёная глазурь
    "celadon": dict(BG="#d3dad0", PANEL="#f3f6f0", PANEL2="#e2e9df", LINE="#aebcad", CY="#2f5e50", CY2="#3a6656",
                    DIM="#4d5f57", TXT="#1f2f2a", AMB="#744600", RED="#96281d", GRN="#23603a", OFF="#a9b5a8",
                    BTN="#ffffff", LOGBG="#fafcf8", USER="#2a5749", hud=False, fonts=WIN_FONTS, disp=SERIF_FONTS,
                    shape="round", r=10, head="tiles", orb="rosette"),
    # Малахит: тёмный камень и медная зелень
    "malachite": dict(BG="#0d1415", PANEL="#141d1f", PANEL2="#1f2c2e", LINE="#3a5a52", CY="#74d0a2", CY2="#d9b46c",
                      DIM="#9bb3a9", TXT="#e8f3ec", AMB="#eccb7c", RED="#ff9d8c", GRN="#b7dc8c", OFF="#45565a",
                      BTN="#08231a", LOGBG="#101819", USER="#a9e4c6", hud=False, fonts=WIN_FONTS, disp=SERIF_FONTS,
                      shape="round", r=6, head="orchard", orb="pear"),
    # Очаг: орех под лампой
    "hearth": dict(BG="#14100d", PANEL="#1c1612", PANEL2="#2e241d", LINE="#5e4632", CY="#f0a868", CY2="#e8c9a0",
                   DIM="#bda891", TXT="#f6ead8", AMB="#f2cd84", RED="#ff9a86", GRN="#c2d392", OFF="#54473c",
                   BTN="#28160a", LOGBG="#18120f", USER="#f6d2a8", hud=False, fonts=WIN_FONTS, disp=SERIF_FONTS,
                   shape="round", r=9, head="corona", orb="eclipse"),
    # Лён: светлый стиль, небелёная глина
    "linen": dict(BG="#ece5d8", PANEL="#faf6ee", PANEL2="#f0eadd", LINE="#cbbfa9", CY="#53664a", CY2="#8a4b32",
                  DIM="#625c4d", TXT="#2c2a22", AMB="#8a4b32", RED="#99261c", GRN="#336339", OFF="#bdb29d",
                  BTN="#ffffff", LOGBG="#fdfaf4", USER="#4a5c41", hud=False, fonts=WIN_FONTS, disp=SERIF_FONTS,
                  shape="round", r=5, head="mica", orb="ring"),
    "birthday": dict(BG="#160a22", PANEL="#241233", PANEL2="#361e4c", LINE="#8a6a2c", CY="#ffd54a", CY2="#ff8cbd",
                     DIM="#c4b2d6", TXT="#fff8e7", AMB="#ffb74d", RED="#ff8aa5", GRN="#7fffd4", OFF="#5a486c",
                     BTN="#2b1c00", LOGBG="#1a0d28", USER="#ffe3f0", hud=False, fonts=WIN_FONTS, disp=TECH_FONTS,
                     shape="round", r=16, head="confetti", orb="cake"),
}


def windows_uses_light():
    """Тема приложений в Windows 10/11: True — светлая, False — тёмная (по умолчанию тёмная)."""
    if sys.platform != "win32":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return bool(winreg.QueryValueEx(k, "AppsUseLightTheme")[0])
    except Exception:
        return False


def palette(name):
    if name == "win11":
        return PALETTES["win11_light" if windows_uses_light() else "win11_dark"]
    return PALETTES.get(name, PALETTES["jarvis"])


def is_light(p):
    """Светлая ли палитра (от этого зависят свечение и цвет заголовка окна)."""
    r, g, b = (int(p["BG"][i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b > 128
