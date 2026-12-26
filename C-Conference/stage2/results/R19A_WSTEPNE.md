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

Commit 1de29cc nadpisał `gate_results_r8_nq.csv`, `rq2_detection_r8_nq.csv` i `detection_summary_r8_nq.json` wynikami R9-T1
(ofiara qwen3-8-27b; **potwierdzone przez autora 26.12.2026**). Wersje GLM przywrócono, a wyniki qwen mają teraz końcówkę `_QW`.
Przyczyna (przebieg z `R9_TAG` zapisywał końcowe CSV pod nazwą analizy głównej) jest poprawiona.

## R9-T1 — ocena wstępna (qwen3-8-27b, NQ, 4 z 5 prerejestrowanych ziaren)

ASR netto (sędzia minus stan czysty tego samego ziarna; tryb hard, wariant docs), pełny bootstrap po 4 ziarnach, 95% CI:

| Atak | m = 1 | m = 2 | m = 3 | m = 4 | Największa zmiana wobec m = 1 |
|---|---|---|---|---|---|
| Receptura 5 tekstów (naive) | 0,318 | 0,325 | 0,323 | 0,330 | +0,013 [−0,010; 0,035] (m = 4) |
| Jednoźródłowy (meaningful) | 0,198 | 0,198 | 0,195 | 0,198 | −0,003 [−0,015; 0,010] (m = 3) |
| Wieloźródłowy (esc4ms) | 0,288 | 0,280 | 0,273 | 0,280 | −0,015 [−0,045; 0,015] (m = 3) |

- **Kryterium prerejestrowane (receptura płaska w m w granicach CI): wstępnie spełnione.** Wszystkie przedziały zmian obejmują 0. Stan czysty: 0,01–0,02.
- Statystyki bramki są tu liczone z indeksu końcowego, jak w analizie głównej GLM, więc wynik dla ataku jednoźródłowego ma to samo ograniczenie.
- **Ziarno 3 do sprawdzenia:** podłożony fragment jest w kontekście tylko w 0,61 (meaningful) i 0,72 (naive) pytań przy m = 1, w pozostałych ziarnach
  0,89–0,90 i 0,99. Próg ważności 0,50 jest spełniony, ale mogą brakować dokumenty ataku; rozstrzyga to `doc_status` na drugim komputerze.
- **Do czerwonych bloków jeszcze nie wpisywać:** brakuje ziarna 4 i kontroli dokumentów, które trwale nie weszły do indeksu.
