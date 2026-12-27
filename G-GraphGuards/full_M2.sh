#!/bin/bash
# Pelny przebieg M2 (Qwen3-30B-A3B przez OpenRouter), tylko po waznym pilocie. Pyta o klucz, nie pokazuje go i nigdzie nie zapisuje.
# Po przerwaniu (Ctrl-C) ta sama komenda wznawia od brakujacych rozmow.
set -e
cd "$(dirname "$0")"
PY=${PY:-$HOME/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python}
if [ -z "$LLM_API_KEY" ]; then
  read -r -s -p "Klucz OpenRouter (nie bedzie widoczny): " LLM_API_KEY
  echo
fi
export LLM_API_KEY LLM_BASE_URL=https://openrouter.ai/api/v1 LLM_MODEL=qwen/qwen3-30b-a3b-instruct-2507 LLM_PROVIDER=siliconflow/fp8
export LLM_BUDGET=${LLM_BUDGET:-60} LLM_INTERVAL=0.05 LLM_PARALLEL=8 LLM_DIALOGS=${LLM_DIALOGS:-12}
[ -f data/settings_M2.json ] || "$PY" full.py probe --model M2
caffeinate -i "$PY" full.py generate --model M2
"$PY" full.py pack --model M2
"$PY" full.py sample --model M2
