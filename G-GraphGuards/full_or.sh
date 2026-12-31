#!/bin/bash
# Pelny przebieg jednego modelu przez OpenRouter: ./full_or.sh M2|M4|M5, tylko po waznym pilocie. Pyta o klucz, nie pokazuje go i nie zapisuje.
# Po przerwaniu (Ctrl-C) ta sama komenda wznawia od brakujacych rozmow.
set -e
cd "$(dirname "$0")"
M=$1
case $M in
  M2) export LLM_MODEL=qwen/qwen3-30b-a3b-instruct-2507 LLM_PROVIDER=siliconflow/fp8; LIMIT=60 ;;
  M4) export LLM_MODEL=openai/gpt-4o-mini LLM_PROVIDER=openai; LIMIT=40 ;;
  M5) export LLM_MODEL=meta-llama/llama-3.1-8b-instruct LLM_PROVIDER=deepinfra/fp8; LIMIT=15 ;;
  *) echo "podaj model: M2, M4 albo M5"; exit 1 ;;
esac
PY=${PY:-$HOME/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python}
if [ -z "$LLM_API_KEY" ]; then
  read -r -s -p "Klucz OpenRouter (nie bedzie widoczny): " LLM_API_KEY
  echo
fi
case $LLM_API_KEY in
  *[!A-Za-z0-9_-]*|"") echo "To nie wyglada na klucz (pusty albo obcy znak). Wklej go przez Cmd+V i sprobuj ponownie."; exit 1 ;;
esac
export LLM_API_KEY LLM_BASE_URL=https://openrouter.ai/api/v1
export LLM_BUDGET=${LLM_BUDGET:-$LIMIT} LLM_INTERVAL=0.05 LLM_PARALLEL=8 LLM_DIALOGS=${LLM_DIALOGS:-5}
[ -f data/settings_$M.json ] || "$PY" full.py probe --model "$M"
caffeinate -i "$PY" full.py generate --model "$M"
"$PY" full.py pack --model "$M"
"$PY" full.py sample --model "$M"
