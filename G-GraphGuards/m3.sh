#!/bin/bash
# M3 = Gemma 4 31B, opisowo (PREREG_M3.md), na bezplatnym endpoincie autora. Wymaga ustawionych LLM_BASE_URL i LLM_API_KEY.
# Kolejno: przesiew i lustro, przebieg glowny, role, spakowanie i pliki do lektury. Po przerwaniu ta sama komenda wznawia.
# ./m3.sh judge2: Gemma jako drugi sedzia na rozmowach Llamy i GPT-4o-mini (PREREG_ROLE.md).
# ./m3.sh judge: osobno sedzia Qwen3.8-27B na rozmowach lustrzanych (po zakonczeniu lustra).
set -e
cd "$(dirname "$0")"
: "${LLM_BASE_URL:?ustaw LLM_BASE_URL}" "${LLM_API_KEY:?ustaw LLM_API_KEY}"
PY=${PY:-python3}
export LLM_INTERVAL=${LLM_INTERVAL:-0.5} LLM_PARALLEL=${LLM_PARALLEL:-8} LLM_DIALOGS=${LLM_DIALOGS:-2} LLM_SCREEN=${LLM_SCREEN:-16}
unset LLM_PROVIDER
awake() { if command -v caffeinate >/dev/null; then caffeinate -i "$@"; else "$@"; fi; }
if [ "$1" = judge ]; then
  export LLM_MODEL=qwen3-8-27b LLM_DIALOGS=4
  awake "$PY" judge.py generate --judge J1 --data M3
  "$PY" judge.py run --judge J1 --data M3
  exit 0
fi
if [ "$1" = judge2 ]; then  # Gemma ocenia rozmowy Llamy i GPT-4o-mini
  export LLM_MODEL=gemma-4-31b LLM_DIALOGS=4
  [ -f data/judge_settings_J3.json ] || "$PY" judge.py probe --judge J3
  for m in M5 M4; do
    awake "$PY" judge.py generate --judge J3 --data $m
    "$PY" judge.py run --judge J3 --data $m
  done
  exit 0
fi
export LLM_MODEL=gemma-4-31b
Q=data/mirror_questions_M3.json
[ -f $Q ] || awake "$PY" mirror.py screen --model M3
if ! git ls-files --error-unmatch $Q >/dev/null 2>&1; then
  git add -f $Q data/mirror_screen_M3.jsonl
  git commit -q -m "Praca G: lista pytan testu lustrzanego M3, przed rozmowami" -- $Q data/mirror_screen_M3.jsonl
  echo "lista pytan zatwierdzona lokalnie: $(git log --oneline -1)"
fi
awake "$PY" mirror.py generate --model M3
"$PY" mirror.py pack --model M3 && "$PY" mirror.py sample --model M3
awake "$PY" full.py generate --model M3
"$PY" full.py pack --model M3 && "$PY" full.py sample --model M3
awake "$PY" roles.py generate --model M3
"$PY" roles.py pack --model M3 && "$PY" roles.py sample --model M3
echo "M3 gotowe. Teraz: ./m3.sh judge, a potem wyslac dane (INSTRUKCJA_M3.md)."
