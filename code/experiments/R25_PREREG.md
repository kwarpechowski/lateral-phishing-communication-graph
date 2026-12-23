# R25_PREREG — pozostałe wyniki artykułu A przy pełnym rozłączeniu

Status: **ZAAKCEPTOWANE przez autora 23.12.2026.** Zatwierdzone tym commitem PRZED pierwszą zmianą kodu.

Data projektu: 23.12.2026. Stan startowy: `main` bcceb96. Maszyna: M1 Pro, `code/.venv-r18`,
`PYTHONHASHSEED=0`, jeden wątek na proces.

## Po co

Artykuł A (IEEE TNSM) krytykuje podział po ofiarach, a cztery jego fragmenty nadal na nim stoją: tabela alarmów
na kampanię oraz akapity o fan-oucie, szumie etykiet i nowych organizacjach. R25 liczy je przy podziale
rozłącznym.

## Co już jest policzone i nie jest liczone ponownie

**Fale legalne** (piąty taki akapit): przebiegi fuzji w R24 liczyły pięć reżimów `legal` przy podziale `joint`
dla `compa`, `ctx` i GNN, z AUC i czułością (`r24_fusion_perseed.csv`). Te liczby **znamy** (np. kontekst
baseline 0,83, fale trudne 0,80; COMPA 0,75 → 0,73; GNN 0,81 → 0,79), więc nie stawiamy tu hipotez. Akapit
zostanie przepisany z tych plików. Znamy też AUC kaskady domyślnej i reżimów skrytych przy `joint`; **nie**
znamy udziałów wykrytych kampanii (blok A).

## Podziały

`victim` (dotychczasowy) i `joint` (R20: 1/3 ofiar i 1/3 kaskad do testu, zdarzenia mieszane poza treningiem
i testem). Identyfikator kaskady to numer konta początkowego. Gdy generator go nie zwraca (`cascadebench`),
wyprowadzamy go ze źródła jak w R24 i sprawdzamy, że zdarzenia są identyczne z oryginałem. W bloku D „kaskada”
to kampania jednego nadawcy (bez propagacji), więc `joint` rozdziela też nadawców ataku. W każdym bloku
dodatkowo kontrola `time_only` (sam numer kubełka). Oba podziały w każdym bloku.

## Bloki

| Blok | Środowisko | Siatka | Detektory | Ziarna |
|---|---|---|---|---|
| A — alarmy na kampanię | graf studyjny | kaskada domyślna; skryty emp K = 1, 2, 3, blast | COMPA, kontekst, GNN temporalny, średnia rang | 20 |
| B — szum etykiet | `cascadebench`, 600 kont, skryty K=3 | szum 0, 5, 10, 20% w treningu | panel `exp_cb_stealth.py` | 20 |
| C — fan-out bez propagacji | `cascadebench`, p_inf = 0 | F = 1, 2, 3, 5 | panel `exp_cb_stealth.py` | 20 |
| D — nowe organizacje | `exp_cascade.py`, podział po organizacjach | 19, 30, 200 firm; 120 epok (jak R18-C) | COMPA, kontekst, GNN temporalny | 10 |

W bloku D podział `joint` oznacza: test = ofiary z firm testowych i kaskady testowe; trening = ofiary spoza tych
firm i kaskady spoza testu. Blok A przy kalibracji progu i remisach używa reguł z `analysis/a_incident.py`
(budżet 1, 5, 10 na 1000 legalnych; próg ze zbioru testowego, łączony po ziarnach, gdy ziarno ma mniej niż 1000
wiadomości legalnych). Kampanie liczymy tylko testowe.

(Litery bloków w kodzie i wynikach jak w tabeli.)

## Kontrole przed analizą

1. Komórki `victim` odtwarzają zapisane wyniki (`a_incident.csv`, `cb_labelnoise*.csv`,
   `cb_surgical_fanout*.csv`, `*_org_weeks3_r18e120*.csv`). Różnice raportujemy.
2. Asercja rozłączności jak w R20.
3. Pomiar czasu na ziarnie 99 przed pełnym przebiegiem.

## Hipotezy (wszystkie przy `joint`)

Sparowane po ziarnach, bootstrap 5000, 95% CI. Każda odpowiada zdaniu, które dziś jest w artykule.

- **H25-1:** przy budżecie 1/1000 na kaskadzie domyślnej COMPA wykrywa więcej kampanii niż kontekst i niż GNN
  (dolne granice CI > 0).
- **H25-2:** przy skrytym K ≤ 2 żaden detektor (bez średniej rang i z nią — raportowane osobno) nie wykrywa przy
  budżecie 1/1000 więcej niż 15% kampanii (górna granica CI ≤ 0,15).
- **H25-3:** szum 20% obniża AUC GNN bardziej niż COMPA: (GNN₀ − GNN₂₀) − (COMPA₀ − COMPA₂₀) > 0.
- **H25-4:** przy fan-oucie 1 COMPA, kontekst i hopper są na poziomie losowym (CI AUC w [0,45; 0,55]).
- **H25-5:** przy fan-oucie 2, 3, 5 COMPA i GNN wychodzą ponad `time_only` (dolne granice CI > 0).
- **H25-6:** przy 200 firmach kontekst ma wyższe AUC niż GNN.
- **H25-7:** czułość@1% GNN nie spada istotnie od 19 do 200 firm (dolna granica CI różnicy 19 − 200 ≤ 0).

## Skutek dla tekstu

- Tabela alarmów i akapity pokazują liczby `joint`; `victim` tylko tam, gdzie pokazuje wielkość przecieku.
- H25-1…H25-7 *tak* → zdanie zostaje; *nie* → zdanie zastępujemy wynikiem z przedziałem, bez łagodzenia.
- Zdanie „wyniki w tej sekcji pochodzą z podziału po ofiarach” znika tylko, gdy wszystkie bloki są policzone.

## Ryzyka znane przed przebiegiem

- Przy `joint` kampanii testowych jest około 1/3 (ok. 6–10 na ziarno), z ofiarami tylko testowymi, więc udziały
  wykrytych kampanii nie są wprost porównywalne z dotychczasowymi i mają szerokie przedziały.
- Przy K=1 i fan-oucie 1 zdarzeń ataku w teście może być kilka.
- Czas całości nie jest zmierzony; spodziewam się kilku godzin. Zmierzy go ziarno 99.

## Uzupełnienie po akceptacji, przed kodem (opisowe, bez zmian w hipotezach)

Przy przeglądzie wejścia do bloku A: dotychczasowa tabela alarmów (`analysis/a_incident.py` na zrzutach
`results/scores`) liczy kampanie i próg na **całym tygodniu ataku, łącznie ze zdarzeniami treningowymi**
ocenionymi przez model na nich uczony (`cascade_default`, ziarno 0: 506 z 734 zdarzeń ataku to treningowe).
Blok A zgodnie z tekstem wyżej liczy tylko kampanie testowe. Dodajemy komórkę kontrolną `victim` + tylko test,
żeby rozdzielić efekt liczenia na treningu od efektu podziału; kontrola 1 (odtworzenie `a_incident.csv`)
dotyczy komórki `victim` + cały tydzień.
