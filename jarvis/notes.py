"""Служебная строка чата. Окно Tk печатает её как обычный текст, новый интерфейс берёт подробности из data."""


class Note(str):
    def __new__(cls, text, /, **data):       # «/»: среди подробностей тоже бывает text
        s = super().__new__(cls, text)
        s.data = data
        return s
