import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import jarvis.sphere as S

pts = S.fibonacci_sphere(90)
assert all(S.layered(p, 0.0) == p for p in pts)
ys = {round(S.layered(p, 1.0, layers=5)[1], 6) for p in pts}
assert len(ys) <= 5, ys
eq = min(pts, key=lambda p: abs(p[1]))
r0 = math.hypot(eq[0], eq[2]); r1 = math.hypot(*(S.layered(eq, 1.0)[i] for i in (0, 2)))
assert r1 > r0 * 1.3, (r0, r1)
top = max(pts, key=lambda p: p[1])
rt0 = math.hypot(top[0], top[2]); rt1 = math.hypot(*(S.layered(top, 1.0)[i] for i in (0, 2)))
assert (rt1 / max(rt0, 1e-9)) < (r1 / r0), "полюс должен расходиться меньше экватора"
mid = S.layered(eq, 0.5); full = S.layered(eq, 1.0)
assert abs(mid[1] - eq[1]) < abs(full[1] - eq[1]) + 1e-9
for p in pts:
    x, y, z = S.layered(p, 1.0)
    k = 3.0 / (3.0 - z)
    assert math.isfinite(k) and k > 0
print("SPHERE LAYER TESTS OK")
