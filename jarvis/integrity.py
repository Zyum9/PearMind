"""Проверка целостности: манифест SHA-256 всех .py файлов пакета, подписанный Ed25519.

- Закрытый ключ (private.pem) хранится только у разработчика и в архив не попадает.
- Открытый ключ (pub.key) и подписанный манифест кладутся в пакет при сборке.
- При проверке: подпись манифеста, затем хеши каждого файла. Любое изменение, добавленный
  или удалённый файл видны в отчёте.
Без пакета cryptography проверка возвращает state='nocrypto', а не «всё хорошо».
"""
import hashlib
import json
from pathlib import Path

DIR = "_integrity"
MANIFEST = "manifest.json"
SIG = "manifest.sig"
PUB = "pub.key"
SKIP = {MANIFEST, SIG, PUB}


def _crypto():
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ed25519
        return serialization, ed25519
    except ImportError:
        return None, None


def file_hashes(pkg_dir):
    """SHA-256 всех .py файлов пакета (папку _integrity и кэш пропускаем)."""
    pkg_dir = Path(pkg_dir)
    out = {}
    for f in sorted(pkg_dir.rglob("*.py")):
        rel = f.relative_to(pkg_dir).as_posix()
        if rel.startswith(DIR + "/") or "__pycache__" in rel:
            continue
        out[rel] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def manifest_bytes(pkg_dir, version=""):
    data = {"version": version, "files": file_hashes(pkg_dir)}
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


def write_bundle(pkg_dir, private_pem=None, version=""):
    """Пишет manifest.json, manifest.sig и pub.key в _integrity внутри пакета (вызывает конвертер)."""
    pkg_dir = Path(pkg_dir)
    d = pkg_dir / DIR
    d.mkdir(exist_ok=True)
    body = manifest_bytes(pkg_dir, version)
    (d / MANIFEST).write_bytes(body)
    if private_pem is None:
        return "nosig"
    ser, ed = _crypto()
    if ser is None:
        raise RuntimeError("нужен пакет cryptography для подписи")
    priv = ser.load_pem_private_key(private_pem, password=None)
    (d / SIG).write_bytes(priv.sign(body))
    (d / PUB).write_bytes(priv.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw))
    return "signed"


def check(pkg_dir):
    """-> dict(state, changed, missing, extra, message). state: ok | nosig | badsig | nocrypto | tampered."""
    pkg_dir = Path(pkg_dir)
    d = pkg_dir / DIR
    res = dict(state="ok", changed=[], missing=[], extra=[], message="")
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
    expected = json.loads(body.decode("utf-8")).get("files", {})
    actual = file_hashes(pkg_dir)
    res["changed"] = sorted(k for k in expected if k in actual and actual[k] != expected[k])
    res["missing"] = sorted(k for k in expected if k not in actual)
    res["extra"] = sorted(k for k in actual if k not in expected)
    if res["changed"] or res["missing"] or res["extra"]:
        res.update(state="tampered",
                   message=f"изменено: {len(res['changed'])}, удалено: {len(res['missing'])}, добавлено: {len(res['extra'])}")
    else:
        res["message"] = "все файлы совпадают с подписанной сборкой"
    return res
