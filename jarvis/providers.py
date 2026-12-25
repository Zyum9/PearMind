"""Клиенты LLM-сервисов: Gemini, Groq, Mistral, OpenRouter, Cerebras, OpenAI, Anthropic, xAI, DeepSeek, NVIDIA,
SambaNova, Together, Fireworks, Hugging Face и локальный Ollama."""
import base64
import re

import requests

from .langs import LANGUAGES, pick

NAME_HINT = "PearMind"      # имя помощника для подсказки распознаванию речи (ставит интерфейс)
LANG = lambda: "ru"         # язык сообщений: здесь настроек нет, его подставляет Router

STR = {
    "network": {"ru": "сеть: {e}", "en": "network: {e}", "it": "rete: {e}"},
    "timeout": {"ru": "сервис не ответил за {s} с", "en": "the service did not answer within {s} s", "it": "il servizio non ha risposto entro {s} s"},
    "empty": {"ru": "пустой ответ", "en": "empty reply", "it": "risposta vuota"},
    "reply": {"ru": "ответ модели: {e}", "en": "model reply: {e}", "it": "risposta del modello: {e}"},
    "no_vision": {"ru": "у этого ключа нет модели с поддержкой изображений", "en": "this key has no model that understands images",
                  "it": "questa chiave non ha un modello che capisce le immagini"},
    "no_model": {"ru": "у этого ключа не выбрана модель", "en": "no model is selected for this key", "it": "nessun modello scelto per questa chiave"},
    "no_speech": {"ru": "этот сервис не распознаёт речь", "en": "this service does not recognise speech", "it": "questo servizio non riconosce il parlato"},
}


def tr(key, **kw):
    s = pick("providers." + key, STR[key], LANG())
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return s


class ProviderError(Exception):
    """code — причина для программы: mic, local_unset, no_stt, no_keys, all_failed, other. Текст — для человека, на его языке."""

    def __init__(self, message, status=None, retry_after=None, network=False, timeout=False, code="other"):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after
        self.network = network or timeout   # до сервиса не достучались
        self.timeout = timeout              # ждали и не дождались: сразу повторять бессмысленно
        self.code = code


PROVIDERS = {
    "gemini": {
        "label": "Google Gemini", "kind": "gemini",
        "base": "https://generativelanguage.googleapis.com/v1beta",
        "model": "gemini-flash-latest", "vision": "gemini-flash-latest",
        "url": "https://aistudio.google.com/apikey",
    },
    "groq": {
        "label": "Groq", "kind": "openai", "base": "https://api.groq.com/openai/v1",
        "model": "llama-3.3-70b-versatile", "vision": "meta-llama/llama-4-scout-17b-16e-instruct",
        "url": "https://console.groq.com/keys",
    },
    "mistral": {
        "label": "Mistral", "kind": "openai", "base": "https://api.mistral.ai/v1",
        "model": "mistral-small-latest", "vision": "mistral-small-latest",
        "url": "https://console.mistral.ai/api-keys",
    },
    "openrouter": {
        "label": "OpenRouter", "kind": "openai", "base": "https://openrouter.ai/api/v1",
        "model": "meta-llama/llama-3.3-70b-instruct:free", "vision": "",
        "url": "https://openrouter.ai/keys",
    },
    "cerebras": {
        "label": "Cerebras", "kind": "openai", "base": "https://api.cerebras.ai/v1",
        "model": "llama-3.3-70b", "vision": "",
        "url": "https://cloud.cerebras.ai",
    },
    "openai": {
        "label": "OpenAI", "kind": "openai", "base": "https://api.openai.com/v1",
        "model": "gpt-4o-mini", "vision": "gpt-4o-mini",
        "url": "https://platform.openai.com/api-keys",
    },
    "anthropic": {
        "label": "Anthropic", "kind": "anthropic", "base": "https://api.anthropic.com/v1",
        "model": "claude-haiku-4-5-20251001", "vision": "claude-haiku-4-5-20251001",
        "url": "https://console.anthropic.com/settings/keys",
    },
    "xai": {
        "label": "xAI (Grok)", "kind": "openai", "base": "https://api.x.ai/v1",
        "model": "grok-4-fast", "vision": "", "url": "https://console.x.ai",
    },
    "deepseek": {
        "label": "DeepSeek", "kind": "openai", "base": "https://api.deepseek.com/v1",
        "model": "deepseek-chat", "vision": "", "url": "https://platform.deepseek.com/api_keys",
    },
    "sambanova": {
        "label": "SambaNova", "kind": "openai", "base": "https://api.sambanova.ai/v1",
        "model": "Meta-Llama-3.3-70B-Instruct", "vision": "", "url": "https://cloud.sambanova.ai/apis",
    },
    "nvidia": {
        "label": "NVIDIA NIM", "kind": "openai", "base": "https://integrate.api.nvidia.com/v1",
        "model": "meta/llama-3.3-70b-instruct", "vision": "", "url": "https://build.nvidia.com",
    },
    "together": {
        "label": "Together AI", "kind": "openai", "base": "https://api.together.xyz/v1",
        "model": "meta-llama/Llama-3.3-70B-Instruct-Turbo", "vision": "",
        "url": "https://api.together.ai/settings/api-keys",
    },
    "fireworks": {
        "label": "Fireworks AI", "kind": "openai", "base": "https://api.fireworks.ai/inference/v1",
        "model": "accounts/fireworks/models/llama-v3p3-70b-instruct", "vision": "",
        "url": "https://fireworks.ai/account/api-keys",
    },
    "huggingface": {
        "label": "Hugging Face", "kind": "openai", "base": "https://router.huggingface.co/v1",
        "model": "meta-llama/Llama-3.3-70B-Instruct", "vision": "", "url": "https://huggingface.co/settings/tokens",
    },
    "ollama": {
        "label": "Ollama (локально)", "kind": "ollama", "base": "http://127.0.0.1:11434/v1", "local": True,
        "model": "", "vision": "", "url": "https://ollama.com/download",
    },
}

STT_PROVIDERS = {"groq", "openai", "gemini"}


def detect_provider(key):
    """Подсказка по префиксу ключа (может ошибаться — в GUI сервис можно поменять)."""
    k = key.strip()
    if k.startswith("gsk_"):
        return "groq"
    if k.startswith("sk-ant-"):
        return "anthropic"
    if k.startswith("sk-or-"):
        return "openrouter"
    if k.startswith("csk-"):
        return "cerebras"
    if k.startswith("AIza") or k.startswith("AQ."):
        return "gemini"
    if k.startswith("mstrl_"):
        return "mistral"
    if k.startswith("xai-"):
        return "xai"
    if k.startswith("nvapi-"):
        return "nvidia"
    if k.startswith("fw_"):
        return "fireworks"
    if k.startswith("hf_"):
        return "huggingface"
    if k.startswith("tgp_v1_"):
        return "together"
    if k.startswith("sk-"):
        return "openai"
    return None


def provider_from_label(label):
    l = (label or "").strip().lower()
    if not l:
        return None
    alias = {"google": "gemini", "claude": "anthropic", "chatgpt": "openai", "gpt": "openai", "grok": "xai",
             "hugging face": "huggingface", "hf": "huggingface", "nim": "nvidia", "together ai": "together",
             "fireworks ai": "fireworks", "sambanova cloud": "sambanova"}
    if l in alias:
        return alias[l]
    for pid, p in PROVIDERS.items():
        if l == pid or l in p["label"].lower() or pid in l:
            return pid
    for a, pid in alias.items():
        if a in l:
            return pid
    return None


_LABEL_ONLY = re.compile(r"^\s*([A-Za-zА-Яа-я][\w .\-]{0,30}?)\s*[:=]\s*$")
_LABEL_KEY = re.compile(r"^\s*([A-Za-zА-Яа-я][\w .\-]{0,30}?)\s*[:=]\s*(\S{12,})\s*$")
_BARE_KEY = re.compile(r"^\s*(\S{12,})\s*$")


def parse_keys_text(text):
    """Разбирает вставленный текст: «Groq: ключ», «Groq:\\nключ» или просто ключи."""
    out, pending = [], None
    for line in text.splitlines():
        if not line.strip():
            continue
        if line.strip().lower() in ("ollama", "ollama local", "ollama (локально)"):
            out.append(("ollama", "ollama"))        # локальной модели ключ не нужен
            pending = None
            continue
        m = _LABEL_KEY.match(line)
        if m:
            out.append((provider_from_label(m.group(1)) or detect_provider(m.group(2)), m.group(2)))
            pending = None
            continue
        m = _LABEL_ONLY.match(line)
        if m:
            pending = m.group(1)
            continue
        m = _BARE_KEY.match(line)
        if m:
            key = m.group(1)
            out.append((provider_from_label(pending) or detect_provider(key), key))
            pending = None
    return out


def new_entry(provider, key):
    p = PROVIDERS[provider]
    return {"provider": provider, "key": key.strip(), "model": p["model"],
            "vision_model": p["vision"], "enabled": True}


# ---------- HTTP ----------

def _err_text(r):
    try:
        j = r.json()
        err = j.get("error", j) if isinstance(j, dict) else j
        msg = err.get("message") if isinstance(err, dict) else str(err)
        msg = msg or str(err)
    except Exception:
        msg = r.text or ""
    return " ".join(str(msg).split())[:220]


def _check(r):
    if r.status_code >= 400:
        ra = r.headers.get("retry-after")
        try:
            ra = float(ra) if ra else None
        except ValueError:
            ra = None
        raise ProviderError(f"HTTP {r.status_code}: {_err_text(r)}", r.status_code, ra)
    return r


def _error_text(r):
    """Понятный текст из ответа сервера: сообщение об ошибке, а не сырой JSON."""
    try:
        d = r.json()
        err = d.get("error") if isinstance(d, dict) else None
        if isinstance(err, dict):
            return str(err.get("message") or err)[:300]
        if err:
            return str(err)[:300]
    except ValueError:
        pass
    return (r.text or tr("empty"))[:300]


def _net_error(e, timeout):
    if isinstance(e, getattr(requests, "Timeout", ())):
        return ProviderError(tr("timeout", s=timeout), timeout=True)
    return ProviderError(tr("network", e=e.__class__.__name__), network=True)


def _post(url, headers, payload=None, timeout=60, files=None, data=None):
    try:
        if files is not None:
            r = requests.post(url, headers=headers, files=files, data=data, timeout=timeout)
        else:
            r = requests.post(url, headers=headers, json=payload, timeout=timeout)
    except requests.RequestException as e:
        raise _net_error(e, timeout) from e
    return _check(r)


def _get(url, headers, timeout=30):
    try:
        r = requests.get(url, headers=headers, timeout=timeout)
    except requests.RequestException as e:
        raise _net_error(e, timeout) from e
    return _check(r)


# ---------- чат ----------

def _prepare(messages):
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    turns = []
    for m in messages:
        if m["role"] == "system":
            continue
        if turns and turns[-1]["role"] == m["role"]:
            turns[-1]["content"] += "\n\n" + m["content"]
        else:
            turns.append({"role": m["role"], "content": m["content"]})
    if not turns or turns[0]["role"] != "user":
        turns.insert(0, {"role": "user", "content": "(start of conversation)"})
    return system, turns


_REASONING = re.compile(r"(?:gpt-[5-9]|gpt-\d\d|o\d)", re.I)


def _reasoning_limits(payload):
    """GPT-5 и новее: своя temperature запрещена, а в лимит входят и «размышления» — короткого не хватило бы на ответ."""
    payload.pop("temperature", None)
    payload["max_completion_tokens"] = max(4096, payload["max_completion_tokens"])


def _openai(entry, p, model, system, turns, image, json_mode, timeout, max_tokens=None):
    msgs = [{"role": "system", "content": system}] if system else []
    for i, t in enumerate(turns):
        content = t["content"]
        if image and i == len(turns) - 1 and t["role"] == "user":
            content = [{"type": "text", "text": content},
                       {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + image}}]
        msgs.append({"role": t["role"], "content": content})
    payload = {"model": model, "messages": msgs, "temperature": 0.6, "max_tokens": max_tokens or 1500}
    if entry["provider"] == "openai":       # новое имя лимита понимают все модели OpenAI, старое — уже нет
        payload["max_completion_tokens"] = payload.pop("max_tokens")
        if _REASONING.match(model):
            _reasoning_limits(payload)
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    headers = {"Authorization": "Bearer " + entry["key"]}
    url = p["base"] + "/chat/completions"
    while True:
        try:
            r = _post(url, headers, payload, timeout)
            break
        except ProviderError as e:          # сервис сам говорит, что ему мешает; каждую правку делаем один раз
            text = str(e)
            if e.status != 400:
                raise
            if "max_completion_tokens" in text and "max_tokens" in payload:
                payload["max_completion_tokens"] = payload.pop("max_tokens")
                _reasoning_limits(payload)
            elif "temperature" in text and "temperature" in payload:
                payload.pop("temperature")
            elif "response_format" in payload:
                payload.pop("response_format")
            else:
                raise
    try:
        content = r.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError):
        raise ProviderError(tr("reply", e=_error_text(r))) from None
    if isinstance(content, list):
        content = "".join(c.get("text", "") for c in content if isinstance(c, dict))
    return content or ""


def ollama_options(max_tokens=None):
    """Размер контекста задаём явно: по умолчанию Ollama берёт 4096 токенов и молча обрезает начало диалога."""
    n = max_tokens or 1500
    return {"temperature": 0.6, "num_predict": n, "num_ctx": 8192 if n <= 2000 else 16384}


def _ollama(entry, p, model, system, turns, image, json_mode, timeout, max_tokens=None):
    """Родной интерфейс Ollama: в отличие от совместимого с OpenAI позволяет задать контекст."""
    msgs = [{"role": "system", "content": system}] if system else []
    msgs += [{"role": t["role"], "content": t["content"]} for t in turns]
    if image and msgs[-1]["role"] == "user":
        msgs[-1]["images"] = [image]
    payload = {"model": model, "messages": msgs, "stream": False, "keep_alive": "30m", "options": ollama_options(max_tokens)}
    if json_mode:
        payload["format"] = "json"
    r = _post(p["base"].rsplit("/v1", 1)[0] + "/api/chat", {}, payload, timeout)
    try:
        return r.json()["message"]["content"] or ""
    except (KeyError, TypeError, ValueError):
        raise ProviderError(tr("reply", e=_error_text(r))) from None


def _gemini(entry, p, model, system, turns, image, json_mode, timeout, max_tokens=None):
    contents = []
    for i, t in enumerate(turns):
        parts = [{"text": t["content"]}]
        if image and i == len(turns) - 1 and t["role"] == "user":
            parts.append({"inlineData": {"mimeType": "image/jpeg", "data": image}})
        contents.append({"role": "model" if t["role"] == "assistant" else "user", "parts": parts})
    payload = {"contents": contents,
               "generationConfig": {"temperature": 0.6, "maxOutputTokens": max(4096, (max_tokens or 0) * 2)}}   # часть лимита уходит на «размышления»
    if system:
        payload["systemInstruction"] = {"parts": [{"text": system}]}
    if json_mode:
        payload["generationConfig"]["responseMimeType"] = "application/json"
    r = _post(f"{p['base']}/models/{model}:generateContent",
              {"x-goog-api-key": entry["key"]}, payload, timeout)
    try:
        parts = r.json()["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError, TypeError, ValueError):
        raise ProviderError(tr("empty") + ": " + r.text[:200]) from None
    return "".join(x.get("text", "") for x in parts if not x.get("thought"))


def _anthropic(entry, p, model, system, turns, image, json_mode, timeout, max_tokens=None):
    msgs = []
    for i, t in enumerate(turns):
        content = t["content"]
        if image and i == len(turns) - 1 and t["role"] == "user":
            content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": image}},
                       {"type": "text", "text": t["content"]}]
        msgs.append({"role": t["role"], "content": content})
    payload = {"model": model, "max_tokens": max_tokens or 1500, "messages": msgs}
    if system:
        payload["system"] = system
    r = _post(p["base"] + "/messages",
              {"x-api-key": entry["key"], "anthropic-version": "2023-06-01"}, payload, timeout)
    try:
        return "".join(b.get("text", "") for b in r.json()["content"] if b.get("type") == "text")
    except (KeyError, TypeError, ValueError):
        raise ProviderError(tr("empty") + ": " + r.text[:200]) from None


def complete(entry, messages, image=None, json_mode=True, timeout=None, max_tokens=None):
    """messages: [{'role': 'system'|'user'|'assistant', 'content': str}]; image — base64 JPEG."""
    p = PROVIDERS[entry["provider"]]
    if image:
        model = entry["vision_model"] if "vision_model" in entry else p["vision"]
        if not model:
            raise ProviderError(tr("no_vision"))
    else:
        model = entry.get("model") or p["model"]
    if not model:
        raise ProviderError(tr("no_model"))
    if max_tokens and entry["provider"] == "groq":
        max_tokens = min(max_tokens, 6000)      # у бесплатного Groq лимит токенов в минуту считается вместе с этим числом
    if timeout is None:                         # локальная модель может долго загружаться, длинный код пишется минуты
        timeout = 600 if max_tokens else (240 if p.get("local") else 60)
    system, turns = _prepare(messages)
    fn = {"ollama": _ollama, "openai": _openai, "gemini": _gemini, "anthropic": _anthropic}[p["kind"]]
    return fn(entry, p, model, system, turns, image, json_mode, timeout, max_tokens)


# ---------- распознавание речи ----------

_HEARD = {w for code, v in LANGUAGES.items() for w in (code, v["english"].lower().split()[-1])}      # как Whisper называет язык


def transcribe(entry, wav_bytes, language=None, prompt=None, timeout=60, hint=None):
    """language — язык известен точно; hint — вероятный язык, когда сервис определяет его сам."""
    if language == "auto":
        language = None
    prov = entry["provider"]
    p = PROVIDERS[prov]
    if prov in ("groq", "openai"):
        def call(model, language=language):
            detect = not language and "whisper" in model
            data = {"model": model, "response_format": "verbose_json" if detect else "json", "temperature": "0"}
            if language:
                data["language"] = language
            if prompt:
                data["prompt"] = prompt
            r = _post(p["base"] + "/audio/transcriptions", {"Authorization": "Bearer " + entry["key"]},
                      files={"file": ("audio.wav", wav_bytes, "audio/wav")}, data=data, timeout=timeout)
            out = r.json()
            heard = str(out.get("language") or "").lower()
            if detect and hint and heard and heard not in _HEARD:
                return call(model, hint)    # на коротких фразах сервис иногда слышит валлийский: просим вероятный язык
            return (out.get("text") or "").strip()

        model = entry.get("stt_model") or ("whisper-large-v3-turbo" if prov == "groq" else "whisper-1")
        try:
            return call(model)
        except ProviderError as ex:
            if ex.status in (400, 404) and "model" in str(ex).lower():
                names = [m for m in list_models(entry) if "whisper" in m.lower() or "transcribe" in m.lower()]
                names.sort(key=lambda m: (0 if "turbo" in m else 1, m))
                if names and names[0] != model:
                    entry["stt_model"] = names[0]
                    return call(names[0])
            raise
    if prov == "gemini":
        model = entry.get("model") or p["model"]
        spoken = LANGUAGES.get(language or hint, {}).get("english")
        about = f"The speaker {'speaks' if language else 'most likely speaks'} {spoken}. " if spoken else ""
        text = ("Transcribe this audio verbatim in the language spoken. Output only the spoken words, nothing else. " + about +
                f"The speaker may address an assistant named {NAME_HINT}. If there is no speech, output nothing.")
        payload = {"contents": [{"role": "user", "parts": [
            {"text": text},
            {"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(wav_bytes).decode()}}]}]}
        r = _post(f"{p['base']}/models/{model}:generateContent",
                  {"x-goog-api-key": entry["key"]}, payload, timeout)
        try:
            parts = r.json()["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError, ValueError):
            return ""
        return "".join(x.get("text", "") for x in parts).strip()
    raise ProviderError(tr("no_speech"))


# ---------- список моделей / проверка ключа ----------

def list_models(entry, timeout=30):
    p = PROVIDERS[entry["provider"]]
    if p["kind"] == "gemini":
        r = _get(p["base"] + "/models?pageSize=200", {"x-goog-api-key": entry["key"]}, timeout)
        out = []
        for m in r.json().get("models", []):
            if "generateContent" in m.get("supportedGenerationMethods", []):
                out.append(m["name"].replace("models/", ""))
        return sorted(out)
    if p["kind"] == "anthropic":
        r = _get(p["base"] + "/models?limit=100",
                 {"x-api-key": entry["key"], "anthropic-version": "2023-06-01"}, timeout)
        return sorted(m["id"] for m in r.json().get("data", []))
    r = _get(p["base"] + "/models", {"Authorization": "Bearer " + entry["key"]}, timeout)
    data = r.json()
    items = data.get("data", []) if isinstance(data, dict) else data
    return sorted(m["id"] if isinstance(m, dict) else str(m) for m in items)


# ---------- автоподбор моделей (если модель устарела или недоступна) ----------

_BAD = ("whisper", "guard", "tts", "embed", "moderation", "image", "imagen", "veo", "live", "audio",
        "transcribe", "speech", "playai", "orpheus", "aqa", "robotics", "computer-use", "ocr",
        "dall", "safeguard", "gemma", "rerank")
_PREFS = {
    "groq": ["llama-3.3-70b", "gpt-oss-120b", "llama-4-maverick", "llama-4-scout", "gpt-oss-20b", "qwen", "llama-3.1-8b"],
    "gemini": ["flash-latest", "2.5-flash", "3-flash", "3.0-flash", "2.0-flash", "flash"],
    "mistral": ["mistral-small-latest", "mistral-medium-latest", "mistral-small", "mistral-large-latest", "ministral"],
    "openrouter": [":free"],
    "cerebras": ["llama-3.3-70b", "gpt-oss", "qwen", "llama3.1-8b", "llama"],
    "openai": ["gpt-4o-mini", "gpt-4.1-mini", "gpt-5-mini", "gpt-4o"],
    "anthropic": ["haiku", "sonnet"],
    "xai": ["grok-4-fast", "grok-4", "grok-3-mini", "grok-3", "grok"],
    "deepseek": ["deepseek-chat", "deepseek-v3", "deepseek"],
    "sambanova": ["llama-3.3-70b", "llama-4-maverick", "deepseek-v3", "qwen", "llama"],
    "nvidia": ["llama-3.3-70b", "llama-3.1-70b", "llama-4-maverick", "qwen", "mistral", "llama"],
    "together": ["llama-3.3-70b", "llama-4-maverick", "qwen", "deepseek-v3", "llama"],
    "fireworks": ["llama-v3p3-70b", "llama4-maverick", "qwen", "deepseek-v3", "llama"],
    "huggingface": ["llama-3.3-70b", "qwen", "gpt-oss", "llama", "mistral"],
    "ollama": ["llama3.3", "llama3.2", "qwen3", "qwen2.5", "gemma3", "mistral", "llama3.1", "phi"],
}
_VISION_HINTS = ("vision", "llava", "-vl", "vl:", "vl-", "qwen2.5vl", "minicpm-v", "pixtral", "gemma3", "gemma-3",
                 "llama-4", "llama4", "scout", "maverick", "gpt-4o", "gpt-4.1", "gpt-5", "grok-4", "internvl", "molmo")


def is_vision(provider, model):
    l = model.lower()
    if provider == "groq":
        return any(k in l for k in ("llama-4", "vision", "scout", "maverick", "-vl", "pixtral"))
    if provider == "gemini":
        return True
    if provider == "mistral":
        return any(k in l for k in ("small", "medium", "large", "pixtral"))
    if provider == "openai":
        return any(k in l for k in ("gpt-4o", "gpt-4.1", "gpt-5"))
    if provider == "anthropic":
        return True
    if provider == "ollama" and re.search(r"gemma3n|gemma3:(?:1b|270m)", l):
        return False                        # младшие модели семейства понимают только текст
    if provider in ("xai", "deepseek", "sambanova", "nvidia", "together", "fireworks", "huggingface", "ollama"):
        return any(k in l for k in _VISION_HINTS)
    return False


def rank_models(provider, models, vision=False):
    """Список подходящих для диалога моделей, лучшие первыми."""
    scored = []
    bad = _BAD if provider in ("gemini", "groq") else tuple(b for b in _BAD if b != "gemma")
    for m in models:
        l = m.lower()
        if any(b in l for b in bad):
            continue
        if vision and not is_vision(provider, m):
            continue
        score = 100
        for i, k in enumerate(_PREFS.get(provider, [])):
            if k in l:
                score = i
                break
        if "lite" in l:
            score += 30
        if "preview" in l or "exp" in l:
            score += 20
        scored.append((score, m))
    return [m for _, m in sorted(scored)]


def ensure_models(entry):
    """Сверяет модели ключа со списком сервиса, при необходимости заменяет. -> (изменено, список)."""
    models = list_models(entry)
    p = PROVIDERS[entry["provider"]]
    if not models:                          # пустой список — сбой сервиса, а не повод стирать выбранные модели
        return False, models
    local = entry["provider"] == "ollama"

    def missing(name):                      # Ollama: «mistral» — это «mistral:latest»
        return name not in models and not (local and ":" not in name and name + ":latest" in models)
    changed = False
    cur = entry.get("model") or p["model"]
    if missing(cur):
        ranked = rank_models(entry["provider"], models)
        if ranked:
            entry["model"] = ranked[0]
            changed = True
    curv = entry["vision_model"] if "vision_model" in entry else p["vision"]
    if curv:
        if missing(curv):
            ranked = rank_models(entry["provider"], models, vision=True)
            entry["vision_model"] = ranked[0] if ranked else ""
            changed = True
    elif local:                             # вторую модель сами не назначаем: она заняла бы видеопамять
        if entry.get("model") and is_vision("ollama", entry["model"]):
            entry["vision_model"] = entry["model"]
            changed = True
    elif not p["vision"]:
        ranked = rank_models(entry["provider"], models, vision=True)    # у сервиса нет «своей» vision-модели
        if ranked:
            entry["vision_model"] = ranked[0]
            changed = True
    return changed, models
