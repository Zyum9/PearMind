"""Проверка целостности: манифест SHA-256 файлов программы (.py и всё из папки web), подписанный Ed25519.

- Закрытый ключ (private.pem) хранится только у разработчика и в архив не попадает.
- Открытый ключ (pub.key) и подписанный манифест кладутся в пакет при сборке, а отпечаток ключа вписывается сюда,
  в PUB_FINGERPRINT. Поэтому манифест, заново подписанный чужим ключом, не проходит.
- При проверке: отпечаток ключа, подпись манифеста, затем хеши каждого файла. Любое изменение, добавленный
  или удалённый файл видны в отчёте.
- Отпечаток пуст — сборка для разработки, state='nosig'. Отпечаток есть, а папки _integrity нет — это провал проверки.
От того, кто переписал и сам этот файл, такая проверка не защищает: она ловит порчу и подмену отдельных частей.
Без пакета cryptography проверка возвращает state='nocrypto', а не «всё хорошо».
"""
import hashlib
import json
import re
from pathlib import Path

DIR = "_integrity"
MANIFEST = "manifest.json"
SIG = "manifest.sig"
PUB = "pub.key"
SKIP = {MANIFEST, SIG, PUB}
STATES = ("ok", "nosig", "badsig", "nocrypto", "tampered")      # по ним собираются ключи строк integrity_<state>
# .pyd и .pyc рядом с модулем Python загрузил бы вместо .py; web/**/* включает и lang, и features.
# Старые манифесты без списка проверяются только по .py
PATTERNS = ("**/*.py", "**/*.pyd", "**/*.pyc", "web/**/*")
# SHA-256 открытого ключа официальной сборки. Вписывает embed_fingerprint в копию для выпуска, здесь всегда пусто
PUB_FINGERPRINT = ""


def _crypto():
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ed25519
        return serialization, ed25519
    except ImportError:
        return None, None


def file_hashes(pkg_dir, patterns=PATTERNS):
    """SHA-256 файлов программы (папку _integrity и кэш пропускаем)."""
    pkg_dir = Path(pkg_dir)
    out = {}
    for f in sorted({f for p in patterns for f in pkg_dir.glob(p)}):
        rel = f.relative_to(pkg_dir).as_posix()
        if not f.is_file() or rel.startswith(DIR + "/") or "__pycache__" in f.relative_to(pkg_dir).parts:
            continue
        out[rel] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def manifest_bytes(pkg_dir, version=""):
    data = {"version": version, "patterns": list(PATTERNS), "files": file_hashes(pkg_dir)}
    return json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True).encode("utf-8")


def generate_keys():
    """Создаёт пару ключей разработчика -> (private_pem, public_raw)."""
    ser, ed = _crypto()
    if ser is None:
        raise RuntimeError("нужен пакет cryptography: pip install cryptography")
    priv = ed.Ed25519PrivateKey.generate()
    pem = priv.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption())
    pub = priv.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw)
    return pem, pub


def fingerprint(pub):
    """Отпечаток открытого ключа (32 байта) для PUB_FINGERPRINT."""
    return hashlib.sha256(pub).hexdigest()


def embed_fingerprint(pkg_dir, pub):
    """Вписывает отпечаток ключа в integrity.py собираемой копии. Другой ключ вместо уже вписанного — ошибка."""
    f = Path(pkg_dir) / "integrity.py"
    if not f.exists():
        return
    src, want = f.read_bytes().decode("utf-8"), fingerprint(pub)
    m = re.search(r'^PUB_FINGERPRINT = "([0-9a-f]*)"', src, re.M)
    if not m:
        raise ValueError("в integrity.py нет строки PUB_FINGERPRINT")
    if m[1] and m[1] != want:
        raise ValueError("сборка уже привязана к другому ключу")
    if not m[1]:
        f.write_bytes((src[:m.start(1)] + want + src[m.end(1):]).encode("utf-8"))


def write_bundle(pkg_dir, private_pem=None, version=""):
    """Пишет manifest.json, manifest.sig и pub.key в _integrity внутри пакета (вызывает конвертер на копии для выпуска)."""
    pkg_dir = Path(pkg_dir)
    priv = None
    if private_pem is not None:             # до манифеста: отпечаток меняет integrity.py, а его хеш тоже подписан
        ser, _ = _crypto()
        if ser is None:
            raise RuntimeError("нужен пакет cryptography для подписи")
        priv = ser.load_pem_private_key(private_pem, password=None)
        pub = priv.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw)
        embed_fingerprint(pkg_dir, pub)
    d = pkg_dir / DIR
    d.mkdir(exist_ok=True)
    body = manifest_bytes(pkg_dir, version)
    (d / MANIFEST).write_bytes(body)
    if priv is None:
        return "nosig"
    (d / SIG).write_bytes(priv.sign(body))
    (d / PUB).write_bytes(pub)
    return "signed"


def check(pkg_dir, expect=None):
    """-> dict(state, changed, missing, extra, message). state: ok | nosig | badsig | nocrypto | tampered.
    expect — ожидаемый отпечаток ключа, по умолчанию PUB_FINGERPRINT."""
    expect = PUB_FINGERPRINT if expect is None else expect
    pkg_dir = Path(pkg_dir)
    d = pkg_dir / DIR
    res = dict(state="ok", changed=[], missing=[], extra=[], message="")
    if expect:                              # до проверки cryptography: удалённая подпись видна и без неё
        if not all((d / n).is_file() for n in (MANIFEST, SIG, PUB)):
            res.update(state="badsig", message="подпись сборки удалена")
            return res
        if fingerprint((d / PUB).read_bytes()) != expect:
            res.update(state="badsig", message="манифест подписан чужим ключом")
            return res
    if not (d / MANIFEST).exists():
        res.update(state="nosig", message="файлы не подписаны: это сборка для разработки")
        return res
    ser, ed = _crypto()
    if ser is None:
        res.update(state="nocrypto", message="проверка подписи недоступна: нет пакета cryptography")
        return res
    body = (d / MANIFEST).read_bytes()
    sig_path, pub_path = d / SIG, d / PUB
    if not (sig_path.exists() and pub_path.exists()):
        res.update(state="nosig", message="манифест есть, но подписи нет")
        return res
    try:
        ed.Ed25519PublicKey.from_public_bytes(pub_path.read_bytes()).verify(sig_path.read_bytes(), body)
    except Exception:
        res.update(state="badsig", message="подпись манифеста не совпадает: манифест изменён")
        return res
    manifest = json.loads(body.decode("utf-8"))
    expected = manifest.get("files", {})
    actual = file_hashes(pkg_dir, manifest.get("patterns", ["**/*.py"]))
    res["changed"] = sorted(k for k in expected if k in actual and actual[k] != expected[k])
    res["missing"] = sorted(k for k in expected if k not in actual)
    res["extra"] = sorted(k for k in actual if k not in expected)
    if res["changed"] or res["missing"] or res["extra"]:
        res.update(state="tampered",
                   message=f"изменено: {len(res['changed'])}, удалено: {len(res['missing'])}, добавлено: {len(res['extra'])}")
    elif not expect:                        # чей это ключ, проверить нечем: «всё хорошо» было бы неправдой
        res.update(state="nosig", message="файлы совпадают с манифестом, но отпечаток ключа в сборку не вписан")
    else:
        res["message"] = "все файлы совпадают с подписанной сборкой"
    return res
