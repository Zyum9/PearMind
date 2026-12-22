import sys, pathlib, tempfile, subprocess, shutil
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import jarvis.creator as C

# 1. таблица «железо → результат»: слабый ПК и сильный отличаются предсказуемо
weak = {r["task"]: r["ok"] for r in C.hardware_report(4, 8, has_ffmpeg=False, has_blender=False)}
strong = {r["task"]: r["ok"] for r in C.hardware_report(16, 32, has_ffmpeg=True, has_blender=True)}
assert weak["3D-модели через код (простые формы)"] is True and weak["Код и сборка приложений"] is False
assert weak["Монтаж видео (нарезка, скорость, склейка)"] is False and strong["Монтаж видео (нарезка, скорость, склейка)"] is True
assert strong["Код и сборка приложений"] is True and strong["Генерация картинок локально"] is True
assert all(r["need"] for r in C.hardware_report(8, 16))

# 2. OBJ: коробка, цилиндр, сфера, сборка — проходят проверку
text = C.make_obj([{"type": "box", "size": [2, 1, 1]},
                   {"type": "cylinder", "r": 0.5, "h": 2, "seg": 12, "at": [3, 0, 0]},
                   {"type": "sphere", "r": 0.6, "seg": 10, "at": [0, 3, 0]}], name="test")
r = C.check_obj(text)
assert r["ok"], r
assert r["vertices"] == 8 + 24 + (5 + 1) * 10 and r["faces"] > 0, r
# коробка: 6 граней, цилиндр: seg боковых + 2 крышки
box = C.check_obj(C.make_obj([{"type": "box"}]))
assert box["vertices"] == 8 and box["faces"] == 6 and box["ok"]
cyl = C.check_obj(C.make_obj([{"type": "cylinder", "seg": 12}]))
assert cyl["vertices"] == 24 and cyl["faces"] == 14 and cyl["ok"]
# 3. проверка ловит ошибки: индекс вне диапазона, пустая модель, неизвестная форма
assert not C.check_obj("v 0 0 0\nf 1 2 3\n")["ok"]
assert not C.check_obj("")["ok"]
try: C.make_obj([{"type": "torus"}]); raise SystemExit("неизвестная форма принята")
except ValueError: pass

# 4. монтаж: безопасность путей и границ
tmp = pathlib.Path(tempfile.mkdtemp())
src = tmp / "in"; src.mkdir()
for bad in ("../secret.mp4", "/etc/x.mp4", "a.exe", "sub/../../b.mp4"):
    try:
        C.montage_command({"clips": [{"file": bad, "start": 0, "end": 1}]}, src, tmp / "o.mp4"); raise SystemExit(f"пропустил {bad}")
    except ValueError: pass
try:
    C.montage_command({"clips": [{"file": "x.mp4", "start": 3, "end": 1}]}, src, tmp / "o.mp4"); raise SystemExit("неверные границы")
except ValueError: pass
try:
    C.montage_command({"clips": [{"file": "x.mp4", "start": 0, "end": 1, "speed": 9}]}, src, tmp / "o.mp4"); raise SystemExit("скорость")
except ValueError: pass

# 5. реальный монтаж: два тестовых клипа через ffmpeg, проверяем размер и длительность результата
if not shutil.which("ffmpeg"):
    print("MONTAGE REAL TEST SKIPPED: нет ffmpeg")
else:
    for name, color in (("a.mp4", "red"), ("b.mp4", "blue")):
        subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"testsrc=size=640x360:rate=30:duration=2",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-shortest",
                        "-c:v", "libx264", "-c:a", "aac", str(src / name)], check=True, capture_output=True)
    plan = {"clips": [{"file": "a.mp4", "start": 0, "end": 1.5, "speed": 1.0},
                      {"file": "b.mp4", "start": 0.5, "end": 2.0, "speed": 2.0}], "width": 720, "height": 1280, "fps": 30}
    out = C.run_montage(plan, src, tmp / "out.mp4")
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height:format=duration",
                            "-of", "default=nw=1", out], capture_output=True, text=True).stdout
    assert "width=720" in probe and "height=1280" in probe, probe
    dur = float(next(l.split("=")[1] for l in probe.splitlines() if l.startswith("duration=")))
    expect = 1.5 + 1.5 / 2.0          # первый клип 1.5 с, второй 1.5 с ускорен ×2 -> 0.75 с
    assert abs(dur - expect) < 0.25, (dur, expect)
print("CREATOR TESTS OK")
