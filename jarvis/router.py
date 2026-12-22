"""Пул ключей: ротация, автопереключение при лимитах и ошибках."""
import threading
import time

from . import localstt
from . import providers as P


def label(e):
    return f"{P.PROVIDERS[e['provider']]['label']} …{e['key'][-4:]}"


class Router:
    def __init__(self, cfg):
        self.cfg = cfg
        self.cool = {}        # ключ (или ("stt", ключ)) -> время, до которого не используем
        self.dead = set()     # ключи, отклонённые сервисом (401/403)
        self.rr = 0
        self.lat = {}         # средняя задержка ответа по ключам (для стратегии «самый быстрый»)
        self._models = {}
        self.lock = threading.Lock()
        self.last = ""
        self.skipped = []

    def reset(self, key):
        """Сбросить паузы и «мёртвый» статус ключа (после удачной проверки)."""
        self.cool.pop(key, None)
        self.cool.pop(("stt", key), None)
        self.dead.discard(key)

    def _entries(self, need_vision=False, stt=False):
        now = time.time()
        res, cooling, skipped = [], [], []
        local_only = self.cfg.data.get("local_mode") and not stt
        for e in self.cfg.data["keys"]:
            if not e.get("enabled", True) or not e.get("key"):
                continue
            if local_only and e["provider"] != "ollama":      # локальный режим: облако не используем
                continue
            if stt and e["provider"] not in P.STT_PROVIDERS:
                continue
            if need_vision and not (e["vision_model"] if "vision_model" in e else P.PROVIDERS[e["provider"]]["vision"]):
                skipped.append(f"{label(e)}: нет vision-модели")
                continue
            if not stt and e["key"] in self.dead:
                skipped.append(f"{label(e)}: ключ отклонён сервисом (401/403)")
                continue
            until = self.cool.get(("stt", e["key"]) if stt else e["key"], 0)
            if until > now:
                cooling.append((until, e))
                skipped.append(f"{label(e)}: пауза {int(until - now)} с")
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

    def _penalize(self, e, ex, stt=False):
        st = getattr(ex, "status", None)
        if st in (401, 403):
            secs = 3600
            if not stt:
                self.dead.add(e["key"])
        elif st == 429:
            secs = max(30, min(getattr(ex, "retry_after", None) or 60, 600))
        elif st in (400, 404):
            secs = 300
        else:
            secs = 15   # 5xx / сеть: временно, скоро попробуем снова
        self.cool[("stt", e["key"]) if stt else e["key"]] = time.time() + secs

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
        """Один ключ: чинит устаревшую модель, повторяет при перегрузке/лимите, пробует соседние модели.
        fast=True (распознавание речи): без повторов и пауз — сразу следующий ключ."""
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
            busy = st in (500, 502, 503, 504) or (st is None and str(ex).startswith("сеть"))
            if not (busy or st == 429):
                raise
            time.sleep(min(ex.retry_after or 1.5, 5))
            try:
                return fn(e)
            except P.ProviderError as ex2:
                if ex2.status in (429, 500, 502, 503, 504):
                    for m in self._alt_models(e, vision):
                        e2 = dict(e, model=m, vision_model=m) if vision else dict(
                            e, model=m, vision_model=m if P.is_vision(e["provider"], m) else e.get("vision_model", ""))
                        try:
                            return fn(e2)
                        except P.ProviderError:
                            continue
                raise

    def _run(self, entries, fn, what, stt=False, vision=False):
        errors = []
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
                self._penalize(e, ex, stt)
                errors.append(f"{label(e)}: {msg[:160]}")
        extra = ("; пропущены: " + " | ".join(self.skipped)) if self.skipped else ""
        if not errors:
            raise P.ProviderError(f"{what}: нет доступных ключей{extra}")
        raise P.ProviderError(f"{what}: все ключи не сработали — " + " | ".join(errors) + extra)

    def chat(self, messages, image=None, json_mode=True, max_tokens=None):
        """max_tokens — предел длины ответа; сборщику приложений нужен большой, иначе код обрывается на середине."""
        if self.cfg.data.get("local_mode") and not any(
                e.get("provider") == "ollama" and e.get("enabled", True) for e in self.cfg.data["keys"]):
            raise P.ProviderError("включён локальный режим, но модель Ollama не настроена: "
                                  "вкладка «Ключи» -> «Определить и настроить»")
        entries = self._entries(need_vision=bool(image))
        return self._run(entries, lambda e: P.complete(e, messages, image, json_mode, max_tokens=max_tokens), "chat", vision=bool(image))

    def transcribe(self, wav, language=None, prompt=None):
        c = self.cfg.data
        if c.get("local_stt"):
            try:
                out = localstt.transcribe(wav, language, prompt)
                self.last = "локально (faster-whisper)"
                return out
            except Exception as ex:
                if c.get("local_mode") or not self._entries(stt=True):
                    raise P.ProviderError(f"локальное распознавание речи не сработало: {ex}. "
                                      "Чтобы временно использовать облако, снимите флажок «Распознавание речи на этом ПК» (вкладка «Ключи»)")
                # иначе — запасной вариант в облаке
        entries = self._entries(stt=True)
        if not entries:
            raise P.ProviderError("для распознавания речи нужен ключ Groq, OpenAI или Gemini")
        return self._run(entries, lambda e: P.transcribe(e, wav, language, prompt), "stt", stt=True)[1]
