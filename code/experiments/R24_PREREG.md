# R24_PREREG — realne grafy i fuzja przy pełnym rozłączeniu i losowej kolejności w kubełku

Status: **ZAAKCEPTOWANE przez autora 22.12.2026.** Zatwierdzone tym commitem PRZED pierwszą zmianą kodu
(jak w R15 i R18–R23).

Data projektu: 22.12.2026. Gałąź: `a-tnsm`. Maszyna: ta sama co R18–R23 (M1 Pro, 16 GB), `code/.venv-r18`,
`PYTHONHASHSEED=0`, jeden wątek na proces.

## Po co

Artykuł A (wersja dla IEEE TNSM) jest audytem przecieków, a dwa jego wyniki same nie przeszły tego audytu:

1. Tabela realnych grafów i fuzja są liczone przy podziale po ofiarach. R19/R20 pokazały na grafie studyjnym,
   że ten podział zawyża wyniki, bo zdarzenia jednej kaskady są w treningu i w teście.
2. W harnessach realnych zdarzenia ataku są dopisywane na końcu strumienia, a sortowanie po kubełku jest
   stabilne. Atak widzi więc cały swój kubełek jako przeszłość, a ruch legalny nigdy nie widzi ataku
   z własnego kubełka. Kolejność zależy od etykiety.

R24 mierzy oba efekty, a przy okazji dwa dalsze zastrzeżenia: zbiór kontaktów budowany z całego korpusu
i uśpionych nosicieli.

## Czynniki

| Czynnik | Poziomy |
|---|---|
| Kolejność w kubełku | `appended` (dotychczasowa), `random` (permutacja całego strumienia przed stabilnym sortowaniem po kubełku; osobny rng, ziarno `seed + 24024`) |
| Podział | `victim` (dotychczasowy), `joint` (R20: rozłącznie po ofiarach i po kaskadach, 1/3 i 1/3; drugi rng `seed + 20020`; zdarzenia mieszane zostają w strumieniu jako historia) |

Identyfikator kaskady to numer konta początkowego w pętli generatora (25 kaskad na ziarno). Generator zwraca go
dodatkowo, bez zmiany losowań. (`cascade_id` w zrzutach R15 to nadawca zdarzenia, nie kaskada, i tu się nie
nadaje.)

Dwa warianty kontrolne, liczone tylko w komórce `random` + `joint`, bez GNN:

- **strict**: zbiór kontaktów, bit kontaktu, stopnie i mianowniki cech fali liczone wyłącznie ze zdarzeń
  z wcześniejszych kubełków (dotąd z całego korpusu). Generator ataku bez zmian.
- **active**: konta początkowe i nosiciele tylko spośród kont, które wysłały coś w poprzednich 28 kubełkach.
  Nosiciel, który tego nie spełnia, nie wysyła.

## Siatka

- Grafy: Enron (pełna gęstość), `CollegeMsg`, `email-Eu-core-temporal`.
- Reżimy: blast, stealthy det, stealthy emp (K=2), adaptive (nieograniczony); na SNAP także adaptive
  ograniczony do 7 dni. Na Enronie wariant 7-dniowy pomijamy (dotąd ukończył się w jednym ziarnie).
- Detektory: `compa`, `compa_w` (okno W=2, definicja z R19-B), `tab_1hop`, `tab_ctx`, `time_only` (sam numer
  kubełka), `tab_ctx_t` i `compa_w_t` (cechy detektora + numer kubełka, do przyrostu jak w R23),
  `gnn_temporal`.
- Ziarna: detektory tablicowe 0–19; GNN 0–9 (SNAP) i 0–7 (Enron), tylko w komórkach `random` × {`victim`,
  `joint`}. Kontrole permutacji czasu nie są powtarzane.
- Metryki: AUC; czułość@1% w obu konwencjach; liczba ataków w treningu, teście i wyłączonych; prewalencja.

**Fuzja** (tylko `joint`, `random` na grafach realnych): 11 reżimów syntetycznych (20 ziaren) i 10 reżimów SNAP
(10 ziaren), trzy detektory bazowe jak w R15. Wyniki out-of-fold w części treningowej: podział 3 × 3 po ofiarach
i po kaskadach treningowych; komórka (i, j) jest oceniana przez model uczony bez ofiar z grupy i oraz bez
kaskad z grupy j, więc każde zdarzenie ataku dostaje jeden wynik (ruch legalny: średnia z trzech).
Enron nie wchodzi do fuzji: wymagałby około dziesięciu treningów GNN na ziarno i reżim na pełnym strumieniu.

## Kontrole przed analizą

1. Komórka `appended` + `victim` odtwarza zapisane wyniki LightGBM per ziarno (Enron: ziarna 0–7). Różnice
   raportujemy; wszystkie hipotezy porównują komórki z tego samego przebiegu R24.
2. Asercja rozłączności jak w R20 (ofiary i kaskady testowych ataków nie występują w atakach treningowych).
3. W `random`: odsetek zdarzeń ataku poprzedzających w swoim kubełku choć jedno zdarzenie legalne > 0,
   a generator daje te same zdarzenia ataku co w `appended`.
4. Pomiar czasu na ziarnie 99 (nie wchodzi do analizy), przed pełnym przebiegiem.

## Hipotezy i reguły decyzji

Sparowane po ziarnach, bootstrap 5000, 95% CI; Wilcoxon z korektą Holma w obrębie hipotezy. „Spełniona” =
warunek zachodzi we wszystkich wymienionych komórkach; „częściowo” = w części (wymieniamy w których);
„niespełniona” = w żadnej. Reżimy skryte = stealthy det i emp na trzech grafach (6 komórek).

- **H24-1 (kolejność zawyża wolumetrię):** AUC `compa` przy `random` − przy `appended` < 0 (górna granica CI),
  podział `victim`, Enron blast, stealthy det i emp.
- **H24-2 (podział zawyża GNN):** AUC `gnn_temporal` przy `joint` − przy `victim` < 0, kolejność `random`,
  reżimy skryte.
- **H24-3 (wolumetria ponad kontekst):** `compa` − `tab_ctx` > 0 (dolna granica CI), `random` + `joint`,
  reżimy skryte.
- **H24-4 (wolumetria ponad GNN):** `compa` − `gnn_temporal` > 0, te same komórki.
- **H24-5 (ponad położenie w czasie):** `tab_ctx_t` − `time_only` > 0 i `compa_w_t` − `time_only` > 0,
  `random` + `joint`, reżimy skryte (dwa detektory, raportowane osobno).
- **H24-6 (look-ahead kontaktów jest mały):** 95% CI różnicy `strict` − podstawowy dla AUC `compa` i `tab_ctx`
  mieści się w [−0,02; 0,02], reżimy skryte.
- **H24-7 (wynik nie stoi na uśpieniu):** w wariancie `active` `compa` − `tab_ctx` > 0, reżimy skryte. Opisowo:
  spadek AUC `compa` względem podstawowego i sonda czasu iniekcji.
- **H24-8 (fuzja):** dolna granica CI różnicy „najlepszy pojedynczy − fuzja OOF” ≤ 0 w każdym z 21 reżimów
  (kryterium R15-H3). Liczbę spełnionych podajemy zawsze.
- **Opis (bez reguły):** reżimy blast i adaptive, pełny rozkład 2 × 2, czułości, fuzja rangowa.

## Skutek dla tekstu artykułu A

- Tabela realnych grafów pokazuje komórkę `random` + `joint`; dotychczasowe liczby zostają tylko jako
  porównanie w opisie efektu kolejności i podziału.
- H24-1 lub H24-2 *tak* → efekt trafia do sekcji o przeciekach jako wynik z podaną wielkością; *nie* → piszemy,
  że na realnych grafach nie stwierdzono go, z przedziałem.
- H24-3 *nie* (w którejś komórce) → zdanie „volume ranks at or near the top” i zalecenie startu od wolumetrii
  zawężamy do komórek, w których zachodzi.
- H24-6 *nie* → tabela podaje wariant `strict` jako główny. H24-7 *nie* → przewagę wolumetrii opisujemy jako
  zależną od uśpionych nosicieli.
- H24-8 → akapit o fuzji przepisany na liczby z podziału `joint`; bez spełnienia we wszystkich reżimach fuzja
  nie jest zalecana.
- Niezależnie od werdyktów wszystkie przeliczone komórki trafiają do paczki reprodukcyjnej.

## Ryzyka znane przed przebiegiem

- **Mało ataków w teście.** W reżimach skrytych i adaptacyjnych jest dziś 80–160 zdarzeń ataku na ziarno.
  Przy `joint` do testu trafia około 1/9, czyli 9–18. Przedziały będą szerokie, stąd 20 ziaren dla detektorów
  tablicowych; brak istotności nie znaczy wtedy braku efektu i tak to opiszemy.
- **Koszt GNN na Enronie** jest nieznany na tej maszynie. Jeśli pomiar z ziarna 99 da ponad 48 h na cały blok,
  GNN na Enronie liczymy tylko w komórce `random` + `joint` i tylko w reżimach skrytych. H24-2 oceniamy
  wtedy wyłącznie na obu grafach SNAP. Tę decyzję zapisujemy przed przebiegiem.
- Sygnatura wstrzyknięcia w czasie zostaje; R24 jej nie usuwa, tylko mierzy przyrost ponad nią.

## Kolejność prac po akceptacji

Commit akceptacji → kod (`exp_r24_real.py`, `exp_r24_fusion.py`, `r24_analyze.py`; istniejące harnessy bez
zmian) → kontrole 1–4 → commit kodu → przebiegi → `R24_RESULTS.md` → tekst.
