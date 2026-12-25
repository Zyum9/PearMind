#!/bin/sh
# Окружение голоса: Qwen3-TTS (Apache 2.0) и Whisper для проверки. Один раз на сессию, около 5 ГБ.
set -e
cd "$(dirname "$0")"
command -v uv >/dev/null || pip install -q uv --break-system-packages
[ -d venv ] || uv venv -q -p 3.11 venv
uv pip install -q -p venv/bin/python --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match "torch==2.8.0+cpu" "torchaudio==2.8.0+cpu" qwen-tts==0.1.1 faster-whisper==1.2.1
# Hugging Face иногда отвечает 429: ждём и повторяем
for i in 1 2 3 4 5 6; do
  venv/bin/python -c "
from huggingface_hub import snapshot_download as s
s('Qwen/Qwen3-TTS-12Hz-1.7B-Base'); s('Systran/faster-whisper-small')" && exit 0
  sleep 30
done
exit 1
