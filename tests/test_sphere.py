import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import jarvis.sphere as S

# 1. точки лежат на единичной сфере и распределены равномерно (нет сгущения на полюсах)
pts = S.fibonacci_sphere(90)
assert len(pts) == 90
assert all(abs(math.sqrt(x*x + y*y + z*z) - 1.0) < 1e-9 for x, y, z in pts)
assert sum(1 for p in pts if p[2] > 0) in range(40, 51)            # половина спереди, половина сзади
assert abs(sum(p[1] for p in pts)) < 1e-6                           # центр тяжести в начале координат
# 2. поворот сохраняет длину (это именно вращение, а не растяжение)
for p in pts[:10]:
    q = S.rotate(p, 0.7, 1.3)
    assert abs(math.sqrt(sum(c*c for c in q)) - 1.0) < 1e-9
# 3. ближние точки крупнее дальних (перспектива), задние видны (масштаб > 0)
near = S.project((0.0, 0.0, 1.0), 100, 0, 0); far = S.project((0.0, 0.0, -1.0), 100, 0, 0)
assert near[2] > far[2] > 0
# 4. порядок отрисовки: сначала дальние, потом ближние
order = S.draw_order(pts)
zs = [pts[i][2] for i in order]
assert zs == sorted(zs)
# 5. затемнение: задние темнее передних, но не полностью чёрные
assert 0.0 <= S.depth_t(-1.0) < S.depth_t(1.0) <= 1.0 and S.depth_t(-1.0) == 0.0
assert S.depth_t(-5) == 0.0 and S.depth_t(5) == 1.0
# 6. вращение со временем меняет положение точек (анимация действительно крутится)
a = S.rotate(pts[3], 0.0, 0.0); b = S.rotate(pts[3], 0.0, 0.5)
assert a != b
print("SPHERE TESTS OK")
