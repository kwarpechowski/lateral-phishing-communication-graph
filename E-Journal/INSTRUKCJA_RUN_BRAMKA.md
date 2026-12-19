# Instrukcja: run LIVE z bramką korroboracji (GLM-5.2)

Prerejestracja: `PLAN.md`, Wpis 13 (zapisana i wypchnięta przed runem). Konfiguracji nie zmieniaj
po pilocie — pilot to tylko test, czy skrypt działa.

## 0. Wymagania

- Ten sam komputer i dostęp, z którego szły runy Wpisu 11c/11f: plik `~/.config/opencode/opencode.jsonc`
  z dostawcą `nask-glm` (skrypt czyta z niego `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` przez `load_env.py`;
  klucz nie trafia do repozytorium).
- Python 3 (bez dodatkowych pakietów; harness używa tylko biblioteki standardowej). Na Windows zamiast `python3` użyj `python`, tak jak przy `stageD_resume.sh`.
- Aktualne `main` z repozytorium:

```bash
cd lateral-phishing-communication-graph && git pull
```

## 1. Test bez API (tryb mock, kilka sekund)

```bash
cd E-Journal/code/layer2
```

```bash
python3 sciq_gate.py --stage C --limit 4 --mock
```

```bash
python3 sciq_gate.py --stage G --limit 2 --mock
```

```bash
rm ../../results/layer2_gate_mock.json
```

## 2. Pilot z GLM (4 pytania, kilka minut)

```bash
python3 sciq_gate.py --stage C --limit 4
```

Sprawdź, że w `../../results/layer2_gate.json` są 4 rekordy w `stage_c` i że pola `median_count_gold`
nie są wszystkie równe 0 (zero oznaczałoby, że licznik nie odpowiada liczbą — wtedy przerwij i daj znać).
Pilot zostaje w pliku i jest częścią pełnego runu (skrypt wznawia od miejsca, w którym skończył).

## 3. Pełny run

```bash
python3 sciq_gate.py --stage C
```

```bash
python3 sciq_gate.py --stage G
```

- Stage C: 48 runów; Stage G: 1 440 runów (8 wątków, jak w Wpisie 11c).
- Na jeden run przypada 60 ocen sędziego i do 60 zapytań licznika źródeł (licznik jest buforowany
  dla powtarzających się kontekstów), czyli do około dwóch razy tyle wywołań na run co w Stage B.
- Przerwanie (Ctrl+C, zerwane połączenie) jest bezpieczne: ponowne uruchomienie tej samej komendy
  wznawia od brakujących runów. Wynik zapisuje się co 10 runów.

## 4. Analiza (bez API)

```bash
python3 analyze_gate.py
```

Wypisuje werdykty H9a–H9c i zapisuje `../../results/layer2_gate_summary.json`.

## 5. Oddanie wyników

```bash
cd ../../.. && git checkout -b live-gate-E && git add E-Journal/results/layer2_gate.json E-Journal/results/layer2_gate_summary.json && git commit -m "E: wyniki runu LIVE z bramka (Wpis 13)" && git push -u origin live-gate-E
```

Potem napisz mi, że run jest na gałęzi `live-gate-E`. Dopiszę Wpis 13a w `PLAN.md`, tabelę do
`make_tables.py` i zaktualizuję sekcję LIVE, dyskusję i ograniczenia w `main.tex` (dziś bramka w LIVE
jest tam opisana jako hipoteza).
