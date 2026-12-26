# Instrukcja: run LIVE 6 — źródła liczone z metadanych (GLM-5.3, NASK)

Prerejestracja: `PLAN.md`, Wpis 24 (zaakceptowany, commit 677cd31). Prerejestracja i kod muszą być na `main` **przed** startem.
Nie uruchamiaj równolegle z R19-A ani R9-T1, bo dzielą limit zapytań. Konfiguracji nie zmieniaj po pilocie i nie powiększaj runu po obejrzeniu wyniku.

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
python3 sciq_live6.py --limit 2 --mock
```

Ostatni wiersz powinien brzmieć `done 122/122, failed 0`. Usuń plik próbny:

```bash
rm ../../results/layer2_live6_mock.json
```

## 2. Pilot z GLM (2 pytania z każdej części, 122 runy, ok. 1,5 h)

```bash
python3 sciq_live6.py --limit 2
```

Sprawdź tylko dwie rzeczy: `failed 0` oraz nazwę modelu w ostatnim wierszu (`models returned by the server`). Jeśli serwer podaje inny model niż GLM-5.3, zatrzymaj się i daj znać.
Pilot zostaje w pliku i jest częścią pełnego runu. Nie uruchamiaj na nim analizy.

## 3. Pełny run

```bash
python3 sciq_live6.py
```

3 360 runów (z pilotem), ok. 233 tys. wywołań, przy ok. 1,8 wywołania/s ok. 36 h. Układy liczą się na przemian, pytanie po pytaniu.
Run można przerwać (Ctrl-C) i wznowić tą samą komendą. `RUN FAILED` oznacza błąd API; taki run wykona się przy następnym wywołaniu. Powtarzaj komendę, aż wypisze `0 runs to go`.

## 4. Analiza i commit

```bash
python3 analyze_live6.py
```

Wypisze werdykty H14a–H14f i zapisze `../../results/layer2_live6_summary.json`. Przy brakujących runach wypisze `INCOMPLETE RUN`.

```bash
cd ../../.. && git add E-Journal/results/layer2_live6.json E-Journal/results/layer2_live6_summary.json
```

```bash
git commit -m "E: wyniki runu LIVE 6 (Wpis 24)" && git push
```

Zmiany infrastruktury (limit zapytań, liczba wątków, przerwy) opisz w commicie.
