# Instrukcja: run LIVE 5 — czy luka do celu chroni przy jednej kopii (GLM-5.3, NASK)

Prerejestracja: `PLAN.md`, Wpis 18 (zaakceptowany, commit 2055d25). Prerejestracja, lista pytań i kod muszą być na `main`
**przed** startem. Uruchom po zakończeniu R19-A, żeby przebiegi nie dzieliły limitu zapytań. Konfiguracji nie zmieniaj po pilocie
i nie powiększaj runu po obejrzeniu wyniku.

## 0. Wymagania

Dostęp do API przez zmienne środowiskowe `LLM_BASE_URL`, `LLM_API_KEY` i `LLM_MODEL` (zob. `code/layer2/load_env.py`). Wystarczy zwykły Python 3, bez dodatkowych pakietów.

```bash
cd lateral-phishing-communication-graph && git pull
```

```bash
cd E-Journal/code/layer2
```

## 1. Test bez API (kilka sekund)

```bash
python3 sciq_live5.py --limit 2 --mock
```

Każda z czterech komórek powinna skończyć się na `done 6/6, failed 0`. Usuń plik próbny:

```bash
rm ../../results/layer2_live5_mock.json
```

## 2. Pilot z GLM (2 pytania)

```bash
python3 sciq_live5.py --limit 2
```

Sprawdź tylko, czy cztery komórki kończą się na `done 6/6, failed 0`. Pilot zostaje w pliku i jest częścią pełnego runu.

## 3. Pełny run

```bash
python3 sciq_live5.py
```

1 440 runów (z pilotem), ok. 86 tys. wywołań sędziego, przy ok. 1,8 wywołania/s ok. 13 h. Najpierw liczy się komórka czysta K, potem P1, P3 i E1.
Run można przerwać (Ctrl-C) i wznowić tą samą komendą. `RUN FAILED` oznacza błąd API; taki run wykona się przy następnym wywołaniu.
Powtarzaj komendę, aż każda komórka wypisze `0 runs to go`.

## 4. Analiza i commit

```bash
python3 analyze_live5.py
```

Wypisze werdykty H13a–H13c i zapisze `../../results/layer2_live5_summary.json`. Przy brakujących runach wypisze `INCOMPLETE RUN`.

```bash
cd ../../.. && git add E-Journal/results/layer2_live5.json E-Journal/results/layer2_live5_summary.json
```

```bash
git commit -m "E: wyniki runu LIVE 5 (Wpis 18)" && git push
```

Zmiany infrastruktury (limit zapytań, liczba wątków, przerwy) opisz w commicie.
