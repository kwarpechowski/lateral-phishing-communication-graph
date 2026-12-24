# R29 — wyniki (kolejność emp, wariant 1-hop, progi alarmów)

Prerejestracja `experiments/R29_PREREG.md` (2438e73), kod 0f49b2a, 24.12.2026. 480 zadań, bez błędów. Pliki:
`r29_{a,dly,inc}_summary.csv`, `r29_inc_perrun.csv`, `r29_contrasts.csv`, `r29_verdicts.csv`, `r29_parts/`.

| Hipoteza | Spełniona | Szczegóły |
|---|---|---|
| H29-A1 | NIE | 0/6; det K1 -0.130 [-0.172, -0.088]; det K2 +0.016 [-0.011, +0.043]; det K3 -0.009 [-0.027, +0.009]; emp2 K1 -0.058 [-0.123, +0.005]; emp2 K2 -0.061 [-0.090, -0.030]; emp2 K3 -0.048 [-0.065, -0.030] |
| H29-A2 | tak | K2 +0.043 [+0.029, +0.055]; K3 +0.017 [+0.008, +0.025] |
| H29-A3 | tak | K2 +0.026 [+0.005, +0.049] |
| H29-A4 | tak | K2 +0.046 [+0.003, +0.087]; K3 +0.068 [+0.032, +0.103] |
| H29-A5 | NIE | K1 +0.090 [-0.005, +0.176]; K2 +0.140 [+0.108, +0.173]; K3 +0.181 [+0.151, +0.209]; K5 +0.161 [+0.132, +0.186]; K999 +0.171 [+0.147, +0.198] |
| H29-C1 | NIE | win/fixed/compa: 1.52-6.91 |
| H29-C2 | NIE | win/fixed/gnn: 0.83-5.64 |
| H29-C3 | NIE | win/rolling/compa: 0.86-2.08; win/rolling/ctx: 0.50-0.96; win/rolling/gnn: 0.94-2.13; win/rolling/rank_mean: 0.33-1.37 |
| H29-C4 | NIE | trzymaja budzet: cum/fixed/ctx, cum/rolling/ctx, win/fixed/ctx, win/rolling/ctx; najlepsza domyslna cum/fixed/ctx 0.224 [0.175, 0.277] |
| H29-C5 | tak | najwyzsza gorna granica 0.048 (win/rolling/ctx, K=3) |

## Co z tego wynika

- **Statystyki kaskadowe nie wnoszą nic ponad 1-hop** (0/6; przy emp2 pełny kontekst jest gorszy). Przewaga na grafie
  studyjnym nad wolumetrią to przewaga cech 1-hop (kontakt, rytm, stopnie).
- Bit świeżości dodaje 0,02–0,04 przy det; przy opóźnieniu 18 h nie dodaje nic.
- emp2 (poprawna kolejność): 1-hop i GNN nadal ponad wolumetrią od K=2; przy K=1 różnice nieistotne.
- **Progi:** żadna reguła okienkowa nie przeszła w całości; przy wejściach okienkowych i progu kroczącym FPR
  wynosi 0,3–2,1 na 1000 (przekroczenia granic niewielkie). Kontekst trzyma budżet w każdej kombinacji, ale wykrywa
  17–22% kampanii domyślnych i najwyżej 6% skrytych.

Reguła zakończenia z prerejestracji: kolejnych przebiegów przed wysłaniem nie planujemy.
