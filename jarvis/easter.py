"""Пасхалка: 10 быстрых нажатий на логотип. Шифр в три слоя, расшифровка даёт короткое поздравление.

Цепочка: строка 'CONGRATS' -> 8 байт -> 64-битное число (big-endian) -> base64 -> ROT13.
Обратно: ROT13 -> base64 -> 8 байт -> 'CONGRATS'. Сам смысл читается только после расшифровки.
"""
import base64
import codecs
import time

SECRET = "CONGRATS"                       # 8 ASCII-символов: ровно одно 64-битное число
NUMBER = int.from_bytes(SECRET.encode("ascii"), "big")
SPOKEN = "Расшифруй. Поздравляю: ты нашёл пасхалку."


def cipher(number=NUMBER):
    """Многослойный шифр, который Jarvis произносит и пишет в чат."""
    raw = number.to_bytes(8, "big")
    return codecs.encode(base64.b64encode(raw).decode("ascii"), "rot_13")


def decode(text):
    """Обратная цепочка: ROT13 -> base64 -> 64-битное число -> строка. Для проверки и для интересующихся."""
    b = codecs.decode(text, "rot_13")
    number = int.from_bytes(base64.b64decode(b), "big")
    return number.to_bytes(8, "big").decode("ascii")


class ClickCounter:
    """Считает нажатия: True, когда набрано n нажатий подряд за window секунд."""

    def __init__(self, n=10, window=4.0, clock=time.time):
        self.n, self.window, self.clock = n, window, clock
        self.times = []

    def hit(self):
        now = self.clock()
        self.times = [t for t in self.times if now - t <= self.window] + [now]
        if len(self.times) >= self.n:
            self.times = []
            return True
        return False
