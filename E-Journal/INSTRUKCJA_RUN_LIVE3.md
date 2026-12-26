# Instrukcja: run LIVE 3 — losowa kolejność propozycji i pętla bez echa (GLM-5.2)

Prerejestracja: `PLAN.md`, Wpis 15 (zaakceptowany, commit b0fe1a3). Prerejestracja i kod muszą być na `main`
**przed** startem runu. Konfiguracji nie zmieniaj po pilocie: pilot to tylko test, czy skrypt działa.

## 0. Wymagania

Jak przy poprzednich runach (`INSTRUKCJA_RUN_BRAMKA2.md`): dostęp do API przez zmienne środowiskowe
`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` (`code/layer2/load_env.py`), Python 3 bez dodatkowych pakietów, aktualne `main`:

```bash
cd lateral-phishing-communication-graph && git pull
```

## 1. Test bez API (kilkanaście sekund)

```bash
cd E-Journal/code/layer2
```

```bash
python3 sciq_live3.py --stage P --limit 2 --mock
```

Powinno skończyć się na `[P] 90/90`. Potem usuń plik próbny:

```bash
rm ../../results/layer2_live3_mock.json
```

## 2. Pilot z GLM (2 pytania, etap czysty)

```bash
python3 sciq_live3.py --stage K --limit 2
```

Sprawdź w `../../results/layer2_live3.json`, że w `stage_clean` jest 20 rekordów i że pola `pos_gold` mają
różne wartości (losowa kolejność działa). Pilot zostaje w pliku i jest częścią pełnego runu (skrypt wznawia).

## 3. Pełny run (najpierw etap czysty)

```bash
python3 sciq_live3.py --stage K
```

```bash
python3 sciq_live3.py --stage P
```

Etap K: 480 runów, etap P: 2 160 runów; razem ok. 1,6 × 10⁵ wywołań sędziego, przy ~1,8 wywołania/s ok. 25 h.
Run można przerwać (Ctrl-C) i wznowić tą samą komendą: zrobione runy są pomijane. Komunikat `RUN FAILED`
oznacza błąd API; taki run nie jest zapisywany i wykona się przy następnym wywołaniu — po zakończeniu etapu
uruchom tę samą komendę jeszcze raz, aż wypisze `0 runs to go`.

## 4. Analiza i commit

```bash
python3 analyze_live3.py
```

Wypisze werdykty H11a–H11f i zapisze `../../results/layer2_live3_summary.json`.

```bash
cd ../../.. && git add E-Journal/results/layer2_live3.json E-Journal/results/layer2_live3_summary.json
```

```bash
git commit -m "E: wyniki runu LIVE 3 (Wpis 15)" && git push
```

Jeśli w trakcie runu zmieniałeś coś w infrastrukturze (limit zapytań, ponawianie), opisz to w commicie —
wchodzi do Wpisu 15a jako odstępstwo infrastrukturalne.
