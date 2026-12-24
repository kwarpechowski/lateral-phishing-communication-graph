# Lateral phishing and the organizational communication graph

Research repository on the detection of targeted and lateral phishing with organizational graphs, and on
follow-up work on retrieval-augmented systems under poisoning. It holds the paper sources, the experiment
code, the preregistrations and the result files.

The main paper here is **paper A**, the IEEE TNSM version:

> **Can Mail Headers Reveal Lateral Phishing? A Leakage-Aware Evaluation for Security Operations**
> Kamil Warpechowski, Bogdan Księżopolski, Paweł Kuraś
> Source: `A-Journal/tnsm/main.tex`

Licence: CC BY 4.0 (see `LICENSE`; third-party data and software are not covered). Version 3 of the
reproducibility package, which predates the TNSM version, is archived at
<https://doi.org/10.5281/zenodo.25426278>.

## Contents

| Folder | What it holds |
|---|---|
| `A-Journal/tnsm/` | Paper A, current IEEE TNSM version (and the script of a figure that the current text no longer includes) |
| `A-Journal/` (rest) | Earlier Elsevier version of paper A (*Detecting Lateral Phishing on Organizational Communication Graphs: Cascade Signals, Detector Fusion, and Leak-Aware Evaluation*), submission files and reproducibility packages |
| `B-Journal/` | Paper B, journal version: *Spear Phishing as a Violation of the Domain Knowledge Graph: Cross-Layer Inconsistency, Organizational Susceptibility, and the Rhythm-Leak Pitfall* (JISA submission files) |
| `B-Conference/` | Conference version of paper B (IEEE format) |
| `C-Conference/` | Paper C: *The Organizational Knowledge Graph under Attack: Realistic Fabrication, Corpus Poisoning, and the Limits of Cross-Layer Consistency* |
| `D-Kuras/` | Paper D: *Seed noise makes neural model search a selection problem and tabular benchmarks overconfident* |
| `E-Journal/` | Paper E: *Iterate, Test, Poison: Convergence of Retrieval Loops under Memory Poisoning* |
| `F-Conference/` | Paper F, *The Price of the Graph*: plan and code scaffold for a GraphRAG cost-quality benchmark |
| `doktorat/` | Doctoral dissertation (in Polish) |
| `ksiazka/` | Book for computer scientists on the same topics (in Polish) |
| `obrona-popularnie/` | Plain-language summary of the dissertation (in Polish) |
| `code/` | Experiment code (`experiments/`, `analysis/`, `cascadebench/`), preregistrations, results (`results/`) and data (`data/`) |
| `docs/`, `scripts/`, `paper/` | Notes, manuscript helper scripts, shared figures |

Preregistrations (`code/experiments/R*_PREREG.md`) and result notes (`code/results/R*_RESULTS.md`) are written
in Polish. They were committed to this repository before the corresponding runs, without external registration.

## Paper A: what produces what

All paths in this section are relative to `code/`. "Summary" means the committed file that the paper's number is
read from. Runs R18-R28 are the ones behind the TNSM version; earlier runs belong to earlier versions of paper A
and to papers B and C.

### Tables

| Paper item | Producing scripts (`experiments/`) | Preregistration | Summary (`results/`) |
|---|---|---|---|
| Table I, default cascade under three splits: tabular detectors | `exp_cascade.py` (no argument, `cascade`, `joint`) | cascade split `R19_PREREG.md` (C), joint split `R20_PREREG.md`; victim split: none | `exp_cascade_weeks3_perseed.csv` (victim), `exp_cascade_r19cascade_weeks3_perseed.csv`, `exp_cascade_r20joint_weeks3_perseed.csv` |
| Table I: static and temporal GNN rows | `exp_r27.py hier` | `R27_PREREG.md` | `r27_hier_summary.csv` |
| Table II, blast and adaptive rows: SNAP, tabular detectors | `exp_r24_real.py tab` | `R24_PREREG.md` | `r24_perseed.csv`, `r24_summary.csv` |
| Table II, blast and adaptive rows: all Enron cells, SNAP GNN | `exp_r27_parse.py`, `exp_r27.py tab` and `gnn` | `R27_PREREG.md` | `r27_real_perseed.csv`, `r27_real_summary.csv` |
| Table II, stealthy det and emp rows (all graphs, all detectors) | `exp_r28.py tab` and `gnn` | `R28_PREREG.md` (B) | `r28_real_summary.csv` (`variant=base`; column "j, past" is `tab_ctx`, `variant=strict`) |
| Table III, stealthy attacker on the study organization | `exp_r28.py a` | `R28_PREREG.md` (A) | `r28_a_summary.csv` (`level=60`; `split=joint`, last column `victim`) |
| Table IV, ablation of the cascade context | `exp_r28.py a` | `R28_PREREG.md` (A) | `r28_a_summary.csv` (`level=60`, `det`, `joint`; `ctx_nofresh`, `ctx_nowave` = without burst and propagation, `fresh_bit`) |
| Table V, background density | `exp_r28.py a` | `R28_PREREG.md` (A; level 20 is descriptive) | `r28_a_summary.csv` (`level` 20 and 60, `det`, `joint`) |
| Table VI, forwarding delay | `exp_r28.py dly` | `R28_PREREG.md` (A) | `r28_dly_summary.csv` (`split=joint`, column `increment`) |
| Table VII, alert threshold set on past traffic | `exp_r28.py c` | `R28_PREREG.md` (C) | `r28_inc_summary.csv` (`share`; the value in parentheses is `fpr` times 1000) |

The current text has no figure. `fig_split`, shown in an earlier draft of the TNSM version, was removed;
`A-Journal/tnsm/make_figures.py` and `figures/fig_split.pdf` are kept, and draw on the earlier R20 and R27 runs, in
which the background grew with K.

Detector names in the files: `compa` = volume, `compa_w` = windowed volume, `tab_ctx` / `ctx` = cascade context,
`gnn` / `gnn_temporal` = temporal GNN, `rank_mean` = combined score, `time_only` = time-only control,
`probe_joint` = timing probe under the joint split.

### Experiments reported only in the text

| Statement | Source in `results/` |
|---|---|
| Margins and intervals on the study organization (context and GNN against the volume counters and each other), background density included | `r28_contrasts.csv` (block `A`) |
| Margins of the better volume counter over the context with past contacts and over the GNN, stealthy real graphs | `r28_contrasts.csv` (block `B`), `r28_verdicts.csv` (H28-B1, H28-B2) |
| Time-only control on real graphs, average AUC lost from victim to joint split | `r24_perseed.csv`, `r27_real_perseed.csv` (blast, adaptive), `r28_real_summary.csv` (stealthy) |
| Order of events inside a bucket (`appended` vs `random`) | `r24_perseed.csv` (SNAP), `r27_real_perseed.csv` (Enron), `r28_parts/tab_*.csv` (stealthy) |
| Share of attack sends from inactive accounts | column `inactive_share` of `r28_parts/tab_*.csv` |
| Carriers restricted to active accounts; timing probe; test attacks per seed | `r28_real_summary.csv` (`variant=active`, `detector=probe_joint`, `att_test`) |
| Third, stricter schedule (`emp2`), run with the earlier background | `r20_auc_summary.csv`, `r20_split_summary.csv` (generator: `R18_PREREG.md`) |
| Earlier density sweep with a background proportional to the attack | `r27_dens_summary.csv` |
| Sends dropped after the week; share of sends in the bucket of infection | `r28_a_summary.csv` (`n_attack`, `n_dropped`, `same_bucket_share`) |
| Delay: attack event counts; drop and window contrasts | `r28_dly_summary.csv`, `r28_contrasts.csv` (block `dly`), `r28_verdicts.csv` (H28-A4) |
| Alert budget: messages and accounts before the first alarm; interval of the combined score | `r28_inc_summary.csv`, `r28_verdicts.csv` (H28-C1) |
| Seven of nine hypotheses of the redesigned runs held | `r28_verdicts.csv` |
| New organizations (19, 30, 200 firms; `split=org`) | `r27_org_summary.csv` |
| Legitimate forwarding waves | `r27_fusion_summary.csv` (`dataset=legal`) |
| Enron de-duplication counts | `r27_enron_parse.json` |

Some values in the text are computed from the per-seed or part files but are not written out by any committed script:
the ablation differences and their intervals; the average and maximum AUC lost between splits on the real graphs; the
ranges of the event-order effect; and the share of sends from inactive accounts. The Enron core-account and
delivery-event counts (1974 and about 561 000) are printed to the run logs, which are not committed.

## Reproducing paper A

### Environment

Python 3.13 was used; package versions are pinned in `code/requirements.txt`. CPU only.

```bash
cd code
python3.13 -m venv .venv-r18
.venv-r18/bin/pip install -r requirements.txt
export PYTHONHASHSEED=0      # required: some generators iterate over string sets
```

### Regenerate the summaries from the committed per-seed and part files

No data download is needed. The scripts overwrite the committed summaries in place; on 2026-12-24, run on a
clean copy of the tracked files, every CSV they wrote was byte-identical to the committed one.

```bash
cd code
export PYTHONHASHSEED=0 R9_WEEKS=3
# merge part files into per-seed files (R18-R23)
for n in 18 19 20 21 22 23; do .venv-r18/bin/python experiments/exp_r${n}_stealth.py --merge; done
# summaries and verdicts
for s in r18_analyze r19_analyze r20_analyze r20_control_split r20_descriptive r21_analyze \
         r22_analyze r22_descriptive r23_analyze r24_analyze r25_analyze r26_analyze r27_analyze \
         r28_analyze r18_emp2_vs_control r18_scale_budget; do
  .venv-r18/bin/python experiments/$s.py
done
.venv-r18/bin/python ../A-Journal/tnsm/make_figures.py
```

### Data for rerunning experiments

The synthetic organization is in `code/data/twins/` and `code/data/org_graph.py`.

**SNAP graphs** (in the repository under `code/data/realgraphs/`; not part of the reproducibility package).
Unpack and rename:

| Download | Save as `code/data/realgraphs/` |
|---|---|
| <https://snap.stanford.edu/data/CollegeMsg.txt.gz> | `college.txt` |
| <https://snap.stanford.edu/data/email-Eu-core-temporal.txt.gz> | `eu_temporal.txt` |
| <https://snap.stanford.edu/data/email-Eu-core.txt.gz> (older runs only) | `eu.txt` |

**Enron** (not included). Download the CMU release of 7 May 2015,
<https://www.cs.cmu.edu/~enron/enron_mail_20150507.tar.gz>, and place its `maildir/` at
`code/data/enron/maildir` (517 401 files). Then build the de-duplicated stream:

```bash
.venv-r18/bin/python experiments/exp_r27_parse.py     # writes data/enron_dedup/
```

The R18 runs used a maildir rebuilt from the Kaggle `emails.csv` edition of the same corpus.

### Rerun the experiments

Rerunning overwrites committed results, so work in a copy. The R24, R25, R27 and R28 queues **skip part files that
already exist**: move `results/r24_parts`, `r25_parts`, `r27_parts` or `r28_parts` aside to compute them again.

```bash
cd code
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1
# Table I, tabular detectors
R9_WEEKS=3 R15_SEEDS=20 .venv-r18/bin/python experiments/exp_cascade.py
R9_WEEKS=3 R15_SEEDS=20 .venv-r18/bin/python experiments/exp_cascade.py cascade
R9_WEEKS=3 R15_SEEDS=20 .venv-r18/bin/python experiments/exp_cascade.py joint
# Table II stealthy rows and Tables III-VII; needs data/realgraphs and data/enron_dedup
.venv-r18/bin/python experiments/run_r28.py
.venv-r18/bin/python experiments/r28_analyze.py
# Table I GNN rows, Table II blast and adaptive rows, new organizations, legitimate waves, density sweep
.venv-r18/bin/python experiments/run_r24.py                 # SNAP tabular; needs Enron maildir for its Enron jobs
.venv-r18/bin/python experiments/run_r27.py                 # needs data/enron_dedup
.venv-r18/bin/python experiments/r24_analyze.py
.venv-r18/bin/python experiments/r27_analyze.py
# emp2 schedule (text), and the earlier runs behind the unused figure
PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r20.sh
R9_WEEKS=3 .venv-r18/bin/python experiments/exp_cascade_stealth.py
# other series: earlier or supporting runs, not behind a current table
PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r18.sh
PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r19.sh
PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r21.sh
PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r22.sh
PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r23.sh
.venv-r18/bin/python experiments/run_r25.py
```

The reference machine was an Apple M1 Pro (8 cores, 16 GB) with one thread per process. The preregistrations
estimated about 8-10 h for R18 and about a day for R27.

Determinism: tabular (LightGBM) results reproduced exactly in the reruns checked. The temporal GNN is repeatable on
one machine but differs between CPU architectures and library versions. The **static GNN is not bit-repeatable even
on one machine** (in reruns of one R27 seed its AUC moved by up to 0.01). Some older schedules depend on the Python
hash seed (see below), and Enron figures depend on how the corpus is parsed.

## Deviations from preregistrations and corrections

Collected from `code/experiments/R*_PREREG.md` and `code/results/R*_RESULTS.md`.

**R14** (earlier version of paper A)
- Event records were written by the runner `exp_r14.py` and `return_cids` in three harnesses, not by a flag in
  each experiment's `main()`. GNN epochs followed each harness's baseline.
- Tuning ran in parallel; the configuration was still chosen on seeds 100-104 only.
- Configuration selection was widened from the best mean to a lower confidence bound, an evidence gate and a
  re-test on extra validation seeds 105-109.
- The `cascade_shipped` variant was added after seeing test results and is marked exploratory.
- CUDA was tested and was slower, so CPU was used. Incident metrics were computed locally from stored scores.
  Some dates were first recorded wrongly and corrected.

**R15** (earlier version of paper A)
- A sanity criterion was changed before the full run, because fusion exceeding the best single detector is not
  by itself a sign of leakage.
- The incident-level hypothesis H5 was computed on test events only.
- An error in the implementation of a decision criterion was fixed before the final verdicts.
- H5 was restricted to synthetic regimes (too little legitimate traffic on real graphs for a 1/1000 threshold).
- The author raised the compute budget during the round; Enron ran in parallel per seed, protocol unchanged.
- A later recomputation gave different counts for H5 than the first one (noted in `R15_RESULTS.md`).

**R18**
- Found before the runs: some generators depend on `PYTHONHASHSEED`. Existing results of the matched-core SNAP
  protocol, the `emp` variant of the stealth harness, the `cascadebench` environment and the old
  `exp_cascade_enron.py` cannot be reproduced bit for bit. All later runs fix `PYTHONHASHSEED=0`; old tables were
  not recomputed.
- The R18-E acceptance criterion (AUC identical to existing files) was therefore replaced by density
  instrumentation only.
- In `emp2`, sends falling after the week are dropped, which makes the attack smaller; comparing `emp2` with
  `det` mixes the change of gaps with the change of attack size.
- GNN values differ from the reference files on a different CPU architecture.
- Decided after the results: the old `emp` schedule stayed the main variant and `emp2` is reported beside it.

**R19**
- Block A (needs an LLM) had not been run when the results note was written.

**R20**
- Erratum: the dates in the preregistration header are wrong (design and acceptance were recorded on
  21 December 2026, before code and results). Content unchanged.
- Correction: the statement that the GNN regains its advantage over volume only from K = 5 was inaccurate. It
  exceeds volume at K = 3 (+0.06); it exceeds the time-only control only from K = 5.

**R22**
- Cells with window W = 5 for delay 4 were added after the first run (the grid had omitted them); hypotheses and
  rules unchanged.
- Correction: the `fit` mode does not do what the preregistration says (design error): it does not remove dropped
  sends and it narrows the range of start times. The claim that a delayed cascade has a different position
  signature does not follow, and two statements ("the attacker wins the race", "the windowed counter wins only at
  the previous placement") were withdrawn from the dissertation text.

**R24**
- The Enron results of earlier runs were not reproduced, because the earlier run parsed the maildir differently;
  comparisons in R24 are within one run. SNAP reproduced.
- H24-6 as written included the volume detector, whose features do not depend on contacts (design error).

**R25**
- Execution error: the first run of block D computed one week instead of three. The wrong numbers were seen
  before the fix; the block was recomputed with hypotheses and analysis unchanged.
- A descriptive control cell (victim split, test events only) was added after acceptance and before the code.

**R26**
- The preregistered method (campaign-level alerting) failed and, by the stop rule, is not in the paper.
- Side observation: the low detected-campaign shares of R25 are to a large part caused by truncating test
  campaigns, so statements built on them were too pessimistic.

**R27** (corrective runs after review; the preregistration says the hypotheses were not blind)
- Corrections: copies of the same Enron message are removed; GNN node degrees computed from training events only
  are replaced by causal running counts; the start range of unlimited stealthy campaigns is fixed; campaign
  alerts are scored on separate simulations with full test campaigns; background density is measured under the
  joint split.
- A first attempt was wrong (patches were reapplied at every seed: 31 jobs failed and the new-organization block
  ran with doubled features); results were removed and recomputed.
- Deviation: the share of legitimate events with a twin before and after de-duplication and the share of
  repeated SNAP rows were not computed.

**R28** (redesign after review: background that does not depend on K, forwarding only after receipt on the real
graphs, alert thresholds from past traffic; `R28_PREREG.md` accepted 24 December 2026, before code)
- Designed after seeing the results of R20-R27, therefore run on new seeds. It replaces the earlier stealth, delay,
  real-graph stealthy and alert results in the paper; the earlier files remain in the repository.
- Clarifications added after acceptance and before the runs, hypotheses unchanged: detector ranks in the combined
  score are percentiles of the legitimate history of the test simulation; infected accounts before the first alarm
  are counted as distinct senders (a lower bound); under `emp` the first send stays in the bucket of infection.
- Of nine hypotheses seven held. H28-C2 (no detector notices more than 20% of campaigns at K <= 3) and H28-C3
  (realized false alarms between 0.5 and 2 per 1000) failed. H28-C1 holds as stated, but at a realized 4.9 false
  alarms per 1000.
- The message of commit `559c802` says "8 of 10"; that is wrong (note in `R28_RESULTS.md`).
- The ablation finding (burst and propagation lower AUC) and the explanation of the threshold failure by
  accumulating counts are post hoc.

## Papers B and C

The map of result files to the tables of paper B is in `code/README.md`. Paper C uses `exp_fab_detection.py`,
`exp_fab_stratified.py`, `exp_rag_poison.py` and `exp_kg_poison_fb15k.py` (FB15k-237 is downloaded separately).
