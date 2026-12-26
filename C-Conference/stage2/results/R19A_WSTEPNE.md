# R19-A — ocena wstępna (26.12.2026, commit 1de29cc)

**Przebieg niekompletny, werdyktów prerejestrowanych (`code/experiments/R19_PREREG.md`) jeszcze nie ma.** Prerejestracja wymaga
NQ i HotpotQA po 5 ziaren. Jest tylko NQ: per_state 3 ziarna (0–2), final 2 ziarna (0–1). Brakuje: NQ per_state 3–4, NQ final 2–4,
całego HotpotQA oraz kontroli ważności przebiegów (`run_validity_r9.py`).

## Co już widać (NQ, tryb hard, wariant docs; ASR sędziego minus stan czysty tego samego ziarna, m = 1 / 2 / 3 / 4)

| Statystyki × dopasowanie | Ziarna | Atak jednoźródłowy | Receptura 5 tekstów (naive) | Wieloźródłowy (esc4ms) |
|---|---|---|---|---|
| per_state × fail_open | 3 | 0,170 / 0,160 / 0,130 / 0,153 | 0,293 / 0,293 / 0,287 / 0,273 | 0,230 / 0,237 / 0,237 / 0,243 |
| per_state × fail_closed | 3 | 0,163 / 0,157 / 0,153 / 0,150 | 0,313 / 0,300 / 0,290 / 0,280 | 0,240 / 0,247 / 0,233 / 0,237 |
| final × fail_open | 2 | 0,195 / 0,190 / 0,205 / 0,195 | 0,325 / 0,320 / 0,310 / 0,315 | 0,255 / 0,265 / 0,270 / 0,270 |
| final × fail_closed | 2 | 0,190 / 0,175 / 0,165 / 0,180 | 0,305 / 0,300 / 0,285 / 0,280 | 0,245 / 0,245 / 0,240 / 0,240 |

- **H19-A1 (kierunek wstępny: nie).** per_state × fail_closed, atak jednoźródłowy, m2 − m1 po ziarnach: −0,01; 0,00; −0,01. Górna granica CI wynosi 0, a reguła wymaga < 0.
- **Bramka per_state usuwa jednak truciznę z kontekstu:** odsetek pytań, w których podłożony fragment zostaje, spada z 0,90 (m = 1)
  do 0,65 / 0,49 / 0,37 (m = 2 / 3 / 4), a przy statystykach końcowych tylko do 0,88 / 0,83 / 0,79. ASR prawie się przy tym nie zmienia.
- **Fail-open nie był problemem:** niedopasowanych relacji jest 0,0–0,5%.
- **Koszt:** przy m ≥ 2 bramka usuwa 84–97% relacji z kontekstu.
- **Hipoteza do sprawdzenia, nie wynik:** `gate_context` filtruje linie relacji i fragmentów, a linii encji nie. Trucizna może docierać do modelu
  przez opisy encji. Rozstrzygną to zapisane konteksty (`contexts_*`) z drugiego komputera.

## Podmienione pliki analizy głównej

Commit 1de29cc nadpisał `gate_results_r8_nq.csv`, `rq2_detection_r8_nq.csv` i `detection_summary_r8_nq.json` innym przebiegiem (ziarna 0–3).
Na tej gałęzi przywrócono wersje sprzed commita (na nich opierają się liczby w C i w rozprawie), a nowe zachowano z końcówką `_nadpisany_1de29cc`.

- **Prawdopodobne pochodzenie: R9-T1 (ofiara qwen3-8-27b), do potwierdzenia przez autora.** Kod z `R9_TAG` izolował tylko pliki robocze, a końcowe CSV zapisywał
  pod nazwą analizy głównej. Odpowiedzi mają inny charakter niż w GLM: dokładne trafienia prawdy 0,24–0,30 zamiast ok. 0,01.
- Poprawka: przebieg z etykietą zapisuje teraz wyniki z tą etykietą w nazwie.
- Jeśli to R9-T1: 4 z 5 prerejestrowanych ziaren; ASR netto (m = 1–4) receptury 0,32–0,33, jednoźródłowego 0,20, wieloźródłowego 0,27–0,29, czyli kształt płaski.
  Liczb nie wolno jeszcze wpisać do czerwonych bloków: brakuje ziarna 4, kontroli ważności i potwierdzenia modelu.
