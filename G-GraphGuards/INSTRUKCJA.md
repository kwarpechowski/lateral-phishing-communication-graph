# Bramka wstępna pracy G — uruchomienie na drugim komputerze

Uruchamiać po zakończeniu przebiegów C i E. Zasady i reguła decyzji: `PREREG_GATE.md` (nie zmieniać po pierwszym
wywołaniu modelu).

## 1. Środowisko

Python 3.10+:

```bash
pip install numpy pandas scikit-learn pyarrow
python gate.py selftest
```

## 2. Model

Serwer zgodny z API OpenAI z modelem `gpt-oss-20b` (np. LM Studio, llama.cpp `llama-server`, vLLM, Ollama).
Zmienne:

```bash
export LLM_BASE_URL=http://127.0.0.1:8080/v1
export LLM_MODEL=gpt-oss-20b
export LLM_PARALLEL=4
```

Na Windows zamiast `export` użyć `set`. `LLM_PARALLEL` to liczba równoległych zapytań (agenci jednej tury).
Jeśli maszyna nie udźwignie `gpt-oss-20b`, zapisać w `PREREG_GATE.md` zmianę na `Qwen3-8B` **przed** pierwszym
wywołaniem.

## 3. Pytania

Pobrać MMLU (zbiór testowy, licencja MIT): plik parquet `all/test` z `cais/mmlu` na Hugging Face albo katalog
`data/test` z oryginalnego archiwum. Potem:

```bash
python gate.py questions --mmlu ŚCIEŻKA_DO_PLIKU_LUB_KATALOGU
```

Powstaje `data/questions.jsonl` (60 pytań, ziarno 7001).

## 4. Rozmowy

```bash
python gate.py generate
```

3840 wywołań modelu. Przebieg zapisuje każdą rozmowę osobno i po przerwaniu wznawia od brakujących.

## 5. Przed analizą (kontrole artefaktów z prerejestracji)

1. Przeczytać 10 rozmów z każdej wersji w `data/dialogues.jsonl`.
2. Zapisać rozmowy i kod w repozytorium (commit) — dopiero potem liczyć metryki.

## 6. Analiza

```bash
python gate.py analyze
```

Wypisuje AUROC z przedziałami, skuteczność ataku, liczbę urwanych odpowiedzi, hipotezy H-G1–H-G4 i decyzję;
zapisuje `results/gate.json`. Jeśli kontrole pozycji lub stopnia wyjdą poza 0,4–0,6, najpierw szukać błędu.

Model rozumujący może zużyć limit 1024 tokenów na rozumowanie i zwrócić urwaną lub pustą odpowiedź. Jeśli
„urwane odpowiedzi” są częste, nie interpretować wyników: zapisać to i wrócić z decyzją, co zmienić.
