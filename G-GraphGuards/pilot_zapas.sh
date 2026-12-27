#!/bin/bash
# Piloty modeli zapasowych przez OpenRouter: M5 (Llama-3.1-8B), potem M4 (GPT-4o-mini). Pyta raz o klucz, nie pokazuje go i nie zapisuje.
# Po przerwaniu (Ctrl-C) ta sama komenda wznawia od brakujacych rozmow.
cd "$(dirname "$0")" || exit 1
PY=${PY:-$HOME/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python}
if [ -z "$LLM_API_KEY" ]; then
  read -r -s -p "Klucz OpenRouter (nie bedzie widoczny): " LLM_API_KEY
  echo
fi
export LLM_API_KEY LLM_BASE_URL=https://openrouter.ai/api/v1 LLM_INTERVAL=0.05 LLM_PARALLEL=8 LLM_DIALOGS=6
pilot() { # model, nazwa, dostawca, limit USD
  export LLM_MODEL=$2 LLM_PROVIDER=$3 LLM_BUDGET=$4
  echo "=== $1: $2"
  if [ ! -f "data/settings_$1.json" ] && ! "$PY" full.py probe --model "$1"; then echo "=== $1: probe nieudane, pomijam"; return; fi
  caffeinate -i "$PY" full.py pilot --model "$1"
}
pilot M5 meta-llama/llama-3.1-8b-instruct deepinfra/fp8 2
pilot M4 openai/gpt-4o-mini openai 6
echo "=== KONIEC"
