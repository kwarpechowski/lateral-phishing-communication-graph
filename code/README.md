# Reproducibility package — paper B (journal version, Computers & Security)

## Mapa „plik wyników → tabela/figura w papierze"

| Plik w `results/` | Tabela / figura w B-Journal |
|---|---|
| `exp_multiplex.csv` | Tab. inv1 (cross-layer grid, default), Tab. fabrication (krzywa fałszerza) |
| `exp_tc_ablation.csv` (+ `_perseed`) | Tab. ablation (rozszczepienie known-sender / in-rhythm) |
| `exp_osint_shuffle.csv` | Kontrola tasowania OSINT (tekst, Sec. 5.2) |
| `exp_tc_split.csv` | Przekroje (known-sender / in-rhythm / new-sender; tekst Sec. 5.2) |
| `exp_layer_selection.csv` | Forward selection + leave-one-out (tekst Sec. 5.2) |
| `exp_extended` → `exp_ablation.csv` | Fig. ablation (kumulatywna ablacja warstw) |
| `exp_layer_by_threat.csv` | Fig. by-threat (OSINT vs czas per zagrożenie) |
| `exp_sensitivity_{offhours,mimic,N}.csv` | Przebiegi szumu i N (tekst Sec. 5.2; kolumny `oracle_*` → suplement) |
| `exp_topology_correlation.csv` | Tab. topo (dekorelacja topologii) |
| `exp_susceptibility.csv` (+ `_perseed`) | Tab. susc (podatność: kanały + seniority + próg grupowy) |
| `exp_consistency.csv` (+ `_perseed`) | Cztery jawne miary spójności (tekst Sec. 5.2) |
| `exp_content_fusion.csv` | Tab. content (granica graf–treść) |
| `exp_gnn_consistency.csv` | Kontrola GNN (tekst Sec. 5.5; warianty oracle → suplement) |
| `exp_enron_*.csv` | Tab. enronsplit + Fig. Enron audit (rytm-leak) |

Generatory tabel: `analysis/gen_tables.py` (`fabrication, inv1, topo, susc, content, enronsplit`
→ `gen_tables/*.tex`); figury: `analysis/plot_figures.py` + `analysis/plot_org_case.py`
→ `paper/figures/*.pdf`. Bootstrap CI: `analysis/boot_ci.py` (źródło `results/ci/*_ci.csv`).

## Oś czasowa symulacji (BJ1/M1)

Część syntetyczna używa osi trzech tygodni (`experiments/week_axis.py`):
tygodnie 0–1 to historia (buduje rytm nadawcy), tydzień 2 to zdarzenia klasyfikowane.
Rytm estymuje `rhythm_est.estimated_rhythm` (week_length=20) wyłącznie z wcześniejszych
tygodni; NaN = brak historii nadawcy. Warianty z rytem-oracle (z generatora) są tylko
kontrolami i trafiają do suplementu.

## Uruchomienie

```bash
python experiments/exp_multiplex.py        # siatka inv1 + krzywa fabrykacji (20 seedów)
python experiments/exp_tc_ablation.py      # ablacja known/in-rhythm (20 seedów)
python experiments/exp_susceptibility.py   # podatność + próg grupowy (20 seedów)
# ...pozostałe exp_*.py analogicznie
python analysis/boot_ci.py                 # przelicz CI z plików *_perseed.csv
python analysis/gen_tables.py              # regeneruj tabele .tex
python analysis/plot_figures.py            # regeneruj figury
```

Zależności: `requirements.txt` (LightGBM, scikit-learn, matplotlib, pandas; GNN: torch CPU).
