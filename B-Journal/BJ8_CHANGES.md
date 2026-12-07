# BJ8_CHANGES — drobne poprawki i Vitae przed zgłoszeniem do JISA (po 816af31)

Data: 2026-12-07. Commity: `BJ8`.

## 1. Abstrakt skrócony: 250 → **232 słów** (cel ~240 wg wc_abstract.py)

Wszystkie liczby kluczowe zostają (0.70/0.88/0.02/0.90/0.08/0.95/0.51/
100%→0%/1% FPR/0.06/0.01/0.57→0.79/0.69 vs 0.68/0.73/0.03/0.17/150).
Skróty bez utraty treści: „over one set of accounts"→„over its accounts",
„public footprint, and temporal rhythm"→„public footprint, temporal
rhythm", „inconsistency with these layers"→„inconsistency with them",
„graph-first synthetic organization"→„synthetic organization", „a rhythm
estimated from prior weeks"→„a prior-weeks rhythm", „the oracle rhythm
(control only)"→„the oracle rhythm (control)", „the overall sensitivity
stays"→„sensitivity stays", „the rhythm bit is its sole separator from
cold legitimate senders"→„the rhythm bit separates it from cold legitimate
senders", „an evaluation practice"→„evaluation practice".
`abstract_plain.txt` zregenerowany (zsynchronizowany).
**Fix wc_abstract.py (BJ8):** konwersja plain-text usuwała znak procentu
(`\%` → '' zamiast `%`) — poprawiono; plain pokazuje teraz „at a 1%
false-positive-rate (FPR) budget" i „(FPR 1%)" (wcześniej „1" bez %).

## 2. Wstęp — akapit o wkładzie

- Dopisane: w mieszance ablacji gradient boosting (LightGBM) lepszy od
  regresji logistycznej o **0.031 [0.026, 0.036]**, dzięki interakcji
  między przynależnością do warstwy a bitem rytmu (znany kontakt
  \emph{off} rhythm) — to niesie skompromitowany kanał.
- „the signal is in the graph, not in the learner" ograniczone do
  mieszanki domyślnej (new-sender mix): „--- there the signal is in the
  graph, not in the learner ---".
- Usunięte: „and the paper says so with evidence" oraz „, not a
  leaderboard" (na końcu zdania o Enron: „chosen because the question is
  organizational structure.").

## 3. cover_letter.md

- Bez poleceń LaTeX: `\emph{inconsistency}`/`\emph{susceptibility}`/
  `\emph{rhythm-leak}` → zwykły tekst.
- Przy regresji logistycznej dopisane „**in the new-sender mix** by a
  plain logistic regression matching gradient boosting on the same
  features".
- Zdanie „We will keep both venues informed of the status of the
  companion manuscript as required by the dual-submission policies."
  → **„We will inform the editors of any change in the status of the
  companion manuscript."** (usunięto też pozostałość starego zdania).
- Zdanie o konflikcie interesów bez zmian: „The authors declare no
  competing interests."

## 4. Wersje oprogramowania — bibliografia skorygowana do faktycznych

Wersje w środowisku wyników (zweryfikowane importem): **scipy 1.17.1**,
**matplotlib 3.10.9** — a NIE 1.18.1/3.11.2 (te odczytano w BJ7 jako
najnowsze z PyPI). Zgodnie z instrukcją poprawiono **bibliografię**
(`scipy-sw`: version 1.17.1, rok 2026, wydanie 2026-02-23 wg PyPI;
`matplotlib-sw`: 3.10.9, 2026-04-24) + `verify_bib_report.md` (adnotacja
o korekcie). `code/requirements.txt`: dopisano `scipy==1.17.1`,
`matplotlib==3.10.9` (wersje faktycznie użyte). Pozostałe wersje z
biblioteki zgodne ze środowiskiem (numpy 2.4.2, pandas 3.0.1,
scikit-learn 1.8.0, lightgbm 4.7.0, torch 2.15.0+cpu — w bib 2.15.0).

## 5. Vitae (wymóg JISA)

- Utworzone `B-Journal/vitae/kw.txt` (96 słów) i `bk.txt` (96 słów) —
  oba ≤ 100 ✓, treść zgodna z tekstem od autora (bez zmian).
- `main.tex` sekcja Vitae: **natywne makro klasy CAS**
  `\bio[lines]{photo}…\endbio` (cas-common.sty; wykryto kolizję z własną
  definicją — usunięta). Zdjęcia **nie istnieją** → użyto `\bio{}`
  (biogram bez zdjęcia); **nie generowano ani nie pobierano zdjęć** —
  po dostarczeniu `photo_kw.jpg`/`photo_bk.jpg` zamienić na
  `\bio{figures/photo_kw}` / `\bio{figures/photo_bk}` (komentarz
  TODO-AUTOR w źródle; pliki + skopiować do submission/).
- Nazwisko: LaTeX `Ksi{\k{e}}{\.z}opolski` ✓; .txt/.docx „Księżopolski" ✓.
- `submission/vitae.docx` — oba biogramy, edytowalny (python-docx);
  kanoniczny plik `B-Journal/vitae.docx`; `make_submission.sh` kopiuje
  go + katalog `vitae/` do submission/ (BJ8 — wcześniej ginął przy
  przebudowie, bo skrypt robi `rm -rf submission/`).
- `photo_kw.jpg` / `photo_bk.jpg` — **brak, autor dostarczy**.

## 6. Build, kontrole, paczki

- tectonic + pdflatex+bibtex: 0 błędów, 0 undefined (main 21 str. fiz.,
  supplementary 3 str.); Vitae renderuje się w PDF (pdftotext potwierdza).
- pdftotext main+supp: 0 trafień masek (TODO, ??, extbf, extit, oindent,
  ewline, exp_, R8, sSRN).
- verify.sh **rc=0**: abstrakt 232 ≤ 250; wc_cose **11 962 ≤ 12 000**;
  guard M1 OK; testy anty-wyciek OK; highlights ≤ 85 + sync; no-TODO w PDF.
- `submission/` przebudowana (main.pdf, supplementary.pdf, vitae.docx,
  vitae/kw.txt, vitae/bk.txt, cover_letter.md, abstract_plain.txt,
  Figures 1–4); paczka Zenodo przebudowana
  (`B_JISA_reproducibility_package_2026-12-07.zip`, 93.7 MB).

## TODO-AUTOR

1. **Zdjęcia paszportowe** `photo_kw.jpg`, `photo_bk.jpg` →
   `B-Journal/figures/`, zamiana `\bio{}` na `\bio{figures/photo_…}` +
   kopie w submission/ (wymóg JISA: zdjęcie jako osobny plik).
2. **Akceptacja biogramu przez B. Księżopolskiego** (bk.txt — zwłaszcza
   „more than 65 publications", „List of 100", teza o „Computers &
   Security" jako miejscu publikacji).
3. **Potwierdzenie nazwy pionu w NASK**: „Director of the Software
   Engineering Division" (kw.txt) — decyzja, czy taki jest oficjalny
   tytuł/nazwa jednostki.
4. **Decyzja o wpisie zatrudnienia w NASK** w biogramie/konflikcie
   interesów ( cover letter: „The authors declare no competing
   interests." — czy wpis o zatrudnieniu w NASK wymagany przy
   zgłoszeniu?).
5. Sec. 5.1: zakres ręcznego sprawdzenia person/tekstów (spot-check) —
   z BJ7.
6. Zenodo DOI paczki B (`warpechowski2026zenodoB`) — upload → DOI →
   bibliografia → przebudowa PDF.
