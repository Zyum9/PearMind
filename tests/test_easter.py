import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import jarvis.easter as E
# 1. шифр: туда и обратно, и число ровно 64-битное
c = E.cipher()
assert E.decode(c) == "CONGRATS", E.decode(c)
assert E.NUMBER.bit_length() <= 64 and E.NUMBER == int.from_bytes(b"CONGRATS", "big")
assert c != "CONGRATS" and len(c) > 8                       # шифр не читается сразу
# 2. счётчик: 10 нажатий за 4 секунды — срабатывает, меньше — нет
t = [0.0]
cnt = E.ClickCounter(n=10, window=4.0, clock=lambda: t[0])
fired = False
for i in range(10):
    t[0] = i * 0.3
    fired = cnt.hit()
assert fired, "10 быстрых нажатий должны срабатывать"
# 3. медленные нажатия не считаются: 10 нажатий, но раз в секунду
t[0] = 0.0; cnt = E.ClickCounter(n=10, window=4.0, clock=lambda: t[0])
results = []
for i in range(10):
    t[0] = float(i)
    results.append(cnt.hit())
assert not any(results), results
# 4. после срабатывания счётчик сбрасывается: следующие нажатия начинают с нуля
t[0] = 0.0; cnt = E.ClickCounter(n=3, window=4.0, clock=lambda: t[0])
for _ in range(3): cnt.hit()
assert cnt.hit() is False
print("EASTER TESTS OK")
