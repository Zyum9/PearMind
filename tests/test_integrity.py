import os, sys, json, shutil, tempfile, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import jarvis.integrity as I
try:
    pem, pub = I.generate_keys()
except RuntimeError:
    print("INTEGRITY TESTS SKIPPED: нет пакета cryptography"); sys.exit(0)

tmp = pathlib.Path(tempfile.mkdtemp())
pkg = tmp / "jarvis"; pkg.mkdir()
(pkg / "__init__.py").write_text("", encoding="utf-8")
(pkg / "a.py").write_text("x = 1\n", encoding="utf-8")
(pkg / "sub").mkdir(); (pkg / "sub" / "b.py").write_text("y = 2\n", encoding="utf-8")

# 1. без подписи: честно «не подписано», а не «всё хорошо»
I.write_bundle(pkg, None, version="1.0.0")
assert I.check(pkg)["state"] == "nosig"
# 2. подписанная сборка проходит
assert I.write_bundle(pkg, pem, version="1.0.0") == "signed"
r = I.check(pkg); assert r["state"] == "ok" and not r["changed"] and not r["missing"] and not r["extra"], r
# 3. изменён файл — показан по имени
(pkg / "a.py").write_text("x = 999\n", encoding="utf-8")
r = I.check(pkg); assert r["state"] == "tampered" and r["changed"] == ["a.py"], r
(pkg / "a.py").write_text("x = 1\n", encoding="utf-8")
# 4. удалён и добавлен файл
(pkg / "sub" / "b.py").unlink(); (pkg / "evil.py").write_text("import os\n", encoding="utf-8")
r = I.check(pkg); assert r["state"] == "tampered" and r["missing"] == ["sub/b.py"] and r["extra"] == ["evil.py"], r
(pkg / "evil.py").unlink(); (pkg / "sub" / "b.py").write_text("y = 2\n", encoding="utf-8")
assert I.check(pkg)["state"] == "ok"
# 5. подмена манифеста без закрытого ключа: подпись не совпадает
mf = pkg / "_integrity" / "manifest.json"
data = json.loads(mf.read_text(encoding="utf-8")); data["files"]["a.py"] = "0" * 64
mf.write_text(json.dumps(data), encoding="utf-8")
r = I.check(pkg); assert r["state"] == "badsig", r
# 6. другой ключ (злоумышленник подписал своим): подпись не пройдёт проверку по нашему pub.key
pem2, _ = I.generate_keys()
I.write_bundle(pkg, pem, version="1.0.0")
bad_pem, _ = I.generate_keys()
(pkg / "_integrity" / "manifest.sig").write_bytes(
    __import__("cryptography.hazmat.primitives.serialization", fromlist=["x"]).load_pem_private_key(bad_pem, None).sign(
        (pkg / "_integrity" / "manifest.json").read_bytes()))
assert I.check(pkg)["state"] == "badsig"
# 7. хеши не зависят от папки _integrity и кэша
I.write_bundle(pkg, pem, version="1.0.0")
(pkg / "__pycache__").mkdir(); (pkg / "__pycache__" / "x.pyc").write_bytes(b"1")
assert I.check(pkg)["state"] == "ok"
shutil.rmtree(tmp, ignore_errors=True)
print("INTEGRITY TESTS OK")
