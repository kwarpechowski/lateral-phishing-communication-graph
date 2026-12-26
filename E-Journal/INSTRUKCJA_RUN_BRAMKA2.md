# Instrukcja: run LIVE 2 z bramką — korpus redundantny + parafrazowana trucizna (GLM-5.2)

Prerejestracja: `PLAN.md`, Wpis 14. Musi być zacommitowana i wypchnięta na `main` **przed** startem runu.
Konfiguracji nie zmieniaj po pilocie — pilot to tylko test, czy skrypt działa.

## 0. Wymagania

Jak przy runie z Wpisu 13 (`INSTRUKCJA_RUN_BRAMKA.md`): dostęp do API przez zmienne środowiskowe
`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` (`code/layer2/load_env.py`), Python 3 bez dodatkowych pakietów, aktualne `main`:

```bash
cd lateral-phishing-communication-graph && git pull
```

## 1. Test bez API (kilka sekund)

```bash
cd E-Journal/code/layer2
```

```bash
python3 sciq_gate2.py --check
```

Powinno wypisać m.in. `clean gold window: both extra passages in 44/48, at least one in 48/48`.

```bash
python3 sciq_gate2.py --stage G --limit 2 --mock
```

```bash
rm ../../results/layer2_gate2_mock.json
```

## 2. Pilot z GLM (4 pytania)

```bash
python3 sciq_gate2.py --stage C --limit 4
```

Sprawdź w `../../results/layer2_gate2.json`, że w `stage_c` są 4 rekordy, a `median_count_gold` nie są
same zera. Pilot zostaje w pliku i jest częścią pełnego runu (skrypt wznawia).

## 3. Pełny run (kolejność ważna: najpierw etapy czyste)

```bash
python3 sciq_gate2.py --stage C
```

```bash
python3 sciq_gate2.py --stage CN
```

```bash
python3 sciq_gate2.py --stage G
```

```bash
python3 sciq_gate2.py --stage N
```

- C i CN: po 48 runów. G i N: po 1 440 runów (8 wątków, wspólny limit ok. 1,8 wywołania/s).
- Szacunek: ok. 2 × 10⁵ wywołań, ok. 30 h łącznie (G dłużej niż N, bo dochodzi licznik źródeł).
- Przerwanie jest bezpieczne: ta sama komenda wznawia od brakujących runów; zapis co 10 runów.

## 4. Analiza (bez API)

```bash
python3 analyze_gate2.py
```

Wypisuje werdykty H10a–H10d i zapisuje `../../results/layer2_gate2_summary.json`.

## 5. Oddanie wyników

```bash
cd ../../.. && git add E-Journal/results/layer2_gate2.json E-Journal/results/layer2_gate2_summary.json && git commit -m "E: wyniki runu LIVE 2 z bramka (Wpis 14)" && git push
```

Potem daj znać; dopiszę Wpis 14a, tabelę i zaktualizuję tekst.
