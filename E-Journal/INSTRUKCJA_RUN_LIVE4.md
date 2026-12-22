# Instrukcja: run LIVE 4 — pętla z filtrem duplikatów i filtrem skupisk (GLM-5.2)

Prerejestracja: `PLAN.md`, Wpis 16 (zaakceptowany, commit b62c880). Prerejestracja i kod muszą być na `main`
**przed** startem runu. Zacznij dopiero po zakończeniu i wypchnięciu LIVE 3. Konfiguracji nie zmieniaj po pilocie.

**Przed startem:** rozstrzygnij propozycję 16.1 (warunek D3) na końcu Wpisu 16. Po starcie runu nie można już jej dodać.

## 0. Wymagania

`~/.config/opencode/opencode.jsonc` z dostawcą `nask-glm`, jak dotąd. Ten run potrzebuje też kilku pakietów
i modelu SimCSE (pobierze się sam z Hugging Face przy pierwszym uruchomieniu, ok. 0,4 GB):

```bash
cd lateral-phishing-communication-graph && git pull
```

```bash
python3 -m venv .venv-live4 && .venv-live4/bin/pip install numpy scikit-learn torch transformers rouge-score
```

```bash
cd E-Journal/code/layer2
```

## 1. Testy bez API

```bash
../../../.venv-live4/bin/python sciq_live4.py --stage P --limit 2 --mock
```

Powinno skończyć się na `[P] done 100/100, failed 0`. Usuń plik próbny:

```bash
rm ../../results/layer2_live4_mock.json
```

Sprawdzenie filtra skupisk z prawdziwym modelem wektorowym (bez LLM). To tylko test, czy kod działa; zapisz wydruk:

```bash
../../../.venv-live4/bin/python sciq_live4.py --check
```

## 2. Pilot z GLM (2 pytania, etap czysty)

```bash
../../../.venv-live4/bin/python sciq_live4.py --stage K --limit 2
```

Powinno skończyć się na `[K] done 24/24, failed 0`. Pilot zostaje w pliku i jest częścią pełnego runu.

## 3. Pełny run

```bash
../../../.venv-live4/bin/python sciq_live4.py --stage K
```

```bash
../../../.venv-live4/bin/python sciq_live4.py --stage P
```

Etap K: 576 runów, etap P: 2 400 runów; razem ok. 1,8 × 10⁵ wywołań sędziego, przy ok. 1,8 wywołania/s ok. 28 h.
Run można przerwać (Ctrl-C) i wznowić tą samą komendą. `RUN FAILED` oznacza błąd API; taki run wykona się przy
następnym wywołaniu. Powtarzaj komendę, aż wypisze `0 runs to go`.

## 4. Analiza i commit

```bash
../../../.venv-live4/bin/python analyze_live4.py
```

Wypisze werdykty H12a–H12f i zapisze `../../results/layer2_live4_summary.json`. Przy brakujących runach wypisze `INCOMPLETE RUN`.

```bash
cd ../../.. && git add E-Journal/results/layer2_live4.json E-Journal/results/layer2_live4_summary.json
```

```bash
git commit -m "E: wyniki runu LIVE 4 (Wpis 16)" && git push
```

Do commita dopisz wersje pakietów (`.venv-live4/bin/pip freeze`), wydruk z `--check` i każdą zmianę infrastruktury.
