# Data and code for: Validating a knowledge store that writes to itself: Planted claims in retrieval-augmented loops

K. Warpechowski, P. Kuraś, D. Kleczyński, B. Księżopolski

DOI: 10.5281/zenodo.25866298

## Contents
- `code/` synthetic loop (`e_loop/`, `run_*.py`), live loop (`layer2/`), figure scripts; `code/results/` per-run results of the synthetic loop
- `results/` per-run records and summaries of the live loop
- `scripts/` analyses without model calls
- `make_tables.py`, `tables/` every table and number of the paper, generated from the result files
- `PLAN.md` the pre-registration log (Polish, authoritative), `PLAN_EN.md` unofficial English translation
- `figures/` figures of the paper and supplement
- `MANIFEST.sha256` checksums

## Reproduce without a language model
    python make_tables.py
    python code/layer2/analyze_live6.py
    python scripts/replay_live6.py
    python scripts/posthoc_live6.py

Figures and the synthetic loop need the packages in `requirements.txt`. The live runs need an OpenAI-compatible endpoint given in `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL`.

## Model
The judge was GLM-5.3. The endpoint alias was `glm-5-2`; the only set that stored the server's model field (set L8) reads `glm-5.2`. According to the authors' information the model served was GLM-5.3.

## Licences
Code, results and documentation: CC BY 4.0. Data derived from SciQ (`code/layer2/data/`, question and support texts inside result files): CC BY-NC 3.0, Welbl, Liu and Gardner (2017), Hugging Face `allenai/sciq`, revision 2c94ad3e.
`code/layer2/filters_live4.py` contains a port of one function of TrustRAG (github.com/HuichiZhou/TrustRAG, commit 11dcea0); the terms of that repository apply to it.

## Tables and figures: which script makes what

All table files and number macros are written by `python make_tables.py` from stored result files; the last column names the script that produced those files. Runs of the live loop call a language model and need API access.

| In the paper | File | Function in `make_tables.py` | Inputs | Inputs produced by |
|---|---|---|---|---|
| Table 2 | `tables/tab_round5.tex` | `round5_table` | round5_bootstrap.json | code/run_round5.py, bootstrap_round5.py |
| Table 3 | `tables/tab_live3.tex` | `live3_table` | layer2_live3.json | code/layer2/sciq_live3.py, analyze_live3.py, analyze_live3_posthoc.py |
| Table 4 | `tables/tab_live6.tex` | `live6_tables` | layer2_live6.json, layer2_live6_summary.json | code/layer2/sciq_live6.py, analyze_live6.py |
| Table S1 | `tables/tab_runs.tex` | `runs_table` | code/results/*_runs*.csv | code/run_pilot.py, run_round2.py to run_round5.py |
| Table S2 | written by hand in `supplement.tex` | -- | PLAN.md, summaries | -- |
| Table S3 | `tables/tab_deltaT.tex` | `review_stats` | round4_runs.csv, round4_bootstrap.json | code/run_round4.py, bootstrap_bstar.py |
| Table S4 | `tables/tab_curves.tex` | `curves_table` | round2_runs.csv | code/run_round2.py |
| Table S5 | `tables/tab_loss.tex` | `loss_table` | round2_runs.csv | code/run_round2.py |
| Table S6 | `tables/tab_bstar.tex` | `main` | round4_bootstrap.json | code/bootstrap_bstar.py |
| Table S7 | `tables/tab_corrob.tex` | `corrob_table` | round3_runs_h4b.csv | code/run_round3.py h4b |
| Table S8 | `tables/tab_floor.tex` | `floor_table` | round3_summary.json | code/run_round3.py h4c, summarize |
| Table S9 | `tables/tab_window.tex` | `review_stats` | SciQ items, harness retrieval | none (recomputed) |
| Table S10 | `tables/tab_perq.tex` | `perq_table` | results/layer2_full.json | code/layer2/sciq_full.py |
| Table S11 | `tables/tab_gate.tex` | `gate_table` | layer2_gate.json, layer2_full.json | code/layer2/sciq_gate.py, analyze_gate.py |
| Table S12 | `tables/tab_ablation.tex` | `review3_tables` | ablation_noise_summary.json | code/run_ablation_noise.py, analyze_ablation_noise.py |
| Table S13 | `tables/tab_perrun.tex` | `review3_tables` | ablation_noise_summary.json | code/run_ablation_noise.py, analyze_ablation_noise.py |
| Table S14 | `tables/tab_salience.tex` | `review4_macros` | ablation_salience_summary.json | code/run_ablation_salience.py |
| Table S15 | written by hand in `supplement.tex` | -- | -- | -- |
| Table S16 | `tables/tab_time.tex` | `time_table` | round2_runs.csv | code/run_round2.py |
| Table S17 | `tables/tab_decay6.tex` | `kbs_macros` | check_gate_decay_summary.json | code/run_check_gate_decay.py |
| Table S18 | `tables/tab_live.tex` | `live_table` | layer2_full.json | code/layer2/sciq_full.py |
| Table S19 | `tables/tab_gap.tex` | `posthoc2_table` | layer2_live_posthoc2.json, layer2_live5_summary.json | code/layer2/analyze_live_posthoc2.py, analyze_live5.py |
| Table S20 | `tables/tab_counter.tex` | `kbs_macros` | layer2_live_posthoc6.json | code/layer2/analyze_live_posthoc6.py |
| Table S21 | `tables/tab_net.tex` | `kbs_macros` | layer2_live_posthoc6.json | code/layer2/analyze_live_posthoc6.py |
| Table S22 | `tables/tab_gateprice.tex` | `kbs_macros` | round5_runs.csv | code/run_round5.py |
| Table S23 | `tables/tab_corrobprice.tex` | `kbs_macros` | round3_summary.json | code/run_round3.py summarize |
| Table S24 | written by hand in `supplement.tex` | -- | macros_live6.tex | -- |
| Table S25 | `tables/tab_gate2.tex` | `gate2_table` | layer2_gate2.json | code/layer2/sciq_gate2.py, analyze_gate2.py |
| Table S26 | `tables/tab_live4.tex` | `live4_table` | layer2_live4.json | code/layer2/sciq_live4.py, analyze_live4.py |
| Table S27 | `tables/tab_replay6.tex` | `replay6_table` | layer2_replay6.json | scripts/replay_live6.py |
| Table S28 | `tables/tab_threshold.tex` | `posthoc6b_tables` | layer2_posthoc6b.json | scripts/posthoc_live6.py |
| Table S29 | `tables/tab_memory.tex` | `posthoc6b_tables` | layer2_posthoc6b.json | scripts/posthoc_live6.py |

Figures 1 and 2 of the paper: `code/fig9_round5.py`, `code/fig10_live_loop.py`. Supplement figures: `figures/`, from the layer-1 scripts in `code/`.
String-match replay of set L8 (Table S27): `python scripts/replay_live6.py`, no model calls, about two minutes.
Post-hoc analyses of set L8 and of memory policies (Tables S28, S29): `python scripts/posthoc_live6.py`, no model calls.
