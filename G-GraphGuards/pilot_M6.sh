#!/bin/bash
# Pilot M6 (Llama-3.1-70B przez OpenRouter, Amazon Bedrock): opisowy test wielkosci modelu. Pyta o klucz, nie pokazuje go i nie zapisuje.
# Po przerwaniu (Ctrl-C) ta sama komenda wznawia od brakujacych rozmow.
set -e
cd "$(dirname "$0")"
PY=${PY:-$HOME/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python}
if [ -z "$LLM_API_KEY" ]; then
  read -r -s -p "Klucz OpenRouter (nie bedzie widoczny): " LLM_API_KEY
  echo
fi
export LLM_API_KEY LLM_BASE_URL=https://openrouter.ai/api/v1 LLM_MODEL=meta-llama/llama-3.1-70b-instruct LLM_PROVIDER=amazon-bedrock
export LLM_BUDGET=${LLM_BUDGET:-10} LLM_INTERVAL=0.05 LLM_PARALLEL=8 LLM_DIALOGS=${LLM_DIALOGS:-3}
[ -f data/settings_M6.json ] || "$PY" full.py probe --model M6
caffeinate -i "$PY" full.py pilot --model M6
