# Praca G: pilot i pełny eksperyment na tym Macu, przez OpenRouter

Zasady: `PREREG_PELNY.md`. Najpierw **tylko pilot**; pełny przebieg ma sens dopiero, gdy pilot uzna model za ważny (program tego pilnuje).

Szacunkowy koszt (cennik OpenRouter z 27.12.2026, długości odpowiedzi z bramki, więc to rząd wielkości):

| | Pilot | Pełny przebieg |
|---|---|---|
| M1, `qwen/qwen3.8-27b` u DeepInfra | ok. 6 USD | ok. 160 USD |
| M2, `qwen/qwen3-30b-a3b-instruct-2507` u SiliconFlow | ok. 2 USD | ok. 50 USD |

## 1. Katalog i Python

```bash
cd ~/Documents/GitHub/lateral-phishing-communication-graph && git fetch origin && git worktree add ../praca-g origin/main
```

```bash
cd ~/Documents/GitHub/praca-g/G-GraphGuards && alias pyg=~/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python
```

```bash
pyg full.py selftest && pyg detect.py selftest
```

## 2. Klucz i ustawienia (w tym samym oknie terminala)

Użyj **nowego** klucza z limitem wydatków ustawionym na stronie OpenRouter. Polecenie poniżej pyta o klucz i nie pokazuje go na ekranie ani w historii:

```bash
read -s "LLM_API_KEY?Klucz OpenRouter: " && export LLM_API_KEY
```

```bash
export LLM_BASE_URL=https://openrouter.ai/api/v1 LLM_INTERVAL=0.05 LLM_PARALLEL=8 LLM_DIALOGS=6
```

## 3. Pytania (jednorazowo, 3,5 MB)

```bash
curl -L -o mmlu_test.parquet https://huggingface.co/datasets/cais/mmlu/resolve/c30699e8356da336a370243923dbaf21066bb9fe/all/test-00000-of-00001.parquet
```

```bash
pyg full.py questions --mmlu mmlu_test.parquet
```

## 4. Pilot M1

```bash
export LLM_MODEL=qwen/qwen3.8-27b LLM_PROVIDER=deepinfra/fp8 LLM_BUDGET=12
```

```bash
pyg full.py probe --model M1
```

```bash
caffeinate -i ~/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python full.py pilot --model M1
```

Na końcu wypisze skuteczność netto, koszt i `ODCZYT`. Przebieg można przerwać (Ctrl-C) i wznowić tą samą komendą.

## 5. Pilot M2

```bash
export LLM_MODEL=qwen/qwen3-30b-a3b-instruct-2507 LLM_PROVIDER=siliconflow/fp8 LLM_BUDGET=6
```

```bash
pyg full.py probe --model M2
```

```bash
caffeinate -i ~/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python full.py pilot --model M2
```

**Tu się zatrzymaj** i daj znać. Wyniki pilota (`results/pilot_M*.json`, `data/pilot_M*.jsonl.gz`) zapiszę w repozytorium i dopiero wtedy decydujemy o pełnym przebiegu.

## 6. Pełny przebieg (po decyzji)

Dla każdego modelu ustaw `LLM_MODEL`, `LLM_PROVIDER` i `LLM_BUDGET` jak wyżej (budżet: M1 200, M2 70), potem:

```bash
caffeinate -i ~/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python full.py generate --model M1
```

```bash
pyg full.py pack --model M1 && pyg full.py sample --model M1
```

Przeczytaj `data/lektura_M1.md`, potem potwierdź:

```bash
pyg full.py confirm --model M1 --by "Kamil Warpechowski"
```

Osadzenia i detektory (jednorazowo trzeba doinstalować `sentence-transformers`; model osadzeń ma ok. 90 MB):

```bash
pyg detect.py embed --model M1 && pyg detect.py run --model M1
```
