# R20_RESULTS — podział rozłączny jednocześnie po ofiarach i po kaskadach

Prerejestracja: `experiments/R20_PREREG.md` (zaakceptowana cb72dd5). Kod: `r20` a4a6e27. Przebiegi:
21.12.2026, Apple M1 Pro, `code/.venv-r18`, `PYTHONHASHSEED=0`, jeden wątek na proces, 20 ziaren.
Werdykty: `r20_verdicts.csv` (`experiments/r20_analyze.py`). Asercja rozłączności przeszła w każdym ziarnie.

## Wielkość zbiorów (`r20_split_summary.csv`)

Ataki w teście na ziarno: det/emp K=1 ok. 7, K=2 ok. 29–30, K=3 ok. 59–62, blast ok. 130; emp2 K=1 ok. 2,
K=2 ok. 8. Prewalencja w teście 0,24–0,25 (emp2: 0,07–0,12). Wyniki przy K=1 (i całe emp2) mają szerokie CI.

## Werdykty

| Hipoteza | Wynik | Werdykt |
|---|---|---|
| H20-1: kontrola numeru kubełka ≤ 0,55 | hierarchia 0,53; skryty det 0,52/0,56/0,58, emp 0,55/0,54/0,59 (K=1/2/3) | **częściowo** (hierarchia, det K=1, emp K=2 tak; pozostałe tuż powyżej) |
| H20-2: kontekst − kontrola > 0 | det K=1 +0,16 [0,06; 0,25]; det K=2 +0,25 [0,21; 0,29]; emp K=2 +0,15 [0,10; 0,20]; emp K=1 +0,09 [−0,00; 0,18] | **spełniona** w 3 z 4 (emp K=1 nie) |
| H20-3: kontekst − COMPA > 0 | det K=2 +0,28; det K=3 +0,17; emp K=2 +0,20 (wszystkie CI > 0) | **spełniona** |
| H20-4: GNN − COMPA > 0 przy K=2 | det +0,00 [−0,04; 0,05]; emp +0,03 [−0,00; 0,06] | **niespełniona** |
| H20-5: kontekst − COMPA z oknem > 0 | det K=2 +0,17; K=3 +0,05 (CI > 0) | **spełniona** |

## Opis (`r20_auc_summary.csv`, `r20_hier_summary.csv`)

- Hierarchia detektorów przy podziale joint: kontekst 0,83, GNN 0,80, COMPA 0,75, kontrola 0,53
  (czułość@1%: COMPA 0,23, kontekst 0,10, GNN 0,09).
- Uprząż skryta, AUC (det): kontekst 0,68/0,81/0,73/0,75/0,81, GNN 0,53/0,53/0,62/0,74/0,82,
  COMPA 0,50/0,52/0,56/0,59/0,58, COMPA z oknem 0,48/0,64/0,68/0,70/0,80 (K=1/2/3/5/blast).
- GNN odzyskuje przewagę nad COMPA dopiero od K=5; przy K≤3 jest blisko kontroli.
- emp2: kontekst przy K=2–3 poniżej kontroli (0,52 wobec 0,65; 0,61 wobec 0,66), przy bardzo małej
  liczbie ataków w teście.

## Skutki dla tekstu

1. **T1(a), streszczenia:** przy pełnej rozłączności kontekst ręczny jest ponad kontrolą od K=1 w det
   i od K=2 w emp (jak dotąd, ale już przy kontroli bez zawyżenia), a kontrast kontekst − COMPA przeżywa
   z zapasem (+0,17–0,28). Kontekst wygrywa też z licznikiem okienkowym.
2. **GNN temporalny:** przewaga nad COMPA przy K=2 znika (H20-4 niespełniona); przewaga GNN w reżimie
   skrytym przy podziale po ofiarach była efektem kaskad wspólnych dla treningu i testu. GNN prowadzi
   dopiero od K=5 i w blaście.
3. **Warunek (ii):** podział rozłączny po ofiarach i kaskadach staje się wymaganiem; kontrola numeru
   kubełka spada przy nim do 0,52–0,59.
4. **emp2:** zastrzeżenie zostaje (kontekst poniżej kontroli przy K=2–3), z adnotacją o liczbie ataków.

## Korekta (22.12.2026, po przeglądzie rozprawy)

Zdania „GNN odzyskuje przewagę nad COMPA dopiero od K=5” (wyżej) są nieścisłe: według
`r20_descriptive_contrasts.csv` przy K=3 GNN − COMPA wynosi +0,06 [0,01; 0,10] (det) i +0,06 [0,03; 0,09] (emp);
ponad kontrolę numeru kubełka GNN wychodzi dopiero od K=5. Kontrolę przy trzech podziałach opisuje
`r20_control_split.csv` (skrypt `experiments/r20_control_split.py`).
