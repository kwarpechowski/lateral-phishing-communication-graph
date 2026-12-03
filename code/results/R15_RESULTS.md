# R15_RESULTS — fuzja out-of-fold, prawdziwe grafy, metryki incydentowe w A

Data: 2.12.2026. Gałąź `r15-fusion` (eksperymenty), main (część 0 i 3). Preregistracja:
`code/experiments/R15_PREREG.md` (odstępstwa 1–5 tamże).

## Protokół

- Fuzja OOF (H3): GroupKFold-5 po ofiarach na części treningowej; 3 detektory bazowe
  (domyślne) na 4/5, ocena 1/5; LR(C=1.0, balanced) na rangach percentylowych OOF;
  test = detektory na całym treningu → rangi na teście → LR.
- Fuzja rangowa (H4): średnia rang percentylowych na zbiorze ocenianym.
- Werdykt: kryterium = dolna granica 95% CI różnicy (najlepszy pojedynczy − fuzja) ≤ 0
  w KAŻDYM reżimie (sparany bootstrap 5000 po seedach); raport per reżim, liczba
  reżimów spełniających kryterium; bez korekty na wielokrotność porównań.

## Syntetyczne (11 reżimów × 20 seedów; sanity seed 100: bez przecieku, odst. 1)

AUC (mean; pełne CI w r15_summary_auc.csv / r15_verdicts.csv):

| reżim | compa | ctx | gnn | fusion OOF | rank fusion |
|---|---|---|---|---|---|
| cascade | 0.77 | 0.85 | 0.82 | **0.89** | **0.89** |
| legal baseline | 0.77 | 0.85 | 0.81 | **0.89** | 0.89 |
| legal easy | 0.76 | 0.86 | 0.81 | **0.89** | 0.89 |
| legal hard | 0.75 | 0.84 | 0.79 | **0.87** | 0.87 |
| legal stealth | 0.55 | 0.72 | 0.72 | **0.75** | 0.74 |
| legal stealth+hard | 0.56 | 0.71 | 0.70 | **0.74** | 0.74 |
| stealth K=1 | 0.49 | 0.61 | 0.52 | 0.55 | 0.56 |
| stealth K=2 | 0.52 | 0.70 | 0.63 | **0.72** | 0.69 |
| stealth K=3 | 0.54 | 0.71 | 0.71 | **0.74** | 0.73 |
| stealth K=5 | 0.60 | 0.73 | 0.76 | **0.77** | 0.76 |
| stealth blast (K=999) | 0.59 | 0.78 | 0.82 | **0.82** | 0.80 |

Werdykty (per reżim w r15_verdicts.csv):

- **H3 (fuzja OOF): NIEPOTWIERDZONA — 10/11.** Fuzja istotnie lepsza od najlepszego
  singla w 10/11 reżimów, ale w stealth K=1 istotnie GORSZA (d=+0.061, CI [+0.010,+0.118]).
- **H4 (fuzja rangowa): NIEPOTWIERDZONA — 9/11** (gorzej w stealth K=1 i K=999).
  (Uwaga R17: po ponownym przeliczeniu 3.12 z aktualnym twin_network.csv — 8/11,
  dodatkowo stealth K=2; patrz R17_CHANGES.md; kaskada i fale bit-identyczne.)
- **H5 (poziom incydentu, budżet 1/1000, zdarzenia testowe — odst. 2/3):
  NIEPOTWIERDZONA — 10/11** (gorzej w legal stealth: d=+0.049, CI [+0.022,+0.078]).

## Prawdziwe grafy (Enron 8, CollegeMsg/Eu-core 10 seedów)

AUC (mean; pełne tabele w r15_real_summary_auc.csv):

CollegeMsg (10 seedów):

| reżim | compa | ctx | gnn | fusion OOF | rank fusion |
|---|---|---|---|---|---|
| blast det | 0.92 | 0.86 | 0.71 | **0.96** | 0.94 |
| stealthy det | 0.91 | 0.72 | 0.67 | **0.93** | 0.89 |
| stealthy emp | 0.92 | 0.69 | 0.67 | **0.92** | 0.87 |
| adaptive unbounded | 0.88 | 0.67 | 0.65 | **0.89** | 0.83 |
| adaptive bounded | 0.88 | 0.67 | 0.65 | 0.88 | 0.84 |

Eu-core (10 seedów): fuzja OOF najlepsza lub w CI najlepszego we wszystkich 5 reżimach
(bootstrap per reżim: 5/5 OK; compa dominuje, fuzja dokłada +0.01–0.04).

Werdykty real:

- **H3: 10/10 reżimów OK na SNAP** (CollegeMsg + Eu-core; fuzja nigdy istotnie gorsza,
  w 6/10 istotnie lepsza). Po zliczeniu reżimów syntetycznych H3 pozostaje
  **NIEPOTWIERDZONA globalnie** (kontrprzykład stealth K=1).
- **H4: 5/10 OK na SNAP** (fuzja rangowa przegrywa w blokach stealthy/adaptive na
  Eu-core i stealthy na CollegeMsg, gdzie compa dominuje jednostronnie).
- **H5: nie liczone dla real graphs** (odst. 4 — dobrana próba benign za mała na próg 1/1000).
- Enron (8 seedów, komplet 3.12): fuzja OOF najlepsza/w CI najlepszego w 3/5 reżimów
  (blast d=−0.009, adaptive_unbounded d=−0.021, adaptive_bounded CI obejmuje 0);
  **kontrprzykład: stealthy det/emp — compa dominuje (0.91+) i fuzja jest istotnie
  gorsza** (d=+0.010 CI[+0.001,+0.022] / d=+0.012 CI[+0.004,+0.023]).

**Werdykty finalne (globalnie, syntetyczne + real):** H3 **NIEPOTWIERDZONA**
(syntetyczne 10/11, SNAP 10/10, Enron 3/5 — kontrprzykłady: stealth K=1 oraz
Enron stealthy det/emp); H4 **NIEPOTWIERDZONA** (fuzja rangowa przegrywa wszędzie
tam, gdzie jeden detektor dominuje jednostronnie); H5 **NIEPOTWIERDZONA** (10/11,
legal stealth). Fuzja OOF to najsilniejszy wariant fuzji w całym projekcie
(w Enron blast 0.99 vs compa 0.98; CollegeMsg blast 0.96 vs 0.92), ale jej przewaga
nie jest uniwersalna — nie wchodzi do tez A (kryterium 3.3), materiał do rozprawy.

## Obserwacje

1. **Fuzja OOF działa tam, gdzie detektory są zróżnicowane** (syntetyczne legal/stealth,
   SNAP): zysk +0.02–0.06 AUC nad najlepszym singlem, istotny w większości reżimów.
   Kontrast z R14: fuzja LR uczona in-sample (stack) nie transferowała; wersja OOF tak.
2. **Klamra przechodzi przez stealth K=1**: przy ekstremalnej skrytości sygnały są
   słabe i skorelowane — fuzja nie ratuje (K=1: fuzja 0.55 vs ctx 0.61).
3. Fuzja rangowa (bez uczenia) jest odporna, ale przegrywa, gdy jeden detektor
   dominuje jednostronnie (SNAP: compa 0.92 vs reszta <0.87).
4. Kontrola przecieku (odst. 1): OOF AUC ≈ AUC bazowego na teście (±0.05) — brak
   przecieku; fuzja powyżej najlepszego singla to zamierzony efekt komplementarności.

## Decyzja redakcyjna (cz. 3.3 preregu)

H3/H4/H5 **niepotwierdzone globalnie** (kontrprzykłady: stealth K=1, legal stealth H5,
SNAP H4) → fuzja NIE wchodzi do tez A; materiał do rozprawy w R15_PROPOSAL.md.
Metryki incydentowe dodane do A niezależnie (tab:incident, akapit dla analityka).

## Koszty Runpod

- A40 secure EU-SE-1, $0.59/h: syntetyczne (~6 h) + SNAP (~7 h) + Enron (~13 h,
  w tym powtórki po OOM) ≈ 26 h ≈ **$15.4** (budżet powiększony decyzją autora —
  odst. 5; pierwotny limit $10 przekroczony świadomie po decyzji "kontynuuj
  w większym budżecie").
