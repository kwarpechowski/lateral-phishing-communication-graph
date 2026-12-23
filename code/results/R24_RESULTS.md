# R24 — wyniki (prerejestracja `code/experiments/R24_PREREG.md`, zaakceptowana 4c61958; kod 7bd9bc4)

Przebiegi: 22–23.12.2026, M1 Pro, `code/.venv-r18`, `PYTHONHASHSEED=0`, jeden wątek na proces. 732 pliki
częściowe, 0 nieudanych zadań. Pliki: `r24_perseed.csv`, `r24_summary.csv`, `r24_diag.csv`,
`r24_verdicts.csv`, `r24_fusion_perseed.csv`, `r24_fusion_summary.csv`. GNN na Enronie policzony w pełnej
siatce (około 20 min na ziarno, poniżej progu 48 h).

## Kontrole

1. **Odtworzenie.** SNAP, ziarno 0, sześć komórek: LightGBM zgodny z zapisanymi wynikami do 4. cyfry.
   **Enron nie odtwarza starych liczb** (ziarna 0–7: średnia |ΔAUC| compa 0,017, tab_ctx 0,043, tab_1hop 0,078;
   inna liczba zdarzeń ataku). Stary przebieg korzystał z innego parsowania maildira; porównania w R24 są
   wewnątrz jednego przebiegu.
2. Asercja rozłączności przeszła we wszystkich ziarnach.
3. W `appended` po zdarzeniu ataku w jego kubełku nie ma żadnego zdarzenia legalnego (udział 0); w `random`
   ma je 88–100%. Zdarzenia ataku są w obu kolejnościach te same.
4. Generator wariantu podstawowego jest w każdym ziarnie identyczny z oryginałem (asercja).

## Werdykty

| Hipoteza | Spełniona | Opis |
|---|---|---|
| H24-1 (kolejność zawyża `compa`) | **częściowo** (1/3) | blast −0,0004; det +0,000; emp +0,003 — efekt kolejności praktycznie zerowy |
| H24-2 (podział zawyża GNN) | **częściowo** (1/6) | tylko `CollegeMsg` emp (−0,08; po Holmie p = 0,08) |
| H24-3 (`compa` − `tab_ctx` > 0) | **spełniona** (6/6) | +0,26…+0,32 |
| H24-4 (`compa` − GNN > 0) | **spełniona** (6/6) | +0,17…+0,28 |
| H24-5 (ponad numer kubełka) | **częściowo** (11/12) | `compa_w_t`: +0,28…+0,42; `tab_ctx_t`: +0,04…+0,13 (`CollegeMsg` emp nieistotne) |
| H24-6 (look-ahead kontaktów mały) | **częściowo** (6/12) | 6 komórek `compa` jest zerowych z konstrukcji (nie używa kontaktów); **`tab_ctx`: 0 z 6** |
| H24-7 (nie stoi na uśpieniu) | **spełniona** (6/6) | `compa` − `tab_ctx` +0,28…+0,34 |
| H24-8 (fuzja ≥ najlepszy) | **częściowo** (16/21) | nie: `CollegeMsg` adapt. 7 dni i emp, `Eu-core` det, stealth K=2 i K=3 |

## Ustalenia

- **Numer kubełka na realnych grafach.** Przy podziale po ofiarach sam daje AUC 0,70–0,99 (średnie po
  reżimach; blast do 0,99); przy rozłącznym 0,41–0,76. Kaskady zajmują na osi czasu własne kubełki, które
  podział po ofiarach przenosi do testu. Najwyższe wartości przy rozłącznym: reżimy adaptacyjne (0,51–0,76).
- **Detektory bez cechy czasu tracą przy rozłączeniu mało:** `compa` średnio −0,02 (−0,09…0,00), `tab_ctx`
  −0,07 (−0,13…−0,03), GNN −0,02 (−0,20…+0,07). Potencjał przecieku jest duży, wykorzystany w niewielkiej części.
- **Kontakty z przyszłości nie pomagały kontekstowi, tylko mu szkodziły na `CollegeMsg`:** `strict` − podstawowy
  +0,13 (det) i +0,16 (emp); Enron +0,00 i +0,05; `Eu-core` −0,03 i −0,02 (przedziały obejmują zero).
- **Sygnatura czasu wstrzyknięcia zostaje:** sonda czasowa 0,74–0,97.
- **Mało ataków w teście:** 5–16 na ziarno poza blastem; czułości przy 1% FPR są grube.
- **Fuzja:** kaskada domyślna 0,87 wobec 0,83 kontekstu; w reżimach skrytych K=2–3 gorsza od kontekstu.

## Ograniczenie analizy

H24-6 w brzmieniu z prerejestracji obejmowała `compa`, którego cechy nie zależą od kontaktów — to błąd
projektu; sens ma tylko część o `tab_ctx`.

## Skutek dla tekstu (według prerejestracji)

- Tabela realnych grafów: `random` + `joint`. H24-6 nie → kontekst w wariancie `strict` jako główny.
- H24-1 nie (co do wielkości) → piszemy, że efektu kolejności nie stwierdzono.
- H24-3, H24-4, H24-7 tak → wolumetria prowadzi w reżimach skrytych także po rozłączeniu i bez uśpienia.
- H24-8 nie we wszystkich → fuzja nie jest zalecana.
