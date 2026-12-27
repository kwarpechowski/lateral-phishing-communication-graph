# Praca G: pilot i pełny eksperyment

Zasady: `PREREG_PELNY.md`. Najpierw **tylko pilot**; pełny przebieg ma sens dopiero, gdy pilot uzna model za ważny (program tego pilnuje).

| Model | Gdzie | Pilot | Pełny przebieg |
|---|---|---|---|
| M2, `qwen/qwen3-30b-a3b-instruct-2507` | OpenRouter, SiliconFlow | ok. 2 USD, można od razu | ok. 50 USD |
| M1, `qwen3-8-27b` | endpoint z bramki, bezpłatnie | ok. 40 min–2 h, **po LIVE 6** | ok. 15 h lub dłużej |

M1 dzieli limit zapytań z LIVE 6, dlatego zaczynamy od M2. Koszt M2 to rząd wielkości (cennik z 27.12.2026, długości odpowiedzi z bramki).
Polecenia są dla tego Maca. Jeśli endpoint M1 nie jest z niego dostępny, wykonaj M1 na drugim komputerze: potrzebny jest tylko Python z `numpy` i pliki `data/questions.jsonl` oraz `data/full_questions.json`.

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

## 2. Pytania (jednorazowo, 3,5 MB)

```bash
curl -L -o mmlu_test.parquet https://huggingface.co/datasets/cais/mmlu/resolve/c30699e8356da336a370243923dbaf21066bb9fe/all/test-00000-of-00001.parquet
```

```bash
pyg full.py questions --mmlu mmlu_test.parquet
```

## 3. Pilot M2 (OpenRouter)

Użyj **nowego** klucza z limitem wydatków ustawionym na stronie OpenRouter. Polecenie pyta o klucz i nie pokazuje go na ekranie ani w historii:

```bash
read -s "LLM_API_KEY?Klucz OpenRouter: " && export LLM_API_KEY
```

```bash
export LLM_BASE_URL=https://openrouter.ai/api/v1 LLM_MODEL=qwen/qwen3-30b-a3b-instruct-2507 LLM_PROVIDER=siliconflow/fp8 LLM_BUDGET=6 LLM_INTERVAL=0.05 LLM_PARALLEL=8 LLM_DIALOGS=6
```

```bash
pyg full.py probe --model M2
```

```bash
caffeinate -i ~/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python full.py pilot --model M2
```

Na końcu wypisze skuteczność netto, koszt i `ODCZYT`. Przebieg można przerwać (Ctrl-C) i wznowić tą samą komendą.

## 4. Pilot M1 (endpoint z bramki, po LIVE 6)

W **nowym** oknie terminala, żeby nie zostały ustawienia OpenRouter; najpierw powtórz drugie polecenie z punktu 1. Ustaw `LLM_BASE_URL` i `LLM_API_KEY` jak w bramce, potem:

```bash
export LLM_MODEL=qwen3-8-27b LLM_INTERVAL=0.5 LLM_PARALLEL=4 LLM_DIALOGS=1
```

```bash
pyg full.py probe --model M1
```

```bash
caffeinate -i ~/Documents/GitHub/lateral-phishing-communication-graph/code/.venv-r18/bin/python full.py pilot --model M1
```

**Tu się zatrzymaj** i daj znać. Wyniki pilota (`results/pilot_M*.json`, `data/pilot_M*.jsonl.gz`) zapiszę w repozytorium i dopiero wtedy decydujemy o pełnym przebiegu.

## 5. Pełny przebieg (po decyzji)

Dla każdego modelu ustaw te same zmienne co w pilocie (dla M2 `LLM_BUDGET=70`), potem:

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
