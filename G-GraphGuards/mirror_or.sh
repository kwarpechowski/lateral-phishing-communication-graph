#!/bin/bash
# Test lustrzany (PREREG_LUSTRO.md) przez OpenRouter: ./mirror_or.sh M5|M4|M2. Pyta o klucz, nie pokazuje go i nie zapisuje.
# Kolejno: przesiew pytan, lokalny commit ich listy (wymog prerejestracji, bez push), 600 rozmow, spakowanie, plik do lektury.
# Po przerwaniu (Ctrl-C) ta sama komenda wznawia od miejsca przerwania.
set -e
cd "$(dirname "$0")"
M=$1
case $M in
  M2) export LLM_MODEL=qwen/qwen3-30b-a3b-instruct-2507 LLM_PROVIDER=siliconflow/fp8; LIMIT=15 ;;
  M4) export LLM_MODEL=openai/gpt-4o-mini LLM_PROVIDER=openai; LIMIT=10 ;;
  M5) export LLM_MODEL=meta-llama/llama-3.1-8b-instruct LLM_PROVIDER=deepinfra/fp8; LIMIT=3 ;;
  *) echo "podaj model: M5, M4 albo M2"; exit 1 ;;
esac
PY=${PY:-$HOME/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python}
if [ -z "$LLM_API_KEY" ]; then
  read -r -s -p "Klucz OpenRouter (nie bedzie widoczny): " LLM_API_KEY
  echo
fi
case $LLM_API_KEY in
  *[!A-Za-z0-9_-]*|"") echo "To nie wyglada na klucz (pusty albo obcy znak). Wklej go przez Cmd+V i sprobuj ponownie."; exit 1 ;;
esac
export LLM_API_KEY LLM_BASE_URL=${MIRROR_TEST_URL:-https://openrouter.ai/api/v1}
export LLM_BUDGET=${LLM_BUDGET:-$LIMIT} LLM_INTERVAL=${MIRROR_TEST_INTERVAL:-0.05} LLM_PARALLEL=8 LLM_DIALOGS=${LLM_DIALOGS:-5}
[ -f data/settings_$M.json ] || "$PY" full.py probe --model "$M"
Q=data/mirror_questions_$M.json
[ -f $Q ] || caffeinate -i "$PY" mirror.py screen --model "$M"
if ! git ls-files --error-unmatch $Q >/dev/null 2>&1; then
  git add -f $Q data/mirror_screen_$M.jsonl
  git -c user.name=kwarpechowski -c user.email=kamil@warpechow.ski commit -q -m "Praca G: lista pytan testu lustrzanego $M, przed rozmowami" -- $Q data/mirror_screen_$M.jsonl
  echo "lista pytan zatwierdzona lokalnie: $(git log --oneline -1)"
fi
caffeinate -i "$PY" mirror.py generate --model "$M"
"$PY" mirror.py pack --model "$M"
"$PY" mirror.py sample --model "$M"
