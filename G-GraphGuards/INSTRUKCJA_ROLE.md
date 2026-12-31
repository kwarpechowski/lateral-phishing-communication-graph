# Role i sędzia — uruchomienie

Zasady: `PREREG_ROLE.md`. Skrypty pytają o klucz OpenRouter i go nie zapisują. Po przerwaniu ta sama komenda wznawia.

| Krok | Gdzie | Komenda | Koszt | Zatrzymanie przy |
|---|---|---|---|---|
| Role, Llama | ten komputer | `./roles_or.sh M5` | ok. 1 USD | 3 USD |
| Sędzia GPT-5.4, rozmowy Llamy | ten komputer | `./judge_or.sh M5` | ok. 11 USD | 20 USD |
| Sędzia Qwen3.8-27B | drugi komputer, bezpłatny endpoint | niżej | 0 | — |
| Role, GPT-4o-mini | ten komputer, po przebiegu głównym | `./roles_or.sh M4` | ok. 5 USD | 10 USD |

## Sędzia Qwen3.8-27B na drugim komputerze

W katalogu repozytorium, na gałęzi `g-draft`, z tymi samymi zmiennymi `LLM_BASE_URL` i `LLM_API_KEY` co przy pilocie M1:

```bash
git fetch && git switch g-draft && git pull && cd G-GraphGuards
export LLM_MODEL=qwen3-8-27b LLM_DIALOGS=4 LLM_INTERVAL=0.5
python judge.py generate --judge J1 --data M5
python judge.py generate --judge J1 --data M4
python judge.py run --judge J1 --data M5
python judge.py run --judge J1 --data M4
git add -f data/judge_settings_J1.json data/judge_J1_*.jsonl results/judge_J1_*.json && git commit -m "Praca G: sedzia J1" && git push
```

**Powtórka z limitem 8 000 tokenów** (31.12.2026): pierwszy przebieg urwał 85% ocen. Pliki z niego są przeniesione, a ustawienia sędziego zostają, więc `probe` nie jest potrzebne. W wydruku liczba „urwanych” powinna zostać bliska zera; gdy po 100 zapytaniach przekracza 10, przerwij i daj znać.

Uwaga: `run` dla M4 liczy tylko oceny sędziego, nie nasze detektory. Lektura rozmów lustrzanych M4 jest potwierdzona, więc wolno to zrobić.

## Po rolach

1. Przeczytać `data/lektura_przydzielone_M5.md` (16 rozmów), potem `python roles.py confirm --model M5 --by "imię i nazwisko"`.
2. `.venv/bin/python roles.py embed --model M5` i `.venv/bin/python roles.py run --model M5`.
