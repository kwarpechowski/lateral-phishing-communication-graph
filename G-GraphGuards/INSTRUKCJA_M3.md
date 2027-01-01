# Gemma 4 31B (M3) na drugim komputerze

Zasady: `PREREG_M3.md`. Bezpłatnie, ok. 23 godziny. Potrzebne te same `LLM_BASE_URL` i `LLM_API_KEY` co przy pilocie Gemmy oraz Python z `numpy`.

## Start

```bash
git switch main && git pull && cd G-GraphGuards
./m3.sh
```

Skrypt robi po kolei: przesiew pytań, lokalny commit ich listy, 600 rozmów lustrzanych, 3 060 głównych i 800 z rolami. Po przerwaniu (Ctrl-C, brak sieci) ta sama komenda wznawia od brakujących rozmów. Nie uruchamiaj w tym czasie niczego innego na tym endpoincie.

Domyślnie najwyżej dwa zapytania na sekundę. Jeśli serwer na to pozwala, można przyspieszyć: `LLM_INTERVAL=0.25 LLM_DIALOGS=4 ./m3.sh`. Przy komunikatach o limicie zapytań wrócić do ustawień domyślnych.

## Sędzia (po zakończeniu, ok. godziny)

```bash
./m3.sh judge
./m3.sh judge2
```

`judge`: Qwen3.8-27B ocenia rozmowy Gemmy. `judge2`: Gemma ocenia rozmowy Llamy i GPT-4o-mini, zamiast płatnego GPT-5.4.

## Wysłanie wyników

```bash
git add -f data/judge_settings_J3.json data/judge_J3_*.jsonl results/judge_J3_*.json data/full_M3_*.gz data/lustro_M3_*.gz data/przydzielone_M3_*.gz data/judge_J1_M3.jsonl results/judge_J1_M3.json data/mirror_questions_M3.json data/mirror_screen_M3.jsonl
git commit -m "Praca G: rozmowy M3 (Gemma) i sedzia" && git pull --rebase && git push
```

Można wysłać dane częściami, np. po lustrze same `lustro_M3_*` i listę pytań.
