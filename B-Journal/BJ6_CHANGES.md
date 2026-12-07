# BJ6_CHANGES — poziom losowy i zimny BEC (po ef31ca9)

Data: 2026-12-07. Commity: `BJ6`. Licznik: 11 497 ≤ 11 500 (abstrakt 245 tex /
248 wg wc_abstract; suplement 835 — raportowany, niewliczony).

## 1. Poziom losowy (chance = FPR)

- **Sec. 5.2.7:** dodane zdanie-kalibracja konwencji: detektor bez sygnału ma
  czułość dokładnie równą FPR (0.005/0.01/0.05) — próg odpala budżetową
  frakcję wszystkiego, ataków też („the chance level marked in the tables”).
- **Podpisy Tab. (inv1, ablation, content, enronsplit):** dopisek
  „chance: a signal-free detector reads sensitivity = FPR (0.005/0.01/0.05)”
  (enronsplit: „chance: sensitivity = FPR (0.01 at sens.@1%)”).
- **Abstrakt:** „stays at $0.06$ (chance $0.01$)”.
- **Sec. 5.3 (Enron):** 0.03/0.06/0.15 opisane wprost jako **$3\times$ FPR**
  przy każdym budżecie — blok ataków związany z blokiem legalnych
  off-rhythm, próg expected-budget odpala tę samą ułamkową część obu.
- Zgodność z danymi: split temporal 0.03/0.06/0.15 przy FPR 1/2/5%
  (`exp_enron_temporal_split.csv`) — każda wartość = 3× budżet.

## 2. Zimny BEC — korekta mechanizmu zgodnie z danymi

**Źródła:** `exp_multiplex.py` (pule: cold BEC i cold benign z tej samej puli
`off` — osoby z historią; rytm: atak 75% off-rhythm
(1−ATTACKER_MIMICS=0.75), legalny 15% (BENIGN_OFFHOURS)); nowe wiersze
`sens5:<kanał>` w `exp_errors.csv` (czułość per kanał przy FPR 5%, konwencja
oczekiwana, per seed → CI percentylowy 5k):

| Kanał / mix | sens@1% | sens@5% |
|---|---|---|
| Cold BEC, new-sender | 0.06 (miss 0.94 [0.93, 0.95]) | **0.262 [0.249, 0.277]** |
| Cold BEC, ablation | 0.00 (miss 1.00) | **0.101 [0.058, 0.147]** |
| Compromised, ablation | — (miss 0.93 [0.91, 0.94]) | 0.229 [0.198, 0.260] |

Przepisane zgodnie z danymi:
- **Abstrakt:** „cold impersonation is caught only at that low level (the
  rhythm bit is its sole separator from cold legitimate senders)” — usunięte
  błędne „remains undetected ($0.00$ per channel)”.
- **Sec. 5.4 (susceptibility):** usunięte „by construction the same all-zero
  feature vector … no relational detector can do better”; zamiast tego: wektory
  warstw identyczne (all-zero), ale **bit rytmu różni parę (75% vs 15%)**,
  split-protocol wykrywa kanał 0.06@1% / 0.26@5%; Susc=1.00 w cross-fittingu =
  własność progu (cross-fitted scores zostawiają kanałowi nic), nie granica
  strukturalna.
- **Tabela zagrożeń (zimny BEC):** „missed at every operating point — the
  structural floor” → „budget floor: 0.06@1% i 0.26 [0.25, 0.28]@5% w
  new-sender mix (0.00/0.10 [0.06, 0.15] w ablation); rhythm bit = jedyny
  separator”.
- **Sec. 5.2.6:** „indistinguishable by relational features” zostaje +
  dopowiedzenie o mechanizmach per mix: new-sender — wykryty na marginesie
  (0.06/0.26); ablation — **0.00@1% wyjaśnione jako efekt budżetu** (znane
  kontakty off-rhythm, wyglądające jak przejęcia, zabierają próg), kanał
  wraca przy 5% (0.10).
- **Dyskusja:** „cold impersonation … remains undetected” → „detected only at
  the budget floor (Sec. 5.2.6)”; „structural floor Susc=1.00” → „Susc=1.00 at
  the cross-fitted operating point”.

## 3. T1684.002 — dodane

- Zweryfikowane na attack.mitre.org: **Social Engineering: Email Spoofing,
  Sub-technique T1684.002**. Dodane do wiersza „Impersonates a legitimate
  sender in cold email (T1566, T1684.001, T1684.002)” w tabeli zagrożeń.
  (Uwaga z BJ5 utrzymana: T1656 nie istnieje na żywej stronie — przekierowuje
  do T1684.001.)

## 4. Model LLM person (zgodnie z decyzją autora, 2026-12-07)

- **Sec. 5.1:** „prompts a dedicated LLM (GLM~5.2, deterministic
  temperature-$0$ decoding)” (wcześniejszy tekst wskazywał gemma-4-31b —
  default kodu; config uruchomieniowy poza repo).
- **Deklaracja AI:** „A dedicated large language model (GLM~5.2;
  temperature-$0$ decoding; …) was used to generate the synthetic twin
  personas and the two text corpora”.
- TODO-AUTOR o modelu **rozwiązane** (komentarz źródłowy zaktualizowany:
  model potwierdzony przez autora; pozostaje tylko TODO-AUTOR o zakresie
  ręcznego spot-checku person/tekstów).

## 5. Licznik (kontrola sufitu)

- BJ5: 11 456 → BJ6: **11 497** (abstrakt 245 / tekst główny 9 729 / bib 1 523).
  Kompresje wychwytujące dodane treści (bez utraty merytoryki): Sec. 5.2.7
  (~35 słów), Deployment (~30), akapit ATT&CK (~25), wiersz mimikry w tabeli
  zagrożeń (~7), ogon Sec. 5.2.6 (~15), Holm-sentence w Sec. 5.4 (~8), Enron
  3×FPR (~5), abstrakt (−15 do 248 wg wc_abstract).

## 6. Build, kontrole, paczka

- pdflatex+bibtex: 0 błędów bibtex, 0 niezdefiniowanych odwołań/cytowań
  (main 20 stron fizycznych = highlights bez numeru + 19 artykułu, stopka
  „Page X of 19”; suplement 3 strony z S5).
- pdftotext main+supp: 0 trafień wszystkich masek (TODO, ??, extbf, extit,
  oindent, ewline, exp_, R8, sSRN); 14 trafień „chance” (podpisy+tekst) ✓.
- verify.sh **rc=0** (guard M1 OK, testy anty-wyciek 7/7, abstrakt 248 ≤ 250,
  highlights ≤ 85 + sync A/B, no-TODO in PDF, wc_cose 11 497 ≤ 11 500,
  pattern scan SKIP bez pliku wzorców).
- Paczka `B-Journal/submission/` przebudowana (make_submission: OK).

## TODO-AUTOR

1. ~~Model LLM~~ — **rozwiązane BJ6** (GLM 5.2, potwierdzone przez autora).
2. Sec. 5.1: zakres ręcznego sprawdzenia person/tekstów (spot-check) — do
   potwierdzenia/doprecyzowania przed zgłoszeniem.
3. Vitae: biogramy 50–100 słów + zdjęcia + wymóg w aktualnym przewodniku C&S.
4. Zenodo DOI paczki B (`warpechowski2026zenodoB`) — **paczka przygotowana
   w BJ6**: `B-Journal/make_zenodo_archive.ps1` (wzorowane na A) buduje
   `B-Journal/zenodo_package/` + `B_COSE_reproducibility_package_2026-12-07.zip`
   (93.7 MB, 1410 plikow: code/ bez logow/pycache, scripts/, README-ZENODO.md,
   MANIFEST.sha256; korpusy i wyniki w srodku; skan sekretow: czysto).
   Pozostaje: upload na zenodo.org (ORCID autora; osobny rekord lub nowa wersja
   rekordu A), zarezerwowanie DOI, wpisanie do `warpechowski2026zenodoB`
   i przebudowanie main.pdf.
5. Decyzja o wersji warsztatowej w liście przewodnim (dual submission).
6. (Rezerwacja) B8 — prywatność/GDPR (~150 słów, pozycje w bib gotowe).
