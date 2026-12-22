"""Геометрия 3D-сферы из шариков для анимации: точки на сфере, поворот, перспектива, порядок отрисовки.
Без tkinter, поэтому проверяется тестами отдельно."""
import math

GOLDEN = math.pi * (3 - math.sqrt(5))


def fibonacci_sphere(n):
    """n равномерно распределённых точек на единичной сфере (x, y, z)."""
    pts = []
    for i in range(n):
        y = 1 - (i / (n - 1)) * 2 if n > 1 else 0.0
        r = math.sqrt(max(0.0, 1 - y * y))
        t = GOLDEN * i
        pts.append((math.cos(t) * r, y, math.sin(t) * r))
    return pts


def rotate(pt, ax, ay):
    """Поворот вокруг оси X на ax, затем вокруг оси Y на ay (радианы)."""
    x, y, z = pt
    cy, sy = math.cos(ay), math.sin(ay)
    x, z = x * cy + z * sy, -x * sy + z * cy
    cx, sx = math.cos(ax), math.sin(ax)
    y, z = y * cx - z * sx, y * sx + z * cx
    return x, y, z


def project(pt, radius, cx, cy, dist=3.0):
    """Перспективная проекция на экран. -> (экранный x, экранный y, коэффициент масштаба, глубина)."""
    x, y, z = pt
    k = dist / (dist - z)           # ближе к зрителю (z больше) — крупнее
    return cx + x * radius * k, cy + y * radius * k, k, z


def draw_order(points3d):
    """Индексы точек от дальних к ближним, чтобы ближние шарики перекрывали дальние."""
    return sorted(range(len(points3d)), key=lambda i: points3d[i][2])


def layered(pt, level, layers=5):
    """Слои по горизонтали: при level > 0 точки стягиваются к центрам горизонтальных слоёв по высоте
    и расходятся от оси, так что шар растягивается кольцами. level 0 — обычная сфера."""
    if level <= 0:
        return pt
    lv = min(1.0, level)
    x, y, z = pt
    n = max(2, int(layers))
    idx = round((y + 1) / 2 * (n - 1))
    yc = -1 + 2 * idx / (n - 1)                      # центр ближайшего слоя по высоте
    y2 = y + (yc - y) * lv                           # точки собираются в слои
    spread = 1 + lv * (0.35 + 0.25 * (1 - abs(yc)))  # экватор расходится сильнее полюсов
    return x * spread, y2, z * spread


def depth_t(z):
    """0 у самых дальних, 1 у самых ближних (для затемнения задней стороны)."""
    return max(0.0, min(1.0, (z + 1.0) / 2.0))
