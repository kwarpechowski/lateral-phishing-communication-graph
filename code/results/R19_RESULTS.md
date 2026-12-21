# R19_RESULTS — bloki lokalne B, C, D, E (A czeka na przebiegi z LLM)

Prerejestracja: `experiments/R19_PREREG.md` (zaakceptowana 69544e9). Kod: `r19-code` 8948b99
(B–E), b26fad2 (A). Przebiegi: 21.12.2026, Apple M1 Pro, `code/.venv-r18`, `PYTHONHASHSEED=0`,
jeden wątek na proces. Werdykty: `r19_verdicts.csv` (`experiments/r19_analyze.py`).
Tryb `victim` uprzęży skrytej odtwarza istniejące wyniki LightGBM co do cyfry (próba ziarna 0).

## R19-B — COMPA z oknem W=2 (uprząż skryta, 20 ziaren)

| Hipoteza | Wynik | Werdykt |
|---|---|---|
| H19-B1: compa_w − compa > 0 (det) | K=2: +0,12 [0,10; 0,14]; K=3: +0,13 [0,11; 0,14] | **spełniona** |
| H19-B2: kontekst − compa_w > 0 (det) | K=2: +0,15 [0,12; 0,17]; K=3: +0,06 [0,04; 0,07] | **spełniona** |

AUC (`r19_B_auc_summary.csv`), det: compa 0,51/0,54/0,56/0,61/0,59 → compa_w 0,52/0,66/0,69/0,72/0,81
(K=1/2/3/5/blast); kontekst 0,72/0,81/0,75/0,76/0,82. Pod emp2 compa_w ≈ compa (0,50–0,61).
Wniosek: asymetria okien odpowiadała za część załamania COMPA, ale kontekst ręczny wygrywa także
z licznikiem okienkowym przy K=2–3 (det).

## R19-C — podział rozłączny po kaskadach

| Hipoteza | Wynik | Werdykt |
|---|---|---|
| H19-C1: time_only (hierarchia) cascade − victim < 0 | −0,17 [−0,20; −0,13] (0,67 → 0,51) | **spełniona** |
| H19-C2: kontekst − time_only > 0 przy podziale cascade | det K=1: +0,21; K=2: +0,24; emp K=1: +0,12 [0,05; 0,20]; K=2: +0,16 | **spełniona** (wszystkie 4) |

Kontrola samego numeru kubełka przy podziale po ofiarach była zawyżona przez zapamiętywanie kubełków
kaskad wspólnych dla treningu i testu; przy podziale po kaskadach spada do poziomu losowego
(hierarchia 0,51; uprząż skryta 0,50–0,58), a kontekst ręczny jest ponad nią także przy K=1 w obu
harmonogramach.

**Ustalenie spoza hipotez (opisowe, do ujawnienia):** GNN temporalny przy podziale po kaskadach traci
wyraźnie więcej niż kontekst ręczny (`r19_C_auc_summary.csv`, `r19_C_hier_summary.csv`):

| | victim | cascade |
|---|---|---|
| hierarchia: GNN / kontekst / COMPA | 0,81 / 0,86 / 0,77 | 0,79 / 0,81 / 0,75 |
| skryty det K=1: GNN / kontekst | 0,58 / 0,72 | 0,49 / 0,71 |
| skryty det K=2: GNN / kontekst | 0,72 / 0,81 | 0,57 / 0,79 |
| skryty det K=3: GNN / kontekst | 0,74 / 0,75 | 0,65 / 0,72 |
| skryty emp K=2: GNN / kontekst | 0,63 / 0,70 | 0,55 / 0,71 |

Część wyniku GNN w reżimie skrytym przy podziale po ofiarach pochodzi więc z kaskad wspólnych dla
treningu i testu. Dotyczy to też wniosków R18-A (przewaga GNN nad COMPA pod emp2), liczonych przy
podziale po ofiarach.

## R19-D — FB15k-237 z fabrykatami wstawionymi do grafu (10 ziaren)

| Hipoteza | Wynik | Werdykt |
|---|---|---|
| H19-D1: suma stopni pod path-preserving ≤ 0,60 | 0,70 [0,70; 0,70] | **niespełniona** — przewaga sumy stopni nie była artefaktem asymetrii |
| H19-D2 (opis): CN cz.@1% w konwencji oczekiwanego budżetu | marginal 0,024, hr 0,025, path 0,000 (reguła deterministyczna: 0) | opis |

Przy wstawieniu i symetrycznym liczeniu: CN 0,69 (marginal, hr) i 0,62 (path; wcześniej 0,56),
suma stopni 0,51–0,52 (marginal, hr) i 0,70 (path) (`r19_D_summary.csv`).

## R19-E — skład ataków na Enronie (20 ziaren)

- Atakujący off-graph będący kontaktem ofiary: 1,5% (pełna historia), 1,2% (wczesne 60%).
- Pełny multipleks (split, konwencja oczekiwanego budżetu): cz.@1% 0,179 ogółem, **0,306 off-graph,
  0,055 przejęcia**; AUC 0,83 / 0,91 / 0,75.
- Maildir odtworzony z Kaggle odtwarza tab. 6.5 w przybliżeniu (0,179 wobec 0,168; AUC 0,83 wobec 0,82).

## Skutki dla tekstu (według prerejestracji)

1. **T1(a), streszczenia, 5.8 (R19-B, H19-B2 tak):** „łamie detekcję wolumetryczną” może wrócić
   z zastrzeżeniem: licznik okienkowy odzyskuje 0,12–0,13 AUC, ale kontekst ręczny wygrywa i z nim.
2. **Zastrzeżenie o kontroli numeru kubełka (R19-C):** kontrola przy podziale po ofiarach była zawyżona
   przez zapamiętywanie; przy podziale po kaskadach kontekst ręczny jest ponad nią od K=1 w obu
   harmonogramach. Zastrzeżenie „przy K=1 tylko w det” odpada.
3. **GNN temporalny (ustalenie spoza hipotez):** wyniki GNN w reżimie skrytym trzeba opisać jako
   częściowo zawyżone przez kaskady wspólne dla treningu i testu.
4. **7.8 (R19-D):** „sygnał nie znika, on się przesuwa” zostaje; „brak punktu pracy” uzupełniony
   wartością 2,4×FPR w konwencji oczekiwanego budżetu.
5. **6.10, RQ3 (R19-E):** zmierzony skład i czułość rozbita na kanały zamiast „nie zmierzono”.
