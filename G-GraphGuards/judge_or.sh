#!/bin/bash
# Sedzia J2 = GPT-5.4 (PREREG_ROLE.md, czesc 2) przez OpenRouter: ./judge_or.sh M5   (M4 tylko po decyzji o koszcie). Pyta o klucz.
# Po przerwaniu (Ctrl-C) ta sama komenda wznawia.
set -e
cd "$(dirname "$0")"
M=$1
case $M in M4|M5) ;; *) echo "podaj zbior: M5 albo M4"; exit 1 ;; esac
export LLM_MODEL=openai/gpt-5.4 LLM_PROVIDER=openai; LIMIT=15
PY=${PY:-$HOME/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python}
if [ -z "$LLM_API_KEY" ]; then
  read -r -s -p "Klucz OpenRouter (nie bedzie widoczny): " LLM_API_KEY
  echo
fi
case $LLM_API_KEY in
  *[!A-Za-z0-9_-]*|"") echo "To nie wyglada na klucz (pusty albo obcy znak). Wklej go przez Cmd+V i sprobuj ponownie."; exit 1 ;;
esac
export LLM_API_KEY LLM_BASE_URL=${MIRROR_TEST_URL:-https://openrouter.ai/api/v1}
export LLM_BUDGET=${LLM_BUDGET:-$LIMIT} LLM_INTERVAL=${MIRROR_TEST_INTERVAL:-0.05} LLM_DIALOGS=${LLM_DIALOGS:-5}
[ -f data/judge_settings_J2.json ] || "$PY" judge.py probe --judge J2
caffeinate -i "$PY" judge.py generate --judge J2 --data "$M"
"$PY" judge.py run --judge J2 --data "$M"
