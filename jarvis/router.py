"""Пул ключей: ротация, автопереключение при лимитах и ошибках."""
import threading
import time

from . import localstt
from . import providers as P
from .langs import pick

STR = {
    "no_vision": {"ru": "нет модели для изображений", "en": "no model for images", "it": "nessun modello per le immagini"},
    "rejected": {"ru": "сервис отклонил ключ", "en": "the service rejected the key", "it": "il servizio ha rifiutato la chiave"},
    "pause": {"ru": "пауза {s} с", "en": "paused for {s} s", "it": "in pausa per {s} s"},
    "skipped": {"ru": "пропущены: {x}", "en": "skipped: {x}", "it": "saltate: {x}"},
    "no_keys": {"ru": "{what}: нет доступных ключей", "en": "{what}: no keys available", "it": "{what}: nessuna chiave disponibile"},
    "all_failed": {"ru": "{what}: все ключи не сработали — {x}", "en": "{what}: every key failed — {x}", "it": "{what}: nessuna chiave ha funzionato — {x}"},
    "local_unset": {"ru": "Включён локальный режим, но модель Ollama не настроена. Откройте вкладку «Ключи» и выберите модель.",
                    "en": "Local mode is on, but no Ollama model is set up. Open the Keys tab and choose a model.",
                    "it": "La modalità locale è attiva, ma nessun modello Ollama è configurato. Apri la scheda Chiavi e scegli un modello."},
    "local_stt": {"ru": "Распознавание речи на этом ПК не сработало: {x}. Его можно выключить на вкладке «Ключи», тогда речь распознает облако.",
                  "en": "Speech recognition on this PC failed: {x}. You can turn it off in the Keys tab, then the cloud will recognise speech.",
                  "it": "Il riconoscimento vocale su questo PC non ha funzionato: {x}. Puoi disattivarlo nella scheda Chiavi, così userà il cloud."},
    "no_stt": {"ru": "Для распознавания речи нужен ключ Groq, OpenAI или Gemini.", "en": "Speech recognition needs a Groq, OpenAI or Gemini key.",
               "it": "Per riconoscere la voce serve una chiave Groq, OpenAI o Gemini."},
    "here": {"ru": "на этом ПК (faster-whisper)", "en": "on this PC (faster-whisper)", "it": "su questo PC (faster-whisper)"},
}


def label(e):
    return f"{P.PROVIDERS.get(e.get('provider'), {}).get('label', '?')} …{str(e.get('key', ''))[-4:]}"


class Router:
    def __init__(self, cfg):
        self.cfg = cfg
        P.LANG = lambda: cfg.data.get("ui_lang", "ru")
        self.cool = {}        # ключ (или ("stt" | "vision", ключ)) -> время, до которого не используем
        self.dead = set()     # ключи, отклонённые сервисом (401)
        self.rr = 0
        self.lat = {}         # средняя задержка ответа по ключам (для стратегии «самый быстрый»)
        self._models = {}
        self.lock = threading.Lock()
        self.last = ""
        self.skipped = []

    def _tr(self, key, **kw):
        s = pick("router." + key, STR[key], self.cfg.data.get("ui_lang", "ru"))
        for k, v in kw.items():
            s = s.replace("{" + k + "}", str(v))
        return s

    def reset(self, key):
        """Сбросить паузы и «мёртвый» статус ключа (после удачной проверки)."""
        self.cool.pop(key, None)
        self.cool.pop(("stt", key), None)
        self.cool.pop(("vision", key), None)
        self.dead.discard(key)

    def _entries(self, need_vision=False, stt=False):
        now = time.time()
        res, cooling, skipped = [], [], []
        local_only = self.cfg.data.get("local_mode") and not stt
        for e in self.cfg.data["keys"]:
            if not e.get("enabled", True) or not e.get("key") or e.get("provider") not in P.PROVIDERS:
                continue                    # незнакомый сервис — запись из другой версии программы
            if local_only and e["provider"] != "ollama":      # локальный режим: облако не используем
                continue
            if stt and e["provider"] not in P.STT_PROVIDERS:
                continue
            if need_vision and not (e["vision_model"] if "vision_model" in e else P.PROVIDERS[e["provider"]]["vision"]):
                skipped.append(f"{label(e)}: {self._tr('no_vision')}")
                continue
            if not stt and e["key"] in self.dead:
                skipped.append(f"{label(e)}: {self._tr('rejected')}")
                continue
            until = self.cool.get(("stt", e["key"]) if stt else e["key"], 0)
            if need_vision:
                until = max(until, self.cool.get(("vision", e["key"]), 0))
            if until > now:
                cooling.append((until, e))
                skipped.append(f"{label(e)}: {self._tr('pause', s=int(until - now))}")
                continue
            res.append(e)
        strat = self.cfg.data.get("strategy", "fast")
        if stt:
            res.sort(key=lambda e: 0 if e["provider"] == "groq" else 1)
        elif strat == "fast":
            res.sort(key=self._lat)
        elif strat == "balance" and res:
            with self.lock:
                k = self.rr % len(res)
                self.rr += 1
            res = res[k:] + res[:k]
        if not res and cooling:
            # крайний случай: пробуем ключи на паузе, ближайшие к освобождению — первыми
            res = [e for _, e in sorted(cooling, key=lambda x: x[0])]
        self.skipped = skipped
        return res

    PRIOR = {"groq": 0.8, "cerebras": 0.8, "sambanova": 0.9, "fireworks": 1.0, "together": 1.2, "mistral": 1.6,
             "openai": 1.5, "xai": 1.5, "nvidia": 1.6, "deepseek": 2.5, "gemini": 2.2, "anthropic": 2.0,
             "huggingface": 2.5, "ollama": 3.0, "openrouter": 3.0}

    def _lat(self, e):
        return self.lat.get(e["key"], self.PRIOR.get(e["provider"], 2.0))

    def _penalize(self, e, ex, stt=False, vision=False):
        st, kind = getattr(ex, "status", None), "stt" if stt else ""
        if st == 401:
            secs = 3600
            if not stt:
                self.dead.add(e["key"])
        elif st == 403:                     # не тот регион, нет доступа к модели: сам ключ может быть годным
            secs = 600
        elif st == 429:
            secs = max(30, min(getattr(ex, "retry_after", None) or 60, 600))
        elif st in (400, 404):
            secs = 300
            if vision:
                kind = "vision"             # не подошла картинка или модель для неё: для текста ключ остаётся
        else:
            secs = 15   # 5xx / сеть: временно, скоро попробуем снова
        self.cool[(kind, e["key"]) if kind else e["key"]] = time.time() + secs

    def _alt_models(self, e, vision=False):
        """Соседние модели того же ключа: у них свои лимиты, это увеличивает запас запросов."""
        try:
            if e["key"] not in self._models:
                self._models[e["key"]] = P.list_models(e)
            ranked = P.rank_models(e["provider"], self._models[e["key"]], vision=vision)
        except Exception:
            return []
        return [m for m in ranked if m not in (e.get("model"), e.get("vision_model"))][:3]

    def _call(self, e, fn, fast=False, vision=False):
        """Один ключ: чинит устаревшую модель, повторяет при перегрузке, пробует соседние модели.
        Лимит (429) и таймаут — сразу следующий ключ. fast=True (распознавание речи): без повторов и пауз."""
        if fast:
            return fn(e)
        try:
            return fn(e)
        except P.ProviderError as ex:
            st = ex.status
            if st in (400, 404) and "model" in str(ex).lower():
                fixed = False
                try:
                    fixed = P.ensure_models(e)[0]
                except Exception:
                    pass
                if fixed:
                    self.cfg.save()
                    return fn(e)
                raise
            if not (st in (500, 502, 503) or st is None and ex.network and not ex.timeout):
                raise
            time.sleep(min(ex.retry_after or 1.5, 5))
            try:
                return fn(e)
            except P.ProviderError as ex2:
                if ex2.status in (429, 500, 502, 503):
                    out = self._neighbours(e, fn, vision)
                    if out is not None:
                        return out
                raise

    def _neighbours(self, e, fn, vision):
        """Соседние модели того же ключа; ни одна не ответила — None."""
        for m in self._alt_models(e, vision):
            e2 = dict(e, model=m, vision_model=m if vision or P.is_vision(e["provider"], m) else e.get("vision_model", ""))
            try:
                return fn(e2)
            except P.ProviderError as ex:
                if ex.timeout:
                    return None
        return None

    def _limited(self, e, ex, fn, vision):
        """Других ключей не осталось: у соседних моделей свои лимиты, а короткую паузу можно переждать."""
        out = self._neighbours(e, fn, vision)
        if out is not None:
            return out
        wait = ex.retry_after or 1.5
        if wait > 5:
            return None
        time.sleep(wait)
        try:
            return fn(e)
        except P.ProviderError:
            return None

    def _run(self, entries, fn, what, stt=False, vision=False):
        errors, limited, offline = [], [], True
        for e in entries:
            try:
                t0 = time.time()
                out = self._call(e, fn, fast=stt, vision=vision)
                if not stt:
                    dt = time.time() - t0
                    old = self.lat.get(e["key"])
                    self.lat[e["key"]] = dt if old is None else 0.7 * old + 0.3 * dt
                self.last = label(e)
                return e, out
            except Exception as ex:  # любая ошибка -> следующий ключ
                msg = str(ex).replace(e["key"], "***")
                self._penalize(e, ex, stt, vision)
                offline = offline and getattr(ex, "network", False)
                if getattr(ex, "status", None) == 429:
                    limited.append((e, ex))
                errors.append(f"{label(e)}: {msg[:160]}")
        for e, ex in [] if stt else limited:
            out = self._limited(e, ex, fn, vision)
            if out is not None:
                self.last = label(e)
                return e, out
        extra = "; " + self._tr("skipped", x=" | ".join(self.skipped)) if self.skipped else ""
        if not errors:
            raise P.ProviderError(self._tr("no_keys", what=what) + extra, code="no_keys")
        raise P.ProviderError(self._tr("all_failed", what=what, x=" | ".join(errors)) + extra, network=offline, code="all_failed")

    @staticmethod
    def _complete(e, *args, **kw):
        out = P.complete(e, *args, **kw)
        if not (out or "").strip():         # пустой ответ — тоже отказ: пусть попробует следующий ключ
            raise P.ProviderError(P.tr("empty"))
        return out

    def chat(self, messages, image=None, json_mode=True, max_tokens=None):
        """max_tokens — предел длины ответа; сборщику приложений нужен большой, иначе код обрывается на середине."""
        if self.cfg.data.get("local_mode") and not any(
                e.get("provider") == "ollama" and e.get("enabled", True) for e in self.cfg.data["keys"]):
            raise P.ProviderError(self._tr("local_unset"), code="local_unset")
        entries = self._entries(need_vision=bool(image))
        return self._run(entries, lambda e: self._complete(e, messages, image, json_mode, max_tokens=max_tokens), "chat", vision=bool(image))

    def transcribe(self, wav, language=None, prompt=None, hint=None):
        """language=None или "auto" — язык определяет распознавание, hint — какой вероятнее."""
        c = self.cfg.data
        if c.get("local_stt"):
            try:
                out = localstt.transcribe(wav, language, prompt)
                self.last = self._tr("here")
                return out
            except Exception as ex:
                if c.get("local_mode") or not self._entries(stt=True):
                    raise P.ProviderError(self._tr("local_stt", x=ex)) from ex
                # иначе — запасной вариант в облаке
        entries = self._entries(stt=True)
        if not entries:
            raise P.ProviderError(self._tr("no_stt"), code="no_stt")
        return self._run(entries, lambda e: P.transcribe(e, wav, language, prompt, hint=hint), "stt", stt=True)[1]
