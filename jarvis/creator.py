"""Создание контента на ПК: 3D-модели через код (OBJ с проверкой) и монтаж видео через ffmpeg по плану.
Без скрытых вызовов: ffmpeg запускается со списком аргументов, пути проверяются, файлы только внутри папки проекта.
"""
import math
import shutil
import subprocess
from pathlib import Path

ALLOWED_EXT = {".mp4", ".mov", ".mkv", ".webm"}
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


# ---------- 1. что реально получится на этом ПК ----------
def hardware_report(vram_gb, ram_gb, has_ffmpeg=False, has_blender=False):
    """Соотношение требования → результат. Оценки грубые: модели и скорости зависят от конкретного ПК."""
    rows = [
        ("Чат и ответы", vram_gb >= 4 or ram_gb >= 16, "любой уровень моделей, от лёгкой до сильной",
         "нужно 4 ГБ видеопамяти или 16 ГБ ОЗУ для лёгкой модели"),
        ("Код и сборка приложений", vram_gb >= 11, "простые утилиты и скрипты, сложные приложения хуже",
         "нужна модель coder от 14B, то есть видеопамять от 11 ГБ"),
        ("3D-модели через код (простые формы)", True, "коробки, цилиндры, сферы, сборные объекты; игровые болванки",
         "работает на любом ПК, CPU и numpy"),
        ("3D в Blender через скрипт", has_blender, "сцены, материалы, экспорт .glb",
         "нужен установленный Blender"),
        ("Монтаж видео (нарезка, скорость, склейка)", has_ffmpeg, "ролики под Shorts и TikTok без сложных эффектов",
         "нужен ffmpeg в PATH; видеокарта не обязательна"),
        ("Генерация картинок локально", vram_gb >= 8, "не входит в эту версию", "потребуется отдельная модель"),
        ("3D по фото или тексту (нейросеть)", vram_gb >= 8, "не входит в эту версию",
         "потребуется отдельная модель и среда Python"),
    ]
    return [dict(task=t, ok=bool(ok), result=r, need=n) for t, ok, r, n in rows]


# ---------- 2. 3D-модели через код ----------
def _box(x0, y0, z0, sx, sy, sz):
    v = []
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                v.append((x0 + dx * sx, y0 + dy * sy, z0 + dz * sz))
    f = [(1, 3, 7, 5), (0, 4, 6, 2), (0, 1, 5, 4), (2, 6, 7, 3), (0, 2, 3, 1), (4, 5, 7, 6)]
    return v, f


def _cylinder(cx, cy, z0, r, h, seg):
    v, f = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        v.append((cx + r * math.cos(a), cy + r * math.sin(a), z0))
    for i in range(seg):
        a = 2 * math.pi * i / seg
        v.append((cx + r * math.cos(a), cy + r * math.sin(a), z0 + h))
    for i in range(seg):
        j = (i + 1) % seg
        f.append((i, j, seg + j, seg + i))
    f.append(tuple(range(seg)))
    f.append(tuple(seg + i for i in reversed(range(seg))))
    return v, f


def _sphere(cx, cy, cz, r, seg):
    v, f = [], []
    rings = max(3, seg // 2)
    for i in range(rings + 1):
        phi = math.pi * i / rings
        for j in range(seg):
            th = 2 * math.pi * j / seg
            v.append((cx + r * math.sin(phi) * math.cos(th), cy + r * math.sin(phi) * math.sin(th), cz + r * math.cos(phi)))
    for i in range(rings):
        for j in range(seg):
            a = i * seg + j
            b = i * seg + (j + 1) % seg
            c = (i + 1) * seg + (j + 1) % seg
            d = (i + 1) * seg + j
            f.append((a, b, c, d))
    return v, f


def make_obj(shapes, name="model"):
    """shapes: [{"type": "box"|"cylinder"|"sphere", ...}]. Возвращает текст OBJ."""
    verts, faces, base = [], [], 0
    for s in shapes:
        t = s.get("type")
        if t == "box":
            v, f = _box(*s.get("at", [0, 0, 0]), *s.get("size", [1, 1, 1]))
        elif t == "cylinder":
            v, f = _cylinder(*s.get("at", [0, 0, 0])[:2], s.get("at", [0, 0, 0])[2], float(s.get("r", 0.5)),
                             float(s.get("h", 1.0)), int(s.get("seg", 16)))
        elif t == "sphere":
            v, f = _sphere(*s.get("at", [0, 0, 0]), float(s.get("r", 0.5)), int(s.get("seg", 12)))
        else:
            raise ValueError(f"неизвестная форма: {t}")
        verts += v
        faces += [tuple(i + base + 1 for i in face) for face in f]
        base += len(v)
    lines = [f"# {name}", f"o {name}"]
    lines += [f"v {x:.5f} {y:.5f} {z:.5f}" for x, y, z in verts]
    lines += ["f " + " ".join(str(i) for i in face) for face in faces]
    return "\n".join(lines) + "\n"


def check_obj(text):
    """Проверка результата: индексы граней в пределах вершин, нет пустых граней, есть геометрия."""
    verts, faces, errors = 0, [], []
    for n, line in enumerate(text.splitlines(), 1):
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "v":
            if len(parts) != 4:
                errors.append(f"строка {n}: вершина без трёх координат")
            verts += 1
        elif parts[0] == "f":
            idx = [int(p.split("/")[0]) for p in parts[1:]]
            if len(idx) < 3:
                errors.append(f"строка {n}: грань меньше трёх вершин")
            faces.append(idx)
    for n, idx in enumerate(faces, 1):
        if any(i < 1 or i > verts for i in idx):
            errors.append(f"грань {n}: индекс вне диапазона вершин")
            break
    if verts == 0 or not faces:
        errors.append("модель пустая")
    return dict(ok=not errors, vertices=verts, faces=len(faces), errors=errors)


# ---------- 3. монтаж видео по плану ----------
def _safe_input(inputs_dir, name):
    base = Path(inputs_dir).resolve()
    if not isinstance(name, str) or ".." in Path(name).parts or Path(name).is_absolute():
        raise ValueError(f"путь запрещён: {name}")
    p = (base / name).resolve()
    if base not in p.parents or p.suffix.lower() not in ALLOWED_EXT:
        raise ValueError(f"файл вне папки или неподдерживаемый формат: {name}")
    if not p.is_file():
        raise ValueError(f"файла нет: {name}")
    return p


def montage_command(plan, inputs_dir, out_path, ffmpeg="ffmpeg"):
    """План: {"clips": [{"file", "start", "end", "speed"}], "width", "height", "fps"} -> список аргументов ffmpeg."""
    clips = plan.get("clips") or []
    if not clips or len(clips) > 20:
        raise ValueError("нужно от 1 до 20 фрагментов")
    w, h, fps = int(plan.get("width", 1080)), int(plan.get("height", 1920)), int(plan.get("fps", 30))
    if not (240 <= w <= 3840 and 240 <= h <= 3840 and 10 <= fps <= 60):
        raise ValueError("недопустимый размер или частота кадров")
    args = [ffmpeg, "-y"]
    parts, labels = [], []
    for i, c in enumerate(clips):
        src = _safe_input(inputs_dir, c.get("file"))
        start, end = float(c.get("start", 0)), float(c.get("end", 0))
        speed = float(c.get("speed", 1.0))
        if not (0 <= start < end <= 3600) or not (0.25 <= speed <= 4.0):
            raise ValueError(f"неверные границы или скорость у фрагмента {i + 1}")
        args += ["-i", str(src)]
        parts.append(
            f"[{i}:v]trim=start={start}:end={end},setpts=(PTS-STARTPTS)/{speed},"
            f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,"
            f"setsar=1,fps={fps},format=yuv420p[v{i}];"
            f"[{i}:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS,atempo={speed},aresample=44100[a{i}]"
        )
        labels.append(f"[v{i}][a{i}]")
    parts.append("".join(labels) + f"concat=n={len(clips)}:v=1:a=1[vout][aout]")
    args += ["-filter_complex", ";".join(parts), "-map", "[vout]", "-map", "[aout]",
             "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k",
             "-movflags", "+faststart", str(out_path)]
    return args


def run_montage(plan, inputs_dir, out_path, ffmpeg=None, timeout=600):
    exe = ffmpeg or shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError("ffmpeg не найден: установите его и добавьте в PATH")
    args = montage_command(plan, inputs_dir, out_path, exe)
    p = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, creationflags=NO_WINDOW)
    if p.returncode != 0:
        raise RuntimeError("ffmpeg завершился с ошибкой: " + p.stderr[-400:])
    return str(out_path)
