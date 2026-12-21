# R18 — instrukcja uruchomienia

Prerejestracja: [R18_PREREG.md](R18_PREREG.md) (zaakceptowana 51a20c3). Kod: gałąź `r18-code`.
Wszystkie polecenia z katalogu `code/`.

## 0. Środowisko

```bash
python -m venv .venv-r18 && . .venv-r18/bin/activate
pip install -r requirements.txt
```

Wersje muszą być te z `requirements.txt` (torch 2.15.0, numpy 2.4.2, scikit-learn 1.8.0,
lightgbm 4.7.0). `PYTHONHASHSEED=0` ustawia się samo (`experiments/r18_env.py`), ale można je
też wyeksportować:

```bash
export PYTHONHASHSEED=0 R9_WEEKS=3
```

`R9_WEEKS=3` jest wymagane w blokach A, B i C (protokół trzech tygodni jak tab. 5.3 i tab. d-skala).

## 1. Pilot czasowy (nie wchodzi do wyników)

```bash
R18_SEEDS=2 python experiments/exp_r18_stealth.py --worker emp2,2,ratio:3
R18_SEEDS=2 python experiments/exp_r18_stealth.py --worker det,2,ratio:30
R18_EPOCHS=120 R15_SEEDS=2 python experiments/exp_cascade.py org scaleN=1600
```

Czas na ziarno dopisać do R18_PREREG.md (sekcja „Kolejność i koszt”), potem usunąć pliki pilota:

```bash
rm -f results/r18_stealth_part_*_s2.csv results/exp_cascade_*_r18e120*.csv
```

## 2. R18-E — gęstość tła w matched-core (najpierw rozstrzygnij punkt 1 ustaleń w prerejestracji)

```bash
python experiments/exp_cascade_realgraphs.py --r18 --only email-Eu-core
python experiments/exp_cascade_realgraphs.py --r18 --only CollegeMsg
# Enron (komputer z maildirem; ENRON_MAILDIR wskazuje katalog maildir):
for s in 0 1 2 3 4 5 6 7; do python experiments/exp_cascade_realtime_enron.py --r18 --seed $s; done
```

Wyniki: `results/r18_matchedcore_{snap,enron}_*_{perseed,density}.csv`. Istniejące pliki nie są nadpisywane.

## 3. R18-A i R18-B — uprząż skryta (20 ziaren)

Lista bloków (każdy wiersz = jeden proces, można uruchamiać równolegle):

```bash
python experiments/exp_r18_stealth.py --plan A > /tmp/r18_A.txt   # 35 bloków
python experiments/exp_r18_stealth.py --plan B > /tmp/r18_B.txt   # 30 bloków
cat /tmp/r18_A.txt /tmp/r18_B.txt | xargs -P 8 -I{} python experiments/exp_r18_stealth.py --worker {}
python experiments/exp_r18_stealth.py --merge
```

Wyniki: `results/r18_stealth_perseed.csv`, `results/r18_stealth_diag.csv` (liczby ataku i tła,
odsetki zawinięć i wysyłek w kubełku infekcji, wysyłki odrzucone, KS i sonda w tygodniu ataku).

Kontrola: wiersze `bg_mode=legacy` mają odtwarzać tab. 5.3 dla detektorów LightGBM
(det: bit w bit; emp: tylko statystycznie, bo stary `emp` zależał od haszowania).

## 4. R18-D — burst w ataku chirurgicznym (20 ziaren)

```bash
python experiments/exp_cb_stealth.py r18_surgical
```

Wyniki: `results/r18_surgical_spread.csv`, `results/r18_surgical_spread_perseed.csv`.

## 5. R18-C — skala przy równym budżecie (10 ziaren, najdroższy)

```bash
for E in 80 120; do
  R18_EPOCHS=$E R15_SEEDS=10 python experiments/exp_cascade.py org
  R18_EPOCHS=$E R15_SEEDS=10 python experiments/exp_cascade.py org scaleN=240
  R18_EPOCHS=$E R15_SEEDS=10 python experiments/exp_cascade.py org scaleN=1600
done
```

Wyniki: `results/exp_cascade{,_scale240,_scale1600}_org_weeks3_r18e{80,120}{,_perseed}.csv`.

## 6. Werdykty

```bash
python experiments/r18_analyze.py
```

Wynik: `results/r18_verdicts.csv` (+ `r18_legacy_generator_shares.csv`,
`r18_matchedcore_*_density_summary.csv`). Skrypt pomija bloki, których jeszcze nie policzono.

## Po przebiegach

Commit wyników na gałęzi (znacznik czasu: prerejestracja < kod < wyniki), potem raport
`results/R18_RESULTS.md` i zmiany w rozprawie według sekcji „Skutek dla tekstu” każdego bloku.
