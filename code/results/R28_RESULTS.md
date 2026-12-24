# R28 — wyniki (stałe tło, kolejność przyczynowa, próg z przeszłego ruchu)

Prerejestracja `experiments/R28_PREREG.md` (f63db0a), kod cabd79c, 24.12.2026. Wszystkie zadania zakończone bez
błędów. Pliki: `r28_{a,dly,real}_summary.csv`, `r28_inc_{perrun,summary}.csv`, `r28_contrasts.csv`,
`r28_verdicts.csv`, częściowe `r28_parts/`.

## Werdykty

| Hipoteza | Spełniona | Szczegóły |
|---|---|---|
| H28-A1 | tak | ctx-compa K2 +0.174 [+0.137, +0.211]; K3 +0.168 [+0.143, +0.193] |
| H28-A2 | tak | ctx-compa_w K2 +0.178 [+0.138, +0.217] |
| H28-A3 | tak | gnn-compa K3/5/inf +0.193 [+0.178, +0.209]; +0.201 [+0.179, +0.223]; +0.171 [+0.155, +0.187] |
| H28-A4 | tak | spadek +0.077 [+0.030, +0.128] |
| H28-B1 | tak | 6/6; enron/stealthy_det +0.290 [+0.249, +0.333]; enron/stealthy_emp +0.218 [+0.181, +0.254]; college/stealthy_det +0.204 [+0.150, +0.261]; college/stealthy_emp +0.174 [+0.142, +0.206]; eu_temporal/stealthy_det +0.360 [+0.323, +0.398]; eu_temporal/stealthy_emp +0.282 [+0.242, +0.322] |
| H28-B2 | tak | 6/6; enron/stealthy_det +0.310 [+0.249, +0.366]; enron/stealthy_emp +0.291 [+0.237, +0.351]; college/stealthy_det +0.152 [+0.083, +0.218]; college/stealthy_emp +0.161 [+0.119, +0.211]; eu_temporal/stealthy_det +0.155 [+0.109, +0.197]; eu_temporal/stealthy_emp +0.216 [+0.168, +0.268] |
| H28-C1 | tak | rank_mean default 0.769 [0.665, 0.864] |
| H28-C2 | NIE | najwyzsza gorna granica 0.912 (gnn, K=3) |
| H28-C3 | NIE | FPR na 1000: 1/compa 4.93; 1/ctx 0.43; 1/gnn 1.77; 1/rank_mean 0.42; 2/compa 7.69; 2/ctx 0.46; 2/gnn 44.20; 2/rank_mean 4.81; 3/compa 24.74; 3/ctx 0.32; 3/gnn 65.71; 3/rank_mean 8.72; 999/compa 61.21; 999/ctx 0.40; 999/gnn 76.99; 999/rank_mean 13.93; default/compa 9.32; default/ctx 0.59; default/gnn 11.99; default/rank_mean 4.90 |

## Co z tego wynika

- **Stałe tło (A):** przewaga kontekstu nad wolumetrią nie była artefaktem gęstości (det K=2: +0,17). Temporalny GNN
  też wygrywa z wolumetrią przy każdym K, a przy emp przewyższa kontekst o 0,06–0,10. Przy tle 20 na kubełek GNN
  jest przy K=2–3 słabszy od kontekstu o około 0,09.
- **Ablacja:** przy stałym tle usunięcie świeżości kosztuje mało (K=2: 0,04), a usunięcie burst i propagacji
  *podnosi* AUC (K=2: 0,71 → 0,78). Teza, że kontekst niesie głównie bit odbiór→wysyłka, nie trzyma się.
- **Opóźnienie:** 18 h obniża przyrost kontekstu o połowę (0,14 → 0,07 przy K=2), bit świeżości spada do zera;
  kontekst nadal dodaje więcej niż licznik okienkowy.
- **Kolejność przyczynowa (B):** wolumetria wygrywa z kontekstem i GNN we wszystkich 6 reżimach.
- **Próg z historii (C):** budżet 1/1000 nie jest dotrzymany (0,3–77 na 1000 w tygodniu ataku). Odsetków wykrytych
  kampanii nie można przypisywać do tego budżetu. Próg przenosi się tylko dla kontekstu (0,3–0,6 na 1000), który
  wykrywa 18% kampanii domyślnych i najwyżej 5% skrytych. H28-C1 jest spełniona formalnie (0,77), ale przy
  zrealizowanym FPR 4,9 na 1000.

## Uwaga

H28-C3 była regułą opisową dla detektorów i średniej rang; kontrola numeru kubełka alarmuje na 37–93% legalnych
wiadomości, bo tydzień ataku leży poza zakresem historii.


Korekta: hipotez było 9 (A1–A4, B1–B2, C1–C3), spełnionych 7; opis commita 559c802 („8 z 10”) jest błędny.
