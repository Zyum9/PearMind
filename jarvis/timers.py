"""Таймеры: общий список для вкладки «Инструменты» и голосовых команд. Живут, пока открыта программа."""
import math
import threading
import time

MIN_SECONDS = 6            # 0,1 минуты
MAX_SECONDS = 24 * 3600
MAX_ACTIVE = 20
MAX_TEXT = 120


class Timers:
    def __init__(self, on_fire, clock=time.time, factory=threading.Timer):
        self.on_fire = on_fire          # on_fire(текст) — вызывается из потока таймера
        self.clock, self.factory = clock, factory
        self._lock = threading.Lock()
        self._items = {}                # id -> (текст, момент окончания, поток)
        self._next = 1

    def add(self, seconds, text):
        """-> id. ValueError("range") — время вне пределов, ValueError("limit") — слишком много таймеров."""
        if not (math.isfinite(seconds) and MIN_SECONDS <= seconds <= MAX_SECONDS):
            raise ValueError("range")
        text = " ".join(str(text).split())[:MAX_TEXT]
        with self._lock:
            if len(self._items) >= MAX_ACTIVE:
                raise ValueError("limit")
            tid, self._next = self._next, self._next + 1
            t = self.factory(seconds, lambda: self._fire(tid))
            t.daemon = True
            self._items[tid] = (text, self.clock() + seconds, t)
            t.start()
        return tid

    def _fire(self, tid):
        with self._lock:
            item = self._items.pop(tid, None)
        if item:                        # отменённый в последний момент таймер молчит
            self.on_fire(item[0])

    def active(self):
        """-> [(id, текст, осталось секунд)], ближайшие первыми."""
        with self._lock:
            now = self.clock()
            rows = [(tid, text, max(0.0, end - now)) for tid, (text, end, _) in self._items.items()]
        return sorted(rows, key=lambda r: (r[2], r[0]))

    def cancel(self, tid):
        """-> True, если такой таймер был."""
        with self._lock:
            item = self._items.pop(tid, None)
        if item:
            item[2].cancel()
        return bool(item)

    def cancel_all(self):
        return sum(self.cancel(tid) for tid, _, _ in self.active())
