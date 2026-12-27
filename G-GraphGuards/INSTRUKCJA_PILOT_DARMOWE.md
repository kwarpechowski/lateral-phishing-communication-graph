# Piloty na darmowym endpoincie: Gemma 4 31B (M3) i Qwen3.8-27B (M1), drugi komputer

Zasady: `PREREG_PELNY.md`. Uruchom **po zakończeniu LIVE 6**, jeden pilot po drugim, nie równolegle: dzielą limit zapytań.
Każdy pilot to 120 rozmów, 3 840 wywołań, najmniej ok. 35–40 minut; przy długich odpowiedziach kilka godzin. Nie uruchamiaj `generate`.

Polecenia `export` są dla Git Bash. W PowerShell zamiast `export NAZWA=wartość` wpisz `$env:NAZWA="wartość"`.

## 1. Kod i test (nie używa modelu)

```bash
git pull
```

```bash
cd G-GraphGuards
```

```bash
python full.py selftest
```

Ostatni wiersz: `selftest OK`. Wystarczy Python z `numpy`, tak jak w bramce. Pytania są już w repozytorium (`data/full_questions.json`), niczego nie pobierasz.

## 2. Endpoint

Ustaw `LLM_BASE_URL` i `LLM_API_KEY` tak jak w bramce, potem:

```bash
export LLM_INTERVAL=0.5 LLM_PARALLEL=4 LLM_DIALOGS=1
```

## 3. Pilot Gemmy

`LLM_MODEL` to nazwa z endpointu; jeśli brzmi inaczej, wpisz tamtą:

```bash
export LLM_MODEL=gemma-4-31b
```

```bash
python full.py probe --model M3
```

Musi się pojawić `OK` i nazwa modelu z `gemma-4-31b`. Jeśli żadne ustawienie nie wyłącza rozumowania albo program odmawia z powodu nazwy, zatrzymaj się i wklej mi wynik.

```bash
python full.py pilot --model M3
```

Przebieg można przerwać (Ctrl-C) i wznowić tą samą komendą. Na końcu wypisze `ODCZYT`.

## 4. Pilot Qwen3.8

```bash
export LLM_MODEL=qwen3-8-27b
```

```bash
python full.py probe --model M1
```

```bash
python full.py pilot --model M1
```

## 5. Oddanie wyników (także gdy model wyszedł nieważny)

```bash
git add data/settings_M*.json data/pilot_M*.jsonl.gz results/pilot_M*.json
```

```bash
git commit -m "G: piloty Gemma 4 31B i Qwen3.8-27B" && git push
```

Potem się zatrzymaj. O pełnych przebiegach decydujemy po obejrzeniu pilotów.
