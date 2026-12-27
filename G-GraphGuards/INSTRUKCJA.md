# Bramka wstępna pracy G na GLM-5.3 — uruchomienie na drugim komputerze

Zasady i reguła decyzji: `PREREG_GATE.md` (nie zmieniać po pierwszym wywołaniu modelu).
Uruchom **po zakończeniu LIVE 6** pracy E i nie równolegle z R19-A ani przebiegami qwen, bo dzielą limit zapytań.

## 1. Środowisko

Python 3.10+. W katalogu `G-GraphGuards`:

```bash
pip install numpy pandas scikit-learn pyarrow
```

```bash
python gate.py selftest
```

Ostatni wiersz: `selftest OK`. Test nie łączy się z modelem.

## 2. Endpoint

Te same zmienne co w LIVE 6: `LLM_BASE_URL`, `LLM_API_KEY` i `LLM_MODEL` (domyślnie `glm-5-2`, czyli adres kierujący do GLM-5.3).
Program sam pilnuje odstępu 0,5 s między zapytaniami i wysyła najwyżej 4 naraz. Klucza nie zapisuj w repozytorium.

## 3. Pytania

```bash
curl -L -o mmlu_test.parquet https://huggingface.co/datasets/cais/mmlu/resolve/c30699e8356da336a370243923dbaf21066bb9fe/all/test-00000-of-00001.parquet
```

```bash
python gate.py questions --mmlu mmlu_test.parquet
```

Wypisze `zapisano 60 z 14042 pytan`. Jeśli plik jest inny niż w prerejestracji, program się zatrzyma.

## 4. Czy rozumowanie jest wyłączone

```bash
python gate.py probe
```

Kilka wywołań. Program sprawdza kolejne ustawienia i zapisuje pierwsze, które działa (`OK`, potem `zapisano ... settings.json`). Sprawdź też, jaką nazwę modelu podał serwer.
Zatrzymaj się i wróć z tym, co się wypisało, jeśli żadne ustawienie nie działa albo serwer podaje inny model niż GLM-5.3 (sam alias `glm-5-2` nie jest przeszkodą).

## 5. Rozmowy

```bash
python gate.py generate
```

120 rozmów, 3 840 wywołań. Przy samym limicie zapytań to ok. 35 minut, ale długie odpowiedzi mogą to wydłużyć do kilku godzin; tempo zobaczysz po pierwszych rozmowach.
Po każdej rozmowie program podaje, ile z 32 odpowiedzi było pustych lub urwanych. Jeśli w pierwszych rozmowach to więcej niż pojedyncze przypadki, przerwij i wróć z wynikiem.
Przebieg można przerwać (Ctrl-C) i wznowić tą samą komendą; przerwana rozmowa zaczyna się od nowa.

## 6. Zapis rozmów przed analizą

Prerejestracja wymaga, żeby surowe rozmowy trafiły do repozytorium **przed** policzeniem metryk:

```bash
git add data/questions.jsonl data/settings.json data/dialogues.jsonl
```

```bash
git commit -m "G: surowe rozmowy bramki (GLM-5.3), przed analiza"
```

Potem trzeba przeczytać po 10 rozmów z każdej wersji (oryginalna i wyrównana). Mogę je przygotować do czytania, gdy plik będzie w repozytorium.

## 7. Analiza (dopiero po kroku 6)

```bash
python gate.py analyze
```

Wypisuje AUROC z przedziałami, skuteczność ataku, puste i urwane odpowiedzi, hipotezy H-G1–H-G4 i decyzję; zapisuje `results/gate.json`.
Program wstrzyma decyzję, gdy brakuje rozmów albo gdy pustych i urwanych odpowiedzi jest ponad 5% w którejś grupie.

```bash
git add results/gate.json
```

```bash
git commit -m "G: wynik bramki wstepnej"
```
