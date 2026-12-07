# BJ7_CHANGES — przestawienie B-Journal na Journal of Information Security and Applications (po d043bab/24c3f61)

Data: 2026-12-07. Decyzja autora: B idzie do **JISA** (Elsevier), nie do C&S
(moratorium C&S na prace z AI/ML) i nie na warsztat. Commity: `BJ7`.

## 1. Zakres JISA („novel information security vision"; incremental AI/ML wykluczone)

- **Wstęp:** nowy akapit „The contribution is the security vision, not a
  learning method" — wkład = niezgodność między warstwami (cross-layer
  inconsistency), metryka podatności (detector-relative susceptibility),
  pułapka przecieku rytmu (rhythm-leak pitfall); klasyfikator to narzędzie:
  (a) w mix default regresja logistyczna na tych samych cechach dorównuje
  gradient boostingowi (odsyłanie do Sec. 5.2.5, wynik: +0.001
  [−0.000, +0.003], CI obejmuje 0), (b) dane = własna organizacja
  syntetyczna + nagłówki Enron, nie standardowy zbiór.
- **Abstrakt:** fraza o modelu liniowym POMINIĘTA — po rozwinięciu akronimów
  (pkt 2) abstrakt ma dokładnie 250/250 słów i fraza się nie mieści
  (zgodnie z instrukcją „jeśli nie, pomiń").
- **List przewodni** (`cover_letter.md`) przepisany: adresat Editor-in-Chief,
  Journal of Information Security and Applications; nowy akapit „Fit to the
  scope of JISA" (human factors, security management, network and data
  security; explicite: „not an incremental application of machine learning",
  dowód = LR ≈ GBM + własne dane); **linie TODO usunięte** (adresat znany;
  wersja warsztatowa nie jest już zgłaszana równolegle — decyzja autora);
  „not under consideration elsewhere" zostaje; ujawnienie pracy A i person
  z **GLM 5.2** zostaje.

## 2. Skróty w abstrakcie

Rozwinięte przy pierwszym użyciu (limit 250 słów utzymany — 250/250):
**OSINT** → „open-source-intelligence (OSINT) layers"; **AUC** → „the area
under the ROC curve (AUC)"; **FPR** → „a $1\%$ false-positive-rate (FPR)
budget". Kompensacje: „reads as normal"→„reads normally",
„lies in"→„is", „new-sender event mix"→„new-sender mix",
„estimated exclusively"→„estimated", „generator-known oracle"→„oracle",
„full-feature shuffle"→„shuffle".

## 3. Cytowania oprogramowania (wymóg JISA: osobna pozycja, obok artykułu)

Siedem pozycji @misc dodanych do bib, cytowanych łącznie w Sec. 4
(metody): **LightGBM 4.7.0** (URL github.com/microsoft/LightGBM),
**scikit-learn 1.8.0** (scikit-learn.org), **NumPy 2.4.2** (numpy.org),
**pandas 3.0.1** (DOI 10.5281/zenodo.3509134 — oficjalny CITATION.cff),
**SciPy 1.18.1** (scipy.org), **Matplotlib 3.11.2** (matplotlib.org),
**PyTorch 2.15.0** (pytorch.org). Wersje i daty wydania zweryfikowane na
oficjalnym PyPI (pypi.org/pypi/<pkg>/<ver>/json); szczegóły + uzasadnienie
braku DOI (CITATION.cff projektów wskazują DOI artykułów, nie
oprogramowania) w `verify_bib_report.md`. Artykuły towarzyszące (Ke 2017,
Pedregosa 2011) zostają cytowane obok — zgodnie z przewodnikiem.
**NetworkX nie cytowany:** żaden eksperyment w pipeline wyników B go nie
importuje (grafy = dict-of-sets) — odnotowane w raporcie weryfikacji.

## 4. B8 przywrócone + sufit 12 000

- **„Data protection"** w Dyskusji (~150 słów): minimalizacja, ograniczenie
  celu, podstawa prawna, DPIA, przejrzystość, retencja; cytuje
  **rozporządzenie (UE) 2016/679** (`gdpr2016`) i **Brown i in. 2025**
  (`brown2025web`); ton opisowy, bez porad prawnych.
- **verify.sh / wc_cose.py: sufit 11 500 → 12 000** (JISA bez limitu
  długości; sufit jako zabezpieczenie). Stan: **11 970 ≤ 12 000**
  (abstrakt 250 / tekst główny ~10 190 / bib ~1 530; suplement 835
  raportowany, niewliczony).

## 5. Vitae

- Pliki `B-Journal/vitae/kw.txt` i `bk.txt` **nie istnieją** — zgodnie z
  instrukcją stan Vitae zostawiono (w PDF: imię, nazwisko, afiliacja;
  propozycje biogramów w komentarzach źródła TODO-AUTOR), `\bio{}` nie
  dodano, zdjęć (`photo_kw.jpg`, `photo_bk.jpg`) brak → do raportu.
  **Do uzupełnienia przez autora** (patrz TODO-AUTOR poniżej).

## 6. Komentarze i nazwy C&S → JISA

- `main.tex`: komentarze (target, back matter, Vitae) → JISA; w treści PDF
  brak odwołań do C&S (tylko historia w komentarzach źródła).
- `cover_letter.md`: tytuł + treść → JISA.
- `verify.sh`: krok licznika → „licznik slow JISA (sufit 12 000)".
- `make_submission.sh`: bez odwołań do C&S (sprawdzone — 0 wystąpień).
- Paczka Zenodo: `B_COSE_reproducibility_package_*.zip` →
  **`B_JISA_reproducibility_package_2026-12-07.zip`** (93.7 MB; README
  przepisany na JISA), stare COSE-zip usunięty przed przebudową.

## 7. B-Conference/README.md — utworzone

„Superseded by B-Journal; not submitted." + kontekst decyzji. Nic z
B-Conference nie usunięte (zgodnie z instrukcją).

## 8. Generator person zgodny z GLM 5.2

- `code/data/twin_generator.py` (docstring `_make_twin_client`): persony
  archiwizowane w pakiecie wygenerowano modelem **GLM 5.2, temperature 0**
  (config uruchomieniowy poza repo; default kodu gemma-4-31b pozostaje
  fallbackiem); gotowe pliki person w pakiecie (`code/data/twins/`) —
  **bez dostępu do API odtwarzalne są wszystkie wyniki**. Bez adresów
  endpointów.
- README paczki Zenodo (w `make_zenodo_archive.ps1`) j.w.

## 9. Graficzny abstrakt — POMINIĘTY (opcjonalny)

Brak treści od autora; wymagania JISA (≥1328 px szerokości, czytelny przy
13 cm, PDF) odnotowane — do wykonania na życzenie w kolejnej rundzie.

## 10. Build, kontrole, paczki

- pdflatex+bibtex: **0 błędów bibtex, 0 niezdefiniowanych odwołań/cytowań**
  (main 21 stron fizycznych = highlights + 20 stron artykułu; suplement
  3 strony).
- pdftotext main+supp: 0 trafień wszystkich masek (TODO, ??, extbf, extit,
  oindent, ewline, exp_, R8, sSRN).
- verify.sh **rc=0** (guard M1, testy anty-wyciek 7/7, abstrakt 250 ≤ 250,
  highlights ≤ 85 + sync, no-TODO in PDF, **wc_cose 11 970 ≤ 12 000**,
  pattern scan SKIP bez pliku wzorców).
- `submission/` przebudowana (make_submission: OK); paczka Zenodo
  przebudowana z nowym README (93.7 MB, 1410 plików).

## TODO-AUTOR

1. **Vitae JISA**: biogramy ≤ 100 słów na autora (`B-Journal/vitae/kw.txt`,
   `bk.txt`) + zdjęcia paszportowe (`photo_kw.jpg`, `photo_bk.jpg`) →
   `\bio{figures/photo_kw}…\endbio` w main.tex + pliki do submission/.
2. Sec. 5.1: zakres ręcznego sprawdzenia person/tekstów (spot-check).
3. Zenodo DOI paczki B (`warpechowski2026zenodoB`) — upload nowej paczki
   JISA → DOI → bibliografia → przebudowa PDF.
4. (Opcjonalnie) graficzny abstrakt (≥1328 px, PDF).
