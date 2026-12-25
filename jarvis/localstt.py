"""Распознавание речи на этом ПК через faster-whisper (необязательный пакет: pip install faster-whisper)."""
import io
import re
import threading

from . import langs

_lock = threading.Lock()
_state = {"model": None, "name": "", "device": ""}


def available():
    try:
        import faster_whisper  # noqa: F401
        return True
    except Exception:
        return False


ALIASES = {"ua": "uk", "jp": "ja", "kr": "ko", "cn": "zh", "cz": "cs", "se": "sv", "br": "pt"}
# признаки того, что подвела именно видеокарта; float16 — старые карты без него
_CUDA_RX = re.compile(r"cuda|cublas|cudnn|cufft|nvrtc|nvidia|\bgpu\b|out of memory|float16|compute type", re.I)


def lang_code(language, supported=None):
    """«pt-BR», «zh_CN», «UA» -> код Whisper; «auto» и незнакомый код -> None (модель определит язык сама)."""
    code = re.split(r"[-_]", str(language or "").strip().lower())[0]
    code = ALIASES.get(code, code)
    return code if code in (supported or langs.CODES) else None


def _has_cuda():
    """Без видеокарты NVIDIA большая модель не нужна: иначе скачались бы лишние полтора гигабайта."""
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return True                 # узнать не удалось — пробуем, как раньше


def _load(cpu_only=False):
    from faster_whisper import WhisperModel
    cpu_only = cpu_only or not _has_cuda()
    attempts = [("small", "cpu", "int8")] if cpu_only else [("large-v3-turbo", "cuda", "float16"), ("small", "cpu", "int8")]
    last = None
    for name, dev, ct in attempts:
        try:
            _state.update(model=WhisperModel(name, device=dev, compute_type=ct), name=name, device=dev)
            return
        except Exception as e:      # нет CUDA-библиотек, не хватило памяти и т.п. -> пробуем процессор
            last = e
            if not _CUDA_RX.search(str(e)):
                break               # не скачалась модель, нет места: процессор тут не поможет
    raise RuntimeError(f"не удалось загрузить модель распознавания: {last}")


def wav_to_float(wav_bytes):
    """16-бит WAV -> float32 моно 16 кГц. Свой разбор, чтобы не зависеть от PyAV, который faster-whisper
    использует для чтения файлов (на части ПК он несовместим: «open() got an unexpected keyword argument 'metadata_errors'»)."""
    import wave

    import numpy as np
    with wave.open(io.BytesIO(wav_bytes), "rb") as w:
        ch, rate, width = w.getnchannels(), w.getframerate(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width != 2:
        raise ValueError("ожидается 16-битный WAV")
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        a = a[: len(a) // ch * ch].reshape(-1, ch).mean(axis=1)
    if rate != 16000 and len(a):
        n = max(1, int(len(a) * 16000 / rate))
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)
    return a


def _run(wav_bytes, language, prompt):
    lang = lang_code(language, getattr(_state["model"], "supported_languages", None))
    try:
        audio = wav_to_float(wav_bytes)
    except Exception:
        audio = io.BytesIO(wav_bytes)                  # не WAV: пусть читает сама библиотека
    segs, _info = _state["model"].transcribe(audio, language=lang, initial_prompt=prompt, beam_size=1)
    return " ".join(s.text.strip() for s in segs).strip()


def transcribe(wav_bytes, language=None, prompt=None):
    with _lock:
        if _state["model"] is None:
            _load()
        try:
            return _run(wav_bytes, language, prompt)
        except Exception as e:
            if _state["device"] != "cuda" or not _CUDA_RX.search(str(e)):
                raise
            _state["model"] = None          # CUDA заявлена, но не работает при расчёте -> переходим на процессор
            _load(cpu_only=True)
            return _run(wav_bytes, language, prompt)
