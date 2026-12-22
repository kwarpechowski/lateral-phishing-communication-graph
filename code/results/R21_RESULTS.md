# R21 — wyniki (prerejestracja `code/experiments/R21_PREREG.md`, zaakceptowana c876429; kod 598ac1b)

Przebiegi: 22.12.2026, 08:22–08:48, 44 zadania, 20 ziaren, `PYTHONHASHSEED=0`, jeden wątek na proces,
`code/.venv-r18`. Pliki: `r21_perseed.csv`, `r21_diag.csv`, `r21_verdicts.csv`, `r21_auc_summary.csv`,
`r21_diag_summary.csv`, `r21_descriptive_contrasts.csv` (skrypt `experiments/r21_analyze.py`).

## Werdykty (`r21_verdicts.csv`)

| hipoteza | wynik |
|---|---|
| H21-1 świeżość niesie przewagę (det K=1–2, oba podziały) | spełniona: tab_ctx − ctx_nofresh +0,07…+0,11, wszystkie dolne granice > 0 |
| H21-2 fala nie dokłada > 0,02 (det K=2–3, oba podziały) | spełniona: tab_ctx − ctx_nowave od −0,02 do −0,01, górne granice < 0,02 |
| H21-3 fala bez świeżości ponad kontrolą (det K=2–3, joint) | spełniona: ctx_nofresh − time_only +0,14 i +0,12 |
| H21-4 kontekst ponad kontrolą przy opóźnieniu 3 kubełków (K=2–3, joint) | **niespełniona**: +0,00 [−0,04; 0,04] i +0,02 [−0,01; 0,04] |
| H21-5 kontekst ponad COMPA przy opóźnieniu 3 kubełków (K=2–3, joint) | spełniona: +0,05 [0,02; 0,09] i +0,06 [0,03; 0,10] |

## Najważniejsze liczby (`r21_auc_summary.csv`, `r21_diag_summary.csv`)

- Det, AUC (joint, K=2): kontekst 0,81; bez świeżości 0,69; bez fali 0,81; sam bit świeżości 0,79;
  kontrola 0,56. Świeżość nadawcy w tygodniu ataku: atak 0,84, tło 0,26.
- Fala (burst + propagacja) niesie sygnał ponad kontrolą, ale jest redundantna wobec świeżości.
- Atakujący opóźniający przekazanie o 3 kubełki (det_d3, joint, K=2): kontekst 0,62 wobec 0,80 bez
  opóźnienia (det_nowrap); kontrola 0,62 (wyższa niż 0,54 bez opóźnienia); COMPA 0,57; COMPA z oknem 0,65.
  Świeżość ataku spada do poziomu tła (0,28 wobec 0,25). Przy opóźnieniu 6: kontekst 0,63, kontrola 0,66.
- Obrońca z oknem W=6 wobec det_d6 (R21-C): kontekst 0,62–0,65, bez poprawy; świeżość tła rośnie do
  0,42–0,66.
- Opóźnienie z odrzucaniem wysyłek za końcem tygodnia zmniejsza atak (det_d3 K=2: 233 wobec 273
  zdarzeń) i podnosi kontrolę numeru kubełka; część spadku kontekstu wobec kontroli to więc wzrost
  kontroli, a nie tylko spadek kontekstu.
- emp: przy K≥2 fala i świeżość są redundantne (bez fali i bez świeżości AUC prawie bez zmian); przy
  K=1 sygnał niesie fala (0,64 → 0,53 bez fali, joint).
- emp2 (tło ×3): ani kontekst, ani jego warianty nie wychodzą ponad kontrolę przy K≤5.

## Skutek dla tekstu (według reguł prerejestracji)

- H21-1/H21-2 *Tak* → T1(a), streszczenia, 5.8, 8.5.1, 9.1: przewagę kontekstu w det niesie następstwo
  odbiór → wysyłka (świeżość nadawcy); burst i propagacja opisane jako redundantne (H21-3: same niosą
  sygnał ponad kontrolą).
- H21-4 *Nie* → T1(a), 8.5.1, 9.1: atakujący, który opóźnia przekazanie o więcej niż W, omija kontekst
  ręczny (kontekst nie wychodzi ponad kontrolę); twierdzenie o kanale „odporniejszym na piszącego
  atakującego” usuwane albo zawężane do atakującego, który nie kontroluje opóźnienia.
- H21-5 *Tak* → przy opóźnieniu kontekst nadal wygrywa z COMPA bez okna, ale nie z COMPA z oknem
  (0,62 wobec 0,65, opisowo).
